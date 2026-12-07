#!/usr/bin/env python3
"""Retrieve publisher workbook and inventory its original cells without guessing series layout."""
import argparse, datetime, hashlib, json, pathlib, urllib.request, zipfile
from openpyxl import load_workbook
URL="https://www.bankofgreece.gr/RelatedDocuments/Data_3_GREECE.xlsx"
SOURCE="https://www.bankofgreece.gr/en/publications-and-research/research/research-networks/seemhn/the-seemhn-data-volume"
def encode(value):
    if isinstance(value,(datetime.date,datetime.time)): return value.isoformat()
    return value
def collect(out):
    out.mkdir(parents=True,exist_ok=False)
    req=urllib.request.Request(URL,headers={"User-Agent":"Atlas-of-Power academic research"})
    with urllib.request.urlopen(req,timeout=60) as res:
        raw=res.read(30_000_001)
        http={"status":res.status,"url":res.geturl(),"content_type":res.headers.get("Content-Type")}
    if len(raw)>30_000_000: raise ValueError("workbook too large")
    path=out/"Data_3_GREECE.xlsx";path.write_bytes(raw)
    with zipfile.ZipFile(path) as z:
        if sum(x.file_size for x in z.infolist())>150_000_000: raise ValueError("expanded workbook too large")
        if "[Content_Types].xml" not in z.namelist(): raise ValueError("not XLSX")
    wb=load_workbook(path,data_only=False,read_only=False,keep_links=False)
    cached=load_workbook(path,data_only=True,read_only=False,keep_links=False)
    sheets=[]
    for ws in wb:
        if ws.max_row*ws.max_column>2_000_000: raise ValueError("worksheet range too large")
        cells=[]; preview=[]
        for row in ws.iter_rows():
            for c in row:
                if c.value is None: continue
                x={"cell":c.coordinate,"value":encode(c.value),"type":c.data_type,"format":c.number_format}
                if c.data_type=="f": x["cached_value"]=encode(cached[ws.title][c.coordinate].value)
                if c.comment: x["comment"]=c.comment.text
                cells.append(x)
                if len(preview)<80: preview.append(x)
        sheets.append({"name":ws.title,"rows":ws.max_row,"columns":ws.max_column,"merged_ranges":[str(x) for x in ws.merged_cells.ranges],"nonempty_cells":len(cells),"cells":cells,"preview":preview})
    if not sheets or not sum(s["nonempty_cells"] for s in sheets): raise ValueError("empty workbook")
    result={"schema":1,"state":"raw_cells_staged_not_series_certified","source":SOURCE,"download":URL,"http":http,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"attribution":"SEEMHN 2014, Bank of Greece, Bulgarian National Bank, National Bank of Romania, Oesterreichische Nationalbank; Greek chapter Sophia Lazaretou","rights":"Non-commercial educational and scientific reproduction with acknowledgement","missing_policy":"Absent cell coordinates are blank within sheet dimensions; explicit text markers and formulas remain unchanged","sheets":sheets}
    (out/"workbook-cells.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="sheets"},ensure_ascii=False))
    for s in sheets: print(json.dumps({k:v for k,v in s.items() if k!="cells"},ensure_ascii=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args();collect(a.out)
