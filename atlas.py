"""Pinned public-source importer; no name-only entity merging."""
import argparse, base64, hashlib, json, os, re, sqlite3, urllib.request
from pathlib import Path
import yaml

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY, repository TEXT NOT NULL, sha TEXT NOT NULL, license TEXT NOT NULL, url TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS people(id TEXT PRIMARY KEY, name TEXT NOT NULL, wikidata TEXT);
CREATE TABLE IF NOT EXISTS terms(person_id TEXT NOT NULL REFERENCES people(id), source_id TEXT NOT NULL REFERENCES sources(id), kind TEXT NOT NULL, starts TEXT NOT NULL, ends TEXT NOT NULL, state TEXT NOT NULL, district TEXT NOT NULL, party TEXT NOT NULL, PRIMARY KEY(person_id,source_id,kind,starts,ends,state,district,party));
CREATE INDEX IF NOT EXISTS terms_by_state ON terms(state,starts);
CREATE INDEX IF NOT EXISTS people_by_wikidata ON people(wikidata);
CREATE TABLE IF NOT EXISTS organizations(id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS relationship_claims(id TEXT PRIMARY KEY, subject_id TEXT NOT NULL, predicate TEXT NOT NULL, object_id TEXT NOT NULL, source_id TEXT NOT NULL REFERENCES sources(id), evidence_url TEXT NOT NULL, starts TEXT, ends TEXT);
"""
def git_sha(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()

def download(source):
    url="https://api.github.com/repos/"+source["repository"]+"/git/blobs/"+source["blob_sha"]
    headers={"Accept":"application/vnd.github+json","User-Agent":"Atlas-of-Power"}
    token=os.environ.get("GITHUB_TOKEN")
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,headers=headers)
    with urllib.request.urlopen(req,timeout=120) as response:
        payload=json.loads(response.read(30*1024*1024))
    if payload["encoding"]!="base64": raise ValueError("unexpected encoding")
    raw=base64.b64decode(payload["content"])
    if git_sha(raw)!=source["blob_sha"]: raise ValueError("source hash mismatch")
    return raw

def ingest(db, source, raw):
    if git_sha(raw)!=source["blob_sha"]: raise ValueError("source hash mismatch")
    rows=yaml.safe_load(raw)
    if not isinstance(rows,list): raise ValueError("expected list")
    db.executescript(SCHEMA)
    identities=set()
    nterms=0
    with db:
        db.execute("INSERT OR IGNORE INTO sources VALUES (?,?,?,?,?)",(source["id"],source["repository"],source["blob_sha"],source["license"],"https://github.com/"+source["repository"]))
        stored=db.execute("SELECT sha FROM sources WHERE id=?",(source["id"],)).fetchone()[0]
        if stored!=source["blob_sha"]: raise ValueError("source version collision")
        for p in rows:
            key=str(p["id"]["bioguide"])
            if not re.fullmatch(r"[A-Z][0-9]{6}",key) or key in identities: raise ValueError("invalid or duplicate bioguide "+key)
            identities.add(key)
            ident="bioguide:"+key
            names=p["name"]
            name=str(names.get("official_full") or " ".join(str(names[k]) for k in ("first","middle","last","suffix") if names.get(k)))
            if not name.strip(): raise ValueError("missing name")
            q=p["id"].get("wikidata")
            q=q if isinstance(q,str) and re.fullmatch(r"Q[1-9][0-9]*",q) else None
            db.execute("INSERT OR IGNORE INTO people VALUES (?,?,?)",(ident,name,q))
            for t in p["terms"]:
                kind=t["type"]
                if kind not in ("rep","sen"): raise ValueError("unexpected term kind")
                starts,ends=str(t["start"]),str(t["end"])
                if starts>ends: raise ValueError("reversed term dates")
                db.execute("INSERT OR IGNORE INTO terms VALUES (?,?,?,?,?,?,?,?)",(ident,source["id"],kind,starts,ends,str(t["state"]),str(t.get("district","")),str(t.get("party",""))))
                nterms+=1
        actual=db.execute("SELECT COUNT(*) FROM terms WHERE source_id=?",(source["id"],)).fetchone()[0]
        if (len(identities),nterms,actual)!=(source["expected_people"],source["expected_terms"],source["expected_terms"]):
            raise ValueError(f"source count mismatch: {len(identities)}, {nterms}, {actual}")
        if db.execute("PRAGMA foreign_key_check").fetchall(): raise ValueError("orphaned terms")
    return {"people":len(identities),"terms":actual}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",default="data/atlas.sqlite")
    parser.add_argument("--input",help="local exact source blob for offline replay")
    args=parser.parse_args()
    source=json.loads(Path("bulk_sources.json").read_text())["sources"][0]
    raw=Path(args.input).read_bytes() if args.input else download(source)
    path=Path(args.db)
    path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(path) as db:
        first=ingest(db,source,raw)
        second=ingest(db,source,raw)
        if first!=second or db.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise ValueError("QA failed")
        print(json.dumps({"first":first,"replay":second,"integrity":"ok","source_sha":source["blob_sha"]}))
if __name__=="__main__": main()
