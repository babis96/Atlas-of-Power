#!/usr/bin/env python3
"""Bounded metadata-first sampling. Images are candidates, never certified spreads."""
import json,sys,time,hashlib
from pathlib import Path
from io import BytesIO
from PIL import Image
sys.path.insert(0,sys.argv[1])
from image_probe_015 import load_json,painting,request
out=Path("staged/tb033-rotated-spread");out.mkdir(parents=True,exist_ok=True)
d=json.loads(Path("docs/atlas-02/press-013.json").read_text())
report={"schema":1,"selection":"Portrait outliers prioritized against each manifest median; rotated spread candidates only, not verified labels; max 4, excludes prior labeled images.","manifests":[],"samples":[],"blocked":False}
candidates=[]
import statistics
seen={(x['item'],x['ordinal']) for x in json.loads(Path('docs/atlas-05/tb031-geometry-labels.json').read_text())['pages']}
seen.update((x['item'],x['ordinal']) for x in json.loads(Path('docs/atlas-05/tb032-rotated-spread-labels.json').read_text())['pages'])
for m in d["items"]:
    assert m["rights"]==["CC BY 4.0"]
    h,doc=load_json(m["manifest_url"])
    if h.get("access_gate_detected"):report["blocked"]=True;break
    if not doc:
        report["manifests"].append({"item":m["item"],"http":h,"canvases":0});continue
    cs=[c for seq in doc.get("sequences",[]) for c in seq.get("canvases",[])]
    meta=[]
    median=statistics.median(c['width']/c['height'] for c in cs if isinstance(c.get('width'),int) and isinstance(c.get('height'),int) and c['height']>0 and c['width']<c['height'])
    for n,c in enumerate(cs,1):
        w,hgt=c.get("width"),c.get("height")
        label=str(c.get("label",""))
        ratio=w/hgt if isinstance(w,int) and isinstance(hgt,int) and hgt>0 else None
        hint=any(x in label.casefold() for x in ("spread","δισέλ","double page","two page"))
        if n>30 and (m["item"],n) not in seen and ratio is not None and ratio<1 and (hint or abs(ratio-.78)<.09 and ratio>median+.035):
            candidates.append((hint,ratio,n,m,c))
        meta.append({"ordinal":n,"width":w,"height":hgt,"label":label,"ratio":ratio,"spread_hint":hint})
    report["manifests"].append({"item":m["item"],"http":h,"canvases":len(cs),"metadata":meta})
if not report["blocked"]:
    for hint,ratio,n,m,c in sorted(candidates,key=lambda x:(-int(x[0]),abs(x[1]-.78),x[3]["item"],x[2]))[:4]:
        ps=painting(c)
        if len(ps)!=1:continue
        p=ps[0];time.sleep(3)
        h,data=request(p["image_url"],"image/jpeg, image/png, image/tiff",32*1024*1024)
        rec={"item":m["item"],"ordinal":n,"canvas":p["canvas_id"],"http":h,"manifest_ratio":ratio,"label_hint":hint,"attribution":{"provider":"Δημόσια Κεντρική Βιβλιοθήκη Βέροιας","catalogue_url":m["source_url"],"title":m["title"],"license":"https://creativecommons.org/licenses/by/4.0/","modification":"temporary visual review, original bytes"}}
        report["samples"].append(rec)
        if h.get("access_gate_detected"):report["blocked"]=True;break
        if h.get("http_status")!=200 or h.get("signature")!="jpeg":continue
        with Image.open(BytesIO(data)) as im:
            if im.width*im.height>20000000:continue
            im.load();rec["dimensions"]=list(im.size)
        assert hashlib.sha256(data).hexdigest()==h["sha256"]
        name=f'{m["item"]}-{n}.jpg';(out/name).write_bytes(data);rec["file"]=name
report["candidate_count"]=len(candidates)
(out/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("TB033_ROTATED_CANDIDATES",json.dumps({"candidates":len(candidates),"retrieved":sum("file" in x for x in report["samples"]),"blocked":report["blocked"]}))
