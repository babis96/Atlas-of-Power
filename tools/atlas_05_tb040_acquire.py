#!/usr/bin/env python3
"""Read-only, bounded acquisition for TB040. No search publication or OCR on holdouts."""
import json,re,time,hashlib,pathlib,urllib.parse,datetime,sys
import requests
from bs4 import BeautifulSoup
P=pathlib.Path
OUT=P(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=True)
S=requests.Session();S.headers.update({"User-Agent":"AtlasOfPower research collector/0.5 (https://github.com/babis96/Atlas-of-Power; historical data research)"})
def get(url,params=None):
    r=S.get(url,params=params,timeout=(8,18))
    if r.status_code in (401,403,429):raise PermissionError(f"HTTP {r.status_code} {url}")
    r.raise_for_status()
    return r
def write(name,d): (OUT/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def parse_person(pid,html):
    soup=BeautifulSoup(html,"html.parser");rows=[];unparsed=[];seen=set()
    for li in soup.select("li"):
        raw=re.sub(r"\s+"," ",li.get_text(" ",strip=True)).strip()
        if not raw.startswith("From "):continue
        links=[a for a in li.select("a[href]") if re.fullmatch(r"/issuers/\d+/?",urllib.parse.urlparse(urllib.parse.urljoin(f"https://dfih.fr/persons/{pid}",a["href"])).path) and urllib.parse.urlparse(urllib.parse.urljoin(f"https://dfih.fr/persons/{pid}",a["href"])).netloc=="dfih.fr"]
        m=re.fullmatch(r"From\s+(\d{4}-\d{2}-\d{2})\s+to\s+(\d{4}-\d{2}-\d{2})\s*,\s*(.+?)\s+of\s+(.+)",raw)
        if not m or len(links)!=1 or re.sub(r"\s+"," ",links[0].get_text(" ",strip=True))!=m[4]:
            unparsed.append(raw);continue
        a,b,role,label=m.groups()
        if datetime.date.fromisoformat(a)>datetime.date.fromisoformat(b):raise ValueError("invalid interval")
        issuer=int(urllib.parse.urlparse(urllib.parse.urljoin(f"https://dfih.fr/persons/{pid}",links[0]["href"])).path.rstrip("/").split("/")[-1]);key=(pid,issuer,a,b,role)
        if key in seen:raise ValueError("duplicate exact source relation")
        seen.add(key);rows.append(dict(person_id=pid,issuer_id=issuer,start=a,end=b,role=role,issuer_label=label,source=f"https://dfih.fr/persons/{pid}",issuer_url=f"https://dfih.fr/issuers/{issuer}",scope="DFIH displayed yearbook coverage, not independently verified tenure or ownership"))
    return rows,unparsed
def dfih():
    prior=json.loads(P("docs/atlas-05/dfih_greek_financial_links.json").read_text())
    ids=sorted({x["target_id"] for x in prior["rows"] if x["kind"]=="person_catalogue_role"})
    assert len(ids)==231
    priority=[43011,53556,63950,55776,55774,58766,58597]
    ordered=priority+[x for x in ids if x not in priority]
    assert set(ordered)==set(ids)
    rows=[];pages=[];fail=[];stopped=False
    for pid in ordered[:32]:
        url=f"https://dfih.fr/persons/{pid}"
        try:
            r=get(url)
            if urllib.parse.urlparse(r.url).netloc!="dfih.fr" or urllib.parse.urlparse(r.url).path!=f"/persons/{pid}":raise ValueError("unexpected URL")
            html=r.content.decode("utf-8",errors="strict")
            found,unparsed=parse_person(pid,html)
            if not found or unparsed:
                sample=BeautifulSoup(html,"html.parser").select("li")
                evidence=[str(li)[:1800] for li in sample if li.get_text(" ",strip=True).startswith("From ")][:3]
                write(f"parser-diagnostic-{pid}.json",dict(person=pid,raw_samples=evidence,unparsed=unparsed[:3]))
                raise ValueError(f"empty or unparsed relations: {len(found)}/{len(unparsed)}")
            rows.extend(found);pages.append(dict(person_id=pid,count=len(found),sha256=hashlib.sha256(r.content).hexdigest()))
        except PermissionError as e:fail.append(dict(person_id=pid,error=str(e)));stopped=True;break
        except Exception as e:
            fail.append(dict(person_id=pid,error=str(e)))
            if "empty or unparsed" in str(e):break
        time.sleep(1.0)
    write("dfih-dated-staged.json",dict(schema=1,rights="https://dfih.fr/use",rows=rows,pages=pages,failures=fail,stopped_for_access=stopped,requested=ordered[:32],remaining=ordered[32:]))
    print("TB040_DFIH",len(pages),len(rows),len(fail),stopped)
    assert rows and len({(x["person_id"],x["issuer_id"],x["start"],x["end"],x["role"]) for x in rows})==len(rows)
def commons():
    files=["Eλληνικός Τηλέγραφος 107 φ456.jpg","Aνεξάρτητος Εφημερίς της Ελλάδος.png","Ethniki Efimeris 1832 April 17.jpg","Εφημερίδα Ελληνικός Τηλέγραφος φ.31.jpg","Ayine Thessaloniki Newspaper 1875-11-14.jpg","Εμπρός 1896-11-25 fragment.png"]
    if sys.argv[1]=="commons_fresh":files=["Athena newspaper 24 Feb 1832 Issue 3 first page.jpg","Akropolis newspaper 1883 12 31.jpg","Hugo-Death-Kleiw.jpg","Nea Ellas Newspaper 1914.jpg","SKRIP newspaper.png"]
    pages=[];fail=[]
    for i,name in enumerate(files):
        try:
            r=get("https://commons.wikimedia.org/w/api.php",dict(action="query",titles="File:"+name,prop="imageinfo",iiprop="url|size|sha1|extmetadata|mime",format="json",formatversion=2))
            info=r.json()["query"]["pages"][0]["imageinfo"][0];meta=info["extmetadata"]
            licence=meta.get("LicenseShortName",{}).get("value","");usage=meta.get("UsageTerms",{}).get("value","")
            if licence not in ("CC0","Public domain","PDM","CC0 1.0") and usage not in ("Public domain","Creative Commons CC0 1.0 Universal Public Domain Dedication"):raise ValueError("license not in conservative allowlist: "+licence+" "+usage)
            if urllib.parse.urlparse(info["url"]).netloc!="upload.wikimedia.org" or info["size"]>15000000 or info["mime"] not in ("image/jpeg","image/png"):raise ValueError("invalid media metadata")
            raw=get(info["url"]).content
            h=hashlib.sha1(raw).hexdigest();base36="";v=int(h,16)
            while v:v,k=divmod(v,36);base36="0123456789abcdefghijklmnopqrstuvwxyz"[k]+base36
            if len(raw)!=info["size"] or info["sha1"] not in (h,base36.zfill(31),base36):raise ValueError("image checksum mismatch")
            path=f"sample-{i:02d}."+("jpg" if info["mime"]=="image/jpeg" else "png");(OUT/path).write_bytes(raw)
            pages.append(dict(file=name,path=path,url=info["url"],catalogue=info["descriptionurl"],license=licence,usage=usage,sha1=h,sha256=hashlib.sha256(raw).hexdigest(),size=[info["width"],info["height"]],state="image_acquired_no_transcription_no_ocr"))
        except PermissionError as e:fail.append(dict(file=name,error=str(e)));break
        except Exception as e:fail.append(dict(file=name,error=str(e)))
        time.sleep(1.0)
    write("ocr-images.json",dict(schema=1,pages=pages,failures=fail,policy="No OCR before visual reference freeze and prior sample comparison"))
    print("TB040_IMAGES",len(pages),len(fail))
    assert pages
if __name__=="__main__":
    if sys.argv[1]=="dfih":dfih()
    elif sys.argv[1] in ("commons","commons_fresh"):commons()
    else:raise ValueError("invalid mode")
