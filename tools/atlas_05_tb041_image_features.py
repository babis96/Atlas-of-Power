#!/usr/bin/env python3
"""Experimental OCR morphology descriptors, with no recognition or automatic production switch."""
import numpy as np
import cv2
from PIL import Image
def features(im):
    g=np.asarray(im.convert("L"),dtype=np.uint8)
    if g.ndim!=2 or min(g.shape)<8:raise ValueError("crop too small")
    h,w=g.shape
    bg=np.array([np.percentile(t,90) for a in np.array_split(g,4,axis=0) for t in np.array_split(a,4,axis=1)],dtype=float)
    contrast=float(np.percentile(g,95)-np.percentile(g,5))
    spread=float(np.percentile(bg,90)-np.percentile(bg,10))
    mask=cv2.threshold(g,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
    n,_,stats,_=cv2.connectedComponentsWithStats(mask,connectivity=8)
    # Components are not assumed to be complete characters: diacritics and ligatures remain separate.
    boxes=[(int(x[2]),int(x[3])) for x in stats[1:] if x[4]>=3 and 2<=x[2]<=w*.3 and 2<=x[3]<=h*.8]
    density=float(np.count_nonzero(mask)/mask.size)
    active=np.count_nonzero(mask,axis=1)>=max(2,round(w*.01))
    edges=np.flatnonzero(np.diff(np.r_[False,active,False].astype(int)))
    bands=[(int(a),int(b)) for a,b in zip(edges[::2],edges[1::2]) if b-a>=2]
    gaps=[bands[i+1][0]-bands[i][1] for i in range(len(bands)-1)]
    return dict(width=w,height=h,contrast=contrast,background_spread=spread,ink_fraction=density,components=len(boxes),
        median_component_height_px=float(np.median([b[1] for b in boxes])) if boxes else None,
        median_component_width_px=float(np.median([b[0] for b in boxes])) if boxes else None,
        median_component_height_relative=float(np.median([b[1] for b in boxes])/h) if boxes else None,
        horizontal_ink_bands=len(bands),median_band_gap_px=float(np.median(gaps)) if gaps else None,
        caveat="Connected components and horizontal ink bands are proxies; no claim of actual character size or text line segmentation.")
def selftest():
    from PIL import ImageDraw
    blank=Image.new("L",(200,100),255);f=features(blank)
    assert f["ink_fraction"]==0 and f["components"]==0 and f["median_component_height_px"] is None
    a=blank.copy();d=ImageDraw.Draw(a)
    for y in (15,60):
        for x in range(10,180,20):d.rectangle((x,y,x+7,y+11),fill=0)
    v=features(a);assert v["components"]==18 and v["median_component_height_px"]==12 and v["horizontal_ink_bands"]==2 and v["median_band_gap_px"]==33
    assert 0<v["ink_fraction"]<1 and v["background_spread"]==0
    b=Image.fromarray(np.tile(np.linspace(80,255,200,dtype=np.uint8),(100,1)))
    assert features(b)["background_spread"]>v["background_spread"]
    assert features(a)==features(a)
if __name__=="__main__":
    selftest();print("TB041_FEATURE_FIXTURES_PASS")
