"""Small licensed OCR pilot; temporary JPEGs, derived evidence only, no full text committed."""
import collections,csv,hashlib,io,json,pathlib,re,subprocess,tempfile,time,urllib.request,urllib.parse,unicodedata
from PIL import Image,ImageOps
ROOT=pathlib.Path(__file__).parent
OUT=ROOT/'qa_014'
ITEMS={'000114-3_713manifest':{'title':'Ημερήσια','year':1986,'publisher':'Στεφανίδης Άρης','masthead':'ημερησια'},'000114-3_1728manifest':{'title':'Λαός','year':1996,'publisher':'Πατσίκα Αφοί','masthead':'λαοσ'}}
def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c)).replace('ς','σ')
def signals(text,title,year):
    s=fold(text)
    dates=[]
    for m in re.finditer(r'(?<!\d)([0-3]?\d)[\s./-]+([01]?\d)[\s./-]+(19\d{2}|20\d{2})(?!\d)',s):
        d,mo,y=map(int,m.groups())
        try:
            import datetime
            dt=datetime.date(y,mo,d)
            if y==year:dates.append(dt.isoformat())
        except ValueError:pass
    months={'ιανουαριου':1,'φεβρουαριου':2,'μαρτιου':3,'απριλιου':4,'μαιου':5,'ιουνιου':6,'ιουλιου':7,'αυγουστου':8,'σεπτεμβριου':9,'οκτωβριου':10,'νοεμβριου':11,'δεκεμβριου':12}
    for m in re.finditer(r'(?<!\d)([0-3]?\d)\s+('+'|'.join(months)+r')\s+(19\d{2}|20\d{2})(?!\d)',s):
        try:
            import datetime
            dt=datetime.date(int(m[3]),months[m[2]],int(m[1]))
            if dt.year==year:dates.append(dt.isoformat())
        except ValueError:pass
    masthead=bool(re.search(r'(?<!\w)'+re.escape(title)+r'(?!\w)',s))
    dates=sorted(set(dates))
    return {'masthead_detected':masthead,'year_consistent_date_candidates':dates,'front_page_candidate':masthead and len(dates)==1,'verified_issue_boundary':False}
def fetch(url,path):
    if urllib.parse.urlsplit(url).hostname!='medusa.libver.gr' or not url.startswith('https://'):raise ValueError('host gate')
    req=urllib.request.Request(url,headers={'User-Agent':'AtlasOfPower licensed OCR research/1.0'})
    with urllib.request.urlopen(req,timeout=45) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname!='medusa.libver.gr':raise ValueError('redirect')
        if not (r.headers.get('Content-Type') or '').startswith('image/'):raise ValueError('not image')
        data=r.read(32*1024*1024+1)
    if len(data)>32*1024*1024:raise ValueError('image limit')
    path.write_bytes(data);return len(data),hashlib.sha256(data).hexdigest()
def process(row,info):
    with tempfile.TemporaryDirectory() as d:
        src=pathlib.Path(d)/'page.jpg';crop=pathlib.Path(d)/'header.png'
        size,sha=fetch(row['resource_url'],src)
        with Image.open(src) as im:
            w,h=im.size
            if w*h>100_000_000:raise ValueError('pixel gate')
            # Header only, preserve source orientation.
            top=ImageOps.autocontrast(im.crop((0,0,w,max(1,h//3))).convert('L'))
            if top.width>2600:top.thumbnail((2600,2600))
            top.save(crop)
        proc=subprocess.run(['tesseract',str(crop),'stdout','-l','ell+eng','--psm','11','tsv'],capture_output=True,text=True,timeout=60,check=True)
        words=[];conf=[]
        for r in csv.DictReader(io.StringIO(proc.stdout),delimiter='\t'):
            if r.get('text','').strip() and float(r.get('conf','-1'))>=0:
                words.append(r['text']);conf.append(float(r['conf']))
        text=' '.join(words)
        return {'status':'ocr_pass','source_sha256':sha,'download_bytes':size,'image_dimensions':[w,h],'recognized_words':len(words),'mean_word_confidence':round(sum(conf)/len(conf),2) if conf else None,**signals(text,info['masthead'],info['year'])}
def main():
    OUT.mkdir(exist_ok=True);results=[]
    for ident,info in ITEMS.items():
        rows=[json.loads(l) for l in (ROOT/'iiif_013'/f'{ident}.jsonl').read_text().splitlines()]
        for i,row in enumerate(rows[:3],1):
            result={'item':ident,'page_sample_index':i,'source_url':row['resource_url'],'catalogue_url':'https://www.searchculture.gr/aggregator/edm/medusa/'+ident,'attribution':{'provider':'Δημόσια Κεντρική Βιβλιοθήκη Βέροιας','title':info['title'],'publisher_as_catalogued':info['publisher'],'year':info['year'],'license':'https://creativecommons.org/licenses/by/4.0/','modification':'header crop and OCR, derived statistics only'}}
            try:result.update(process(row,info))
            except Exception as e:result.update(status='failed',error=type(e).__name__+': '+str(e)[:180])
            results.append(result)
            (OUT/'ocr_summary.json').write_text(json.dumps({'samples':results,'note':'No full images or OCR text retained. Heuristic front page candidates need human verification.'},ensure_ascii=False,indent=2)+'\n')
            time.sleep(3)
    print(json.dumps({'attempted':len(results),'success':sum(r['status']=='ocr_pass' for r in results),'front_candidates':sum(r.get('front_page_candidate',False) for r in results)}),flush=True)
if __name__=='__main__':main()
