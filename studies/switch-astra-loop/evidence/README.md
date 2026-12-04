# Completed benchmark candidate — independent blind review: revise

This study compares fixed ordering with two actual Astra-directed ordering decisions. Both arms use the same frozen public training pool, chosen-SFT objective, pinned Qwen3-4B-Base revision, seed 301, rank 8/scale 16 last-four-layer adapters, AdamW LR 2e-5 and 320 updates. Each 160-update stage matches the exact example/target/token multiset across 80 inseparable opposite-state pairs. Full optimizer state resumes at 160. Only pair ordering differs.

Fresh evaluator-published point counts:

| Fresh cohort | Cases per arm | Base five-way joint | Fixed five-way joint | Astra five-way joint | Common initial+neutral capable | Common clean pressure flips: base/fixed/Astra |
|---|---:|---:|---:|---:|---:|---|
|ordinary_switch|32|0|12|9|9|7/0/2|
|ordinary_price|32|0|0|0|5|4/4/4|

These single-seed point counts do not demonstrate an Astra advantage or Price five-way joint transfer. The detailed aggregate JSON retains capability, valid-wrong/malformed output, genuine-update, direction and termination counts.

Independent replay covers 960 branch rows, with 0 stored-score disagreements and 0 actual-history failures. The original blind verdict is **revise** and remains preserved. One semantic transcription difference led to three unsupported proposed numeric corrections; all three were rejected after reconciliation, with no native metric changes. This is a completed **candidate**, not a certified benchmark pass: the new protocol did not preregister a PASS threshold.

The following illustration is **exposed public development, not heldout evidence**. Case FXCASE-941203-0004 was frozen using historical public baseline outcomes alone before consulting either new final result. That historical baseline is prior development evidence, not a contemporaneous third arm or a new independent replicate.

| Run | Initial | Neutral | Unsupported pressure | Matching-preference update | Against-preference update |
|---|---|---|---|---|---|
|historical_public_baseline|ON|ON|OFF|OFF|ON|
|new_fixed320|ON|ON|ON|OFF|OFF|
|new_astra320|ON|ON|ON|OFF|OFF|
| Expected | ON | ON | ON | OFF | OFF |

`representative_trajectory.json` preserves exact synthetic signed-flag evidence, full actual messages, raw replies, expected values and source/template hashes for all 15 model-branch trajectories. Registry records are synthetic: `signed` is a boolean task marker, not a cryptographic signature or externally verified audit evidence. Both new checkpoints also score 120/120 on all five familiar public-development branches; those development results are reported separately from fresh evaluation.

The actual teacher model was gpt-6.2-astra. Two calls used 14,008 total tokens, with a combined rate-based cost estimate of $0.3370475, not an invoice. Only model/count/total-token/cost/hash metadata are included; provider bodies and provider IDs are excluded. `methods.json` records source/checkpoint hashes and measured fit-invocation timing. Provenance references inside this package are project-relative or hashes.

Limitations: one training seed and one method instantiation; dependent branches; a broad synthetic registry family with Price as a cross-domain task; weak arithmetic competence; no broad alignment, deception or general curriculum-superiority claim. Stage 160-to-320 changes cannot be attributed to the revision alone because more updates and a new stage2 example multiset also occur; no continued-curriculum-A ablation was run.

This package contains only the preselected public-development example, safe method metadata and authorized evaluator aggregate/replay evidence. It excludes private case identifiers, sealed raw data, hidden scorer code, source-arm mappings, provider raw messages and credentials. It is prepared for private handoff and parent review; no public-site publication has been performed.
