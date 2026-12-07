#!/usr/bin/env python3
"""ILOSTAT numeric observations, exact original CSV + official SDMX +
independently archived labels. Only the census pilot is registered here.
Bulk shards remain staged, not searchable, pending separate publication QA."""
import argparse,collections,csv,gzip,hashlib,json,math,pathlib,subprocess
from decimal import Decimal
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="ilostat_census_1951_1971"
PATH="docs/atlas-04/"+CID+".json"
URL="https://rplumber.ilo.org/data/ref_area?format=.csv.gz&id=GRC_A"
TERMS="https://www.ilo.org/rights-and-permissions"
RIGHTS="ILO database CC BY 4.0, with third-party exceptions; ILO attribution, Atlas adaptation"
KEYS=("ref_area","source","indicator","sex","classif1","classif2","time")
FIELDS=("source","indicator","sex","classif1","classif2","time","obs_value","obs_status","note_classif","note_indicator","note_source")
ARTIFACTS={"raw":16038064705,"sdmx":16041258233,"archive_sources":16046048776,"archive_labels":16045008861}
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def key(r):return tuple(r[k] for k in KEYS)
def metadata(base):
    m=read(base/"sdmx/codelists.json");cov=read(base/"sdmx/coverage.json");u=read(base/"units/review.json")
    archive=read(base/"archive/review.json");manifest=read(base/"archive/MANIFEST.json")
    assert sha(base/"archive/MANIFEST.json")==archive["manifest_sha256"]=="8d6965191aea5b327470a1f0c8950b877274cc28fc5f3f061ddd4a44ee79cc9a"
    assert sha(base/"archive/source.csv")==archive["dictionary_sha256"]=="f0fe6308df810781ff4e71d27f90247f4cc879850d74b6343cb456a017dbf101"
    for name,entry in u["archived_files"].items():
        f=base/"units"/pathlib.Path(name).name
        assert sha(f)==entry["sha256"] and f.stat().st_size==entry["bytes"]
    assert u["archive_revision"]==archive["revision"]=="6f6d8ac78d395c1ac0043b288ceaf87745176732"
    labels={}
    for code,items in u["indicators"].items():
        a=[x["fields"]["indicator.label"] for x in items if x["file"]=="dic/indicator_en.csv"]
        annual=[x["fields"]["indicator.label"] for x in items if x["fields"].get("id")==code+"_A"]
        assert len(a)==len(annual)==1 and a==annual
        name,unit=a[0].rsplit(" (",1);assert name==m["CL_INDICATOR"][code]
        assert unit in ("thousands)","%)") and ((unit=="thousands)")==code.endswith("_NB"))
        labels[code]={"title":name,"unit":"thousands of persons" if unit=="thousands)" else "percent","archived_label":a[0]}
    assert len(labels)==42
    def map_labels(field):
        result={}
        for code,items in cov[field]["matches"].items():
            assert len(set(items.values()))==1,(field,code,items)
            result[code]=next(iter(items.values()))
        return result
    assert len(map_labels("sex"))==3 and len(map_labels("classif1"))==28 and len(map_labels("classif2"))==166
    notes={k:v[0]["note_source.label"] for k,v in u["notes"].items()};assert len(notes)==8
    sources={x["source"]:x["source.label"] for x in archive["matches"] if x["ref_area"]=="GRC"}
    assert sources=={k:v["label"] for k,v in u["source_mapping"].items()}
    assert sources["AA:1186"]=="PC - Population Census"
    return {"indicators":labels,"sex":map_labels("sex"),"age":map_labels("classif1"),"classif2":map_labels("classif2"),"status":{"U":m["CL_OBS_STATUS"]["U"],"B":m["CL_OBS_STATUS"]["B"]},"source":sources,"note_source":notes,"archive_revision":u["archive_revision"],"source_dictionary_sha256":archive["dictionary_sha256"],"archive_manifest_sha256":archive["manifest_sha256"],"unresolved_note_fields":["note_classif","note_indicator"],"metadata_scope":"Official SDMX labels and independent manifest-verified archive, not newly direct official certification"}
