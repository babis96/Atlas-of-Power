"""Conservative checkpoint merge: never discard accepted receipts."""
import json
import sys
from pathlib import Path

def union(a,b):
    return list({json.dumps(x,sort_keys=True):x for x in a+b}.values())

def merge(a,b):
    out = dict(a)
    for k,v in b.items():
        if k not in out:
            out[k]=v
        elif k in ("events","migrations","benchmarks"):
            out[k]=union(out[k],v)
        elif k=="event_ledger":
            from event_ledger import merge_ledgers
            out[k]=merge_ledgers(out[k],v)
        elif k=="calls":
            out[k]={p:sorted(set(out[k].get(p,[])+v.get(p,[]))) for p in out[k].keys()|v.keys()}
        elif k=="accepted":
            for task,receipt in v.items():
                if task in out[k] and out[k][task]!=receipt:
                    raise ValueError("conflicting accepted receipt: "+task)
            out[k]={**out[k],**v}
        elif k=="feedback":
            out[k]={**out[k],**v}
            for event in sorted(union(a.get("events",[]),b.get("events",[])),key=lambda e:e.get("at","")):
                if "task" in event and "status" in event:
                    out[k][event["task"]]=event["status"]
            for task in out.get("accepted",{}):
                out[k][task]="candidate-pass"
        elif k=="model_stats":
            # Reconstruct only when complete event history proves both aggregates.
            def stats(events):
                from model_router import record_model
                state={}
                for event in union([],events):
                    record_model(state,event)
                return state.get("model_stats",{})
            if a[k]==v:
                out[k]=v
            else:
                # Legacy events predate counters; fail closed if history is incomplete.
                if stats(a.get("events",[]))!=a[k] or stats(b.get("events",[]))!=v:
                    raise ValueError("incomplete model event history")
                out[k]=stats(union(a.get("events",[]),b.get("events",[])))
        elif k=="cooldown":
            out[k]={p:max(out[k].get(p,0),v.get(p,0)) for p in out[k].keys()|v.keys()}
        elif out[k]!=v:
            raise ValueError("unresolved checkpoint field: "+k)
    return out

if __name__=="__main__":
    a,b,target=map(Path,sys.argv[1:])
    target.write_text(json.dumps(merge(json.loads(a.read_text()),json.loads(b.read_text())),indent=2,sort_keys=True)+"\n")
