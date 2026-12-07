#!/usr/bin/env python3
"""TB027: local band segmentation with OCR language/preprocessing comparisons.
Experimental region proposals, not article boundaries or complete-issue certification.
"""
import json,sys,subprocess,tempfile,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from atlas_05_tb026_layout_v2 import analyze as layout_v2,ink_mask,glyph_scale
from atlas_05_tb024_issue_gate import verify_sample_manifest
from atlas_05_tb024_ocr_benchmark import norm,distance

def runs(v,minimum):
    padded=np.r_[False,v,False].astype(int)
    edges=np.flatnonzero(np.diff(padded))
    return [(int(a),int(b)) for a,b in zip(edges[::2],edges[1::2]) if b-a>=minimum]

def local_regions(mask):
    h,w=mask.shape
    # Horizontal whitespace bands from smoothed ink projection; avoid edge margins.
    x0,x1=int(w*.04),int(w*.96);y0,y1=int(h*.04),int(h*.96)
    v=mask[y0:y1,x0:x1].mean(axis=1)
    k=max(3,int(h*.003));v=np.convolve(v,np.ones(k)/k,mode="same")
    active=v[v>.001]
    if not len(active):return []
    base=float(np.percentile(active,65))
    if base<.004:return []
    gaps=runs(v<base*.18,max(4,int(h*.006)))
    cuts=[y0]
    for a,b in gaps:
        cut=y0+(a+b)//2
        if cut-cuts[-1]>=h*.065 and y1-cut>=h*.065:cuts.append(cut)
    cuts.append(y1)
    regions=[]
    for a,b in zip(cuts,cuts[1:]):
        m=mask[a:b,x0:x1]
        if m.mean()<.007:continue
        p=m.mean(axis=0);k=max(3,int(w*.003))
        p=np.convolve(p,np.ones(k)/k,mode="same");active=p[p>.001]
        if not len(active):continue
        base=float(np.percentile(active,65))
        cs=[x0]
        for l,r in runs(p<base*.27,max(4,int(w*.007))):
            cut=x0+(l+r)//2
            if cut-cs[-1]>=w*.09 and x1-cut>=w*.09:cs.append(cut)
        cs.append(x1)
        for l,r in zip(cs,cs[1:]):
            if mask[a:b,l:r].mean()>=.007:regions.append([l,a,r,b])
    return regions

def adaptive(im):
    g=np.asarray(im.convert("L"))
    b=cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,41,15)
    return Image.fromarray(b)

def read(im,lang,psm,p,tsv=False):
    im.save(p)
    q=subprocess.run(["tesseract",str(p),"stdout","-l",lang,"--psm",str(psm)]+(["tsv"] if tsv else []),capture_output=True,text=True,timeout=90,check=True)
    return q.stdout

