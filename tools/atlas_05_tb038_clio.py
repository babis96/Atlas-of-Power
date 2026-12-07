#!/usr/bin/env python3
"""Retrieve the exact public CC0 Clio workbook; checksum and inventory only."""
import hashlib,json,sys,urllib.request,urllib.error,zipfile,io
from pathlib import Path
from openpyxl import load_workbook
URL="https://datasets.iisg.amsterdam/api/access/datafile/214"
MD5="73ffd29d6b8f2d6c6c43ea20824b0c52"
def main(directory):
    out=Path(directory);out.mkdir(parents=True,exist_ok=True)
    report={"state":"not_retrieved","url":URL,"pid":"hdl:10622/KICLW5","version":"V1","author":"Jonathan Fink-Jensen","rights":"CC0 1.0","terms":"https://datasets.iisg.amsterdam/file.xhtml?fileId=214&version=1.0"}
    try:
        req=urllib.request.Request(URL,headers={"User-Agent":"AtlasOfPower research/0.5 (public Dataverse file)"})
        with urllib.request.urlopen(req,timeout=30) as f:
            report.update(http_status=f.status,content_type=f.headers.get_content_type(),final_url=f.geturl())
            b=f.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError("size limit")
        if hashlib.md5(b).hexdigest()!=MD5:raise ValueError("published MD5 mismatch; do not retry")
        if not zipfile.is_zipfile(io.BytesIO(b)):raise ValueError("not XLSX")
        wb=load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        inventory=[]
        for ws in wb:
            preview=[]
            for row in ws.iter_rows(min_row=1,max_row=min(ws.max_row,12),max_col=min(ws.max_column,24),values_only=True):
                preview.append([str(x) if x is not None else None for x in row])
            inventory.append(dict(name=ws.title,rows=ws.max_row,columns=ws.max_column,preview=preview))
        report.update(state="retrieved_not_indexed",md5=MD5,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),sheets=inventory)
        (out/"Urban_population-historical.xlsx").write_bytes(b)
    except urllib.error.HTTPError as e:report.update(http_status=e.code,error=str(e))
    except Exception as e:report.update(error=str(e))
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("TB038_CLIO",json.dumps(report))
    if report["state"]!="retrieved_not_indexed":raise SystemExit("No verified public workbook")
if __name__=="__main__":main(sys.argv[1])
