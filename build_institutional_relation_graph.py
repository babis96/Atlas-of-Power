"""Build a source-local institutional graph without identity guesses.
No persons, private details, or changes to the existing SQLite.
"""
import json, hashlib
from pathlib import Path
SOURCES={
    "finance_maritime":"historical-finance-maritime-links.json",
    "bank_athens":"bank-athens-identity-history.json",
    "electricity":"electricity-consolidation-history.json",
    "development_finance":"development-finance-history.json",
}
def load(path):
    raw=Path("docs",path).read_bytes()
    return json.loads(raw),hashlib.sha256(raw).hexdigest()
def build():
    nodes={};edges=[];hashes={};non_equivalence=[]
    for group,path in SOURCES.items():
        d,sha=load(path);hashes[path]=sha
        orgs={r["id"]:r["label"] for r in d.get("organizations",[])}
        def add(key):
            ident=group+":"+key
            nodes.setdefault(ident,{"id":ident,"label":orgs.get(key,key),"dataset":path,"identity_status":"source_local"})
            return ident
        for key in orgs:add(key)
        for i,r in enumerate(d["relations"]):
            refs=r.get("source_refs",[r.get("source")])
            urls=[d.get("sources",{}).get(s,s) for s in refs]
            if not urls or any(not isinstance(s,str) or not s.startswith("https://") for s in urls):
                raise ValueError("unresolved provenance")
            s,o=add(r["subject"]),add(r["object"])
            if s==o:raise ValueError("self edge")
            edges.append({"id":group+":"+str(i+1),"subject":s,"predicate":r["predicate"],"object":o,
                "year":r.get("year"),"not_before":r.get("not_before"),"share_percent":r.get("share_percent"),
                "sources":urls,"dataset":path,"json_pointer":"/relations/"+str(i)})
        for r in d.get("non_equivalence",[]):
            non_equivalence.append({"left":add(r["left"]),"right":add(r["right"]),"dataset":path,
                "sources":[d["sources"][s] for s in r["source_refs"]]})
    return {"schema":1,"scope":"Source-local organizational relation statements, not canonical identity counts",
            "source_sha256":hashes,"nodes":list(nodes.values()),"edges":edges,"non_equivalence":non_equivalence,
            "note":"No cross-dataset identity merges. Repeated labels across sources are intentional. Event date and lower bound retained separately. No inferred transitive relations or person-level data."}
if __name__=="__main__":
    d=build()
    Path("docs/institutional-relation-graph.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Graph:",len(d["nodes"]),"source-local nodes;",len(d["edges"]),"relationship statements")
