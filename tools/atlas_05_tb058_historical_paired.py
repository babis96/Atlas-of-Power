#!/usr/bin/env python3
"""Paired TB055 algorithms on new historical kinds, no production or parameter changes."""
import json,sys,hashlib,subprocess,os
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from atlas_05_tb055_paired import components,lines,render,geo,norm,distance,variants,recognize,core_bands
from atlas_05_tb058_boundary_score import evaluate
def dig(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main(root,tess,out):
    root,tess,out=map(Path,(root,tess,out));out.mkdir(parents=True,exist_ok=True)
    man=Path("docs/atlas-05/tb058-ocr-frozen-split.json");mh=dig(man);d=json.loads(man.read_text())
    os.environ["TESSDATA_PREFIX"]=str(tess)
    engine=subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0]
    models={l:dig(tess/(l+".traineddata")) for l in ("ell","grc")}
    assert engine=="tesseract 5.3.4" and models=={"ell":"4fba8a0b461038d51f1c20d043d4f2ac38c4e778f1b90830847f7bd8fa3ba726","grc":"57b735557eeb67503803cf9f99786dd0b62417931352601952a0b1a23b6c4759"}
    rows=[];assert len(d["samples"])==4 and len({x["id"] for x in d["samples"]})==4
    for r in d["samples"]:
        assert r["split"]=="holdout" and r["domain"]=="historical"
        p=root/r["path"];assert p.resolve().is_relative_to(root.resolve()) and dig(p)==r["sha256"]
        with Image.open(p) as im:
            x,y,z,t=r["box"];assert 0<=x<z<=im.width and 0<=y<t<=im.height
            im=im.crop(r["box"]).convert("L")
        ref=norm(r["reference"]);mask=variants(im)["adaptive"];bands=core_bands(mask)
        base=norm(" ".join(recognize(mask[a:b],"ell+grc",True) for a,b in bands))
        lab,b=components(np.array(im));g=lines(b)
        preds={"adaptive_ell_grc":base,"geometry_lines":norm(" ".join(geo(render(lab,k),7,tess) for k in g)),"geometry_glyphs":norm("".join(geo(render(lab,[v]),10,tess) for k in g for v in k))}
        for name,pred in preds.items():
            rows.append(dict(id=r["id"],publication=r["publication"],kind=r["kind"],method=name,chars=len(ref),char_errors=distance(ref,pred),words=len(ref.split()),word_errors=distance(ref.split(),pred.split()),exact=ref==pred))
    assert len(rows)==12 and dig(man)==mh
    summaries={}
    for kind in sorted({r["kind"] for r in rows}):
        summaries[kind]={}
        for name in sorted({r["method"] for r in rows}):
            rr=[r for r in rows if r["kind"]==kind and r["method"]==name]
            a={k:sum(r[k] for r in rr) for k in ("chars","char_errors","words","word_errors")}
            summaries[kind][name]=dict(**a,cer=a["char_errors"]/a["chars"],wer=a["word_errors"]/a["words"],samples=len(rr))
    pairs=d["boundary_pairs"]
    for x in pairs:
        for side in ("left","right"):
            p=root/f'eptalofos-{x[side+"_index"]:03d}.png'
            assert dig(p)==x[side+"_sha256"]
    # No actual detector predictions, so metric values must not be presented as automatic performance.
    boundary=dict(positive=sum(x["boundary"] for x in pairs),negative=sum(not x["boundary"] for x in pairs),families=len({x["family"] for x in pairs}),automatic_metrics=None,state="frozen_manual_labels_only")
    (out/"report.json").write_text(json.dumps(dict(engine=engine,models=models,opencv=cv2.__version__,manifest_sha256=mh,rows=rows,summary=summaries,boundary=boundary,production_switch=False,state="partial_new_historical_pilot_not_generalization"),ensure_ascii=False,indent=2))
    print("TB058_HISTORICAL_PAIRED",json.dumps(summaries))
if __name__=="__main__":main(*sys.argv[1:])
