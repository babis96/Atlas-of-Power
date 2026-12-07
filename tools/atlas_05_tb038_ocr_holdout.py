#!/usr/bin/env python3
"""Frozen comparison: candidate selected solely on TB037 1791 calibration.
New 1860 and 1887 publication crops, frozen before OCR.
Do not optimize or select a global winner on these data."""
import hashlib,json,sys,time,urllib.error,urllib.request
from io import BytesIO
from pathlib import Path
import numpy as np
from PIL import Image
from atlas_05_tb033_line_segmentation import metrics,selftest
from atlas_05_tb034_line_core_v2 import core_bands
from atlas_05_tb037_ocr_calibration import variants,recognize

def main(out):
    selftest()
    r=json.loads(Path("docs/atlas-05/tb038-ocr-holdout.json").read_text())
    rows=[];acquisition=[]
    for ref in r["samples"]:
        req=urllib.request.Request(ref["url"],headers={"User-Agent":"AtlasOfPower historical OCR research/0.5 (bounded public domain sample)"})
        try:
            with urllib.request.urlopen(req,timeout=30) as f:
                assert f.status==200 and f.headers.get_content_type()=="image/jpeg"
                b=f.read(4*1024*1024+1)
            assert len(b)<=4*1024*1024
            if ref.get("sha1"):assert hashlib.sha1(b).hexdigest()==ref["sha1"]
            with Image.open(BytesIO(b)) as im:
                assert list(im.size)==ref["size"]
                w,h=im.size
                box=ref["box"]
                assert 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h
                vs=variants(im.crop(box))
            acquisition.append(dict(id=ref["id"],sha256=hashlib.sha256(b).hexdigest(),box=box,status="retrieved"))
        except urllib.error.HTTPError as e:
            acquisition.append(dict(id=ref["id"],status="failed",http_status=e.code))
            if e.code in (401,403,429):break
            continue
        except Exception as e:
            acquisition.append(dict(id=ref["id"],status="failed",error=str(e)));continue
        bs=core_bands(vs["adaptive"])
        for method,lang,name in (("adaptive","ell+grc","baseline"),("gray","grc","frozen_candidate")):
            pred=" ".join(recognize(vs[method][a:b],lang,True) for a,b in bs)
            rows.append(dict(id=ref["id"],method=name,kind=ref["kind"],lang=lang,metrics=metrics(ref["reference"],pred),line_count_correct=len(bs)==ref["expected_lines"]))
        time.sleep(2)
    result=dict(scope="New publication crops; body and masthead separately reported; provisional model references; no tuning",calibration_artifact=16099373782,rows=rows,acquisition=acquisition)
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("TB038_NEW_HOLDOUT",json.dumps(result))
    if len(rows)!=4:raise SystemExit("Incomplete comparison")
if __name__=="__main__":main(sys.argv[1])
