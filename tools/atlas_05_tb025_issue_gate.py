#!/usr/bin/env python3
"""TB025 evidence gate, conservative about physical pages and issue closure.
The TB024 gate remains unchanged for reproducibility. No certification from OCR.
Each spread requires separately identified, non-overlapping native pixel regions.
"""
import json
from pathlib import Path
from atlas_05_tb024_issue_gate import valid_date, verify_sample_manifest

def positive_int(x):
    return type(x) is int and x > 0

def valid_box(box, dimensions):
    if not isinstance(box, list) or len(box) != 4 or any(type(i) is not int for i in box):
        return False
    if not isinstance(dimensions, list) or len(dimensions) != 2 or not all(positive_int(i) for i in dimensions):
        return False
    x0,y0,x1,y1=box
    return 0<=x0<x1<=dimensions[0] and 0<=y0<y1<=dimensions[1]

def overlap(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])

def assess(observations,sources):
    groups={}
    for v in observations:
        k=(v["item"],v["ordinal"])
        if not positive_int(k[1]) or k[1] in groups.setdefault(k[0],{}):
            raise ValueError("invalid or duplicate ordinal")
        s=sources.get(k)
        if not s or s["canvas"]!=v["canvas"] or s["http"]["sha256"]!=v["image_sha256"]:
            raise ValueError("unmatched evidence")
        if v.get("review_kind") not in ("visual_model_review","independent_human_review"):
            raise ValueError("unknown review kind")
        groups[k[0]][k[1]]=v
    output=[]
    for item,lookup in groups.items():
        starts=sorted([v for v in lookup.values() if v["kind"]=="front_page" and v.get("masthead") and valid_date(v.get("date")) and positive_int(v.get("issue_number"))],key=lambda v:v["ordinal"])
        for a,b in zip(starts,starts[1:]):
            reasons=set();pages=[];segments=[]
            if a["masthead"]!=b["masthead"] or b["date"]<=a["date"] or b["issue_number"]!=a["issue_number"]+1:
                reasons.add("next_issue_not_consecutive")
            if b["review_kind"]!="independent_human_review":
                reasons.add("independent_human_review_missing")
            if b.get("printed_page")!=1:
                reasons.add("next_front_page_number_unverified")
            for n in range(a["ordinal"],b["ordinal"]):
                v=lookup.get(n)
                if v is None:
                    reasons.add("missing_canvas_review");continue
                if v["review_kind"]!="independent_human_review":
                    reasons.add("independent_human_review_missing")
                if v.get("date") not in (None,a["date"]) or v.get("issue_number") not in (None,a["issue_number"]):
                    reasons.add("conflicting_issue_identity")
                if n==a["ordinal"] or v["kind"]=="interior_page":
                    if (n==a["ordinal"] and v["kind"]!="front_page") or not positive_int(v.get("printed_page")):
                        reasons.add("printed_page_unverified");continue
                    pages.append(v["printed_page"]);segments.append({"ordinal":n,"page":v["printed_page"],"box":None})
                elif v["kind"]=="two_page_spread":
                    ss=v.get("segments")
                    dim=sources[(item,n)].get("dimensions")
                    if not isinstance(ss,list) or len(ss)!=2 or not all(isinstance(t,dict) and positive_int(t.get("printed_page")) and valid_box(t.get("box"),dim) for t in ss):
                        reasons.add("spread_segments_unverified");continue
                    if overlap(ss[0]["box"],ss[1]["box"]):
                        reasons.add("spread_segments_overlap");continue
                    if any(t.get("review_kind")!="independent_human_review" for t in ss):
                        reasons.add("independent_human_review_missing")
                    if any(t.get("date") not in (None,a["date"]) or t.get("issue_number") not in (None,a["issue_number"]) for t in ss):
                        reasons.add("conflicting_issue_identity")
                    if ss[1]["printed_page"]!=ss[0]["printed_page"]+1:
                        reasons.add("spread_order_invalid")
                    if v.get("printed_pages")!=[t["printed_page"] for t in ss]:
                        reasons.add("spread_number_conflict")
                    for t in ss:
                        pages.append(t["printed_page"]);segments.append({"ordinal":n,"page":t["printed_page"],"box":t["box"]})
                else:
                    reasons.add("non_issue_or_unknown_canvas")
            if not pages or pages!=list(range(1,len(pages)+1)):
                reasons.add("noncontinuous_printed_page_numbers")
            last=lookup.get(b["ordinal"]-1,{})
            terminal=last.get("terminal_page_evidence")
            # Immediate next front is necessary but does not prove that the scan contains all printed pages.
            if not isinstance(terminal,dict) or terminal.get("kind") not in ("printed_page_total","independent_catalogue_page_total") or not positive_int(terminal.get("page_count")) or terminal.get("page_count")!=len(pages) or terminal.get("review_kind")!="independent_human_review" or not terminal.get("source_locator"):
                reasons.add("terminal_page_evidence_missing")
            output.append({"item":item,"date":a["date"],"first":a["ordinal"],"last":b["ordinal"]-1,"next_front":b["ordinal"],"observed_canvases":b["ordinal"]-a["ordinal"],"observed_printed_pages":pages,"segments":segments,"state":"candidate_interval" if reasons else "verified_complete_issue","blockers":sorted(reasons)})
    return {"issue_intervals":output,"certified_complete_issues":sum(r["state"]=="verified_complete_issue" for r in output)}

