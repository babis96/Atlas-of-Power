#!/usr/bin/env python3
"""Bounded public source research. No retries on access restrictions; no scan redistribution."""
import json,urllib.request,urllib.parse,urllib.error,hashlib,time,sys,re
from pathlib import Path
from html.parser import HTMLParser
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl);old=urllib.parse.urlsplit(req.full_url)
        if u.scheme!='https' or u.hostname!=old.hostname:raise ValueError('unexpected redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe());report=[]
def get(key,url,limit=2000000,accept=None):
    d=dict(key=key,url=url,state='not_verified');report.append(d)
    try:
        headers={'User-Agent':'AtlasOfPower public research/0.5'}
        if accept:headers['Accept']=accept
        with op.open(urllib.request.Request(url,headers=headers),timeout=30) as f:
            d.update(http=f.status,content_type=f.headers.get_content_type());b=f.read(limit+1)
        if len(b)>limit:raise ValueError('size cap')
        d.update(size=len(b),sha256=hashlib.sha256(b).hexdigest(),state='retrieved')
        return b,d
    except urllib.error.HTTPError as e:d.update(http=e.code,state='http_failure_no_retry')
    except Exception as e:d.update(error_type=type(e).__name__,state='failure_no_retry')
    return None,d
# Official linked PDFs, already manually identified at the item pages. Fingerprints only.
targets={1073:('archimedes_1911_y12_0027_0036.pdf',1),1079:('archimedes_1911_y12_0050_0060.pdf',1),1085:('archimedes_1911_y12_0077_0084.pdf',2),1088:('archimedes_1911_y12_0089_0094.pdf',1),1093:('archimedes_1912_y12_0105_0108.pdf',2)}
for i,(name,seq) in targets.items():
    u=f'https://dspace.lib.ntua.gr/xmlui/bitstream/handle/123456789/{i}/{name}?isAllowed=y&sequence={seq}'
    b,d=get('gounaris-'+str(i),u,15*1024*1024,'application/pdf')
    if b is not None:d['state']='public_pdf_fingerprinted_no_scan_redistribution' if b.startswith(b'%PDF-') and d['content_type']=='application/pdf' else 'unexpected_content_stop'
    if d.get('http') in (401,403,429):break
    time.sleep(2)
# Discover real historical series through public IISH graph, not guesses of DOI.
q='SELECT DISTINCT ?s ?name ?license ?file WHERE { GRAPH <https://iisg.amsterdam/graph/dataverse> { ?s <https://schema.org/name> ?name ; <https://schema.org/license> ?license ; <https://schema.org/distribution> ?file . FILTER(REGEX(STR(?name), "real wage|inequality|tax revenue|government revenue|life expectancy|population density|state capacity|government expenditure", "i")) } } LIMIT 100'
u='https://api.druid.datalegend.net/datasets/IISG/iisg-kg/sparql?'+urllib.parse.urlencode({'query':q})
b,d=get('clio-rdf',u,1000000,'application/sparql-results+json')
if b is not None:
    try:
        j=json.loads(b);d['bindings']=len(j['results']['bindings']);(out/'clio-rdf.json').write_bytes(b);d['state']='metadata_only'
    except Exception:d['state']='unexpected_content_stop'
# Europeana aggregated data is discovery, not licence or ground-truth proof.
u='https://datasets-server.huggingface.co/rows?'+urllib.parse.urlencode({'dataset':'biglam/europeana_newspapers','config':'el','split':'train','offset':0,'length':10})
b,d=get('europeana-greek-discovery',u,4000000,'application/json')
if b is not None:
    try:
        j=json.loads(b);rows=[{k:x['row'].get(k) for k in ('title','date','language','issue_uri','item_iiif_url','id')} for x in j['rows']]
        (out/'europeana-candidates.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));d.update(state='metadata_only_rights_unverified',rows=len(rows))
    except Exception:d['state']='unexpected_content_stop'
# Retain a short, source-specific evidence excerpt; OCR is not a primary scan.
class Visible(HTMLParser):
    def __init__(self):super().__init__();self.parts=[];self.links=[];self.skip=0
    def handle_starttag(self,t,a):
        if t in ('script','style'):self.skip+=1
        if t=='a':self.links.append(dict(a).get('href',''))
    def handle_endtag(self,t):
        if t in ('script','style') and self.skip:self.skip-=1
    def handle_data(self,t):
        if not self.skip and t.strip():self.parts.append(' '.join(t.split()))
u='https://dfih.fr/issuers/2391/yearbook-ocr?source=annuaire_cac_1908'
b,d=get('dfih-2391-1908',u,3000000,'text/html')
if b is not None:
    h=Visible();h.feed(b.decode('utf-8',errors='replace'));lines=[]
    for p in h.parts:
        for m in re.finditer(r'Union Parisienne|Banque de Crédit Industriel|Siège social',p,re.I):
            lines.append(p[max(0,m.start()-80):min(len(p),m.end()+80)])
    d.update(state='ocr_evidence_not_scan_verified',evidence=lines[:8],yearbook_links=[urllib.parse.urljoin(u,x) for x in h.links if re.search(r'gallica|archive.org|annuaire|scan',x,re.I)][:30])
(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('TB048_SOURCES',json.dumps(report,ensure_ascii=False))
