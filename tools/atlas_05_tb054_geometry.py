#!/usr/bin/env python3
"""Experimental masthead segmentation; never imported by production OCR."""
import argparse, hashlib, json, subprocess, tempfile, unicodedata
from pathlib import Path
import cv2
import numpy as np

def norm(s):
    return " ".join(unicodedata.normalize("NFC",s).split())

def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nextrow=[i]
        for j,y in enumerate(b,1):
            nextrow.append(min(row[j]+1,nextrow[-1]+1,row[j-1]+(x!=y)))
        row=nextrow
    return row[-1]

def components(gray):
    h,w=gray.shape
    _,b=cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    border=np.concatenate((b[0,:],b[-1,:],b[:,0],b[:,-1]))
    mask=255-b if np.median(border)>127 else b
    _,labels,stats,_=cv2.connectedComponentsWithStats(mask,8)
    # Explicit experimental thresholds, not recovered exact TB053 parameters.
    boxes=[]
    for i,(x,y,bw,bh,area) in enumerate(stats[1:],1):
        if area<max(8,int(h*w*.00005)) or bh<max(3,h*.04) or bw<2:continue
        if bw>.85*w or bh>.95*h:continue
        boxes.append((int(x),int(y),int(bw),int(bh),i))
    return labels,boxes

def overlap(a,b):
    return max(0,min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1]))/min(a[3],b[3])

def lines(boxes):
    groups=[]
    for box in sorted(boxes,key=lambda b:(b[1]+b[3]/2,b[0],b[4])):
        scores=[max(overlap(box,b) for b in g) for g in groups]
        if scores and max(scores)>.5:groups[scores.index(max(scores))].append(box)
        else:groups.append([box])
    return [sorted(g,key=lambda b:b[0]) for g in sorted(groups,key=lambda g:min(b[1] for b in g))]

def render(labels,boxes):
    x=min(b[0] for b in boxes);y=min(b[1] for b in boxes)
    r=max(b[0]+b[2] for b in boxes);d=max(b[1]+b[3] for b in boxes)
    region=labels[y:d,x:r]
    image=np.where(np.isin(region,[b[4] for b in boxes]),0,255).astype(np.uint8)
    image=cv2.resize(image,(max(1,round(image.shape[1]*64/image.shape[0])),64),interpolation=cv2.INTER_NEAREST)
    return cv2.copyMakeBorder(image,12,12,12,12,cv2.BORDER_CONSTANT,value=255)

def recognize(image,psm,tessdata):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"crop.png"
        assert cv2.imwrite(str(p),image)
        cmd=["tesseract",str(p),"stdout","--tessdata-dir",str(tessdata),"-l","ell","--oem","1","--psm",str(psm),"-c","tessedit_do_invert=0"]
        return norm(subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=30).stdout)

def evaluate(manifest,root,tessdata,split):
    result=[]
    samples=json.loads(manifest.read_text())["samples"]
    families={s["publication"] for s in samples if s["split"]=="calibration"}
    assert not families & {s["publication"] for s in samples if s["split"]=="holdout"}
    for s in samples:
        if s["split"]!=split or s["kind"]!="masthead":continue
        p=root/s["path"]
        assert p.resolve().is_relative_to(root.resolve())
        assert hashlib.sha256(p.read_bytes()).hexdigest()==s["sha256"]
        img=cv2.imread(str(p),cv2.IMREAD_GRAYSCALE);assert img is not None
        x,y,r,d=s["box"];assert 0<=x<r<=img.shape[1] and 0<=y<d<=img.shape[0]
        labels,boxes=components(img[y:d,x:r]);groups=lines(boxes)
        ref=norm(s["reference"]);assert ref
        for mode,units,psm,sep in [("lines",[g for g in groups],7," "),("glyphs",[[b] for g in groups for b in g],10,"")]:
            pred=norm(sep.join(recognize(render(labels,g),psm,tessdata) for g in units))
            result.append(dict(id=s["id"],mode=mode,split=split,components=len(boxes),lines=len(groups),chars=len(ref),char_errors=distance(ref,pred),words=len(ref.split()),word_errors=distance(ref.split(),pred.split())))
    assert result
    return result

def selftest():
    assert distance("abc","axc")==1 and distance([],["x"])==1
    im=np.full((100,200),255,np.uint8);im[15:50,10:25]=0;im[17:49,45:60]=0;im[65:90,80:95]=0
    for sample in (im,255-im):
        lab,b=components(sample);assert len(b)==3
        g=lines(b);assert sorted(map(len,g))==[1,2]
        assert render(lab,g[0]).shape[0]==88
    print("TB054_GEOMETRY_SYNTHETIC_PASS")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--manifest",type=Path);p.add_argument("--root",type=Path);p.add_argument("--tessdata",type=Path);p.add_argument("--split",choices=["calibration","holdout"],default="calibration");p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.selftest:selftest()
    else:
        assert all((a.manifest,a.root,a.tessdata,a.out))
        rows=evaluate(a.manifest,a.root,a.tessdata,a.split)
        meta=dict(state="experimental_only",opencv=cv2.__version__,engine=subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0],tessdata_sha256=hashlib.sha256((a.tessdata/"ell.traineddata").read_bytes()).hexdigest(),manifest_sha256=hashlib.sha256(a.manifest.read_bytes()).hexdigest(),rows=rows)
        a.out.write_text(json.dumps(meta,indent=2)+"\n")
