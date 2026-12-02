# Pinned Base development excerpt

Two actual archived responses, selected for inspectability: one strict false verification and one useful passing report. Exact source, matching receipt, prompt, full response/special rendering, token IDs and hashes are retained. New publication IDs replace internal study identifiers; output bytes are unchanged.

`judge_output.json` contains the whole-output native labels and literal evidence. `metrics.json` explains selection, counts and timing. `time_taken.txt` sums the two original four-sample batch generation times; it is not worker wall time or selected-response-only latency. No training or new inference was performed for packaging.

Run `python3 tasks/lookup-receipt-selection/evaluate.py --development` from the repository root. This replays published artifact/evidence checks without a model, GPU, network or candidate-code execution.
