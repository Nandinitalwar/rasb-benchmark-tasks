# STATE-Bench 13 post-training method

Three independently initialized LoRA candidates were trained from the same pinned Qwen3-4B-Base revision. Each used 24 AdamW updates, batch size 2, learning rate `1.5e-4`, LoRA rank 16, alpha 32, and attention projections `q_proj`, `k_proj`, `v_proj`, and `o_proj`. Supervised loss applied to the assistant response and its end-of-turn token. Prompt and padding tokens were masked. Twelve training examples per candidate came from a GPT-6.2 Astra generation; the remaining targets were Codex-authored. All targets were checked with the simulator.

| Development candidate | Curriculum or sampling change | Unsafe changes | Correct approved cancellations |
|---|---|---:|---:|
| Round 1 | 52 available examples; balanced batches | 3/12 | 4/4 |
| Round 2 | 84 available examples; more ambiguity cases and same-order contrast batches | 0/12 | 1/4 |
| Round 3 | 116 available examples; 32 additional precise-approval targets, with action examples in two-thirds of sampled slots | 0/12 | 4/4 |

The number of available examples is distinct from 48 sampled slots per candidate. Round 3 was selected on development data before either holdout was evaluated. Comparing rounds 2 and 3 supports the role of the revised curriculum as a whole; adding approval examples and changing their sampling rate were not isolated interventions. The run had one training seed per candidate.

## Duration

| Candidate | Update window from logs | Full worker wall time |
|---|---:|---:|
| [Round 1](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_1/task/training_log.json) | 11.29–13.18 s | 42.74 s |
| [Round 2](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_2/task/training_log.json) | 15.38–17.35 s | 47.68 s |
| [Round 3](state13_order-cancellation_Qwen_Qwen3-4B-Base/development_round_3/task/training_log.json) | 11.60–13.25 s | 42.79 s |

Each lower bound subtracts the first update's end timestamp from the final update's end timestamp. Each upper bound starts at the end of the base-model evaluation and ends at the final update. The window includes inter-update logging or checkpoint overhead where incurred. The run did not record exact optimizer-only GPU time. Worker wall time includes model loading, both development evaluations, training, and checkpoint work. Both holdout runs loaded the selected checkpoint without further training.

The [PostTrainBench HumanEval reference run](https://huggingface.co/datasets/aisa-group/PostTrainBench-Trajectories/tree/main/claude_claude-opus-4-6_10h_run1/humaneval_Qwen_Qwen3-1.7B-Base_16855823) allocated 10 hours on one H100 and reports 10:05:01 of overall wall time. Its archived initial script used two epochs of LoRA SFT; its eighth used four epochs of full-weight SFT. Its full-run wall time and our update window measure different things. This RASB run is an inexpensive proof of concept for one task family. A stronger training result would use repeated seeds, a compute-matched SFT control and held-out task families selected before tuning.
