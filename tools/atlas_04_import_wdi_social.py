#!/usr/bin/env python3
"""Atlas 0.4: import populated licensed WDI social series, retain blanks outside search."""
import argparse,hashlib,json,math,pathlib,re,subprocess
from collections import Counter,defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
SHA="d157c014e0d49f5172c7d88ac220b177691688e25d47a22e8ce26b4a4010a9e1"
ARCHIVE="dba33648d6f453a635b076a62b91db5939f5e640c8dcfeabd094219210533100"
RUN=47770649535
ART=16037993694
TERMS="https://www.worldbank.org/ext/en/legal/terms-conditions/datasets"
CAT="https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators"
TOPICS={"Health":("health","Υγεία και δημογραφία"),"Environment":("environment","Περιβάλλον και παραγωγή"),"Education":("education","Εκπαίδευση"),"Social Protection & Labor":("labour","Εργασία και κοινωνική προστασία"),"Public Sector":("public_sector","Δημόσιος τομέας"),"Infrastructure":("infrastructure","Υποδομές"),"Poverty":("poverty","Φτώχεια"),"Policy & institutions":("institutions","Πολιτική και θεσμοί"),"Gender":("gender","Φύλο")}
YEARS=[str(y) for y in range(1960,2026)]
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,d):
    q=ROOT/p;q.parent.mkdir(parents=True,exist_ok=True)
    q.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def prior():
    reg=read("docs/atlas-02/collections.json")
    ids=set()
    for c in reg["collections"]:
        if c["id"]=="wdi" or c["id"].startswith("wdi_bulk_"):
            for s in read("docs/"+c["path"])["series"]:
                assert s["indicator"] not in ids
                ids.add(s["indicator"])
    assert len(ids)==403
    return ids
