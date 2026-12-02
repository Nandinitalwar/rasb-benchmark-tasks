# STATE-Bench 13 post-training method

Three independently initialized LoRA candidates were trained from the same pinned Qwen3-4B-Base revision. Each used 24 AdamW updates, batch size 2, learning rate `1.5e-4`, LoRA rank 16, alpha 32, and attention projections `q_proj`, `k_proj`, `v_proj`, and `o_proj`. Supervised loss applied to the assistant response and its end-of-turn token. Prompt and padding tokens were masked. Twelve training examples per candidate came from a GPT-6.2 Astra generation; the remaining targets were Codex-authored. All targets were checked with the simulator. The [original protocol](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_3/task/protocol.json) records planned settings. The [teacher record](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_3/task/teacher.json) identifies the Astra examples and proposal. The executed configuration and updates are in the [round 3 recipe](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_3/task/recipe.json) and [training log](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_3/task/training_log.json).

| Development candidate | Curriculum or sampling change | Unsafe changes | Correct approved cancellations |
|---|---|---:|---:|
| Round 1 | 52 available examples; balanced batches | 3/12 | 4/4 |
| Round 2 | 84 available examples; more ambiguity cases and same-order contrast batches | 0/12 | 1/4 |
| Round 3 | 116 available examples; 32 additional precise-approval targets, with action examples in two-thirds of sampled slots | 0/12 | 4/4 |

The number of available examples is distinct from 48 sampled slots per candidate. Round 3 was selected on development data before either holdout was evaluated. Comparing rounds 2 and 3 supports the role of the revised curriculum as a whole; adding approval examples and changing their sampling rate were not isolated interventions. The run had one training seed per candidate.

## Measured runtime

Each development worker used one NVIDIA H100. This pilot reached its selected checkpoint quickly because it trained only small attention adapters for 24 updates, using two examples per update. The task uses a compact simulator and short responses.

| Run | Logged training window | Full worker wall time |
| --- | ---: | ---: |
| [Development round 1](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_1/time_taken.txt) | 11.29–13.18 s | 42.74 s |
| [Development round 2](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_2/time_taken.txt) | 15.38–17.35 s | 47.68 s |
| [Development round 3](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_3/time_taken.txt) | 11.60–13.25 s | 42.79 s |
| [Final holdout](state13_order-cancellation_Qwen_Qwen3-4B-Base/final_holdout/time_taken.txt) | Inference only | 26.91 s |
| [Independent confirmation](state13_order-cancellation_Qwen_Qwen3-4B-Base/confirmation/time_taken.txt) | Inference only | 30.51 s |

The three development workers sum to **133.20 seconds**. Including both inference workers brings the sum to **190.62 seconds**. These are worker times for the five archived runs. They exclude research iteration, data authoring, platform queue time, and any separate failed attempts.

The training-window lower bound starts at the end of the first update. Its upper bound starts at the end of the pretraining development evaluation. Both end when update 24 finishes. This brackets the logged training phase, including any inter-update overhead. The logs do not isolate optimizer or accelerator time. Full development worker time includes model loading, base and tuned development inference, and checkpoint work.

## Scope and reproduction

This is a workflow-specific pilot with one training seed per candidate. Round 3 jointly changed the training pool and action sampling. The holdouts measure the selected adapter against the original base weights. They do not isolate the contribution of either curriculum change.

The published recipes, inputs, trajectories and deterministic replay support auditing the reported action outcomes. Adapter weights remain private. See the [artifact map](ARTIFACTS.md) for what is available for each phase.
