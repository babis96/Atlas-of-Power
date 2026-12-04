"""Dated political offices; preserve statement provenance and explicit cabinet qualifiers."""
import hashlib, json
from wikidata_import import GROUPS, QID, query, resolve, setup

def init(db):
    setup(db)
    db.execute("""CREATE TABLE IF NOT EXISTS political_offices(
        statement TEXT PRIMARY KEY, person_id TEXT NOT NULL REFERENCES people(id),
        office_qid TEXT NOT NULL, office_name TEXT NOT NULL, starts TEXT, ends TEXT,
        cabinet_qid TEXT, evidence_url TEXT NOT NULL)""")
    db.execute("CREATE TABLE IF NOT EXISTS office_done_v3(qid TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS office_quarantine(id TEXT PRIMARY KEY, payload TEXT NOT NULL, reason TEXT NOT NULL)")

def ingest(db,row):
    val=lambda k:row.get(k,{}).get("value")
    q=lambda k:val(k).rsplit("/",1)[-1] if val(k) else None
    person,office,cabinet=q("person"),q("office"),q("cabinet")
    statement=val("statement")
    if not all(x and QID.fullmatch(x) for x in (person,office)) or (cabinet and not QID.fullmatch(cabinet)):
        raise ValueError("invalid QID")
    if not statement or not statement.startswith("http://www.wikidata.org/entity/statement/"):
        raise ValueError("invalid statement")
    starts,ends=val("start"),val("end")
    if starts and ends and starts>ends: raise ValueError("reversed office dates")
    with db:
        ident=resolve(db,person,val("personLabel") or person,"person")
        db.execute("INSERT OR IGNORE INTO political_offices VALUES (?,?,?,?,?,?,?,?)",
            (statement,ident,office,val("officeLabel") or office,starts,ends,cabinet,"https://www.wikidata.org/wiki/"+person))
        if cabinet:
            org=resolve(db,cabinet,val("cabinetLabel") or cabinet,"organization")
            db.execute("INSERT OR IGNORE INTO sources VALUES (?,?,?,?,?)",("wikidata-cc0","Wikidata","live","CC0","https://www.wikidata.org/wiki/Wikidata:Licensing"))
            key=hashlib.sha256((statement+"|cabinet|"+cabinet).encode()).hexdigest()
            db.execute("INSERT OR IGNORE INTO relationship_claims VALUES (?,?,?,?,?,?,?,?)",(key,ident,"cabinet_membership",org,"wikidata-cc0","https://www.wikidata.org/wiki/"+person,starts,ends))

def collect_next(db,batch=25):
    init(db)
    qs=[r[0] for r in db.execute("""SELECT DISTINCT g.qid FROM wd_entity_groups g JOIN people p ON p.id=g.entity_id
        WHERE g.group_name IN ('gr_politicians','gr_parliamentarians_v2','gr_prime_ministers_v2','gr_foreign_ministers','gr_education_ministers','gr_presidency_ministers') AND NOT EXISTS(SELECT 1 FROM office_done_v3 d WHERE d.qid=g.qid)
        ORDER BY g.qid LIMIT ?""",(batch,))]
    if not qs:return 0
    if not all(QID.fullmatch(q) for q in qs): raise ValueError("invalid batch")
    offices=sorted({c for g,(p,c,k) in GROUPS.items() if g.startswith("gr_") and p=="P39"})
    values=" ".join("wd:"+q for q in qs)
    allowed=" ".join("wd:"+q for q in offices)
    sparql=f"""SELECT DISTINCT ?person ?personLabel ?office ?officeLabel ?statement ?start ?end ?cabinet ?cabinetLabel WHERE {{
        VALUES ?person {{ {values} }}
        ?person p:P39 ?statement. ?statement ps:P39 ?office.
        {{ VALUES ?office {{ {allowed} }} }} UNION {{ ?statement pq:P5054 ?greekCabinet. ?greekCabinet wdt:P31 wd:Q15260617. }}
        FILTER NOT EXISTS {{ ?statement wikibase:rank wikibase:DeprecatedRank }}
        OPTIONAL {{ ?statement pq:P580 ?start }}
        OPTIONAL {{ ?statement pq:P582 ?end }}
        OPTIONAL {{ ?statement pq:P5054 ?cabinet. ?cabinet wdt:P31 wd:Q15260617. }}
        SERVICE wikibase:label {{ bd:serviceParam wikibase:language "el,en". }}
    }}"""
    from wikidata_claims import bounded_batch
    def run(db, subset):
        subset_values = ' '.join('wd:'+q for q in subset)
        for row in query(sparql.replace('VALUES ?person { '+values+' }','VALUES ?person { '+subset_values+' }')):
            try:
                ingest(db,row)
            except ValueError as exc:
                payload=json.dumps(row,sort_keys=True,ensure_ascii=False)
                with db:
                    db.execute("INSERT OR IGNORE INTO office_quarantine VALUES (?,?,?)",(hashlib.sha256(payload.encode()).hexdigest(),payload,str(exc)))
                print("Office row quarantined:",str(exc))
    qs=bounded_batch(db,qs,run)
    with db: db.executemany("INSERT OR IGNORE INTO office_done_v3 VALUES (?)",[(q,) for q in qs])
    return len(qs)
