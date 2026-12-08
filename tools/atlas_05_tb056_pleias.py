#!/usr/bin/env python3
"""Candidate historical OCR intake; require article-specific license and retain separate share-alike attribution."""
import hashlib,json,sys,urllib.request,urllib.error,urllib.parse,subprocess,tempfile,time,re
from pathlib import Path
from html.parser import HTMLParser
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
reg=json.loads(Path("docs/atlas-05/ocr_reference_exclusion_registry_006.json").read_text())
assert (len(reg["artifact_images"]),len(reg["hashes"]),len(reg["manifest_sha256"]))==(55,157,16)
HOST="pleias.library.upatras.gr"
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl)
        if u.scheme!="https" or u.hostname!=HOST:raise ValueError("unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
def get(url,cap):
    u=urllib.parse.urlsplit(url);assert u.scheme=="https" and u.hostname==HOST
    with op.open(urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower public research/0.5"}),timeout=25) as f:
        b=f.read(cap+1);assert len(b)<=cap
        return b,f.headers.get_content_type()
def h(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),sha1=hashlib.sha1(b).hexdigest())
class Page(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.meta={};self.text=[];self.licenses=[]
    def handle_starttag(self,t,a):
        d=dict(a)
        if t=="meta" and d.get("name"):self.meta.setdefault(d["name"].casefold(),[]).append(d.get("content",""))
        if t=="a" and d.get("href"):
            self.links.append(d["href"])
            if "license" in d.get("rel","").casefold().split():self.licenses.append(d["href"])
    def handle_data(self,t):
        if t.strip():self.text.append(" ".join(t.split()))
def parse(b):
    p=Page();p.feed(b.decode("utf-8",errors="replace"));return p
def cc(s):return bool(re.search(r"https?://creativecommons.org/licenses/by-sa/4\.0/?(?:$|[?#])",s,re.I))
def is_link(s):return urllib.parse.urlsplit(s).scheme=="https" and urllib.parse.urlsplit(s).hostname==HOST
report=[];seen=set(reg["hashes"])
for journal,title,article,galley in [("apollon","Απόλλων","4838","4834"),("eranistis","Ευρωπαϊκός Ερανιστής","7623","7619")]:
    url=f"https://{HOST}/index.php/{journal}/article/view/{article}"
    d=dict(publication=title,article=article,catalogue=url,domain="historical polytonic candidate",state="pending")
    try:
        assert title.casefold() not in {x.casefold() for x in reg["labels"]} and url not in reg["urls"]
        b,typ=get(url,2000000);assert typ=="text/html";p=parse(b)
        visible=" ".join(p.text)
        rights=[v for k,values in p.meta.items() if k.startswith("dc.rights") for v in values]
        # Article-specific DC rights or rel=license plus an explicit work-level license declaration.
        text_work=any(x in visible.casefold() for x in ("this work is licensed under","το έργο αυτό","το παρόν έργο","αδειοδοτείται με","διατίθεται με άδεια"))
        exact_license=any(cc(x) for x in rights) or (any(cc(x) for x in p.licenses) and text_work)
        d.update(metadata=h(b),rights_metadata=rights,rel_license=p.licenses,work_declaration=text_work,authors=p.meta.get("citation_author",[]),article_titles=p.meta.get("citation_title",[]))
        if not exact_license:
            d["state"]="rights_gate_stop";report.append(d);continue
        d["license"]="CC BY-SA 4.0";d["license_url"]="https://creativecommons.org/licenses/by-sa/4.0/"
        vurl=url+"/"+galley
        assert vurl in [urllib.parse.urljoin(url,x) for x in p.links]
        data,typ=get(vurl,20000000)
        if typ=="text/html":
            v=parse(data);links=sorted(set(urllib.parse.urljoin(vurl,x) for x in v.links+v.meta.get("citation_pdf_url",[]) if x))
            downloads=[x for x in links if is_link(x) and f"/article/download/{article}/{galley}" in x]
            assert len(downloads)==1
            d["pdf_url"]=downloads[0];data,typ=get(downloads[0],20000000)
        else:d["pdf_url"]=vurl
        assert typ=="application/pdf" and data.startswith(b"%PDF-")
        ph=h(data);assert not {ph["sha1"],ph["sha256"]}&seen
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"source.pdf";p.write_bytes(data);dst=out/("cover-"+article)
            subprocess.run(["pdftoppm","-f","1","-l","1","-scale-to","1600","-singlefile","-png",str(p),str(dst)],check=True,timeout=45)
        image=dst.with_suffix(".png");ih=h(image.read_bytes());assert not {ih["sha1"],ih["sha256"]}&seen
        seen.update((ph["sha1"],ph["sha256"],ih["sha1"],ih["sha256"]))
        d.update(state="retrieved_pending_visual_and_alias_review",pdf_fingerprint=ph,image_fingerprint=ih,image=image.name,attribution=title+" — "+("; ".join(d["authors"]) or "cover, author not stated")+", Πλειάς, University of Patras Library; "+url+"; rendered first PDF page; CC BY-SA 4.0; derivatives remain CC BY-SA 4.0")
    except urllib.error.HTTPError as e:
        d.update(state="http_failure_no_retry",http=e.code);report.append(d)
        if e.code in (401,403,429):break
        continue
    except Exception as e:
        d.update(state="failure_no_retry",error_type=type(e).__name__)
        (out/("cover-"+article+".png")).unlink(missing_ok=True)
    report.append(d);time.sleep(2)
(out/"images.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("TB056_PLEIAS",json.dumps(report,ensure_ascii=False))
