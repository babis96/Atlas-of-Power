#!/usr/bin/env python3
"""Stage TB009 independently published statistical sources; no writes to published collections."""
import argparse,csv,gzip,hashlib,io,json,pathlib,subprocess,urllib.parse,zipfile
EU="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
def eu(code,**kw):return EU+code+"?"+urllib.parse.urlencode({"lang":"en","geo":"EL","freq":"A",**kw})
def who(code):return "https://ghoapi.azureedge.net/api/"+code+"?"+urllib.parse.urlencode({"$filter":"SpatialDim eq 'GRC'"})
SOURCES={
"ilo":[(k,"https://rplumber.ilo.org/data/dic?format=.csv&id="+k+"_en") for k in ["indicator","source","sex","classif1","classif2","obs_status","note_classif","note_indicator","note_source"]],
"eurostat":[("spr_exp_type",eu("spr_exp_type",unit="PC_GDP")),("spr_exp_func",eu("spr_exp_func",unit="PC_GDP")),("spr_exp_pens",eu("spr_exp_pens",unit="PC_GDP")),("spr_rec_sumt",eu("spr_rec_sumt",unit="PC_GDP"))],
"who":[(k,who(k)) for k in ["WHOSIS_000001","WHOSIS_000015","MDG_0000000001","MDG_0000000007"]],
"un":[("wpp","https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_Demographic_Indicators_Medium.csv.gz")],
"fao":[("qcl","https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip")],
"historical":[("agriculture","https://ims.forth.gr/en/project/view?id=26"),("census","https://census.ims.forth.gr/"),("elstat","https://www.statistics.gr/en/historic-publications"),("uis","https://databrowser.uis.unesco.org/resources/bulk")]
}
def fetch(url,p,large):
    sec=120 if large else 25; limit=180000000 if large else 20000000
    a=subprocess.run(["curl","--fail","--silent","--show-error","--location","--max-time",str(sec),"--max-filesize",str(limit),"-o",str(p),url],capture_output=True,text=True,timeout=sec+5)
    if a.returncode:raise ValueError(a.stderr[:500])
    assert 0<p.stat().st_size<=limit
def hashfile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def subset(key,p,out):
    if key=="wpp":
        with gzip.open(p,"rt",encoding="utf-8-sig",newline="") as f:
            rd=csv.DictReader(f);rows=[x for x in rd if x.get("ISO3_code")=="GRC"]
        assert rows
        (out/"wpp-greece.json").write_text(json.dumps(rows,ensure_ascii=False))
        return {"rows":len(rows),"fields":list(rows[0])}
    with zipfile.ZipFile(p) as z:
        assert sum(x.file_size for x in z.infolist())<1500000000
        names=[n for n in z.namelist() if n.lower().endswith(".csv") and "normalized" in n.lower() and "flag" not in n.lower()]
        assert len(names)==1,names
        with z.open(names[0]) as f:
            rd=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",errors="strict",newline=""));rows=[x for x in rd if x.get("Area")=="Greece"]
        assert rows
        (out/"qcl-greece.json").write_text(json.dumps(rows,ensure_ascii=False))
        return {"rows":len(rows),"fields":list(rows[0])}
def main(source,out):
    out.mkdir(parents=True,exist_ok=False);results=[]
    for key,url in SOURCES[source]:
        p=out/(key+".raw")
        try:
            large=source in {"un","fao"};fetch(url,p,large);h=hashfile(p);size=p.stat().st_size
            if large:info=subset(key,p,out)
            elif source=="ilo":
                with p.open(encoding="utf-8-sig") as f:
                    rd=csv.reader(f);header=next(rd);assert len(header)>=2;count=sum(1 for _ in rd)
                assert count>0;info={"rows":count,"fields":header}
            elif source=="eurostat":
                d=json.loads(p.read_bytes());assert "id" in d and "value" in d;info={"dimensions":d["id"],"size":d["size"],"nonempty":len(d["value"])}
            elif source=="who":
                d=json.loads(p.read_bytes());assert isinstance(d["value"],list);info={"rows":len(d["value"]),"next":d.get("@odata.nextLink")}
            else:info={"reference_only":True}
            results.append({"id":key,"url":url,"sha256":h,"bytes":size,**info,"state":"retrieved_review_required"})
        except Exception as e:results.append({"id":key,"url":url,"state":"failed","error":str(e)})
        finally:
            if source in {"un","fao"} and p.exists():p.unlink()
    (out/"manifest.json").write_text(json.dumps({"source":source,"results":results},ensure_ascii=False,indent=2))
    print(json.dumps(results,ensure_ascii=False))
    if not any(x["state"]=="retrieved_review_required" for x in results):raise SystemExit(1)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",choices=SOURCES,required=True);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args();main(a.source,a.out)
