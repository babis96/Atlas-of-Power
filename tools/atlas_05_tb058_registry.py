#!/usr/bin/env python3
"""Track acquired historical images for exclusion, not automatic OCR certification."""
import json,sys,hashlib
from pathlib import Path
from PIL import Image
A=Path("docs/atlas-05")
def sha(b):return hashlib.sha256(b).hexdigest()
def main(folder):
    folder=Path(folder);old=A/"ocr_reference_exclusion_registry_006.json";new=A/"ocr_reference_exclusion_registry_007.json"
    assert not new.exists();r=json.loads(old.read_bytes());man=A/"tb058-ocr-frozen-split.json";m=json.loads(man.read_bytes())
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(55,157,16)
    assert all(sha((A/name).read_bytes())==h for name,h in r["manifest_sha256"].items())
    rr=json.loads((folder/"images.json").read_bytes());assert len(rr)==3
    assert {x["family"] for x in rr}=={"Νέα Επτάλοφος","Βρεττανικός Αστήρ","Νέος Αριστοφάνης"}
    seen=set(r["hashes"]);new_hashes=set()
    for x in rr:
        assert x["state"]=="retrieved_pending_visual_and_alias_review" and x["license"] in ("Public domain","PDM","CC0","CC0 1.0")
        assert x["catalogue"] not in r["urls"] and x["url"] not in r["urls"] and x["family"] not in r["labels"]
        source=x["source_fingerprint"];hh={source["sha1"],source["sha256"]};assert not hh&(seen|new_hashes)
        # PDF fingerprint from original runner; JPEG source bytes are the stored image itself.
        if x["kind"]=="volume":new_hashes.update(hh)
        for f in x["images"]:
            p=folder/f["path"];b=p.read_bytes();assert sha(b)==f["sha256"] and hashlib.sha1(b).hexdigest()==f["sha1"]
            hashes={f["sha1"],f["sha256"]};assert not hashes&(seen|new_hashes);new_hashes.update(hashes)
            with Image.open(p) as im:dimensions=list(im.size);im.verify()
            page=int(p.stem.split("-")[-1]) if x["kind"]=="volume" else None
            state="acquired_rehashed_header_visually_screened" if page else "acquired_rehashed_visual_reviewed"
            scope="Historical volume page; only selected crops and adjacent pairs labeled; no full OCR certification" if page else ("Illustrated page with running title/date only; no full body" if x["family"]=="Βρεττανικός Αστήρ" else "Illustration caption only; excluded from scoring")
            r["artifact_images"].append(dict(publication=x["family"],catalogue=x["catalogue"],url=x["url"],path=p.name,file=p.name,artifact=16132683284,license=x["license"],license_url="https://creativecommons.org/publicdomain/mark/1.0/",attribution=x["family"]+"; "+x["catalogue"]+"; source credited on catalogue; rendered page if PDF",domain="historical",state=state,sha1=f["sha1"],sha256=f["sha256"],source_sha1=source["sha1"],source_sha256=source["sha256"],pdf_page=page,dimensions=dimensions,reference_kind=scope,source_fingerprint_status="Prior runner original PDF fingerprint; JPEG retained and independently rehashed" if page else "Original JPEG independently rehashed",image_fingerprint_status="independently rehashed"))
            r["labels"].append(p.name)
        r["labels"].append(x["family"]);r["urls"].extend([x["catalogue"],x["url"]])
    for s in m["samples"]:assert sha((folder/s["path"]).read_bytes())==s["sha256"]
    assert len(new_hashes)==54
    r["hashes"].extend(new_hashes);r["manifest_sha256"][man.name]=sha(man.read_bytes())
    for k in ("hashes","urls","labels"):r[k]=sorted(set(r[k]))
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(81,211,17)
    r["scope"]="55 previously acquired images/crops plus 24 rendered historical volume pages and 2 original JPEGs; 81 images/crops total, 211 hashes, 17 reference manifests. Only four new provisional crop labels and four adjacent page pairs; one positive transition. One illustration excluded. Volume source bytes fingerprinted at intake, not retained; rendered pages and JPEGs independently rehashed. No new automatic OCR or issue certification; alias completeness not guaranteed."
    new.write_text(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")
    print("TB058_REGISTRY_PASS",81,211,17)
if __name__=="__main__":main(sys.argv[1])
