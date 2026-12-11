#!/usr/bin/env python3
"""Candidate acquisition, never certify independent OCR without frozen visual reference."""
import json,re,hashlib,urllib.request,urllib.parse,subprocess,time
from pathlib import Path
from bs4 import BeautifulSoup
from atlas_05_tb047_publication import read,write,digest,A
O=Path('/tmp/tb088/report');O.mkdir(parents=True,exist_ok=True)
T=Path('/tmp/tb088/private');T.mkdir(parents=True,exist_ok=True)
reg=read(A/'ocr_reference_exclusion_registry_015.json');assert len(reg['hashes'])==726
prior=set(reg['hashes']);c=read(A/'tb088-press-candidates.json')['ocr_candidates'];assert not c['exact_normalized_family_matches']
out=dict(schema=1,registry_sha256=digest(A/'ocr_reference_exclusion_registry_015.json'),family=c['family'],results=[],failures=[],independent_holdout=False,policy='Candidate acquisition only. No OCR before visual reference freeze and alias/near-duplicate review.')
def get(u,cap):
    p=urllib.parse.urlsplit(u);assert p.scheme=='https' and p.hostname=='amorgoslib.repository.gr' and not p.username
    time.sleep(.5)
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Atlas-of-Power public historical research/1.0'}),timeout=20) as f:
        assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname==p.hostname
        b=f.read(cap+1);assert len(b)<=cap;return b
def sha(b,a='sha256'):return hashlib.new(a,b).hexdigest()
for x in c['items']:
    try:
        b=get(x['provider'],3*1024*1024)
        links=set()
        try:
            j=json.loads(b)
            def walk(v):
                if isinstance(v,dict):
                    for z in v.values():walk(z)
                elif isinstance(v,list):
                    for z in v:walk(z)
                elif isinstance(v,str) and re.search(r'\.pdf(?:\?|$)',v,re.I) and (v.startswith('/') or v.startswith('https://')):
                    links.add(urllib.parse.urljoin(x['provider'],v))
            walk(j)
        except (ValueError,TypeError):
            for a in BeautifulSoup(b,'html.parser').find_all('a',href=True):
                if re.search(r'\.pdf(?:\?|$)',a['href'],re.I):links.add(urllib.parse.urljoin(x['provider'],a['href']))
        links={u for u in links if urllib.parse.urlsplit(u).hostname=='amorgoslib.repository.gr'}
        assert len(links)==1, 'No unique public PDF link'
        url=links.pop();pdf=get(url,30*1024*1024);assert pdf.startswith(b'%PDF')
        h,h1=sha(pdf),sha(pdf,'sha1')
        p=T/(x['id']+'.pdf');p.write_bytes(pdf)
        info=subprocess.check_output(['pdfinfo',str(p)],text=True,timeout=30)
        pages=int(re.search(r'^Pages:\s+(\d+)',info,re.M)[1]);assert pages>0
        prefix=O/('candidate-'+x['id'])
        subprocess.run(['pdftoppm','-f','1','-l','1','-r','150','-singlefile','-png',str(p),str(prefix)],check=True,timeout=40)
        ph=digest(prefix.with_suffix('.png'));match=bool({h,h1,ph}&prior)
        if match:prefix.with_suffix('.png').unlink()
        out['results'].append(dict(id=x['id'],source=url,sha256=h,sha1=h1,bytes=len(pdf),pages=pages,page_sha256=ph,prior_hash_match=match,rights_as_catalogued=x['rights_as_catalogued'],provider_html_sha256=sha(b),independent_holdout=False))
    except Exception as e:out['failures'].append(dict(id=x['id'],error=type(e).__name__+': '+str(e)[:200]))
    write(O/'elpis-acquisition.json',out)
print('TB088_ELPIS_CANDIDATES',len(out['results']),len(out['failures']))
