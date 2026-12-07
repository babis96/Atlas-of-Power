#!/usr/bin/env python3
"""Exploratory test on two publication families; fixed preprocessing, no fitted selector."""
import hashlib,json,sys,tempfile,subprocess
from pathlib import Path
from PIL import Image
from atlas_05_tb044_tsv_literal import tsv,selftest as tsv_test
from atlas_05_tb043_ocr_evaluate import agg,metrics,features,variants,recognize,core_bands,guard
from atlas_05_tb044_ocr_isolation import isolate,selftest
MAN=Path("docs/atlas-05/tb044-ocr-frozen-split.json")
BASE="adaptive_ell_grc"
METHODS=("gray_block","isolated_block")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def crop(ref,folder):
    p=Path(folder)/ref["path"];assert digest(p)==ref["sha256"]
    if ref.get("pdf_page"):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"page"
            subprocess.run(["pdftoppm","-f",str(ref["pdf_page"]),"-l",str(ref["pdf_page"]),"-r",str(ref["dpi"]),"-singlefile","-png",str(p),str(target)],check=True,timeout=60)
            with Image.open(str(target)+".png") as im:
                assert list(im.size)==ref["render_size"]
                return im.crop(ref["box"]).copy()
    with Image.open(p) as im:return im.crop(ref["box"]).copy()
def examine(ref,folder):
    im=crop(ref,folder);v=variants(im);bands=core_bands(v["adaptive"])
    base=" ".join(recognize(v["adaptive"][a:b],"ell+grc",True) for a,b in bands)
    scores={BASE:dict(prediction=base,metrics=metrics(ref["reference"],base))}
    isolated,meta=isolate(im)
    for name,img in zip(METHODS,(im,isolated)):
        pred,words,w,h=tsv(variants(img)["gray"],"grc",6)
        g=guard(pred,words,w,h,ref["kind"],features(img)) if ref["kind"]!="body" else None
        scores[name]=dict(prediction=pred,metrics=metrics(ref["reference"],pred),guard=g,guarded_metrics=metrics(ref["reference"],pred if g is None or g["accepted"] else ""),words=words)
    return dict(id=ref["id"],publication=ref["publication"],kind=ref["kind"],split=ref["split"],isolation=meta,scores=scores)
def summary(rows):
    out={}
    for kind in sorted({r["kind"] for r in rows}):
        rr=[r for r in rows if r["kind"]==kind]
        out[kind]={"baseline":agg(rr,BASE),"raw":{m:agg(rr,m) for m in METHODS},"guarded":{m:agg(rr,m,True) for m in METHODS} if kind!="body" else None}
        if kind!="body":
            for m in METHODS:
                rejected=[r["scores"][m]["metrics"] for r in rr if not r["scores"][m]["guard"]["accepted"]]
                out[kind]["guarded"][m]["rejection_cost_chars"]=sum(x["chars"] for x in rejected)
                out[kind]["guarded"][m]["rejection_cost_words"]=sum(x["words"] for x in rejected)
    return out
def main(folder,out):
    selftest();tsv_test();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    frozen=digest(MAN);s=json.loads(MAN.read_text())["samples"];cal=[x for x in s if x["split"]=="calibration"];hold=[x for x in s if x["split"]=="holdout"]
    assert len(cal)==3 and len(hold)==4 and not ({r["publication"] for r in cal}&{r["publication"] for r in hold})
    policy=dict(manifest_sha256=frozen,method_sha256=digest(Path(__file__).with_name("atlas_05_tb044_ocr_isolation.py")),production_switch=False,fitted=False,parser_sha256=digest(Path(__file__).with_name('atlas_05_tb044_tsv_literal.py')),evaluation_state='parser_correctness_repeat_not_new_holdout')
    write(out/"policy.json",policy);ph=digest(out/"policy.json")
    for name,refs in (("calibration",cal),("holdout",hold)):
        rows=[examine(x,folder) for x in refs];assert digest(MAN)==frozen and digest(out/"policy.json")==ph
        result=dict(rows=rows,aggregate=summary(rows),policy_sha256=ph,state="exploratory_two_publications")
        write(out/(name+".json"),result);print("TB044_"+name.upper(),json.dumps(result["aggregate"],ensure_ascii=False))
if __name__=="__main__":main(*sys.argv[1:])
