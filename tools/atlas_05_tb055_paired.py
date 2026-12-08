#!/usr/bin/env python3
"""Paired OCR comparison; no tuning, no production switch. TB054 replay is retrospective."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from atlas_05_tb054_geometry import components,lines,render,recognize as geo,norm,distance
from atlas_05_tb037_ocr_calibration import variants,recognize
from atlas_05_tb034_line_core_v2 import core_bands

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(manifest,root,tessdata,out):
    old=Path("docs/atlas-05/tb054-ocr-frozen-split.json")
    state="retrospective_no_tuning" if digest(manifest)==digest(old) else "new_manifest_requires_independence_review"
    manifest_hash=digest(manifest)
    import os
    os.environ["TESSDATA_PREFIX"]=str(tessdata)
    engine=subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0]
    models={l:digest(tessdata/(l+".traineddata")) for l in ("ell","grc")}
    rows=[]
    for r in json.loads(manifest.read_text())["samples"]:
        if r["split"]!="holdout" or r["kind"]!="masthead":continue
        p=root/r["path"];assert p.resolve().is_relative_to(root.resolve()) and digest(p)==r["sha256"]
        with Image.open(p) as im:
            x,y,z,t=r["box"];assert 0<=x<z<=im.width and 0<=y<t<=im.height
            im=im.crop(r["box"]).convert("L")
        ref=norm(r["reference"]);assert ref
        mask=variants(im)["adaptive"];bands=core_bands(mask)
        base=norm(" ".join(recognize(mask[a:b],"ell+grc",True) for a,b in bands))
        lab,b=components(np.array(im));g=lines(b)
        preds={"adaptive_ell_grc":base,"geometry_lines":norm(" ".join(geo(render(lab,k),7,tessdata) for k in g)),"geometry_glyphs":norm("".join(geo(render(lab,[v]),10,tessdata) for k in g for v in k))}
        for name,pred in preds.items():
            rows.append(dict(id=r["id"],publication=r["publication"],method=name,chars=len(ref),char_errors=distance(ref,pred),words=len(ref.split()),word_errors=distance(ref.split(),pred.split())))
    assert rows and digest(manifest)==manifest_hash
    summary={}
    for name in sorted({r["method"] for r in rows}):
        rr=[r for r in rows if r["method"]==name]
        t={k:sum(r[k] for r in rr) for k in ("chars","char_errors","words","word_errors")}
        summary[name]=dict(**t,cer=t["char_errors"]/t["chars"],wer=t["word_errors"]/t["words"])
    out.write_text(json.dumps(dict(state=state,engine=engine,opencv=cv2.__version__,models=models,manifest_sha256=manifest_hash,rows=rows,summary=summary,production_switch=False),ensure_ascii=False,indent=2)+"\n")
    print("TB055_PAIRED",json.dumps(summary))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for x in ("manifest","root","tessdata","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();main(a.manifest,a.root,a.tessdata,a.out)
