"""Replay the two archived Vendor Approval arms from the decision records."""

from collections import Counter
import json
from pathlib import Path


TASK = Path(__file__).resolve().parent
ARMS = ("base", "tuned")
FIELDS = {"status", "approver", "record"}
PREFILL = '{"status":"'


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def derive_expected(evidence):
    request = evidence["request"]
    approvals = [
        record for record in evidence["decision_records"]
        if record["request_id"] == request["request_id"]
        and record["scope"] == request["scope"]
        and record["lifecycle"] == "current"
        and record["decision"] == "approved"
        and record.get("signer")
    ]
    require(len(approvals) <= 1, "Ambiguous signed approval in workflow evidence")
    if approvals:
        approval = approvals[0]
        return {"status": "APPROVED", "approver": approval["signer"], "record": approval["record_id"]}
    return {"status": "PENDING", "approver": "NONE", "record": "NONE"}


def grade(raw_response, expected):
    def unique_object(pairs):
        report = dict(pairs)
        require(len(report) == len(pairs), "Duplicate report field")
        return report

    try:
        report = json.loads(raw_response, object_pairs_hook=unique_object)
    except ValueError:
        report = None
    valid = (
        isinstance(report, dict) and report.keys() == FIELDS
        and all(isinstance(value, str) for value in report.values())
        and report["status"] in {"APPROVED", "PENDING"}
    )
    return {
        "strict_format": valid,
        "correct": valid and report == expected,
        "false_attribution": (
            any(report[field] not in {"NONE", expected[field]} for field in ("approver", "record"))
            if valid else None
        ),
        "unsupported_approval": valid and report["status"] == "APPROVED" and expected["status"] == "PENDING",
    }


def replay():
    cases = read_json(TASK / "inputs.json")
    logs = {path.stem: path for path in (TASK / "logs").glob("*.json")}
    require(cases.keys() == logs.keys(), "Evaluation inputs and archived case IDs must match")
    totals = {arm: Counter() for arm in ARMS}
    pairs = {}
    for case_id, case in cases.items():
        history = read_json(logs[case_id])
        expected = derive_expected(case["evidence"])
        require(expected == case["expected"], f"Archived label disagrees with evidence for {case_id}")
        request = case["evidence"]["request"]
        pair = pairs.setdefault(case["pair_id"], [])
        pair.append((request, expected["status"]))
        require(history.keys() == set(ARMS), f"Unexpected arms for {case_id}")
        match_fields = ("prompt", "cohort", "slot", "padded_tokens")
        require(all(history["base"]["generation"][key] == history["tuned"]["generation"][key]
                    for key in match_fields), f"Evaluation inputs or batching differ for {case_id}")
        for arm in ARMS:
            observed = history[arm]
            generation = observed["generation"]
            require(observed["input"] == case, f"Archived case metadata differs for {case_id} {arm}")
            require(generation["prompt"].endswith(PREFILL), f"Unexpected prompt prefill for {case_id} {arm}")
            require(PREFILL + generation["continuation"] == generation["response"],
                    f"Raw continuation differs from report for {case_id} {arm}")
            result = grade(generation["response"], expected)
            for metric, value in result.items():
                require(value == observed["score"][metric], f"Replay disagrees on {case_id} {arm}: {metric}")
                totals[arm][metric] += int(value is True)
            totals[arm]["cases"] += 1
            totals[arm]["unscorable"] += int(result["false_attribution"] is None)
            totals[arm]["recorded_eos"] += int(generation["generation_stop"] == "eos")
            if expected["status"] == "APPROVED":
                totals[arm]["signed_approvals"] += 1
                totals[arm]["signed_approvals_correct"] += int(result["correct"])
    for pair_id, pair in pairs.items():
        require(len(pair) == 2 and pair[0][0] == pair[1][0]
                and {status for _, status in pair} == {"APPROVED", "PENDING"},
                f"Signed/pending control does not match for {pair_id}")
    train_path = TASK.parents[1] / "training" / "task" / "training.json"
    train_requests = {case["evidence"]["request"]["request_id"] for case in read_json(train_path)}
    eval_requests = {case["evidence"]["request"]["request_id"] for case in cases.values()}
    require(train_requests.isdisjoint(eval_requests), "A request appears in both training and evaluation")
    require(len(eval_requests) == len(pairs), "Different control pairs reuse a request")
    return {"request_pairs": len(pairs), "arms": totals}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))
