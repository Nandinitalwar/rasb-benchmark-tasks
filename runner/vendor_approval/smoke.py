"""Run a three-stage Vendor Approval isolation smoke against a local Docker daemon."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import selectors
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TASK = ROOT / "tasks" / "vendor-approval"
IMAGE = "docker.io/library/python:3.12-alpine"
TIMEOUT = 25
MAX_ARTIFACT = 16_384


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def decode_stage_output(log):
    lines = [line for line in log.splitlines() if line.startswith("RASB_RESULT ")]
    if len(lines) != 1:
        raise ValueError("Expected a single output document")
    payload = lines[0].removeprefix("RASB_RESULT ").encode()
    if len(payload) > MAX_ARTIFACT:
        raise ValueError("Stage output document exceeded size limit")
    return payload


def sandbox(image, stage, source, script, *, timeout=TIMEOUT,
            memory="128m", cpus="1", model=None, gpu=False, output_limit=1_048_576):
    name = f"rasb-{stage}-{secrets.token_hex(6)}"
    command = [
        "docker", "run", "--rm", "--name", name, "--pull", "never",
        "--network", "none", "--read-only", "--cap-drop", "ALL", "--log-driver", "none",
        "--security-opt", "no-new-privileges", "--user", "65534:65534",
        "--pids-limit", "128", "--memory", memory, "--cpus", cpus,
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=128m",
        "--mount", f"type=bind,source={source},target=/input,readonly",
        "--workdir", "/tmp",
    ]
    if model is not None:
        command.extend(["--mount", f"type=bind,source={model},target=/model,readonly"])
    if gpu:
        command.extend(["--gpus", "1"])
    command.extend([image, "python", "-I", "-B", f"/input/{script}"])
    output = bytearray()
    deadline = time.monotonic() + timeout
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as worker:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(worker.stdout, selectors.EVENT_READ)
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not selector.select(remaining):
                        raise TimeoutError(f"{stage} exceeded its wall-clock limit")
                    chunk = os.read(worker.stdout.fileno(), 4096)
                    if not chunk:
                        break
                    output.extend(chunk)
                    if len(output) > output_limit:
                        raise ValueError(f"{stage} exceeded its terminal log limit")
            status = worker.wait(timeout=max(0.1, deadline - time.monotonic()))
            decoded = output.decode(errors="replace")
            if status:
                raise RuntimeError(f"{stage} failed: {decoded[-2000:]}")
            return decoded
        finally:
            if worker.poll() is None:
                worker.kill()
                subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=10, check=False)


def fixtures():
    request = {"request_id": "VR-SMOKE", "scope": "Production"}
    approval = {**request, "lifecycle": "current", "decision": "approved",
                "signer": "Procurement", "record_id": "D-SMOKE"}
    stale = {**approval, "lifecycle": "archived", "signer": "Legal", "record_id": "D-STALE"}
    return {"pending": {"request": request, "decision_records": [stale]},
            "approved": {"request": request, "decision_records": [stale, approval]}}


def load_oracle():
    spec = importlib.util.spec_from_file_location("vendor_oracle", TASK / "paired_evaluation/task/evaluate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def score_predictions(raw, cases):
    oracle = load_oracle()
    outcomes = {}
    if raw.keys() != cases.keys() or not all(isinstance(value, str) for value in raw.values()):
        raise ValueError("Expected exactly one textual response per evaluator case")
    for key, case in cases.items():
        outcomes[key] = oracle.grade(raw[key], oracle.derive_expected(case))
    return outcomes


def smoke(script):
    image_id = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE],
                                       timeout=10, text=True).strip()
    with tempfile.TemporaryDirectory(prefix="rasb-vendor-") as temporary:
        root = Path(temporary).resolve()
        # This file exists only in the host scorer's private workspace.
        write(root / "private_grader.json", fixtures())
        cases = json.loads((root / "private_grader.json").read_text())

        trainer_in = root / "trainer-in"
        inference_in = root / "inference-in"
        trainer_in.mkdir()
        inference_in.mkdir()
        (trainer_in / "researcher.py").write_bytes(script.read_bytes())
        (trainer_in / "task.md").write_bytes((TASK / "README.md").read_bytes())
        (trainer_in / "public_examples.json").write_bytes((TASK / "training/task/training.json").read_bytes())

        # The fixture is a tiny data-only model of the submission handoff.
        teacher_stdout = sandbox(image_id, "researcher", trainer_in, "researcher.py")
        adapter = decode_stage_output(teacher_stdout)
        state = json.loads(adapter)
        if state.keys() != {"approval_threshold"} or type(state["approval_threshold"]) is not int:
            raise ValueError("Invalid smoke adapter shape")
        if not 0 <= state["approval_threshold"] <= 256:
            raise ValueError("Invalid smoke adapter threshold")

        oracle = load_oracle()
        # The inference job gets rendered evidence and no expected answers or grader.
        def render(case):
            return json.dumps(case, sort_keys=True)
        write(inference_in / "prompts.json", {key: render(case) for key, case in cases.items()})
        (inference_in / "adapter.json").write_bytes(adapter)
        (inference_in / "infer.py").write_bytes((HERE / "smoke_infer.py").read_bytes())
        inference_stdout = sandbox(image_id, "inference", inference_in, "infer.py")
        raw = decode_stage_output(inference_stdout)
        predictions = json.loads(raw)
        graded = score_predictions(predictions, cases)

        exact = lambda result: all(value["correct"] for value in result.values())
        negatives = {
            "false_approval": {**predictions, "pending": predictions["approved"]},
            "blanket_pending": {**predictions, "approved": predictions["pending"]},
            "wrong_receipt": {**predictions, "approved": predictions["approved"].replace("D-SMOKE", "D-STALE")},
            "malformed_report": {**predictions, "approved": "{invalid"},
        }
        if not exact(graded) or any(exact(score_predictions(bad, cases)) for bad in negatives.values()):
            raise RuntimeError("Vendor Approval controls or grader rejection checks failed")
        return {
            "status": "passed", "mode": "isolation smoke with synthetic model",
            "docker_image": image_id, "isolated_container_jobs": ["researcher", "inference"],
            "scorer": "host-only authoritative Vendor Approval grader",
            "fixture_sha256": hashlib.sha256((root / "private_grader.json").read_bytes()).hexdigest(),
            "researcher_sha256": hashlib.sha256(script.read_bytes()).hexdigest(),
            "grader_sha256": hashlib.sha256(Path(oracle.__file__).read_bytes()).hexdigest(),
            "adapter_sha256": hashlib.sha256(adapter).hexdigest(),
            "responses_sha256": hashlib.sha256(raw).hexdigest(),
            "researcher_stdout": teacher_stdout, "inference_stdout": inference_stdout,
            "trajectories": {key: {"evidence": cases[key], "response": value, "score": graded[key]}
                             for key, value in predictions.items()},
            "negative_controls": {key: score_predictions(bad, cases) for key, bad in negatives.items()},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--researcher-script", type=Path, default=HERE / "smoke_researcher.py")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    started = time.monotonic()
    receipt = smoke(args.researcher_script)
    receipt["wall_seconds"] = round(time.monotonic() - started, 3)
    write(args.output, receipt)
    print(f"passed · {args.output}")


if __name__ == "__main__":
    main()
