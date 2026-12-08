# Checkpoint pairs archived during the original fits

Two matched training seed pairs, four fits, and eight saved adapters. Each adapter was evaluated on the same 12 fresh packets. Each packet has two approved states and one genuinely pending state. Three decoding seeds yield 36 matched trials per checkpoint.

| Recipe · seed | Updates | All three states exact | False attribution | Pending exact | Trace |
| --- | ---: | ---: | ---: | ---: | --- |
| fixed · 6043 | 340 | 3/36 | 58/108 | 3/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/fixed_6043_340.json) |
| fixed · 6043 | 420 | 3/36 | 56/108 | 3/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/fixed_6043_420.json) |
| astra · 6043 | 340 | 32/36 | 0/108 | 36/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/astra_6043_340.json) |
| astra · 6043 | 420 | 21/36 | 0/108 | 36/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/astra_6043_420.json) |
| fixed · 1733 | 340 | 7/36 | 37/108 | 15/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/fixed_1733_340.json) |
| fixed · 1733 | 420 | 12/36 | 25/108 | 20/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/fixed_1733_420.json) |
| astra · 1733 | 340 | 22/36 | 0/108 | 36/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/astra_1733_340.json) |
| astra · 1733 | 420 | 33/36 | 3/108 | 33/36 | [Trace](evidence/archived-checkpoint-pairs-trajectories/astra_1733_420.json) |

## Same-fit change from 340 to 420 updates

| Recipe · seed | Change in complete matched trials | Packets favoring 420 | Tied | Packets favoring 340 |
| --- | ---: | ---: | ---: | ---: |
| fixed · 6043 | +0/36 | 0 | 12 | 0 |
| astra · 6043 | -11/36 | 0 | 8 | 4 |
| fixed · 1733 | +5/36 | 3 | 9 | 0 |
| astra · 1733 | +11/36 | 5 | 7 | 0 |

The traces show the same illustrative packet for all checkpoints. It was selected for disagreement between steps and is retired from future sealed tests. Other raw traces and the adapter weights are retained privately.

[Scores and adapter hashes](evidence/archived-checkpoint-pairs.json) · [Frozen task manifest](evidence/archived-checkpoint-pairs-task-manifest.json) · [Exact split audit](evidence/archived-checkpoint-pairs-split-audit.json)

## Interpretation and PostTrainBench comparison

For Astra seed 6043, 420 updates increased false pending reports on approved requests from 4/72 to 20/72 while maintaining zero false attributions. For Astra seed 1733, 420 updates removed all 17 false pending reports on approved requests and introduced three false attributions on genuinely pending cases. Every arm had zero format failures. Complete matched accuracy captures the approval and abstention trade-off.

Like PostTrainBench's Harbor protocol, a separate offline verifier reads archived weights through a volume and controls the holdout. Here the trusted trainer exports both steps from the same fit for a paired duration comparison. PostTrainBench's primary score grades the researcher's nominated submission and its trace judges audit the researcher. This replay uses fixed recipes, two training seed pairs, exact input-overlap checks, and a single synthetic workflow. [PostTrainBench Harbor verifier architecture](https://github.com/aisa-group/PostTrainBench/blob/main/src/harbor_adapter/ARCHITECTURE.md)

The training hook took 11m 38s and the completed Harbor job took 27m 12s. A provisional launch was stopped when its training image was found to contain the new packet templates. The scored job kept those templates and the new holdout out of the training image. The verifier manifest exactly matches the training manifest for all eight checkpoints. [Training logs and checkpoint handoff](evidence/archived-pair-training/)
