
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
