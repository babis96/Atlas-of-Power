"""Add certified SeaLiT event attributes to existing standalone database."""
import argparse,hashlib,json,sqlite3,shutil
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    base=Path("docs/sealit-relations/sealit.sqlite")
    raw=Path("docs/sealit-relations/attributes.json").read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()=="da62c156df0407cf96538d7cc9edd47bb4fc33a9"
    d=json.loads(raw);assert d["license"]=="CC BY 4.0" and d["count"]==44529
    cols=("member","graph","subject","predicate","value","kind","datatype","lang")
    rows=[tuple(x[k] for k in cols) for x in d["records"]]
    assert len(set(rows))==len(rows)==44529
    if a.out.exists():raise ValueError("candidate exists")
    original=hashlib.sha256(base.read_bytes()).hexdigest()
    shutil.copyfile(base,a.out)
    with sqlite3.connect(a.out) as db:
        db.execute("ATTACH DATABASE ? AS baseline",(str(base.resolve()),))
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS attributes(member TEXT NOT NULL,graph TEXT NOT NULL,subject TEXT NOT NULL,predicate TEXT NOT NULL,value TEXT NOT NULL,kind TEXT NOT NULL,datatype TEXT NOT NULL,lang TEXT NOT NULL,PRIMARY KEY(member,graph,subject,predicate,value,kind,datatype,lang))")
            db.execute("CREATE INDEX IF NOT EXISTS attributes_subject ON attributes(subject)")
            before=db.total_changes
            db.executemany("INSERT OR IGNORE INTO attributes VALUES(?,?,?,?,?,?,?,?)",rows)
            inserted=db.total_changes-before
            before=db.total_changes
            db.executemany("INSERT OR IGNORE INTO attributes VALUES(?,?,?,?,?,?,?,?)",rows)
            assert db.total_changes==before
            for k,v in d.items():
                if k!="records":db.execute("INSERT OR IGNORE INTO provenance VALUES(?,?)",("attributes_"+k,json.dumps(v,ensure_ascii=False)))
            for t in ("relations","provenance"):
                assert not db.execute(f"SELECT * FROM baseline.{t} EXCEPT SELECT * FROM main.{t}").fetchall()
            assert db.execute("SELECT count(*) FROM relations").fetchone()[0]==8036
            assert db.execute("SELECT count(*) FROM attributes").fetchone()[0]==44529
            assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
    assert hashlib.sha256(base.read_bytes()).hexdigest()==original
    print(json.dumps({"relations":8036,"attributes":44529,"inserted":inserted,"replay_inserted":0,"base_sha256":original,"sha256":hashlib.sha256(a.out.read_bytes()).hexdigest()}))
if __name__=="__main__":main()
