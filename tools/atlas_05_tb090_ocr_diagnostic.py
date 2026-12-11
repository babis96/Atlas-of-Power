#!/usr/bin/env python3
"""Public DSpace item/bundle acquisition, no provider OCR or public scan export."""
import urllib.request,urllib.parse,hashlib,json,re,subprocess
from pathlib import Path
from atlas_05_tb047_publication import read,write,A,digest
O=Path('/tmp/tb090/report');O.mkdir(parents=True,exist_ok=True)
T=Path('/tmp/tb090/private');T.mkdir(parents=True,exist_ok=True)
c=read(A/'tb090-press-candidates.json')['ocr'];root=c['api'];reg=read(A/'ocr_reference_exclusion_registry_015.json');assert len(reg['hashes'])==726
prior=set(reg['hashes'])
out=dict(schema=1,source=c['catalogue'],item=c['item'],handle=c['handle'],registry_sha256=digest(A/'ocr_reference_exclusion_registry_015.json'),registry_count=len(prior),requests=[],rights=[],files=[],independent_holdout=False,provider_ocr_used=False,reference_frozen=False,policy='No provider text extraction, OCR execution or scan export. Public metadata rights fields and fingerprints only. Catalogue OCR previously exposed to assistant; visually isolated reference reviewer required.')
def get(u,cap):
    p=urllib.parse.urlsplit(u);assert p.scheme=='https' and p.hostname=='digitallibrary.parliament.gr' and p.path.startswith('/newspapers/api/') and not p.username
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Atlas-of-Power public historical research/1.0','Accept':'*/*'}),timeout=15) as f:
            assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname==p.hostname
            b=f.read(cap+1);assert len(b)<=cap
            out['requests'].append(dict(url=u,status=200,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
            return b
    except Exception as e:
        out['requests'].append(dict(url=u,error=type(e).__name__+': '+str(e)[:150]));raise
def j(u):return json.loads(get(u,8*1024*1024))
def uuid(x):
    v=x.get('uuid') or x.get('id');assert re.fullmatch(r'[0-9a-f-]{36}',v);return v
try:
    item=j(root+'/core/items/'+c['item']);assert uuid(item)==c['item'] and item.get('handle')==c['handle']
    for k,v in item.get('metadata',{}).items():
        if k.startswith('dc.rights') or k.startswith('dcterms.license'):
            out['rights'].extend(dict(field=k,value=x.get('value')) for x in v if isinstance(x.get('value'),str))
except Exception as e:out['item_error']=type(e).__name__+': '+str(e)[:200]
try:
    bundles=j(root+'/core/items/'+c['item']+'/bundles?size=30')
    for b in bundles.get('_embedded',{}).get('bundles',[]):
        if b.get('name')!='ORIGINAL':continue
        bs=j(root+'/core/bundles/'+uuid(b)+'/bitstreams?size=30')
        for x in bs.get('_embedded',{}).get('bitstreams',[]):
            name=x.get('name','')
            if not name.lower().endswith('.pdf'):continue
            u=root+'/core/bitstreams/'+uuid(x)+'/content'
            data=get(u,32*1024*1024);assert data.startswith(b'%PDF')
            h=hashlib.sha256(data).hexdigest();h1=hashlib.sha1(data).hexdigest()
            f=T/(uuid(x)+'.pdf');f.write_bytes(data)
            info=subprocess.check_output(['pdfinfo',str(f)],text=True,timeout=30)
            pages=int(re.search(r'^Pages:\s+(\d+)',info,re.M)[1]);assert pages>0
            out['files'].append(dict(uuid=uuid(x),name=name,source=u,sha256=h,sha1=h1,bytes=len(data),pages=pages,prior_hash_match=bool({h,h1}&prior),original_retained=False))
            f.unlink()
except Exception as e:out['bundle_error']=type(e).__name__+': '+str(e)[:200]
# Public thumbnail is a separate known link; no claim it is the original.
try:
    u=root+'/core/bitstreams/'+c['thumbnail_bitstream']+'/content';data=get(u,8*1024*1024)
    assert data.startswith(b'\xff\xd8\xff') or data.startswith(b'\x89PNG\r\n\x1a\n')
    h=hashlib.sha256(data).hexdigest();h1=hashlib.sha1(data).hexdigest()
    out['thumbnail']=dict(source=u,sha256=h,sha1=h1,bytes=len(data),prior_hash_match=bool({h,h1}&prior),original_retained=False)
except Exception as e:out['thumbnail_error']=type(e).__name__+': '+str(e)[:200]
write(O/'elpis-parliament.json',out)
print('TB090_ELPIS_PDFS',len(out['files']),'THUMBNAIL',int('thumbnail' in out),'RIGHTS_FIELDS',len(out['rights']))
