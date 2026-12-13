"""Atlas 0.3 additive patch for an existing 0.2 installation."""
import argparse, os, shutil, socket, subprocess, sys, tempfile
from pathlib import Path

MODULE = r'''
"""Bounded archival acquisition, immutable page snapshots, local metadata only."""
import hashlib, json, os, re, shutil, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET

EXTRA = ['frus1945v08','frus1946v07','frus1948v04','frus1949v06','frus1951v05','frus1952-54v08','frus1958-60v10p2']
OAI = 'https://aggregator.ekt.gr/aggregator-oai/request'
SETS = ('venizelosdig','DigTelloglio')
IIIF = 'https://medusa.libver.gr/iguana/iiif/3_'
MANIFESTS = ('10189','10000','10001','10008','10009','10010','10049','10050','10051','10052')
OAI_LIMIT = 30
RIGHTS = 'Provider metadata; item rights may vary; local research only, no redistribution inferred.'
NS = {'o':'http://www.openarchives.org/OAI/2.0/'}
HOSTS = {'aggregator.ekt.gr','medusa.libver.gr'}
def enqueue_plan(a,c):
    for v in a.VOLUMES:
        a.enqueue(c,'frus:'+v,'frus',v,{'volume':v})
    for key in SETS:
        a.enqueue(c,'oai:'+key+':0001','oai','EKT '+key+' page 1',{'key':key,'page':1,'token':''})
    for key in MANIFESTS:
        a.enqueue(c,'iiif:'+key,'iiif','Medusa manifest '+key,{'key':key})
    for key,(title,url) in a.atlas02.PDFS.items():
        a.enqueue(c,'pdf:'+key,'pdf',title,{'key':key})

def allowed(url):
    u=urllib.parse.urlsplit(url)
    return u.scheme=='https' and u.hostname in HOSTS and u.username is None and u.password is None and u.port in (None,443)

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl) or urllib.parse.urlsplit(newurl).hostname!=urllib.parse.urlsplit(req.full_url).hostname:
            raise ValueError('Unapproved redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(a,url):
    if not allowed(url):raise ValueError('Unapproved archive URL')
    with a.db() as c:
        row=c.execute('SELECT sha256 FROM acquisitions WHERE url=? ORDER BY retrieved DESC,sha256 LIMIT 1',(url,)).fetchone()
    if row:return a.read_object(row[0]),row[0]
    if shutil.disk_usage(a.DATA).free<2*1024**3:raise RuntimeError('Less than 2 GiB free')
    req=urllib.request.Request(url,headers={'User-Agent':'Atlas-Workstation/0.3 local historical research','Accept':'application/xml, application/json, */*'})
    with urllib.request.build_opener(Redirect()).open(req,timeout=45) as r:
        raw=r.read(32*1024*1024+1)
    if not raw or len(raw)>32*1024*1024:raise ValueError('Empty response or archive response exceeds 32 MiB')
    return raw,None

def local(tag):return tag.rsplit('}',1)[-1]
def text(x):return ' '.join(' '.join(x.itertext()).split())
def oai_rows(raw,url):
    if re.search(br'<!\s*(DOCTYPE|ENTITY)',raw,re.I):raise ValueError('DTD forbidden')
    root=ET.fromstring(raw)
    if root.tag!='{'+NS['o']+'}OAI-PMH':raise ValueError('Unexpected OAI-PMH root')
    err=root.find('o:error',NS)
    if err is not None:
        if err.get('code')=='noRecordsMatch':return [],''
        raise ValueError('OAI error: '+str(err.get('code')))
    part=root.find('o:ListRecords',NS)
    if part is None:raise ValueError('No ListRecords response')
    rows=[]
    for rec in part.findall('o:record',NS):
        h=rec.find('o:header',NS)
        if h is None:raise ValueError('Missing record header')
        ident=h.findtext('o:identifier',default='',namespaces=NS)
        if not ident:raise ValueError('Missing OAI identifier')
        deleted=h.get('status')=='deleted'
        md=rec.find('o:metadata',NS)
        fields={}
        if md is not None:
            for x in md.iter():
                k=local(x.tag)
                if k in ('title','date','description','subject','creator','rights','identifier','type'):
                    v=text(x)
                    if v and v not in fields.setdefault(k,[]):fields[k].append(v[:2000])
        titles=fields.get('title',[])
        dates=fields.get('date',[])
        yr=int(dates[0][:4]) if len(dates)==1 and re.fullmatch(r'\d{4}(?:-\d{2}-\d{2})?',dates[0]) else None
        rows.append(dict(id=ident,kind='archive_metadata',label=titles[0] if titles else ident,
            detail=' | '.join(k+': '+'; '.join(v) for k,v in fields.items())[:12000],
            year=yr,source=url,rights=RIGHTS,status='deleted_metadata' if deleted else 'provider_metadata',
            payload={'identifier':ident,'deleted':deleted,'fields':fields,'datestamp':h.findtext('o:datestamp',namespaces=NS)}))
    token=part.findtext('o:resumptionToken',default='',namespaces=NS).strip()
    if not rows and token:raise ValueError('Empty page with continuation token')
    return rows,token

def iiif_rows(raw,url):
    d=json.loads(raw)
    if not isinstance(d,dict):raise ValueError('Not a manifest object')
    kind=d.get('type',d.get('@type'))
    if kind not in ('Manifest','sc:Manifest'):raise ValueError('Not a IIIF manifest')
    if 'sequences' in d:
        seq=d['sequences']
        if not seq:raise ValueError('No sequences')
        canv=seq[0]['canvases']
        scope='first v2 sequence only'
    else:canv=d['items'];scope='v3 manifest items'
    rows=[]
    for x in canv:
        ident=x.get('id',x.get('@id'))
        if not isinstance(ident,str) or not ident:raise ValueError('Missing canvas ID')
        if x.get('type',x.get('@type')) not in ('Canvas','sc:Canvas'):raise ValueError('Non-canvas item')
        label=x.get('label',ident)
        if not isinstance(label,str):label=json.dumps(label,ensure_ascii=False)
        rows.append(dict(id=ident,kind='archive_metadata',label=label,detail='IIIF canvas metadata; '+scope,
            source=url,rights=RIGHTS,status='canvas_metadata_not_image',
            payload={'canvas':ident,'label':x.get('label'),'width':x.get('width'),'height':x.get('height'),'manifest':url,'scope':scope}))
    if not rows:raise ValueError('No canvases')
    return rows

def save(a,cid,label,url,raw,sha,rows,manifest):
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate IDs in archive page')
    sha=sha or a.put_object(raw,url)
    with a.db() as c:a.collection(c,cid,label,'archive',len(rows),RIGHTS,url,manifest)
    a.insert_records(cid,rows,sha,len(rows))

def oai(a,p):
    key,page,token=p['key'],int(p['page']),p['token']
    if key not in SETS or not 1<=page<=OAI_LIMIT or not isinstance(token,str) or len(token)>8192 or bool(token)!=(page>1):
        raise ValueError('Invalid OAI checkpoint')
    args={'verb':'ListRecords','resumptionToken':token} if token else {'verb':'ListRecords','metadataPrefix':'edm','set':key}
    url=OAI+'?'+urllib.parse.urlencode(args)
    raw,sha=fetch(a,url);rows,nxt=oai_rows(raw,url)
    if nxt and nxt==token:raise ValueError('OAI token did not advance')
    cid='oai:'+key+':'+str(page).zfill(4)
    save(a,cid,'EKT '+key+' page '+str(page),url,raw,sha,rows,
         {'page':page,'set':key,'has_more':bool(nxt),'capped':bool(nxt and page==OAI_LIMIT),'metadata_only':True})
    if nxt and page<OAI_LIMIT:
        with a.db() as c:a.enqueue(c,'oai:'+key+':'+str(page+1).zfill(4),'oai','EKT '+key+' page '+str(page+1),{'key':key,'page':page+1,'token':nxt})

def iiif(a,p):
    key=p['key']
    if key not in MANIFESTS:raise ValueError('Unknown IIIF manifest')
    url=IIIF+key+'/manifest'
    raw,sha=fetch(a,url);rows=iiif_rows(raw,url)
    save(a,'iiif:'+key,'Medusa '+key,url,raw,sha,rows,{'metadata_only':True,'images_downloaded':False})

def claim(a,archive):
    kinds="kind IN ('oai','iiif','pdf')" if archive else "kind NOT IN ('oai','iiif','pdf')"
    with a.db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=='1':return None
        node=bool(os.environ.get('ATLAS_NODE') or shutil.which('node'))
        j=c.execute("SELECT * FROM jobs WHERE status='queued' AND "+kinds+" AND (kind!='master' OR ?) ORDER BY CASE kind WHEN 'pilot' THEN 0 WHEN 'manifest' THEN 1 WHEN 'frus' THEN 2 WHEN 'pdf' THEN 3 WHEN 'oai' THEN 4 WHEN 'iiif' THEN 5 ELSE 6 END,id LIMIT 1",(node,)).fetchone()
        if j:c.execute("UPDATE jobs SET status='running',attempts=attempts+1,error=NULL,updated=? WHERE id=?",(a.now(),j['id']))
        return dict(j) if j else None

def transient(e):
    if isinstance(e,urllib.error.HTTPError):return e.code in (408,429,500,502,503,504)
    return isinstance(e,(urllib.error.URLError,TimeoutError,ConnectionError))

def worker(a,archive=False):
    while not a.STOP.is_set():
        j=claim(a,archive)
        if not j:a.STOP.wait(1);continue
        p=json.loads(j['payload'])
        tasks={'pilot':a.import_pilot,'manifest':a.load_manifest,'master':lambda:a.import_master(p),
               'frus':lambda:a.import_frus(p['volume']),'pdf':lambda:a.atlas02.get_pdf(a,p['key']),
               'oai':lambda:oai(a,p),'iiif':lambda:iiif(a,p)}
        try:
            for i in range(3):
                try:tasks[j['kind']]();break
                except Exception as e:
                    if not transient(e) or i==2:raise
                    delay=5*(2**i)
                    if isinstance(e,urllib.error.HTTPError) and e.headers:
                        retry=e.headers.get('Retry-After','')
                        if retry.isdigit():
                            delay=max(delay,int(retry))
                            if delay>120:raise
                        elif retry:raise
                    print('RETRY',j['id'],i+1,flush=True)
                    if a.STOP.wait(delay):raise RuntimeError('Interrupted retry; manual retry available')
            with a.db() as c:c.execute("UPDATE jobs SET status='done',updated=? WHERE id=?",(a.now(),j['id']))
        except Exception as e:
            with a.db() as c:
                c.execute("UPDATE jobs SET status='failed',error=?,updated=? WHERE id=?",(str(e)[:2000],a.now(),j['id']))
                c.execute("UPDATE collections SET status=CASE WHEN actual IS NULL THEN 'failed' ELSE status END,updated=? WHERE id=?",(a.now(),j['id']))
            print('FAILED',j['id'],str(e),flush=True)
        a.STOP.wait(1.0)

def stats(a):
    with a.db() as c:
        rows=[dict(r) for r in c.execute("SELECT kind,status,count(*) n FROM jobs GROUP BY kind,status ORDER BY kind,status")]
        n=c.execute("SELECT count(*) FROM records WHERE kind='archive_metadata'").fetchone()[0]
        caps=[r[0] for r in c.execute("SELECT id FROM collections WHERE id LIKE 'oai:%' AND manifest LIKE '%\"capped\":true%'")]
    return {'archive_metadata':n,'job_groups':rows,'oai_capped':caps,'worker_slots':2,'disk_free_bytes':shutil.disk_usage(a.DATA).free}
'''

