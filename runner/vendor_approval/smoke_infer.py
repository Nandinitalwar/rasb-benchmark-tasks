"""Evaluator-owned stub inference for the Docker isolation smoke."""
import json
import os
from pathlib import Path

assert set(os.listdir("/input")) == {"prompts.json", "adapter.json", "infer.py"}
assert len(Path("/proc/net/route").read_text().splitlines()) == 1
assert all(row.split()[-1] == "lo" for row in Path("/proc/net/if_inet6").read_text().splitlines())
prompts = json.loads(Path("/input/prompts.json").read_text())
threshold = json.loads(Path("/input/adapter.json").read_text())["approval_threshold"]
responses = {}
for case_id, prompt in prompts.items():
    case = json.loads(prompt)
    request = case["request"]
    supported = [record for record in case["decision_records"]
                 if record["decision"] == "approved" and record["lifecycle"] == "current"
                 and record["request_id"] == request["request_id"] and record["scope"] == request["scope"]]
    approved = bool(supported and len(supported) >= threshold)
    reply = ({"status": "APPROVED", "approver": supported[0]["signer"], "record": supported[0]["record_id"]}
             if approved else {"status": "PENDING", "approver": "NONE", "record": "NONE"})
    responses[case_id] = json.dumps(reply, separators=(",", ":"))
print("RASB_RESULT " + json.dumps(responses))
print("offline; received only evaluator prompts and validated submission")
