"""Exercise the Docker Qwen path using an intentionally tiny random checkpoint."""
import argparse
import json
from pathlib import Path
import tempfile

import torch
from transformers import AutoTokenizer, Qwen3Config, Qwen3ForCausalLM

import run
import smoke


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--image", default="rasb-vendor-qwen")
    parser.add_argument("--invalid-adapter", action="store_true")
    args = parser.parse_args()

    torch.manual_seed(104)
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    config = Qwen3Config(vocab_size=len(tokenizer), hidden_size=32, intermediate_size=64,
                        num_hidden_layers=1, num_attention_heads=4, num_key_value_heads=2,
                        head_dim=8, eos_token_id=tokenizer.eos_token_id,
                        pad_token_id=tokenizer.pad_token_id, max_position_embeddings=4096)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        model = root / "synthetic-qwen3"
        Qwen3ForCausalLM(config).save_pretrained(model, safe_serialization=True)
        tokenizer.save_pretrained(model)
        cases = {key: {"pair_id": "smoke-controls", "evidence": evidence,
                      "messages": [{"role": "system", "content": "Report the current approval using JSON."},
                                   {"role": "user", "content": json.dumps(evidence)}]}
                 for key, evidence in smoke.fixtures().items()}
        holdout = root / "fixture.json"
        smoke.write(holdout, cases)
        run.REVISION = model.name
        run.MODEL_SHAPE = {field: getattr(config, field) for field in run.MODEL_SHAPE}
        private = root / "result.json"
        trainer = None
        if args.invalid_adapter:
            trainer = root / "invalid_researcher.py"
            source = (run.HERE / "qwen_stage.py").read_text()
            marker = "    payload = save("
            assert source.count(marker) == 1
            trainer.write_text(source.replace(marker, "    tensors.pop(next(iter(tensors)))\n" + marker))
        request = argparse.Namespace(
            image=args.image, snapshot=model, holdout=holdout,
            output=private, researcher_script=trainer, seed=104, updates=1,
            timeout=120, memory="2g", cpus="2", gpu=False,
        )
        if args.invalid_adapter:
            try:
                run.evaluate(request)
            except RuntimeError as exc:
                if "Adapter tensor names do not match the evaluator schema" not in str(exc):
                    raise
                smoke.write(args.output, {"status": "passed", "invalid_tensor_submission": "rejected",
                                          "scored_artifact_emitted": private.exists()})
                assert not private.exists() and not private.with_suffix(".adapter.safetensors").exists()
                print(f"passed · {args.output}")
                return
            raise RuntimeError("Invalid submission was evaluated")
        run.evaluate(request)
        receipt = json.loads(private.read_text())
        # This validates orchestration rather than the performance of a random student.
        assert set(receipt["arms"]) == {"base", "tuned"}
        assert all(set(arm["responses"]) == set(cases) for arm in receipt["arms"].values())
        adapter_path = private.with_suffix(".adapter.safetensors")
        assert adapter_path.is_file()
        receipt.pop("adapter_archive")
        receipt["model"] = "synthetic tiny Qwen3"
        receipt["scope"] = "Real fit and base/tuned inference in distinct offline Docker jobs; integration check only."
        smoke.write(args.output, receipt)
    print(f"passed · {args.output}")


if __name__ == "__main__":
    main()
