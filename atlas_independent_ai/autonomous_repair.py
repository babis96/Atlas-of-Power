"""Choose a pending original repair and a different verified local model."""
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from engine import ROOT
from model_router import rank_models

MODELS = {"3b": "qwen2.5-coder-3b-instruct-q4_k_m", "granite": "granite-3.3-2b-instruct-q4_k_m",
          "deepseek": "deepseek-coder-1.3b-instruct-q4_k_m", "7b": "qwen2.5-coder-7b-instruct-q4_k_m"}
COHORT = {"IAI-005", "IAI-006", "IAI-007", "IAI-014", "IAI-015"}


def choices(state):
    if any(r.get("provider") == "local" and r.get("qa") == "isolated-pass" and r.get("repaired_from_model")
           and r["model"] != r["repaired_from_model"] for tid, r in state.get("accepted", {}).items() if tid in COHORT):
        return []
    result = []
    for tid, repair in state.get("repairs", {}).items():
        if tid not in COHORT or tid in state.get("accepted", {}):
            continue
        failures = [e for e in state.get("event_ledger", {}).values()
                    if e.get("task") == tid and e.get("status") == "candidate-failed-isolated-qa"
                    and e.get("failed_checks") == repair["checks"]]
        authors = {e.get("model") for e in failures}
        author = repair.get("model") or (authors.pop() if len(authors) == 1 else None)
        if author:
            result.append((tid, author))
    return result


def available_models(state, author, instant):
    cutoff = instant - timedelta(days=1)
    truncated = Counter()
    for event in state.get("event_ledger", {}).values():
        if event.get("provider") == "local" and event.get("status") == "finish-length":
            try:
                at = datetime.fromisoformat(event["at"])
                if cutoff < at <= instant and event.get("model") in MODELS.values():
                    truncated[event["model"]] += 1
            except (KeyError, ValueError, TypeError):
                continue
    return rank_models([m for m in MODELS.values() if m != author and truncated[m] < 2], state)


def rank_for_repairs(state, repairs, instant):
    coverage = Counter()
    for _, author in repairs:
        coverage.update(available_models(state, author, instant))
    return sorted(rank_models(coverage, state), key=lambda model: -coverage[model])


def normal_variant(state, instant):
    counts = Counter(row["model"] for row in state.get("benchmarks", []))
    last_work = {}
    for event in state.get("event_ledger", {}).values():
        model = event.get("model")
        if event.get("provider") != "local" or model not in MODELS.values():
            continue
        try:
            age = datetime.fromisoformat(event["at"]).timestamp()
        except (KeyError, ValueError, TypeError):
            continue
        if age <= instant.timestamp():
            last_work[model] = max(last_work.get(model, 0), age)
    order = list(MODELS)
    offset = int(instant.timestamp()) // 10800 % len(order)
    order = order[offset:] + order[:offset]
    nontruncated = set(available_models(state, None, instant))
    return min(order, key=lambda variant: (MODELS[variant] not in nontruncated,
                                           counts[MODELS[variant]], last_work.get(MODELS[variant], 0)))


if __name__ == "__main__":
    state = json.loads((ROOT / "checkpoint.json").read_text())
    repairs = choices(state)
    for model in rank_for_repairs(state, repairs, datetime.now(timezone.utc)):
        print(next(k for k, v in MODELS.items() if v == model))
