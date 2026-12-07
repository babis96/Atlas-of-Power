#!/usr/bin/env python3
"""Experimental automatic newspaper layout v2; no fulltext storage or issue certification."""
import argparse,hashlib,json,re,subprocess,tempfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageOps

def ink_mask(im):
    g=np.asarray(im.convert("L"))
    return cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,41,15)>0

def osd_orientation(im):
    # OSD can abstain on sparse or degraded pages; never silently assert upright.
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"osd.png";im.thumbnail((1800,1800));im.save(p,dpi=(300,300))
        q=subprocess.run(["tesseract",str(p),"stdout","--psm","0","-l","osd"],capture_output=True,text=True,timeout=40)
    rot=re.search(r"Rotate: (0|90|180|270)\b",q.stdout)
    conf=re.search(r"Orientation confidence: ([0-9.]+)",q.stdout)
    confidence=float(conf.group(1)) if conf else None
    return {"clockwise":int(rot.group(1)) if rot and confidence is not None and confidence>=5 else None,"confidence":confidence,"state":"candidate" if rot and confidence is not None and confidence>=5 else "abstain"}

def orientation(im):
    first=osd_orientation(im.copy())
    if first["clockwise"] is not None:return {**first,"method":"osd"}
    # Four-way Greek text evidence, not OCR confidence interpreted as accuracy.
    scores={}
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"orientation.png"
        for angle in (0,90,180,270):
            small=im.rotate(-angle,expand=True);small.thumbnail((1500,1500));small.save(p)
            q=subprocess.run(["tesseract",str(p),"stdout","-l","ell","--psm","11","tsv"],capture_output=True,text=True,timeout=60,check=True)
            score=0.
            for line in q.stdout.splitlines()[1:]:
                v=line.split("\t",11)
                if len(v)!=12 or v[0]!="5":continue
                n=len(re.findall(r"[Α-Ωα-ωάέήίόύώϊϋΐΰ]",v[11]))
                conf=float(v[10])
                if n>=3 and conf>=45:score+=n*conf/100
            scores[angle]=round(score,3)
    best,second=sorted(scores,key=scores.get,reverse=True)[:2]
    accept=scores[best]>=30 and scores[best]>=1.35*max(scores[second],1)
    return {"clockwise":best if accept else None,"confidence":None,"state":"candidate" if accept else "abstain","method":"greek_text_evidence","scores":scores,"osd":first}

def valley_runs(mask,lo=.04,hi=.96,min_fraction=.009):
    # Restrict to central vertical extent to reduce header and footer interference.
    h,w=mask.shape;v=mask[int(h*.12):int(h*.92)].mean(axis=0)
    k=max(3,int(w*.007));smooth=np.convolve(v,np.ones(k)/k,mode="same")
    baseline=float(np.percentile(smooth[int(w*lo):int(w*hi)],65))
    if baseline<.005:return []
    good=(smooth<baseline*.28)
    runs=[];start=None
    for i in range(int(w*lo),int(w*hi)):
        if good[i] and start is None:start=i
        if not good[i] and start is not None:
            if i-start>=max(4,int(w*min_fraction)):runs.append((start,i,float(smooth[start:i].mean()),baseline))
            start=None
    if start is not None and int(w*hi)-start>=max(4,int(w*min_fraction)):runs.append((start,int(w*hi),float(smooth[start:int(w*hi)].mean()),baseline))
    return runs