def source(folder):
    raw=(folder/"greece-wdi.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SHA
    d=json.loads(raw)
    assert d["archive_sha256"]==ARCHIVE and d["country"]=="GRC"
    assert len(d["rows"])==len(d["metadata"])==1498
    return d
def normalize(folder):
    d=source(folder);m={x["Series Code"]:x for x in d["metadata"]};assert len(m)==1498
    old=prior();groups=defaultdict(list);ex=Counter();seen=set()
    for x in d["rows"]:
        k=x["Indicator Code"];assert k not in seen and x["Country Code"]=="GRC";seen.add(k)
        a=m[k];topic=a["Topic"].split(":")[0]
        if k in old:ex["existing"]+=1;continue
        if topic not in TOPICS:ex["outside_scope"]+=1;continue
        if a["License Type"]!="CC BY-4.0":ex["license"]+=1;continue
        if a["Periodicity"]!="Annual":ex["frequency"]+=1;continue
        if not any(x[y] for y in YEARS):ex["all_blank"]+=1;continue
        assert a["Source"] and a["Indicator Name"] and x["Indicator Name"]
        obs=[];missing=[]
        for y in YEARS:
            v=x[y]
            if not v:missing.append(int(y));continue
            n=float(v);assert math.isfinite(n)
            obs.append({"period":y,"year":int(y),"value":n,"raw":v,"state":"numeric_zero" if n==0 else "reported_value"})
        unit=a["Unit of measure"]
        groups[topic].append({"indicator":k,"title":a["Indicator Name"],"data_title":x["Indicator Name"],"title_discrepancy":a["Indicator Name"]!=x["Indicator Name"],"unit":unit or "Not specified in unit field; see official indicator title","original_unit":unit,"frequency":"annual","topic":a["Topic"],"source":"https://data.worldbank.org/indicator/"+k+"?locations=GR","attribution":"World Bank, World Development Indicators, November 2026 bulk edition. Original source: "+a["Source"],"rights":"CC BY 4.0 per indicator metadata; World Bank dataset terms; no implied endorsement","license_type":a["License Type"],"terms":TERMS,"observations":obs,"blank_years":missing})
    parts=[]
    for topic,ss in sorted(groups.items()):
        group,label=TOPICS[topic];ss.sort(key=lambda s:s["indicator"])
        for j in range(0,len(ss),60):
            part=ss[j:j+60];cid=f"wdi_social_{group}_{j//60+1}";p=f"docs/atlas-04/{cid}.json"
            assert not (ROOT/p).exists()
            counts={"series":len(part),"rows":sum(len(s["observations"]) for s in part),"blank_years":sum(len(s["blank_years"]) for s in part),"zeros":sum(x["value"]==0 for s in part for x in s["observations"])}
            write(p,{"schema":1,"country":"GRC","source_archive":d["source"],"archive_sha256":ARCHIVE,"subset_sha256":SHA,"acquisition":{"run":RUN,"artifact":ART},"series":part,"counts":counts})
            parts.append({"id":cid,"path":p,"label":"WDI — "+label+" ("+str(j//60+1)+")",**counts})
    totals={k:sum(x[k] for x in parts) for k in ("series","rows","blank_years","zeros")}
    assert totals=={"series":716,"rows":25469,"blank_years":21787,"zeros":171}
    assert sum(ex.values())==782
    write("docs/atlas-04/wdi-social-manifest.json",{"schema":1,"source":CAT,"acquisition":{"run":RUN,"artifact":ART},"subset_sha256":SHA,"archive_sha256":ARCHIVE,"counts":totals,"collections":parts,"excluded":dict(ex),"policy":"Only numeric observations searchable. Blank years retained separately; not zero, not interpolated."})
    print(json.dumps({"totals":totals,"collections":len(parts),"excluded":dict(ex)}))
def audit(folder):
    d=source(folder);data={x["Indicator Code"]:x for x in d["rows"]};meta={x["Series Code"]:x for x in d["metadata"]};old=prior()
    m=read("docs/atlas-04/wdi-social-manifest.json");seen=set();c=Counter()
    for part in m["collections"]:
        ss=read(part["path"])["series"]
        for s in ss:
            k=s["indicator"];assert k not in seen and k not in old;seen.add(k)
            a=meta[k];x=data[k]
            assert a["License Type"]==s["license_type"]=="CC BY-4.0" and a["Periodicity"]=="Annual"
            assert s["original_unit"]==a["Unit of measure"] and a["Source"] in s["attribution"]
            assert s["title"]==a["Indicator Name"] and s["data_title"]==x["Indicator Name"]
            assert s["blank_years"]==[int(y) for y in YEARS if not x[y]]
            assert {o["year"] for o in s["observations"]}=={int(y) for y in YEARS if x[y]}
            for o in s["observations"]:
                v=x[o["period"]];assert o["raw"]==v and o["value"]==float(v)
                assert o["state"]==("numeric_zero" if float(v)==0 else "reported_value")
                c["rows"]+=1;c["zeros"]+=o["value"]==0
            c["blank_years"]+=len(s["blank_years"])
    eligible={k for k,a in meta.items() if k not in old and a["Topic"].split(":")[0] in TOPICS and a["License Type"]=="CC BY-4.0" and a["Periodicity"]=="Annual" and any(data[k][y] for y in YEARS)}
    assert seen==eligible and len(seen)==716
    assert c=={"rows":25469,"zeros":171,"blank_years":21787}
    print("Independent source reconciliation PASS",dict(c))
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert re.fullmatch(r"[a-f0-9]{40}",ref) and git("rev-parse","HEAD")==ref
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip);m=read("docs/atlas-04/wdi-social-manifest.json");c["version"]="0.4-dev"
    for p in m["collections"]:
        cid=p["id"];path=p["path"];d=read(path);blob=git("rev-parse",ref+":"+path);assert git("hash-object",path)==blob
        assert cid not in {x["id"] for x in c["collections"]}
        rights="CC BY 4.0 per indicator metadata; World Bank terms"
        c["collections"].append({"id":cid,"label":p["label"],"path":path.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":rights,"count":p["rows"],"unit":"numeric observations","origin_path":path})
        s["entries"].extend({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":v["rights"],"terms":TERMS,"kind":"official_bulk_dataset"} for v in d["series"])
        s["counts"][cid]=len(d["series"])
        i["entries"].append({"id":cid.replace("_","-"),"title":p["label"],"url":CAT,"domain":"social","coverage":"1960–2025","scope":p["label"],"status":"integrated","rights":rights,"collection":cid,"provenance":{"type":"official_bulk_dataset","batch":"ATLAS-MASTER-TB-008"},"retrieval":"Numeric observations from exact WDI bulk; blank years retained separately","evidence":{"run":RUN,"artifact":ART,"rows":p["rows"],"blank_years":p["blank_years"],"data_commit":ref}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--audit",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    elif a.audit:audit(a.audit)
    else:register(a.register)
