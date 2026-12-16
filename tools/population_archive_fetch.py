"""Bounded Internet Archive discovery and public-domain OCR retrieval.
No paid API, no private addresses extracted, no automatic identity merging.
"""
import argparse, hashlib, json, time, urllib.request, urllib.parse
from pathlib import Path

def get(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent":"AtlasHistoricalResearch/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        raw = r.read(limit+1)
    if len(raw)>limit:
        raise ValueError("size limit")
    return raw

def run(out, pages=3, max_items=35):
    out.mkdir(parents=True, exist_ok=True)
    query='(title:(Greece OR Grece OR Griechenland OR Athens OR Piraeus) AND title:(directory OR annuaire OR guide OR commerce)) AND year:[1800 TO 1982]'
    docs=[]
    total=0
    for page in range(1,pages+1):
        params=urllib.parse.urlencode({"q":query,"fl[]":["identifier","title","year"],"sort[]":"identifier asc","rows":20,"page":page,"output":"json"},doseq=True)
        hits=json.loads(get("https://archive.org/advancedsearch.php?"+params,2000000))["response"]
        total=hits["numFound"]
        docs.extend(hits["docs"])
        if not hits["docs"] or len(docs)>=total: break
    report={"reported_hits":total,"pages_requested":pages,"items":[]}
    seen=set()
    for doc in docs:
        if len(report["items"])>=max_items: break
        ident=doc["identifier"]
        if ident in seen: continue
        seen.add(ident)
        item={"identifier":ident,"title":doc.get("title"),"year":doc.get("year"),"status":"metadata_only"}
        report["items"].append(item)
        try:
            time.sleep(1)
            meta=json.loads(get("https://archive.org/metadata/"+urllib.parse.quote(ident,safe=""),4000000))
            fields=meta.get("metadata",{})
            values=[fields.get("licenseurl",""),fields.get("rights","")]
            rights=[str(v).strip().lower() for field in values for v in (field if isinstance(field,list) else [field])]
            item["license"]=rights
            allowed={"public domain","public domain mark 1.0","cc0 1.0"}
            if not any(v in allowed or v.rstrip("/") in {"https://creativecommons.org/publicdomain/mark/1.0","http://creativecommons.org/publicdomain/mark/1.0","https://creativecommons.org/publicdomain/zero/1.0","http://creativecommons.org/publicdomain/zero/1.0"} for v in rights):
                item["status"]="rights_unverified"
                continue
            files=[f for f in meta.get("files",[]) if f["name"].endswith("_djvu.txt") and not f.get("private") and 0<int(f.get("size",0))<=8000000]
            if not files:
                item["status"]="ocr_missing"
                continue
            name=files[0]["name"]
            url="https://archive.org/download/"+urllib.parse.quote(ident,safe="")+"/"+urllib.parse.quote(name,safe="")
            raw=get(url,8000000)
            digest=hashlib.sha256(raw).hexdigest()
            (out/(digest+".txt")).write_bytes(raw)
            item.update(status="ocr_retrieved",url=url,sha256=digest,bytes=len(raw))
        except Exception as e:
            item.update(status="error",error=str(e))
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"items":len(report["items"]),"ocr_retrieved":sum(i["status"]=="ocr_retrieved" for i in report["items"]),"status_counts":{s:sum(i["status"]==s for i in report["items"]) for s in sorted({i["status"] for i in report["items"]})}}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--pages",type=int,default=3)
    p.add_argument("--max-items",type=int,default=35)
    a=p.parse_args()
    if not 1<=a.pages<=20 or not 1<=a.max_items<=200: p.error("invalid limits")
    run(a.out,a.pages,a.max_items)
