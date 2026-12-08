#!/usr/bin/env python3
"""TB060: rehash existing artifact, extend exclusion registry without recertifying OCR."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image
A=Path("docs/atlas-05")
def sha(b):return hashlib.sha256(b).hexdigest()
def main(folder):
    folder=Path(folder); new=A/"ocr_reference_exclusion_registry_008.json"
    assert not new.exists()
    r=json.loads((A/"ocr_reference_exclusion_registry_007.json").read_bytes())
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(81,211,17)
    assert all(sha((A/name).read_bytes())==h for name,h in r["manifest_sha256"].items())
    manifest=A/"tb059-ocr-frozen-split.json"; pairs=json.loads(manifest.read_bytes())["boundary_pairs"]
    d=json.loads((folder/"images.json").read_bytes())
    assert d["family"]=="Νέα Επτάλοφος" and d["pdf_pages"]==202 and d["source_fingerprint"]=={"bytes":79922638,"sha256":"e000215acfa2f2aaa912f33a43ef7d1c3766d5393bfe4062e9f9ec6834401b83","sha1":"0127c22af10cffb1f7aac340106461e33ef87d12"}
    f=d["source_fingerprint"]; seen=set(r["hashes"])
    assert {f["sha1"],f["sha256"]}<=seen and d["catalogue"] in r["urls"]
    canonical="https://upload.wikimedia.org/wikipedia/commons/2/2b/EPTALOFOS_NEA-1867_JAN_MAY.pdf"
    tracked=canonical+"?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=original"
    assert d["url"]==canonical and tracked in r["urls"]
    prior=[x for x in r["artifact_images"] if x.get("publication")==d["family"] and x.get("url")==tracked and x.get("source_sha1")==f["sha1"] and x.get("source_sha256")==f["sha256"]]
    assert len(prior)==24 and {x["pdf_page"] for x in prior}==set(range(1,25))
    r["urls"]=sorted(set(r["urls"]+[canonical]))
    rows=d["images"]; assert sorted(x["pdf_page"] for x in rows)==list(range(25,203))
    hashes={x["pdf_page"]:x["sha256"] for x in rows}
    assert len(pairs)==16 and sum(p["boundary"] for p in pairs)==8
    for p in pairs:
        assert hashes[p["left_index"]]==p["left_sha256"] and hashes[p["right_index"]]==p["right_sha256"]
    reviewed={p[k] for p in pairs for k in ("left_index","right_index")}
    assert len(reviewed)==24
    for x in sorted(rows,key=lambda x:x["pdf_page"]):
        p=folder/x["path"]; b=p.read_bytes()
        assert p.name==f'eptalofos-{x["pdf_page"]:03}.jpg'
        h={sha(b),hashlib.sha1(b).hexdigest()}
        assert len(b)==x["bytes"] and h=={x["sha1"],x["sha256"]} and not h&seen
        seen.update(h)
        with Image.open(p) as im: dimensions=list(im.size);im.verify()
        page=x["pdf_page"]
        r["artifact_images"].append(dict(publication=d["family"],catalogue=d["catalogue"],url=d["url"],path=p.name,file=p.name,artifact=16134403854,license="Public domain",license_url="https://creativecommons.org/publicdomain/mark/1.0/",attribution=d["attribution"],domain="historical",state="acquired_rehashed_second_visual_boundary_review" if page in reviewed else "acquired_rehashed_not_visual_reviewed",sha1=x["sha1"],sha256=x["sha256"],source_sha1=f["sha1"],source_sha256=f["sha256"],pdf_page=page,dimensions=dimensions,reference_kind="Rendered page; not an issue count; no automatic OCR certification",source_fingerprint_status="Prior runner matched original PDF fingerprint; not re-downloaded",image_fingerprint_status="independently rehashed TB060"))
        r["labels"].append(p.name)
    r["hashes"]=sorted(seen);r["labels"]=sorted(set(r["labels"]))
    r["manifest_sha256"][manifest.name]=sha(manifest.read_bytes())
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(259,567,18)
    r["scope"]="TB058 81 images/crops plus 178 rendered pages from the existing TB059 artifact; 24 adjacent images second visually reviewed in TB060. 259 images/crops, 567 hashes, 18 manifests. No additional issue count inferred, no automatic OCR, no cross-family certification."
    new.write_text(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")
    print("TB060_REGISTRY_PASS",259,567,18)
if __name__=="__main__":main(sys.argv[1])
