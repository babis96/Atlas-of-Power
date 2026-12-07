#!/usr/bin/env python3
"""TB-007 bounded source acquisition. Raw artifacts only; never publishes data."""
import argparse,csv,hashlib,io,json,pathlib,re,subprocess,urllib.parse,zipfile,xml.etree.ElementTree as ET
EU="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
BIS="https://stats.bis.org/api/v1/"
OECD="https://sdmx.oecd.org/public/rest/"
WDI="https://datacatalogfiles.worldbank.org/ddh-published/0037712/DR0095335/WDI_CSV_2026_11_11.zip"
def eu(code,**filters):return EU+code+"?"+urllib.parse.urlencode({"lang":"en","geo":"EL",**filters})
SOURCES={
 "bis":[("credit_catalog",BIS+"data/WS_TC/Q.GR.....?detail=serieskeysonly","application/vnd.sdmx.structurespecificdata+xml;version=2.1"),("credit_all",BIS+"data/WS_TC/Q.GR.....","application/vnd.sdmx.structurespecificdata+xml;version=2.1"),("debt_service_structure",BIS+"dataflow/BIS/WS_DSR/latest?references=all","application/xml")],
 "oecd":[("fdi_structure",OECD+"dataflow/OECD.DAF.INV/DSD_FDI@DF_FDI_FLOW_CTRY/latest?references=all","application/xml"),("accounts",OECD+"data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE1_EXPENDITURE,2.0/A.GRC.S1..P3+P5+P51G+P52+P53....XDC.V..?startPeriod=1995&dimensionAtObservation=AllDimensions","text/csv")],
 "eurostat":[("bop_current",eu("tipsbp14"),"application/json"),("bop_financial",eu("tipsbp18"),"application/json"),("fdi_inward",eu("tipsbp21"),"application/json"),("iip_direct",eu("tipsii12"),"application/json"),("government_revenue",eu("gov_10a_main",freq="A",sector="S13",unit="PC_GDP",na_item="TR"),"application/json")],
 "worldbank":[("projects","https://search.worldbank.org/api/v2/projects?format=json&countrycode_exact=GR&rows=1000&fl=id,project_name,countryname,boardapprovaldate,totalamt,ibrdcommamt,idacommamt,grantamt,status,prodline","application/json"),("loan_metadata","https://datacatalogapi.worldbank.org/dexapps/fone/api/metadata?assetId=DS00047","application/json")],
 "imf":[("weo_portal","https://data.imf.org/datasets/WEO","text/html")],
 "wdi":[("wdi_bulk",WDI,"application/zip")]
}
def fetch(url,accept,p,large=False):
    lim=310_000_000 if large else 20_000_000
    maxsec=150 if large else 35
    cmd=["curl","--fail","--silent","--show-error","--location","--max-time",str(maxsec),"--max-filesize",str(lim),"-H","Accept: "+accept,"-A","Atlas-of-Power academic research","-o",str(p),url]
    x=subprocess.run(cmd,capture_output=True,text=True,timeout=maxsec+5)
    if x.returncode:raise ValueError(x.stderr.strip()[:500])
    if not p.stat().st_size or p.stat().st_size>lim:raise ValueError("invalid length")
def hashfile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def extract_wdi(p,out):
    with zipfile.ZipFile(p) as z:
        if sum(x.file_size for x in z.infolist())>2_500_000_000:raise ValueError("expanded ZIP too large")
        names=z.namelist()
        data=[n for n in names if pathlib.PurePosixPath(n).name.lower() in {"wdidata.csv","wdicsv.csv"}]
        meta=[n for n in names if pathlib.PurePosixPath(n).name.lower()=="wdiseries.csv"]
        if len(data)!=1 or len(meta)!=1:raise ValueError(("unexpected files",names[:20]))
        with z.open(data[0]) as f:
            reader=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig"))
            rows=[row for row in reader if row.get("Country Code")=="GRC"]
        if not rows or len({x["Indicator Code"] for x in rows})!=len(rows):raise ValueError("Greek rows missing or duplicate")
        codes={x["Indicator Code"] for x in rows}
        with z.open(meta[0]) as f:
            reader=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig"))
            metadata=[x for x in reader if x.get("Series Code") in codes]
        (out/"greece-wdi.json").write_text(json.dumps({"schema":1,"country":"GRC","source":WDI,"archive_sha256":hashfile(p),"rows":rows,"metadata":metadata,"state":"rights_review_required"},ensure_ascii=False),encoding="utf-8")
        return {"greek_series":len(rows),"metadata_rows":len(metadata)}
def inspect(p,key,source):
    if source=="bis" or key=="fdi_structure":
        b=p.read_bytes()
        if b"<!DOCTYPE" in b or b"<!ENTITY" in b:raise ValueError("unexpected XML")
        root=ET.fromstring(b)
        return {"series":sum(x.tag.split("}")[-1]=="Series" for x in root.iter()),"observations":sum(x.tag.split("}")[-1]=="Obs" for x in root.iter()),"root":root.tag}
    if source=="eurostat":
        d=json.loads(p.read_bytes());assert "id" in d and "size" in d and "value" in d
        return {"dimensions":d["id"],"size":d["size"],"nonempty":len(d["value"])}
    if source=="oecd" and key=="accounts":
        with p.open(encoding="utf-8-sig") as f:
            reader=csv.DictReader(f);assert "OBS_VALUE" in reader.fieldnames
            return {"rows":sum(1 for _ in reader),"fields":reader.fieldnames}
    if source=="worldbank":
        d=json.loads(p.read_bytes());return {"keys":list(d),"total":d.get("total")}
    return {"state":"reference_page_only"}
def main(source,out):
    out.mkdir(parents=True,exist_ok=False);results=[]
    for key,url,accept in SOURCES[source]:
        p=out/(key+".raw")
        try:
            fetch(url,accept,p,source=="wdi")
            h=hashfile(p);size=p.stat().st_size
            info=extract_wdi(p,out) if source=="wdi" else inspect(p,key,source)
            results.append({"id":key,"url":url,"sha256":h,"bytes":size,"state":"retrieved_review_required",**info})
        except Exception as e:
            results.append({"id":key,"url":url,"state":"failed","error":str(e)})
        finally:
            # Do not upload a 269 MB global ZIP; retain only Greece subset, hash and manifest.
            if source=="wdi" and p.exists():p.unlink()
    (out/"manifest.json").write_text(json.dumps({"source":source,"results":results},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False))
    if not any(x["state"]=="retrieved_review_required" for x in results):raise SystemExit(1)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",choices=SOURCES,required=True);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args();main(a.source,a.out)