def benchmark(directory,refs,out):
    src=verify_sample_manifest(directory)
    expected={(x["item"],x["ordinal"]):x for x in refs["pages"]}
    assert set(src)==set(expected)
    assert len(src)==6
    layouts=[];scores=[];auto=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"crop.png"
        for k,s in sorted(src.items()):
            v=expected[k];assert s["http"]["sha256"]==v["sha256"]
            with Image.open(Path(directory)/s["file"]) as im:
                b=layout_v2(im);angle=b["orientation"]["clockwise"]
                regions=[]
                if angle is not None:
                    upright=im.rotate(-angle,expand=True)
                    for page in b["pages"]:
                        l,t,r,bot=page["box"]
                        for x,y,X,Y in local_regions(ink_mask(upright.crop(page["box"]))):
                            regions.append([x+l,y+t,X+l,Y+t])
                layouts.append({"item":k[0],"ordinal":k[1],"sha256":v["sha256"],"expected_clockwise":v["clockwise"],"expected_spread":v["spread"],"v2_orientation":b["orientation"],"v2_spread":b["spread_candidate"],"global_column_count":sum(len(x["columns"]) for x in b["pages"]),"local_region_boxes":regions})
                # bounded automatic local OCR: at most two regions per image.
                if angle is not None:
                    for box in sorted(regions,key=lambda z:(z[3]-z[1])*(z[2]-z[0]),reverse=True)[:2]:
                        cr=upright.crop(box).convert("L");factor=glyph_scale(ink_mask(cr))["scale"]
                        factor=min(factor,2000/max(cr.size))
                        cr=cr.resize((max(1,round(cr.width*factor)),max(1,round(cr.height*factor))),Image.Resampling.LANCZOS)
                        txt=read(cr,"ell",6,p,True)
                        words=[l.split("\t",11) for l in txt.splitlines()[1:] if l.startswith("5\t")]
                        n=sum(len(v)==12 and bool(v[11].strip()) for v in words)
                        auto.append({"item":k[0],"ordinal":k[1],"box":box,"recognized_tokens":n})
                for ref in refs["regions"]:
                    if (ref["item"],ref["ordinal"])!=k:continue
                    x,y,X,Y=ref["box"];assert 0<=x<X<=im.width and 0<=y<Y<=im.height
                    cr=im.crop(ref["box"]).convert("L")
                    up=cr.resize((2*cr.width,2*cr.height),Image.Resampling.LANCZOS)
                    a=norm(ref["reference"]);row={"id":ref["id"],"item":k[0],"ordinal":k[1],"reference_chars":len(a),"reference_words":len(a.split()),"scores":{}}
                    for lang in ("ell","ell+grc","grc+ell"):
                        for name,img in (("raw",cr),("up2",up),("adaptive2",adaptive(up))):
                            b=norm(read(img,lang,ref["psm"],p))
                            row["scores"][lang+":"+name]={"edits":distance(a,b),"word_edits":distance(a.split(),b.split())}
                    scores.append(row)
    agg={}
    for name in scores[0]["scores"]:
        for group,rr in (("all",scores),("body",[r for r in scores if r["id"].startswith("body")])):
            c=sum(r["reference_chars"] for r in rr);w=sum(r["reference_words"] for r in rr)
            e=sum(r["scores"][name]["edits"] for r in rr);we=sum(r["scores"][name]["word_edits"] for r in rr)
            agg.setdefault(name,{})[group]={"chars":c,"words":w,"edits":e,"word_edits":we,"cer":e/c,"wer":we/w}
    report={"scope":"new image holdout, all six single upright pages; model visual references, no fresh spread positive or human reference; region proposals not article ground truth","layout":layouts,"metrics":{"pages":len(layouts),"orientation_correct":sum(r["v2_orientation"]["clockwise"]==r["expected_clockwise"] for r in layouts),"orientation_abstain":sum(r["v2_orientation"]["clockwise"] is None for r in layouts),"spread_false_positive":sum(r["v2_spread"] and not r["expected_spread"] for r in layouts),"local_regions":sum(len(r["local_region_boxes"]) for r in layouts),"auto_ocr_runs":len(auto)},"ocr":scores,"aggregate":agg,"automatic_ocr":auto,"tesseract":subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0]}
    Path(out).write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("TB027_MEASURED_NOT_CERTIFIED",json.dumps(report["metrics"]))

def selftest():
    from PIL import ImageDraw
    im=Image.new("L",(800,1000),255);d=ImageDraw.Draw(im)
    for yy,cols in ((100,(50,440)),(550,(50,300,550))):
        for x in cols:
            for y in range(yy,yy+300,20):
                for xx in range(x,x+190,15):d.rectangle((xx,y,xx+7,y+7),fill=0)
    rr=local_regions(ink_mask(im));assert len(rr)>=4
    assert all(0<=a<c<=800 and 0<=b<e<=1000 for a,b,c,e in rr)
    assert not local_regions(np.zeros((1000,800),dtype=bool))
    print("TB027_SYNTHETIC_LOCAL_LAYOUT_PASS")

if __name__=="__main__":
    selftest();benchmark(sys.argv[1],json.loads(Path(sys.argv[2]).read_text()),sys.argv[3])
