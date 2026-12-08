#!/usr/bin/env python3
"""Evaluate frozen adjacent-page labels. No automatic boundary inference from page count."""
import json,sys,hashlib
from pathlib import Path
from datetime import date
def ratio(n,d):return n/d if d else None
def evaluate(gold,pred):
    assert isinstance(gold,list) and isinstance(pred,list)
    g={x["id"]:x for x in gold};p={x["id"]:x for x in pred}
    assert len(g)==len(gold) and len(p)==len(pred) and set(p)<=set(g)
    pairs=set();tp=fp=fn=tn=abstain=dates=correct=0
    families=set();positive_families=set()
    for x in gold:
        assert type(x["boundary"]) is bool and x["right_index"]==x["left_index"]+1
        assert x["left_canvas"]!=x["right_canvas"]
        pair=(x["family"],x["manifest"],x["left_canvas"],x["right_canvas"])
        assert pair not in pairs;pairs.add(pair)
        assert all(len(x[k])==64 and all(c in "0123456789abcdef" for c in x[k]) for k in ("left_sha256","right_sha256"))
        assert x["left_sha256"]!=x["right_sha256"] and x["visual_evidence"] and x["rights"]
        families.add(x["family"])
        if x["boundary"]:positive_families.add(x["family"])
        y=p.get(x["id"],{});v=y.get("boundary")
        assert v is None or type(v) is bool
        if v is None:abstain+=1
        if x["boundary"]:
            if v is True:tp+=1
            else:fn+=1
        elif v is True:fp+=1
        elif v is False:tn+=1
        if x.get("date_iso") is not None:
            date.fromisoformat(x["date_iso"]);dates+=1
            if y.get("date_iso")==x["date_iso"]:correct+=1
    precision=ratio(tp,tp+fp);recall=ratio(tp,tp+fn)
    return dict(pairs=len(gold),families=len(families),positive_families=len(positive_families),tp=tp,fp=fp,fn=fn,tn=tn,abstain=abstain,precision=precision,recall=recall,coverage=ratio(len(gold)-abstain,len(gold)),date_total=dates,date_correct=correct,date_accuracy=ratio(correct,dates),target_met=bool(tp+fn>=12 and len(positive_families)>=3 and tn+fp>0 and precision is not None and precision>=.95 and recall>=.80),scope="Scorer only. Human provenance, rights and label accuracy must be checked separately. No production switch.")
def selftest():
    def row(i,b):
        return dict(id=str(i),family="synthetic",manifest="test",left_index=i,right_index=i+1,left_canvas=str(i),right_canvas=str(i+1),left_sha256=hashlib.sha256(str(i).encode()).hexdigest(),right_sha256=hashlib.sha256(str(i+1).encode()).hexdigest(),visual_evidence="synthetic only",rights="fixture",boundary=b,date_iso="1900-01-01" if b else None)
    a=evaluate([row(1,True),row(2,False),row(3,True),row(4,False)],[dict(id="1",boundary=True,date_iso="1900-01-01"),dict(id="2",boundary=True),dict(id="4",boundary=False)])
    assert (a["tp"],a["fp"],a["fn"],a["tn"],a["abstain"])==(1,1,1,1,1)
    assert a["precision"]==a["recall"]==a["date_accuracy"]==.5 and a["coverage"]==.75 and not a["target_met"]
    assert evaluate([],[])["precision"] is None
if __name__=="__main__":
    selftest()
    if len(sys.argv)==3:
        print(json.dumps(evaluate(json.loads(Path(sys.argv[1]).read_text()),json.loads(Path(sys.argv[2]).read_text())),indent=2))
    else:print("TB058_BOUNDARY_SCORER_SYNTHETIC_PASS")
