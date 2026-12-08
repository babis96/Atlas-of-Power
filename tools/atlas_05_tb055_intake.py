#!/usr/bin/env python3
"""Bounded public catalogue acquisition; no restricted content or alternate access bypass."""
import hashlib,json,re,sys,time,urllib.request,urllib.error,urllib.parse,subprocess,tempfile
from pathlib import Path
from html.parser import HTMLParser
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
registry=json.loads(Path("docs/atlas-05/ocr_reference_exclusion_registry_006.json").read_text())
assert (len(registry["artifact_images"]),len(registry["hashes"]),len(registry["manifest_sha256"]))==(55,157,16)
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        old=urllib.parse.urlsplit(req.full_url);new=urllib.parse.urlsplit(newurl)
        if new.scheme!="https" or new.hostname!=old.hostname:raise ValueError("unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
def get(url,cap):
    with op.open(urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower public research/0.5"}),timeout=15) as f:
        b=f.read(cap+1)
        if len(b)>cap:raise ValueError("size_limit")
        return b,f.headers.get_content_type()
def h(b):return dict(bytes=len(b),sha1=hashlib.sha1(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
class Links(HTMLParser):
    def __init__(self):super().__init__();self.urls=[];self.words=[]
    def handle_starttag(self,t,a):
        d=dict(a)
        for k in ("href","src","data-src","data-href"):
            if d.get(k):self.urls.append(d[k])
    def handle_data(self,t):
        if t.strip():self.words.append(" ".join(t.split()))
def walk(x):
    if isinstance(x,str):yield x
    elif isinstance(x,list):
        for v in x:yield from walk(v)
    elif isinstance(x,dict):
        for v in x.values():yield from walk(v)
def valid(u,host):
    p=urllib.parse.urlsplit(u)
    return p.scheme=="https" and p.hostname==host and not p.username and not p.password
report=[]
for id,title,year in [("11240","Καρτερία",1878),("10002","Η Ελπίς",1852),("11791","Κάιρον",1889),("8966","Ώρα",1877)]:
    cat="https://www.searchculture.gr/aggregator/edm/amorgos_rep/000159-"+id+"?language=en"
    src="https://amorgoslib.repository.gr/jsonitems/"+id
    d=dict(id=id,title=title,year=year,catalogue=cat,source=src,domain="historical polytonic candidate",rights="CC0 per SearchCulture item-level record",state="pending")
    try:
        # Distinct candidate, known-title and source exclusion; alias review still required.
        assert title.casefold() not in {x.casefold() for x in registry["labels"]}
        assert not any(id in x and "amorgos" in x for x in registry["urls"])
        b,typ=get(src,3000000);d.update(metadata=h(b),content_type=typ)
        if typ=="application/pdf" and b.startswith(b"%PDF-"):
            pdf=b;d["pdf_url"]=src
        else:
            if typ=="text/html":
                q=Links();q.feed(b.decode("utf-8",errors="replace"));values=q.urls
            else:
                j=json.loads(b);values=list(walk(j));d["metadata_keys"]=list(j)[:40] if isinstance(j,dict) else []
            urls=sorted(set(urllib.parse.urljoin(src,u) for u in values if isinstance(u,str) and len(u)<1000 and not any(c.isspace() for c in u) and urllib.parse.urlsplit(u).path.lower().endswith(".pdf") and valid(urllib.parse.urljoin(src,u),"amorgoslib.repository.gr")))
            d["pdf_candidates"]=urls[:12]
            if len(urls)!=1:
                d["state"]="metadata_only_no_unique_pdf";report.append(d);continue
            pdf,pt=get(urls[0],20000000)
            assert pt=="application/pdf" and pdf.startswith(b"%PDF-")
            d["pdf_url"]=urls[0]
        fingerprint=h(pdf)
        assert not {fingerprint["sha1"],fingerprint["sha256"]}&set(registry["hashes"])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"source.pdf";p.write_bytes(pdf)
            dest=out/("page-"+id)
            subprocess.run(["pdftoppm","-f","1","-l","1","-scale-to","1600","-singlefile","-png",str(p),str(dest)],check=True,timeout=45)
        img=dest.with_suffix(".png");ih=h(img.read_bytes());assert not {ih["sha1"],ih["sha256"]}&set(registry["hashes"])
        d.update(state="retrieved_pending_visual_alias_review",pdf_fingerprint=fingerprint,image_fingerprint=ih,image=img.name)
    except urllib.error.HTTPError as e:
        d.update(state="http_failure_no_retry",http=e.code);report.append(d)
        if e.code in (401,403,429):break
        continue
    except Exception as e:d.update(state="failure_no_retry",error_type=type(e).__name__)
    report.append(d);time.sleep(2)
(out/"historical.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("TB055_HISTORICAL",json.dumps(report,ensure_ascii=False))
# Only metadata and official asset link counts; do not retain archival pages before rights review.
arch=[]
for id in ("48569","13965","18057"):
    u="https://venizelosarchives.gr/show/"+id;d=dict(id=id,url=u,state="pending")
    try:
        b,typ=get(u,3000000);d.update(metadata=h(b),content_type=typ)
        q=Links();q.feed(b.decode("utf-8",errors="replace"))
        assets=sorted(set(urllib.parse.urljoin(u,v) for v in q.urls if valid(urllib.parse.urljoin(u,v),"venizelosarchives.gr") and urllib.parse.urlsplit(v).path.lower().endswith((".pdf",".jpg",".jpeg",".tif",".tiff",".png"))))
        d.update(state="catalogue_only_rights_pending",asset_link_count=len(assets),asset_links=assets[:30])
    except urllib.error.HTTPError as e:
        d.update(state="http_failure_no_retry",http=e.code);arch.append(d)
        if e.code in (401,403,429):break
        continue
    except Exception as e:d.update(state="failure_no_retry",error_type=type(e).__name__)
    arch.append(d);time.sleep(2)
(out/"venizelos.json").write_text(json.dumps(arch,ensure_ascii=False,indent=2))
print("TB055_ARCHIVE",json.dumps(arch,ensure_ascii=False))
