#!/usr/bin/env python3
"""Verify immutable TB017 artifacts, embed bounded metadata, then register pinned data."""
import collections,csv,gzip,hashlib,json,pathlib,subprocess,sys
from decimal import Decimal
P=pathlib.Path
D=P("docs/atlas-04")
R=P("docs/atlas-02")
CID="ilostat_census_1951_1971"
TARGET=D/"ilostat-bulk"
URL="https://rplumber.ilo.org/data/ref_area?format=.csv.gz&id=GRC_A"
TERMS="https://www.ilo.org/rights-and-permissions"
RIGHTS="ILO database CC BY 4.0, with third-party exceptions; ILO attribution, Atlas adaptation"
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def prepare():
    base=P("/tmp/ilo-stage"); notes=P("/tmp/ilo-notes"); raw=P("/tmp/ilo-raw/grc_annual.raw")
    man=read(base/"manifest.json");m=read(base/"metadata.json");n=read(notes/"review.json")
    assert sha(raw)==man["source_sha256"]=="fa24811cf26f691d7b77c751364db56c3f63c19c4eebaad22a09cf6de58a9bc3"
    assert sha(base/"metadata.json")==man["metadata_sha256"]
    assert n["archive_revision"]==m["archive_revision"]=="6f6d8ac78d395c1ac0043b288ceaf87745176732"
    assert all(not x for x in n["unresolved"].values())
    for name,e in n["files"].items():
        p=notes/P(name).name
        assert sha(p)==e["sha256"] and p.stat().st_size==e["bytes"]
        field=P(name).name.removesuffix("_en.csv")
        with p.open(encoding="utf-8-sig",newline="") as f:
            found={r[field]:r[field+".label"] for r in csv.DictReader(f) if r[field] in n["resolved"][field]}
        assert found==n["resolved"][field]
    for f in ("note_classif","note_indicator"):m[f]=n["resolved"][f]
    assert set(m["note_classif"])=={"C6:1502","C6:1633","C6:2325","C7:2842","C7:2844","C6:1058","C14:6260"}
    assert set(m["note_indicator"])=={"I11:264"}
    m["unresolved_note_fields"]=[]
    m["note_provenance"]={"artifact":16047776777,"archive_revision":n["archive_revision"],"files":n["files"],"scope":"Independent archived official-source dictionary"}
    assert not TARGET.exists()
    expected={};flags=collections.Counter();sources=collections.Counter();output=[]
    for s in man["shards"]:
        p=base/s["file"];assert sha(p)==s["sha256"] and p.stat().st_size==s["bytes"]
        d=read(p);assert len(d["rows"])==s["rows"]<=6000
        for row in d["rows"]:
            assert len(row)==11 and all(isinstance(v,str) for v in row)
            assert row[:2]==[s["source"],s["indicator"]]
            k=tuple(row[:6]);assert k not in expected
            expected[k]=tuple(row[6:])
            assert Decimal(row[6]).is_finite()
            for field,pos in (("note_classif",8),("note_indicator",9),("note_source",10)):
                assert all(x in m[field] for x in row[pos].split("_") if x)
            if row[0]!="AA:1186":
                flags[row[7] or "blank"]+=1;sources[row[0]]+=1
        if s["source"]=="AA:1186":continue
        subset={k:m[k] for k in ("archive_revision","metadata_scope","note_provenance","status","unresolved_note_fields")}
        for field,pos in (("source",0),("indicators",1),("sex",2),("age",3),("classif2",4),("note_classif",8),("note_indicator",9),("note_source",10)):
            codes={x for row in d["rows"] for x in (row[pos].split("_") if pos>=8 else [row[pos]]) if x}
            subset[field]={x:m[field][x] for x in sorted(codes)}
        d.pop("metadata_ref",None);d["metadata"]=subset
        out=TARGET/s["file"];write(out,d)
        output.append({**s,"original_sha256":s["sha256"],"sha256":sha(out),"bytes":out.stat().st_size,"id":"ilostat_bulk_"+out.stem.lower(),"path":str(out)})
    assert len(expected)==328665 and len(output)==74
    assert flags=={"U":13850,"B":2591,"blank":311744}
    assert sources=={"BA:317":317557,"BB:319":10628}
    pilot=read(D/(CID+".json"));seen=set()
    for series in pilot["series"]:
        for obs in series["observations"]:
            a=obs["attributes"];k=tuple(a[t] for t in ("source","indicator","sex","classif1","classif2","time"))
            assert k not in seen and k[0]=="AA:1186" and expected[k][0]==obs["raw"] and Decimal(str(obs["value"]))==Decimal(obs["raw"])
            seen.add(k)
            for field in ("note_classif","note_indicator"):
                for code in a[field].split("_"):
                    if code:obs["flag"]+="; "+code+" "+m[field][code]
    assert seen=={k for k in expected if k[0]=="AA:1186"} and len(seen)==480
    pilot["metadata"]["unresolved_note_fields"]=[]
    pilot["metadata"]["note_provenance"]=m["note_provenance"]
    pilot["metadata"]["note_classif"]=m["note_classif"];pilot["metadata"]["note_indicator"]=m["note_indicator"]
    write(D/(CID+".json"),pilot)
    with gzip.open(raw,"rt",encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            k=tuple(row[t] for t in ("source","indicator","sex","classif1","classif2","time"))
            if k in expected:
                assert row["ref_area"]=="GRC" and expected.pop(k)==tuple(row[t] for t in ("obs_value","obs_status","note_classif","note_indicator","note_source"))
    assert not expected
    write(D/"ilostat-bulk-manifest.json",{"schema":1,"artifacts":{"raw":16038064705,"shards":16044959678,"notes":16047776777},"raw_sha256":sha(raw),"staged_manifest_sha256":sha(base/"manifest.json"),"rows":328185,"flags":flags,"sources":sources,"collections":output,"excluded_non_numeric":man["non_numeric_by_source"],"note_provenance":m["note_provenance"],"rights":RIGHTS,"terms":TERMS})
    print("TB018 RAW QA PASS",sum(sources.values()),flags,len(output))
def register():
    ref=git("rev-parse","HEAD");m=read(D/"ilostat-bulk-manifest.json")
    cp=R/"collections.json";sp=R/"sources.json";ip=R/"research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert sum(x["count"] for x in c["collections"])==165383 and len(c["collections"])==103
    old=next(x for x in c["collections"] if x["id"]==CID)
    old.update(commit=ref,blob=git("rev-parse",ref+":"+old["origin_path"]))
    existing={x["id"] for x in c["collections"]}
    for x in m["collections"]:
        cid=x["id"];p=x["path"];assert cid not in existing and sha(P(p))==x["sha256"]
        c["collections"].append({"id":cid,"label":"ILOSTAT — "+x["source"]+" / "+x["indicator"]+" / "+P(p).stem[-3:],"path":p.removeprefix("docs/"),"adapter":"ilostat_compact","domain":"social","commit":ref,"blob":git("rev-parse",ref+":"+p),"rights":RIGHTS,"count":x["rows"],"unit":"numeric observations","origin_path":p})
        s["entries"].append({"id":cid+":"+x["indicator"],"collection":cid,"url":URL,"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"})
        s["counts"][cid]=1
    for code in ("BA:317","BB:319"):
        cs=[x for x in m["collections"] if x["source"]==code]
        i["entries"].append({"id":"ilostat-bulk-"+code.lower().replace(":","-"),"title":"ILOSTAT Greece "+code,"url":URL,"domain":"social","coverage":"Annual observations; see source years","scope":"Disaggregated observations, source flags and classification notes retained; overlapping groups not additive","status":"integrated","rights":RIGHTS,"collection":cs[0]["id"],"collections":[x["id"] for x in cs],"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-018"},"retrieval":"Exact original CSV comparison and independently archived metadata","evidence":{"rows":m["sources"][code],"data_commit":ref,"artifacts":m["artifacts"]}})
    assert sum(x["count"] for x in c["collections"])==493568 and len(c["collections"])==177
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    write(cp,c);write(sp,s);write(ip,i)
    print("TB018 REGISTRY QA PASS",len(c["collections"]),len(s["entries"]),len(i["entries"]))
if __name__=="__main__":
    assert sys.argv[1] in ("prepare","register")
    (prepare if sys.argv[1]=="prepare" else register)()
