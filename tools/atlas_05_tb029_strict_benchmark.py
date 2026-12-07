#!/usr/bin/env python3
"""Measure strict case/diacritic-sensitive OCR on the prior four reviewed crops.
This is a repeated reference sample, not independent human ground truth."""
import json,sys,hashlib,subprocess,tempfile
from pathlib import Path
from PIL import Image
from atlas_05_tb027_local_layout import adaptive
from atlas_05_tb029_strict_ocr import score,aggregate
def main(directory,reference_file,out):
    d=Path(directory);refs=json.loads(Path(reference_file).read_text())
    manifest=json.loads((d/"manifest.json").read_text())
    samples={(s["item"],s["ordinal"]):s for s in manifest["samples"] if s.get("file")}
    assert len(samples)==6
    for p in refs["pages"]:
        s=samples[p["item"],p["ordinal"]]
        assert hashlib.sha256((d/s["file"]).read_bytes()).hexdigest()==s["http"]["sha256"]==p["sha256"]
    report={}
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/"crop.png"
        for ref in refs["regions"]:
            s=samples[ref["item"],ref["ordinal"]]
            with Image.open(d/s["file"]) as im:
                x,y,X,Y=ref["box"];assert 0<=x<X<=im.width and 0<=y<Y<=im.height
                crop=im.crop(ref["box"]).convert("L")
            up=crop.resize((crop.width*2,crop.height*2),Image.Resampling.LANCZOS)
            for name,img in [("raw",crop),("up2",up),("adaptive2",adaptive(up))]:
                img.save(tmp)
                for lang in ("ell","ell+grc","grc+ell"):
                    q=subprocess.run(["tesseract",str(tmp),"stdout","-l",lang,"--psm",str(ref["psm"])],capture_output=True,text=True,timeout=60,check=True)
                    report.setdefault(lang+":"+name,[]).append(dict(id=ref["id"],**score(ref["reference"],q.stdout)))
    assert len(report)==9 and all(len(v)==4 for v in report.values())
    result={"scope":"Repeated TB027 model-transcribed reference regions, not human or new polytonic holdout; case and accents preserved; reference orthography may differ from print","tesseract":subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0],"sample_hashes_verified":len(samples),"regions":report,"aggregate":{k:aggregate(v) for k,v in report.items()}}
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("TB029_STRICT_MEASURED_NOT_CERTIFIED",json.dumps(result["aggregate"]))
if __name__=="__main__":main(*sys.argv[1:])