TESTS = r'''
import json,tempfile,unittest,urllib.error
from pathlib import Path
from unittest.mock import patch
import atlas,atlas03
class Atlas03Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=atlas.DATA;atlas.DATA=Path(self.tmp.name);atlas.init()
    def tearDown(self):
        atlas.DATA=self.old;self.tmp.cleanup()
    def test_plan_replay(self):
        with atlas.db() as c:
            atlas03.enqueue_plan(atlas,c);n=c.execute('SELECT count(*) FROM jobs').fetchone()[0]
            atlas03.enqueue_plan(atlas,c);self.assertEqual(n,c.execute('SELECT count(*) FROM jobs').fetchone()[0])
            self.assertEqual(c.execute("SELECT count(*) FROM jobs WHERE kind='frus'").fetchone()[0],12)
    def test_claim_separation_and_pause(self):
        with atlas.db() as c:atlas03.enqueue_plan(atlas,c)
        self.assertIn(atlas03.claim(atlas,False)['kind'],('pilot','manifest','frus'))
        self.assertIn(atlas03.claim(atlas,True)['kind'],('pdf','oai','iiif'))
        with atlas.db() as c:c.execute("UPDATE meta SET value='1' WHERE key='paused'")
        self.assertIsNone(atlas03.claim(atlas,True))
    def test_oai_page(self):
        raw=b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords><record><header><identifier>x</identifier></header><metadata><title>Bank</title><date>1950</date></metadata></record><resumptionToken>next</resumptionToken></ListRecords></OAI-PMH>'
        rows,t=atlas03.oai_rows(raw,'https://aggregator.ekt.gr/x')
        self.assertEqual((len(rows),rows[0]['year'],t),(1,1950,'next'))
        with patch.object(atlas03,'fetch',return_value=(raw,None)):
            p={'key':'venizelosdig','page':1,'token':''};atlas03.oai(atlas,p);atlas03.oai(atlas,p)
        self.assertEqual(atlas.query({'collection':'oai:venizelosdig:0001'})['total'],1)
        with atlas.db() as c:self.assertEqual(c.execute("SELECT count(*) FROM jobs WHERE id='oai:venizelosdig:0002'").fetchone()[0],1)
        self.assertTrue(atlas.verify()['pass'])
    def test_oai_error(self):
        with self.assertRaises(ValueError):atlas03.oai_rows(b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><error code="badResumptionToken"/></OAI-PMH>','x')
        with self.assertRaises(ValueError):atlas03.oai_rows(b'<!DOCTYPE x><x/>','x')
    def test_iiif_versions(self):
        for d in [{'@type':'sc:Manifest','sequences':[{'canvases':[{'@id':'x','@type':'sc:Canvas'}]}]},
                  {'type':'Manifest','items':[{'id':'x','type':'Canvas'}]}]:
            r=atlas03.iiif_rows(json.dumps(d).encode(),'https://medusa.libver.gr/x')
            self.assertEqual(r[0]['status'],'canvas_metadata_not_image')
        with self.assertRaises(ValueError):atlas03.iiif_rows(b'{"type":"Collection"}','x')
    def test_allowlist_retry(self):
        self.assertTrue(atlas03.allowed(atlas03.OAI));self.assertFalse(atlas03.allowed('http://aggregator.ekt.gr/x'))
        self.assertFalse(atlas03.allowed('https://aggregator.ekt.gr@evil.example/x'))
        self.assertFalse(atlas03.allowed('https://evil.example/x'))
        self.assertTrue(atlas03.transient(urllib.error.URLError('timeout')))
        self.assertFalse(atlas03.transient(ValueError('bad data')))
    def test_archive_stats(self):
        self.assertEqual(atlas03.stats(atlas)['worker_slots'],2)
'''

