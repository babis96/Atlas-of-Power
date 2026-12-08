#!/usr/bin/env python3
"""Read-only inventory audit, not a release or OCR certification."""
import hashlib,json,subprocess
from pathlib import Path
R=Path("docs/atlas-02");A=Path("docs/atlas-05")
def load(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return subprocess.check_output(["git",*a])
def main():
    c=load(R/"collections.json")["collections"];p=[x for x in c if x["domain"]=="press"]
    m=load(A/"press-pages-manifest.json")
    r=load(A/"ocr_reference_exclusion_registry_006.json")
    assert len(p)==64 and sum(x["count"] for x in p)==27454
    by={x["id"]:x for x in p};assert len(by)==len(p)
    assert m["state"]=="metadata_only" and m["whole_issue_count"] is None and m["ocr_rows"]==0 and not m["page_order_verified"]
    assert len(m["collections"])==53
    seen=set();report=[]
    for x in m["collections"]:
        ref=by[x["id"]];path=Path(x["path"]);b=path.read_bytes();d=json.loads(b)
        assert sha(b)==x["sha256"]
        assert git("rev-parse",ref["commit"]+":"+str(path)).decode().strip()==ref["blob"]
        assert git("hash-object",str(path)).decode().strip()==ref["blob"]
        source=git("show",m["upstream_commit"]+":"+x["source_path"])
        assert sha(source)==x["source_sha256"]
        assert d["source_commit"]==m["upstream_commit"] and d["source_path"]==x["source_path"] and d["source_sha256"]==x["source_sha256"]
        assert d["whole_issue_count"] is None and d["ocr"] is None
        assert len(d["rows"])==x["rows"]==ref["count"]
        for h,u in d["rows"]:
            assert len(h)==64 and u.startswith("https://") and u not in seen;seen.add(u)
        report.append(dict(id=x["id"],rows=len(d["rows"]),sha256=sha(b),upstream_sha256=sha(source),state="metadata_only"))
    assert len(seen)==m["rows"]==m["unique_resource_urls"]==23400
    assert {x["id"] for x in m["collections"]}=={x["id"] for x in p if x["id"].startswith("press_pages_")}
    assert sum(by[k]["count"] for k in ("press","press_013"))==53
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(55,157,16)
    print("TB058_PRESS_INVENTORY",json.dumps(dict(state="metadata_audit_pass",rows=27454,collections=64,manifest_summaries=53,page_references=23400,other_catalogue_rows=4001,whole_issues=None,ocr_rows=0,source_files=report)))
if __name__=="__main__":main()
