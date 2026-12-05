"""Build licensed authority database and reproducible economic-person selection."""
import argparse,hashlib,json,re,sqlite3
from pathlib import Path
ROOT=Path("docs/ekt-persons-roles")
SOURCES={"searchculture-persons":"8297a550a324e0720f174c3b91eaba6b28b4b716","professions-occupations":"34a45f937c11460cc9618c5916c319711e5c7f66"}
PREFIX="http://semantics.gr/authorities/professions-occupations/"
ECON={PREFIX+x for x in ("1102998572","111744448","1218134270","1266745445","1599902904","1744186100","1821231066","100415196","1907114967","222451188","559198443")}
ADMIN={PREFIX+x for x in ("1011201198","503712870","583876207")}
def year(values):
    if len(values)!=1 or not re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?",values[0]):return None
    return int(values[0][:4])
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--catalog",type=Path,required=True);a=p.parse_args()
    if a.out.exists() or a.catalog.exists():raise ValueError("output exists")
    data={}
    for k,sha in SOURCES.items():
        raw=(ROOT/(k+".json")).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()==sha
        d=json.loads(raw);assert d["license"]=="CC BY 4.0" and d["count"]==len(d["records"])==len({r["uri"] for r in d["records"]})
        data[k]=d
    persons=data["searchculture-persons"]["records"];roles=data["professions-occupations"]["records"]
    rolemap={r["uri"]:r for r in roles};assert ECON|ADMIN<=rolemap.keys()
    def vals(r,suffix):return [v["value"] for v in r["assertions"] if v["predicate"].endswith(suffix)]
    def descendants(seeds):
        result=set(seeds)
        while True:
            new=result|{r["uri"] for r in roles if set(vals(r,"#broader"))&result}
            if new==result:return result
            result=new
    economic=descendants(ECON);admin=descendants(ADMIN)
    selected=[]
    for r in persons:
        occupations=set(vals(r,"/professionOrOccupation"));matches=occupations&(economic|admin)
        if not matches:continue
        b=year(vals(r,"/dateOfBirth"));e=year(vals(r,"/dateOfDeath"))
        scope="unknown"
        if b is not None and e is not None:
            scope="conflict" if b>e else ("life_overlap" if b<=1974 and e>=1821 else "outside")
        elif b is not None and b>1974 or e is not None and e<1821:scope="outside"
        selected.append({"uri":r["uri"],"labels":[v for v in r["assertions"] if v["predicate"].endswith("#prefLabel")],"birth":b,"death":e,"scope":scope,"economic_roles":sorted(matches&economic),"administrative_roles":sorted(matches&admin)})
    with sqlite3.connect(a.out) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("CREATE TABLE sources(collection TEXT PRIMARY KEY,payload TEXT NOT NULL); CREATE TABLE nodes(collection TEXT NOT NULL REFERENCES sources(collection),uri TEXT NOT NULL,PRIMARY KEY(collection,uri)); CREATE TABLE assertions(collection TEXT NOT NULL,uri TEXT NOT NULL,predicate TEXT NOT NULL,value TEXT NOT NULL,kind TEXT NOT NULL,lang TEXT NOT NULL,datatype TEXT NOT NULL,PRIMARY KEY(collection,uri,predicate,value,kind,lang,datatype),FOREIGN KEY(collection,uri) REFERENCES nodes(collection,uri)); CREATE INDEX assertions_value ON assertions(predicate,value); CREATE TABLE candidates(uri TEXT PRIMARY KEY,payload TEXT NOT NULL);")
        for k,d in data.items():
            db.execute("INSERT INTO sources VALUES(?,?)",(k,json.dumps({x:v for x,v in d.items() if x!="records"},ensure_ascii=False)))
            nodes=[(k,r["uri"]) for r in d["records"]]
            rows=[(k,r["uri"],v["predicate"],v["value"],v["kind"],v["lang"] or "",v["datatype"] or "") for r in d["records"] for v in r["assertions"]]
            db.executemany("INSERT INTO nodes VALUES(?,?)",nodes);db.executemany("INSERT INTO assertions VALUES(?,?,?,?,?,?,?)",rows)
            before=db.total_changes
            db.executemany("INSERT OR IGNORE INTO nodes VALUES(?,?)",nodes);db.executemany("INSERT OR IGNORE INTO assertions VALUES(?,?,?,?,?,?,?)",rows)
            assert before==db.total_changes
        db.executemany("INSERT INTO candidates VALUES(?,?)",[(r["uri"],json.dumps(r,ensure_ascii=False)) for r in selected])
        assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        counts=dict(db.execute("SELECT collection,count(*) FROM assertions GROUP BY collection"))
    catalog={"license":"CC BY 4.0","attribution":"National Documentation Centre (EKT), Semantics.gr","scope":"Derived candidate selection by explicit occupation URI and documented life overlap, not dates of occupational activity or ownership. Administrative categories separate.","economic_roles":sorted(economic),"administrative_roles":sorted(admin),"records":selected}
    a.catalog.write_text(json.dumps(catalog,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"persons":len(persons),"roles":len(roles),"assertions":counts,"candidates":len(selected),"life_overlap":sum(r["scope"]=="life_overlap" for r in selected),"replay_inserted":0,"sha256":hashlib.sha256(a.out.read_bytes()).hexdigest()}))
if __name__=="__main__":main()
