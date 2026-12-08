#!/usr/bin/env python3
"""Public metadata only until file-specific checksum and licence evidence are available."""
import json,urllib.request,urllib.error,urllib.parse,hashlib,pathlib,time,sys,re
from html.parser import HTMLParser
out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl);old=urllib.parse.urlsplit(req.full_url)
        if u.scheme!='https' or u.hostname!=old.hostname:raise ValueError('unexpected redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
report=[]
def get(key,url,typ='json'):
    d=dict(key=key,url=url,state='not_verified')
    try:
        with op.open(urllib.request.Request(url,headers={'User-Agent':'AtlasOfPower public research/0.5','Accept':'application/json' if typ=='json' else 'text/html'}),timeout=30) as f:
            d.update(http=f.status,content_type=f.headers.get_content_type());b=f.read(2000001)
        assert len(b)<=2000000
        d.update(size=len(b),sha256=hashlib.sha256(b).hexdigest())
        if typ=='json':
            j=json.loads(b);(out/(key+'.json')).write_bytes(b);d['state']='metadata_retrieved';return j
        else:
            class Visible(HTMLParser):
                def __init__(self):super().__init__();self.parts=[];self.skip=0
                def handle_starttag(self,tag,attrs):
                    if tag in ('script','style'):self.skip+=1
                def handle_endtag(self,tag):
                    if tag in ('script','style') and self.skip:self.skip-=1
                def handle_data(self,t):
                    if not self.skip and t.strip():self.parts.append(' '.join(t.split()))
            p=Visible();p.feed(b.decode('utf-8'));txt='\n'.join(p.parts)
            if re.search(r'anubis|verify you are human|access denied',txt,re.I):d['state']='access_challenge_stop';return None
            # Retain short evidence lines, not full source pages.
            relevant=[line for line in p.parts if re.search(r'Juridical status|Listing information|Headquarters and Locations|Listed on|Société anonyme|Siège social',line,re.I)]
            d.update(state='html_retrieved',evidence=relevant[:30]);return d
    except urllib.error.HTTPError as e:d.update(http=e.code,state='http_failure_no_retry')
    except Exception as e:d.update(error_type=type(e).__name__,state='failure_no_retry')
    finally:report.append(d)
    return None
doi='10.34894/HW27BU'
dc=get('datacite','https://api.datacite.org/dois/'+doi)
ds=get('dataset','https://dataverse.nl/api/datasets/:persistentId/?'+urllib.parse.urlencode({'persistentId':'doi:'+doi}))
q='SELECT DISTINCT ?s ?p ?o WHERE { GRAPH <https://iisg.amsterdam/graph/dataverse> { VALUES ?s { <https://doi.org/10.34894/HW27BU> <https://doi.org/10.34894/HW27BU#file-576061> <https://doi.org/10.34894/HW27BU#file-576062> } ?s ?p ?o } } LIMIT 100'
rdf=get('rdf','https://api.druid.datalegend.net/datasets/IISG/iisg-kg/sparql?'+urllib.parse.urlencode({'query':q}))
if dc:
    a=dc['data']['attributes'];assert a['doi'].lower()==doi.lower()
    summary=dict(titles=a['titles'],rights=a.get('rightsList'),identifiers=a.get('identifiers'),descriptions=a.get('descriptions'))
else:summary={}
if ds and ds.get('status')=='OK':
    v=ds['data']['latestVersion'];summary['dataset_license']=v.get('license')
    summary['files']=[dict(id=f['dataFile']['id'],name=f['dataFile']['filename'],size=f['dataFile'].get('filesize'),checksum=f['dataFile'].get('checksum'),restricted=f.get('restricted')) for f in v['files'] if f['dataFile']['id'] in (576061,576062)]
# Verified source-local issuer descriptions only, not inferred links.
for i in (2256,2391):
    get('issuer-'+str(i),'https://dfih.fr/issuers/'+str(i),'html');time.sleep(2)
(out/'report.json').write_text(json.dumps(dict(diagnostics=report,clio=summary,policy='No file acquisition without verified checksum and licence; no bypass; issuer evidence not ownership.'),ensure_ascii=False,indent=2))
print('TB047_SOURCE',json.dumps(dict(diagnostics=report,clio=summary),ensure_ascii=False))
