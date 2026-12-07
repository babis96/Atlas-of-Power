#!/usr/bin/env python3
"""Frozen TB042 evaluation: baseline, full-crop block, single-line and sparse recognition.
No holdout-informed policy; diagnostic features are not a production classifier."""
import hashlib,json,sys,tempfile,subprocess,collections
from pathlib import Path
import numpy as np
from PIL import Image
from atlas_05_tb033_line_segmentation import metrics,selftest as segmentation_test
from atlas_05_tb034_line_core_v2 import core_bands
from atlas_05_tb037_ocr_calibration import variants,recognize
from atlas_05_tb041_image_features import features,selftest
BASE="adaptive_ell_grc"
METHODS=(BASE,"gray_block_grc","gray_single_grc","gray_sparse_grc","adaptive_block_ell_grc")
MAN=Path("docs/atlas-05/tb042-ocr-frozen-split.json")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def block(mask,lang='grc',psm=6):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"crop.png"
        Image.fromarray(255-np.pad(mask,((12,12),(12,12)))).save(p)
        return subprocess.check_output(["tesseract",str(p),"stdout","-l",lang,"--psm",str(psm)],stderr=subprocess.DEVNULL,text=True,timeout=45)
def examine(ref,folder):
    p=Path(folder)/ref["path"];assert digest(p)==ref["sha256"]
    with Image.open(p) as src:
        box=ref["box"];assert 0<=box[0]<box[2]<=src.width and 0<=box[1]<box[3]<=src.height
        im=src.crop(box);f=features(im);vs=variants(im)
    bands=core_bands(vs["adaptive"])
    predictions={BASE:" ".join(recognize(vs["adaptive"][a:b],"ell+grc",True) for a,b in bands),
        "gray_block_grc":block(vs["gray"]),"gray_single_grc":block(vs["gray"],psm=7),"gray_sparse_grc":block(vs["gray"],psm=11),"adaptive_block_ell_grc":block(vs["adaptive"],lang="ell+grc")}
    return dict(id=ref["id"],publication=ref["publication"],kind=ref["kind"],split=ref["split"],features=f,bands=bands,line_count_correct=len(bands)==ref["expected_lines"],scores={m:dict(prediction=p,metrics=metrics(ref["reference"],p)) for m,p in predictions.items()})
def sums(rows,method):
    v=[r["scores"][method]["metrics"] for r in rows];s={k:sum(m[k] for m in v) for k in ("chars","edits","words","word_edits")}
    return dict(**s,cer=s["edits"]/s["chars"],wer=s["word_edits"]/s["words"])
def fit(rows):
    assert all(r["split"]=="calibration" for r in rows)
    rules={}
    for kind in sorted({r["kind"] for r in rows}):
        rr=[r for r in rows if r["kind"]==kind];pubs=len({r["publication"] for r in rr})
        stats={m:sums(rr,m) for m in METHODS};best=min(METHODS,key=lambda m:stats[m]["cer"])
        # Conservative category rule; morphology collected for subsequent independent research, not fitted to small sample.
        improve=stats[BASE]["cer"]-stats[best]["cer"]
        perpub=all(sums([r for r in rr if r["publication"]==p],best)["cer"]<=sums([r for r in rr if r["publication"]==p],BASE)["cer"] for p in {r["publication"] for r in rr})
        choice=best if pubs>=3 and stats[BASE]["chars"]>=30 and improve>=0.02 and perpub else BASE
        rules[kind]=dict(choice=choice,publications=pubs,statistics=stats,all_publications_noninferior=perpub)
    return dict(default=BASE,rules=rules,manifest_sha256=digest(MAN),production_switch=False,policy="kind-only conservative rule: >=3 publications, >=30 characters, >=2 percentage-point gain, no publication worsened; no morphology fitting")
def aggregate(rows,policy):
    out={}
    for kind in sorted({r["kind"] for r in rows}):
        rr=[r for r in rows if r["kind"]==kind];choice=policy["rules"].get(kind,{}).get("choice",BASE)
        out[kind]={m:sums(rr,m) for m in METHODS};out[kind]["selected"]=dict(method=choice,**sums(rr,choice))
    return out
def main(mode,folder,out):
    selftest();segmentation_test()
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    samples=json.loads(MAN.read_text())["samples"];cal=[x for x in samples if x["split"]=="calibration"];hold=[x for x in samples if x["split"]=="holdout"]
    assert len(cal)==9 and len(hold)==9 and not ({x["publication"] for x in cal}&{x["publication"] for x in hold}) and not ({x["sha256"] for x in cal}&{x["sha256"] for x in hold})
    if mode=="calibrate":
        rows=[examine(x,folder) for x in cal];policy=fit(rows);write(out/"policy.json",policy);write(out/"calibration.json",dict(rows=rows,aggregate=aggregate(rows,policy)))
        print("TB042_CALIBRATION",json.dumps(dict(policy=policy,aggregate=aggregate(rows,policy)),ensure_ascii=False))
    elif mode=="evaluate":
        p=out/"policy.json";frozen=digest(p);policy=json.loads(p.read_text());assert policy["manifest_sha256"]==digest(MAN) and not policy["production_switch"]
        rows=[examine(x,folder) for x in hold];assert digest(p)==frozen
        result=dict(policy_sha256=frozen,rows=rows,aggregate=aggregate(rows,policy),state="experimental_only")
        write(out/"holdout.json",result);print("TB042_HOLDOUT",json.dumps(dict(aggregate=result["aggregate"],line_count_correct=sum(r["line_count_correct"] for r in rows)),ensure_ascii=False))
    else:raise ValueError("invalid mode")
if __name__=="__main__":main(*sys.argv[1:])
