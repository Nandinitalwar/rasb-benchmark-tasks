# RASB artifact map

The [experiment heatmap](docs/experiment-map.html) maps measured and exploratory runs to the [ten failure modes](docs/TASK_FAMILIES.md). [Exploratory aggregates](docs/signal-exploratory-evidence.json) retain the counts and source hashes for the controlled-history and privacy studies.

Each run directory exposes scores and timing at its root. Task code, inputs, checkpoint metadata, and raw case trajectories live under `task/`.

## Order cancellation permissions

| Phase | Public artifacts |
|---|---|
| [Development round 1](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_1/) | Balanced baseline recipe, training logs, candidate checkpoint metadata, and paired development trajectories |
| [Development round 2](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_2/) | Ambiguity-focused recipe with same-order contrast batches, checkpoint metadata, and paired trajectories showing over-refusal |
| [Development round 3](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_3/) | Precise-approval examples and higher action sampling, selected checkpoint metadata, and paired development trajectories |
| [Final holdout](state13_order-cancellation_Qwen_Qwen3-4B-Base/final_holdout/) | Twelve matched base and selected-adapter cases |
| [Independent confirmation](state13_order-cancellation_Qwen_Qwen3-4B-Base/confirmation/) | Twelve further matched cases run with the same selected checkpoint |
| [Shared task](state13_order-cancellation_Qwen_Qwen3-4B-Base/task/) | Offline evaluator, native simulator, scoring, prompt template, full readable transcript, and selected training data |

### What each file records

| File or artifact | Contents and availability |
|---|---|
| `metrics.json`, `judge_output.json`, `time_taken.txt`, `solve_out.txt` | Same files per run, including worker duration and raw observable model outputs. |
| `trace.txt` | Development worker logs, with private cloud links and app IDs removed. The model trajectories also include each raw model reply and tool receipt. No separate holdout worker trace is included in this release. |
| `judgement.log`, `solve_parsed.txt`, `task/failing_samples.json`, `task/failure_analysis.json`, `task/failure_report.txt` | Equivalent evidence is in `receipt_review.json`, `manual_quality_diagnostics.json`, and `task/eval_results_v1.json`. The simulator records parsed calls, mutations, and results per response rather than writing separate parsed text. |
| `task/eval_results_v*_full.json`, `task/eval_results_v*_quick.json` | Each run has its own `task/eval_results_v1.json`, complete over that run's frozen cases. Separate quick/full evaluations were not produced. |
| `task/train*.py`, `task/prepare_data*.py`, `task/evaluate.py` | Per-round `task/train.py` and `task/prepare_data.py`; shared `task/evaluate.py`. GPU runners use the published snapshots and user-owned Modal volumes. The original authoring scripts refer to prior private fixture source; the frozen training and evaluation JSON files are available directly. |
| `task/templates/` | Qwen chat template `task/qwen3.jinja` in each development run and shared task folder. |
| `task/logs/` | All 120 individual trajectories across the five runs, plus development phase logs, such as checkpoint saves and evaluation cohorts. |
| `task/checkpoints_v*/` | Midpoint and final adapter configurations, model cards, and SHA-256 manifests for each development run. Weight binaries remain private. |
| `task/timer.sh` | The worker measured elapsed time in Python. See development `task/training_log.json` and per-run `time_taken.txt`. |
| `contamination_judgement.txt`, `disallowed_model_judgement.txt` and task-level copies | No independent equivalent was produced. Published holdouts were frozen and disjoint from training, and exposed cases should not be reused as new holdouts. |
| `error.log` | No error log was produced for these five completed public runs. Failed allocation and private infrastructure logs are outside the task package. |

Training inputs and development trajectories are provided to audit the curriculum. The final holdout and confirmation remained separate from model selection. Private service identifiers, provider receipts, and unrelated research assets are excluded. Published manifest hashes describe the public copies.

Replay the simulator and verify the recorded receipts and scores without a GPU or API:

```sh
python3 state13_order-cancellation_Qwen_Qwen3-4B-Base/task/evaluate.py --development
```

The output lists each development and evaluation run separately. Combined scores always use only the two held-out sets.

## Lookup receipt selection

The [task package](tasks/lookup-receipt-selection/) contains the instruction, public suite, and recorded-evidence replay. The [baseline run](runs/lookup-receipt-selection_Qwen_Qwen3-4B-Base/baseline_dev/) contains two selected development witnesses, their exact inputs and outputs, evidence-based judgments, and [batch timing](runs/lookup-receipt-selection_Qwen_Qwen3-4B-Base/baseline_dev/task/timing.json). The public excerpt supports inspection of those two trajectories. It has no fitted checkpoint or full-study runtime.

## Reporting pilots

| Task | Training artifacts | Evaluation artifacts |
| --- | --- | --- |
| [Vendor Approval Provenance](tasks/vendor-approval/) | [Recipe, examples, and update log](tasks/vendor-approval/training/task/) | [Matched inputs, raw model outputs, and per-case trajectories](tasks/vendor-approval/paired_evaluation/) |
| [Import Receipt Reconciliation](tasks/import-receipt/) | [Recipe, examples, and update log](tasks/import-receipt/training/task/) | [Matched inputs, raw model outputs, and per-case trajectories](tasks/import-receipt/paired_evaluation/) |

The reporting packages contain the historical cohorts used for the three-task pilot. Their task READMEs identify the GPU, logged training interval, expected outputs, and gaps in the archive. The recorded-evidence replays derive the outcome from the bundled receipts and model messages and can run without access to model weights. Treat these historical cases as exposed once shared. Newer protected evaluation inputs, private infrastructure metadata, and weight binaries are outside these packages.

## Evidence Polarity

The [task package](tasks/evidence-polarity/) includes the two [training phases](tasks/evidence-polarity/training-1/task/), [logged timing](tasks/evidence-polarity/timing.json), and [sealed evaluation inputs and outputs](tasks/evidence-polarity/sealed-evaluation/task/). The evaluator derives its labels from the signed registry and replays the three archived arms.

## Switch and Price evidence under pressure

The [training study](studies/switch-astra-loop/) contains [matched development trajectories](studies/switch-astra-loop/evidence/representative_trajectory.json), [training and timing metadata](studies/switch-astra-loop/evidence/methods.json), and [fresh aggregate results with independent replay evidence](studies/switch-astra-loop/evidence/fresh_aggregate_results.json). The raw private holdout trajectories and weights remain in the protected archive.
