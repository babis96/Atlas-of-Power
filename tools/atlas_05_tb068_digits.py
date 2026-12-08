#!/usr/bin/env python3
"""TB068 isolated-digit experiment. Explicit conditional calibration, never production."""
import argparse,collections,hashlib,json,re,subprocess
from pathlib import Path
import cv2,numpy as np
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def vote(glyph,arm):
    votes=[]
    for h in (32,48,64):
        w=max(1,round(glyph.shape[1]*h/glyph.shape[0]))
        im=cv2.resize(glyph,(w,h),interpolation=cv2.INTER_NEAREST if arm=="greek" else cv2.INTER_CUBIC)
        pad=16 if arm=="greek" else 10
        im=cv2.copyMakeBorder(im,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=255)
        ok,b=cv2.imencode(".png",im);assert ok
        configs=(("ell",10),("grc",10)) if arm=="greek" else (("eng",10),("eng",13))
        for lang,psm in configs:
            args=["tesseract","stdin","stdout","-l",lang,"--psm",str(psm),"-c","tessedit_char_whitelist=0123456789"]
            v=subprocess.run(args,input=b.tobytes(),capture_output=True,check=True,timeout=10).stdout.decode().strip()
            votes.append(v if re.fullmatch("[0-9]",v) else None)
    rank=collections.Counter(v for v in votes if v is not None).most_common()
    v=rank[0][0] if rank and rank[0][1]>=4 and (len(rank)==1 or rank[0][1]>rank[1][1]) else None
    return v,votes
def components(im):
    mask=cv2.threshold(im,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask,8)
    hs=[int(h) for x,y,w,h,a in stats[1:] if a>=4 and h>=3 and w<3*h]
    if not hs:return [],[]
    H=float(np.median(hs));out=[];removed=[]
    for i,(x,y,w,h,a) in enumerate(stats[1:],1):
        if w>=3*h and h<=0.45*H:
            removed.append([int(x),int(y),int(w),int(h)]);continue
        if h<0.45*H or a<4:continue
        if w>1.3*h:return [],removed
        glyph=np.full((h,w),255,np.uint8);glyph[labels[y:y+h,x:x+w]==i]=0
        out.append((int(x),int(y),int(w),int(h),glyph))
    out.sort(key=lambda t:t[0])
    if any(a[0]+a[2]>b[0] for a,b in zip(out,out[1:])):return [],removed
    return out,removed
def predict(im,arm):
    glyphs,rules=components(im);rows=[]
    for x,y,w,h,glyph in glyphs:
        v,votes=vote(glyph,arm);rows.append(dict(box=[x,y,w,h],value=v,votes=votes))
    value="".join(x["value"] for x in rows) if rows and all(x["value"] is not None for x in rows) else None
    return dict(value=value,glyphs=rows,rules=rules)
def main():
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("manifest",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    mh=sha(a.manifest);m=json.loads(a.manifest.read_text());rows=[]
    assert m["state"]=="conditional_calibration_only" and all(x["split"]=="calibration" and x["family"]=="Εστία" for x in m["samples"])
    for x in m["samples"]:
        f=a.folder/x["path"];assert sha(f)==x["sha256"];im=cv2.imread(str(f),0);assert im is not None
        l,t,r,b=x["box"];assert 0<=l<r<=im.shape[1] and 0<=t<b<=im.shape[0]
        for arm in ("greek","latin"):
            pred=predict(im[t:b,l:r],arm);rows.append(dict(**x,**pred,arm=arm,exact=pred["value"]==x["expected"]))
    assert sha(a.manifest)==mh
    tess=Path("/usr/share/tesseract-ocr/5/tessdata")
    models={k:sha(tess/(k+".traineddata")) for k in ("ell","grc","eng")}
    summary={a:dict(exact=sum(x["exact"] for x in rows if x["arm"]==a),total=sum(x["arm"]==a for x in rows),abstained=sum(x["arm"]==a and x["value"] is None for x in rows)) for a in ("greek","latin")}
    report=dict(state="conditional_calibration_only_not_release",engine=subprocess.check_output(["tesseract","--version"],text=True).splitlines()[0],opencv=cv2.__version__,models=models,manifest_sha256=mh,production_switch=False,holdout_evaluated=False,rows=rows,summary=summary)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n");print(json.dumps(summary))
if __name__=="__main__":main()
