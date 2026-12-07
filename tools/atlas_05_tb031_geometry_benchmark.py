#!/usr/bin/env python3
"""Measure layout on visually labeled disjoint source images; no publication."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image
from atlas_05_tb024_issue_gate import verify_sample_manifest
from atlas_05_tb026_layout_v2 import analyze
from atlas_05_tb027_local_layout import local_regions,ink_mask
def main(directory,label_file,out):
    d=Path(directory);labels=json.loads(Path(label_file).read_text());source=verify_sample_manifest(d)
    assert len(source)==6
    assert {(p["item"],p["ordinal"]) for p in labels["pages"]}==set(source)
    rows=[]
    for p in labels["pages"]:
        s=source[p["item"],p["ordinal"]]
        assert s["http"]["sha256"]==p["sha256"]
        with Image.open(d/s["file"]) as im:
            res=analyze(im);angle=res["orientation"]["clockwise"]
            regions=[]
            if angle is not None:
                upright=im.rotate(-angle,expand=True)
                for page in res["pages"]:
                    l,t,r,b=page["box"]
                    for x,y,X,Y in local_regions(ink_mask(upright.crop(page["box"]))):
                        regions.append([x+l,y+t,X+l,Y+t])
        rows.append(dict(p,orientation=res["orientation"],spread_candidate=res["spread_candidate"],local_region_boxes=regions))
    metrics=dict(pages=len(rows),orientation_correct=sum(x["orientation"]["clockwise"]==x["clockwise"] for x in rows),orientation_abstain=sum(x["orientation"]["clockwise"] is None for x in rows),spread_expected=sum(x["spread"] for x in rows),spread_false_positive=sum(x["spread_candidate"] and not x["spread"] for x in rows),spread_true_positive=sum(x["spread_candidate"] and x["spread"] for x in rows),spread_false_negative=sum(not x["spread_candidate"] and x["spread"] for x in rows),regions=sum(len(x["local_region_boxes"]) for x in rows))
    Path(out).write_text(json.dumps(dict(scope=labels["scope"],metrics=metrics,rows=rows),ensure_ascii=False,indent=2))
    print("TB031_GEOMETRY_MEASURED_NOT_CERTIFIED",json.dumps(metrics))
if __name__=="__main__":main(*sys.argv[1:])
