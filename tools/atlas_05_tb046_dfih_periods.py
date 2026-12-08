#!/usr/bin/env python3
"""Period-clipped DFIH catalogue graph; concentration of recorded incidences, not capital."""
import json,collections,itertools,datetime,hashlib,sys
from pathlib import Path
A=Path("docs/atlas-05")
def day(s):return datetime.date.fromisoformat(s)
def load(p):return json.loads(p.read_bytes())
def analyze():
    paths=[A/("dfih_greek_dated_links"+s+".json") for s in ("","_002","_003","_004")]
    rows=[r for p in paths for r in load(p)["rows"]]
    old=load(A/"dfih_greek_catalogue_overlap_analysis.json")
    assert len(rows)==len({r["id"] for r in rows})==1298
    periods=[]
    for y,z in [(1880,1899),(1900,1913),(1914,1918),(1919,1929),(1930,1939),(1940,1949),(1950,1969),(1970,1998)]:
        lo,hi=day(f"{y}-01-01"),day(f"{z}-12-31")
        rr=[r for r in rows if day(r["start"])<=hi and day(r["end"])>=lo]
        person={r["person_id"] for r in rr};iss=collections.defaultdict(list)
        for r in rr:iss[r["issuer_id"]].append(r)
        adj={p:set() for p in person};edges=set();pair_issuer=set()
        for i,rs in iss.items():
            for a,b in itertools.combinations(rs,2):
                x,t=sorted((a["person_id"],b["person_id"]))
                if x==t:continue
                if max(lo,day(a["start"]),day(b["start"]))<=min(hi,day(a["end"]),day(b["end"])):
                    edges.add((x,t));pair_issuer.add((x,t,i));adj[x].add(t);adj[t].add(x)
        unseen=set(person);components=[]
        while unseen:
            stack=[min(unseen)];unseen.remove(stack[0]);c=[]
            while stack:
                x=stack.pop();c.append(x)
                for q in sorted(adj[x]&unseen):unseen.remove(q);stack.append(q)
            components.append(sorted(c))
        inc=collections.Counter(i for i,p in {(r["issuer_id"],r["person_id"]) for r in rr})
        total=sum(inc.values())
        assert sum(map(len,components))==len(person)
        periods.append(dict(start=y,end=z,intervals=len(rr),persons=len(person),issuers=len(iss),person_issuer_incidence=total,overlap_edges=len(edges),pair_issuer_overlaps=len(pair_issuer),components=len(components),isolates=sum(len(c)==1 for c in components),largest_component=max(map(len,components),default=0),component_members=sorted(components,key=lambda c:(-len(c),c)),hhi_issuer_incidence=sum((n/total)**2 for n in inc.values()) if total else None,top5_issuer_incidence_share=sum(sorted(inc.values(),reverse=True)[:5])/total if total else None))
    # Literal place-specific roles only, with source row IDs. No nationality inference.
    terms=("Athènes","Paris","Bucarest","Madrid","Constantinople","Grèce")
    loc={t:[dict(row_id=r["id"],role=r["role"],person_id=r["person_id"],issuer_id=r["issuer_id"],source=r["source"]) for r in rows if t.casefold() in r["role"].casefold()] for t in terms}
    return dict(schema=1,scope="Period clipped catalogue interval overlaps; components are person projections; HHI of distinct person-issuer incidences, not market concentration; place labels literal, not verified cross-border flows. Period counts nonadditive.",input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},periods=periods,role_place_evidence=loc,prior_overlap_pairs=old["stats"]["person_pairs_with_overlapping_catalogue_intervals"])
if __name__=="__main__":
    d=analyze();Path(sys.argv[1]).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("TB046_PERIODS",json.dumps([{k:v for k,v in x.items() if k!="component_members"} for x in d["periods"]]))
