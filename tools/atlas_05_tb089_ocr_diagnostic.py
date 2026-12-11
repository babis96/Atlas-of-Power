#!/usr/bin/env python3
"""Check alternate catalogue route for inaccessible source; no OCR or image certification."""
import urllib.request,urllib.parse,hashlib,re
from pathlib import Path
from bs4 import BeautifulSoup
from atlas_05_tb047_publication import read,write,A
O=Path('/tmp/tb089/report');O.mkdir(parents=True,exist_ok=True)
d=read(A/'tb089-press-candidates.json')['ocr_recovery']
url=d['alternative']['url'];report=dict(schema=1,previous_failures=d['previous_failures'],alternate_url=url,state='not_acquired',independent_holdout=False)
try:
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Atlas-of-Power public historical research/1.0'}),timeout=30) as f:
        assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname=='digitallibrary.academyofathens.gr'
        b=f.read(4*1024*1024+1);assert len(b)<=4*1024*1024
    s=BeautifulSoup(b,'html.parser')
    links=sorted({urllib.parse.urljoin(url,a['href']) for a in s.find_all('a',href=True) if re.search(r'/archive/item/\d+|\.pdf(?:$|\?)',a['href'],re.I)})
    report.update(state='alternate_catalogue_retrieved',html_sha256=hashlib.sha256(b).hexdigest(),links=[u for u in links if urllib.parse.urlsplit(u).hostname=='digitallibrary.academyofathens.gr'][:100],title_match='Παλιγγενεσία' in s.get_text())
except Exception as e:report['error']=type(e).__name__+': '+str(e)[:250]
write(O/'ocr-alternate-diagnostic.json',report)
print('TB089_OCR_ALTERNATE',report['state'])
