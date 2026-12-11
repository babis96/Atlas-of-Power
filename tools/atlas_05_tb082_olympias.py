#!/usr/bin/env python3
"""TB082: bounded public catalogue acquisition and frozen new-family OCR comparison.
Only factual metadata, hashes and numeric predictions are exported, never page images or text.
"""
import json, hashlib, re, time, subprocess, urllib.request, urllib.parse, unicodedata
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image, ImageOps, ImageFilter

BASE = 'https://olympias.lib.uoi.gr'
ROOT = BASE + '/jspui/handle/123456789/'
A = Path('docs/atlas-05')
OUT = Path('/tmp/tb082/report'); TMP = Path('/tmp/tb082/private')
OUT.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
reg = json.loads((A/'ocr_reference_exclusion_registry_012.json').read_text())
assert len(reg['hashes']) == 672
prior = set(reg['hashes'])
def digest(data, algorithm='sha256'): return hashlib.new(algorithm,data).hexdigest()
def norm(s): return ''.join(x for x in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(x))
assert 'νεαι χωραι' not in norm(json.dumps(reg,ensure_ascii=False))
def get(url, cap):
    u=urllib.parse.urlsplit(url)
    assert u.scheme=='https' and u.hostname=='olympias.lib.uoi.gr' and not u.username
    time.sleep(.35)
    req=urllib.request.Request(url,headers={'User-Agent':'Atlas-of-Power public historical research/1.0'})
    with urllib.request.urlopen(req,timeout=35) as f:
        assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname==u.hostname
        data=f.read(cap+1)
        assert len(data)<=cap
    return data
