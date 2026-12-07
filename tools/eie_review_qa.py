"""Fail closed on mismatched partial EIE reviews, without modifying data."""
import json, re
from pathlib import Path
from collections import Counter

def audit(catalogue, registry, graph, recovery=None):
    entries=catalogue["entries"]
    by_url={e["url"]:e for e in entries}
    errors=[]
    if len(by_url)!=len(entries): errors.append("duplicate catalogue URLs")
    nodes={n["id"] for n in graph["nodes"]}
    claims=Counter((q["source"],q["subject"]) for q in graph["claims"] if q["status"]=="documented")
    sources=graph["sources"]
    partial=0
    receipts=0
    recovery_records=(recovery or {}).get('records', {})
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
        receipt=e.get("recovery_receipt")
        registry_receipt=(r or {}).get("recovery_receipt")
        if receipt!=registry_receipt:
            errors.append(f"recovery receipt mismatch: {url}")
        if receipt:
            receipts+=1
            q=recovery_records.get(url,{})
            if (receipt.get("checkpoint")!="docs/eie-recovery-20261207.json"
                or not re.fullmatch("[a-f0-9]{64}",receipt.get("sha256",""))
                or not isinstance(receipt.get("run_id"),int)
                or q.get("status")!="retrieved_unreviewed"
                or q.get("url")!=url or q.get("title")!=e["title"]
                or q.get("sha256")!=receipt.get("sha256")
                or q.get("retrieval_url")!=receipt.get("retrieval_url")
                or (r or {}).get("sha256")!=receipt.get("sha256")
                or (r or {}).get("retrieval_run")!=receipt.get("run_id")
                or e.get("review_status")=="not_reviewed"):
                errors.append(f"invalid recovery evidence: {url}")
        if p:
            partial+=1
            subject=e.get("catalogue_graph_node_id")
            key=p.get("source_key")
            if subject not in nodes or key not in sources:
                errors.append(f"partial review unresolved reference: {url}")
            if claims[key,subject]!=p.get("claims_added"):
                errors.append(f"partial review claim count mismatch: {url}")
    return {"partial_reviews":partial,"recovery_receipts":receipts,"errors":sorted(errors)}

def main():
    c,b,g=[json.loads((Path("docs")/p).read_text(encoding="utf-8")) for p in ("eie-catalogue.json","eie-batch-state.json","military-political-1941-1974.json")]
    path=Path('docs/eie-recovery-20261207.json')
    recovery=json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
    result=audit(c,b,g,recovery)
    print(json.dumps(result,ensure_ascii=False))
    return bool(result["errors"])

if __name__=="__main__":
    raise SystemExit(main())
