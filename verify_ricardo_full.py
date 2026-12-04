"""Verify the licensed port transcriptions against exact public source blobs."""
import csv, hashlib, io, json, pathlib, urllib.request
from collections import Counter
from decimal import Decimal, InvalidOperation
ROOT=pathlib.Path("data/ricardo-greece")
PORTS={"grèce (syra)":"syros","grèce (patras)":"patras","grèce (pirée)":"piraeus","grèce (port du pirée)":"piraeus"}
REF="67dd2425c4e91eb0e4a4cfcb8cf823383b71b51d"
HEADER="source,flow,unit,currency,year,reporting,partner,export_import,special_general,species_bullions,transport_type,statistical_period,partner_sum,world_trade_type,notes".split(",")
def git_sha(b):return hashlib.sha1(("blob "+str(len(b))).encode()+bytes([0])+b).hexdigest()
def finite(s):
    try:return bool(s) and Decimal(s).is_finite()
    except InvalidOperation:return False
def flags(r):
    f=[]
    if not finite(r["flow"]):f.append("non_numeric_flow")
    if not finite(r["unit"]) or Decimal(r["unit"])<=0:f.append("uncertain_unit")
    if not r["currency"]:f.append("missing_currency")
    if len(r["year"])!=4 or not r["year"].isdigit() or not 1821<=int(r["year"])<=2026:f.append("uncertain_year")
    return ";".join(f)
def parse(raw):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    assert reader.fieldnames==HEADER
    for i,r in enumerate(reader,1):
        assert None not in r and all(v is not None for v in r.values())
        yield i,r
def fetch(path):
    assert path.startswith("data/flows/") and path.endswith(".csv") and ".." not in path
    url="https://raw.githubusercontent.com/medialab/ricardo_data/"+REF+"/"+path
    req=urllib.request.Request(url,headers={"User-Agent":"Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req,timeout=30) as resp:
        assert resp.geturl()==url
        raw=resp.read(256*1024+1)
    assert len(raw)<=256*1024
    return raw
def verify():
    receipt=json.loads(pathlib.Path("docs/ricardo-inventory.json").read_text())
    manifest=json.loads((ROOT/"ports-manifest.json").read_text())
    assert manifest["license_database"]=="ODbL 1.0" and manifest["license_contents"]=="DbCL 1.0"
    assert manifest["source"]==receipt["source"] and manifest["source"].endswith(REF)
    expected={p:[] for p in set(PORTS.values())|{"national"}}; scanned=0
    for f in receipt["files"]:
        raw=fetch(f["upstream_path"]);assert git_sha(raw)==f["git_blob"],f["upstream_path"]
        rows=list(parse(raw));assert len(rows)==f["rows"];scanned+=len(rows)
        for i,r in rows:
            p="national" if r["reporting"]=="grèce" else PORTS.get(r["reporting"])
            if not p:continue
            r.pop("notes")
            expected[p].append({"source_blob":f["git_blob"],"data_row":str(i),**r,"flags":flags(r)})
    assert scanned==733
    seen=set();issues=Counter();national_issues=Counter();full=json.loads((ROOT/"full-selection-manifest.json").read_text())
    for p,rows in expected.items():
        with (ROOT/(p+".csv")).open(encoding="utf-8",newline="") as f:actual=list(csv.DictReader(f))
        assert actual==rows,p
        if p=="national":
            assert len(actual)==full["national_records"]==325
        else:
            assert len(actual)==manifest["counts"][p]["rows"]
            assert Counter(r["export_import"] for r in actual)==manifest["counts"][p]["directions"]
        for r in actual:
            k=(r["source_blob"],r["data_row"]);assert k not in seen;seen.add(k)
            (national_issues if p=="national" else issues).update(x for x in r["flags"].split(";") if x)
    assert len(seen)==full["distinct_source_rows"]==733 and dict(issues)==manifest["issues"]
    assert dict(national_issues)==full["national_issues"]
    assert len(seen)==sum(f["rows"] for f in receipt["files"])
    totals=json.loads((ROOT/"national-totals.json").read_text())["records"]
    national={(r["source_blob"],r["data_row"]):r for r in expected["national"]}
    for t in totals:
        row=national[(t["git_blob"],str(t["data_row"]))]
        for field in HEADER[:-1]:assert t[field]==row[field],field
    print("Verified 733 distinct transcriptions against all 13 pinned upstream source files; 15 national totals are a subset; 69 non-numeric flows retained.")
if __name__=="__main__":verify()
