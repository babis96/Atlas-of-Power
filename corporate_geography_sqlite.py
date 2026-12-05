"""Add certified EKT geography to a copy of the published corporate database."""
import sqlite3,json,hashlib,shutil,argparse
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    base=Path("docs/ekt-corporate/corporate.sqlite")
    raw=Path("docs/ekt-corporate/geography.json").read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest()=="616dc8a169f205a822e2cd3b6a5f25ce6f156323"
    d=json.loads(raw);assert d["license"]=="CC BY-SA 4.0" and d["count"]==len(d["records"])==4307
    rows=[(r["uri"],r["path"][-1],r["value"],r["kind"],r["lang"] or "") for r in d["records"]]
    assert len(set(rows))==4307
    if a.out.exists():raise ValueError("candidate exists")
    original=hashlib.sha256(base.read_bytes()).hexdigest()
    shutil.copyfile(base,a.out)
    with sqlite3.connect(a.out) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("ATTACH DATABASE ? AS baseline",(str(base.resolve()),))
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS geography(uri TEXT NOT NULL REFERENCES nodes(uri),predicate TEXT NOT NULL,value TEXT NOT NULL,kind TEXT NOT NULL,lang TEXT NOT NULL,PRIMARY KEY(uri,predicate,value,kind,lang))")
            before=db.total_changes
            db.executemany("INSERT OR IGNORE INTO geography VALUES(?,?,?,?,?)",rows)
            inserted=db.total_changes-before
            before=db.total_changes
            db.executemany("INSERT OR IGNORE INTO geography VALUES(?,?,?,?,?)",rows)
            assert db.total_changes==before
            for k in ("source","source_sha256","license","license_url","attribution","scope"):
                db.execute("INSERT OR IGNORE INTO provenance VALUES(?,?)",("geography_"+k,json.dumps(d[k],ensure_ascii=False)))
            for t in ("nodes","edges","provenance"):
                assert not db.execute(f"SELECT * FROM baseline.{t} EXCEPT SELECT * FROM main.{t}").fetchall()
            assert db.execute("SELECT count(*) FROM nodes").fetchone()[0]==4156
            assert db.execute("SELECT count(*) FROM edges").fetchone()[0]==8197
            assert db.execute("SELECT count(*) FROM geography").fetchone()[0]==4307
            assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
    assert hashlib.sha256(base.read_bytes()).hexdigest()==original
    print(json.dumps({"nodes":4156,"edges":8197,"geography":4307,"inserted":inserted,"replay_inserted":0,"base_sha256":original,"sha256":hashlib.sha256(a.out.read_bytes()).hexdigest()}))
if __name__=="__main__":main()