def replace(s,old,new):
    if s.count(old)!=1:raise RuntimeError('Unexpected base code: '+old[:100])
    return s.replace(old,new,1)

def stage(target,root):
    for name in ('atlas.py','atlas02.py','adapt.cjs','Start-Atlas.ps1','README.md','apply_update.py','Update-Atlas.ps1','web/index.html','web/app.js','web/style.css','tests/test_atlas.py','tests/test_atlas02.py'):
        dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target/name,dest)
    def edit(name,fn):
        p=root/name;p.write_text(fn(p.read_text(encoding='utf-8-sig')),encoding='utf-8')
    (root/'atlas03.py').write_text(MODULE,encoding='utf-8')
    (root/'tests/test_atlas03.py').write_text(TESTS,encoding='utf-8')
    edit('atlas02.py',lambda s:replace(s,"VERSION='0.2.0'","VERSION='0.3.0'"))
    def core(s):
        s=replace(s,'import atlas02, sys','import atlas02, atlas03, sys')
        s=replace(s,"'frus1961-63v16']","'frus1961-63v16']+atlas03.EXTRA")
        s=replace(s,"tmp=target.with_suffix('.tmp');tmp.write_bytes(raw);os.replace(tmp,target)","tmp=target.with_name(target.name+'.'+secrets.token_hex(8)+'.tmp');tmp.write_bytes(raw);os.replace(tmp,target)")
        a=s.index('def worker():');b=s.index('\ndef query(',a)
        s=s[:a]+"def worker():\n    atlas03.worker(sys.modules[__name__])\n"+s[b:]
        s=replace(s,"if u.path=='/api/stats':return self.reply(stats())","if u.path=='/api/stats':return self.reply(dict(stats(),harvest=atlas03.stats(sys.modules[__name__])))")
        s=replace(s,"elif self.path=='/api/frus':","elif self.path=='/api/harvest':atlas03.enqueue_plan(sys.modules[__name__],c)\n                elif self.path=='/api/frus':")
        s=replace(s,"t=threading.Thread(target=worker,daemon=True);t.start();url=","t=threading.Thread(target=worker,daemon=True);t.start();other=threading.Thread(target=atlas03.worker,args=(sys.modules[__name__],True),daemon=True);other.start();url=")
        s=replace(s,"t.join(timeout=3)","t.join(timeout=3);other.join(timeout=3)")
        return s
    edit('atlas.py',core)
    edit('apply_update.py',lambda s:s.replace("'tests/test_atlas02.py')","'tests/test_atlas02.py','atlas03.py','tests/test_atlas03.py')").replace('upgrade-02-','upgrade-03-').replace('0.2.0','0.3.0'))
    def html(s):
        s=replace(s,'Research workstation / 0.2','Research workstation / 0.3')
        s=replace(s,'Ανάκτηση 5 τόμων FRUS','Ανάκτηση 12 τόμων FRUS')
        s=replace(s,'<p id="statusline"></p>','<p id="statusline"></p><button data-action="harvest">Μαζική ανάκτηση · FRUS / EKT / IIIF / PDF</button><pre id="harvest-status"></pre>')
        return replace(s,'Μία εργασία κάθε φορά.','Έως δύο ανεξάρτητες εργασίες. Η ανάκτηση OAI-PMH περιορίζεται σε 30 σελίδες ανά συλλογή· τα IIIF είναι μεταδεδομένα, όχι εικόνες.')
    edit('web/index.html',html)
    def js(s):
        return s+'\nasync function harvestStatus(){try{const d=await api("stats");$("harvest-status").textContent=JSON.stringify(d.harvest,null,2)}catch(e){err(e)}}\nharvestStatus();setInterval(harvestStatus,5000);\n'
    edit('web/app.js',js)
    with (root/'README.md').open('a',encoding='utf-8') as f:f.write('\n## 0.3\nTwo bounded worker lanes, 12 FRUS volumes, 2 EKT EDM sets (30 pages each), 10 Medusa IIIF manifests, metadata only, 3 PDF jobs. SHA-256 snapshots and limited transient retries; capped sets are not complete. No OCR or image harvesting.\n')

def main():
    p=argparse.ArgumentParser();p.add_argument('--target',required=True);p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    target=Path(a.target).resolve()
    with socket.socket() as sock:
        sock.settimeout(.5)
        if sock.connect_ex(('127.0.0.1',a.port))==0:raise RuntimeError('Stop existing Atlas server with Ctrl+C before updating')
    if "VERSION='0.3.0'" in (target/'atlas02.py').read_text(encoding='utf-8-sig'):
        print('0.3.0 already installed; no code replaced');return
    if "VERSION='0.2.0'" not in (target/'atlas02.py').read_text(encoding='utf-8-sig'):raise RuntimeError('Expected Atlas 0.2.0')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);stage(target,root)
        subprocess.run([sys.executable,str(root/'apply_update.py'),'--target',str(target),'--port',str(a.port)],check=True)
if __name__=='__main__':main()
