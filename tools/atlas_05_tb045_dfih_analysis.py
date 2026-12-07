#!/usr/bin/env python3
"""Audit published DFIH catalogue intervals; overlap is not actual co-tenure."""
import json,collections,itertools,datetime,hashlib,sys
from pathlib import Path
ROOT=Path("docs/atlas-05")
def load(p):return json.loads(p.read_bytes())
def day(s):return datetime.date.fromisoformat(s)
def union_days(ranges):
    merged=[]
    for a,b in sorted(ranges):
        if merged and a<=merged[-1][1]+datetime.timedelta(days=1):
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:merged.append((a,b))
    return sum((b-a).days+1 for a,b in merged)
def analyze():
    paths=[ROOT/("dfih_greek_dated_links"+s+".json") for s in ("","_002","_003","_004")]
    rows=[r for p in paths for r in load(p)["rows"]]
    cov=load(ROOT/"dfih_greek_dated_coverage.json")
    assert len(rows)==len({r["id"] for r in rows})==cov["intervals"]==1298
    byissuer=collections.defaultdict(list);byperson=collections.defaultdict(list)
    for r in rows:
        assert day(r["start"])<=day(r["end"])
        byissuer[r["issuer_id"]].append(r);byperson[r["person_id"]].append(r)
    assert len(byissuer)==426 and len(byperson)==231
    pairs=collections.defaultdict(list)
    for issuer,rr in byissuer.items():
        bypair=collections.defaultdict(list)
        for a,b in itertools.combinations(rr,2):
            if a["person_id"]==b["person_id"]:continue
            start=max(day(a["start"]),day(b["start"]));end=min(day(a["end"]),day(b["end"]))
            if start>end:continue
            p=tuple(sorted((a["person_id"],b["person_id"])))
            bypair[p].append((start,end,sorted([a["id"],b["id"]])))
        for p,intervals in bypair.items():
            pairs[p].append(dict(issuer_id=issuer,overlap_days_union=union_days([(a,b) for a,b,_ in intervals]),evidence=[dict(start=a.isoformat(),end=b.isoformat(),row_ids=ids) for a,b,ids in intervals]))
    # Source-labelled geographical qualifiers, not inferred domicile or nationality.
    city_terms=("Athènes","Paris","Bucarest","Madrid","Constantinople","Grèce")
    city_counts={c:sum(c.casefold() in r["role"].casefold() for r in rows) for c in city_terms}
    decades=[]
    for y in range(1880,2000,10):
        active=[r for r in rows if day(r["start"])<=datetime.date(y+9,12,31) and day(r["end"])>=datetime.date(y,1,1)]
        decades.append(dict(decade=y,intervals=len(active),persons=len({r["person_id"] for r in active}),issuers=len({r["issuer_id"] for r in active})))
    edges=[dict(person_ids=list(p),shared_issuers=len(v),issuer_overlaps=v) for p,v in sorted(pairs.items())]
    stats=dict(persons=231,issuers=426,intervals=1298,distinct_person_issuer_pairs=len({(r["person_id"],r["issuer_id"]) for r in rows}),issuer_with_multiple_persons=sum(len({r["person_id"] for r in rr})>1 for rr in byissuer.values()),person_pairs_with_overlapping_catalogue_intervals=len(edges),person_pair_issuer_overlaps=sum(len(e["issuer_overlaps"]) for e in edges),role_counts=dict(collections.Counter(r["role"] for r in rows)),literal_role_geography_counts=city_counts)
    return dict(schema=1,scope="Derived catalogue interval coincidences in selected 231-person registry; not verified concurrent board service, nationality, ownership or full DFIH universe. Counts across decades are nonadditive. Overlap days unioned per issuer/person pair only.",input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},stats=stats,decades=decades,overlap_edges=edges)
def selftest():
    assert union_days([(day("1900-01-01"),day("1900-01-04")),(day("1900-01-03"),day("1900-01-05"))])==5
    assert union_days([(day("1900-01-01"),day("1900-01-01")),(day("1900-01-03"),day("1900-01-03"))])==2
if __name__=="__main__":
    selftest();d=analyze();Path(sys.argv[1]).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("TB045_DFIH",json.dumps(d["stats"],ensure_ascii=False))
