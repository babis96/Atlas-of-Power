#!/usr/bin/env python3
"""Stage Eurostat general-government debt and deficit without confusing GDP denominators."""
import argparse, datetime, hashlib, json, math, pathlib, urllib.parse, urllib.request
BASE="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10dd_edpt1"
TERMS="https://ec.europa.eu/eurostat/help/copyright-notice"
ITEMS={"GD":"Ενοποιημένο ακαθάριστο χρέος γενικής κυβέρνησης","B9":"Καθαρός δανεισμός/δανειοληψία γενικής κυβέρνησης"}
def decode(d,item):
    ids=d["id"];sizes=d["size"]
    if len(ids)!=len(set(ids)) or len(ids)!=len(sizes) or "time" not in ids: raise ValueError("dimensions")
    expected={"freq":"A","geo":"EL","sector":"S13","unit":"PC_GDP","na_item":item}
    for key,code in expected.items():
        if key not in ids or sizes[ids.index(key)]!=1: raise ValueError("unexpected dimension "+key)
        if set(d["dimension"][key]["category"]["index"])!={code}: raise ValueError("unexpected code "+key)
    if set(ids)!=set(expected)|{"time"}: raise ValueError("unknown dimension")
    idx=d["dimension"]["time"]["category"]["index"];n=sizes[ids.index("time")]
    if isinstance(idx,list): idx={v:i for i,v in enumerate(idx)}
    if set(idx.values())!=set(range(n)): raise ValueError("time indices")
    values=d["value"];flags=d.get("status",{})
    def lookup(a,k): return a[k] if isinstance(a,list) and k<len(a) else a.get(str(k)) if isinstance(a,dict) else None
    rows=[]
    for year,k in sorted(idx.items()):
        if not year.isdigit() or len(year)!=4: raise ValueError("nonannual time")
        v=lookup(values,k);flag=lookup(flags,k)
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v)): raise ValueError("invalid numeric")
        rows.append({"year":int(year),"value":v,"state":"reported_value" if v is not None else "api_null","flag":flag})
    if not any(x["value"] is not None for x in rows): raise ValueError("empty series")
    return rows
def collect(out):
    out.mkdir(parents=True,exist_ok=False);series=[];errors=[]
    for item,title in ITEMS.items():
        try:
            url=BASE+"?"+urllib.parse.urlencode({"lang":"en","geo":"EL","sector":"S13","unit":"PC_GDP","na_item":item,"freq":"A"})
            req=urllib.request.Request(url,headers={"User-Agent":"Atlas-of-Power academic research","Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=45) as response: raw=response.read(5_000_001)
            if len(raw)>5_000_000: raise ValueError("response too large")
            (out/(item+".json")).write_bytes(raw)
            d=json.loads(raw);rows=decode(d,item)
            series.append({"indicator":"gov_10dd_edpt1:"+item,"title":title,"unit":"% GDP","frequency":"annual","source":url,"attribution":"European Commission, Eurostat, gov_10dd_edpt1; translated indicator labels","rights":"Eurostat reuse policy; review dataset exceptions before publication","terms":TERMS,"sha256":hashlib.sha256(raw).hexdigest(),"updated":d.get("updated"),"observations":rows})
        except Exception as e: errors.append({"indicator":item,"error":str(e)})
    result={"schema":1,"country":"EL","retrieved":datetime.date.today().isoformat(),"state":"staged_rights_review_required","series":series,"errors":errors,"counts":{"series":len(series),"rows":sum(len(s["observations"]) for s in series),"non_null":sum(x["value"] is not None for s in series for x in s["observations"])}}
    (out/"eurostat-fiscal.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"counts":result["counts"],"errors":errors}))
    if errors: raise SystemExit(1)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=pathlib.Path);a=p.parse_args();collect(a.out)
