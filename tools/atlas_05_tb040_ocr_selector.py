#!/usr/bin/env python3
"""Experimental image-feature selector. Calibration only; frozen policy before independent holdout."""
import hashlib,json,sys,collections
from pathlib import Path
import numpy as np
from PIL import Image
from atlas_05_tb033_line_segmentation import metrics,selftest
from atlas_05_tb034_line_core_v2 import core_bands
from atlas_05_tb037_ocr_calibration import variants,recognize
BASE="adaptive_ell_grc"
ALT="gray_grc"
MANIFEST=Path("docs/atlas-05/tb040-ocr-frozen-split.json")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def features(im):
    g=np.array(im.convert("L"),dtype=np.float64)
    tiles=[float(np.percentile(t,90)) for a in np.array_split(g,4,axis=0) for t in np.array_split(a,4,axis=1) if t.size]
    spread=float(np.percentile(tiles,90)-np.percentile(tiles,10))
    contrast=float(np.percentile(g,95)-np.percentile(g,5))
    return dict(background_spread=spread,contrast=contrast,ink_fraction=float(np.mean(g<128)),category="uneven_or_low_contrast" if spread>=25 or contrast<80 else "even_high_contrast")
def examine(ref,dirs):
    p=Path(dirs[str(ref["artifact"])])/ref["path"]
    assert digest(p)==ref["sha256"]
    assert hashlib.sha1(p.read_bytes()).hexdigest()==ref["sha1"]
    with Image.open(p) as src:
        box=ref["box"];assert 0<=box[0]<box[2]<=src.width and 0<=box[1]<box[3]<=src.height
        im=src.crop(box)
        feat=features(im);vs=variants(im)
    bands=core_bands(vs["adaptive"])
    scores={}
    for name,method,lang in [(BASE,"adaptive","ell+grc"),(ALT,"gray","grc")]:
        pred=" ".join(recognize(vs[method][a:b],lang,True) for a,b in bands)
        scores[name]=dict(metrics=metrics(ref["reference"],pred),prediction=pred)
    return dict(id=ref["id"],publication=ref["publication"],kind=ref["kind"],split=ref["split"],features=feat,bands=bands,line_count_correct=len(bands)==ref["expected_lines"],scores=scores)
def fit(rows):
    assert rows and all(r["split"]=="calibration" for r in rows)
    groups=collections.defaultdict(list)
    for r in rows:groups[(r["kind"],r["features"]["category"])].append(r)
    rules={}
    for (kind,cat),rs in groups.items():
        pubs=len({r["publication"] for r in rs});chars=sum(r["scores"][BASE]["metrics"]["chars"] for r in rs)
        ce={m:sum(r["scores"][m]["metrics"]["edits"] for r in rs)/chars for m in (BASE,ALT)}
        rules[kind+":"+cat]=dict(choice=ALT if pubs>=2 and chars>=120 and ce[BASE]-ce[ALT]>=0.02 and all(r["line_count_correct"] for r in rs) else BASE,publications=pubs,chars=chars,calibration_cer=ce)
    return dict(default=BASE,thresholds=dict(background_spread=25,contrast=80,min_publications=2,min_chars=120,min_cer_gain=0.02),rules=rules,production_switch=False)
def choose(policy,row):
    return policy["rules"].get(row["kind"]+":"+row["features"]["category"],{}).get("choice",policy["default"])
def aggregate(rows,policy):
    out={}
    for kind in sorted({r["kind"] for r in rows}):
        rr=[r for r in rows if r["kind"]==kind]
        for m in (BASE,ALT,"selected"):
            ms=[r["scores"][choose(policy,r) if m=="selected" else m]["metrics"] for r in rr]
            sums={k:sum(v[k] for v in ms) for k in ("chars","edits","words","word_edits")}
            out[kind+":"+m]=dict(**sums,cer=sums["edits"]/sums["chars"],wer=sums["word_edits"]/sums["words"])
    return out
def main(mode,first,fresh,out):
    selftest()
    dirs={"16103968343":first,"16106120899":fresh};out=Path(out);out.mkdir(parents=True,exist_ok=True)
    ref=json.loads(MANIFEST.read_text());samples=ref["samples"]
    assert len(samples)==len({s["sha256"] for s in samples})==6
    cal=[x for x in samples if x["split"]=="calibration"];hold=[x for x in samples if x["split"]=="holdout"]
    assert len(cal)==len(hold)==3 and not ({x["publication"] for x in cal}&{x["publication"] for x in hold})
    if mode=="calibrate":
        rows=[examine(x,dirs) for x in cal]
        policy=fit(rows);policy["manifest_sha256"]=digest(MANIFEST)
        write(out/"selector-policy.json",policy);write(out/"calibration.json",dict(rows=rows,aggregate=aggregate(rows,policy)))
        print("TB040_CALIBRATION",json.dumps(dict(policy=policy,aggregate=aggregate(rows,policy)),ensure_ascii=False))
    elif mode=="evaluate":
        policy=json.loads((out/"selector-policy.json").read_text())
        assert policy["manifest_sha256"]==digest(MANIFEST) and policy["production_switch"] is False
        frozen=digest(out/"selector-policy.json")
        rows=[examine(x,dirs) for x in hold]
        assert frozen==digest(out/"selector-policy.json")
        result=dict(policy_sha256=frozen,rows=[dict(r,selected=choose(policy,r)) for r in rows],aggregate=aggregate(rows,policy),state="experimental_only_no_production_switch")
        write(out/"holdout.json",result);print("TB040_HOLDOUT",json.dumps(result,ensure_ascii=False))
    else:raise ValueError("invalid mode")
if __name__=="__main__":main(*sys.argv[1:])
