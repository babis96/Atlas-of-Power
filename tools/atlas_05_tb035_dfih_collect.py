#!/usr/bin/env python3
"""Bounded public DFIH balance sheet retrieval, no authentication, no publication."""
import hashlib,json,re,sys,time,urllib.request,urllib.error
from pathlib import Path
from bs4 import BeautifulSoup
def number(x):
    x=x.strip().replace("\u00a0"," ").replace("\u202f"," ")
    if not re.fullmatch(r"-?\d+(?:[. ]\d{3})*",x):raise ValueError("unrecognized numeric cell "+x)
    return int(x.replace(".","").replace(" ",""))
def parse(html,date):
    soup=BeautifulSoup(html,"html.parser")
    if not any(date in h.get_text(" ",strip=True) for h in soup.select("h2,h3")):raise ValueError("date heading missing")
    items={"assets":[],"liabilities":[]}
    # Each side can be a separate HTML table or two groups of cells in a common row.
    for table in soup.find_all("table"):
        side=None
        for tr in table.find_all("tr"):
            cells=[x.get_text(" ",strip=True) for x in tr.find_all(["td","th"],recursive=False)]
            if not cells:continue
            groups=[]
            for i,c in enumerate(cells):
                if re.fullmatch(r"1000 francs|francs|1000 Francs",c):
                    if i<2:raise ValueError("malformed numeric row")
                    groups.append((cells[i-2],cells[i-1],c))
            for j,(label,amount,unit) in enumerate(groups):
                if re.match(r"^[F-I]\.\s*[—–-]",label) or label.lower()=="total actif":side="assets"
                elif re.match(r"^[A-E]\.\s*[—–-]",label) or label.lower()=="total passif":side="liabilities"
                elif len(groups)==2:side=("assets","liabilities")[j]
                else:raise ValueError("unclassified source label "+label)
                items[side].append(dict(label=label,raw=amount,value=number(amount),unit=unit))
    for k,rows in items.items():
        total=[r for r in rows if r["label"].lower().startswith("total ")]
        parts=[r for r in rows if not r["label"].lower().startswith("total ")]
        if len(total)!=1 or not parts or len({r["label"] for r in rows})!=len(rows):raise ValueError("missing or duplicate rows "+k)
        if len({r["unit"] for r in rows})!=1:raise ValueError("mixed units")
        if sum(r["value"] for r in parts)!=total[0]["value"]:raise ValueError("unbalanced "+k)
    a,l=[next(r for r in items[k] if r["label"].lower().startswith("total ")) for k in ("assets","liabilities")]
    if (a["value"],a["unit"])!=(l["value"],l["unit"]):raise ValueError("different asset and liability totals")
    return items
def main(out):
    data=json.loads(Path("docs/atlas-05/tb035-dfih-laurium-staged.json").read_text())
    rows=[];fail=[]
    for year in data["available_years"]:
        date=f"{year}-12-31";url=f"https://dfih.fr/issuers/2256/balance-sheets?date={date}"
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower research/0.5 (bounded public historical tables)"})
            with urllib.request.urlopen(req,timeout=15) as f:
                if f.status!=200 or f.headers.get_content_type()!="text/html":raise ValueError("unexpected response")
                if not f.geturl().startswith("https://dfih.fr/issuers/2256/balance-sheets"):raise ValueError("unexpected redirect")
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
    print("TB035_DFIH",json.dumps(dict(attempted=result["attempted"],balanced=len(rows),failures=fail)))
    if not rows:raise SystemExit("No usable tables")
if __name__=="__main__":main(sys.argv[1])
