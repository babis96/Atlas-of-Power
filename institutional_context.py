"""Independent country-year context. No person or relationship data."""
import csv, io, json, hashlib, urllib.request, math
from decimal import Decimal
from datetime import datetime, timezone

BASE="https://ourworldindata.org/grapher/electoral-democracy-index"
QUERY="?v=1&csvType=full&useColumnShortNames=false"
CSV=BASE+".csv"+QUERY
META=BASE+".metadata.json"+QUERY
LIMIT=8*1024*1024
ATTRIBUTION="V-Dem (2026), Dataset v16, Coppedge et al.; processed by Our World in Data. Greece-only selection by Atlas of Power."
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Atlas-of-Power aggregate research/1.0"})
    with urllib.request.urlopen(req,timeout=40) as r:
        if not r.url.startswith("https://ourworldindata.org/"): raise ValueError("unexpected redirect")
        raw=r.read(LIMIT+1)
        if len(raw)>LIMIT: raise ValueError("response exceeds budget")
    return raw

def parse(raw):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    fields=reader.fieldnames or []
    candidates=[x for x in ("Electoral democracy index (central estimate)","Electoral democracy index") if x in fields]
    if fields[:3]!=["Entity","Code","Year"] or len(candidates)!=1 or len(fields)!=len(set(fields)): raise ValueError("unexpected CSV header: "+repr(fields))
    value=candidates[0]
    rows={}
    for row in reader:
        if row.get("Code")!="GRC": continue
        if row.get("Entity")!="Greece": raise ValueError("country mismatch")
        if not row.get(value): continue
        year=int(row["Year"])
        x=Decimal(row[value])
        if not x.is_finite() or not 0<=x<=1 or not 1789<=year<=2025: raise ValueError("invalid observation")
        if year in rows: raise ValueError("duplicate observation year")
        if year>=1821: rows[year]=float(x)
    if not rows or not any(y<1900 for y in rows): raise ValueError("missing historical Greece coverage")
    return [{"year":y,"value":v} for y,v in sorted(rows.items())]

def extract(raw,metadata):
    meta=json.loads(metadata)
    columns=meta.get("columns",{})
    col=columns.get("Electoral democracy index (central estimate)",{})
    if col.get("owidVariableId")!=1209753: raise ValueError("unexpected indicator metadata")
    evidence=json.dumps(col,ensure_ascii=False).lower()
    if "v-dem" not in evidence or "2026" not in evidence or "v16" not in evidence: raise ValueError("unexpected source version")
    rows=parse(raw)
    return {"schema":1,"country":"GRC","indicator":"v2x_polyarchy","license":"CC BY-SA 4.0","license_url":"https://creativecommons.org/licenses/by-sa/4.0/","attribution":ATTRIBUTION,"original":"https://doi.org/10.23696/vdemds26","source":BASE,"csv_sha256":hashlib.sha256(raw).hexdigest(),"metadata_sha256":hashlib.sha256(metadata).hexdigest(),"retrieved_utc":datetime.now(timezone.utc).isoformat(),"note":"Expert estimates; OWID historical territorial imputation may apply. No interpolation by Atlas of Power. Not a person or relationship count.","observations":rows}

def main():
    data=extract(fetch(CSV),fetch(META))
    print("CONTEXT_JSON="+json.dumps(data,sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()
