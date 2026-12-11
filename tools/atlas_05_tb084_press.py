#!/usr/bin/env python3
"""Bounded public historical press harvest. Exports factual metadata and hashes only."""
import json,re,hashlib,time,subprocess,urllib.request,urllib.parse,unicodedata
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image,ImageOps
BASE='https://olympias.lib.uoi.gr'
ROOT=BASE+'/jspui/handle/123456789/'
A=Path('docs/atlas-05')
OUT=Path('/tmp/tb084/report'); TMP=Path('/tmp/tb084/private')
OUT.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
reg=json.loads((A/'ocr_reference_exclusion_registry_013.json').read_text())
assert len(reg['hashes'])==710
prior=set(reg['hashes'])
def digest(b,algorithm='sha256'):return hashlib.new(algorithm,b).hexdigest()
def get(u,cap):
    p=urllib.parse.urlsplit(u);assert p.scheme=='https' and p.hostname=='olympias.lib.uoi.gr' and not p.username
    time.sleep(.5)
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Atlas-of-Power public historical research/1.0'}),timeout=40) as f:
        assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname==p.hostname
        b=f.read(cap+1);assert len(b)<=cap;return b
def soup(b):return BeautifulSoup(b,'html.parser')
def url(s):return urllib.parse.urljoin(BASE,s)
def save(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def call(*args):return subprocess.check_output(args,stderr=subprocess.PIPE,text=True,timeout=60)
def fold(s):return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c))
def catalogue(cid,family,cap=300):
    items={};pages=[];complete=False
    for offset in range(0,cap,20):
        u=ROOT+cid+('?offset='+str(offset) if offset else '')
        raw=get(u,2*1024*1024);new={}
        for tr in soup(raw).find_all('tr'):
            cells=tr.find_all('td',recursive=False)
            if not cells:continue
            a=cells[0].find('a',href=True)
            if not a:continue
            link=url(a['href']);m=re.fullmatch(re.escape(ROOT)+r'(\d+)',link)
            title=' '.join(a.get_text(' ',strip=True).split())
            if not m or m[1]==cid or not title:continue
            ident=m[1]
            # Do not silently include unrelated table rows or invent issue/year fields.
            assert len(title)<500
            vol=re.search(r'(?:vol\.?|τόμος)\s*(\d+)',title,re.I)
            issue=re.search(r'(?:no\.?|αρ\.|αριθ\.|τεύχος)\s*([0-9]+(?:\s*[-–]\s*[0-9]+)?|[IVX]+(?:\s+triemestre)?)',title,re.I)
            if not issue:issue=re.search(r'(\d+)\s*(?:ο|o)\s*τεύχος',title,re.I)
            year=re.search(r'\b(18\d{2}|19\d{2})\s*\)?\s*$',title)
            new[ident]=dict(id=ident,family=family,collection=ROOT+cid,catalogue=link,volume_as_catalogued=int(vol[1]) if vol else None,issue_as_catalogued=issue[1] if issue else None,year_as_catalogued=int(year[1]) if year else None,whole_issue_verified=False,fulltext_stored=False)
        if set(new)&set(items):
            raise ValueError('repeated pagination at offset '+str(offset))
        items.update(new);pages.append(dict(url=u,sha256=digest(raw),items=len(new)))
        if len(new)<20:complete=True;break
    return dict(family=family,collection=ROOT+cid,items=list(items.values()),listing_pages=pages,pagination_complete=complete)
catalogues=[];failures=[]
for cid,family in [('37724','Les Balkans'),('27693','Νεολόγου Εβδομαδιαία Επιθεώρησις'),('27699','Εθνικός κήρυξ')]:
    try:catalogues.append(catalogue(cid,family))
    except Exception as e:failures.append(dict(collection=cid,error=type(e).__name__+': '+str(e)[:250]))
    save('catalogue.json',dict(schema=1,catalogues=catalogues,failures=failures,policy='Factual provider-local metadata; not canonical issue IDs; no fulltext or scans exported'))
