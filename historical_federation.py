"""Read-only federation across historical and institutional collections.
Never join identities by names; the collection namespace is part of every ID.
"""
import argparse
import json
import sqlite3
import tempfile
import unicodedata
from contextlib import closing
from pathlib import Path
from historical_network_sqlite import export, DEFAULT

GRAPH=Path("docs/institutional-relation-graph.json")
MAIN=Path("data/atlas.sqlite")
EKT=Path("docs/ekt-persons-roles/persons.sqlite")

def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)

def federate(historical, institutional=GRAPH, main=MAIN, ekt=EKT):
    with closing(readonly(historical)) as db:
        for alias,path in (("canonical",main),("authority",ekt)):
            db.execute("ATTACH DATABASE ? AS "+alias,(Path(path).resolve().as_uri()+"?mode=ro",))
        db.execute("PRAGMA query_only=ON")
        graph=json.loads(Path(institutional).read_text(encoding="utf-8"))
        ids={n["id"] for n in graph["nodes"]}
        if len(ids)!=len(graph["nodes"]) or any(e["subject"] not in ids or e["object"] not in ids for e in graph["edges"]):
            raise ValueError("Invalid institutional graph")
        edges=[e for e in graph["edges"] if isinstance(e.get("year"),int) and 1941<=e["year"]<=1974]
        unknown=[e for e in graph["edges"] if not isinstance(e.get("year"),int)]
        return {
            "policy":"Separate source-local IDs; no cross-collection merges or additive unique-person counts",
            "historical":{"nodes":db.execute("SELECT COUNT(*) FROM node").fetchone()[0],
                "claims":db.execute("SELECT COUNT(*) FROM claim").fetchone()[0]},
            "institutional":{"nodes":len(graph["nodes"]),"edges_total":len(graph["edges"]),
                "dated_1941_1974":len(edges),"undated":len(unknown),"period_edges":edges},
            "authority":{"economic_or_administrative_candidates":db.execute("SELECT COUNT(*) FROM authority.candidates").fetchone()[0],
                "scope":"Occupation-based candidates, not verified historical officeholders"},
            "canonical":{"tables":db.execute("SELECT COUNT(*) FROM canonical.sqlite_master WHERE type='table'").fetchone()[0]},
        }

def fold(value):
    return "".join(c for c in unicodedata.normalize("NFD",str(value).casefold())
                   if not unicodedata.combining(c))

def search_collections(historical, term, institutional=GRAPH, ekt=EKT, limit=30):
    """Search labels separately; a matching name is not an identity link."""
    needle=fold(term).strip()
    if not needle or not 1<=limit<=100:
        raise ValueError("Nonempty query and limit 1–100 required")
    with closing(readonly(historical)) as db:
        db.create_function("fold",1,fold,deterministic=True)
        hist=[{"id":r[0],"label":r[1],"kind":r[2]} for r in db.execute(
            "SELECT id,label,kind FROM node WHERE instr(fold(label),?)>0 ORDER BY label,id LIMIT ?",(needle,limit))]
    graph=json.loads(Path(institutional).read_text(encoding="utf-8"))
    institutions=[n for n in graph["nodes"] if needle in fold(n["label"])][:limit]
    with closing(readonly(ekt)) as db:
        db.create_function("fold",1,fold,deterministic=True)
        authorities=[{"uri":r[0],"label":r[1]} for r in db.execute(
            "SELECT DISTINCT a.uri,a.value FROM assertions a JOIN candidates c ON c.uri=a.uri "
            "WHERE a.predicate LIKE '%#prefLabel' AND instr(fold(a.value),?)>0 ORDER BY a.value,a.uri LIMIT ?",
            (needle,limit))]
    return {"query":term,"policy":"Separate result groups; no inferred identity links",
            "historical":hist,"institutional":institutions,"authority_candidates":authorities}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=DEFAULT)
    parser.add_argument("--search",help="Search labels across separate collections")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"history.sqlite"
        export(args.source,path)
        result=search_collections(path,args.search) if args.search is not None else federate(path)
        print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
