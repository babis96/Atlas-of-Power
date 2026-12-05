"""Export historical evidence to a separate SQLite database, never merge identities."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
import tempfile
from pathlib import Path

DEFAULT = Path("docs/military-political-1941-1974.json")

def payload(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def export(source, output):
    raw = Path(source).read_bytes()
    d = json.loads(raw)
    if d["schema"] != 1:
        raise ValueError("Unsupported schema")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "historical.sqlite"
        with closing(sqlite3.connect(staged)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""
                CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE source(id TEXT PRIMARY KEY,url TEXT NOT NULL,payload TEXT NOT NULL);
                CREATE TABLE node(id TEXT PRIMARY KEY,label TEXT NOT NULL,kind TEXT NOT NULL,payload TEXT NOT NULL);
                CREATE TABLE claim(id INTEGER PRIMARY KEY,subject TEXT NOT NULL REFERENCES node(id),
                    predicate TEXT NOT NULL,object TEXT NOT NULL REFERENCES node(id),
                    start TEXT,end TEXT,source TEXT NOT NULL REFERENCES source(id),
                    status TEXT NOT NULL CHECK(status IN ('reported','documented')),
                    payload TEXT NOT NULL,CHECK(start IS NULL OR end IS NULL OR start<=end));
                CREATE UNIQUE INDEX claim_exact_payload ON claim(payload);
                CREATE INDEX claim_subject ON claim(subject,status);
                CREATE INDEX claim_object ON claim(object,status);
                CREATE INDEX claim_source ON claim(source);
                CREATE INDEX node_label ON node(label);
                CREATE TABLE identity_candidate(id INTEGER PRIMARY KEY,status TEXT NOT NULL,payload TEXT NOT NULL);
                CREATE TABLE candidate_node(candidate_id INTEGER REFERENCES identity_candidate(id),
                    node_id TEXT REFERENCES node(id),PRIMARY KEY(candidate_id,node_id));
                CREATE INDEX candidate_by_node ON candidate_node(node_id);
            """)
            db.executemany("INSERT INTO metadata VALUES(?,?)", [
                ("source_sha256", hashlib.sha256(raw).hexdigest()),
                ("scope", d["scope"]), ("policy", d["policy"]),
                ("schema", str(d["schema"])),
                ("other_fields",payload({k:v for k,v in d.items() if k not in ("nodes","claims","sources","identity_review")})),
                ("identity_policy", payload(d["identity_review"]["policy"]))])
            db.executemany("INSERT INTO source VALUES(?,?,?)",
                [(k,v["url"],payload(v)) for k,v in d["sources"].items()])
            db.executemany("INSERT INTO node VALUES(?,?,?,?)",
                [(n["id"],n["label"],n["kind"],payload(n)) for n in d["nodes"]])
            db.executemany("INSERT INTO claim VALUES(?,?,?,?,?,?,?,?,?)", [
                (i,c["subject"],c["predicate"],c["object"],c.get("start"),c.get("end"),c["source"],c["status"],payload(c))
                for i,c in enumerate(d["claims"],1)])
            candidates=d["identity_review"]["candidates"]
            for i,c in enumerate(candidates,1):
                db.execute("INSERT INTO identity_candidate VALUES(?,?,?)",(i,c["status"],payload(c)))
                db.executemany("INSERT INTO candidate_node VALUES(?,?)",[(i,n) for n in c["ids"]])
                for s in c.get("evidence_sources",[]):
                    if s not in d["sources"]:
                        raise ValueError("Unknown evidence source: "+s)
            report={t:db.execute("SELECT COUNT(*) FROM "+t).fetchone()[0]
                    for t in ("node","claim","source","identity_candidate")}
            report["status"]=dict(db.execute("SELECT status,COUNT(*) FROM claim GROUP BY status"))
            report["integrity"]=db.execute("PRAGMA integrity_check").fetchone()[0]
            report["foreign_key_violations"]=len(db.execute("PRAGMA foreign_key_check").fetchall())
            if report["integrity"]!="ok" or report["foreign_key_violations"]:
                raise ValueError(report)
        if output.exists():
            raise FileExistsError(output)
        staged.replace(output)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=DEFAULT)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(export(args.source,args.out),ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    main()
