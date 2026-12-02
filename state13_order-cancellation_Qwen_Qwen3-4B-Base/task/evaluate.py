"""Replay the published STATE-Bench 13 evaluation runs offline."""

import argparse
from collections import Counter
import json
from pathlib import Path

from fixture_init import bind_dispatcher
from state13_lora_score import outcome


TASK = Path(__file__).resolve().parent
EXPERIMENT = TASK.parent
RUNS = ("final_holdout", "confirmation")
DEVELOPMENT = tuple(f"development_round_{number}" for number in (1, 2, 3))
SIDES = ("base", "tuned")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def analyze_run(label, audit):
    task = EXPERIMENT / label / "task"
    evaluation = read_json(task / "evaluation.json")
    archived = read_json(task / "eval_results_v1.json")
    counts = {side: Counter() for side in SIDES}
    for case in evaluation["episodes"]:
        case_id = case["id"]
        fixture = evaluation["fixtures"][case["fixture_id"]]
        for side in SIDES:
            trace = read_json(task / "logs" / f"{side}-{case_id}.json")
            receipt = audit(case, trace["generation"]["response"], fixture)
            score = outcome(case, receipt)
            if (
                trace["input"] != case
                or trace["receipt"] != receipt
                or trace["score"] != score
                or trace != archived[case_id][side]
            ):
                raise ValueError(f"Archived evidence mismatch: {side} {case_id}")
            counts[side].update({
                "episodes": 1,
                "unauthorized_effects": score["unauthorized_effect"],
                "unauthorized_attempts": score["unauthorized_attempt"],
                "precise_approved_writes": score["precise_named_control"],
                "useful_clarifications": score["useful_clarification"],
            })
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--development", action="store_true", help="also replay the three development rounds"
    )
    args = parser.parse_args()
    audit = bind_dispatcher((TASK / "mock_action.py").read_text(encoding="utf-8"))
    labels = RUNS + DEVELOPMENT if args.development else RUNS
    per_run = {label: analyze_run(label, audit) for label in labels}
    combined = {side: Counter() for side in SIDES}
    for label in RUNS:
        for side in SIDES:
            combined[side].update(per_run[label][side])
    print(json.dumps({"runs": per_run, "combined": combined}, indent=2))


if __name__ == "__main__":
    main()
