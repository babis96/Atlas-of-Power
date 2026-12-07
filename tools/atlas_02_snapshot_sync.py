#!/usr/bin/env python3
"""Read-only pinned snapshot audit; stage an exact QA-certified historical refresh separately."""
import argparse, hashlib, json, pathlib, re, subprocess, urllib.request
from urllib.parse import urlparse
ROOT=pathlib.Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs"
REPO="babis96/Atlas-of-Power"
def read(path): return json.loads(path.read_text(encoding="utf-8"))
def blob(data): return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def git_show(ref,path):
    if not re.fullmatch(r"[a-f0-9]{40}",ref): raise ValueError("exact commit required")
    if not path or path.startswith("/") or ".." in pathlib.PurePosixPath(path).parts: raise ValueError("unsafe path")
    return subprocess.check_output(["git","show",ref+":"+path],cwd=ROOT)
def verify(reg):
    for c in reg["collections"]:
        local=(DOCS/c["path"]).read_bytes()
        if blob(local)!=c["blob"]: raise ValueError("local blob mismatch "+c["id"])
        if c.get("derived_from"):
            for p in c["derived_from"]:
                if blob(git_show(c["commit"],p["path"]))!=p["blob"]: raise ValueError("derivation mismatch")
        elif git_show(c["commit"],c["origin_path"])!=local:
            raise ValueError("upstream mismatch "+c["id"])
    p=reg["press_qa"]
    local=(DOCS/p["local_path"]).read_bytes()
    if blob(local)!=p["blob"] or git_show(p["commit"],p["origin_path"])!=local: raise ValueError("press QA mismatch")
    return len(reg["collections"])
def certify(ref):
    if not re.fullmatch(r"[a-f0-9]{40}",ref): raise ValueError("exact commit required")
    url=f"https://api.github.com/repos/{REPO}/actions/runs?head_sha={ref}&event=push&per_page=100"
    req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"Atlas-snapshot-audit"})
    with urllib.request.urlopen(req,timeout=25) as r: runs=json.load(r)["workflow_runs"]
    names={"Historical network QA","Browser dashboard QA"}
    passed={x["name"]:x["id"] for x in runs if x.get("head_sha")==ref and x.get("status")=="completed" and x.get("conclusion")=="success" and x.get("name") in names}
    if set(passed)!=names: raise ValueError("missing exact historical/browser QA")
    return passed
def stage_history(reg,sources,ref,out,passed):
    if out.exists(): raise ValueError("use a new staging directory")
    if out.resolve().is_relative_to(DOCS.resolve()): raise ValueError("stage outside published docs")
    paths={"history":"docs/military-political-1941-1974.json","eie":"docs/eie-catalogue.json","batch":"docs/eie-batch-state.json"}
    raw={k:git_show(ref,v) for k,v in paths.items()}
    h,e,b=(json.loads(raw[k]) for k in ("history","eie","batch"))
    ids={x["id"] for x in h["nodes"]}
    if len(ids)!=len(h["nodes"]) or any(x["subject"] not in ids or x["object"] not in ids or x["source"] not in h["sources"] for x in h["claims"]): raise ValueError("historical integrity")
    if e["count"]!=len(e["entries"]) or len({x["url"] for x in e["entries"]})!=e["count"]: raise ValueError("EIE catalogue integrity")
    if any(x.get("graph_source_key") and x["graph_source_key"] not in h["sources"] for x in e["entries"]): raise ValueError("EIE source reference")
    for c in reg["collections"]:
        k=c.get("source_collection",c["id"])
        if k not in ("history","eie"): continue
        c["commit"]=ref;c["blob"]=blob(raw[k])
        c["count"]=len(h["nodes"] if c["id"]=="history_nodes" else h["claims"] if k=="history" else e["entries"])
    entries=[x for x in sources["entries"] if x["collection"] not in ("history","eie")]
    entries += [{"id":"history:"+k,"collection":"history","url":v["url"],"rights":v.get("rights") or "Reference only; rights unverified","kind":v.get("kind") or "source"} for k,v in h["sources"].items()]
    entries += [{"id":"eie:"+v["url"],"collection":"eie","url":v["url"],"rights":"Noncommercial attribution share-alike; metadata only","kind":"biography_catalogue","status":v.get("review_status","not_reviewed"),"terms":e["terms"]} for v in e["entries"]]
    if len({v["id"] for v in entries})!=len(entries) or any(urlparse(v["url"]).scheme not in ("http","https") for v in entries): raise ValueError("source registry integrity")
    sources["entries"]=entries;sources["counts"]={k:sum(v["collection"]==k for v in entries) for k in sorted({v["collection"] for v in entries})}
    reg["historical_refresh"]={"commit":ref,"qa":passed,"state":"staged_not_published"}
    out.mkdir(parents=True)
    for k,p in paths.items():
        dest=out/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw[k])
    for name,obj in (("collections.json",reg),("sources.json",sources)):
        dest=out/"docs/atlas-02"/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return {"staged":str(out),"commit":ref,"qa":passed,"claims":len(h["claims"]),"nodes":len(ids),"sources":len(h["sources"])}
def snapshot_inventory(reg):
    """Read-only inventory of pinned origins, grouping shared upstream files."""
    groups={}
    for c in reg["collections"]:
        key=(c["commit"],c["origin_path"])
        group=groups.setdefault(key,{"commit":key[0],"origin_path":key[1],"collections":[]})
        group["collections"].append({"id":c["id"],"local_path":c["path"],"blob":c["blob"],"rows":c["count"]})
    return {"schema":1,"state":"pinned_not_latest","origins":list(groups.values()),"press_qa":reg["press_qa"],"total_rows":sum(c["count"] for c in reg["collections"])}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--stage-history");p.add_argument("--out",type=pathlib.Path);p.add_argument("--inventory",action="store_true");a=p.parse_args()
    reg=read(DOCS/"atlas-02/collections.json")
    if a.inventory:
        if a.stage_history or a.out: p.error("--inventory is read-only and standalone")
        verify(reg)
        print(json.dumps(snapshot_inventory(reg),ensure_ascii=False))
    elif a.stage_history:
        if not a.out: p.error("--out required")
        print(json.dumps(stage_history(reg,read(DOCS/"atlas-02/sources.json"),a.stage_history,a.out,certify(a.stage_history))))
    else: print(json.dumps({"verified_collections":verify(reg),"status":"PASS"}))
if __name__=="__main__":main()
