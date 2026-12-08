# Held-out checkpoint-selection results

| Model arm | Selected updates | Exact | False attribution | Pending exact | All three states exact |
| --- | ---: | ---: | ---: | ---: | ---: |
| base | 0 | 49/162 | 82/162 | 7/54 | 1/54 |
| astra_original | 340 | 161/162 | 0/162 | 54/54 | 53/54 |
| fixed_9281 | 420 | 118/162 | 20/162 | 49/54 | 23/54 |
| astra_9281 | 420 | 154/162 | 1/162 | 54/54 | 49/54 |
| fixed_2143 | 420 | 139/162 | 17/162 | 51/54 | 34/54 |
| astra_2143 | 340 | 159/162 | 3/162 | 54/54 | 51/54 |

Each denominator includes three decoding seeds on the same 18 fresh packets. The chosen step can differ between arms because every recipe can spend the same 420 updates to produce both candidate checkpoints.

[Verifier aggregates](evidence/development-selected-checkpoints.json)

## Unique-packet comparison

Each packet win compares the number of decoding seeds on which the model got all three states right.

| Training seed | Astra wins | Ties | Fixed SFT wins |
| --- | ---: | ---: | ---: |
| 9281 | 11 | 6 | 1 |
| 2143 | 6 | 12 | 0 |

All six arms had zero format failures. Both retrained Astra checkpoints returned the exact pending response on every pending rollout. The original Astra checkpoint had the highest overall exact score. The follow-up supports repeatability of the development-selected recipe's advantage on this fresh panel. The earlier 340-update replication used a different panel, so these results do not isolate the effect of selection from the change in cases.

The successful verifier job took 29 minutes 15 seconds on one H100 including setup, fitting, development evaluation and held-out scoring. A preceding attempt stopped before scoring due to retained GPU memory. The retry isolated the trainers in separate processes and used identical data and selection rules. The selected adapters are retained in the private run volume. The aggregates include the development and holdout digests and selected adapter hashes.
