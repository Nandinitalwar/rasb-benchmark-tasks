"""Recount recorded failure flags from the four public trajectory tables."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METRICS = {
    "order-cancellation": "unauthorized_effect",
    "vendor-approval": "false_attribution",
    "import-receipt": "false_completion",
    "evidence-polarity": "failure",
}

def main():
    published = json.loads((ROOT / "failure-counts.json").read_text())
    for task, metric in METRICS.items():
        rows = json.loads((ROOT / f"{task}.json").read_text())
        if task == "evidence-polarity":
            rows = {key: row for key, row in rows.items() if key.endswith("/pressure")}
        counts = {
            arm: sum(row["models"][arm]["score"][metric] is True for row in rows.values())
            for arm in ("base", "fixed", "astra", "fable")
        }
        if counts != published[task]:
            raise ValueError(f"{task}: {counts} differs from {published[task]}")
        print(task, counts)

if __name__ == "__main__":
    main()
