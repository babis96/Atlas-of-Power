"""Select pending Atlas tasks, alternating repairs with other work."""
from collections import Counter, deque
from event_ledger import migrate


def plan(backlog, state):
    events = migrate(state).get("event_ledger", {}).values()
    attempts = Counter()
    latest = None
    for event in events:
        if not event.get("task"):
            continue
        attempts[event["task"]] += 1
        if latest is None or event.get("at", "") > latest.get("at", ""):
            latest = event

    repairs = deque()
    other = deque()
    for task in sorted(backlog, key=lambda item: attempts[item["id"]]):
        tid = task["id"]
        if tid in state.get("accepted", {}):
            continue
        queue = repairs if state.get("repairs", {}).get(tid) else other
        queue.append(task)

    first, second = repairs, other
    if latest and latest.get("role") == "repair":
        first, second = other, repairs
    ordered = []
    while first or second:
        if first:
            ordered.append(first.popleft())
        if second:
            ordered.append(second.popleft())
    return ordered
