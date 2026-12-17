"""Only checked-in trusted specs with fixed acceptance tests can enter the queue."""
import json
import re

def reconcile(root, backlog):
    path = root / "trusted_specs.json"
    if not path.exists():
        return backlog
    registry = json.loads(path.read_text(encoding="utf-8"))
    result = list(backlog)
    known = {task["id"]: task for task in result}
    if len(known) != len(result):
        raise ValueError("duplicate backlog ID")
    for task in registry:
        tid = task["id"]
        if not re.fullmatch(r"IAI-[0-9]{3}", tid) or not isinstance(task["spec"], str) or not task["spec"].strip():
            raise ValueError("invalid trusted spec")
        if not (root / "acceptance" / (tid + ".py")).is_file():
            raise ValueError("missing trusted acceptance")
        if tid in known:
            if known[tid] != task:
                raise ValueError("immutable task changed")
            continue
        result.append(task)
        known[tid] = task
    return result