def soup(data): return BeautifulSoup(data,'html.parser')
def url(href): return urllib.parse.urljoin(BASE,href)
def save(name, value): (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def call(*args): return subprocess.check_output(args,stderr=subprocess.PIPE,text=True,timeout=45)
def catalogue(cid,family,expected):
    found={}; pages=[]
    for offset in range(0,expected,20):
        link=ROOT+cid+('?offset='+str(offset) if offset else '')
        raw=get(link,2*1024*1024)
        page=soup(raw); new={}
        # The item-list table identifies the objects even when a title omits a
        # year or uses an unexpected volume/issue notation. Never infer fields
        # from adjacent items or from the numeric handle.
        for tr in page.find_all('tr'):
            cells=tr.find_all('td',recursive=False)
            if not cells: continue
            a=cells[0].find('a',href=True)
            if not a: continue
            href=url(a['href']); match=re.fullmatch(re.escape(ROOT)+r'(\d+)',href)
            if not match or match[1]==cid: continue
            title=' '.join(a.get_text(' ',strip=True).split())
            if not title: continue
            number=re.search(r'(?:τεύχος|αρ\.|αριθ\.|τχ\.)\s*(\d+)',title,re.I)
            year=re.search(r'(18\d{2}|19\d{2})\s*\)\s*$',title)
            ident=match[1]
            new[ident]=dict(id=ident,family=family,issue_as_catalogued=int(number[1]) if number else None,year_as_catalogued=int(year[1]) if year else None,catalogue=href,collection=ROOT+cid,whole_issue_verified=False,fulltext_stored=False,parse_status='number_and_year_parsed' if number and year else 'bibliographic_fields_unresolved')
        if len(new)!=min(20,expected-offset):
            save('catalogue_partial.json',dict(collection=cid,offset=offset,items=list(found.values())+list(new.values()),listing_pages=pages+[dict(url=link,sha256=digest(raw),items=len(new))]))
        assert len(new)==min(20,expected-offset), (cid,offset,len(new))
        assert not set(found)&set(new)
        found.update(new); pages.append(dict(url=link,sha256=digest(raw),items=len(new)))
    assert len(found)==expected
    return list(found.values()),pages
rampagas,p1=catalogue('32627','Ραμπαγάς',147)
neai,p2=catalogue('39960','Νέαι Χώραι',9)
items=rampagas+neai
assert len({x['id'] for x in items})==156
assert {x['id'] for x in rampagas}>={'32701','32797','32810'}
save('catalogue.json',dict(schema=1,state='provider_catalogue_facts_not_verified_whole_issues',items=items,listing_pages=p1+p2,rights='Source-attributed factual identifiers, issue numbers and years only; no catalogue prose, scans or OCR text redistributed',counts=dict(rampagas=147,neai=9,total=156)))
def acquire(item):
    raw=get(item['catalogue'],2*1024*1024); p=soup(raw)
    links=sorted({url(a['href']) for a in p.find_all('a',href=True) if re.search(r'/bitstream/123456789/'+item['id']+r'/\d+/[^?#]+\.pdf(?:\?|$)',url(a['href']),re.I)})
    assert len(links)==1,(item['id'],links)
    rights=sorted({url(a['href']) for a in p.find_all('a',href=True) if urllib.parse.urlsplit(url(a['href'])).hostname in ('creativecommons.org','www.creativecommons.org') and '/licenses/' in url(a['href'])})
    data=get(links[0],12*1024*1024);assert data.startswith(b'%PDF')
    file=TMP/(item['id']+'.pdf');file.write_bytes(data)
    info=call('pdfinfo',str(file)); pages=int(re.search(r'^Pages:\s+(\d+)',info,re.M)[1]);assert 0<pages<2000
    return dict(**item,source=links[0],bytes=len(data),pages=pages,sha256=digest(data),sha1=digest(data,'sha1'),rights_links=rights,item_html_sha256=digest(raw),original_retained=False),file
# Deterministic spread across catalogue; do not download the three previous calibration PDFs.
eligible=sorted([x for x in rampagas if x['id'] not in {'32701','32797','32810'}],key=lambda x:(x['year_as_catalogued'] or 0,x['issue_as_catalogued'] or 0,x['id']))
sample=[eligible[i*(len(eligible)-1)//11] for i in range(12)]
# Two independently titled held-out issues. Ground truth and geometric fields frozen before OCR.
holdout={'39974':{'pages':24,'fields':{'year':([.49,.18,.57,.215],'1930'),'issue':([.79,.235,.84,.265],'12')}},'39973':{'pages':24,'fields':{'year':([.50,.13,.58,.16],'1930'),'issue':([.80,.17,.85,.20],'11')}}}
selected=sample+[x for x in neai if x['id'] in holdout];assert len(selected)==14
report=dict(schema=1,state='bounded_binary_acquisition_and_new_family_numeric_holdout',catalogue_count=156,prior_registry_hashes=len(prior),registry_sha256=digest((A/'ocr_reference_exclusion_registry_012.json').read_bytes()),engine=call('tesseract','--version').splitlines()[0],model_sha256=digest(Path('/usr/share/tesseract-ocr/5/tessdata/eng.traineddata').read_bytes()),holdout_policy='Two issues of one previously unused family; fixed geometry selected from page-three images before OCR; baseline PSM7 versus autocontrast and upsample PSM8 consensus; abstain on disagreement; no production switch',results=[],failures=[])
for item in selected:
    try:
        r,file=acquire(item)
        assert r['sha256'] not in prior and r['sha1'] not in prior
        assert r['sha256'] not in {x['sha256'] for x in report['results']}
        r['fields']=[]
        if item['id'] in holdout:
            h=holdout[item['id']];assert r['pages']==h['pages']
            prefix=TMP/(item['id']+'-p3')
            call('pdftoppm','-f','3','-l','3','-r','300','-singlefile','-png',str(file),str(prefix))
            png=prefix.with_suffix('.png'); r['page_sha256']=digest(png.read_bytes());assert r['page_sha256'] not in prior
            im=Image.open(png).convert('L')
            for field,(box,expected) in h['fields'].items():
                crop=im.crop(tuple(int(v*(im.width if k%2==0 else im.height)) for k,v in enumerate(box)))
                raw=TMP/(item['id']+'-'+field+'.png');crop.save(raw)
                processed=TMP/(item['id']+'-'+field+'-processed.png')
                proc=ImageOps.autocontrast(crop).resize((crop.width*2,crop.height*2),Image.Resampling.LANCZOS)
                proc=ImageOps.expand(proc,border=20,fill=255);proc.save(processed)
                def recognize(p,psm): return ''.join(re.findall(r'[0-9]',call('tesseract',str(p),'stdout','-l','eng','--psm',str(psm),'-c','tessedit_char_whitelist=0123456789')))
                b=recognize(raw,7);a=recognize(processed,8);c=a if a and a==b else None
                r['fields'].append(dict(field=field,expected=expected,baseline=b,preprocessed=a,consensus=c,crop_sha256=digest(raw.read_bytes()),processed_sha256=digest(processed.read_bytes())))
        report['results'].append(r)
    except Exception as exc:
        report['failures'].append(dict(id=item['id'],error=type(exc).__name__+': '+str(exc)[:300]))
    finally:
        save('acquisition.json',report)
fields=[f for r in report['results'] for f in r['fields']]
report['counts']=dict(acquired_pdfs=len(report['results']),pages=sum(r['pages'] for r in report['results']),bytes=sum(r['bytes'] for r in report['results']),failures=len(report['failures']),holdout_fields=len(fields),production_switch=False)
report['scores']={arm:dict(exact=sum(f[arm]==f['expected'] for f in fields),wrong=sum(bool(f[arm]) and f[arm]!=f['expected'] for f in fields),abstained=sum(not f[arm] for f in fields)) for arm in ('baseline','preprocessed','consensus')}
save('acquisition.json',report)
print('TB082_PRESS_COUNTS',json.dumps(report['counts']))
print('TB082_OCR_SCORES',json.dumps(report['scores']))
assert len(report['results'])==14 and len(fields)==4 and not report['failures']
