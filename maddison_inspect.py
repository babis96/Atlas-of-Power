"""Read-only inspection of licensed national economic aggregates."""
import io, json, hashlib, urllib.request, math
URL="https://dataverse.nl/api/access/datafile/421302"
LIMIT=24*1024*1024
def inspect(raw):
    from openpyxl import load_workbook
    book=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    try:
        out={"sha256":hashlib.sha256(raw).hexdigest(),"sheets":book.sheetnames,"headers":{},"source_rows":[]}
        for sheet in book:
            if "source" in sheet.title.lower():
                active=False
                for row in sheet.iter_rows(values_only=True):
                    vals=[str(v) if v is not None else "" for v in row]
                    if any(v.strip().lower() in ("greece","grc") for v in vals):
                        active=True
                        out["source_rows"].append(vals)
                    elif active:
                        if vals[0].strip(): active=False
                        else: out["source_rows"].append(vals)
            out["headers"][sheet.title]=[[str(v) if v is not None else "" for v in r] for r in sheet.iter_rows(min_row=1,max_row=3,values_only=True)]
        return out
    finally: book.close()
def main():
    req=urllib.request.Request(URL,headers={"User-Agent":"Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response:
        raw=response.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError("download exceeds budget")
    print("MADDISON_INSPECT="+json.dumps(inspect(raw),ensure_ascii=True))
if __name__=="__main__": main()
