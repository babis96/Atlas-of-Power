"""Lossless source-local historical staging; never merges identities by name."""
import argparse, hashlib, json, sqlite3
from pathlib import Path
from urllib.parse import urlparse
FILES=("banking-development-history.json","chambers-industry-history.json","crete-trade-registers.json","historical-vessels.json")
def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def digest(x):
    return hashlib.sha256(x.encode("utf-8")).hexdigest()
def load(root):
    out=[]
    for name in FILES:
        raw=(root/name).read_bytes()
        d=json.loads(raw)
        version=hashlib.sha256(raw).hexdigest()
        seen=set()
        for kind,rows in (("record",d["records"]),("relation",d.get("relations",[]))):
            for row in rows:
                payload=canonical(row)
                key=row["id"] if kind=="record" else digest(payload)
                if not isinstance(key,str) or not key or (kind,key) in seen:
                    raise ValueError("duplicate or invalid source-local identifier")
                seen.add((kind,key))
                source=d.get("sources",{}).get(row.get("source"),row.get("source"))
                if not isinstance(source,str) or urlparse(source).scheme!="https":
                    raise ValueError("missing HTTPS provenance")
                out.append((name,version,kind,key,source,payload))
        if name.startswith("banking"):
            ids={r["id"] for r in d["records"]}
            if any(r["subject"] not in ids or r["object"] not in ids for r in d["relations"]):
                raise ValueError("unresolved banking endpoint")
    return out
def ingest(db,rows):
    if db.in_transaction: raise ValueError("caller transaction already active")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS historical_source_claims(
          collection TEXT NOT NULL, version_sha256 TEXT NOT NULL,
          kind TEXT NOT NULL CHECK(kind IN ('record','relation')),
          local_id TEXT NOT NULL, source_url TEXT NOT NULL, payload_json TEXT NOT NULL,
          PRIMARY KEY(collection,version_sha256,kind,local_id))""")
        before=db.total_changes
        db.executemany("INSERT INTO historical_source_claims VALUES(?,?,?,?,?,?) ON CONFLICT(collection,version_sha256,kind,local_id) DO NOTHING",rows)
        for row in rows:
            actual=db.execute("SELECT source_url,payload_json FROM historical_source_claims WHERE collection=? AND version_sha256=? AND kind=? AND local_id=?",row[:4]).fetchone()
            if actual!=row[4:]: raise ValueError("claim collision")
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("database integrity failure")
        added=db.total_changes-before
        db.commit()
        return added
    except BaseException:
        db.rollback()
        raise
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True,type=Path,help="Existing SQLite copy; production path refused")
    p.add_argument("--docs",type=Path,default=Path("docs"))
    args=p.parse_args()
    if args.db.resolve()==Path("data/atlas.sqlite").resolve() or not args.db.is_file():
        p.error("provide an existing staging copy, not the production database")
    rows=load(args.docs)
    with sqlite3.connect(args.db) as db:
        first=ingest(db,rows)
        replay=ingest(db,rows)
        if replay: raise ValueError("non-idempotent replay")
        print(json.dumps({"input_claims":len(rows),"inserted":first,"replay_inserted":replay}))
if __name__=="__main__": main()