def selftest():
    import copy
    H="independent_human_review"
    def page(n,kind,p,date,issue):
        return {"item":"synthetic","ordinal":n,"canvas":str(n),"image_sha256":str(n),"kind":kind,"printed_page":p,"date":date,"issue_number":issue,"masthead":"test","review_kind":H}
    a=page(1,"front_page",1,"2000-01-01",1)
    s=page(2,"two_page_spread",None,"2000-01-01",1)
    s["printed_pages"]=[2,3]
    s["segments"]=[{"printed_page":2,"box":[0,0,50,100],"review_kind":H},{"printed_page":3,"box":[50,0,100,100],"review_kind":H}]
    s["terminal_page_evidence"]={"kind":"printed_page_total","page_count":3,"review_kind":H,"source_locator":"synthetic fixture only"}
    b=page(3,"front_page",1,"2000-01-02",2)
    rows=[a,s,b]
    src={("synthetic",v["ordinal"]):{"canvas":v["canvas"],"http":{"sha256":v["image_sha256"]},"dimensions":[100,100]} for v in rows}
    r=assess(rows,src)
    assert r["certified_complete_issues"]==1 and r["issue_intervals"][0]["observed_printed_pages"]==[1,2,3] and r["issue_intervals"][0]["observed_canvases"]==2
    for case in ("overlap","missing_segment","gap","model","missing_total","bad_total","wrong_issue","wrong_date","bad_box","wrong_order","next_page_unknown","duplicate_page","missing_canvas"):
        v=copy.deepcopy(rows)
        if case=="overlap":v[1]["segments"][1]["box"]=[49,0,100,100]
        elif case=="missing_segment":v[1]["segments"].pop()
        elif case=="gap":v[1]["segments"][1]["printed_page"]=4;v[1]["printed_pages"]=[2,4]
        elif case=="model":v[1]["segments"][0]["review_kind"]="visual_model_review"
        elif case=="missing_total":del v[1]["terminal_page_evidence"]
        elif case=="bad_total":v[1]["terminal_page_evidence"]["page_count"]=4
        elif case=="wrong_issue":v[2]["issue_number"]=3
        elif case=="wrong_date":v[1]["segments"][0]["date"]="2000-01-02"
        elif case=="bad_box":v[1]["segments"][1]["box"]=[50,0,101,100]
        elif case=="wrong_order":v[1]["segments"].reverse();v[1]["printed_pages"]=[3,2]
        elif case=="next_page_unknown":v[2]["printed_page"]=None
        elif case=="duplicate_page":v[1]["segments"][1]["printed_page"]=2;v[1]["printed_pages"]=[2,2]
        elif case=="missing_canvas":del v[1]
        assert assess(v,src)["certified_complete_issues"]==0,case
    print("TB025 synthetic gate: 1 positive, 13 negative; zero real issue claims")

if __name__=="__main__":
    selftest()
