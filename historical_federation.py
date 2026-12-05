"""Read-only federation across historical and institutional collections.
Never join identities by names; the collection namespace is part of every ID.
"""
import argparse
import json
import sqlite3
import tempfile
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

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=DEFAULT)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"history.sqlite"
        export(args.source,path)
        print(json.dumps(federate(path),ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
