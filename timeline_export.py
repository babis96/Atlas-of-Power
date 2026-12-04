"""Read-only aggregate timeline of recorded starts, not a census of officeholders."""
import argparse, json, sqlite3, re
from pathlib import Path
from datetime import date

def year(value):
    if not isinstance(value,str): return None
    match=re.fullmatch(r"(\d{4})-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z)?",value)
    if not match: return None
    try: return date.fromisoformat(value[:10]).year
    except ValueError: return None

def series(values):
    counts={}; unknown=0; total=0
    for (value,) in values:
        total+=1
        y=year(value)
        if y is None: unknown+=1
        else: counts[y]=counts.get(y,0)+1
    return {"years":[{"year":y,"count":n} for y,n in sorted(counts.items())],
            "unknown":unknown,"total":total}

def export(db):
    result={}
    for key,table in (("greek_offices","political_offices"),("congress_terms","terms")):
        exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
        result[key]=series(db.execute("SELECT starts FROM "+table)) if exists else None
    if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise ValueError("integrity failed")
    if db.execute("PRAGMA foreign_key_check").fetchall(): raise ValueError("foreign key check failed")
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="data/atlas.sqlite")
    a=p.parse_args()
    with sqlite3.connect(Path(a.db).resolve().as_uri()+"?mode=ro",uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        print("TIMELINE_JSON="+json.dumps(export(db),sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()
