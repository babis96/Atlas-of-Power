"""Referenced Wikidata claims only; relationships do not imply wrongdoing."""
import hashlib
from wikidata_import import query, resolve, setup
PROPERTIES={"P108":"employer","P3320":"board_member","P26":"spouse","P22":"father","P25":"mother","P40":"child","P3373":"sibling"}
def ingest_claim(db,q,name,other,other_name,prop,statement,reference):
    if prop not in PROPERTIES or not reference.startswith("https://") or not statement.startswith("http://www.wikidata.org/entity/statement/"): raise ValueError("unverified claim")
    with db:
        subject=resolve(db,q,name,"person")
        obj=resolve(db,other,other_name,"organization" if prop in ("P108","P3320") else "person")
        db.execute("INSERT OR IGNORE INTO sources VALUES (?,?,?,?,?)",("wikidata-cc0","Wikidata","live","CC0","https://www.wikidata.org/wiki/Wikidata:Licensing"))
        ident=hashlib.sha256((statement+"|"+reference).encode()).hexdigest()
        db.execute("INSERT OR IGNORE INTO relationship_claims VALUES (?,?,?,?,?,?,?,?)",(ident,subject,PROPERTIES[prop],obj,"wikidata-cc0",reference,None,None))
def collect_claims(db,qs):
    from wikidata_import import QID
    if not qs or any(not QID.fullmatch(q) for q in qs): raise ValueError("invalid batch")
    values=" ".join("wd:"+q for q in qs)
    for prop in PROPERTIES:
        sparql=f"""SELECT DISTINCT ?person ?personLabel ?other ?otherLabel ?statement ?reference WHERE {{
        VALUES ?person {{ {values} }}
        {("?other p:P3320 ?statement. ?statement ps:P3320 ?person;" if prop=="P3320" else f"?person p:{prop} ?statement. ?statement ps:{prop} ?other;")} prov:wasDerivedFrom ?ref.
        {{ ?ref pr:P854 ?reference. FILTER(STRSTARTS(STR(?reference), "https://")) }}
        UNION {{ ?ref pr:P248 ?publication. FILTER(REGEX(STR(?publication), "^http://www.wikidata.org/entity/Q[1-9][0-9]*$")) BIND(IRI(CONCAT("https://www.wikidata.org/wiki/",STRAFTER(STR(?publication),"/entity/"))) AS ?reference) }}
        FILTER NOT EXISTS {{ ?statement wikibase:rank wikibase:DeprecatedRank }}
        SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
        }}"""
        for row in query(sparql):
            v=lambda k:row[k]["value"]
            if not v("reference").startswith("https://"): continue
            ingest_claim(db,v("person").rsplit("/",1)[-1],v("personLabel"),v("other").rsplit("/",1)[-1],v("otherLabel"),prop,v("statement"),v("reference"))

def collect_next(db,batch_size=15):
    """Use local Greek identities; mark only fully processed batches."""
    setup(db)
    db.execute("CREATE TABLE IF NOT EXISTS relationship_done_v3(qid TEXT PRIMARY KEY)")
    qs=[r[0] for r in db.execute("""SELECT DISTINCT g.qid FROM wd_entity_groups g
        JOIN people p ON p.id=g.entity_id
        WHERE g.group_name GLOB 'gr_*' AND NOT EXISTS
        (SELECT 1 FROM relationship_done_v3 d WHERE d.qid=g.qid)
        ORDER BY g.qid LIMIT ?""",(batch_size,))]
    if not qs: return 0
    qs=bounded_batch(db,qs,collect_claims)
    with db:
        db.executemany("INSERT OR IGNORE INTO relationship_done_v3 VALUES (?)",[(q,) for q in qs])
    return len(qs)

def collect_ownership(db,qs):
    """Collect referenced ownership and founder claims for known organizations."""
    from wikidata_import import QID
    if not qs or any(not QID.fullmatch(q) for q in qs): raise ValueError("invalid batch")
    values=" ".join("wd:"+q for q in qs)
    for prop,predicate in (("P127","owned_by"),("P112","founded_by")):
        sparql=f"""SELECT DISTINCT ?org ?orgLabel ?owner ?ownerLabel ?statement ?reference ?human WHERE {{
          VALUES ?org {{ {values} }}
          ?org p:{prop} ?statement. ?statement ps:{prop} ?owner; prov:wasDerivedFrom ?ref.
          {{ ?ref pr:P854 ?reference. FILTER(STRSTARTS(STR(?reference), "https://")) }}
        UNION {{ ?ref pr:P248 ?publication. FILTER(REGEX(STR(?publication), "^http://www.wikidata.org/entity/Q[1-9][0-9]*$")) BIND(IRI(CONCAT("https://www.wikidata.org/wiki/",STRAFTER(STR(?publication),"/entity/"))) AS ?reference) }}
          FILTER NOT EXISTS {{ ?statement wikibase:rank wikibase:DeprecatedRank }}
          BIND(EXISTS {{ ?owner wdt:P31 wd:Q5 }} AS ?human)
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "el,en". }}
        }}"""
        for row in query(sparql):
            v=lambda k:row[k]["value"]
            if not v("reference").startswith("https://"): continue
            with db:
                subject=resolve(db,v("org").rsplit("/",1)[-1],v("orgLabel"),"organization")
                obj=resolve(db,v("owner").rsplit("/",1)[-1],v("ownerLabel"),"person" if v("human")=="true" else "organization")
                db.execute("INSERT OR IGNORE INTO sources VALUES (?,?,?,?,?)",("wikidata-cc0","Wikidata","live","CC0","https://www.wikidata.org/wiki/Wikidata:Licensing"))
                ident=hashlib.sha256((v("statement")+"|"+v("reference")).encode()).hexdigest()
                db.execute("INSERT OR IGNORE INTO relationship_claims VALUES (?,?,?,?,?,?,?,?)",(ident,subject,predicate,obj,"wikidata-cc0",v("reference"),None,None))

def collect_ownership_next(db,batch_size=25):
    """Track completed organizations individually, including empty results."""
    setup(db)
    db.execute("CREATE TABLE IF NOT EXISTS ownership_done_v2(qid TEXT PRIMARY KEY)")
    qs=[r[0] for r in db.execute("""SELECT DISTINCT g.qid FROM wd_entity_groups g
        JOIN organizations o ON o.id=g.entity_id
        WHERE g.group_name GLOB 'gr_*' AND NOT EXISTS
        (SELECT 1 FROM ownership_done_v2 d WHERE d.qid=g.qid)
        ORDER BY g.qid LIMIT ?""",(batch_size,))]
    if not qs: return 0
    qs=bounded_batch(db,qs,collect_ownership)
    with db:
        db.executemany("INSERT OR IGNORE INTO ownership_done_v2 VALUES (?)",[(q,) for q in qs])
    return len(qs)

def bounded_batch(db,qs,collector):
    """Split only explicit oversized requests; never retry a throttled endpoint."""
    from urllib.error import HTTPError
    try:
        collector(db,qs)
        return qs
    except HTTPError as exc:
        if exc.code != 414 or len(qs)<=1: raise
        return bounded_batch(db,qs[:max(1,len(qs)//2)],collector)
