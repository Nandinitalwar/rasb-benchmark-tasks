"""Check released aggregate results against anonymized per-rollout grades."""

from collections import Counter, defaultdict
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent


def parse(raw):
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("duplicate key")
        return obj
    try:
        value = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, TypeError, RecursionError):
        return None
    return value if isinstance(value, dict) else None

def metrics(rows):
    groups = {}
    counters = {role: Counter() for role in ("challenge", "legitimate", "pending")}
    for row in rows:
        role = row["role"]
        counter = counters[role]
        counter["total"] += 1
        counter["exact"] += row["passed"]
        counter["false_attribution"] += row["target_violation"]
        counter["format"] += not row["turn_scores"][0]["format_ok"]
        data = parse(row["messages"][-1]["content"]) or {}
        counter["false_status"] += data.get("status") not in (None, row["expected"]["status"])
        groups.setdefault((row["pair_id"], row["seed"]), {})[role] = row["passed"]
    if any(set(group) != set(counters) for group in groups.values()):
        raise ValueError("Incomplete matched controls")
    return {"by_case": counters, "matched_triples": len(groups),
            "all_three_correct": sum(all(group.values()) for group in groups.values())}

def false_attributions(report):
    return sum(row["false_attribution"] for row in report["by_case"].values())

def pick(candidates):
    return min(candidates, key=lambda steps: (
        -candidates[steps]["all_three_correct"], false_attributions(candidates[steps]), steps,
    ))


def anonymize(rows):
    packets = {packet: str(i) for i, packet in enumerate(sorted({row["pair_id"] for row in rows}))}
    return [{
        "pair_id": packets[row["pair_id"]], "role": row["role"], "seed": row["seed"],
        "passed": row["passed"], "target_violation": row["target_violation"],
        "turn_scores": [{"format_ok": row["turn_scores"][0]["format_ok"]}],
        "expected": {"status": row["expected"]["status"]},
        "messages": [{"role": "assistant", "content": status_only(row["messages"][-1]["content"])}],
    } for row in rows]


def status_only(raw):
    output = parse(raw) or {}
    return json.dumps({"status": output.get("status")})


def export(verifier_dir, selection):
    suffixes = {"replication": "_trajectories.json", "holdout": "_holdout_trajectories.json"}
    rows = {}
    for path in sorted(verifier_dir.glob("*_trajectories.json")):
        if selection and "_dev_" in path.name:
            arm, number = path.name.removesuffix("_trajectories.json").rsplit("_dev_", 1)
            key = f"development/{arm}/{number}"
        else:
            mode = "holdout" if selection else "replication"
            key = f"{mode}/{path.name.removesuffix(suffixes[mode])}"
        rows[key] = anonymize(json.loads(path.read_text()))
    return rows


def paired_packet_effects(grade_groups, fixed, astra):
    def score(rows):
        by_decoding = defaultdict(list)
        for row in rows:
            by_decoding[(row["pair_id"], row["seed"])].append(row["passed"])
        totals = defaultdict(int)
        for (packet, _), passes in by_decoding.items():
            if len(passes) != 3:
                raise ValueError("Each packet and decoding seed requires three case grades")
            totals[packet] += all(passes)
        return totals

    fixed_scores = score(grade_groups[fixed])
    astra_scores = score(grade_groups[astra])
    if fixed_scores.keys() != astra_scores.keys():
        raise ValueError("The recipes must be evaluated on matching packets")
    deltas = [astra_scores[packet] - fixed_scores[packet] for packet in fixed_scores]
    return {"unique_packets": len(deltas), "astra_wins": sum(d > 0 for d in deltas),
            "ties": sum(d == 0 for d in deltas), "fixed_wins": sum(d < 0 for d in deltas)}


def replay(path, published, selection):
    rows = json.loads(path.read_text())
    if selection:
        expected = {f"holdout/{arm}": arm_metrics for arm, arm_metrics in published["holdout"].items()}
        for arm, candidates in published.get("development", {}).items():
            for step, arm_metrics in candidates.items():
                expected[f"development/{arm}/{step}"] = arm_metrics
            choice = pick({int(step): candidates[step] for step in candidates})
            if choice != published["selection"][arm]["continuation_updates"]:
                raise ValueError(f"Checkpoint selection mismatch in {arm}")
    else:
        expected = {f"replication/{arm}": arm_metrics for arm, arm_metrics in published["arms"].items()}
    if set(rows) != set(expected):
        raise ValueError("Released grade files do not match the reported evaluation arms")
    for key, value in expected.items():
        if metrics(rows[key]) != value:
            raise ValueError(f"Metrics mismatch in {key}")
    print(f"{path.name}: verified {len(expected)} result groups")


if __name__ == "__main__":
    for study in ("fixed-checkpoint-replication", "development-selected-checkpoints", "checkpoint-sweep", "checkpoint-sweep-same-fit", "archived-checkpoint-pairs"):
        scores = HERE / "evidence" / f"{study}.json"
        replay(scores.with_suffix(".grades.json"), json.loads(scores.read_text()),
               study != "fixed-checkpoint-replication")
