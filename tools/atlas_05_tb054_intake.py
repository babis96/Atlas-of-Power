#!/usr/bin/env python3
"""Public bounded intake; retain only masthead crops and non-content diagnostics."""
import hashlib,io,json,re,sys,time,urllib.request,urllib.error,urllib.parse,zipfile
from pathlib import Path
from html.parser import HTMLParser
from PIL import Image
from openpyxl import load_workbook
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True)
R=json.loads(Path("docs/atlas-05/ocr_reference_exclusion_registry_005.json").read_text())
assert (len(R["artifact_images"]),len(R["hashes"]),len(R["manifest_sha256"]))==(52,139,15)
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        old=urllib.parse.urlsplit(req.full_url);new=urllib.parse.urlsplit(newurl)
        if new.scheme!="https" or new.hostname.removeprefix("www.")!=old.hostname.removeprefix("www."):raise ValueError("unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
def get(url,cap):
    with op.open(urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower public research/0.5"}),timeout=30) as f:
        b=f.read(cap+1)
        if len(b)>cap:raise ValueError("size limit")
        return b,f.headers.get_content_type()
def hashes(b):return {"sha1":hashlib.sha1(b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)}
class Page(HTMLParser):
    def __init__(self):super().__init__();self.words=[];self.links=[]
    def handle_data(self,t):
        if t.strip():self.words.append(" ".join(t.split()))
    def handle_starttag(self,t,a):
        if t=="a":self.links.append(dict(a).get("href",""))
def chib():
    # Coordinates on the official 565x800 preview. 335 is intentionally partial:
    # stamp intrudes into the Greek masthead; no address/postal data retained.
    specs=[("335","Νίκανδρος","Ελληνική Κοινότητα Λιέγης","BE_CHIB_COLL01_S02_SS10_D01",(57,15,414,119),"partial_masthead_not_holdout"),
           ("451","Ο Προμηθέας","Hellenic Cultural Center Inc","BE_CHIB_COLL01_S02_SS17_D01",(130,39,560,136),"candidate_masthead"),
           ("331","Τα Νέα της Ελληνικής Κοινότητας Βρυξελλών","Ελληνική Κοινότητα Βρυξελλών","BE_CHIB_COLL01_S02_SS09_D01",(75,47,499,117),"candidate_masthead")]
    report=[];seen=set(R["hashes"])
    for i,title,holder,key,box,scope in specs:
        item="https://chib-histoire.be/items/show/"+i
        d=dict(item=i,title=title,holder=holder,catalogue=item,scope=scope,state="pending")
        try:
            assert item not in R["urls"] and not any(title.casefold() in x.casefold() for x in R["labels"])
            html,typ=get(item,2000000);assert typ=="text/html"
            q=Page();q.feed(html.decode("utf-8",errors="replace"));visible=" ".join(q.words)
            assert "Rights Holder" in visible and holder in visible and "CC BY 4.0" in visible and "No active rights holder identified" not in visible
            pdf="https://chib-histoire.be/files/original/4/"+i+"/"+key+".pdf"
            assert pdf in [urllib.parse.urljoin(item,x) for x in q.links if x]
            source,typ=get(pdf,20000000);assert typ=="application/pdf" and source.startswith(b"%PDF-")
            jpg="https://chib-histoire.be/files/fullsize/4/"+i+"/"+key+".jpg"
            raw,typ=get(jpg,10000000);assert typ=="image/jpeg"
            ph=hashes(source);jh=hashes(raw);assert not ({ph["sha1"],ph["sha256"],jh["sha1"],jh["sha256"]}&seen)
            im=Image.open(io.BytesIO(raw));im.load();w,h=im.size
            assert abs(w/h-565/800)<.02
            coords=tuple(round(v*(w/565 if n%2==0 else h/800)) for n,v in enumerate(box))
            crop=im.crop(coords);buf=io.BytesIO();crop.save(buf,format="PNG");b=buf.getvalue();ch=hashes(b)
            assert not ({ch["sha1"],ch["sha256"]}&seen)
            seen.update([ph["sha1"],ph["sha256"],jh["sha1"],jh["sha256"],ch["sha1"],ch["sha256"]])
            (OUT/("crop-"+i+".png")).write_bytes(b)
            d.update(state="retrieved_pending_visual_review",pdf=pdf,preview=jpg,pdf_fingerprint=ph,preview_fingerprint=jh,crop_fingerprint=ch,crop_box=coords,preview_size=[w,h],license="CC BY 4.0",attribution=title+" — "+holder+"; CHIBhistoire; CC BY 4.0; cropped first-page preview")
        except urllib.error.HTTPError as e:
            d.update(state="http_failure_no_retry",http=e.code)
            report.append(d)
            if e.code in (401,403,429):break
            continue
        except Exception as e:d.update(state="failure_no_retry",error_type=type(e).__name__)
        report.append(d);time.sleep(2)
    (OUT/"chib.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("TB054_CHIB",json.dumps(report,ensure_ascii=False))
def wiid():
    url="https://www.wider.unu.edu/sites/default/files/WIID/WIID-08SEP2026.xlsx"
    d=dict(url=url,doi="10.35188/UNU-WIDER/WIID-080926",state="pending",rights="not certified; no raw data exported")
    try:
        b,typ=get(url,25000000);d.update(fingerprint=hashes(b),content_type=typ)
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            assert "[Content_Types].xml" in z.namelist() and "xl/workbook.xml" in z.namelist()
            assert sum(x.file_size for x in z.infolist())<250000000
        wb=load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        sheets=[]
        for ws in wb:
            it=ws.iter_rows(values_only=True)
            head=next(it,());names=[str(x or "").strip().casefold() for x in head]
            country=next((i for i,x in enumerate(names) if x in ("country","countryname","country name","country_name")),None)
            year=next((i for i,x in enumerate(names) if x=="year"),None)
            if country is None or year is None:continue
            count=0;years=set()
            for row in it:
                if len(row)>max(country,year) and str(row[country]).strip().casefold()=="greece":
                    count+=1
                    if isinstance(row[year],int):years.add(row[year])
            sheets.append(dict(sheet=ws.title,headers=names,greek_rows=count,distinct_years=len(years),min_year=min(years,default=None),max_year=max(years,default=None)))
        wb.close();d.update(state="retrieved_metadata_only_no_import",sheets=sheets)
    except urllib.error.HTTPError as e:d.update(state="http_failure_no_retry",http=e.code)
    except Exception as e:d.update(state="failure_no_retry",error_type=type(e).__name__)
    (OUT/"wiid.json").write_text(json.dumps(d,indent=2))
    print("TB054_WIID",json.dumps(d))
if __name__=="__main__":
    if sys.argv[2]=="chib":chib()
    elif sys.argv[2]=="wiid":wiid()
    else:raise ValueError("mode")
