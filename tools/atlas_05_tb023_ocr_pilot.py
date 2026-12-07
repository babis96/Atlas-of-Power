#!/usr/bin/env python3
"""Licensed, bounded manifest-native OCR pilot on third, previously untested item.
No scans, raw text, issue claims or access bypass. Results are diagnostics only."""
import json,pathlib,sys,time
P=pathlib.Path
upstream=P(sys.argv[1])
sys.path.insert(0,str(upstream))
from image_probe_015 import load_json,painting,advertised_size,request,ocr
item="000114-3_1107manifest"
d=json.loads(P("docs/atlas-02/press-013.json").read_text())
meta=next(x for x in d["items"] if x["item"]==item)
assert meta["rights"]==["CC BY 4.0"] and meta["dates"]==["2007"]
assert meta["manifest_url"]=="https://medusa.libver.gr/iguana/iiif/3_1107/manifest"
http,doc=load_json(meta["manifest_url"])
result={"schema":1,"item":item,"manifest":http,"attribution":{"provider":"Δημόσια Κεντρική Βιβλιοθήκη Βέροιας","title":"Ημερήσια","catalogue_url":meta["source_url"],"license":"https://creativecommons.org/licenses/by/4.0/","modification":"header OCR diagnostics; no image or text retained"},"samples":[],"verified_issue_boundaries":0,"rdf_equivalence_verified":False,"access_gate_stop":bool(http.get("access_gate_detected"))}
if doc and not result["access_gate_stop"]:
    assert doc.get("@type")=="sc:Manifest"
    canvases=[c for seq in doc.get("sequences",[]) for c in seq.get("canvases",[])]
    result["canvas_count"]=len(canvases);result["range_count"]=len(doc.get("structures",[]))
    result["count_matches_prior"]=len(canvases)==556
    for ordinal,c in enumerate(canvases[:3],1):
        ps=painting(c)
        if len(ps)!=1:
            result["samples"].append({"ordinal":ordinal,"state":"ambiguous_painting"});continue
        p=ps[0];rec={"ordinal":ordinal,**p,"ocr_status":"not_run","verified_issue_boundary":False}
        time.sleep(3)
        if p["services"]:
            ih,info=load_json(p["services"][0].rstrip("/")+"/info.json");rec["info_http"]=ih
            if ih.get("access_gate_detected"):
                result["access_gate_stop"]=True;result["samples"].append(rec);break
        else:info=None
        # Public native painting URL, no guessed routes. Prefer full resolution only
        # when advertised native dimensions are within the existing pixel/byte gate.
        url=advertised_size(info,p["services"][0]) if p["services"] else None
        if info and isinstance(info.get("width"),int) and isinstance(info.get("height"),int) and info["width"]*info["height"]<=20000000:
            url=p["image_url"]
        url=url or p["image_url"]
        time.sleep(3)
        h,data=request(url,"image/jpeg, image/png, image/tiff",32*1024*1024);rec["request"]=h
        if h.get("access_gate_detected"):
            result["access_gate_stop"]=True;result["samples"].append(rec);break
        if h.get("http_status")==200 and h.get("signature") in ("jpeg","png","tiff"):
            try:rec.update(ocr(data,{"masthead":"ημερησια","year":2007}))
            except Exception as e:rec.update(ocr_status="failed",error=str(e)[:160])
        result["samples"].append(rec)
out=P("staged/tb023-ocr-pilot.json");out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print("TB023_OCR_DIAGNOSTICS",json.dumps({"samples":len(result["samples"]),"ocr_pass":sum(x.get("ocr_status")=="pass" for x in result["samples"]),"boundary_count":0,"access_gate_stop":result["access_gate_stop"]}))
