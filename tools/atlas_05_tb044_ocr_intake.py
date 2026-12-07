#!/usr/bin/env python3
"""TB044 image intake: new publication candidates only; no OCR or reference fitting."""
import hashlib,json,time,sys
from pathlib import Path
from urllib.parse import urlparse
from atlas_05_tb040_acquire import get
FILES=[
("Φάρος της Μακεδονίας","Faros Tis Makedonias 29 November 1887.jpg"),
("Φάρος της Θεσσαλονίκης","Faros tis Tessalonikis 01.jpg"),
("Φάρος της Θεσσαλονίκης","Faros tis Tessalonikis 02.jpg"),
("Ελληνικά Χρονικά","Ellinika chronika.jpg"),
("Νέα Εστία","NEA ESTIA issue no1 15 April 1927.jpg"),
("Αθήναι","Αθήναι φύλλο 5147.pdf"),
("Εφημερίς Αθηνών","Εφημερίς Αθηνών.jpg")
]
def main(first,fresh,previous,last,latest,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    used=set()
    for folder in (first,fresh):
        a=json.loads((Path(folder)/"ocr-images.json").read_text())
        used.update(x["sha1"] for x in a["pages"])
    used.update(x["sha1"] for x in json.loads((Path(previous)/"images.json").read_text())["pages"])
    used.update(x["sha1"] for x in json.loads((Path(last)/"images.json").read_text())["pages"])
    used.update(x["sha1"] for x in json.loads((Path(latest)/"images.json").read_text())["pages"])
    for p in Path("docs/atlas-05").glob("*.json"):
        if any(s in p.name for s in ("reference","holdout","frozen-split")):
            import re
            used.update(re.findall(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])",p.read_text()))
    pages=[];fail=[]
    for i,(pub,name) in enumerate(FILES):
        try:
            r=get("https://commons.wikimedia.org/w/api.php",dict(action="query",titles="File:"+name,prop="imageinfo",iiprop="url|size|sha1|extmetadata|mime",format="json",formatversion=2))
            info=r.json()["query"]["pages"][0]["imageinfo"][0];meta=info["extmetadata"]
            lic=meta.get("LicenseShortName",{}).get("value","");usage=meta.get("UsageTerms",{}).get("value","")
            if lic not in ("CC0","Public domain","PDM","CC0 1.0") and usage not in ("Public domain","Creative Commons CC0 1.0 Universal Public Domain Dedication"):raise ValueError("licence not in allowlist: "+lic+" "+usage)
            assert urlparse(info["url"]).netloc=="upload.wikimedia.org" and 0<info["size"]<=15000000 and info["mime"] in ("image/jpeg","image/png","application/pdf")
            b=get(info["url"]).content;sha=hashlib.sha1(b).hexdigest();base36="";v=int(sha,16)
            while v:v,k=divmod(v,36);base36="0123456789abcdefghijklmnopqrstuvwxyz"[k]+base36
            assert len(b)==info["size"] and info["sha1"] in (sha,base36,base36.zfill(31))
            if sha in used:raise ValueError("prior or duplicate SHA1")
            used.add(sha)
            nameout=f"image-{i:02d}."+("jpg" if info["mime"]=="image/jpeg" else "pdf" if info["mime"]=="application/pdf" else "png");(out/nameout).write_bytes(b)
            pages.append(dict(publication=pub,file=name,path=nameout,url=info["url"],catalogue=info["descriptionurl"],sha1=sha,sha256=hashlib.sha256(b).hexdigest(),license=lic,usage=usage,size=[info["width"],info["height"]],mime=info["mime"],state="unscored_pending_visual_reference"))
        except PermissionError as e:fail.append(dict(file=name,error=str(e)));break
        except Exception as e:fail.append(dict(file=name,error=repr(e)))
        time.sleep(1.5)
    (out/"images.json").write_text(json.dumps(dict(schema=1,pages=pages,failures=fail,policy="No OCR yet. Group by publication, assign calibration and untouched holdout only after visual review."),ensure_ascii=False,indent=2))
    print("TB044_IMAGES",len(pages),len(fail));assert pages
if __name__=="__main__":main(*sys.argv[1:])
