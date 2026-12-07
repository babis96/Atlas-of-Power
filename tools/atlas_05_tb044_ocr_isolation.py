#!/usr/bin/env python3
"""Experimental ornament isolation: only remove isolated elongated components.
Do not strip accents or connected decorations; uncertain content remains intact.
"""
import cv2,numpy as np
from PIL import Image
def isolate(im):
    g=np.asarray(im.convert("L"),dtype=np.uint8)
    h,w=g.shape
    mask=cv2.threshold(g,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask,connectivity=8)
    clean=g.copy();removed=[]
    for i,(x,y,bw,bh,area) in enumerate(stats[1:],1):
        horizontal=bw>=w*.75 and bh<=max(2,h*.045) and bw>=25*bh
        vertical=bh>=h*.85 and bw<=max(2,w*.025) and bh>=25*bw
        if horizontal or vertical:
            clean[labels==i]=255;removed.append([int(x),int(y),int(bw),int(bh),int(area)])
    m=cv2.threshold(clean,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
    _,_,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
    # Large glyph proxies; small marks intentionally left untouched.
    hh=[int(bh) for x,y,bw,bh,a in st[1:] if 3<=bw<=w*.45 and 4<=bh<=h*.95 and a>=12 and .12<=bw/bh<=3]
    height=float(np.percentile(hh,65)) if len(hh)>=3 else None
    scale=min(3,max(.4,40/height)) if height else 1
    scale=min(scale,2400/max(w,h))
    out=Image.fromarray(clean).resize((max(1,round(w*scale)),max(1,round(h*scale))),Image.Resampling.LANCZOS)
    return out,dict(removed_isolated_rules=removed,component_height_proxy=height,scale=scale,source_size=[w,h],output_size=list(out.size))
def selftest():
    from PIL import ImageDraw
    im=Image.new("L",(300,100),255);d=ImageDraw.Draw(im)
    d.rectangle((5,5,294,6),fill=0)
    for x in (40,90,140,190):
        d.rectangle((x,40,x+10,65),fill=0);d.rectangle((x+3,33,x+5,35),fill=0)
    o,f=isolate(im)
    assert len(f["removed_isolated_rules"])==1 and f["component_height_proxy"]==26
    assert np.count_nonzero(np.asarray(o)<128)>0
    blank,meta=isolate(Image.new("L",(100,100),255))
    assert not meta["removed_isolated_rules"] and meta["component_height_proxy"] is None
if __name__=="__main__":
    selftest();print("TB044_ISOLATION_FIXTURES_PASS")
