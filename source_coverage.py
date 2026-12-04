"""Aggregate source coverage only; no individual identifiers or relationship records."""
import re
from timeline_export import year

def has_table(db,name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(name,)).fetchone() is not None

def source_coverage(db):
    if not has_table(db,"sources"): return []
    rows=[]
    for sid,repo,sha,license_name,url in db.execute("SELECT id,repository,sha,license,url FROM sources ORDER BY id"):
        terms=db.execute("SELECT COUNT(*) FROM terms WHERE source_id=?",(sid,)).fetchone()[0]
        claims=db.execute("SELECT COUNT(*) FROM relationship_claims WHERE source_id=?",(sid,)).fetchone()[0]
        edges=db.execute("SELECT COUNT(*) FROM (SELECT DISTINCT subject_id,predicate,object_id FROM relationship_claims WHERE source_id=?)",(sid,)).fetchone()[0]
        rows.append({"id":sid,"repository":repo,"version":sha,"license":license_name,"url":url if url.startswith("https://") else None,"terms":terms,"claims":claims,"edges":edges})
    return rows

def office_periods(db):
    if not has_table(db,"political_offices"): return []
    periods=[(1821,1843),(1844,1913),(1914,1944),(1945,1973),(1974,1989),(1990,2009),(2010,2026)]
    counts=[{"period":str(a)+"–"+str(b),"start":a,"end":b,"records":0} for a,b in periods]
    outside=unknown=0
    for (starts,) in db.execute("SELECT starts FROM political_offices"):
        y=year(starts)
        if y is None:
            unknown+=1
        else:
            for r in counts:
                if r["start"]<=y<=r["end"]:
                    r["records"]+=1
                    break
            else: outside+=1
    return counts+[{"period":"outside","records":outside},{"period":"unknown","records":unknown}]
