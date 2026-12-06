"""Reconcile retrieval state only; never infer historical claims from hashes."""
import argparse, json, re
from pathlib import Path
from eie_bulk200 import save

def sync(catalogue, registry, graph, checkpoint, run_id):
    entries=catalogue["entries"]
    by_url={e["url"]:e for e in entries}
    if len(by_url)!=len(entries): raise ValueError("duplicate catalogue URLs")
    records=checkpoint["records"]
    changed=0
    for url, q in records.items():
        if url not in by_url: raise ValueError("unknown checkpoint URL")
        if q["status"]!="retrieved_unreviewed": continue
        e=by_url[url]
        if q.get("title")!=e["title"] or q.get("url")!=url or not re.fullmatch("[a-f0-9]{64}",q.get("sha256","")):
            raise ValueError("invalid retrieval identity/hash")
        for candidate in q["candidates"]:
            if candidate["status"]!="needs_review" or not re.fullmatch("[a-f0-9]{64}",candidate["evidence_sha256"]):
                raise ValueError("invalid candidate")
        key=e.get("graph_source_key")
        if key and key not in graph["sources"]: raise ValueError("missing graph source")
        old=registry["entries"].get(url,{})
        if old and old.get("status")!=e["review_status"]: raise ValueError("registry mismatch")
        if e["review_status"]!="not_reviewed": continue
        e["review_status"]="retrieved_unreviewed"
        registry["entries"][url]={**old,"title":e["title"],"status":e["review_status"],"graph_source_key":key,"sha256":q["sha256"],"retrieval_run":run_id,"candidate_count":len(q["candidates"]),"review_scope":"Bulk retrieval only; candidates and historical assertions not independently certified."}
        changed+=1
    batch=checkpoint["batch"]
    if len(batch)>200 or len(set(batch))!=len(batch): raise ValueError("invalid batch")
    archived=False
    if batch and not checkpoint.get("blocker") and all(u in records for u in batch):
        failed=[u for u in batch if records[u]["status"]!="retrieved_unreviewed"]
        checkpoint.setdefault("completed_batches",[]).append({"run_id":run_id,"selected":list(batch),"retrieved":len(batch)-len(failed),"failed":failed,"candidates":sum(len(records[u].get("candidates",[])) for u in batch),"status":"attempted_with_exceptions" if failed else "retrieved"})
        checkpoint["deferred_failures"]=sorted(set(checkpoint.get("deferred_failures",[])+failed))
        checkpoint["batch"]=[]
        archived=True
    return {"new_retrieved_unreviewed":changed,"archived":archived,"new_certified":0}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--run-id",required=True,type=int)
    args=ap.parse_args()
    paths=[Path("docs")/p for p in ("eie-catalogue.json","eie-batch-state.json","military-political-1941-1974.json","eie-bulk200-checkpoint.json")]
    c,b,g,s=[json.loads(p.read_text(encoding="utf-8")) for p in paths]
    result=sync(c,b,g,s,args.run_id)
    for p,obj in zip((paths[0],paths[1],paths[3]),(c,b,s)): save(p,obj)
    print(json.dumps(result))
if __name__=="__main__": main()
