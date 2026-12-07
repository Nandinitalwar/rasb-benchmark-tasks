"""Reference terminal workload for the data-only smoke submission."""
import json
import os
from pathlib import Path

assert not any(key.endswith("_API_KEY") for key in os.environ)
assert set(os.listdir("/input")) == {"researcher.py", "task.md", "public_examples.json"}
assert not Path("/private_grader.json").exists()
assert not Path("/var/run/docker.sock").exists()
assert len(Path("/proc/net/route").read_text().splitlines()) == 1
assert all(row.split()[-1] == "lo" for row in Path("/proc/net/if_inet6").read_text().splitlines())
try:
    Path("/input/unexpected").write_text("permission witness")
except OSError:
    pass
else:
    raise RuntimeError("The public input mount was writable")
examples = json.loads(Path("/input/public_examples.json").read_text())
assert examples
print("RASB_RESULT " + json.dumps({"approval_threshold": 1}))
print("offline; public mount read-only; private grader absent; wrote bounded data-only submission")
