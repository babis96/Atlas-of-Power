#!/usr/bin/env python3
"""Extend exclusion evidence with cropped modern mastheads; no full scans."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image
A=Path("docs/atlas-05")
old=A/"ocr_reference_exclusion_registry_005.json"
new=A/"ocr_reference_exclusion_registry_006.json"
f=A/"tb054-ocr-frozen-split.json"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(folder):
    assert not new.exists()
    r=json.loads(old.read_bytes());m=json.loads(f.read_bytes())
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(52,139,15)
    assert all(sha(A/name)==h for name,h in r["manifest_sha256"].items())
    rr=json.loads((folder/"chib.json").read_bytes());assert len(rr)==3
    assert {x["item"] for x in rr}=={"335","451","331"} and len({x["holder"] for x in rr})==3
    assert {x["id"] for x in m["samples"]}=={"tb054-451-0","tb054-331-0"}
    refs={x["id"].split("-")[1]:x for x in m["samples"]}
    excluded={x["id"]:x for x in m["excluded"]}
    assert set(excluded)=={"335"}
    for x in rr:
        i=x["item"];p=folder/("crop-"+i+".png");b=p.read_bytes()
        assert x["state"]=="retrieved_pending_visual_review" and x["license"]=="CC BY 4.0" and x["holder"] and x["attribution"]
        assert x["catalogue"] not in r["urls"] and x["title"] not in r["labels"]
        assert hashlib.sha1(b).hexdigest()==x["crop_fingerprint"]["sha1"] and sha(p)==x["crop_fingerprint"]["sha256"]
        spec=refs.get(i,excluded.get(i));assert spec["sha256"]==sha(p) and spec["sha1"]==hashlib.sha1(b).hexdigest()
        with Image.open(p) as im:dimensions=list(im.size);im.verify()
        assert dimensions==[x["crop_box"][2]-x["crop_box"][0],x["crop_box"][3]-x["crop_box"][1]]
        hh=[x[k][h] for k in ("pdf_fingerprint","preview_fingerprint","crop_fingerprint") for h in ("sha1","sha256")]
        assert len(set(hh))==6 and not set(hh)&set(r["hashes"])
        r["hashes"].extend(hh);r["urls"].extend([x["catalogue"],x["pdf"],x["preview"]]);r["labels"].extend([x["title"],p.name])
        r["artifact_images"].append(dict(publication=x["title"],catalogue=x["catalogue"],item=i,license=x["license"],license_url="https://creativecommons.org/licenses/by/4.0/",rights_holder=x["holder"],state="crop_visual_reviewed",url=x["pdf"],preview=x["preview"],file=p.name,path=p.name,source_sha1=x["pdf_fingerprint"]["sha1"],source_sha256=x["pdf_fingerprint"]["sha256"],preview_sha1=x["preview_fingerprint"]["sha1"],preview_sha256=x["preview_fingerprint"]["sha256"],sha1=x["crop_fingerprint"]["sha1"],sha256=x["crop_fingerprint"]["sha256"],dimensions=dimensions,pdf_page=1,domain="modern diaspora",attribution=x["attribution"],artifact=16125762296,reference_kind=x["scope"],crop_box=x["crop_box"],source_fingerprint_status="recorded at intake; original PDF and preview not retained",image_fingerprint_status="independently rehashed crop; not full page"))
    r["manifest_sha256"][f.name]=sha(f)
    for k in ("hashes","urls","labels"):r[k]=sorted(set(r[k]))
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(55,157,16)
    r["scope"]="16 manifests; 52 prior verified images plus 3 verified modern masthead crops (one partial, excluded from full-title evaluation); 157 hashes. Original PDF/preview hashes recorded at intake; crop bytes independently rehashed. No new historical polytonic images; alias completeness not guaranteed."
    new.write_text(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("TB054_REGISTRY_PASS",55,157,16)
if __name__=="__main__":main(Path(sys.argv[1]))
