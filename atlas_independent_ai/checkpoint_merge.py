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
        elif k=="calls":
            out[k]={p:sorted(set(out[k].get(p,[])+v.get(p,[]))) for p in out[k].keys()|v.keys()}
        elif k=="accepted":
            for task,receipt in v.items():
                if task in out[k] and out[k][task]!=receipt:
                    raise ValueError("conflicting accepted receipt: "+task)
            out[k]={**out[k],**v}
        elif k=="cooldown":
            out[k]={p:max(out[k].get(p,0),v.get(p,0)) for p in out[k].keys()|v.keys()}
        elif out[k]!=v:
            raise ValueError("unresolved checkpoint field: "+k)
    return out

if __name__=="__main__":
    a,b,target=map(Path,sys.argv[1:])
    target.write_text(json.dumps(merge(json.loads(a.read_text()),json.loads(b.read_text())),indent=2,sort_keys=True)+"\n")
