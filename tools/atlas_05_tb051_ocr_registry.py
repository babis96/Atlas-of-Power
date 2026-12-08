#!/usr/bin/env python3
"""Byte-verify derived CHIB images; preserve source-PDF fingerprints as recorded evidence."""
import json,hashlib,sys
from pathlib import Path
A=Path("docs/atlas-05")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main(folder,out):
    r=json.loads((A/"ocr_reference_exclusion_registry_003.json").read_text())
    assert len(r["hashes"])==111 and len(r["artifact_images"])==45 and len(r["manifest_sha256"])==13
    for name,h in r["manifest_sha256"].items():assert digest(A/name)==h
    folder=Path(folder);d=json.loads((folder/"images.json").read_text())
    assert digest(folder/"images.json")=="99cd5a43e4539b84f758d3622f28250373bc2e009ebe031219a7aef758849e7a"
    assert len(d["pages"])==2
    for x in d["pages"]:
        b=(folder/x["path"]).read_bytes()
        assert hashlib.sha1(b).hexdigest()==x["sha1"] and hashlib.sha256(b).hexdigest()==x["sha256"]
        assert x["license"]=="CC BY 4.0" and x["rights_holder"] and x["attribution"]
        hashes=[x[k] for k in ("sha1","sha256","source_sha1","source_sha256")]
        assert len(set(hashes))==4 and not(set(hashes)&set(r["hashes"]))
        r["hashes"].extend(hashes);r["urls"].extend([x["catalogue"],x["url"]]);r["labels"].extend([x["publication"],x["file"]])
        r["artifact_images"].append(dict(x,artifact=16122522136,source_fingerprint_status="recorded by original intake; PDF bytes not retained",image_fingerprint_status="independently rehashed"))
    for k in ("hashes","urls","labels"):r[k]=sorted(set(r[k]))
    r["manifest_sha256"]["tb050-ocr-frozen-split.json"]=digest(A/"tb050-ocr-frozen-split.json")
    assert len(r["hashes"])==119 and len(r["artifact_images"])==47 and len(r["manifest_sha256"])==14
    r["scope"]="14 manifests, 47 verified images; modern diaspora kept separate. Source PDF hashes from original intake, image bytes independently verified. Alias completeness not guaranteed."
    Path(out).write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    print("TB051_REGISTRY_PASS",len(r["hashes"]),len(r["artifact_images"]),len(r["manifest_sha256"]))
if __name__=="__main__":main(*sys.argv[1:])
