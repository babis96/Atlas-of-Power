"""Standalone CC BY-SA 4.0 corporate authority database."""
import sqlite3,json,hashlib,argparse
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    raw=Path("docs/ekt-corporate/data.json").read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest()=="ba4f27b50b00cca3fca29fc6f01f090095a2ef36"
    d=json.loads(raw);assert d["license"]=="CC BY-SA 4.0"
    nodes=[(r["uri"],json.dumps(r,ensure_ascii=False,sort_keys=True)) for r in d["records"]]
    edges=[(r["subject"],r["predicate"],r["object"]) for r in d["relations"]]
    assert len(set(x[0] for x in nodes))==len(nodes)==4156
    assert len(set(edges))==len(edges)==8197
    if a.out.exists():raise ValueError("output must be new")
    with sqlite3.connect(a.out) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("CREATE TABLE nodes(uri TEXT PRIMARY KEY,payload TEXT NOT NULL); CREATE TABLE edges(subject TEXT REFERENCES nodes(uri),predicate TEXT NOT NULL,object TEXT REFERENCES nodes(uri),PRIMARY KEY(subject,predicate,object)); CREATE INDEX edges_object ON edges(object); CREATE TABLE provenance(key TEXT PRIMARY KEY,value TEXT NOT NULL);")
        with db:
            db.executemany("INSERT INTO provenance VALUES(?,?)",[(k,json.dumps(d[k],ensure_ascii=False)) for k in ("source","source_sha256","license","license_url","attribution","changes")]+[("json_sha256",hashlib.sha256(raw).hexdigest())])
            db.executemany("INSERT INTO nodes VALUES(?,?)",nodes)
            db.executemany("INSERT INTO edges VALUES(?,?,?)",edges)
            before=db.total_changes
            db.executemany("INSERT OR IGNORE INTO nodes VALUES(?,?)",nodes)
            db.executemany("INSERT OR IGNORE INTO edges VALUES(?,?,?)",edges)
            assert db.total_changes==before
            assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
    print(json.dumps({"nodes":4156,"edges":8197,"replay_inserted":0,"sha256":hashlib.sha256(a.out.read_bytes()).hexdigest()}))
if __name__=="__main__":main()
