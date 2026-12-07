#!/usr/bin/env python3
"""Frozen OCR guard evaluation; report rejection as deletion, never hide errors."""
import csv,hashlib,io,json,sys,tempfile,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from atlas_05_tb033_line_segmentation import metrics,selftest as segmentation_test
from atlas_05_tb034_line_core_v2 import core_bands
from atlas_05_tb037_ocr_calibration import variants,recognize
from atlas_05_tb041_image_features import features,selftest as feature_test
from atlas_05_tb043_ocr_guard import guard,selftest as guard_test
BASE="adaptive_ell_grc"
METHODS={"gray_block_grc":("gray","grc",6),"gray_line_grc":("gray","grc",7),"gray_sparse_grc":("gray","grc",11),"adaptive_block_ell_grc":("adaptive","ell+grc",6)}
MAN=Path("docs/atlas-05/tb043-ocr-frozen-split.json")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def tsv(mask,lang,psm):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"crop.png"
        im=Image.fromarray(255-np.pad(mask,((12,12),(12,12))))
        im.save(p)
        out=subprocess.check_output(["tesseract",str(p),"stdout","-l",lang,"--psm",str(psm),"tsv"],stderr=subprocess.DEVNULL,text=True,timeout=60)
        words=[]
        for r in csv.DictReader(io.StringIO(out),delimiter="\t"):
            if r.get("level")!="5" or not (r.get("text") or "").strip():continue
            words.append(dict(text=r["text"],left=int(r["left"]),top=int(r["top"]),width=int(r["width"]),height=int(r["height"]),confidence=float(r["conf"])))
        return " ".join(w["text"] for w in words),words,im.width,im.height
def examine(ref,folder):
    p=Path(folder)/ref["path"];assert digest(p)==ref["sha256"]
    with Image.open(p) as src:
        box=ref["box"];assert 0<=box[0]<box[2]<=src.width and 0<=box[1]<box[3]<=src.height
        im=src.crop(box)
        # Uniform safety bound for every method, preserving crop geometry.
        if max(im.size)>2400:im.thumbnail((2400,2400),Image.Resampling.LANCZOS)
        feat=features(im);vs=variants(im)
    bands=core_bands(vs["adaptive"])
    base=" ".join(recognize(vs["adaptive"][a:b],"ell+grc",True) for a,b in bands)
    scores={BASE:dict(prediction=base,metrics=metrics(ref["reference"],base))}
    for name,(method,lang,psm) in METHODS.items():
        pred,words,w,h=tsv(vs[method],lang,psm)
        g=guard(pred,words,w,h,ref["kind"],feat)
        scores[name]=dict(prediction=pred,metrics=metrics(ref["reference"],pred),guard=g,guarded_metrics=metrics(ref["reference"],pred if g["accepted"] else ""),words=words)
    return dict(id=ref["id"],publication=ref["publication"],kind=ref["kind"],split=ref["split"],features=feat,scores=scores)
def agg(rows,method,guarded=False):
    ms=[r["scores"][method]["guarded_metrics" if guarded else "metrics"] for r in rows]
    n={k:sum(m[k] for m in ms) for k in ("chars","edits","words","word_edits")}
    accepted=[r for r in rows if not guarded or r["scores"][method]["guard"]["accepted"]]
    accepted_chars=sum(r["scores"][method]["metrics"]["chars"] for r in accepted)
    accepted_edits=sum(r["scores"][method]["metrics"]["edits"] for r in accepted)
    return dict(**n,cer=n["edits"]/n["chars"],wer=n["word_edits"]/n["words"],accepted=len(accepted),total=len(rows),coverage=len(accepted)/len(rows),accepted_only_cer=accepted_edits/accepted_chars if accepted_chars else None)
def fit(rows):
    assert all(r["split"]=="calibration" for r in rows)
    rules={}
    for kind in sorted({r["kind"] for r in rows}):
        rr=[r for r in rows if r["kind"]==kind]
        b=agg(rr,BASE)
        stats={m:agg(rr,m,True) for m in METHODS}
        best=min(METHODS,key=lambda m:stats[m]["cer"])
        pubs={r["publication"] for r in rr}
        noninferior=all(agg([r for r in rr if r["publication"]==p],best,True)["cer"]<=agg([r for r in rr if r["publication"]==p],BASE)["cer"] for p in pubs)
        choice=best if len(pubs)>=3 and stats[best]["coverage"]>=2/3 and b["cer"]-stats[best]["cer"]>=.02 and noninferior else BASE
        rules[kind]=dict(choice=choice,calibration=stats,baseline=b,publication_noninferiority=noninferior)
    return dict(rules=rules,default=BASE,manifest_sha256=digest(MAN),guard_sha256=digest(Path(__file__).with_name("atlas_05_tb043_ocr_guard.py")),production_switch=False,policy="No heldout tuning; rejected output scored as empty; experimental baseline fallback is comparator only, not a validated safety release.")
def aggregate(rows,policy):
    out={}
    for kind in sorted({r["kind"] for r in rows}):
        rr=[r for r in rows if r["kind"]==kind]
        choice=policy["rules"].get(kind,{}).get("choice",BASE)
        out[kind]=dict(baseline=agg(rr,BASE),raw={m:agg(rr,m) for m in METHODS},guarded={m:agg(rr,m,True) for m in METHODS},selected=dict(method=choice,**agg(rr,choice,choice!=BASE)))
    return out
def main(mode,folder,out):
    guard_test();feature_test();segmentation_test()
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    s=json.loads(MAN.read_text())["samples"];cal=[x for x in s if x["split"]=="calibration"];hold=[x for x in s if x["split"]=="holdout"]
    assert len(cal)==6 and len(hold)==7 and not ({x["publication"] for x in cal}&{x["publication"] for x in hold}) and not ({x["sha256"] for x in cal}&{x["sha256"] for x in hold})
    if mode=="calibrate":
        rows=[examine(x,folder) for x in cal];p=fit(rows);write(out/"policy.json",p);write(out/"calibration.json",dict(rows=rows,aggregate=aggregate(rows,p)))
        print("TB043_CALIBRATION",json.dumps(aggregate(rows,p),ensure_ascii=False))
    elif mode=="evaluate":
        f=out/"policy.json";frozen=digest(f);p=json.loads(f.read_text())
        assert not p["production_switch"] and p["manifest_sha256"]==digest(MAN) and p["guard_sha256"]==digest(Path(__file__).with_name("atlas_05_tb043_ocr_guard.py"))
        rows=[examine(x,folder) for x in hold];assert digest(f)==frozen
        result=dict(policy_sha256=frozen,rows=rows,aggregate=aggregate(rows,p),state="experimental_only")
        write(out/"holdout.json",result);print("TB043_HOLDOUT",json.dumps(result["aggregate"],ensure_ascii=False))
    else:raise ValueError("invalid mode")
if __name__=="__main__":main(*sys.argv[1:])
