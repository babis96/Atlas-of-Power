#!/usr/bin/env python3
"""Real-image validation of layout hypotheses, with a second-title holdout.
Model visual labels, not independent human ground truth. No OCR text persisted.
"""
import json,sys,tempfile,subprocess
from pathlib import Path
from PIL import Image
from atlas_05_tb024_issue_gate import verify_sample_manifest
from atlas_05_tb024_ocr_benchmark import norm,distance
from atlas_05_tb026_layout_v2 import analyze,ink_mask,glyph_scale,selftest

def main(new,laos,out):
    selftest()
    ss=verify_sample_manifest(new);ls=verify_sample_manifest(laos)
    assert len(ss)==16 and len(ls)==8
    # expected correction in clockwise degrees, manually read image orientation.
    specs=[(new,ss,"3_713",15,270,True),(new,ss,"3_713",18,0,True),(new,ss,"3_713",13,0,False),(new,ss,"3_1107",12,0,True),(new,ss,"3_1107",14,0,False)]
    specs.extend((laos,ls,"3_1728",n,0,False) for n in range(5,12))
    rows=[]
    for root,src,id,n,angle,spread in specs:
        s=src[("000114-"+id+"manifest",n)]
        with Image.open(Path(root)/s["file"]) as im:r=analyze(im)
        rows.append({"item":s["item"],"ordinal":n,"sha256":s["http"]["sha256"],"expected_clockwise":angle,"expected_spread":spread,**r})
    assert len(rows)==12
    # binding leaf is a negative observation, not a newspaper page.
    s=ls[("000114-3_1728manifest",4)]
    with Image.open(Path(laos)/s["file"]) as im:binding=analyze(im)
    metrics={}
    for group,rr in (("all",rows),("laos",[r for r in rows if "1728" in r["item"]]),("imerisia",[r for r in rows if "1728" not in r["item"]])):
        eligible=[r for r in rr if r["orientation"]["clockwise"] is not None]
        metrics[group]={"pages":len(rr),"orientation_abstained":len(rr)-len(eligible),"orientation_correct":sum(r["orientation"]["clockwise"]==r["expected_clockwise"] for r in eligible),"spread_correct_if_oriented":sum(r["spread_candidate"]==r["expected_spread"] for r in eligible),"spread_expected":sum(r["expected_spread"] for r in rr),"spread_detected":sum(r["spread_candidate"] for r in rr),"multi_column_candidates":sum(any(len(p["columns"])>1 for p in r["pages"]) for r in rr)}
    # Two unseen crops from Laos page 2. They test recognition, not automatic segmentation.
    s=ls[("000114-3_1728manifest",6)]
    refs=[("date",[1610,83,2140,130],"ΤΕΤΑΡΤΗ 3 ΙΑΝΟΥΑΡΙΟΥ 1996",7),("body",[1575,205,2120,350],"Δίσεκτο το '96 κι είχαν 'τρελληθεί' τις τε- λευταίες μέρες του 1995 οι παπάδες να πα- ντρεύουν ζευγάρια τα οποία θέλαν να απο- φύγουν το νέο χρόνο για προληπτικούς λό- γους.",6)]
    def score(im,psm,ref,p):
        im.save(p)
        q=subprocess.run(["tesseract",str(p),"stdout","-l","ell","--psm",str(psm)],capture_output=True,text=True,timeout=45,check=True)
        a,b=norm(ref),norm(q.stdout)
        return {"chars":len(a),"words":len(a.split()),"edits":distance(a,b),"word_edits":distance(a.split(),b.split()),"cer":distance(a,b)/len(a),"wer":distance(a.split(),b.split())/len(a.split())}
    crops=[]
    with Image.open(Path(laos)/s["file"]) as im,tempfile.TemporaryDirectory() as d:
        p=Path(d)/"crop.png"
        for name,box,reference,psm in refs:
            crop=im.crop(box).convert("L");scale=glyph_scale(ink_mask(crop))
            factor=scale["scale"]
            resized=crop.resize((round(crop.width*factor),round(crop.height*factor)),Image.Resampling.LANCZOS)
            crops.append({"name":name,"box":box,"reference":reference,"sha256":s["http"]["sha256"],"scale":scale,"raw":score(crop,psm,reference,p),"adaptive":score(resized,psm,reference,p)})
        # Actually execute OCR on automatically proposed column boxes of Laos p2.
        layout=next(r for r in rows if "1728" in r["item"] and r["ordinal"]==6)
        col_metrics=[]
        eligible=[r for r in rows if "1728" in r["item"] and r["orientation"]["clockwise"]==0 and not r["spread_candidate"] and any(len(p["columns"])>1 for p in r["pages"])]
        if eligible:
            layout=next((r for r in eligible if r["ordinal"]==6),eligible[0])
            sample=ls[(layout["item"],layout["ordinal"])]
            auto_image=Image.open(Path(laos)/sample["file"])
            for page in layout["pages"]:
                for box in page["columns"][:8]:
                    cr=auto_image.crop(box).convert("L");factor=page["scale"]["scale"]
                    cr=cr.resize((round(cr.width*factor),round(cr.height*factor)),Image.Resampling.LANCZOS);cr.save(p)
                    q=subprocess.run(["tesseract",str(p),"stdout","-l","ell","--psm","6","tsv"],capture_output=True,text=True,timeout=90,check=True)
                    words=[l.split("\t",11) for l in q.stdout.splitlines()[1:] if l.startswith("5\t")]
                    conf=[float(w[10]) for w in words if len(w)==12 and w[11].strip() and float(w[10])>=0]
                    col_metrics.append({"ordinal":layout["ordinal"],"sha256":sample["http"]["sha256"],"box":box,"recognized_tokens":len(conf),"mean_engine_confidence":sum(conf)/len(conf) if conf else None})
    Path(out).write_text(json.dumps({"scope":"Regression on same model-labelled images used to diagnose v1; not fresh independent layout holdout. Two manually cropped Laos OCR references; confidence is not accuracy; no complete issue claims","tesseract":subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0],"metrics":metrics,"rows":rows,"binding_leaf_negative":binding,"holdout_crops":crops,"automatic_column_ocr":col_metrics},ensure_ascii=False,indent=2))
    print("TB026_LAYOUT_MEASUREMENTS",json.dumps(metrics))

if __name__=="__main__":main(*sys.argv[1:])
