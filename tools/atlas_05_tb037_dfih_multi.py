#!/usr/bin/env python3
"""Bounded five-issuer public DFIH balance-sheet collection. No publication."""
import hashlib,json,re,sys,time,urllib.request,urllib.error
from pathlib import Path
from atlas_05_tb036_dfih_structural import parse,selftest
def main(out):
    selftest()
    catalogue=json.loads(Path("docs/atlas-05/tb036-dfih-issuer-catalogue.json").read_text())
    assert catalogue["rights"]=="https://dfih.fr/use"
    allowed={2391,2397,2616,3034,10107}
    targets=[(x["id"],x["name"],d) for x in catalogue["issuers"] if x["id"] in allowed for d in x["balance_dates"]]
    assert len(targets)==78 and len({(i,d) for i,n,d in targets})==78
    assert {i for i,n,d in targets}==allowed
    rows=[];fail=[];stopped=False
    for issuer,name,date in targets:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}",date)
        url=f"https://dfih.fr/issuers/{issuer}/balance-sheets?date={date}"
        meta=dict(issuer=issuer,issuer_name=name,date=date,url=url)
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower research/0.5 (bounded public historical tables)"})
            with urllib.request.urlopen(req,timeout=15) as f:
                if f.status!=200 or f.headers.get_content_type()!="text/html" or f.geturl()!=url:raise ValueError("unexpected response")
                b=f.read(2*1024*1024+1)
            if len(b)>2*1024*1024:raise ValueError("size limit")
            rows.append(dict(meta,sha256=hashlib.sha256(b).hexdigest(),items=parse(b,date)))
        except urllib.error.HTTPError as e:
            fail.append(dict(meta,status=e.code,error=str(e)))
            if e.code in (401,403,429):stopped=True;break
        except Exception as e:fail.append(dict(meta,error=str(e)))
        time.sleep(2)
    result=dict(state="staged_not_indexed",rights=catalogue["rights"],rows=rows,failures=fail,attempted=len(rows)+len(fail),expected=len(targets),stopped_for_access=stopped)
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    per_issuer={i:{"attempted":sum(r["issuer"]==i for r in rows+fail),"balanced":sum(r["issuer"]==i for r in rows),"observations":sum(len(v) for r in rows if r["issuer"]==i for v in r["items"].values())} for i in sorted(allowed)}
    print("TB037_DFIH",json.dumps(dict(attempted=result["attempted"],expected=len(targets),per_issuer=per_issuer,failures=fail,stopped_for_access=stopped)))
    if not rows or stopped or result["attempted"]!=len(targets):raise SystemExit("Incomplete collection")
if __name__=="__main__":main(sys.argv[1])
