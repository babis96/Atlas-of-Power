"""CC0 Wikidata importer; additive SQLite writes and resumable keyset pages."""
import argparse, json, re, sqlite3, urllib.request, urllib.parse, time, hashlib
from atlas import SCHEMA
from urllib.error import HTTPError
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

class RateLimited(RuntimeError): pass

def retry_delay(value, attempt):
    try: return max(5, int(value))
    except (ValueError, TypeError):
        try: return max(5, (parsedate_to_datetime(value)-datetime.now(timezone.utc)).total_seconds())
        except (ValueError, TypeError, OverflowError): return min(120, 15*2**attempt)

QID=re.compile(r"Q[1-9][0-9]*$")
ENDPOINT="https://query.wikidata.org/sparql"
GROUPS={"businesspeople":("P106","Q43845","person"),"companies":("P31","Q783794","organization")}
GROUPS.update({"gr_politicians":("P106","Q82955","person"),"gr_businesspeople":("P106","Q43845","person"),"gr_companies":("P31","Q783794","organization")})
GROUPS.update({"gr_bankers":("P106","Q806798","person"),"gr_industrialists":("P106","Q15911314","person"),"gr_banks":("P31","Q22687","organization"),"gr_newspapers":("P31","Q11032","organization")})
GROUPS.update({"gr_parliamentarians_v2":("P39","Q18915989","person"),"gr_prime_ministers_v2":("P39","Q4377230","person"),"gr_tv":("P31","Q1616075","organization"),"gr_shipping":("P31","Q1058914","organization")})
GROUPS.update({"gr_cabinets":("P31","Q15260617","organization"),"gr_foreign_ministers":("P39","Q16147098","person"),"gr_education_ministers":("P39","Q19858443","person"),"gr_presidency_ministers":("P39","Q19858568","person")})
GROUPS["gr_shipowners"]=("P106","Q500251","person")
def setup(db):
    db.executescript(SCHEMA)
    db.execute("CREATE TABLE IF NOT EXISTS wd_entity_groups(qid TEXT NOT NULL, group_name TEXT NOT NULL, entity_id TEXT NOT NULL, PRIMARY KEY(qid,group_name))")
    db.execute("CREATE TABLE IF NOT EXISTS wd_progress(group_name TEXT PRIMARY KEY, cursor TEXT NOT NULL)")
def resolve(db,q,name,kind):
    if not QID.fullmatch(q) or not name.strip(): raise ValueError("invalid entity")
    if kind=="person":
        rows=db.execute("SELECT id FROM people WHERE wikidata=? ORDER BY id",(q,)).fetchall()
        if len(rows)>1: raise ValueError("ambiguous QID "+q)
        if rows: return rows[0][0]
        ident="wikidata:"+q
        db.execute("INSERT OR IGNORE INTO people VALUES (?,?,?)",(ident,name,q))
    elif kind=="organization":
        ident="wikidata:"+q
        db.execute("INSERT OR IGNORE INTO organizations VALUES (?,?)",(ident,name))
    else: raise ValueError("invalid kind")
    return ident
def query(sparql):
    req=urllib.request.Request(ENDPOINT+"?"+urllib.parse.urlencode({"query":sparql,"format":"json"}),headers={"User-Agent":"Atlas-of-Power/1.0 (https://github.com/babis96/Atlas-of-Power)","Accept":"application/sparql-results+json"})
    for attempt in range(3):
        time.sleep(5)
        try:
            with urllib.request.urlopen(req,timeout=90) as r: return json.load(r)["results"]["bindings"]
        except HTTPError as exc:
            if exc.code not in (429, 502, 503, 504): raise
            delay=retry_delay(exc.headers.get("Retry-After"),attempt)
            if attempt==2 or delay>120: raise RateLimited("Wikidata temporarily unavailable; resume in a later run") from exc
            time.sleep(delay)
