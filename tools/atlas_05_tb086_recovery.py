#!/usr/bin/env python3
"""Bounded recovery using exact prior direct PDF URLs; no original content exported."""
import hashlib,json,re,subprocess,time,urllib.request,urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
A=Path('docs/atlas-05'); OUT=Path('/tmp/tb086/report'); TMP=Path('/tmp/tb086/private')
OUT.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_bytes())
def sha(b,alg='sha256'):return hashlib.new(alg,b).hexdigest()
def save(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def get(url,cap):
    p=urllib.parse.urlsplit(url)
    assert p.scheme=='https' and p.hostname in ('olympias.lib.uoi.gr','www.openarchives.gr') and not p.username
    time.sleep(1)
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Atlas-of-Power public historical research/1.0'}),timeout=30) as f:
        assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname==p.hostname
        b=f.read(cap+1);assert len(b)<=cap
        return b
def call(*args):return subprocess.check_output(args,stderr=subprocess.PIPE,text=True,timeout=60)
reg=read(A/'ocr_reference_exclusion_registry_014.json'); prior=set(reg['hashes']);assert len(prior)==722
e=read(A/'tb085-public-press-recovery-evidence.json'); n=read(A/'tb086-neologos-alternate-catalogue.json')
report=dict(schema=1,registry_sha256=sha((A/'ocr_reference_exclusion_registry_014.json').read_bytes()),registry_hashes=len(prior),pdfs=[],failures=[],catalogue=[],ocr_policy='Known press families excluded from independent holdout; no OCR score without a frozen independently visually reviewed reference; no original or OCR text retained.')
seen=set()
for x in e['observations']:
    if not x.get('pdf'):continue
    try:
        b=get(x['pdf'],80*1024*1024);assert b.startswith(b'%PDF')
        h=sha(b); h1=sha(b,'sha1');assert h not in seen;seen.add(h)
        p=TMP/(x['id']+'.pdf');p.write_bytes(b)
        pages=int(re.search(r'^Pages:\s+(\d+)',call('pdfinfo',str(p)),re.M)[1]);assert pages>0
        report['pdfs'].append(dict(id=x['id'],url=x['pdf'],bytes=len(b),pages=pages,sha256=h,sha1=h1,prior_hash_match=h in prior or h1 in prior,reported_page_count=x['pdf_pages_reported'],page_count_match=pages==x['pdf_pages_reported'],license_evidence=x['license_as_linked'],independent_holdout=False,whole_issue_verified=False))
        p.unlink()
    except Exception as ex:report['failures'].append(dict(id=x['id'],stage='direct_pdf',error=type(ex).__name__+': '+str(ex)[:250]))
    save('recovery.json',report)
# Check alternate source without inferring publication dates from submission dates.
for x in n['items']:
    try:
        b=get(x['url'],3*1024*1024);s=BeautifulSoup(b,'html.parser')
        t=' '.join(s.get_text(' ',strip=True).split())
        if not ('Νεολόγου' in t and re.search(r'τόμος\s*'+str(x['volume'])+r'\b',t,re.I) and re.search(r'\b'+str(x['issue'])+r'\s*ο\s*τεύχος',t,re.I)):
            raise ValueError('catalogue title not confirmed')
        report['catalogue'].append(dict(id=x['id'],url=x['url'],volume=x['volume'],issue=x['issue'],html_sha256=sha(b),year=None,whole_issue_verified=False))
    except Exception as ex:report['failures'].append(dict(id=x['id'],stage='alternate_catalogue',error=type(ex).__name__+': '+str(ex)[:250]))
    save('recovery.json',report)
report['counts']=dict(pdfs=len(report['pdfs']),pages=sum(x['pages'] for x in report['pdfs']),catalogue=len(report['catalogue']),failures=len(report['failures']),independent_ocr_references=0)
save('recovery.json',report);print('TB086_RECOVERY_COUNTS',json.dumps(report['counts']))
