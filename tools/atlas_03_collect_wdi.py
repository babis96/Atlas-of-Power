#!/usr/bin/env python3
"""Stage WDI observations with explicit metadata, missing values and raw response hashes."""
import argparse, hashlib, json, math, pathlib, urllib.request, urllib.parse
from datetime import date
CODES={
"NE.TRD.GNFS.ZS":("Εμπόριο αγαθών και υπηρεσιών","% GDP"),
"NE.EXP.GNFS.ZS":("Εξαγωγές","% GDP"),
"NE.IMP.GNFS.ZS":("Εισαγωγές","% GDP"),
"BX.KLT.DINV.WD.GD.ZS":("Άμεσες ξένες επενδύσεις, καθαρές εισροές","% GDP"),
"BM.KLT.DINV.WD.GD.ZS":("Άμεσες ξένες επενδύσεις, καθαρές εκροές","% GDP"),
"BN.CAB.XOKA.GD.ZS":("Ισοζύγιο τρεχουσών συναλλαγών","% GDP"),
"BN.CAB.XOKA.CD":("Ισοζύγιο τρεχουσών συναλλαγών","current USD"),
"GC.DOD.TOTL.GD.ZS":("Χρέος κεντρικής κυβέρνησης","% GDP"),
"FI.RES.TOTL.CD":("Συνολικά συναλλαγματικά αποθέματα","current USD"),
"BX.TRF.PWKR.DT.GD.ZS":("Προσωπικά εμβάσματα, εισπράξεις","% GDP"),
"NE.RSB.GNFS.ZS":("Εξωτερικό ισοζύγιο αγαθών και υπηρεσιών","% GDP"),
"NY.GDP.MKTP.CD":("ΑΕΠ","current USD"),
}
BASE="https://api.worldbank.org/v2/"
TERMS="https://www.worldbank.org/ext/en/legal/terms-conditions/datasets"
def fetch(url, dest):
    req=urllib.request.Request(url,headers={"User-Agent":"Atlas-of-Power research collector","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as res:
        raw=res.read(5_000_001)
    if len(raw)>5_000_000: raise ValueError("response too large")
    obj=json.loads(raw)
    dest.write_bytes(raw)
    if not isinstance(obj,list) or len(obj)!=2 or not isinstance(obj[1],list): raise ValueError("invalid API shape")
    if int(obj[0]["pages"])!=1: raise ValueError("unexpected pagination")
    return obj,hashlib.sha256(raw).hexdigest()
def normalize(code, meta, rows, end):
    if meta["id"]!=code or str(meta["source"]["id"])!="2": raise ValueError("indicator/source mismatch")
    seen={}
    for x in rows:
        if x["indicator"]["id"]!=code or x["countryiso3code"]!="GRC": raise ValueError("foreign row")
        yr=int(x["date"]);v=x["value"]
        if yr in seen or not 1960<=yr<=end: raise ValueError("year integrity")
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v)): raise ValueError("nonfinite/non-numeric")
        seen[yr]={"year":yr,"value":v,"state":"reported_value" if v is not None else "api_null","obs_status":x.get("obs_status"),"decimal":x.get("decimal")}
    if not seen: raise ValueError("empty response")
    return [seen.get(y,{"year":y,"value":None,"state":"not_returned"}) for y in range(1960,end+1)]
def collect(out):
    out.mkdir(parents=True,exist_ok=False); raw=out/"raw";raw.mkdir()
    series=[];errors=[];end=date.today().year
    for code,(label,unit) in CODES.items():
        try:
            mu=BASE+"indicator/"+code+"?format=json&source=2&per_page=100"
            du=BASE+"country/GRC/indicator/"+code+"?format=json&source=2&per_page=1000&date=1960:"+str(end)
            m,mh=fetch(mu,raw/(code+".meta.json"));d,dh=fetch(du,raw/(code+".data.json"))
            if len(m[1])!=1: raise ValueError("metadata cardinality")
            meta=m[1][0];obs=normalize(code,meta,d[1],end)
            series.append({"indicator":code,"title":label,"official_name":meta["name"],"unit":unit,"api_unit":meta.get("unit"),"frequency":"annual","source":du,"metadata_url":mu,"attribution":"World Bank: World Development Indicators; "+meta.get("sourceOrganization",""),"rights":"CC BY 4.0 default; third-party exceptions require review","terms":TERMS,"source_note":meta.get("sourceNote"),"sha256":{"data":dh,"metadata":mh},"last_updated":d[0].get("lastupdated"),"observations":obs})
        except Exception as e: errors.append({"indicator":code,"error":str(e)})
    result={"schema":1,"country":"GRC","retrieved":date.today().isoformat(),"state":"staged_rights_review_required","series":series,"errors":errors,"counts":{"series":len(series),"rows":sum(len(s["observations"]) for s in series),"non_null":sum(x["value"] is not None for s in series for x in s["observations"])}}
    (out/"wdi-external.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"counts":result["counts"],"errors":errors}))
    if errors or not series: raise SystemExit(1)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=pathlib.Path);a=p.parse_args();collect(a.out)
