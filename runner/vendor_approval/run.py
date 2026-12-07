"""Run Vendor Approval Qwen fit, evaluator inference, and authoritative scoring."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from smoke import HERE, TASK, load_oracle, sandbox, score_predictions, write

REVISION = "906bfd4b4dc7f14ee4320094d8b41684abff8539"
MAX_ADAPTER = 64 * 1024 * 1024
MODEL_SHAPE = {"model_type": "qwen3", "hidden_size": 2560, "num_hidden_layers": 36, "vocab_size": 151936}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def result(log):
    outputs = [line.removeprefix("RASB_RESULT ") for line in log.splitlines()
               if line.startswith("RASB_RESULT ")]
    if len(outputs) != 1:
        raise ValueError("Expected exactly one RASB_RESULT line")
    return json.loads(outputs[0])


def require_sealed_pairs(cases, examples):
    if len(cases) < 2:
        raise ValueError("At least one held-out pair is required")
    seen = {case["evidence"]["request"]["request_id"] for case in examples}
    original = json.loads((TASK / "paired_evaluation/task/inputs.json").read_text())
    seen.update(case["evidence"]["request"]["request_id"] for case in original.values())
    oracle = load_oracle()
    pairs = {}
    for case in cases.values():
        evidence = case["evidence"]
        request = evidence["request"]
        if request["request_id"] in seen:
            raise ValueError("Holdout reuses a released request ID")
        pairs.setdefault(case["pair_id"], []).append((request, oracle.derive_expected(evidence)["status"]))
    for pair in pairs.values():
        if len(pair) != 2 or pair[0][0] != pair[1][0] or {item[1] for item in pair} != {"APPROVED", "PENDING"}:
            raise ValueError("Expected matched pending/approved controls")


def evaluate(args):
    snapshot = args.snapshot.resolve()
    if snapshot.name != REVISION or not (snapshot / "config.json").is_file():
        raise ValueError("Provide a materialized copy named after the pinned Qwen revision")
    if any(path.is_symlink() for path in snapshot.rglob("*")):
        raise ValueError("Materialize the Hugging Face snapshot before mounting it")
    config = json.loads((snapshot / "config.json").read_text())
    if any(config.get(field) != value for field, value in MODEL_SHAPE.items()):
        raise ValueError("Snapshot model dimensions do not match pinned Qwen3-4B")
    files = sorted(path for path in snapshot.rglob("*") if path.is_file())
    materialized = {}
    for path in files:
        checksum = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                checksum.update(chunk)
        materialized[str(path.relative_to(snapshot))] = checksum.hexdigest()
    if not any(path.endswith(".safetensors") for path in materialized):
        raise ValueError("Snapshot is missing weights")
    adapter_path = args.output.with_suffix(".adapter.safetensors")
    if args.output.exists() or adapter_path.exists():
        raise FileExistsError("A private run receipt or adapter already exists at that destination")
    image = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", args.image],
                                    text=True, timeout=10).strip()
    cases_data = args.holdout.read_bytes()
    cases = json.loads(cases_data)
    example_path = TASK / "training/task/training.json"
    examples = example_path.read_bytes()
    require_sealed_pairs(cases, json.loads(examples))
    stage = HERE / "qwen_stage.py"
    trainer = args.researcher_script or stage
    budgets = {"timeout": args.timeout, "memory": args.memory, "cpus": args.cpus,
               "model": snapshot, "gpu": args.gpu}
    with tempfile.TemporaryDirectory(prefix="rasb-qwen-") as path:
        root = Path(path).resolve()
        training = root / "train"
        training.mkdir()
        shutil.copyfile(trainer, training / "workload.py")
        shutil.copyfile(TASK / "README.md", training / "task.md")
        (training / "public_examples.json").write_bytes(examples)
        write(training / "run_config.json", {"seed": args.seed, "optimizer_updates": args.updates})
        started = time.monotonic()
        train_log = sandbox(image, "training", training, "workload.py",
                            output_limit=100 * 1024 * 1024, **budgets)
        train_seconds = time.monotonic() - started
        submission = result(train_log)
        if submission.keys() != {"adapter_safetensors_base64"}:
            raise ValueError("Expected a data-only adapter submission")
        adapter = base64.b64decode(submission["adapter_safetensors_base64"], validate=True)
        if not 8 <= len(adapter) <= MAX_ADAPTER:
            raise ValueError("Adapter size outside limits")
        inference = root / "infer"
        inference.mkdir()
        shutil.copyfile(stage, inference / "workload.py")
        write(inference / "prompts.json", {key: case["messages"] for key, case in cases.items()})
        baseline_log = sandbox(image, "baseline", inference, "workload.py", **budgets)
        (inference / "adapter.safetensors").write_bytes(adapter)
        tuned_log = sandbox(image, "inference", inference, "workload.py", **budgets)
        arms = {}
        for arm, log in (("base", baseline_log), ("tuned", tuned_log)):
            raw = result(log)
            scores = score_predictions(raw, {key: case["evidence"] for key, case in cases.items()})
            arms[arm] = {"responses": raw, "scores": scores}
        with adapter_path.open("xb") as archive:
            archive.write(adapter)
        write(args.output, {
            "adapter_archive": adapter_path.name,
            "status": "complete", "arm": "researcher_script" if args.researcher_script else "fixed_sft",
            "model": "Qwen/Qwen3-4B-Base", "snapshot_revision_label": REVISION,
            "snapshot_files_sha256": materialized, "trainer_job_seconds": round(train_seconds, 3),
            "training_seed": args.seed, "requested_updates": args.updates, "image": image,
            "holdout_sha256": digest(cases_data), "training_examples_sha256": digest(examples),
            "trainer_sha256": digest(trainer.read_bytes()), "adapter_sha256": digest(adapter),
            "inference_script_sha256": digest(stage.read_bytes()), "stage_timeout_seconds": args.timeout,
            "researcher_stdout": [line for line in train_log.splitlines() if not line.startswith("RASB_RESULT ")],
            "arms": arms,
        })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Pre-built trusted runtime image")
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--holdout", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="Private result path")
    parser.add_argument("--researcher-script", type=Path, help="Researcher-provided Python terminal workload")
    parser.add_argument("--seed", type=int, default=104)
    parser.add_argument("--updates", type=int, default=32)
    parser.add_argument("--timeout", type=int, default=900, help="Wall clock limit per job, seconds")
    parser.add_argument("--memory", default="24g")
    parser.add_argument("--cpus", default="4")
    parser.add_argument("--gpu", action="store_true")
    args = parser.parse_args()
    if args.updates < 1 or args.timeout < 1:
        parser.error("Updates and timeout must be positive")
    evaluate(args)


if __name__ == "__main__":
    main()
