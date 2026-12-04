"""Conservative counts: shared QIDs count once across entity tables."""
import sqlite3,json,argparse
def metrics(db):
    people=db.execute("SELECT COUNT(*) FROM people").fetchone()[0]
    orgs=db.execute("SELECT COUNT(*) FROM organizations").fetchone()[0]
    unique=db.execute("""SELECT COUNT(*) FROM (SELECT COALESCE(NULLIF(wikidata,''),id) AS key FROM people UNION SELECT CASE WHEN id LIKE 'wikidata:Q%' THEN substr(id,10) ELSE id END FROM organizations)""").fetchone()[0]
    return {"people_rows":people,"organization_rows":orgs,"distinct_identity_keys":unique,"terms":db.execute("SELECT COUNT(*) FROM terms").fetchone()[0],"claims":db.execute("SELECT COUNT(*) FROM relationship_claims").fetchone()[0],"integrity":db.execute("PRAGMA integrity_check").fetchone()[0],"foreign_key_errors":len(db.execute("PRAGMA foreign_key_check").fetchall())}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",default="data/atlas.sqlite");a=p.parse_args()
    with sqlite3.connect(a.db) as db:
        m=metrics(db);print(json.dumps(m,indent=2))
        if m["integrity"]!="ok" or m["foreign_key_errors"]: raise SystemExit(1)
