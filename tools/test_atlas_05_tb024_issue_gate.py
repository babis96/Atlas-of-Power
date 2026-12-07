#!/usr/bin/env python3
"""Actual visual samples and synthetic negative/positive gate tests, kept separate."""
import copy,json,sys
from pathlib import Path
from atlas_05_tb024_issue_gate import verify_sample_manifest,assess
D=Path("docs/atlas-05")
a=json.loads((D/"tb024-cover-review.json").read_text())
b=json.loads((D/"tb024-content-review.json").read_text())
sources=verify_sample_manifest(sys.argv[1]);later=verify_sample_manifest(sys.argv[2])
assert len(sources)==6 and len(later)==16 and not set(sources)&set(later)
sources.update(later)
observations=a["observations"]+b["observations"]
assert len(observations)==22
out=assess(observations,sources)
assert len(out["front_page_evidence"])==2 and out["certified_complete_issues"]==0
assert all(x["state"]=="visually_reviewed_front_page_candidate" for x in out["front_page_evidence"])
assert any(x["corroboration"]["prior_different_date"] and x["corroboration"]["next_same_date"] for x in out["front_page_evidence"])
assert any(x["corroboration"]["prior_binding_material"] for x in out["front_page_evidence"])
assert sum(x["kind"] in ("binding_cover","library_endpaper") for x in observations)==9
assert sum(x["kind"]=="two_page_spread" for x in observations)==1
# Synthetic unit cases are not evidence of any real newspaper or human review.
def mock(n,kind,page,date,review="independent_human_review"):
    return {"item":"synthetic","ordinal":n,"canvas":str(n),"image_sha256":str(n),"kind":kind,"printed_page":page,"date":date,"masthead":"test","review_kind":review}
s=[mock(1,"front_page",1,"2000-01-01"),mock(2,"interior_page",2,"2000-01-01"),mock(3,"front_page",1,"2000-01-02")]
ss={("synthetic",x["ordinal"]):{"canvas":x["canvas"],"http":{"sha256":x["image_sha256"]}} for x in s}
assert assess(s,ss)["certified_complete_issues"]==1
for change in ("missing","wrong_date","model_review","spread","wrong_number"):
    v=copy.deepcopy(s)
    if change=="missing":del v[1]
    elif change=="wrong_date":v[1]["date"]="2000-01-02"
    elif change=="model_review":v[1]["review_kind"]="visual_model_review"
    elif change=="spread":v[1].update(kind="two_page_spread",printed_pages=[2,3])
    else:v[1]["printed_page"]=3
    assert assess(v,ss)["certified_complete_issues"]==0,change
out["synthetic_gate_tests"]={"positive":1,"negative":5,"not_real_issue_evidence":True}
Path("staged").mkdir(exist_ok=True)
Path("staged/tb024-issue-review.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print("TB024_ISSUE_GATE_PASS",json.dumps(out,ensure_ascii=False))