def normalize(base,stage):
    raw=base/"ilo/grc_annual.raw";sel=base/"ilo/ilo-selected.json"
    assert sha(raw)=="fa24811cf26f691d7b77c751364db56c3f63c19c4eebaad22a09cf6de58a9bc3"
    assert sha(sel)=="03ecf05ad251af35bc7da56e363b94be00b289457895faa1c55ff902a2515401"
    m=metadata(base);rows=read(sel)["rows"];assert len(rows)==343717
    expected={key(r):r for r in rows};assert len(expected)==len(rows)
    # Exact raw-record comparison, not merely a comparison to normalized values.
    seen=set()
    with gzip.open(raw,"rt",encoding="utf-8-sig",newline="") as stream:
        for r in csv.DictReader(stream):
            k=key(r)
            if k in expected:
                assert r==expected[k] and k not in seen;seen.add(k)
    assert len(seen)==len(rows)
    groups=collections.defaultdict(list);counts=collections.Counter();excluded=collections.Counter()
    census=collections.defaultdict(list)
    for r in rows:
        assert r["ref_area"]=="GRC" and r["source"] in m["source"] and r["indicator"] in m["indicators"]
        assert r["sex"] in m["sex"] and r["classif1"] in m["age"] and (not r["classif2"] or r["classif2"] in m["classif2"])
        assert not r["obs_status"] or r["obs_status"] in m["status"]
        assert all(n in m["note_source"] for n in r["note_source"].split("_") if n)
        counts[r["source"]]+=1
        try:v=Decimal(r["obs_value"])
        except Exception:v=None
        if v is None or not v.is_finite():excluded[r["source"]]+=1;continue
        assert v>=0 and (m["indicators"][r["indicator"]]["unit"]!="percent" or v<=100)
        groups[(r["source"],r["indicator"])].append([r[k] for k in FIELDS])
        if r["source"]=="AA:1186":census[tuple(r[k] for k in KEYS[:-1])].append(r)
    assert counts=={"AA:1186":480,"BA:317":331564,"BB:319":11673}
    assert sum(map(len,groups.values()))==328665 and sum(excluded.values())==15052
    manifest=[]
    for (source,indicator),rs in sorted(groups.items()):
        rs.sort(key=lambda r:(r[2],r[3],r[4],r[5]))
        for i in range(0,len(rs),6000):
            shard=rs[i:i+6000];name=source.replace(":","_")+"_"+indicator+"_"+str(i//6000+1).zfill(3)+".json"
            p=stage/name
            write(p,{"schema":1,"fields":FIELDS,"rows":shard,"country":"GRC","source":source,"indicator":indicator,"metadata_ref":"metadata.json"})
            manifest.append({"file":name,"source":source,"indicator":indicator,"rows":len(shard),"bytes":p.stat().st_size,"sha256":sha(p)})
    write(stage/"metadata.json",m)
    write(stage/"manifest.json",{"schema":1,"artifacts":ARTIFACTS,"source_sha256":sha(raw),"selected_sha256":sha(sel),"shards":manifest,"numeric_rows":328665,"non_numeric_by_source":dict(excluded),"max_rows":6000,"metadata_sha256":sha(stage/"metadata.json"),"policy":"Staging only; unresolved classif/indicator notes preserved raw; source statuses not promoted to documented measurements."})
    assert sum(x["rows"] for x in manifest)==328665
    series=[]
    for k,rs in sorted(census.items()):
        _,source,indicator,sex,age,cl2=k;assert not cl2
        info=m["indicators"][indicator];title=info["title"]+" — "+m["sex"][sex]+", "+m["age"][age]+" (Greece, population census)"
        obs=[]
        for r in sorted(rs,key=lambda r:r["time"]):
            assert not r["obs_status"] and r["note_source"]=="T2:239"
            notes="Minimum age 10; source status blank (not certified as reliable)"
            if r["note_classif"]:notes+="; unexpanded classification note "+r["note_classif"]
            obs.append({"year":int(r["time"]),"period":r["time"],"value":float(Decimal(r["obs_value"])),"raw":r["obs_value"],"state":"source_record","flag":notes,"attributes":r})
        series.append({"indicator":"ILO:"+":".join(k),"original_code":indicator,"title":title,"unit":info["unit"],"frequency":"census benchmark","source":URL,"attribution":"ILOSTAT (ILO), Greece Population Census; adapted by Atlas of Power","rights":RIGHTS,"terms":TERMS,"scope":"Previous ILO definition (ICLS13); overlapping age aggregates not additive; source labels via independently archived official-source dictionary.","dimensions":{"country":"GRC","source":source,"sex":sex,"age":age,"classif2":cl2},"observations":obs})
    assert sum(len(s["observations"]) for s in series)==480
    assert not (ROOT/PATH).exists()
    write(ROOT/PATH,{"schema":1,"acquisition":ARTIFACTS,"metadata":{k:m[k] for k in ("archive_revision","source_dictionary_sha256","archive_manifest_sha256","metadata_scope","unresolved_note_fields")},"series":series,"counts":{"rows":480,"series":len(series)},"rights_review":{"license":"CC BY 4.0","policy_url":TERMS,"scope":"Current ILO bulk database; historical reference dates are not publication dates. Original underlying third-party rights exceptions retained. No raw census microdata."}})
    print("TB017_STAGE",json.dumps({"rows":328665,"shards":len(manifest),"max_rows":max(x["rows"] for x in manifest),"max_bytes":max(x["bytes"] for x in manifest),"excluded":dict(excluded),"census_series":len(series)}))
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ILOSTAT — εργατικό δυναμικό, απογραφές 1951–1971","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":480,"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":URL,"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":"ilostat-census-1951-1971","title":"ILOSTAT — Greek Population Census labour force and participation","url":URL,"domain":"social","coverage":"1951, 1961, 1971","scope":"Historical census; 480 observations, overlapping ages and sex categories","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-017"},"retrieval":"Official raw bulk data and SDMX metadata; independently archived, manifest-verified source and unit labels; original record comparison","evidence":{**ARTIFACTS,"data_commit":ref,"rows":480}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");p.add_argument("--stage",type=pathlib.Path,default=pathlib.Path("/tmp/ilo-stage"));a=p.parse_args()
    if a.normalize:normalize(a.normalize,a.stage)
    else:register(a.register)
