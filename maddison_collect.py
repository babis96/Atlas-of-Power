"""Extract only country-year economic aggregates from pinned MPD 2023."""
import hashlib,io,json,math,urllib.request
from maddison_inspect import URL,LIMIT
PIN="ecc5916ca12789b983fc4be437f8a354bbf4291323605324ac3e0aea4c57cbb6"
def number(value):
    if value is None or value=="": return None
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0: raise ValueError("invalid economic observation")
    return value
def parse_rows(rows):
    rows=iter(rows)
    if tuple(next(rows))!=("countrycode","country","region","year","gdppc","pop"): raise ValueError("unexpected header")
    out={}
    for code,country,region,y,gdp,pop in rows:
        if code!="GRC": continue
        if country!="Greece" or not isinstance(y,int): raise ValueError("invalid Greek row")
        if not 1821<=y<=2022: continue
        if y in out: raise ValueError("duplicate Greek year")
        out[y]={"year":y,"gdppc":number(gdp),"population_thousands":number(pop)}
    return [out[y] for y in sorted(out) if out[y]["gdppc"] is not None or out[y]["population_thousands"] is not None]
def wide_series(sheet):
    rows=sheet.iter_rows(values_only=True)
    names=next(rows);next(rows);codes=next(rows)
    i=codes.index("GRC")
    if names[i]!="Greece" or codes[0]!="year": raise ValueError("wide schema mismatch")
    out={}
    for row in rows:
        y=row[0]
        if isinstance(y,int) and 1821<=y<=2022:
            if y in out: raise ValueError("duplicate wide year")
            out[y]=number(row[i])
    return out
def extract(raw):
    sha=hashlib.sha256(raw).hexdigest()
    if sha!=PIN: raise ValueError("workbook hash mismatch")
    from openpyxl import load_workbook
    book=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    try:
        records=parse_rows(book["Full data"].iter_rows(values_only=True))
        gdp=wide_series(book["GDPpc"]);pop=wide_series(book["Population"])
        actual={r["year"]:r for r in records}
        for y in set(gdp)|set(pop)|set(actual):
            r=actual.get(y,{})
            for k,expected in (("gdppc",gdp.get(y)),("population_thousands",pop.get(y))):
                value=r.get(k)
                if value is None or expected is None:
                    if value!=expected: raise ValueError("sheet missingness mismatch")
                elif not math.isclose(value,expected,rel_tol=1e-10): raise ValueError("sheet value mismatch")
        if not any(r["year"]<1900 and r["gdppc"] is not None for r in records): raise ValueError("no historical GDP")
        sources={}
        for name in ("Sources","Maddison original sources"):
            selected=[];active=False
            for row in book[name].iter_rows(values_only=True):
                vals=[str(v) if v is not None else "" for v in row]
                if vals[0]=="GRC":
                    active=True;selected.append(vals)
                elif active:
                    if vals[0].strip(): active=False
                    elif any(v.strip() for v in vals): selected.append(vals)
            if len(selected)<2: raise ValueError("missing Greek attribution")
            sources[name]=selected
        return {"schema":1,"country":"GRC","version":"MPD 2023","license":"CC BY 4.0","license_url":"https://creativecommons.org/licenses/by/4.0/","source":"https://doi.org/10.34894/INZBF2","workbook_sha256":sha,"units":{"gdppc":"2011 international dollars","population_thousands":"thousands of people"},"sources":sources,"general_sources":[[str(v) if v is not None else "" for v in row] for row in book["Sources"].iter_rows(min_row=1,max_row=8,values_only=True)],"records":records}
    finally: book.close()
def main():
    req=urllib.request.Request(URL,headers={"User-Agent":"Atlas-of-Power aggregate research/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response:
        raw=response.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError("response exceeds budget")
    print("ECONOMY_JSON="+json.dumps(extract(raw),ensure_ascii=True,sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()