allitems=[x for c in catalogues for x in c['items']]
assert len({x['id'] for x in allitems})==len(allitems)
old=json.loads((A/'press_olympias_catalogue_083.json').read_text())
assert not {x['id'] for x in allitems}&{x['id'] for x in old['items']}
def acquire(x):
    raw=get(x['catalogue'],2*1024*1024);p=soup(raw)
    links=sorted({url(a['href']) for a in p.find_all('a',href=True) if re.search(r'/bitstream/123456789/'+x['id']+r'/\d+/[^?#]+\.pdf(?:\?|$)',url(a['href']),re.I)})
    assert len(links)==1
    rights=sorted({url(a['href']) for a in p.find_all('a',href=True) if urllib.parse.urlsplit(url(a['href'])).hostname in ('creativecommons.org','www.creativecommons.org') and '/licenses/' in url(a['href'])})
    b=get(links[0],24*1024*1024);assert b.startswith(b'%PDF')
    f=TMP/(x['id']+'.pdf');f.write_bytes(b)
    pages=int(re.search(r'^Pages:\s+(\d+)',call('pdfinfo',str(f)),re.M)[1]);assert 0<pages<2000
    return dict(**x,source=links[0],bytes=len(b),pages=pages,sha256=digest(b),sha1=digest(b,'sha1'),rights_links=rights,item_html_sha256=digest(raw),original_retained=False),f
# No repeated PDFs from prior registry. Select up to four evenly spaced per family.
selected=[]
for c in catalogues:
    items=[x for x in c['items'] if not any('/'+x['id'] in u for u in reg['urls'])]
    if not items:continue
    n=min(4,len(items))
    selected.extend(items[i*(len(items)-1)//max(n-1,1)] for i in range(n))
report=dict(schema=1,registry_hashes=len(prior),registry_sha256=digest((A/'ocr_reference_exclusion_registry_013.json').read_bytes()),state='bounded_acquisition_and_catalogue_consistency_diagnostic',results=[],failures=[])
# Exploratory numeric recognition against catalogue year, NOT independent visual ground truth.
# Freeze strategy before OCR; title families with previous evidence cannot be independent holdout.
report['ocr_policy']='Fixed upper quarter of first PDF page at 250 DPI, digits-only OCR, PSM 6 and 11. Catalogue-year occurrence diagnostic, not visual reference or release holdout. No OCR text retained; no production switch.'
report['engine']=call('tesseract','--version').splitlines()[0]
report['model_sha256']=digest(Path('/usr/share/tesseract-ocr/5/tessdata/eng.traineddata').read_bytes())
for x in selected:
    try:
        r,f=acquire(x);assert r['sha256'] not in prior and r['sha1'] not in prior
        assert r['sha256'] not in {y['sha256'] for y in report['results']}
        if x['year_as_catalogued'] is not None:
            prefix=TMP/(x['id']+'-p1')
            call('pdftoppm','-f','1','-l','1','-r','250','-singlefile','-png',str(f),str(prefix))
            png=prefix.with_suffix('.png');im=Image.open(png).convert('L');crop=im.crop((0,0,im.width,int(im.height*.25)));cp=TMP/(x['id']+'-crop.png');crop.save(cp)
            r['diagnostic']=dict(reference='catalogue_year_not_visual_ground_truth',expected=x['year_as_catalogued'],page_sha256=digest(png.read_bytes()),crop_sha256=digest(cp.read_bytes()),arms={})
            for psm in (6,11):
                txt=call('tesseract',str(cp),'stdout','-l','eng','--psm',str(psm),'-c','tessedit_char_whitelist=0123456789')
                years=sorted(set(int(v) for v in re.findall(r'(?<!\d)(?:18|19)\d{2}(?!\d)',txt)))
                r['diagnostic']['arms'][str(psm)]=dict(year_candidates=years,expected_present=x['year_as_catalogued'] in years)
        report['results'].append(r)
    except Exception as e:report['failures'].append(dict(id=x['id'],error=type(e).__name__+': '+str(e)[:250]))
    save('acquisition.json',report)
report['counts']=dict(catalogue_items=len(allitems),catalogue_families=len(catalogues),catalogue_failures=len(failures),selected=len(selected),acquired=len(report['results']),pages=sum(x['pages'] for x in report['results']),bytes=sum(x['bytes'] for x in report['results']),failures=len(report['failures']),diagnostics=sum('diagnostic' in x for x in report['results']))
save('acquisition.json',report)
print('TB084_COUNTS',json.dumps(report['counts']))
print('TB084_DIAGNOSTIC',json.dumps({str(p):sum(x.get('diagnostic',{}).get('arms',{}).get(str(p),{}).get('expected_present',False) for x in report['results']) for p in (6,11)}))
assert not failures and len(allitems)>0 and len(report['results'])==len(selected) and not report['failures']
