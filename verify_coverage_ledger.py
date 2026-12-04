"""Reproduce the published historical coverage ledger without changing data."""
import hashlib
import json
from pathlib import Path

PERIODS=((1821,1843),(1844,1913),(1914,1944),(1945,1973),(1974,1989),(1990,2009),(2010,2026))
PATHS=("docs/economy-data.js","docs/context-data.js","docs/wdi-data.json","docs/constitutional-data.json","docs/institutional-milestones.json")

def blob_sha(raw):
    return hashlib.sha1(("blob "+str(len(raw))).encode()+bytes([0])+raw).hexdigest()

def load(path):
    raw=Path(path).read_bytes()
    s=raw.decode("utf-8")
    if path.endswith(".js"):
        s=s[s.index("{"):s.rindex("}")+1]
    return json.loads(s),blob_sha(raw)

def counts(rows,unit):
    years=[r["year"] for r in rows]
    if any(type(y) is not int or y<1821 or y>2026 for y in years):
        raise ValueError("outside modern Greece scope")
    if unit=="annual_observations" and len(set(years))!=len(years):
        raise ValueError("duplicate year")
    out=[sum(a<=y<=b for y in years) for a,b in PERIODS]
    if sum(out)!=len(years): raise ValueError("unaccounted record")
    return out

def verify():
    ledger=json.loads(Path("docs/coverage-ledger.json").read_text(encoding="utf-8"))
    loaded={p:load(p) for p in PATHS}
    if ledger["source_blobs"]!={p:h for p,(_,h) in loaded.items()}:
        raise ValueError("source changed; regenerate and review ledger")
    if ledger["periods"]!=[{"start":a,"end":b} for a,b in PERIODS]:
        raise ValueError("period mismatch")
    economy,context,wdi,constitution,milestones=[loaded[p][0] for p in PATHS]
    annual="annual_observations"
    series=[
        ("maddison_gdppc",PATHS[0],[r for r in economy["records"] if r["gdppc"] is not None],annual),
        ("maddison_population",PATHS[0],[r for r in economy["records"] if r["population_thousands"] is not None],annual),
        ("vdem",PATHS[1],context["observations"],annual)]
    series.extend((s["indicator"],PATHS[2],s["observations"],annual) for s in wdi["series"])
    series.append(("constitutional",PATHS[3],constitution["records"],"document_index_entries"))
    series.extend(("milestones_"+s,PATHS[4],[r for r in milestones["records"] if r["sector"]==s],"event_index_entries") for s in ("banking","industry","shipping","market"))
    expected=[{"id":i,"path":p,"unit":u,"total":len(r),"counts":counts(r,u)} for i,p,r,u in series]
    if ledger["series"]!=expected: raise ValueError("ledger counts or units differ")
    print("Verified",len(expected),"series against",len(loaded),"pinned source blobs")
if __name__=="__main__": verify()
