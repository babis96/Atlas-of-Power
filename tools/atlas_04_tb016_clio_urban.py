#!/usr/bin/env python3
"""Urbanization ratio; exact original V1 and migrated V1 CC0 evidence."""
import argparse,hashlib,json,math,pathlib,subprocess
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
ROOT=pathlib.Path(__file__).resolve().parents[1]
TERMS="https://creativecommons.org/publicdomain/zero/1.0/"
RIGHTS="CC0 1.0; original authors and publisher cited"
SPECS={
 "LZ0Y36":("social","Urbanization Ratio","share of population (0–1)",3,"https://datasets.iisg.amsterdam/dataset.xhtml%3Bjsessionid%3D628012136ca8b69429973c750c77?fileAccess=Public&fileSortField=name&fileSortOrder=desc&fileTag=&persistentId=hdl%3A10622%2FLZ0Y36&q=&version=")
}
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def normalize(base):
    report=read(base/"bulk/report.json")
    country=read(base/"cells/cells.json");wide=country["Data Clio Infra Format"];long=country["Data Long Format"]
    groups={}
    for key,(domain,title,unit,count,oldurl) in SPECS.items():
        rec=report[key];assert rec["state"]=="candidate_reconciled" and rec["expected_rows"]==count
        assert rec["handle"]=="10622/"+key and len(rec["matches"])==1
        meta=rec["matches"][0];assert meta["version"]=="1.0" and any(x.get("rightsIdentifier")=="cc0-1.0" for x in meta["rightsList"])
        assert digest(base/"bulk"/(key+"-datacite.json"))==rec["metadata_sha256"]
        assert digest(base/"bulk"/(key+"-page.html"))==rec["page_sha256"]
        file=base/"bulk"/(key+".xlsx");assert digest(file)==rec["compact_sha256"]
        wb=load_workbook(file,read_only=True,data_only=True)
        for ws in wb:ws.reset_dimensions()
        rows=list(wb["Data Clio Infra Format"].values);header=rows[0]
        found=[(i,r) for i,r in enumerate(rows[1:],2) if r[0]==300 and r[1]=="Greece"];assert len(found)==1
        rownum,row=found[0]
        vals={int(y):(get_column_letter(i+1)+str(rownum),v) for i,(y,v) in enumerate(zip(header,row)) if i>=2 and y is not None and 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v)}
        agg=[r for r in wide[1:] if r[0]==300 and r[2]==rec["name"]];assert len(agg)==1
        agg={int(y):v for y,v in zip(wide[0][3:],agg[0][3:]) if 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v)}
        al={int(r[-2]):r[-1] for r in long[1:] if r[0]==300 and r[2]==rec["name"] and isinstance(r[-2],(int,float)) and 1821<=r[-2]<=1959 and isinstance(r[-1],(int,float))}
        cl={}
        for r in wb["Data Long Format"].values:
            if len(r)>=4 and r[0]==300 and r[1]=="Greece" and isinstance(r[2],(int,float)) and 1821<=r[2]<=1959 and isinstance(r[3],(int,float)):
                assert int(r[2]) not in cl;cl[int(r[2])]=r[3]
        assert len(vals)==count and vals.keys()==agg.keys()==al.keys()==cl.keys()
        assert all(all(math.isclose(v,w,rel_tol=1e-6,abs_tol=1e-9) for w in (agg[y],al[y],cl[y])) for y,(cell,v) in vals.items())
        cit=[r[1] for r in wb["Metadata"].values if len(r)>1 and r[0]=="Text Citation"];assert len(cit)==1 and rec["handle"] in cit[0]
        wb.close()
        obs=[];excluded=[]
        # Independent ratio reconstruction from the two other published series, not imported.
        def companion(key):
            wb=load_workbook(base/"bulk"/(key+".xlsx"),read_only=True,data_only=True)
            assert digest(base/"bulk"/(key+".xlsx"))==report[key]["compact_sha256"]
            ws=wb["Data Long Format"];ws.reset_dimensions()
            result={int(r[2]):r[3] for r in ws.values if len(r)>=4 and r[0]==300 and r[1]=="Greece" and isinstance(r[2],(int,float)) and isinstance(r[3],(int,float))}
            wb.close();return result
        urban,pop=companion("KICLW5"),companion("SNETZV")
        assert all(math.isclose(v,urban[y]/pop[y],rel_tol=1e-6,abs_tol=1e-9) for y,(cell,v) in vals.items())
        for y,(cell,v) in sorted(vals.items()):
            if key=="UEALPE" and v in (-66,-77,-88):
                excluded.append({"year":y,"raw":v,"cell":cell,"reason":"Polity IV special code, not ordinal score"});continue
            if key=="UEALPE":assert v in range(1,8)
            elif key=="HOPFWK":assert v in range(-10,11)
            else:assert 0<=v<=1
            obs.append({"year":y,"period":str(y),"value":v,"raw":str(v),"state":"historical_reconstruction" if domain=="political" else "estimated_value","source_cell":cell,"attributes":{"country_code":300,"country":"Greece","territory":"Clio modern 2012 boundaries reference; historical institution coverage varies","aggregate_wide_value":agg[y],"aggregate_long_value":al[y],"compact_long_value":cl[y],"urbanization_ratio_crosscheck":urban[y]/pop[y]}})
        prov={"old_handle":rec["handle"],"old_record":oldurl,"old_license_evidence":"IISH V1 CC0 indexed record" if key!="BFYMIJ" else "Author institutional repository links old handle and migrated DOI; migrated V1 CC0 verified; old license not independently retrieved","new_doi":meta["doi"],"new_version":meta["version"],"metadata_sha256":rec["metadata_sha256"],"compact_sha256":rec["compact_sha256"],"page_sha256":rec["page_sha256"],"indicator_metadata":rec["page"],"original_citation":cit[0],"version_caveat":"Publisher compact workbook matches retained country workbook; no claim of byte identity with Dataverse file."}
        groups.setdefault(domain,[]).append({"indicator":"CLIO:"+key,"title":title,"unit":unit,"frequency":"irregular historical benchmarks","source":rec["compact_url"],"source_sheet":"Data Clio Infra Format","attribution":cit[0]+"; adapted by Atlas of Power","rights":RIGHTS,"terms":TERMS,"scope":"Modern 2012 reference; historical research data, not contemporary official measurements. No extrapolation.","provenance":prov,"observations":obs,"excluded_source_codes":excluded})
    assert sum(len(s["observations"]) for ss in groups.values() for s in ss)==3
    assert sum(len(s["excluded_source_codes"]) for ss in groups.values() for s in ss)==0
    for domain,ss in groups.items():
        path=ROOT/("docs/atlas-04/clio_"+domain+"_tb016.json");assert not path.exists()
        write(path,{"schema":1,"acquisition":{"bulk_artifact":16045221844,"bulk_run":47786219327,"country_cells_artifact":16041669909},"series":ss,"counts":{"rows":sum(len(s["observations"]) for s in ss),"series":len(ss),"excluded":sum(len(s["excluded_source_codes"]) for s in ss)}})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    for domain in ("social",):
        cid="clio_"+domain+"_tb016";path="docs/atlas-04/"+cid+".json";d=read(ROOT/path);blob=git("rev-parse",ref+":"+path);assert git("hash-object",path)==blob
        assert cid not in {x["id"] for x in c["collections"]}
        c["collections"].append({"id":cid,"label":"Clio Infra — "+("ιστορική αστικοποίηση"),"path":path.removeprefix("docs/"),"adapter":"external_economics","domain":domain,"commit":ref,"blob":blob,"rights":RIGHTS,"count":d["counts"]["rows"],"unit":"numeric observations","origin_path":path})
        for v in d["series"]:
            s["entries"].append({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"historical_research_dataset"})
            i["entries"].append({"id":("clio-"+v["indicator"].split(":")[1]).lower(),"title":"Clio Infra — "+v["title"],"url":v["source"],"domain":domain,"coverage":"1821–1959 selected source observations","scope":v["scope"],"status":"integrated","rights":RIGHTS,"collection":cid,"provenance":{"type":"historical_research_dataset","batch":"ATLAS-MASTER-TB-016"},"retrieval":"Publisher compact workbook and country workbook, dual-format exact checks; original and migrated V1 CC0 metadata, original citation and companion ratio reconciliation","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(v["observations"]),"doi":v["provenance"]["new_doi"]}})
        s["counts"][cid]=len(d["series"])
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
