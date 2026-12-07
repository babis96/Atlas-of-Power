#!/usr/bin/env python3
"""Three CC0 Clio series from publisher's public compact files, independently
reconciled to the retained Greece workbook. Original citations and exact
metadata versions are preserved; never claim identical Dataverse file bytes."""
import argparse,hashlib,json,math,pathlib,subprocess
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="clio_human_capital_pilot"
PATH="docs/atlas-04/"+CID+".json"
TERMS="https://creativecommons.org/publicdomain/zero/1.0/"
RIGHTS="CC0 1.0; original Clio series citations retained; no endorsement"
SPECS=[
 ("Height","Height","10622/IAEKLA","10.34894/CGMOIO","1.0","1.2","Baten, Joerg and Mathias Blum (2015)","cm (male-equivalent height)","birth decade","historical_reconstruction",8,"24f642f7909d19969c37c0ff90eca31328a8e71e4f36b665a7a5080010677505"),
 ("Book Titles per Capita","BookTitlesperCapita","10622/AOQMAZ","10.34894/H3ZKE8","1.0","1.0","Fink-Jensen, Jonathan (2015)","new book titles per million inhabitants","annual","historical_reconstruction",21,"54fc22ac8616776aa91cfd301ee92234ab6375de2c0fbda3eb6ae78d39ace7bf"),
 ("Average Years of Education","AverageYearsofEducation","10622/KCBMKI","10.34894/KV6ASD","1.1","1.1","van Leeuwen, Bas and Jieli van Leeuwen-Li (2015)","years (population aged 15+)","decadal benchmark","estimated_value",9,"5bf5e07353fd635b2729a258b94de469f9cb9ec85a6789ac786f74e49c046a50")]
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(base):
    assert not (ROOT/PATH).exists()
    country=read(base/"cells/cells.json");wide=country["Data Clio Infra Format"];long=country["Data Long Format"]
    meta=read(base/"rights/review.json")
    recon=read(base/"compact/reconciliation.json")
    ss=[]
    for name,slug,handle,doi,oldver,newver,author,unit,freq,state,count,sha in SPECS:
        rec=meta[name];assert rec["old_handle"]==handle and rec["rows"]==count
        assert len(rec["matches"])==1
        rights=rec["matches"][0]
        assert rights["doi"].casefold()==doi.casefold() and rights["version"]==newver
        assert any(x.get("rightsIdentifier")=="cc0-1.0" for x in rights["rightsList"])
        file=base/"compact"/(slug+".xlsx")
        assert hashlib.sha256(file.read_bytes()).hexdigest()==sha==recon[name]["sha256"]
        assert recon[name]["state"]=="reconciled"
        wb=load_workbook(file,read_only=True,data_only=True)
        for ws in wb:ws.reset_dimensions()
        rows=list(wb["Data Clio Infra Format"].values);header=rows[0]
        assert header[:2]==("ccode","country name")
        found=[(i,r) for i,r in enumerate(rows[1:],2) if r[0]==300 and r[1]=="Greece"]
        assert len(found)==1
        rownum,row=found[0]
        vals={int(y):(i+1,v) for i,(y,v) in enumerate(zip(header,row)) if i>=2 and y is not None and 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v)}
        assert len(vals)==count
        refrow=[r for r in wide[1:] if r[0]==300 and r[2]==name];assert len(refrow)==1
        agg={int(y):v for y,v in zip(wide[0][3:],refrow[0][3:]) if 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v)}
        agglong={int(r[-2]):r[-1] for r in long[1:] if r[0]==300 and r[2]==name and isinstance(r[-2],(int,float)) and 1821<=r[-2]<=1959 and isinstance(r[-1],(int,float))}
        assert vals.keys()==agg.keys()==agglong.keys()
        compactlong={}
        for rr in wb["Data Long Format"].values:
            if len(rr)>=4 and rr[0]==300 and rr[1]=="Greece" and isinstance(rr[2],(int,float)) and 1821<=rr[2]<=1959 and isinstance(rr[3],(int,float)):
                assert int(rr[2]) not in compactlong;compactlong[int(rr[2])]=rr[3]
        assert vals.keys()==compactlong.keys()
        assert all(math.isclose(v,agg[y],rel_tol=1e-6,abs_tol=1e-9) and math.isclose(v,agglong[y],rel_tol=1e-6,abs_tol=1e-9) and math.isclose(v,compactlong[y],rel_tol=1e-6,abs_tol=1e-9) for y,(col,v) in vals.items())
        cit=[r[1] for r in wb["Metadata"].values if len(r)>1 and r[0]=="Text Citation"];assert len(cit)==1 and handle in cit[0]
        source="https://clio-infra.eu/data/"+slug+"_Compact.xlsx"
        oldurl="https://datasets.iisg.amsterdam/dataset.xhtml?persistentId=hdl%3A"+handle.replace("/","%2F")+"&version="+oldver
        evidence={"old_handle":handle,"old_version":oldver,"old_license_record":oldurl,"new_doi":doi,"new_version":newver,"new_metadata_url":rec["metadata_url"],"new_metadata_sha256":rec["metadata_sha256"],"license":"CC0-1.0","indicator_metadata":"https://clio-infra.eu/Indicators/"+slug+".html","compact_sha256":sha,"original_citation":cit[0],"version_caveat":"Original IISH version license and migrated DOI metadata match title and creators. Compact source is publisher-linked; no claim that its file bytes equal Dataverse file."}
        obs=[]
        from openpyxl.utils import get_column_letter
        for y,(col,v) in sorted(vals.items()):
            obs.append({"year":y,"period":str(y),"value":v,"raw":str(v),"state":state,"source_cell":get_column_letter(col)+str(rownum),"attributes":{"country_code":300,"country":"Greece","territory":"modern 2012 boundaries as described by Clio country workbook","year_semantics":freq,"birth_decade_end":y+9 if name=="Height" else None,"aggregate_wide_value":agg[y],"aggregate_long_value":agglong[y],"compact_long_value":compactlong[y]}})
        title=name+" (birth decade)" if name=="Height" else name
        ss.append({"indicator":"CLIO:"+slug,"title":title,"unit":unit,"frequency":freq,"source":source,"source_sheet":"Data Clio Infra Format","attribution":author+"; Clio Infra, "+name+", "+handle+"; adapted by Atlas of Power","rights":RIGHTS,"terms":TERMS,"scope":"Modern 2012 country reference; historical reconstructions/estimates, not official contemporaneous census values. No extrapolation.","provenance":evidence,"observations":obs})
        wb.close()
    assert sum(len(s["observations"]) for s in ss)==38
    write(ROOT/PATH,{"schema":1,"acquisition":{"country_cells_artifact":16041669909,"metadata_artifact":16044165767,"compact_artifact":16044041819,"compact_run":47784367838},"series":ss,"counts":{"rows":38,"series":3},"policy":"Use exact public compact workbook cells, retain old/new citations and estimates; prior compact QA filename failure corrected via exact hashes and separate reconciliation. No version identity claim."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"Clio Infra — ιστορικό ύψος, βιβλία και εκπαίδευση","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":38,"unit":"numeric observations","origin_path":PATH})
    for v in d["series"]:
        s["entries"].append({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"historical_research_dataset"})
        i["entries"].append({"id":("clio-"+v["indicator"].split(":")[1]).lower(),"title":"Clio Infra — "+v["title"],"url":v["source"],"domain":"social","coverage":"1821–1959 selected source observations","scope":v["scope"],"status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"historical_research_dataset","batch":"ATLAS-MASTER-TB-013"},"retrieval":"Publisher compact workbook exact cells, dual-format comparison and archived IISH CC0 plus current DOI metadata","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(v["observations"]),"doi":v["provenance"]["new_doi"]}})
    s["counts"][CID]=3
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
