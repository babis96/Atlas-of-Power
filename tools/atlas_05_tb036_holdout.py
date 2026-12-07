#!/usr/bin/env python3
"""Frozen cross-publication holdout. Never optimize on these references."""
import json,sys,hashlib,time,urllib.request
from io import BytesIO
from pathlib import Path
import numpy as np
from PIL import Image
from atlas_05_tb033_line_segmentation import threshold,bands,metrics,ocr
from atlas_05_tb034_line_core_v2 import core_bands
def main(out):
    refs=json.loads(Path("docs/atlas-05/tb036-polytonic-holdout.json").read_text())
    rows=[];acquisition=[]
    for r in refs["samples"]:
        req=urllib.request.Request(r["url"],headers={"User-Agent":"AtlasOfPower historical OCR research/0.5 (bounded public domain sample)"})
        try:
            with urllib.request.urlopen(req,timeout=30) as f:
                assert f.status==200 and f.headers.get_content_type() in ("image/jpeg","image/png")
                b=f.read(4*1024*1024+1)
            assert len(b)<=4*1024*1024
            if r.get("sha1"):assert hashlib.sha1(b).hexdigest()==r["sha1"]
            with Image.open(BytesIO(b)) as im:
                assert list(im.size)==r["size"]
                w,h=im.size
                box=[round(v*(w if i%2==0 else h)) for i,v in enumerate(r["box_fraction"])]
                mask=threshold(im.crop(box))
            acquisition.append(dict(id=r["id"],sha256=hashlib.sha256(b).hexdigest(),box=box,status="retrieved"))
        except Exception as e:
            acquisition.append(dict(id=r["id"],status="blocked_or_failed",error=str(e)));continue
        for method,bs in (("block",None),("original",bands(mask)),("core_v2",core_bands(mask))):
            for lang in ("ell","grc","ell+grc"):
                pred=ocr(mask,lang,6) if bs is None else " ".join(ocr(np.pad(mask[a:b],((12,12),(12,12))),lang,7) for a,b in bs)
                rows.append(dict(id=r["id"],method=method,lang=lang,metrics=metrics(r["reference"],pred),bands=bs,line_count_correct=None if bs is None else len(bs)==r["expected_lines"]))
        time.sleep(2)
    result=dict(scope=refs["scope"],acquisition=acquisition,rows=rows)
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("TB036_HOLDOUT",json.dumps(result))
    if len(rows)!=9*len(refs["samples"]):raise SystemExit("Incomplete holdout; no certification")
if __name__=="__main__":main(sys.argv[1])
