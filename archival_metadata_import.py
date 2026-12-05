"""Add CC0 archival metadata to a copy of the atlas; no identity inference."""
import argparse,hashlib,json,sqlite3,shutil
from pathlib import Path
from urllib.parse import urlparse
SOURCES={"pandektis-industrial-metadata.json":"pandektis_industrial","helexpo-metadata.json":"HELEXPO"}
def ingest(db,path):
    raw=path.read_bytes();d=json.loads(raw);collection=SOURCES[path.name]
    if d["license"]!="CC0-1.0" or d.get("collection",collection)!=collection:raise ValueError("source gate")
    rows=d["records"]
    if not rows or d["count"]!=len(rows) or len({r["id"] for r in rows})!=len(rows):raise ValueError("count")
    version=hashlib.sha256(raw).hexdigest()
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS archival_metadata(collection TEXT NOT NULL, version_sha256 TEXT NOT NULL, source_id TEXT NOT NULL, source_url TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(collection,version_sha256,source_id))""")
        before=db.total_changes
        for r in rows:
            if urlparse(r["source"]).hostname!="aggregator.ekt.gr" or urlparse(r["source"]).scheme!="https":raise ValueError("provenance")
            payload=json.dumps(r,ensure_ascii=False,sort_keys=True)
            key=(collection,version,r["id"])
            db.execute("INSERT OR IGNORE INTO archival_metadata VALUES(?,?,?,?,?)",(*key,r["source"],payload))
            if db.execute("SELECT source_url,payload FROM archival_metadata WHERE collection=? AND version_sha256=? AND source_id=?",key).fetchone()!=(r["source"],payload):raise ValueError("collision")
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():raise ValueError("integrity")
        return {"collection":collection,"sha256":version,"count":len(rows),"inserted":db.total_changes-before}
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    base=Path("data/atlas.sqlite")
    if a.out.exists():raise ValueError("candidate exists")
    sha=hashlib.sha256(base.read_bytes()).hexdigest()
    shutil.copyfile(base,a.out)
    with sqlite3.connect(a.out) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("ATTACH DATABASE ? AS baseline",(str(base.resolve()),))
        tables=[r[0] for r in db.execute("SELECT name FROM baseline.sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        reports=[]
        for name in SOURCES:
            path=Path("docs")/name
            if not path.exists():continue
            reports.append(ingest(db,path))
            if ingest(db,path)["inserted"]:raise ValueError("replay")
        if not reports:raise ValueError("no metadata")
        for t in tables:
            q='"'+t.replace('"','""')+'"'
            if db.execute(f"SELECT * FROM baseline.{q} EXCEPT SELECT * FROM main.{q}").fetchone():raise ValueError("baseline changed")
    if hashlib.sha256(base.read_bytes()).hexdigest()!=sha:raise ValueError("base modified")
    print(json.dumps({"base_sha256":sha,"candidate_sha256":hashlib.sha256(a.out.read_bytes()).hexdigest(),"collections":reports},indent=2))
if __name__=="__main__":main()
