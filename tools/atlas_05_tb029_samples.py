#!/usr/bin/env python3
"""Retrieve a bounded licensed sample for visual review. Never persist fulltext."""
import json,sys,time,hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from image_probe_015 import load_json,painting,request
from PIL import Image,ImageOps
from io import BytesIO
out=Path(sys.argv[4] if len(sys.argv)>4 else "staged/tb029-holdout");out.mkdir(parents=True,exist_ok=True)
d=json.loads(Path("docs/atlas-02/press-013.json").read_text())
ordinals={int(x) for x in sys.argv[2].split(",")} if len(sys.argv)>2 else {1,2,3}
assert len(ordinals)<=8 and all(1<=x<=30 for x in ordinals)
report={"schema":1,"samples":[],"manifests":[],"blocked":False}
keys=sys.argv[3].split(",") if len(sys.argv)>3 else ["000114-3_713manifest","000114-3_1728manifest","000114-3_1107manifest"]
assert set(keys)<={"000114-3_713manifest","000114-3_1728manifest","000114-3_1107manifest"} and len(keys)==len(set(keys))
for key in keys:
    m=next(x for x in d["items"] if x["item"]==key)
    assert m["rights"]==["CC BY 4.0"]
    h,doc=load_json(m["manifest_url"])
    report["manifests"].append({"item":key,"http":h})
    if h.get("access_gate_detected"):report["blocked"]=True;break
    if not doc:continue
    for ordinal,c in enumerate([c for s in doc.get("sequences",[]) for c in s.get("canvases",[])],1):
        if ordinal not in ordinals:continue
        assert (key,ordinal) not in {(x,i) for x in ('000114-3_1728manifest','000114-3_1107manifest') for i in (28,29,30)}
        assert (key,ordinal) not in {('000114-3_713manifest',i) for i in (13,15,18)}
        ps=painting(c)
        if len(ps)!=1:continue
        p=ps[0];time.sleep(3)
        h,data=request(p["image_url"],"image/jpeg, image/png, image/tiff",32*1024*1024)
        rec={"item":key,"ordinal":ordinal,"canvas":p["canvas_id"],"http":h,"attribution":{"provider":"Δημόσια Κεντρική Βιβλιοθήκη Βέροιας","catalogue_url":m["source_url"],"title":m["title"],"license":"https://creativecommons.org/licenses/by/4.0/","modification":"temporary visual review, original bytes"}}
        report["samples"].append(rec)
        if h.get("access_gate_detected"):report["blocked"]=True;break
        if h.get("http_status")!=200 or h.get("signature") not in ("jpeg","png","tiff"):continue
        with Image.open(BytesIO(data)) as im:
            if im.width*im.height>20000000:continue
            im.load()
            rec["dimensions"]=list(im.size)
            name=f"{key}-{ordinal}.jpg"
            if h["signature"]!="jpeg":continue
            (out/name).write_bytes(data);rec["file"]=name
    if report["blocked"]:break
(out/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("TB029_HOLDOUT_COUNT",sum("file" in x for x in report["samples"]))
