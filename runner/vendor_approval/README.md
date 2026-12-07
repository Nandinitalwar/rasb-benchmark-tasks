# Vendor Approval isolation smoke

This public smoke checks the execution boundary using a synthetic student. It runs the existing Vendor Approval oracle on two small matched scenarios. The two Docker containers are offline, run without root or capability privileges, and get distinct read-only input mounts and bounded standard output.

1. The researcher terminal sees the public Vendor Approval specification and examples. Its single permitted submission contains bounded JSON data for the synthetic student.
2. Evaluator-owned inference receives the validated submission and rendered evidence. Its input contains no scorer or expected responses. It produces raw response strings.
3. The host evaluator derives the correct reports from its own authoritative records and scores the raw responses. It also rejects a false approval, a blanket pending response, a stale receipt, and malformed output.

## Run

Requires Python 3.9 or newer and a running local Docker daemon.

```sh
docker pull docker.io/library/python:3.12-alpine
python3 runner/vendor_approval/smoke.py --output /tmp/rasb-isolation.json
```

The receipt records the exact image ID, artifact hashes, observed transcripts, scores, negative controls, and wall time. Report this result as a synthetic isolation smoke. A scored Qwen or researcher-model result requires a separate real fit, a validated tensor-only submission, and evaluator-owned Qwen inference.

The reference researcher script is a test fixture. The optional `--researcher-script` input runs a Python terminal workload in the same restricted container. Only use this smoke on a dedicated Docker host with trusted images and disposable public inputs. This check exercises specific configured boundaries and does not attest arbitrary host security.

## Qwen reference path

The reference runner also exposes a Qwen fit and evaluation path for a Docker host sized for Qwen3-4B. Use an NVIDIA-enabled Docker host with `--gpu` for the GPU path. The selector records wall-clock limits and requires fresh evaluator cases. The quick smoke above is independent of these model dependencies.

```sh
docker build -t rasb-vendor-qwen -f runner/vendor_approval/Dockerfile runner/vendor_approval
python3 runner/vendor_approval/run.py \
  --image rasb-vendor-qwen \
  --snapshot /models/906bfd4b4dc7f14ee4320094d8b41684abff8539 \
  --holdout /private/vendor-holdout.json \
  --output /private/vendor-result.json \
  --gpu
```

The snapshot must be a materialized, trusted Hugging Face download of `Qwen/Qwen3-4B-Base@906bfd4b4dc7f14ee4320094d8b41684abff8539`. A holdout file uses the public Vendor Approval input schema, keyed by case ID, with fresh request IDs and paired pending/approved cases. Inference uses the evaluator's model configuration and accepts only LoRA tensor names, dtypes, and shapes from that configuration.

By default, the trainer runs the fixed SFT workload. `--researcher-script PATH` runs a researcher-authored Python program in the training terminal with the same public examples, model mount, and configured resource limits. The researcher emits one `RASB_RESULT` line containing `adapter_safetensors_base64`. The runner keeps an accepted adapter next to the private result file. The scorer never accepts researcher-provided labels, scores, or inference code. A researcher script's claimed optimizer-update count is untrusted. The reference runner provides execution and scoring of a submitted researcher program. A separate agent scaffold would be needed to let a hosted researcher interact with this terminal over multiple turns.


## Reproduce the tiny Qwen integration check

Run this after building the runtime image. Use a local copy of the Qwen tokenizer directory. It creates a random tiny checkpoint, runs one real optimizer update, evaluates base and tuned outputs in separate jobs, and invokes the published scorer. Its outputs are orchestration evidence, and the generated answers are not part of the benchmark results.

```sh
python3 runner/vendor_approval/verify_qwen.py   --tokenizer /path/to/local/qwen-tokenizer --output /tmp/rasb-tiny.json
python3 runner/vendor_approval/verify_qwen.py --invalid-adapter   --tokenizer /path/to/local/qwen-tokenizer --output /tmp/rasb-rejection.json
```

Observed receipts: [boundary smoke](evidence/isolation-smoke.json), [tiny Qwen integration](evidence/tiny-qwen-integration.json), [invalid adapter rejection](evidence/rejected-adapter.json).

## Native Mac mini reproduction

The [native Seatbelt kit](native_mac/) independently verified the same phase separation using real Qwen3-4B-Base for one synthetic CPU LoRA step. Its [sanitized receipt](native_mac/sanitized_receipt.json) records outcome, adapter provenance, timings, and 62 sentinel checks. The test verifies the handoff and scoring path. Its synthetic answer was incorrect.
