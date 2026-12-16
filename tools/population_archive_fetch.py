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

def run(out):
    out.mkdir(parents=True, exist_ok=True)
    query='(title:(Greece OR Grece OR Griechenland OR Athens OR Piraeus) AND title:(directory OR annuaire OR guide OR commerce)) AND year:[1800 TO 1982]'
    params=urllib.parse.urlencode({"q":query,"fl[]":["identifier","title","year"],"rows":50,"page":1,"output":"json"},doseq=True)
    hits=json.loads(get("https://archive.org/advancedsearch.php?"+params,2000000))["response"]
    report={"reported_hits":hits["numFound"],"items":[]}
    seen=set()
    for doc in hits["docs"][:20]:
        ident=doc["identifier"]
        if ident in seen: continue
        seen.add(ident)
        item={"identifier":ident,"title":doc.get("title"),"status":"metadata_only"}
        report["items"].append(item)
        try:
            time.sleep(1)
            meta=json.loads(get("https://archive.org/metadata/"+urllib.parse.quote(ident,safe=""),4000000))
            rights=str(meta.get("metadata",{}).get("licenseurl","")).lower()
            item["license"]=rights
            if not any(rights.startswith(x) for x in ("https://creativecommons.org/publicdomain/","http://creativecommons.org/publicdomain/")):
                item["status"]="rights_unverified"
                continue
            files=[f for f in meta.get("files",[]) if f["name"].endswith("_djvu.txt") and not f.get("private") and 0<int(f.get("size",0))<=8000000]
            if not files: continue
            name=files[0]["name"]
            url="https://archive.org/download/"+urllib.parse.quote(ident,safe="")+"/"+urllib.parse.quote(name,safe="")
            raw=get(url,8000000)
            digest=hashlib.sha256(raw).hexdigest()
            (out/(digest+".txt")).write_bytes(raw)
            item.update(status="ocr_retrieved",url=url,sha256=digest,bytes=len(raw))
        except Exception as e:
            item.update(status="error",error=str(e))
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"items":len(report["items"]),"ocr_retrieved":sum(i["status"]=="ocr_retrieved" for i in report["items"])}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
