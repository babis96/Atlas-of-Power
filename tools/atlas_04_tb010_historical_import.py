#!/usr/bin/env python3
"""Normalize two pinned CC BY historical reconstruction workbooks, without conflating boundaries."""
import argparse, hashlib, json, math, pathlib, re, subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
RUN=47778534925
ARTIFACT=16041311565
SPECS={
 "population":("10.21950/2A6DQS","8c8e579ec69d557611a39b87db79663ad4b13ca985246371f0bad57e1bc719da",11909),
 "trade":("10.21950/GLPN1F","abac4d36216a199524249790829aee71ad609bb8d795aa4fa61a97ba90de2391",1867)}
TERMS="https://creativecommons.org/licenses/by/4.0/"
RIGHTS="CC BY 4.0; Federico and Tena-Junguito; adapted historical series, not an official Atlas census"
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def source(base,key):
    doi,h,fid=SPECS[key]
    p=base/(key+".xlsx")
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
    manifest=read(base/"manifest.json")[key]
    assert manifest["doi"]==doi and manifest["sha256"]==h and manifest["file_id"]==fid
    assert manifest["license"]["rightsIdentifier"]=="CC-BY-4.0"
    return read(base/(key+"-cells.json")),manifest
def series(key,code,title,unit,sheet,scope,rows):
    doi,h,fid=SPECS[key]
    assert rows and len({r["year"] for r in rows})==len(rows)
    return {"indicator":code,"title":title,"unit":unit,"frequency":"annual","source_sheet":sheet,
      "source":"https://doi.org/"+doi,"attribution":f"Giovanni Federico; Antonio Tena-Junguito, Federico-Tena World {key.title()} Historical Database: Greece, version 1.0, doi:{doi}; adapted by Atlas of Power",
      "rights":RIGHTS,"terms":TERMS,"scope":scope,"archive_sha256":h,"source_file_id":fid,
      "observations":sorted(rows,key=lambda x:x["year"])}
def extract(rows,col,minyear,maxyear):
    result=[]
    for row in rows:
        yrs=[(k,v) for k,v in row.items() if re.fullmatch(r"A[0-9]+",k) and v["type"]=="n"]
        if not yrs:continue
        assert len(yrs)==1
        yearcell,y=yrs[0]
        try:year=int(y["value"])
        except ValueError:continue
        if not minyear<=year<=maxyear:continue
        cell=col+yearcell[1:];v=row.get(cell)
        if not v or v["type"]!="n":continue
        value=float(v["value"]);assert math.isfinite(value) and value>=0
        result.append({"period":str(year),"year":year,"value":value,"raw":v["value"],"state":"historical_reconstruction","source_cell":cell,"attributes":{"year_cell":yearcell,"value_formula_cached":v["formula"],"year_formula_cached":y["formula"]}})
    return result
def normalize(base):
    parts=[]
    s,m=source(base,"population");assert [x["sheet"] for x in s]==["Greece","Sources"]
    data=s[0]["rows"];assert data[0]["B1"]["value"]=="Population (000)"
    assert any("From 1833 onwards" in c["value"] for row in s[1]["rows"] for c in row.values())
    rows=extract(data,"B",1830,1938)
    parts.append(("federico_tena_population","Federico–Tena — ιστορικός πληθυσμός Ελλάδας",[series("population","FTWPHD:GRC:POP","Greece historical population","thousand persons","Greece","Authors' reconstruction, including extrapolation for early years and official series from 1833; changing historical territory; not harmonized to present-day borders.",rows)]))
    s,m=source(base,"trade");assert [x["sheet"] for x in s]==["Current prices","Constant prices"]
    allseries=[]
    for ss in s:
        rows=ss["rows"];sheet=ss["sheet"];head={k:v["value"].strip() for row in rows[:4] for k,v in row.items()}
        assert head["B2"]=="Current boundaries" and head["E2"]=="1913 boundaries"
        assert head["B4"]==head["E4"]=="Imports" and head["C4"]==head["F4"]=="Exports"
        expected="(millions $)" if sheet=="Current prices" else "(millions 1913 $)"
        assert head["B3"]==head["E3"]==expected
        unit="million US dollars" if sheet=="Current prices" else "million 1913 US dollars"
        price="current" if sheet=="Current prices" else "constant_1913"
        for col,bound,flow in [("B","Current boundaries","Imports"),("C","Current boundaries","Exports"),("E","1913 boundaries","Imports"),("F","1913 boundaries","Exports")]:
            code="FTWTHD:GRC:"+price+":"+("current_boundaries" if bound=="Current boundaries" else "1913_boundaries")+":"+flow.lower()
            allseries.append(series("trade",code,f"Greece {flow.lower()} — {bound}, {sheet.lower()}",unit,sheet,"Authors' historical trade reconstruction; retain workbook boundary label exactly; do not aggregate alternative territorial or price bases.",extract(rows,col,1849,1938)))
    parts.append(("federico_tena_trade","Federico–Tena — ιστορικό εξωτερικό εμπόριο Ελλάδας",allseries))
    manifest=[]
    for cid,label,ss in parts:
        path="docs/atlas-04/"+cid+".json";p=ROOT/path;assert not p.exists()
        counts={"series":len(ss),"rows":sum(len(x["observations"]) for x in ss)}
        write(p,{"schema":1,"acquisition":{"run":RUN,"artifact":ARTIFACT},"series":ss,"counts":counts})
        manifest.append({"id":cid,"path":path,"label":label,**counts})
    write(ROOT/"docs/atlas-04/tb010-historical-manifest.json",{"schema":1,"collections":manifest,"counts":{"rows":sum(x["rows"] for x in manifest),"series":sum(x["series"] for x in manifest)},"policy":"One observation per exact numeric workbook cell; no empty cells or estimates of missing observations; all rows tagged historical_reconstruction; original units, boundary labels and price basis retained."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    m=read(ROOT/"docs/atlas-04/tb010-historical-manifest.json")
    for p in m["collections"]:
        cid=p["id"];path=p["path"];d=read(ROOT/path);blob=git("rev-parse",ref+":"+path)
        assert git("hash-object",path)==blob and cid not in {x["id"] for x in c["collections"]}
        ss=d["series"]
        c["collections"].append({"id":cid,"label":p["label"],"path":path.removeprefix("docs/"),"adapter":"external_economics","domain":"social" if cid.endswith("population") else "economics","commit":ref,"blob":blob,"rights":RIGHTS,"count":p["rows"],"unit":"numeric observations","origin_path":path})
        s["entries"].extend({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"historical_research_dataset"} for v in ss)
        s["counts"][cid]=len(ss)
        i["entries"].append({"id":cid.replace("_","-"),"title":p["label"],"url":ss[0]["source"],"domain":"social" if cid.endswith("population") else "economics","coverage":"1830–1938" if cid.endswith("population") else "1849–1938","scope":p["label"],"status":"integrated","rights":RIGHTS,"collection":cid,"provenance":{"type":"historical_research_dataset","batch":"ATLAS-MASTER-TB-010"},"retrieval":"Exact CC BY workbook with source checksum, raw cells and original scope","evidence":{**d["acquisition"],"data_commit":ref,"rows":p["rows"]}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
