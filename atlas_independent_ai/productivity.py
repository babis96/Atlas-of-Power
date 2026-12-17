"""Read-only operational metrics; no inference or credential access."""
import json
from collections import Counter
from engine import ROOT, eligible, now

def report(root=ROOT, instant=None):
    instant = instant or now()
    from backlog_registry import reconcile
    tasks = reconcile(root, json.loads((root / "backlog.json").read_text()))
    state = json.loads((root / "checkpoint.json").read_text())
    accepted = state.get("accepted", {})
    pending = [t["id"] for t in tasks if t["id"] not in accepted]
    events = state.get("events", [])
    local_ready = eligible("local", state, {"ATLAS_LOCAL_ONLY": "1"}, instant)
    return {
        "tasks": len(tasks),
        "accepted": len(tasks) - len(pending),
        "pending": pending,
        "local_ready": local_ready,
        "local_status": "complete" if not pending else ("ready" if local_ready else "budget-or-cooldown"),
        "retained_events": len(events),
        "completion_ratio": (len(tasks) - len(pending)) / len(tasks) if tasks else 1.0,
        "rolling_local_calls": sum(0 <= instant.timestamp() - t < 86400 for t in state.get("calls", {}).get("local", [])),
        "local_next_slot_utc": __import__("datetime").datetime.fromtimestamp(min(state.get("calls", {}).get("local", [instant.timestamp()]) or [instant.timestamp()]) + 86400, __import__("datetime").timezone.utc).isoformat() if not local_ready else None,
        "retained_status_counts": dict(Counter(e["status"] for e in events)),
        "accepted_by_provider": dict(Counter(accepted[t["id"]]["provider"] for t in tasks if t["id"] in accepted)),
    }

if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
