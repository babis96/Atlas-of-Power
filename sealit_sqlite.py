"""Standalone SeaLiT source assertions database, CC BY 4.0."""
import argparse,hashlib,json,sqlite3
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    raw=Path("docs/sealit-relations/data.json").read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()!="a41a3bf597694433f538bf144b17cd0fe76dbed2":raise ValueError("source blob mismatch")
    d=json.loads(raw)
    assert d["license"]=="CC BY 4.0"
    fields=("member","graph","subject","predicate","object")
    rows=[tuple(x[k] for k in fields) for x in d["relations"]]
    assert len(set(rows))==len(rows)==d["count"]==8036
    if a.out.exists():raise ValueError("output exists")
    with sqlite3.connect(a.out) as db:
        db.executescript("CREATE TABLE assertions(member TEXT NOT NULL,graph TEXT NOT NULL,subject TEXT NOT NULL,predicate TEXT NOT NULL,object TEXT NOT NULL,PRIMARY KEY(member,graph,subject,predicate,object)); CREATE INDEX subject_idx ON assertions(subject); CREATE INDEX object_idx ON assertions(object); CREATE INDEX predicate_idx ON assertions(predicate); CREATE TABLE provenance(key TEXT PRIMARY KEY,value TEXT NOT NULL);")
        db.executemany("INSERT INTO assertions VALUES(?,?,?,?,?)",rows)
        db.executemany("INSERT INTO provenance VALUES(?,?)",[(k,json.dumps(v,ensure_ascii=False)) for k,v in d.items() if k!="relations"]+[("json_sha256",hashlib.sha256(raw).hexdigest())])
        before=db.total_changes
        db.executemany("INSERT OR IGNORE INTO assertions VALUES(?,?,?,?,?)",rows)
        assert before==db.total_changes
        assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
        assert db.execute("SELECT COUNT(*) FROM assertions").fetchone()[0]==8036
    print(json.dumps({"assertions":8036,"replay_inserted":0,"sha256":hashlib.sha256(a.out.read_bytes()).hexdigest()}))
if __name__=="__main__":main()
