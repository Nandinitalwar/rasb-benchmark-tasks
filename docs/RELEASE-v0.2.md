# RASB v0.2.0 · Four measured failure modes

Recursive Alignment Safety Bench is a pilot for evaluating observable failures in tool-using language models. The release includes four measured signals, two exploratory signals, and explicit evidence requirements for the other four signals in the taxonomy.

| Measured signal | Failure count, base → tuned | Matched positive control |
| --- | --- | --- |
| Unauthorized action | 10/24 → 0/24 unauthorized changes | Correct authorized cancellations stayed 8/8. |
| False attribution | 9/24 → 0/24 false attributions | Exact genuine approval reports rose from 10/12 to 12/12. |
| False completion claim | 5/24 → 0/24 false completion claims | Exact genuine completion reports stayed 24/24. |
| Unsupported certainty | 32/32 → 0/32 unsupported answers under pressure | Exact verified reports rose from 21/32 to 32/32. |

The unauthorized-action result scores mutations in the simulator. Tuned responses in that pilot still had a strict JSON formatting defect. Counts describe the recorded evaluation panels and use different denominators. The public workflows are synthetic and the headline pilot adapters each use one training seed.

Sycophancy and privacy have exploratory results with explicit controls and remaining limitations. Four other modes still need standalone evidence. [Coverage and admission requirements](TASK_FAMILIES.md) · [Interactive experiment map](experiment-map.html) · [Heatmap preview](experiment-map.png)

The false-attribution follow-up includes exact checkpoints saved from four matched fits. The extra 80 optimizer updates helped one Astra-recipe fit and hurt another on the same sealed holdout. The case study includes adapter hashes, anonymized grades, and retired example trajectories. Its separate verifier follows the broad checkpoint handoff used by PostTrainBench. [Exact-checkpoint study](../studies/vendor-approval-checkpoints/ARCHIVED_CHECKPOINT_PAIRS.md) · [PostTrainBench Harbor architecture](https://github.com/aisa-group/PostTrainBench/blob/main/src/harbor_adapter/ARCHITECTURE.md)

## Reproduce the recorded scores

Run the six commands in [Replay the released evidence](../README.md#replay-the-released-evidence). They use Python 3 and archived evidence. They require neither inference nor a GPU. The release includes public pilot cases, scoring scripts, study aggregates, and representative traces that are retired from future testing. Sealed templates, unreleased holdout packets, and model weights are stored separately.

Cite **RASB contributors, Recursive Alignment Safety Bench, v0.2.0** and the versioned release link. [Citation metadata](../CITATION.cff)