def ingest_page(db,group,rows):
    _,_,kind=GROUPS[group]
    with db:
        cursor=db.execute("SELECT cursor FROM wd_progress WHERE group_name=?",(group,)).fetchone()
        last=cursor[0] if cursor else ""
        for row in rows:
            q=row["item"]["value"].rsplit("/",1)[-1]
            if q<=last: raise ValueError("unordered page")
            ident=resolve(db,q,row["label"]["value"],kind)
            db.execute("INSERT OR IGNORE INTO wd_entity_groups VALUES (?,?,?)",(q,group,ident))
            last=q
        if rows: db.execute("INSERT INTO wd_progress VALUES (?,?) ON CONFLICT(group_name) DO UPDATE SET cursor=excluded.cursor",(group,last))
    return len(rows)
def collect(db,group,pages=10,limit=250):
    prop,cls,kind=GROUPS[group]
    scope = ("?item wdt:P27 wd:Q41." if kind=="person" else "?item wdt:P17 wd:Q41.") if group.startswith("gr_") else ""
    if group=="gr_cabinets" or (group.startswith("gr_") and prop=="P39"): scope=""
    db.execute("CREATE TABLE IF NOT EXISTS wd_completed(group_name TEXT PRIMARY KEY)")
    if db.execute("SELECT 1 FROM wd_completed WHERE group_name=?",(group,)).fetchone(): return
    for _ in range(pages):
        row=db.execute("SELECT cursor FROM wd_progress WHERE group_name=?",(group,)).fetchone()
        cursor=row[0] if row else ""
        if cursor and not QID.fullmatch(cursor): raise ValueError("bad cursor")
        sparql=f'''SELECT ?item (SAMPLE(?name) AS ?label) WHERE {{
          {{ SELECT DISTINCT ?item WHERE {{ ?item wdt:{prop} wd:{cls}. {scope} FILTER(STRAFTER(STR(?item), "/entity/") > "{cursor}") }} ORDER BY STR(?item) LIMIT {int(limit)} }}
          OPTIONAL {{ ?item rdfs:label ?english. FILTER(LANG(?english)="en") }}
          OPTIONAL {{ ?item rdfs:label ?greek. FILTER(LANG(?greek)="el") }}
          BIND(COALESCE(?greek, ?english, STRAFTER(STR(?item), "/entity/")) AS ?name)
        }} GROUP BY ?item ORDER BY STR(?item)'''
        rows=query(sparql)
        if not rows:
            with db: db.execute("INSERT OR IGNORE INTO wd_completed VALUES (?)",(group,))
            break
        ingest_page(db,group,rows)
        time.sleep(2)
def refresh_completed(db,scope):
    """Explicit additive refresh; preserve all entities and provenance."""
    db.execute("CREATE TABLE IF NOT EXISTS wd_completed(group_name TEXT PRIMARY KEY)")
    with db:
        groups=[g for (g,) in db.execute("SELECT group_name FROM wd_completed") if g.startswith("gr_")==(scope=="greece")]
        db.executemany("DELETE FROM wd_progress WHERE group_name=?",[(g,) for g in groups])
        db.executemany("DELETE FROM wd_completed WHERE group_name=?",[(g,) for g in groups])
    return len(groups)

def main():
    p=argparse.ArgumentParser(); p.add_argument("--db",default="data/atlas.sqlite"); p.add_argument("--pages",type=int,default=10); p.add_argument("--scope",choices=["greece","global"],default="greece"); p.add_argument("--refresh-completed",action="store_true"); a=p.parse_args()
    with sqlite3.connect(a.db) as db:
        setup(db)
        if a.refresh_completed: print("Refreshed groups:",refresh_completed(db,a.scope))
        try:
            for group in GROUPS:
                if group.startswith("gr_") == (a.scope=="greece"): collect(db,group,a.pages)
        except RateLimited as exc:
            print(str(exc))
        print(db.execute("SELECT COUNT(*) FROM people").fetchone(),db.execute("SELECT COUNT(*) FROM organizations").fetchone())
if __name__=="__main__": main()
