#!/usr/bin/env python3
"""Stage TB008 source responses, without publishing unreviewed statistical data."""
import argparse,csv,gzip,hashlib,io,json,pathlib,subprocess,urllib.parse,xml.etree.ElementTree as ET
EU="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
def eu(code,**kw):return EU+code+"?"+urllib.parse.urlencode({"lang":"en","geo":"EL",**kw})
FONE="https://datacatalogapi.worldbank.org/dexapps/fone/api/apiservice?datasetId=DS00047&resourceId=RS00049&top=1000&country_code=GR&type=json"
BIS="https://stats.bis.org/api/v1/data/WS_LBS_D_PUB/"
OECD="https://sdmx.oecd.org/public/rest/data/OECD.DAF.INV,DSD_FDI@DF_FDI_FLOW_CTRY,1.0/"
FDI_KEY=".".join(["GRC","T_FA_F","USD_EXC","DI+DO","","","","","","IMC","_T","A","CTRY_IND"])
SOURCES={
"finance":[("ibrd",FONE,"application/json"),("ibrd_metadata","https://datacatalogapi.worldbank.org/dexapps/fone/api/metadata?assetId=DS00047","application/json"),("oecd_fdi",OECD+FDI_KEY+"?startPeriod=2013&dimensionAtObservation=AllDimensions","text/csv")],
"bis":[("foreign_claims",BIS+"Q.S.C.A.TO1.A.5J.A.5A.A.GR.N","application/vnd.sdmx.structurespecificdata+xml;version=2.1"),("foreign_liabilities",BIS+"Q.S.L.A.TO1.A.5J.A.5A.A.GR.N","application/vnd.sdmx.structurespecificdata+xml;version=2.1"),("greek_bank_claims",BIS+"Q.S.C.A.TO1.A.5J.A.GR.A.5J.N","application/vnd.sdmx.structurespecificdata+xml;version=2.1")],
"eurostat":[("demography",eu("demo_gind"),"application/json"),("unemployment",eu("une_rt_a",freq="A",unit="PC_ACT",age="Y15-74"),"application/json"),("social_protection",eu("spr_exp_sum",freq="A",unit="PC_GDP"),"application/json"),("poverty",eu("ilc_li02",freq="A",unit="PC",age="TOTAL",sex="T"),"application/json")],
"ilo":[("grc_annual","https://rplumber.ilo.org/data/ref_area?format=.csv.gz&id=GRC_A","application/gzip"),("indicator_dictionary","https://rplumber.ilo.org/data/dic?format=.csv&id=indicator_en","text/csv")],
"elstat":[("census_album","https://www.statistics.gr/documents/20181/17202034/ELSTAT_APOGRAFES_1821_2021.pdf/34eba8da-3076-0fff-4c53-1a2304c41447","application/pdf")]}
def fetch(url,accept,p,large=False):
    sec=110 if large else 35;limit=150_000_000 if large else 25_000_000
    q=subprocess.run(["curl","--fail","--silent","--show-error","--location","--max-time",str(sec),"--max-filesize",str(limit),"-H","Accept: "+accept,"-A","Atlas-of-Power academic research","-o",str(p),url],capture_output=True,text=True,timeout=sec+5)
    if q.returncode:raise ValueError(q.stderr.strip()[:500])
    if not p.stat().st_size or p.stat().st_size>limit:raise ValueError("invalid length")
def hashfile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def inspect(key,p,out):
    if key=="grc_annual":
        # Retain exact original compressed file only if reasonably small; stage selected national totals for inspection.
        selected=[];total=0
        with gzip.open(p,"rt",encoding="utf-8-sig",newline="") as f:
            rd=csv.DictReader(f);assert {"ref_area","indicator","time","obs_value"}<=set(rd.fieldnames)
            for x in rd:
                total+=1
                if x["ref_area"]!="GRC":raise ValueError("unexpected country")
                if x["indicator"].startswith(("EMP_TEMP_SEX_AGE","UNE_TUNE_SEX_AGE","UNE_DEAP_SEX_AGE","EAP_TEAP_SEX_AGE","EAP_DWAP_SEX_AGE")) and x["time"].isdigit() and int(x["time"])<=2025:
                    selected.append(x)
            (out/"ilo-selected.json").write_text(json.dumps({"fields":rd.fieldnames,"rows":selected},ensure_ascii=False),encoding="utf-8")
        return {"source_rows":total,"selected_rows":len(selected)}
    if key in {"foreign_claims","foreign_liabilities","greek_bank_claims"}:
        b=p.read_bytes()
        if b"<!DOCTYPE" in b or b"<!ENTITY" in b:raise ValueError("unexpected XML")
        r=ET.fromstring(b)
        ss=[s for s in r.iter() if s.tag.split("}")[-1]=="Series"]
        return {"series":len(ss),"observations":sum(len(s) for s in ss)}
    if key in {"oecd_fdi","indicator_dictionary"}:
        with p.open(encoding="utf-8-sig") as f:
            rd=csv.DictReader(f);fields=rd.fieldnames
            if key=="oecd_fdi":assert {"REF_AREA","TIME_PERIOD","OBS_VALUE"}<=set(fields)
            return {"rows":sum(1 for _ in rd),"fields":fields}
    if key=="census_album":
        with p.open("rb") as f:assert f.read(5)==b"%PDF-"
        return {"state":"pdf_retrieved_review_required"}
    d=json.loads(p.read_bytes())
    if key in {"demography","unemployment","social_protection","poverty"}:
        assert "id" in d and "size" in d and "value" in d
        return {"dimensions":d["id"],"size":d["size"],"nonempty":len(d["value"])}
    return {"keys":list(d) if isinstance(d,dict) else None,"rows":len(d) if isinstance(d,list) else None}
def main(source,out):
    out.mkdir(parents=True,exist_ok=False);results=[]
    for key,url,accept in SOURCES[source]:
        p=out/(key+".raw")
        try:
            fetch(url,accept,p,key in {"grc_annual","census_album"})
            h=hashfile(p);size=p.stat().st_size
            info=inspect(key,p,out)
            results.append({"id":key,"url":url,"sha256":h,"bytes":size,**info,"state":"retrieved_review_required"})
        except Exception as e:results.append({"id":key,"url":url,"state":"failed","error":str(e)})
    (out/"manifest.json").write_text(json.dumps({"source":source,"results":results},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False))
    if not any(x["state"]=="retrieved_review_required" for x in results):raise SystemExit(1)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",choices=SOURCES,required=True);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args();main(a.source,a.out)
