#!/usr/bin/env python3
"""Atlas 0.5 readiness audit. Pinned upstream, metadata only, no images or OCR."""
import collections,hashlib,json,subprocess
from pathlib import Path
from urllib.parse import urlparse
REF="906b7733a9c76114e1c9f7ce08bf33e80acf2cde"
def git(*a):return subprocess.check_output(["git",*a])
def read(path):return json.loads(git("show",REF+":"+path))
base="research/greek_press/"
qa=read(base+"qa_016/summary.json")
assert qa["whole_issue_count"] is None
registry=read(base+"registry.json")
assert all(not x["bulk_content_ingestion"] for x in registry["sources"])
paths=[x for x in git("ls-tree","-r","--name-only",REF,base).decode().splitlines() if x.endswith("manifest.jsonl") and ("/iiif_013/" in x or "/iiif_014/" in x)]
assert len(paths)==53
pages=set();manifests=set();duplicate_pages=0;rows=0;by_folder=collections.Counter();details=[]
for path in sorted(paths):
    data=git("show",REF+":"+path);n=0;local=set()
    for line in data.splitlines():
        if not line.strip():continue
        row=json.loads(line);url=row["resource_url"]
        assert row["kind"]=="declared_page_resource" and row["whole_issue_verified"] is False
        assert urlparse(url).scheme=="https" and urlparse(url).hostname=="medusa.libver.gr"
        assert isinstance(row["manifest_urls"],list) and row["manifest_urls"]
        for m in row["manifest_urls"]:
            assert urlparse(m).scheme=="https" and urlparse(m).hostname=="medusa.libver.gr"
            manifests.add(m);local.add(m)
        if url in pages:duplicate_pages+=1
        pages.add(url);n+=1
    rows+=n;by_folder[path.split("/")[2]]+=n
    details.append({"path":path,"sha256":hashlib.sha256(data).hexdigest(),"git_blob":git("rev-parse",REF+":"+path).decode().strip(),"rows":n,"manifests":len(local)})
assert rows==qa["page_records"]==23400 and len(pages)==qa["unique_page_urls"]==23400 and duplicate_pages==0
assert len(manifests)==qa["manifest_count"]==53
ocr=read(base+"qa_015b/summary.json")
assert ocr["verified_issue_boundaries"]==0
catalog=read(base+"catalogue_012/summary.json")
assert catalog["records_imported"]==0
out={"schema":1,"state":"readiness_audit_metadata_only","press_head":REF,"page_records":rows,"unique_page_urls":len(pages),"manifests":len(manifests),"duplicate_pages":duplicate_pages,"whole_issue_count":None,"verified_issue_boundaries":0,"by_folder":dict(by_folder),"metadata_files":details,"pending_eligible_reported":qa["pending_eligible"],"parliament_decoded_rows":catalog["decoded_total_rows"],"parliament_records_imported":0,"rights":"No new content fetched or copied; page references not issue records. Item-level permission and OCR accuracy separate gates."}
Path("staged").mkdir(exist_ok=True)
Path("staged/tb020-press-readiness.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print("ATLAS_05_PRESS_READINESS_PASS",json.dumps({k:v for k,v in out.items() if k!="metadata_files"},ensure_ascii=False))
