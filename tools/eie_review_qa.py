"""Fail closed on mismatched partial EIE reviews, without modifying data."""
import json
from pathlib import Path
from collections import Counter

def audit(catalogue, registry, graph):
    entries=catalogue["entries"]
    by_url={e["url"]:e for e in entries}
    errors=[]
    if len(by_url)!=len(entries): errors.append("duplicate catalogue URLs")
    nodes={n["id"] for n in graph["nodes"]}
    claims=Counter((q["source"],q["subject"]) for q in graph["claims"] if q["status"]=="documented")
    sources=graph["sources"]
    partial=0
    for url in set(by_url)|set(registry["entries"]):
        e=by_url.get(url)
        r=registry["entries"].get(url)
        if e is None:
            errors.append(f"unknown registry URL: {url}")
            continue
        p=e.get("partial_public_fact_review")
        rp=(r or {}).get("partial_public_fact_review")
        if p!=rp:
            errors.append(f"partial review mismatch: {url}")
        if r and r.get("title")!=e["title"]:
            errors.append(f"title mismatch: {url}")
        if r and r.get("status")!=e["review_status"]:
            errors.append(f"status mismatch: {url}")
        if p:
            partial+=1
            subject=e.get("catalogue_graph_node_id")
            key=p.get("source_key")
            if subject not in nodes or key not in sources:
                errors.append(f"partial review unresolved reference: {url}")
            if claims[key,subject]!=p.get("claims_added"):
                errors.append(f"partial review claim count mismatch: {url}")
    return {"partial_reviews":partial,"errors":sorted(errors)}

def main():
    c,b,g=[json.loads((Path("docs")/p).read_text(encoding="utf-8")) for p in ("eie-catalogue.json","eie-batch-state.json","military-political-1941-1974.json")]
    result=audit(c,b,g)
    print(json.dumps(result,ensure_ascii=False))
    return bool(result["errors"])

if __name__=="__main__":
    raise SystemExit(main())
