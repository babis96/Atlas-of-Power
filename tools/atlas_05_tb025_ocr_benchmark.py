#!/usr/bin/env python3
"""Compare bounded licensed interior crops and a separately rotated header.
No OCR article text or image bytes are persisted by this benchmark.
"""
import json,sys,subprocess,tempfile,os
from pathlib import Path
from PIL import Image
import numpy as np
from atlas_05_tb024_ocr_benchmark import norm,distance
from atlas_05_tb024_issue_gate import verify_sample_manifest

def skew(im):
    def score(a):
        r=im.rotate(a,resample=Image.Resampling.BICUBIC,fillcolor=255,expand=True)
        v=np.asarray(r);proj=(v<150).sum(axis=1)/max(1,v.shape[1])
        return np.var(proj)
    return max([i/2 for i in range(-6,7)],key=lambda a:(score(a),-abs(a)))

def run(content_dir,new_dir,refs):
    sources=verify_sample_manifest(content_dir);later=verify_sample_manifest(new_dir)
    def crop(r,d,ss):
        s=ss[(r["item"],r["ordinal"])]
        assert s["http"]["sha256"]==r["image_sha256"]
        with Image.open(Path(d)/s["file"]) as im:
            x,y,X,Y=r["box"];assert 0<=x<X<=im.width and 0<=y<Y<=im.height
            return im.crop(r["box"]).convert("L")
    result=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"crop.png"
        def score(im,psm,ref):
            im.save(p)
            q=subprocess.run(["tesseract",str(p),"stdout","-l","ell","--psm",str(psm)],capture_output=True,text=True,timeout=30,check=True,env={**os.environ,"OMP_THREAD_LIMIT":"1"})
            a,b=norm(ref),norm(q.stdout)
            return {"edits":distance(a,b),"word_edits":distance(a.split(),b.split())}
        for r in refs["regions"]:
            im=crop(r,content_dir,sources);angle=skew(im)
            up=im.resize((im.width*2,im.height*2),Image.Resampling.LANCZOS)
            desk=up.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True,fillcolor=255)
            variants={"raw6":(im,6),"raw11":(im,11),"upscale6":(up,6),"deskew6":(desk,6),"deskew4":(desk,4)}
            result.append({"region":r["region"],"item":r["item"],"ordinal":r["ordinal"],"box":r["box"],"reference_chars":len(norm(r["reference"])),"reference_words":len(norm(r["reference"]).split()),"angle":angle,"scores":{k:score(img,psm,r["reference"]) for k,(img,psm) in variants.items()}})
        r=refs["orientation"];im=crop(r,new_dir,later);rotation={}
        for angle in (0,90,180,270):
            d=im.rotate(angle,expand=True);d=d.resize((d.width*2,d.height*2))
            rotation[str(angle)]=score(d,7,r["reference"])
    agg={}
    for name in variants:
        for group,rr in (("all",result),("body",[r for r in result if r["region"].startswith("body")])):
            c=sum(r["reference_chars"] for r in rr);w=sum(r["reference_words"] for r in rr)
            ce=sum(r["scores"][name]["edits"] for r in rr);we=sum(r["scores"][name]["word_edits"] for r in rr)
            agg.setdefault(name,{})[group]={"chars":c,"words":w,"edits":ce,"word_edits":we,"cer":ce/c,"wer":we/w}
    assert len(result)==5 and all(v["all"]["chars"]==702 and v["all"]["words"]==104 and v["body"]["chars"]==630 and v["body"]["words"]==93 for v in agg.values())
    return {"scope":refs["scope"],"tesseract":subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0],"regions":result,"aggregate":agg,"orientation":rotation,"orientation_reference_chars":len(norm(refs["orientation"]["reference"])),"orientation_reference_words":len(norm(refs["orientation"]["reference"]).split())}

if __name__=="__main__":
    r=run(sys.argv[1],sys.argv[2],json.loads(Path(sys.argv[3]).read_text()))
    Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2))
    print("TB025_OCR_MEASUREMENT_NOT_CERTIFICATION",json.dumps(r["aggregate"],ensure_ascii=False))
