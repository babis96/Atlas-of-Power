"""Build independent SeaLiT database from certified source assertions."""
import argparse,hashlib,json,sqlite3
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    raw=Path("docs/sealit-relations/data.json").read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()!="a41a3bf597694433f538bf144b17cd0fe76dbed2":raise ValueError("blob mismatch")
    d=json.loads(raw)
    assert d["license"]=="CC BY 4.0" and d["count"]==8036
    cols=("member","graph","subject","predicate","object")
    rows=[tuple(r[k] for k in cols) for r in d["relations"]]
    assert len(set(rows))==len(rows)==8036
    if a.out.exists():raise ValueError("output exists")
    with sqlite3.connect(a.out) as db:
        db.executescript("CREATE TABLE relations(member TEXT NOT NULL,graph TEXT NOT NULL,subject TEXT NOT NULL,predicate TEXT NOT NULL,object TEXT NOT NULL,PRIMARY KEY(member,graph,subject,predicate,object)); CREATE INDEX subject_idx ON relations(subject); CREATE INDEX object_idx ON relations(object); CREATE TABLE provenance(key TEXT PRIMARY KEY,value TEXT NOT NULL);")
        db.executemany("INSERT INTO relations VALUES(?,?,?,?,?)",rows)
        db.executemany("INSERT INTO provenance VALUES(?,?)",[(k,json.dumps(v,ensure_ascii=False)) for k,v in d.items() if k!="relations"]+[("json_sha256",hashlib.sha256(raw).hexdigest())])
        before=db.total_changes
        db.executemany("INSERT OR IGNORE INTO relations VALUES(?,?,?,?,?)",rows)
        assert before==db.total_changes
        assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
        counts=dict(db.execute("SELECT predicate,count(*) FROM relations GROUP BY predicate"))
    print(json.dumps({"relations":len(rows),"predicates":counts,"replay_inserted":0,"sha256":hashlib.sha256(a.out.read_bytes()).hexdigest()}))
if __name__=="__main__":main()
