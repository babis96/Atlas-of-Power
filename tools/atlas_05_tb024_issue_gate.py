#!/usr/bin/env python3
"""Conservative issue-evidence gate. OCR alone never certifies an issue.
A reviewed front page is separate from a complete, contiguous, independently reviewed issue.
No inferred equivalence between RDF resource order and IIIF canvas order."""
import datetime,hashlib,json,re
from pathlib import Path
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def valid_date(v):
    try:return isinstance(v,str) and datetime.date.fromisoformat(v).isoformat()==v
    except (ValueError,TypeError):return False
def verify_sample_manifest(directory):
    directory=Path(directory);d=json.loads((directory/"manifest.json").read_text())
    out={}
    for x in d["samples"]:
        if not x.get("file"):continue
        k=(x["item"],x["ordinal"]);p=directory/x["file"]
        assert k not in out and p.parent==directory and p.is_file()
        assert digest(p)==x["http"]["sha256"]
        assert x["http"]["http_status"]==200 and x["http"]["signature"]=="jpeg"
        assert x["attribution"]["license"]=="https://creativecommons.org/licenses/by/4.0/"
        assert x["canvas"].startswith("https://medusa.libver.gr/iguana/iiif/")
        out[k]=x
    return out
def assess(observations,sources):
    """Return evidence decisions, not index rows. Visual model review is not human certification."""
    seen=set();items={}
    for v in observations:
        k=(v["item"],v["ordinal"]);s=sources.get(k)
        assert k not in seen and s and s["http"]["sha256"]==v["image_sha256"] and s["canvas"]==v["canvas"]
        seen.add(k)
        assert v["review_kind"] in ("visual_model_review","independent_human_review")
        assert v["kind"] in ("binding_cover","library_endpaper","front_page","interior_page","two_page_spread","unknown")
        assert v.get("date") is None or valid_date(v["date"])
        assert v.get("printed_page") is None or isinstance(v["printed_page"],int) and v["printed_page"]>=1
        assert v.get("issue_number") is None or isinstance(v["issue_number"],int) and v["issue_number"]>0
        if v["kind"]=="two_page_spread":assert len(v.get("printed_pages",[]))==2 and v["printed_pages"][1]==v["printed_pages"][0]+1
        items.setdefault(v["item"],[]).append(v)
    starts=[];intervals=[]
    for item,vs in items.items():
        vs=sorted(vs,key=lambda v:v["ordinal"]);lookup={v["ordinal"]:v for v in vs}
        candidates=[v for v in vs if v["kind"]=="front_page" and v.get("masthead") and valid_date(v.get("date")) and (v.get("printed_page")==1 or v.get("issue_number"))]
        for v in candidates:
            prev=lookup.get(v["ordinal"]-1)
            following=lookup.get(v["ordinal"]+1)
            corroboration={"prior_different_date":bool(prev and valid_date(prev.get("date")) and prev["date"]!=v["date"]),"next_same_date":bool(following and following.get("date")==v["date"]),"prior_binding_material":bool(prev and prev["kind"] in ("binding_cover","library_endpaper"))}
            starts.append({"corroboration":corroboration,"issue_number":v.get("issue_number"),"item":item,"ordinal":v["ordinal"],"canvas":v["canvas"],"date":v["date"],"image_sha256":v["image_sha256"],"review_kind":v["review_kind"],"state":"verified_front_page" if v["review_kind"]=="independent_human_review" else "visually_reviewed_front_page_candidate"})
        for a,b in zip(candidates,candidates[1:]):
            n=b["ordinal"]-a["ordinal"]
            middle=[lookup.get(i) for i in range(a["ordinal"],b["ordinal"])]
            # Every intervening image must be reviewed, carry continuous printed numbering,
            # and not contradict the issue date. Missing or unreadable numbering blocks certification.
            reasons=[]
            if any(v is None for v in middle):reasons.append("missing_canvas_review")
            else:
                if any(v["kind"]!=("front_page" if i==0 else "interior_page") for i,v in enumerate(middle)):reasons.append("non_issue_or_unknown_canvas")
                if any(v.get("printed_page")!=i+1 for i,v in enumerate(middle)):reasons.append("noncontinuous_printed_page_numbers")
                if any(v.get("date") not in (None,a["date"]) for v in middle):reasons.append("conflicting_dates")
                if any(v["review_kind"]!="independent_human_review" for v in [*middle,b]):reasons.append("independent_human_review_missing")
            if b["date"]<=a["date"]:reasons.append("nonincreasing_issue_date")
            if b["masthead"]!=a["masthead"]:reasons.append("different_masthead")
            intervals.append({"item":item,"first":a["ordinal"],"last":b["ordinal"]-1,"next_front":b["ordinal"],"observed_span":n,"date":a["date"],"state":"verified_complete_issue" if not reasons else "candidate_interval","blockers":reasons})
    return {"front_page_evidence":starts,"issue_intervals":intervals,"certified_complete_issues":sum(x["state"]=="verified_complete_issue" for x in intervals),"scope":"Only manifest-native reviewed canvases; never equate resource count to issue count."}
