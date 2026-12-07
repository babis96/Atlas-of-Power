#!/usr/bin/env python3
"""Compare body-core projection with original line segmentation; no publication."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from atlas_05_tb033_line_segmentation import threshold,bands,metrics,ocr,selftest

def core_bands(mask):
    base=bands(mask)
    if not base:return base
    h,w=mask.shape
    d=np.count_nonzero(mask,axis=1).astype(float)
    smooth=np.convolve(d,np.ones(9)/9,mode="same")
    peak=float(np.percentile(smooth,90))
    ix=np.flatnonzero(smooth>=max(2,w*.002,peak*.40))
    if not len(ix):return base
    groups=np.split(ix,np.where(np.diff(ix)>max(3,round(h*.04)))[0]+1)
    groups=[g for g in groups if len(g)>=max(5,round(h*.04))]
    # Coherent core heights may override fragmented low-density bands.
    if not groups:return base
    if len(groups)>1 and min(len(g) for g in groups)<.55*max(len(g) for g in groups):return base
    cuts=[0]+[(int(a[-1])+int(b[0])+1)//2 for a,b in zip(groups,groups[1:])]+[h]
    return list(zip(cuts,cuts[1:]))
def main(directory,out):
    selftest()
    r=json.loads(Path("docs/atlas-05/tb032-review.json").read_text())
    refs=r["polytonic"]["refs"]
    extra=dict(refs[0],id="1791-following-two-lines",box=[38,1735,858,1844],reference="διὰ τοῦτο ϗ πρέπει νὰ συγκινωνηθῇ μὲ ὅλον ὁποῦ αὐτὴ ἡ συμμαχία κατὰ τά-",manual_cut=53)
    rows=[]
    for ref in [*refs,extra]:
        paths=list(Path(directory).rglob(ref["file"]));assert len(paths)==1
        p=paths[0];assert hashlib.sha256(p.read_bytes()).hexdigest()==ref["sha256"]
        with Image.open(p) as im:mask=threshold(im.crop(ref["box"]))
        for name,bs in (("original",bands(mask)),("core",core_bands(mask))):
            for lang in ("ell","grc","ell+grc"):
                pred=" ".join(ocr(np.pad(mask[a:b],((12,12),(12,12))),lang,7) for a,b in bs) if bs else ""
                rows.append(dict(id=ref["id"],method=name,lang=lang,bands=bs,metrics=metrics(ref["reference"],pred),cut_error_pixels=(abs(bs[0][1]/2-ref["manual_cut"]) if len(bs)==2 and ref["manual_cut"] is not None else None),scope="new nonoverlapping same-document crop, provisional visual transcription; not independent document" if ref is extra else "calibration"))
    Path(out).write_text(json.dumps(dict(state="experimental",rows=rows),ensure_ascii=False,indent=2))
    print("TB034_LINE_CORE",json.dumps(rows))
if __name__=="__main__":main(*sys.argv[1:])
