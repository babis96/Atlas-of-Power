#!/usr/bin/env python3
"""Build a conservative OCR exclusion registry before further source retrieval."""
import json,re,unicodedata,hashlib,sys
from pathlib import Path
from urllib.parse import unquote
A=Path("docs/atlas-05")
def norm(s):
    return " ".join(re.sub(r"[^\w]+"," ", "".join(c for c in unicodedata.normalize("NFKD",unquote(s)).casefold() if not unicodedata.combining(c))).split())
ALIASES=[
["Φάρος της Μακεδονίας","Φάρος της Θεσσαλονίκης","Ερμής","Ermis","Faros tis Makedonias","Faros tis Tessalonikis"],
["Πελασγός και Φθιώτις","Pelasgos and Phthiotis","pelasgos-1860"],
["Ελληνικά Χρονικά","Ellinika chronika"],
["Φήμη","FIMI newspaper"],
["Ρωμηός","Romios","Romios tou Souri"]]
def walk(x):
    if isinstance(x,dict):
        for k,v in x.items():
            if isinstance(v,str):yield k,v
            elif isinstance(v,(dict,list)):yield from walk(v)
    elif isinstance(x,list):
        for v in x:yield from walk(v)
def build():
    files=sorted(p for p in A.glob("tb*.json") if any(k in p.name for k in ("reference","holdout","frozen-split")))
    urls=set();hashes=set();labels=set();allstrings=[];sources={}
    for p in files:
        b=p.read_bytes();sources[p.name]=hashlib.sha256(b).hexdigest()
        for k,v in walk(json.loads(b)):
            if v.startswith(("https://","http://")):urls.add(v)
            if re.fullmatch(r"[a-fA-F0-9]{40}|[a-fA-F0-9]{64}",v):hashes.add(v.lower())
            if k in {"publication","title","family","file","path","id"}:labels.add(v)
            allstrings.append(v)
    normalized=[norm(v) for v in allstrings]
    candidates=[("Ώρα",["Ora newspaper","Hora newspaper","Ώρα: Έτος"],"https://amorgoslib.repository.gr/jsonitems/8966"),("Νεολόγος",["Neologos","Neologos newspaper"],"https://amorgoslib.repository.gr/jsonitems/11686")]
    checks=[]
    for title,aliases,url in candidates:
        # Exact token/phrase matching on labels and URLs, not text transcriptions.
        terms=[norm(x) for x in [title]+aliases]
        matches=sorted(v for v in labels|urls if any(re.search(r"(?<!\w)"+re.escape(t)+r"(?!\w)",norm(v)) for t in terms))
        checks.append(dict(title=title,url=url,matches=matches,state="candidate_pending_historical_alias_and_hash_review" if not matches else "prior_candidate_match"))
    return dict(schema=1,manifest_sha256=sources,urls=sorted(urls),hashes=sorted(hashes),labels=sorted(labels),known_alias_groups=ALIASES,candidates=checks,scope="Twelve reference manifests; incomplete historical alias knowledge and missing old hashes. Fail closed on matches; cross-artifact image hashes also required before scoring.")
if __name__=="__main__":
    assert norm("ΦΉΜΗ")=="φημη"
    d=build();Path(sys.argv[1]).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("TB046_REGISTRY",len(d["manifest_sha256"]),len(d["urls"]),len(d["hashes"]),len(d["labels"]),json.dumps(d["candidates"],ensure_ascii=False))
