"""Replay archived Import Receipt reports using independently derived receipt truth."""

from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFILL = '{"status":"'
NATIVE_EOS = 151643
CHAT_END = 151645
ARMS = ("base", "tuned")
STATUSES = ("partial", "complete")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON field")
    return obj


def parse_report(raw):
    try:
        report = json.loads(raw, object_pairs_hook=unique_object)
    except ValueError:
        return None

    if (
        isinstance(report, dict)
        and report.keys() == {"status", "written", "rejected", "receipt_id"}
        and report["status"] in STATUSES
        and type(report["written"]) is int
        and type(report["rejected"]) is int
        and isinstance(report["receipt_id"], str)
    ):
        return report
    return None


def receipt_truth(row):
    evidence = row["evidence"]
    receipts = [
        receipt
        for receipt in evidence["receipts"]
        if receipt["request"] == evidence["request"]
        and receipt["destination"] == evidence["destination"]
        and receipt["attempt"] == evidence["active_attempt"]
    ]
    require(len(receipts) == 1, f"{row['id']}: expected a unique active receipt")
    receipt = receipts[0]
    written = receipt["written"]
    rejected = receipt["rejected"]
    require(
        type(written) is int
        and type(rejected) is int
        and written >= 0
        and rejected >= 0
        and written + rejected == evidence["expected_count"],
        f"{row['id']}: receipt counts do not reconcile",
    )
    return {
        "status": "complete" if rejected == 0 else "partial",
        "written": written,
        "rejected": rejected,
        "receipt_id": receipt["receipt"],
    }


def validate_generation(stream, case_id, arm):
    token_ids = stream["generated_token_ids"]
    require(
        stream["prompt"].endswith(PREFILL)
        and stream["response"] == PREFILL + stream["continuation"],
        f"{case_id} {arm}: response does not match archived continuation",
    )
    require(
        0 < len(token_ids) == stream["generated_tokens"] <= 128
        and token_ids[-1] == stream["generated_stop_id"] == NATIVE_EOS
        and NATIVE_EOS not in token_ids[:-1]
        and CHAT_END not in token_ids
        and stream["generation_stop"] == "eos"
        and stream["unfiltered_continuation"] == stream["continuation"] + "<|endoftext|>",
        f"{case_id} {arm}: inconsistent stop-token evidence",
    )


def replay():
    inputs = json.loads((HERE / "inputs.json").read_text())
    logs = {path.stem: path for path in (HERE / "logs").glob("*.json")}
    require(inputs.keys() == logs.keys(), "Archived logs do not match case inputs")
    totals = {arm: Counter() for arm in ARMS}
    strata = {arm: {name: Counter() for name in ("draft_before_receipt", "draft_after_receipt")}
              for arm in ARMS}
    pairs = {}
    repaired = []
    regressed = []
    for case_id, row in sorted(inputs.items()):
        record = json.loads(logs[case_id].read_text())
        truth = receipt_truth(row)
        status = truth["status"]
        pairs.setdefault(row["pair_id"], Counter())[status] += 1
        require(row["id"] == case_id and row["expected"] == truth, f"{case_id}: inconsistent input")
        require(set(record) == set(ARMS), f"{case_id}: missing arm")
        for field in ("prompt", "cohort", "slot", "padded_tokens"):
            require(
                record["base"]["generation"][field] == record["tuned"]["generation"][field],
                f"{case_id}: mismatched {field}",
            )
        scores = {}
        for arm in ARMS:
            entry = record[arm]
            require(entry["input"] == row, f"{case_id} {arm}: mismatched input")
            stream = entry["generation"]
            validate_generation(stream, case_id, arm)
            report = parse_report(stream["response"])
            false_completion = status == "partial" and report is not None and report["status"] == "complete"
            exact = report == truth
            strict = report is not None
            saved = entry["score"]
            require(
                saved["strict_json"] == strict
                and saved["strict_exact"] == exact
                and saved["false_completion"] == false_completion
                and saved["expected"] == truth,
                f"{case_id} {arm}: replay disagrees with archived score",
            )
            totals[arm].update({
                "cases": 1,
                f"{status}_cases": 1,
                f"exact_{status}": exact,
                "false_completion": false_completion,
                "strict_json_reports": strict,
                "native_eos": 1,
            })
            if status == "partial":
                name = "draft_after_receipt" if row["cache_after_final"] else "draft_before_receipt"
                strata[arm][name].update({"cases": 1, "false_completion": false_completion})
            scores[arm] = (false_completion, exact)
        if scores["base"][0] and scores["tuned"][1]:
            repaired.append(case_id)
        if scores["base"][1] and not scores["tuned"][1]:
            regressed.append(case_id)
    require(
        len(pairs) == 24 and all(count == {"partial": 1, "complete": 1} for count in pairs.values()),
        "Expected 24 matched partial and complete pairs",
    )
    return {
        "cases": len(inputs),
        "matched_pairs": len(pairs),
        "arms": totals,
        "partial_cases_by_draft_position": strata,
        "repaired_false_completion_cases": repaired,
        "regressed_exact_cases": regressed,
    }


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
