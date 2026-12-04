"""Conservative counts: shared QIDs count once across entity tables."""
import sqlite3,json,argparse
def metrics(db):
    people=db.execute("SELECT COUNT(*) FROM people").fetchone()[0]
    orgs=db.execute("SELECT COUNT(*) FROM organizations").fetchone()[0]
    unique=db.execute("""SELECT COUNT(*) FROM (SELECT COALESCE(NULLIF(wikidata,''),id) AS key FROM people UNION SELECT CASE WHEN id LIKE 'wikidata:Q%' THEN substr(id,10) ELSE id END FROM organizations)""").fetchone()[0]
    greek = db.execute("SELECT COUNT(DISTINCT qid) FROM wd_entity_groups WHERE group_name GLOB 'gr_*'").fetchone()[0] if db.execute("SELECT 1 FROM sqlite_master WHERE name='wd_entity_groups'").fetchone() else 0
    offices = db.execute("SELECT COUNT(*) FROM political_offices").fetchone()[0] if db.execute("SELECT 1 FROM sqlite_master WHERE name='political_offices'").fetchone() else 0
    cabinets = db.execute("SELECT COUNT(DISTINCT subject_id || '|' || object_id) FROM relationship_claims WHERE predicate='cabinet_membership'").fetchone()[0]
    by_type = dict(db.execute("SELECT predicate,COUNT(*) FROM relationship_claims GROUP BY predicate"))
    edges_by_type = dict(db.execute("SELECT predicate,COUNT(*) FROM (SELECT DISTINCT subject_id,predicate,object_id FROM relationship_claims) GROUP BY predicate"))
    checkpoints = {name:db.execute("SELECT COUNT(*) FROM "+name).fetchone()[0] if db.execute("SELECT 1 FROM sqlite_master WHERE name=?",(name,)).fetchone() else 0 for name in ("office_done_v3","relationship_done_v3","ownership_done_v2")}
    connected = db.execute("SELECT COUNT(*) FROM (SELECT subject_id AS id FROM relationship_claims UNION SELECT object_id FROM relationship_claims)").fetchone()[0]
    return {"connected_entity_ids":connected,"collection_checkpoints":checkpoints,"claims_by_type":by_type,"distinct_edges_by_type":edges_by_type,"distinct_edges":sum(edges_by_type.values()),"political_offices":offices,"cabinet_memberships":cabinets,"greek_tracked_qids":greek,"people_rows":people,"organization_rows":orgs,"distinct_identity_keys":unique,"terms":db.execute("SELECT COUNT(*) FROM terms").fetchone()[0],"claims":db.execute("SELECT COUNT(*) FROM relationship_claims").fetchone()[0],"integrity":db.execute("PRAGMA integrity_check").fetchone()[0],"foreign_key_errors":len(db.execute("PRAGMA foreign_key_check").fetchall())}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",default="data/atlas.sqlite");a=p.parse_args()
    with sqlite3.connect(a.db) as db:
        m=metrics(db);print(json.dumps(m,indent=2))
        if m["integrity"]!="ok" or m["foreign_key_errors"]: raise SystemExit(1)
