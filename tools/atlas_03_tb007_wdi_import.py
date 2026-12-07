#!/usr/bin/env python3
"""Normalize licensed, populated WDI economic series from the exact published bulk archive."""
import argparse,hashlib,json,math,pathlib,re,subprocess
from collections import Counter,defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
ARCHIVE_SHA="dba33648d6f453a635b076a62b91db5939f5e640c8dcfeabd094219210533100"
SUBSET_SHA="d157c014e0d49f5172c7d88ac220b177691688e25d47a22e8ce26b4a4010a9e1"
RUN=47770649535
ARTIFACT=16037993694
CATALOG="https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators"
TERMS="https://www.worldbank.org/ext/en/legal/terms-conditions/datasets"
TOPICS={"Economic Policy & Debt":"economic_policy","Financial Sector":"financial_sector","Private Sector & Trade":"private_trade","Trade":"trade"}
YEARS=[str(x) for x in range(1960,2026)]
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,d):(ROOT/p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(folder):
    raw=(folder/"greece-wdi.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SUBSET_SHA:raise ValueError("subset hash mismatch")
    d=json.loads(raw);manifest=json.loads((folder/"manifest.json").read_text())
    assert d["archive_sha256"]==ARCHIVE_SHA==manifest["results"][0]["sha256"]
    assert d["country"]=="GRC" and len(d["rows"])==len(d["metadata"])==1498
    meta={x["Series Code"]:x for x in d["metadata"]};assert len(meta)==1498
    old={x["indicator"] for x in read("docs/wdi-data.json")["series"]}
    assert old=={"NE.GDI.TOTL.CD","NV.IND.MANF.ZS","FS.AST.PRVT.GD.ZS"}
    groups=defaultdict(list);exclusions=Counter();seen=set()
    for x in d["rows"]:
        k=x["Indicator Code"];assert x["Country Code"]=="GRC" and k not in seen;seen.add(k)
        m=meta[k];topic=m["Topic"].split(":")[0]
        if k in old:exclusions["existing_series"]+=1;continue
        if topic not in TOPICS:exclusions["outside_scope"]+=1;continue
        if m["License Type"]!="CC BY-4.0":exclusions["other_license"]+=1;continue
        if m["Periodicity"]!="Annual":exclusions["not_annual"]+=1;continue
        if not any(x[y] for y in YEARS):exclusions["entirely_blank"]+=1;continue
        assert m["Source"] and m["Series Code"]==k and m["Indicator Name"] and x["Indicator Name"]
        # Explicit source licensing and origin retained; no explanatory source prose copied.
        title=m["Indicator Name"];unit=m["Unit of measure"]
        rows=[]
        for y in YEARS:
            v=x[y]
            n=None if not v else float(v)
            if n is not None and not math.isfinite(n):raise ValueError((k,y))
            state="blank_cell" if n is None else "numeric_zero" if n==0 else "reported_value"
            rows.append({"period":y,"year":int(y),"value":n,"raw":v,"state":state})
        groups[TOPICS[topic]].append({"indicator":k,"title":title,"data_title":x["Indicator Name"],"title_discrepancy":title!=x["Indicator Name"],"unit":unit or "Not specified in unit field; see official indicator title","original_unit":unit,"frequency":"annual","topic":m["Topic"],"source":"https://data.worldbank.org/indicator/"+k+"?locations=GR","attribution":"World Bank, World Development Indicators, November 2026 bulk edition. Original source: "+m["Source"],"rights":"CC BY 4.0 per indicator metadata; World Bank dataset terms; no implied endorsement","license_type":m["License Type"],"terms":TERMS,"observations":rows})
    assert len(seen)==1498 and sum(exclusions.values())==1098
    allseries=[s for ss in groups.values() for s in ss]
    assert len(allseries)==400 and sum(x["value"] is not None for s in allseries for x in s["observations"])==15607
    assert sum(x["state"]=="numeric_zero" for s in allseries for x in s["observations"])==152
    parts=[]
    for group,ss in sorted(groups.items()):
        ss.sort(key=lambda x:x["indicator"])
        for i in range(0,len(ss),80):
            part=ss[i:i+80];cid=f"wdi_bulk_{group}_{i//80+1}";path=f"docs/atlas-03/{cid}.json"
            assert not (ROOT/path).exists()
            counts={"series":len(part),"rows":66*len(part),"non_null":sum(x["value"] is not None for s in part for x in s["observations"])}
            write(path,{"schema":1,"country":"GRC","retrieved":"2026-12-07","source_archive":d["source"],"archive_sha256":ARCHIVE_SHA,"subset_sha256":SUBSET_SHA,"acquisition":{"run":RUN,"artifact":ARTIFACT},"series":part,"counts":counts})
            parts.append({"id":cid,"path":path,**counts})
    assert len(parts)==7
    write("docs/atlas-03/wdi-bulk-manifest.json",{"schema":1,"source":CATALOG,"archive_sha256":ARCHIVE_SHA,"subset_sha256":SUBSET_SHA,"acquisition":{"run":RUN,"artifact":ARTIFACT},"collections":parts,"excluded":dict(exclusions),"excluded_existing":sorted(old),"counts":{"series":400,"rows":26400,"non_null":15607,"numeric_zero":152,"blank_cell":10793}})
    print(json.dumps({"parts":parts,"excluded":dict(exclusions)}))
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert re.fullmatch(r"[a-f0-9]{40}",ref) and git("rev-parse","HEAD")==ref
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip);m=read("docs/atlas-03/wdi-bulk-manifest.json")
    labels={"economic_policy":"Οικονομική πολιτική και χρέος","financial_sector":"Χρηματοπιστωτικός τομέας","private_trade":"Ιδιωτικός τομέας και εμπόριο","trade":"Διεθνές εμπόριο"}
    for x in m["collections"]:
        cid=x["id"];path=x["path"];d=read(path);blob=git("rev-parse",ref+":"+path)
        assert git("hash-object",path)==blob and cid not in {v["id"] for v in c["collections"]}
        group=cid.removeprefix("wdi_bulk_").rsplit("_",1)[0]
        label="WDI — "+labels[group]+" ("+cid.rsplit("_",1)[1]+")"
        rights="CC BY 4.0 per indicator metadata; World Bank terms"
        c["collections"].append({"id":cid,"label":label,"path":path.removeprefix("docs/"),"adapter":"external_economics","domain":"economic","commit":ref,"blob":blob,"rights":rights,"count":x["rows"],"unit":"observations","origin_path":path})
        s["entries"].extend({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":v["rights"],"terms":TERMS,"kind":"official_bulk_dataset"} for v in d["series"])
        s["counts"][cid]=len(d["series"])
        i["entries"].append({"id":cid.replace("_","-"),"title":label,"url":CATALOG,"domain":"economic","coverage":"1960–2025","scope":label,"status":"integrated","rights":rights,"collection":cid,"provenance":{"type":"official_bulk_dataset","batch":"ATLAS-MASTER-TB-007"},"retrieval":"Official November 2026 CSV archive; Greece only; populated annual series with per-series CC BY-4.0 licence","evidence":{"run":RUN,"artifact":ARTIFACT,"rows":x["rows"],"non_null":x["non_null"],"data_commit":ref}})
    old=next(x for x in i["entries"] if x["id"]=="wdi-external-acquisition")
    old["status"]="reference_only";old["retrieval"]="Prior API failure retained; alternative official WDI bulk release succeeded. See seven wdi-bulk entries."
    old.setdefault("evidence",{}).update({"bulk_run":RUN,"bulk_artifact":ARTIFACT,"bulk_series":400,"bulk_rows":26400,"bulk_non_null":15607,"archive_sha256":ARCHIVE_SHA})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
