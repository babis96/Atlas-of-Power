#!/usr/bin/env python3
"""TB036 structural balance sheet parser: staging only, preserve source units."""
import hashlib,json,re,sys,time,urllib.request,urllib.error
from pathlib import Path
from bs4 import BeautifulSoup
from atlas_05_tb035_dfih_collect import number

def parse(html,date):
    soup=BeautifulSoup(html,"html.parser")
    if not any(date in h.get_text(" ",strip=True) for h in soup.select("h2,h3")):
        raise ValueError("date heading missing")
    candidates=[]
    for table in soup.find_all("table"):
        trs=table.find_all("tr")
        rows=[[x.get_text(" ",strip=True) for x in tr.find_all(["td","th"],recursive=False)] for tr in trs]
        if not any("total actif" in [v.casefold() for v in row] for row in rows):continue
        if not any("total passif" in [v.casefold() for v in row] for row in rows):continue
        items={"assets":[],"liabilities":[]}
        header=False
        for row in rows:
            low=[v.casefold() for v in row]
            if "assets" in low and "liabilities" in low:
                header=True
                continue
            if low.count("item")==2 and low.count("amount")==2 and low.count("unit")==2:
                header=True
                continue
            if not any(row):continue
            if len(row) not in (6,7):
                raise ValueError("unexpected row shape "+str(row))
            if len(row)==7 and row[3] not in ("","|","│"):
                raise ValueError("unrecognized separator "+repr(row[3])+"; row="+repr(row)[:400])
            for side,group in zip(items,(row[:3],row[-3:])):
                if not any(group):continue
                label,raw,unit=group
                if not label or not unit or not raw:raise ValueError("partial row "+str(group))
                items[side].append(dict(label=label,raw=raw,value=number(raw),unit=unit))
        if not header:raise ValueError("missing explicit column headers")
        totals=[]
        for side,rows in items.items():
            expected="total actif" if side=="assets" else "total passif"
            total=[r for r in rows if r["label"].casefold()==expected]
            parts=[r for r in rows if r["label"].casefold()!=expected]
            if len(total)!=1 or not parts or rows[-1]!=total[0]:raise ValueError("invalid total "+side)
            if any(r["label"].casefold().startswith("total ") for r in parts):raise ValueError("nested total")
            if len({r["label"] for r in rows})!=len(rows):raise ValueError("duplicate label")
            if len({r["unit"] for r in rows})!=1:raise ValueError("mixed units")
            if sum(r["value"] for r in parts)!=total[0]["value"]:raise ValueError("unbalanced "+side)
            totals.append((total[0]["value"],total[0]["unit"]))
        if totals[0]!=totals[1]:raise ValueError("different asset and liability totals")
        candidates.append(items)
    if len(candidates)!=1:raise ValueError("expected exactly one anchored balance table")
    return candidates[0]

def selftest():
    # Synthetic layout based on the public DFIH Athens bank table. Not historical data.
    def make(rows):
        return "<h2>Balance sheet as of 1910-12-31</h2><table><tr><th colspan='3'>Assets</th><th></th><th colspan='3'>Liabilities</th></tr>"+ "".join("<tr>"+"".join("<td>"+v+"</td>" for v in row)+"</tr>" for row in rows)+"</table>"
    rows=[["Valeurs diverses","7","francs","","Capital","3","francs"],["","","","","Réserves diverses","4","francs"],["Total actif","7","francs","","Total passif","7","francs"]]
    assert parse(make(rows),"1910-12-31")["assets"][0]["value"]==7
    for bad in ([["Valeurs diverses","8","francs","","Capital","3","francs"]]+rows[1:], [rows[0],["","","","","Réserves diverses","4","drachme"],rows[2]], [rows[0],rows[0],rows[2]], [rows[0],rows[1],["Total passif","7","francs","","Total actif","7","francs"]]):
        try:parse(make(bad),"1910-12-31")
        except ValueError:pass
        else:raise AssertionError("invalid fixture accepted")
    assert parse(make([row[:3]+["|"]+row[4:] for row in rows]),"1910-12-31")["assets"][0]["value"]==7
    print("TB036 structural fixture tests PASS (6)")

def main(out):
    selftest()
    data=json.loads(Path("docs/atlas-05/tb035-dfih-laurium-staged.json").read_text())
    rows=[];fail=[]
    # Fresh retrieval of the complete set, only after prior run completed.
    for year in data["available_years"]:
        date=f"{year}-12-31";url=f"https://dfih.fr/issuers/2256/balance-sheets?date={date}"
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower research/0.5 (bounded public historical tables)"})
            with urllib.request.urlopen(req,timeout=15) as f:
                if f.status!=200 or f.headers.get_content_type()!="text/html" or f.geturl()!=url:raise ValueError("unexpected response")
                b=f.read(2*1024*1024+1)
            if len(b)>2*1024*1024:raise ValueError("size limit")
            rows.append(dict(date=date,url=url,sha256=hashlib.sha256(b).hexdigest(),items=parse(b,date)))
        except urllib.error.HTTPError as e:
            fail.append(dict(date=date,status=e.code,error=str(e)))
            if e.code in (401,403,429):break
        except Exception as e:fail.append(dict(date=date,error=str(e)))
        time.sleep(2)
    result=dict(state="staged_not_indexed",rights=data["rights"],rows=rows,failures=fail,attempted=len(rows)+len(fail),expected=len(data["available_years"]))
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("TB036_DFIH",json.dumps(dict(attempted=result["attempted"],balanced=len(rows),observations=sum(len(v) for row in rows for v in row["items"].values()),failures=fail)))
    if not rows:raise SystemExit("No usable tables")
if __name__=="__main__":
    if sys.argv[1]=="--selftest":selftest()
    else:main(sys.argv[1])
