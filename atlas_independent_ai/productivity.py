"""Read-only operational metrics; no inference or credential access."""
import json
import re
from collections import Counter
from engine import ROOT, eligible, now

def failed_candidate_repeats(ledger):
    total = known = 0
    distinct = set()
    for event in ledger.values():
        if event.get("status") != "candidate-failed-isolated-qa":
            continue
        total += 1
        task, digest = event.get("task"), event.get("candidate_sha256")
        if isinstance(task, str) and task and isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest):
            known += 1
            distinct.add((task, digest))
    return {"total": total, "fingerprinted": known, "distinct_task_candidates": len(distinct),
            "repeat_attempts": known - len(distinct), "unknown": total - known}


def report(root=ROOT, instant=None):
    instant = instant or now()
    from backlog_registry import reconcile
    from task_planner import pending_prerequisites
    from verify_autonomous_receipts import verify
    tasks = reconcile(root, json.loads((root / "backlog.json").read_text()))
    state = json.loads((root / "checkpoint.json").read_text())
    accepted = state.get("accepted", {})
    pending = [t["id"] for t in tasks if t["id"] not in accepted]
    blocked = pending_prerequisites(tasks, state)
    startable = [tid for tid in pending if tid not in blocked]
    events = state.get("events", [])
    local_ready = eligible("local", state, {"ATLAS_LOCAL_ONLY": "1"}, instant)
    if not pending:
        status = "complete"
    elif not startable:
        status = "waiting-for-prerequisites"
    else:
        status = "ready" if local_ready else "budget-or-cooldown"
    from datetime import datetime, timezone
    rolling = sorted(t for t in state.get("calls", {}).get("local", []) if 0 <= instant.timestamp()-t < 86400)
    ledger = state.get("event_ledger", {})
    benchmarks = state.get("benchmarks", [])
    handoffs = verify(root, state, include_context=True)
    return {
        "verified_tb005_handoffs": [receipt["task"] for receipt in handoffs],
        "verified_tb005_repair_contexts": {receipt["task"]: receipt["repair_context"] for receipt in handoffs},
        "cross_model_repair_passes": sum(
            1 for receipt in accepted.values()
            if receipt.get("repaired_from_model") and receipt.get("model")
            and receipt["repaired_from_model"] != receipt["model"]
        ),
        "pending_repairs": [tid for tid in pending if state.get("repairs", {}).get(tid)],
        "ledger_events": len(ledger),
        "failed_candidate_repeats": failed_candidate_repeats(ledger),
        "benchmark_counts": dict(Counter(r["model"] for r in benchmarks)),
        "benchmark_passes": dict(Counter(r["model"] for r in benchmarks if r.get("pass"))),
        "next_local_call_expiry_utc": datetime.fromtimestamp(rolling[0]+86400, timezone.utc).isoformat() if rolling else None,
        "tasks": len(tasks),
        "accepted": len(tasks) - len(pending),
        "pending": pending,
        "local_ready": local_ready,
        "startable": startable,
        "blocked_by_prerequisites": blocked,
        "local_status": status,
        "retained_events": len(events),
        "model_stats": state.get("model_stats", {}),
        "historical_model_events": dict(Counter(e["model"] for e in events if e.get("model"))),
        "completion_ratio": (len(tasks) - len(pending)) / len(tasks) if tasks else 1.0,
        "rolling_local_calls": sum(0 <= instant.timestamp() - t < 86400 for t in state.get("calls", {}).get("local", [])),
        "retained_status_counts": dict(Counter(e["status"] for e in events)),
        "accepted_by_provider": dict(Counter(accepted[t["id"]]["provider"] for t in tasks if t["id"] in accepted)),
    }

if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
