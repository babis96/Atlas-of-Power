import hashlib
import json
from pathlib import Path

REPAIRS = ("IAI-008", "IAI-017")

def activate(root):
    state = json.loads((root / "checkpoint.json").read_text())
    accepted = state.get("accepted", {})
    if not all(task in accepted for task in REPAIRS):
        return
    for task in REPAIRS:
        record = accepted[task]
        source = (root / "candidates" / (task + ".py.txt")).read_bytes()
        if record.get("provider") != "local" or record.get("qa") != "isolated-pass" or hashlib.sha256(source).hexdigest() != record["sha256"]:
            raise ValueError("Invalid repair receipt for " + task)
    (root / "trusted_specs.json").write_bytes((root / "next_tasks.json").read_bytes())
