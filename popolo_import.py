"""Pinned Popolo importer. Publication requires separately verified license."""
import json, sqlite3, urllib.request, re
from wikidata_import import setup, resolve, QID
PIN="e6dc9b4adcd34af74aa9199bb98b2f43787d0b74"
REPO="everypolitician/everypolitician-data"
BASE="https://raw.githubusercontent.com/"+REPO+"/"+PIN+"/"
def fetch(path):
    if not re.fullmatch(r"[A-Za-z0-9_./-]+",path) or ".." in path: raise ValueError("invalid path")
    with urllib.request.urlopen(BASE+path,timeout=90) as r: return json.load(r)
def ingest(db,doc,path,country,license_name,license_url):
    if license_name not in ("CC0","CC-BY-4.0","CC-BY-SA-4.0") or not license_url.startswith("https://"): raise ValueError("verified license required")
    source="ep:"+path
    with db:
        db.execute("INSERT OR IGNORE INTO sources VALUES (?,?,?,?,?)",(source,REPO,PIN,license_name,BASE+path))
        ids={}
        for p in doc["persons"]:
            qs={x["identifier"] for x in p.get("identifiers",[]) if x.get("scheme")=="wikidata" and QID.fullmatch(x.get("identifier",""))}
            if len(qs)>1: raise ValueError("ambiguous person")
            if qs: ident=resolve(db,next(iter(qs)),p["name"],"person")
            else:
                ident="ep:"+p["id"]
                db.execute("INSERT OR IGNORE INTO people VALUES (?,?,NULL)",(ident,p["name"]))
            ids[p["id"]]=ident
        events={e["id"]:e for e in doc.get("events",[])}
        for m in doc.get("memberships",[]):
            if m.get("person_id") not in ids: raise ValueError("orphan membership")
            event=events.get(m.get("legislative_period_id"),{})
            starts=m.get("start_date") or event.get("start_date") or ""
            ends=m.get("end_date") or event.get("end_date") or ""
            if starts and ends and starts>ends: raise ValueError("invalid dates")
            db.execute("INSERT OR IGNORE INTO terms VALUES (?,?,?,?,?,?,?,?)",(ids[m["person_id"]],source,"legislature:"+str(m.get("legislative_period_id","")),starts,ends,country,str(m.get("area_id","")),str(m.get("on_behalf_of_id",""))))
    return len(ids)
def collect(db,license_name,license_url):
    setup(db)
    for country in fetch("countries.json"):
        for legislature in country["legislatures"]:
            path=legislature["popolo"]
            ingest(db,fetch(path),path,country["code"],license_name,license_url)
