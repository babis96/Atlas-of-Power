#!/usr/bin/env python3
"""Read-only bounded source verification; public links only, no scan redistribution."""
import hashlib,json,sys,urllib.request,urllib.error,urllib.parse,time
from pathlib import Path
from html.parser import HTMLParser
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        a,b=urllib.parse.urlsplit(req.full_url),urllib.parse.urlsplit(newurl)
        if b.scheme!="https" or a.hostname!=b.hostname:raise ValueError("unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
class Page(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.words=[]
    def handle_starttag(self,t,a):
        d=dict(a)
        if t=="a" and d.get("href"):self.links.append(d["href"])
    def handle_data(self,t):
        if t.strip():self.words.append(" ".join(t.split()))
def fetch(url,cap):
    with op.open(urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower public research/0.5"}),timeout=25) as f:
        b=f.read(cap+1)
        if len(b)>cap:raise ValueError("size cap")
        return b,f.headers.get_content_type()
def fingerprint(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),sha1=hashlib.sha1(b).hexdigest())
targets=[
("gounaris-1081","https://dspace.lib.ntua.gr/xmlui/bitstream/handle/123456789/1081/archimedes_1911_y12_0061_0068.pdf?isAllowed=y&sequence=1","pdf"),
("apollon-cover","https://pleias.library.upatras.gr/index.php/apollon/article/view/4838","html"),
("asmodaios-cover","https://pleias.library.upatras.gr/index.php/asmodaios/article/view/51848","html"),
("eranistis-cover","https://pleias.library.upatras.gr/index.php/eranistis/article/view/7623","html"),
("tixier-viewer","https://venizelosarchives.gr/show/18057","html")]
r=[];blocked=set()
for k,u,kind in targets:
    host=urllib.parse.urlsplit(u).hostname
    d=dict(key=k,url=u,state="pending")
    if host in blocked:
        d["state"]="skipped_after_access_denial";r.append(d);continue
    try:
        b,typ=fetch(u,16000000 if kind=="pdf" else 2000000)
        d.update(fingerprint=fingerprint(b),content_type=typ)
        if kind=="pdf":
            assert typ=="application/pdf" and b.startswith(b"%PDF-")
            d["state"]="public_pdf_fingerprinted_no_scan_redistribution"
        else:
            assert typ=="text/html";p=Page();p.feed(b.decode("utf-8",errors="replace"))
            links=[urllib.parse.urljoin(u,x) for x in p.links]
            d["rights_links"]=[x for x in links if "creativecommons.org/licenses" in x or "creativecommons.org/publicdomain" in x or "rightsstatements.org" in x][:20]
            d["pdf_or_viewer_links"]=[x for x in links if "/article/download/" in x or "/article/view/" in x or x.lower().endswith(".pdf")][:20]
            d["state"]="catalogue_only_rights_and_visual_review_pending"
    except urllib.error.HTTPError as e:
        d.update(state="http_failure_no_retry",http=e.code)
        if e.code in (401,403,429):blocked.add(host)
    except Exception as e:d.update(state="failure_no_retry",error_type=type(e).__name__)
    r.append(d);time.sleep(2)
(out/"report.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
print("TB056_SOURCE_FINGERPRINTS",json.dumps(r,ensure_ascii=False))
