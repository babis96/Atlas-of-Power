#!/usr/bin/env python3
"""Experimental row-projection segmentation. Calibration only, not a publication gate."""
import hashlib,json,math,re,subprocess,sys,tempfile,unicodedata
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

def threshold(im):
    gray=np.array(im.convert("L").resize((im.width*2,im.height*2),Image.Resampling.LANCZOS))
    return cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,41,15)

def bands(mask):
    """Estimate row bands from ink density without reference text or manual cuts."""
    h,w=mask.shape
    density=np.count_nonzero(mask,axis=1).astype(float)
    smooth=np.convolve(density,np.ones(5)/5,mode="same")
    peak=float(np.percentile(smooth,90))
    if peak<max(2,w*.002):return []
    active=smooth>=max(2,w*.002,peak*.12)
    indices=np.flatnonzero(active)
    if not len(indices):return []
    groups=np.split(indices,np.where(np.diff(indices)>max(3,round(h*.018)))[0]+1)
    groups=[g for g in groups if len(g)>=max(5,round(h*.025))]
    if not groups:return []
    cuts=[0]+[(int(a[-1])+int(b[0])+1)//2 for a,b in zip(groups,groups[1:])]+[h]
    return [(a,b) for a,b in zip(cuts,cuts[1:]) if b>a]

def nfc(s):return " ".join(unicodedata.normalize("NFC",s).split())
def distance(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        e=[i]
        for j,y in enumerate(b,1):e.append(min(e[-1]+1,d[j]+1,d[j-1]+(x!=y)))
        d=e
    return d[-1]
def metrics(ref,out):
    a,b=nfc(ref),nfc(out)
    ce,we=distance(a,b),distance(a.split(),b.split())
    return dict(chars=len(a),words=len(a.split()),edits=ce,word_edits=we,cer=ce/len(a),wer=we/len(a.split()))
def ocr(mask,lang,psm):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"crop.png"
        Image.fromarray(255-mask).save(p)
        return subprocess.check_output(["tesseract",str(p),"stdout","-l",lang,"--psm",str(psm)],stderr=subprocess.DEVNULL,text=True)
def selftest():
    m=np.zeros((100,200),np.uint8)
    assert bands(m)==[]
    m[10:30,15:185]=255;m[60:82,15:185]=255
    assert len(bands(m))==2 and bands(m)[0][0]==0 and bands(m)[-1][-1]==100
    m=np.zeros((100,200),np.uint8);m[25:60,15:185]=255
    assert bands(m)==[(0,100)]
    assert metrics("α\u0313","ἀ")["cer"]==0
    assert metrics("ἄ","α")["cer"]==1
def main(directory,out):
    selftest()
    r=json.loads(Path("docs/atlas-05/tb032-review.json").read_text())
    rows=[]
    for ref in r["polytonic"]["refs"]:
        paths=list(Path(directory).rglob(ref["file"]))
        assert len(paths)==1,(ref["file"],paths)
        p=paths[0];assert hashlib.sha256(p.read_bytes()).hexdigest()==ref["sha256"]
        with Image.open(p) as im:mask=threshold(im.crop(ref["box"]))
        bs=bands(mask)
        for lang in ("ell","grc","ell+grc"):
            raw=ocr(mask,lang,6)
            auto=" ".join(ocr(np.pad(mask[a:b],((12,12),(12,12))),lang,7) for a,b in bs) if bs else ""
            rows.append(dict(id=ref["id"],lang=lang,bands=bs,block=metrics(ref["reference"],raw),automatic=metrics(ref["reference"],auto),manual_cut=ref["manual_cut"],cut_error_pixels=(abs(bs[0][1]/2-ref["manual_cut"]) if len(bs)==2 and ref["manual_cut"] is not None else None),expected_lines=(2 if ref["manual_cut"] is not None else 1),scope="previously examined calibration crop, not independent holdout"))
    Path(out).write_text(json.dumps({"state":"calibration_only","normalization":"NFC whitespace collapse, accents preserved","rows":rows},ensure_ascii=False,indent=2))
    print("TB033_LINE_CALIBRATION",json.dumps(rows))
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--selftest":selftest();print("TB033_SYNTHETIC_PASS")
    else:main(*sys.argv[1:])
