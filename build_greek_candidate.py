"""Build a certified additive SQLite candidate from the existing snapshot."""
import argparse, hashlib, json, sqlite3, shutil
from pathlib import Path
import greek_parliament_import as g
import historical_stage as h
EXPECTED=dict(zip(g.FILES,(18,1189,4962,170)))
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",type=Path,default=Path("data/atlas.sqlite"))
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.out.exists() or a.base.resolve()==a.out.resolve():raise ValueError("candidate must be new")
    original=hashfile(a.base)
    blobs={name:g.download(sha) for name,(sha,fields) in g.FILES.items()}
    for name,data in blobs.items():
        if len(list(g.parse(data,g.FILES[name][1])))!=EXPECTED[name]:raise ValueError("source count")
    shutil.copyfile(a.base,a.out)
    with sqlite3.connect(a.out) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("ATTACH DATABASE ? AS baseline",(str(a.base.resolve()),))
        tables=[r[0] for r in db.execute("SELECT name FROM baseline.sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        for name,data in blobs.items():g.ingest(db,name,data)
        g.normalize_staged(db)
        rows=h.load(Path("docs"))
        h.ingest(db,rows)
        for name,data in blobs.items():g.ingest(db,name,data)
        g.normalize_staged(db)
        if h.ingest(db,rows)!=0:raise ValueError("historical replay")
        counts={name:db.execute("SELECT count(*) FROM greek_history_records WHERE filename=? AND blob_sha=?",(name,g.FILES[name][0])).fetchone()[0] for name in blobs}
        if counts!=EXPECTED:raise ValueError("CSV count")
        for table in tables:
            q='"'+table.replace('"','""')+'"'
            if db.execute(f"SELECT * FROM baseline.{q} EXCEPT SELECT * FROM main.{q}").fetchone():raise ValueError("baseline rows missing: "+table)
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():raise ValueError("integrity")
        norm=db.execute("SELECT count(*) FROM greek_history_normalized").fetchone()[0]
        rejected=db.execute("SELECT count(*) FROM greek_history_rejected").fetchone()[0]
        if norm+rejected!=sum(counts.values()):raise ValueError("normalization accounting")
    if hashfile(a.base)!=original:raise ValueError("baseline changed")
    print(json.dumps({"base_sha256":original,"candidate_sha256":hashfile(a.out),"csv":counts,"normalized":norm,"rejected":rejected,"historical_claims":len(rows)},indent=2))
if __name__=="__main__":main()