def split_spread(mask):
    h,w=mask.shape
    if w/h<1.10:return None
    runs=valley_runs(mask,.39,.61,.012)
    eligible=[r for r in runs if .44*w<=(r[0]+r[1])/2<=.56*w]
    if eligible:
        a,b,_,_=max(eligible,key=lambda r:r[1]-r[0]);method="light_gutter"
    else:
        # A binding seam may be dark rather than blank. A landscape aspect ratio
        # and two dense halves are only a weak candidate, not confirmed page count.
        if w/h<1.20:return None
        a,b=int(w*.49),int(w*.51);method="aspect_and_two_ink_halves"
    # Require ink on both sides; a blank binding panel is not a spread.
    if min(mask[:,int(.08*w):a].mean(),mask[:,b:int(.92*w)].mean())<.015:return None
    return ((a+b)//2,method)

def columns(mask):
    h,w=mask.shape
    runs=valley_runs(mask)
    cuts=[0]
    for a,b,_,_ in runs:
        cut=(a+b)//2
        if cut-cuts[-1]>=w*.12 and w-cut>=w*.12:cuts.append(cut)
    cuts.append(w)
    return [[a,0,b,h] for a,b in zip(cuts,cuts[1:])]

def glyph_scale(mask):
    n,_,stats,_=cv2.connectedComponentsWithStats(mask.astype("uint8"),8)
    heights=[int(h) for x,y,w,h,area in stats[1:] if 4<=h<=80 and 2<=w<=h*2.5 and area>=8 and .12<=area/(w*h)<=.95]
    median=float(np.median(heights)) if len(heights)>=30 else None
    factor=min(3.,max(1.,24/median)) if median else 1.
    return {"median_component_height_px":median,"component_count":len(heights),"scale":round(factor,3),"state":"candidate" if median else "abstain"}

def analyze(im,osd=True):
    native=list(im.size)
    o=orientation(im.copy()) if osd else {"clockwise":0,"confidence":None,"state":"synthetic_only"}
    angle=o["clockwise"]
    upright=im.rotate(-angle,expand=True) if angle is not None else im.copy()
    # use native pixel coordinates in oriented image; no claimed native mapping
    mask=ink_mask(upright);h,w=mask.shape;split=split_spread(mask)
    cut,spread_method=split if split is not None else (None,None)
    pages=[[0,0,w,h]] if cut is None else [[0,0,cut,h],[cut,0,w,h]]
    out=[]
    for a,y,b,Y in pages:
        m=mask[:,a:b];cs=columns(m)
        out.append({"box":[a,y,b,Y],"columns":[[x+a,y0,X+a,Y0] for x,y0,X,Y0 in cs],"scale":glyph_scale(m)})
    return {"native_size":native,"oriented_size":[w,h],"orientation":o,"layout_state":"candidate" if angle is not None else "orientation_unresolved","spread_candidate":split is not None,"spread_method":spread_method,"pages":out,"scope":"oriented coordinates, coarse projection candidates; no reading order or complete issue claim"}

def selftest():
    from PIL import ImageDraw
    im=Image.new("L",(800,1000),255);d=ImageDraw.Draw(im)
    for x in (35,425):
        for y in range(130,920,20):
            for xx in range(x,x+310,20):d.rectangle((xx,y,xx+9,y+8),fill=0)
    r=analyze(im,False);assert not r["spread_candidate"] and len(r["pages"][0]["columns"])>=2
    wide=Image.new("L",(1640,1000),255);wide.paste(im,(0,0));wide.paste(im,(840,0))
    r=analyze(wide,False);assert r["spread_candidate"] and len(r["pages"])==2
    blank=analyze(Image.new("L",(1640,1000),255),False)
    assert not blank["spread_candidate"] and blank["pages"][0]["scale"]["state"]=="abstain"
    for r in (r,blank):
        for p in r["pages"]:
            assert 1<=p["scale"]["scale"]<=3
    print("TB026_V2_SYNTHETIC_LAYOUT_PASS 3 cases; not real accuracy")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("images",nargs="*");p.add_argument("--out");a=p.parse_args()
    if a.selftest:selftest()
    if a.images:
        rows=[]
        for f in a.images:
            with Image.open(f) as im:rows.append({"file":Path(f).name,"sha256":hashlib.sha256(Path(f).read_bytes()).hexdigest(),**analyze(im)})
        Path(a.out).write_text(json.dumps(rows,ensure_ascii=False,indent=2))
