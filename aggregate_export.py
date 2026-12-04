"""Publish only aggregate statistics from a read-only verified SQLite snapshot."""
import argparse, hashlib, json, sqlite3
from pathlib import Path
from atlas_metrics import metrics
from timeline_export import export, year
from source_coverage import source_coverage, office_periods

def institutional(db):
    result=[]
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='political_offices'").fetchone():
        return result
    groups={}
    for qid,label,starts,cabinet in db.execute("SELECT office_qid,office_name,starts,cabinet_qid FROM political_offices"):
        item=groups.setdefault(qid,{"id":qid,"label":label,"records":0,"dated":0,"cabinet_qualifier":0})
        if label and (not item["label"] or label<item["label"]): item["label"]=label
        item["records"]+=1
        item["dated"]+=int(year(starts) is not None)
        item["cabinet_qualifier"]+=int(bool(cabinet))
    return sorted(groups.values(),key=lambda r:(-r["records"],r["id"]))

def collect(db):
    m=metrics(db)
    if m["integrity"]!="ok" or m["foreign_key_errors"]: raise ValueError("database QA failed")
    t=export(db)
    groups=institutional(db)
    if sum(r["records"] for r in groups)!=m["political_offices"]: raise ValueError("office totals disagree")
    if t["greek_offices"] and sum(r["dated"] for r in groups)!=t["greek_offices"]["total"]-t["greek_offices"]["unknown"]: raise ValueError("date totals disagree")
    if sum(m["claims_by_type"].values())!=m["claims"] or sum(m["distinct_edges_by_type"].values())!=m["distinct_edges"]: raise ValueError("relationship totals disagree")
    sources=source_coverage(db)
    periods=office_periods(db)
    if sources and (sum(r["terms"] for r in sources)!=m["terms"] or sum(r["claims"] for r in sources)!=m["claims"]): raise ValueError("source counts disagree")
    if periods and sum(r["records"] for r in periods)!=m["political_offices"]: raise ValueError("period totals disagree")
    return {"schema":1,"metrics":m,"history":t,"institutions":groups,"source_coverage":sources,"office_periods":periods}

def generate(path):
    path=Path(path).resolve()
    before=hashlib.sha256(path.read_bytes()).hexdigest()
    with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        data=collect(db)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=before: raise ValueError("database changed during export")
    data["database_sha256"]=before
    return data

def render(data):
    return "/* Generated aggregate data. Do not edit by hand. */\nwindow.ATLAS_AGGREGATE = "+json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(",",":"))+";\n"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="data/atlas.sqlite")
    p.add_argument("--output",default="docs/aggregate-data.js")
    a=p.parse_args()
    data=generate(a.db)
    output=Path(a.output)
    if output.resolve()==Path(a.db).resolve(): raise ValueError("output must not overwrite database")
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_suffix(output.suffix+".tmp")
    tmp.write_text(render(data),encoding="utf-8")
    tmp.replace(output)
    print("AGGREGATE_JSON="+json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()
