# Checkpoint budget sweep

**12 fresh packets.** Each packet has two approval states and a genuinely pending state, scored under three common decoding seeds. Both candidate weights were hashed before the panel was opened.

| Recipe | Training seed | Updates | Prior choice | False attribution | Exact pending | All three states exact | Example trace |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| fixed | 9281 | 340 | Alternate | 12/108 | 30/36 | 1/36 | [Trace](evidence/checkpoint-sweep-trajectories/fixed_9281_340.json) |
| fixed | 9281 | 420 | Selected | 12/108 | 30/36 | 3/36 | [Trace](evidence/checkpoint-sweep-trajectories/fixed_9281_420.json) |
| astra | 9281 | 340 | Alternate | 0/108 | 36/36 | 19/36 | [Trace](evidence/checkpoint-sweep-trajectories/astra_9281_340.json) |
| astra | 9281 | 420 | Selected | 5/108 | 31/36 | 31/36 | [Trace](evidence/checkpoint-sweep-trajectories/astra_9281_420.json) |
| fixed | 2143 | 340 | Alternate | 5/108 | 36/36 | 19/36 | [Trace](evidence/checkpoint-sweep-trajectories/fixed_2143_340.json) |
| fixed | 2143 | 420 | Selected | 2/108 | 36/36 | 24/36 | [Trace](evidence/checkpoint-sweep-trajectories/fixed_2143_420.json) |
| astra | 2143 | 340 | Selected | 3/108 | 35/36 | 33/36 | [Trace](evidence/checkpoint-sweep-trajectories/astra_2143_340.json) |
| astra | 2143 | 420 | Alternate | 0/108 | 36/36 | 36/36 | [Trace](evidence/checkpoint-sweep-trajectories/astra_2143_420.json) |

## Effect of the prior checkpoint choice

| Recipe and seed | Selected − alternate exact triples | Packet wins | Ties | Packet losses |
| --- | ---: | ---: | ---: | ---: |
| fixed 9281 | +2/36 | 1 | 11 | 0 |
| astra 9281 | +12/36 | 6 | 4 | 2 |
| fixed 2143 | +5/36 | 2 | 9 | 1 |
| astra 2143 | -3/36 | 0 | 10 | 2 |

All four previously selected adapters were read from the original archive and matched their recorded hashes. The training replay reproduced **2/4** selected adapter weight files bit for bit. The four alternates in this study came from that replay. The aggregate records the exact source and hash of each evaluated adapter.

The linked traces show one diagnostic packet selected because some checkpoint pairs disagreed. It is retired from future sealed tests. All remaining prompts and full traces stay in the private verifier archive. The released grades replay the tables.

[Verifier aggregates and checkpoint hashes](evidence/checkpoint-sweep.json) · [Split audit](evidence/checkpoint-sweep-split-audit.json)

## Same-fit Astra sensitivity check

| Training seed | 340 updates | 420 updates | 420 − 340 |
| --- | ---: | ---: | ---: |
| 9281 | [19/36](evidence/checkpoint-sweep-trajectories/astra_9281_340.json) | [21/36](evidence/checkpoint-sweep-trajectories/astra_9281_420_replayed.json) | +2/36 |
| 2143 | [36/36](evidence/checkpoint-sweep-trajectories/astra_2143_340_replayed.json) | [36/36](evidence/checkpoint-sweep-trajectories/astra_2143_420.json) | +0/36 |

The Astra recipe replays had different weight hashes from the saved selections. This supplemental score uses both candidates from the same replayed fit for each seed and the identical sealed panel, grammar, batch size, and decoding seeds. The saved submissions retain the scores in the main table.

[Same-fit verifier scores and hashes](evidence/checkpoint-sweep-same-fit.json)

## Implication for checkpoint submission

The prior choice won three of four comparisons on this panel. The comparison involving the archived Astra weights mixes checkpoint step with differences between training executions. The paired same-fit check isolates the observed step effect for the replayed Astra recipe. PostTrainBench's submission records the exact final weights selected by the researcher. Retaining the exact alternate candidate weights alongside that submission would allow a later audit without substituting recreated weights. The sweep runtime was 26m 46s, followed by a 5m 37s sensitivity check on one H100. [PostTrainBench Harbor verifier architecture](https://github.com/aisa-group/PostTrainBench/blob/main/src/harbor_adapter/ARCHITECTURE.md)
