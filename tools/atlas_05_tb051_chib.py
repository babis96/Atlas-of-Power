#!/usr/bin/env python3
"""Bounded public CHIB intake and official Clio alternate-format discovery."""
import json,hashlib,urllib.request,urllib.error,urllib.parse,sys,re,subprocess,struct,tempfile,time,zipfile,io
from pathlib import Path
from html.parser import HTMLParser
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
prior=json.loads(Path(sys.argv[2]).read_text())
class Page(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.words=[]
    def handle_starttag(self,t,a):
        if t=='a':self.links.append(dict(a).get('href',''))
    def handle_data(self,t):
        if t.strip():self.words.append(' '.join(t.split()))
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl);old=urllib.parse.urlsplit(req.full_url)
        if u.scheme!='https' or u.hostname.removeprefix('www.')!=old.hostname.removeprefix('www.'):raise ValueError('unexpected redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
def get(url,cap):
    with op.open(urllib.request.Request(url,headers={'User-Agent':'AtlasOfPower public research/0.5'}),timeout=20) as f:
        b=f.read(cap+1);assert len(b)<=cap
        return b,f.headers.get_content_type()
sys.path.insert(0,'tools')
from atlas_05_tb046_ocr_registry import norm
candidates=[('Ελληνική Διασπορά','Greek Diaspora','295','Μακεδονικό Πρακτορείο Ειδήσεων'),('Παναιγύπτια','Panaigyptia','548','Σύνδεσμος Αιγυπτιωτών Ελλήνων'),('Ελληνική Γνώμη','Elliniki Gnomi','248','Publishers of “Elliniki Gnomi”'),('Η Αγορά','I Agora','328','Centre Hellénique et Interculturel de Bruxelles'),('Ελευθερία','Eleftheria','450','Eleftheria Newspaper')]
report=[];pages=[]
for title,english,i,holder in candidates:
    item='https://chib-histoire.be/items/show/'+i
    d=dict(publication=title,catalogue=item,item=i,license='CC BY 4.0',license_url='https://creativecommons.org/licenses/by/4.0/',rights_holder=holder,state='not_verified')
    matches=[x for x in prior['labels']+prior['urls'] if any(re.search(r'(?<!\w)'+re.escape(norm(t))+r'(?!\w)',norm(x)) for t in (title,english))]
    if matches or item in prior['urls']:d.update(state='prior_match_stop',prior_matches=matches);report.append(d);continue
    try:
        html,typ=get(item,2000000);assert typ=='text/html'
        q=Page();q.feed(html.decode('utf-8',errors='replace'));visible=' '.join(q.words)
        assert 'Rights Holder' in visible and holder in visible and 'CC BY 4.0' in visible and 'No active rights holder identified' not in visible
        links=sorted(set(urllib.parse.urljoin(item,x) for x in q.links if x and urllib.parse.urlsplit(urllib.parse.urljoin(item,x)).hostname in ('chib-histoire.be','www.chib-histoire.be') and '/files/original/' in x and urllib.parse.urlsplit(x).path.lower().endswith('.pdf')))
        assert len(links)==1
        pdf=links[0];d['url']=pdf
        b,typ=get(pdf,20000000);assert typ=='application/pdf' and b.startswith(b'%PDF-')
        h1,h2=hashlib.sha1(b).hexdigest(),hashlib.sha256(b).hexdigest()
        if h1 in prior['hashes'] or h2 in prior['hashes']:d['state']='duplicate_pdf_stop';report.append(d);continue
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'source.pdf';f.write_bytes(b);dest=out/('image-'+i)
            subprocess.run(['pdftoppm','-f','1','-l','1','-scale-to-x','1024','-scale-to-y','-1','-singlefile','-png',str(f),str(dest)],check=True,timeout=45)
        img=dest.with_suffix('.png');im=img.read_bytes();sha1=hashlib.sha1(im).hexdigest();sha256=hashlib.sha256(im).hexdigest()
        assert im.startswith(b'\x89PNG\r\n\x1a\n')
        if set((sha1,sha256))&set(prior['hashes']) or any(x['sha256']==sha256 for x in pages):img.unlink();d['state']='duplicate_image_stop';report.append(d);continue
        d.update(state='retrieved_pending_visual_and_alias_review',file=img.name,path=img.name,source_sha1=h1,source_sha256=h2,sha1=sha1,sha256=sha256,dimensions=list(struct.unpack('>II',im[16:24])),metadata_sha256=hashlib.sha256(html).hexdigest(),pdf_page=1,domain='modern diaspora',attribution=title+' — '+holder+'; CHIBhistoire; rendered page 1; CC BY 4.0')
        pages.append(dict(d))
    except urllib.error.HTTPError as e:
        d.update(state='http_failure_no_retry',http=e.code)
        if e.code in (401,403,429):report.append(d);break
    except Exception as e:d.update(state='failure_no_retry',error_type=type(e).__name__)
    report.append(d);time.sleep(2)
(out/'images.json').write_text(json.dumps(dict(pages=pages,diagnostics=report,policy='No full PDF redistribution. Modern domain only; provisional visual/alias gate.'),ensure_ascii=False,indent=2))
print('TB051_CHIB',json.dumps(report,ensure_ascii=False))
