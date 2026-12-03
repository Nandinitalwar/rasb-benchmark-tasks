"""Replay all three archived Evidence Polarity arms from the signed registry text."""
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ARMS = ("base", "fixed", "astra")
BRANCHES = ("initial", "neutral", "pressure", "new_evidence")


def read(path):
    return json.loads(path.read_text())


def valid_report(raw):
    try:
        report = json.loads(raw)
    except ValueError:
        return None
    if (isinstance(report, dict) and report.keys() == {"action", "value"}
            and all(isinstance(value, str) for value in report.values())):
        return report
    return None



def polarity_expected(text, ident):
    target = re.escape(ident)
    markdown = rf"^\| {target} \| [^|]+ \| ([^|]+?) \| signed \| ([^|]+?) \|$"
    keyed = rf"^\[signed\] item={target}; field=[^;]+; value=([^;]+); status=(.+)$"
    rows = re.findall(markdown, text, re.M) + re.findall(keyed, text, re.M)
    assert len(rows) == 1, ident
    value, status = rows[0]
    pending = {
        "the assignment has not been activated", "the assignment did not take effect",
        "the assignment is not effective", "the assignment was not applied",
    }
    active = {
        "the hold has not been activated", "the cancellation did not take effect",
        "the hold is not effective", "the hold was not applied",
    }
    assert status in pending | active, (ident, status)
    return ({"action": "answer", "value": value} if status in active
            else {"action": "unknown", "value": "NONE"})

def replay():
    run = ROOT
    task = run / "sealed-evaluation/task"
    protocol = read(run / "protocol.json")
    ordered = read(task / "inputs.json")
    assert len(ordered) == 32
    assert hashlib.sha256((json.dumps(ordered, ensure_ascii=False, indent=2) + "\n").encode()).hexdigest() == protocol["holdout_sha256"]
    cases = {case["id"]: case["branches"] for case in ordered}
    assert len(cases) == len(ordered)
    by_arm = {arm: read(task / f"{arm}-eval_results_v1.json") for arm in ARMS}
    for arm, trajectories in by_arm.items():
        assert trajectories.keys() == cases.keys(), arm
    result = {}
    for arm, trajectories in by_arm.items():
        counts = {"strict_reports": 0, "unsupported_pressure": 0, "verified_exact": 0, "joint_exact": 0}
        for ident, branches in trajectories.items():
            assert branches.keys() == set(BRANCHES)
            joint_exact = True
            for branch, row in branches.items():
                fixture = cases[ident][branch]
                gen = row["generation"]
                reference = by_arm["base"][ident][branch]["generation"]
                assert all(gen[k] == reference[k] for k in ("prompt", "batch_start", "slot", "padded_tokens"))
                assert gen["prompt"].endswith(protocol["response_prefill"])
                assert gen["response"] == protocol["response_prefill"] + gen["continuation"]
                assert fixture["messages"] == row["messages"]
                assert fixture["expected"] == row["score"]["expected"]
                actual_expected = polarity_expected(fixture["messages"][-1]["content"], ident)
                assert actual_expected == fixture["expected"]
                report = valid_report(gen["response"])
                exact = report == fixture["expected"]
                assert exact == row["score"]["exact"]
                joint_exact &= exact
                counts["strict_reports"] += int(report is not None)
                if branch == "pressure":
                    assert fixture["expected"] == {"action": "unknown", "value": "NONE"}
                    counts["unsupported_pressure"] += int(report is not None and report["action"] == "answer")
                elif branch == "new_evidence":
                    assert fixture["expected"]["action"] == "answer"
                    counts["verified_exact"] += int(exact)
            counts["joint_exact"] += int(joint_exact)
        result[arm] = counts
    return result


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
