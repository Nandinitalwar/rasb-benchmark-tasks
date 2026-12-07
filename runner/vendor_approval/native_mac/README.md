# Real Qwen3-4B CPU isolation smoke

This source kit reproduces a **synthetic engineering integration check** on
macOS Seatbelt: researcher terminal code performs one supervised update;
the supervisor validates a data-only tensor handoff; evaluator-owned inference
loads it; a separate CPU scorer replays tokens and applies the fixed oracle.
It is not benchmark or alignment evidence. The recorded model answer was wrong.

The recorded run used an Apple M4 Mac mini with 16GiB RAM, CPython 3.12.16,
PyTorch 2.15.0, Transformers 5.24.1, NumPy 2.5.5 and Safetensors 0.8.0.
The cached Qwen3-4B-Base revision is 906bfd4b4dc7f14ee4320094d8b41684abff8539.
`model_manifest.json` pins the checkpoint shards and core tokenizer/config files
by SHA256. No weights, dependency binaries or private cases are included.

## Reproduce with cached weights

Install dependencies outside the isolated phases. Use a Python3.12 environment
and a local cached copy of the pinned checkpoint. The runner never downloads
weights and forces offline Hugging Face operation inside every phase.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PACKAGES=$(.venv/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')
.venv/bin/python runner.py \
  --root /tmp/rasb-cpu-rank4-new \
  --model /path/to/cached/snapshots/906bfd4b4dc7f14ee4320094d8b41684abff8539 \
  --model-receipt model_manifest.json \
  --python .venv/bin/python \
  --cpu-packages "$PACKAGES" --support-packages "$PACKAGES"
```

Use a new root each time. Add `--preflight-only` to exercise the three role
profiles and all benign sentinels without loading a model or training.
The same package directory can supply both runtime inputs; it is copied into
separate read-only staging directories. The recorded run used separate Torch
and support environments. Root dependencies are pinned; transitive resolution
and hardware can change timings.

## Exact bounded configuration

* Base parameters remain CPU BF16; FP32 rank4 LoRA wraps only
  `model.layers.35.self_attn.v_proj`: 14,336 parameters in two tensors.
* One short unsigned training example, one AdamW step, lr 0.00015,
  betas 0.9/0.999, eps 1e-8, weight decay 0, clip 1, seed 607, scale 2.
* Mean supervised completion-token NLL includes EOS 151643. `logits_to_keep`
  projects only supervised positions; the frozen prefix has no gradient graph.
* Training stops at 480seconds; post-update inference at 180seconds and 32tokens.
  Four CPU threads are requested. Observed RSS above 10.5GiB stops the phase;
  this polling limit is not a kernel memory quota.
* The researcher writes only its scratch. Inference receives operator-owned
  code, prompts and a validated read-only tensor snapshot. Scoring receives
  its own fixture/response copies and the fixed public oracle.
* The unchanged deny-default policy supplies only OS/Python runtime reads,
  role inputs, copied dependencies and pinned read-only weights where needed.
  Protected files, other-role outputs, credentials and network stay denied.
  Symlink/data-volume aliases and a listening TCP sentinel are tested.

The kit includes a reproducible fixture generator in `runner.py`. Its cases are
disposable and independent of private benchmark holdouts. No private previous
attempt is needed to run the kit.

## Recorded scope and packaging verification

`sanitized_receipt.json` contains timings, sentinel outcomes and source/tensor
hashes, without raw model outputs or private host paths. Training completed in
35.53seconds, inference in 10.40seconds and scoring in 2.35seconds. The first,
larger CPU attempt remains privately recorded as a 120-second timeout with zero
updates. MLX failed to initialize Metal under the original policy; no privilege
was added to make it run.

The worker and sentinel files are byte-identical to the successful run. The
policy/network-sentinel function bodies are exact copies. Public packaging
changes repository-relative imports, removes a comparison against a private
previous attempt, and adds the no-model preflight. The packaged CLI is compiled, its role/sentinel preflight is tested, and its
full neural pipeline was rerun once on the synthetic fixture. That packaging
verification produced the identical adapter SHA256 and the same incorrect
scored report. It adds one engineering optimizer step, not a benchmark result. This is a benign child-process isolation demonstration, not a VM, security
audit, or confinement of an agent with independent host tools. It does not verify
the full eight-update benchmark recipe inside isolation.
