#!/usr/bin/env python3
"""TB049: bounded public metadata discovery; no access bypass, no images without licence."""
import json,urllib.request,urllib.parse,urllib.error,hashlib,time,sys,xml.etree.ElementTree as ET
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
report=[]
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl);old=urllib.parse.urlsplit(req.full_url)
        if u.scheme!='https' or u.hostname!=old.hostname:raise ValueError('unexpected redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
blocked=set()
def get(key,url,typ='json'):
    host=urllib.parse.urlsplit(url).hostname
    d=dict(key=key,url=url,state='not_verified');report.append(d)
    if host in blocked:d['state']='previous_access_limit_stop';return None
    try:
        accept={'json':'application/json','rdf':'application/rdf+xml'}[typ]
        with op.open(urllib.request.Request(url,headers={'Accept':accept,'User-Agent':'AtlasOfPower public research metadata/0.5'}),timeout=15) as f:
            d.update(http=f.status,content_type=f.headers.get_content_type());b=f.read(2000001)
        assert len(b)<=2000000
        j=json.loads(b) if typ=='json' else ET.fromstring(b)
        (out/(key+('.json' if typ=='json' else '.rdf'))).write_bytes(b)
        d.update(state='metadata_retrieved',sha256=hashlib.sha256(b).hexdigest(),size=len(b))
        return j
    except urllib.error.HTTPError as e:
        d.update(http=e.code,state='http_failure_no_retry')
        if e.code in (401,403,429):blocked.add(host)
    except Exception as e:d.update(error_type=type(e).__name__,state='failure_no_retry')
    finally:time.sleep(2)
    return None
pairs=[('H4HNSX',[575947,575948]),('UFVNXT',[575962,575963]),('YKCEZS',[575900,575901]),('AFNO6I',[575910,575911]),('QJRBX9',[575974,575975]),('RFRR6D',[576043,576044])]
summaries=[]
for suffix,ids in pairs:
    doi='10.34894/'+suffix
    dc=get(suffix+'-datacite','https://api.datacite.org/dois/'+doi)
    ds=get(suffix+'-dataset','https://dataverse.nl/api/datasets/:persistentId/?'+urllib.parse.urlencode({'persistentId':'doi:'+doi}))
    d=dict(doi=doi,expected_file_ids=ids,state='metadata_only')
    if dc:
        a=dc['data']['attributes'];assert a['doi'].lower()==doi.lower()
        d.update(title=a['titles'][0]['title'],datacite_cc0=any(r.get('rightsIdentifier','').lower()=='cc0-1.0' for r in a.get('rightsList',[])))
    if ds and ds.get('status')=='OK':
        v=ds['data']['latestVersion'];d['license']=v.get('license')
        d['files']=[dict(id=f['dataFile']['id'],name=f['dataFile']['filename'],size=f['dataFile'].get('filesize'),checksum=f['dataFile'].get('checksum'),restricted=f.get('restricted')) for f in v['files']]
        d['file_gate']=d.get('datacite_cc0',False) and v.get('license',{}).get('rightsIdentifier','').lower()=='cc0-1.0' and set(ids)=={f['id'] for f in d['files']} and all(f['restricted'] is False and f['checksum'] for f in d['files'])
    summaries.append(d)
onb=[]
for ident in ('eph17910114','eph17920824'):
    rdf=get(ident+'-rdf','https://data.onb.ac.at/ANNO/'+ident+'.rdf','rdf')
    m=get(ident+'-manifest','https://iiif.onb.ac.at/presentation/ANNO/'+ident+'/manifest')
    d=dict(id=ident,policy='No image retrieval: general SACHA licence NoC-NC; item terms require review. Same publication family.')
    if rdf is not None:d['rights_values']=[{'tag':x.tag,'text':x.text,'attributes':x.attrib} for x in rdf.iter() if any(k in x.tag.lower() for k in ('rights','license'))]
    if m:
        d.update(label=m.get('label'),license=m.get('license'),rights=m.get('rights'),canvases=[{'id':c.get('@id',c.get('id')),'label':c.get('label'),'images':[x.get('resource',{}).get('@id') for x in c.get('images',[])]} for seq in m.get('sequences',[]) for c in seq.get('canvases',[])])
    onb.append(d)
(out/'report.json').write_text(json.dumps(dict(diagnostics=report,clio=summaries,onb=onb),ensure_ascii=False,indent=2))
print('TB049_METADATA',json.dumps(dict(clio=summaries,onb=onb),ensure_ascii=False))
