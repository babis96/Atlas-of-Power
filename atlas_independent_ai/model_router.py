"""Model-level routing and persistent aggregate metrics; no network access."""
def rank_models(models, state):
    stats = state.get("model_stats", {})
    def score(model):
        row = stats.get(model, {})
        n = row.get("attempts", 0)
        return (-(row.get("passed", 0) + 1)/(n + 2), n, model)
    return sorted(set(models), key=score)

def record_model(state, event):
    model = event.get("model")
    if not model:
        return
    row = state.setdefault("model_stats", {}).setdefault(model, {"attempts":0,"passed":0,"statuses":{}})
    row["attempts"] += 1
    status = event["status"]
    row["passed"] += int(status == "candidate-pass")
    row["statuses"][status] = row["statuses"].get(status, 0) + 1


def rebuild_stats(state):
    from event_ledger import migrate, merge_ledgers
    migrate(state)
    ledger=merge_ledgers({},state["event_ledger"])
    fresh={}
    for event in ledger.values():
        record_model(fresh,event)
    state["model_stats"]=fresh.get("model_stats",{})
    return state["model_stats"]
