"""Atlas Workstation 0.2 — local, read-only remote acquisition, no paid services."""
import atlas02, atlas03, sys
import argparse, csv, hashlib, io, json, os, re, secrets, shutil, sqlite3, subprocess, threading, time, unicodedata, urllib.request, urllib.parse, webbrowser, xml.etree.ElementTree as ET
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('ATLAS_DATA',ROOT/'data')).resolve()
REPO='https://raw.githubusercontent.com/babis96/Atlas-of-Power/'
PILOT='68e1e1d80702000475ab2739ec2a3b92f44f7e31'
MASTER='003a675b1f57ab6bbfd55c1650d88e2cff73495d'
PILOT_PATH='research/greek-dictatorship-pilot/index.html'
MANIFEST_PATH='docs/atlas-02/collections.json'
CORE_PATH='docs/atlas-02/search-core.js'
PILOT_BLOB='014a5056218a56d7548e7157537c3a327c8046fb'
MANIFEST_BLOB='a32883b7d83fe66b853c2f299a075eaec0bd144f'
CORE_BLOB='708fd1d8801ef448371a5b0c0227b6fc06d974ea'
FRUS_REV='e971439bc93cff20e2e72f7ed8a70118b336b954'
FRUS_BLOBS={
    "frus1955-57v12": "bb69812017b20a9c1cb8e910d2eb5bff04322a9c",
    "frus1958-60v12": "da5a17db1322bd037d7142dd3f96adb2a8e04836",
    "frus1964-68v16": "bae11a4a38e4d37a2d2775492a077a8a7fb0241b",
    "frus1969-76v29": "94bc108cd7f1d88be28985146ed12ca2e25d6550",
    "frus1969-76v30": "d41f1a138c9e2e9daaca1ab46db48f2e1efac0c6",
    "frus1977-80v21": "f21bd08df0f4fda243860da183085430224ec16d"
}
VOLUMES=['frus1944v05','frus1947v05','frus1950v05','frus1955-57v24','frus1961-63v16']+atlas03.EXTRA+list(FRUS_BLOBS)
MAX_BYTES=100*1024*1024
SCHEMA='''
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS objects(sha256 TEXT PRIMARY KEY,git_blob TEXT NOT NULL,bytes INTEGER NOT NULL,path TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS acquisitions(url TEXT NOT NULL,sha256 TEXT NOT NULL REFERENCES objects(sha256),retrieved TEXT NOT NULL,PRIMARY KEY(url,sha256));
CREATE TABLE IF NOT EXISTS collections(id TEXT PRIMARY KEY,label TEXT NOT NULL,domain TEXT NOT NULL,expected INTEGER,rights TEXT NOT NULL,origin TEXT NOT NULL,manifest TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',actual INTEGER,object_sha TEXT REFERENCES objects(sha256),updated TEXT);
CREATE TABLE IF NOT EXISTS records(pk INTEGER PRIMARY KEY,collection TEXT NOT NULL REFERENCES collections(id),source_id TEXT NOT NULL,kind TEXT NOT NULL,label TEXT NOT NULL,detail TEXT NOT NULL,year INTEGER,end_year INTEGER,source TEXT NOT NULL,rights TEXT NOT NULL,status TEXT NOT NULL,payload TEXT NOT NULL,UNIQUE(collection,source_id));
CREATE INDEX IF NOT EXISTS records_collection_year ON records(collection,year,end_year);
CREATE INDEX IF NOT EXISTS records_kind ON records(kind,year);
CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(text, tokenize='unicode61 remove_diacritics 2');
CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,kind TEXT NOT NULL,label TEXT NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'queued',attempts INTEGER NOT NULL DEFAULT 0,error TEXT,updated TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status,kind,id);
'''
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def dumps(v): return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def fold(s): return ''.join(x for x in unicodedata.normalize('NFD',str(s or '')) if unicodedata.category(x)!='Mn').lower().replace('ς','σ')
def git_blob(raw): return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *exc):
        try: return super().__exit__(*exc)
        finally: self.close()

def db():
    DATA.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DATA/'atlas.sqlite',timeout=30,factory=ClosingConnection);c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=30000');return c

def init():
    with db() as c:
        c.execute('PRAGMA journal_mode=WAL');c.executescript(SCHEMA)
        c.execute("INSERT OR IGNORE INTO meta VALUES('schema','1')");atlas02.migrate(c)
        c.execute("INSERT OR IGNORE INTO meta VALUES('paused','0')")
        c.execute("UPDATE jobs SET status='queued',error='Interrupted; safe replay',updated=? WHERE status='running'",(now(),))
        for id,kind,label in [('pilot','pilot','Δικτατορία / ανασυγκρότηση'),('manifest','manifest','Κεντρικό Atlas — κατάλογος συλλογών')]: enqueue(c,id,kind,label,{})

def enqueue(c,id,kind,label,payload):
    c.execute('INSERT OR IGNORE INTO jobs(id,kind,label,payload,updated) VALUES(?,?,?,?,?)',(id,kind,label,dumps(payload),now()))
def put_object(raw,url):
    sha=hashlib.sha256(raw).hexdigest();g=git_blob(raw);rel=Path('objects')/sha[:2]/sha;target=DATA/rel
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=sha:
        tmp=target.with_name(target.name+'.'+secrets.token_hex(8)+'.tmp');tmp.write_bytes(raw);os.replace(tmp,target)
    with db() as c:
        c.execute('INSERT OR IGNORE INTO objects VALUES(?,?,?,?,?)',(sha,g,len(raw),rel.as_posix(),now()))
        c.execute('INSERT OR IGNORE INTO acquisitions VALUES(?,?,?)',(url,sha,now()))
    return sha

def read_object(sha):
    with db() as c: r=c.execute('SELECT path FROM objects WHERE sha256=?',(sha,)).fetchone()
    if not r: raise ValueError('object missing')
    raw=(DATA/r['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError('object checksum mismatch')
    return raw

def acquire(url,expected=None):
    # Only callers with fixed upstreams or verified manifests may call this.
    if urllib.parse.urlsplit(url).hostname!='raw.githubusercontent.com': raise ValueError('unapproved upstream')
    if expected:
        if not re.fullmatch(r'[0-9a-f]{40}',expected): raise ValueError('invalid expected blob')
        with db() as c: r=c.execute('SELECT sha256 FROM objects WHERE git_blob=? LIMIT 1',(expected,)).fetchone()
        if r:
            raw=read_object(r[0])
            with db() as c:c.execute('INSERT OR IGNORE INTO acquisitions VALUES(?,?,?)',(url,r[0],now()))
            return raw,r[0]
    if shutil.disk_usage(DATA).free < 2*1024**3: raise RuntimeError('Less than 2 GiB free; free disk space before retrying')
    req=urllib.request.Request(url,headers={'User-Agent':'Atlas-Workstation/0.1 (local research)','Accept':'*/*'})
    with urllib.request.urlopen(req,timeout=60) as resp:
        if urllib.parse.urlsplit(resp.geturl()).hostname!='raw.githubusercontent.com': raise ValueError('unexpected redirect')
        raw=resp.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError('file exceeds 100 MiB limit')
    if expected and git_blob(raw)!=expected: raise ValueError('Git blob mismatch: '+url)
    return raw,put_object(raw,url)

def collection(c,id,label,domain,expected,rights,origin,manifest):
    c.execute('''INSERT INTO collections(id,label,domain,expected,rights,origin,manifest) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET label=excluded.label,domain=excluded.domain,expected=excluded.expected,rights=excluded.rights,origin=excluded.origin,manifest=excluded.manifest''',(id,label,domain,expected,rights,origin,dumps(manifest)))
def years(date):
    m=re.match(r'^(\d{4})(?:\s*[–—-]\s*(\d{4})(?!\d))?',str(date or ''))
    return (int(m[1]),int(m[2] or m[1])) if m else (None,None)
def as_year(x):
    if isinstance(x,int) and 1<=x<=9999:return x
    return years(x)[0]
def pilot_rows(raw,expected=2997,economic=1033):
    m=re.search(rb'<script type="application/json" id="data">(.*?)</script>',raw,re.S)
    if not m:raise ValueError('embedded pilot data not found')
    data=json.loads(m[1]);rows=data['rows']
    if len(rows)!=expected or sum(bool(r.get('category') and r.get('evidence_status')) for r in rows)!=economic:raise ValueError('pilot baseline mismatch')
    if len({r['id'] for r in rows})!=expected:raise ValueError('duplicate pilot ids')
    out=[]
    for r in rows:
        a,b=years(r.get('date'));label=' · '.join(str(r[k]) for k in ('subject','object') if r.get(k)) or r.get('title') or r['id']
        detail=' · '.join(str(r[k]) for k in ('predicate','summary','evidence','archive_ref','limit') if r.get(k))
        out.append(dict(id=r['id'],kind=r.get('kind','document'),label=label,detail=detail,year=a,end=b,source=r.get('source',''),rights='Source-specific; see original evidence',status=r.get('evidence_status') or r.get('grade') or 'source_record',payload=r))
    return out

def insert_records(cid,rows,sha,expected=None):
    if expected is not None and len(rows)!=expected:raise ValueError(f'count mismatch: {len(rows)} != {expected}')
    ids=[str(r['id']) for r in rows]
    if len(set(ids))!=len(ids) or any(not x for x in ids):raise ValueError('duplicate or empty source-local IDs')
    with db() as c:
        c.execute('DELETE FROM search_index WHERE rowid IN (SELECT pk FROM records WHERE collection=?)',(cid,))
        c.execute('DELETE FROM records WHERE collection=?',(cid,))
        for r in rows:
            payload=r.get('payload',r);label=str(r.get('label') or r['id']);detail=str(r.get('detail') or '')
            v=(cid,str(r['id']),str(r.get('kind') or r.get('domain') or 'source_record'),label,detail,as_year(r.get('year')),as_year(r.get('end')) or as_year(r.get('year')),str(r.get('source') or ''),str(r.get('rights') or ''),str(r.get('status') or 'source_record'),dumps(payload))
            k=c.execute('INSERT INTO records(collection,source_id,kind,label,detail,year,end_year,source,rights,status,payload) VALUES(?,?,?,?,?,?,?,?,?,?,?)',v).lastrowid
            c.execute('INSERT INTO search_index(rowid,text) VALUES(?,?)',(k,fold(' '.join([label,detail,v[1],v[2],v[7],v[9],str(r.get('keywords','')),str(r.get('attribution','')),str(payload.get('date',''))]))))
        c.execute("UPDATE collections SET status='indexed',actual=?,object_sha=?,updated=? WHERE id=?",(len(rows),sha,now(),cid))

def import_pilot():
    raw,sha=acquire(REPO+PILOT+'/'+PILOT_PATH,PILOT_BLOB)
    rows=pilot_rows(raw)
    with db() as c:collection(c,'pilot','Δικτατορία · 1940–1985','historical',2997,'Source-specific; no inferred ownership',REPO+PILOT+'/'+PILOT_PATH,{'commit':PILOT,'blob':PILOT_BLOB,'economic':1033})
    insert_records('pilot',rows,sha,2997)

def load_manifest():
    raw,sha=acquire(REPO+MASTER+'/'+MANIFEST_PATH,MANIFEST_BLOB);m=json.loads(raw);cs=m['collections']
    if len(cs)!=408 or len({x['id'] for x in cs})!=len(cs):raise ValueError('master manifest mismatch')
    with db() as c:
        for item in cs:
            cid='master:'+item['id'];collection(c,cid,item['label'],item['domain'],item['count'],item['rights'],f"https://github.com/babis96/Atlas-of-Power/blob/{item['commit']}/{item['origin_path']}",item)
            enqueue(c,cid,'master',item['label'],item)
        c.execute("INSERT OR REPLACE INTO meta VALUES('master_manifest_sha',?)",(sha,))

def safe_path(p):
    if not isinstance(p,str) or p.startswith('/') or any(x in ('','..','.') for x in p.split('/')):raise ValueError('invalid repo path')
    return urllib.parse.quote(p,safe='/')
def master_rows(core,raw,item):
    node=os.environ.get('ATLAS_NODE') or shutil.which('node')
    if not node:raise RuntimeError('Node.js required for existing Atlas adapters; install it and retry')
    request=dumps({'collection':item,'raw':raw.decode('utf-8-sig'),'core':core.decode('utf-8-sig')})
    out=subprocess.run([node,str(ROOT/'adapt.cjs')],input=request.encode(),capture_output=True,timeout=180)
    if out.returncode:raise ValueError('Atlas adapter: '+out.stderr.decode('utf-8','replace')[-1000:])
    rows=json.loads(out.stdout)
    if not isinstance(rows,list):raise ValueError('invalid adapter output')
    return rows

def import_master(item):
    core,_=acquire(REPO+MASTER+'/'+CORE_PATH,CORE_BLOB)
    candidates=[REPO+MASTER+'/docs/'+safe_path(item['path']),REPO+item['commit']+'/'+safe_path(item['origin_path'])]
    err=[]
    for url in dict.fromkeys(candidates):
        try:raw,sha=acquire(url,item['blob']);break
        except Exception as e:err.append(str(e))
    else:raise ValueError(' / '.join(err))
    rows=master_rows(core,raw,item)
    insert_records('master:'+item['id'],rows,sha,item['count'])

def frus_rows(raw,volume):
    ns={'t':'http://www.tei-c.org/ns/1.0'};root=ET.fromstring(raw);out=[]
    for x in root.findall('.//t:div',ns):
        xid=x.attrib.get('{http://www.w3.org/XML/1998/namespace}id','')
        if not re.fullmatch(r'd\d+[a-z]?',xid):continue
        h=x.find('t:head',ns);date=x.find('.//t:dateline/t:date',ns);text=' '.join(' '.join(x.itertext()).split());title=' '.join(' '.join(h.itertext()).split()) if h is not None else xid
        d=date.attrib.get('when','') if date is not None else '';source=f'https://history.state.gov/historicaldocuments/{volume}/{xid}'
        out.append(dict(id=volume+'/'+xid,kind='document',label=title,detail=text,year=years(d)[0],source=source,rights='FRUS source; per-document rights may vary; local research only',status='retrieved_document_not_claim',payload={'volume':volume,'document':xid,'date':d,'text':text,'source':source}))
    if not out:raise ValueError('No FRUS documents found')
    return out

def import_frus(volume):
    if volume not in VOLUMES:raise ValueError('unknown FRUS volume')
    blob=FRUS_BLOBS.get(volume)
    rev=FRUS_REV if blob else 'master'
    url=f'https://raw.githubusercontent.com/HistoryAtState/frus/{rev}/volumes/{volume}.xml'
    raw,sha=acquire(url,blob)
    rows=frus_rows(raw,volume)
    cid='frus:'+volume
    with db() as c:collection(c,cid,volume,'archive',None,'FRUS source-specific; local research',url,{'retrieved_sha256':sha,'ref':rev if blob else 'master (retrieval snapshot, not immutable remote pin)'})
    insert_records(cid,rows,sha)

STOP=threading.Event()
def worker():
    atlas03.worker(sys.modules[__name__])

def query(params,limit=60):
    q=params.get('q','').strip();cid=params.get('collection','');kind=params.get('kind','');lo=params.get('from','');hi=params.get('to','');offset=max(0,min(10000000,int(params.get('offset','0'))));where=[];args=[];join=''
    if q:
        ts=re.findall(r'[^\W_]+',fold(q),re.UNICODE)[:20]
        if not ts:return {'total':0,'rows':[]}
        join=' JOIN search_index s ON s.rowid=r.pk';where.append('s.text MATCH ?');args.append(' AND '.join('"'+t+'"*' for t in ts))
    for col,val in [('collection',cid),('kind',kind)]:
        if val:where.append('r.'+col+'=?');args.append(val)
    if lo or hi:
        l=int(lo or 1);h=int(hi or 9999)
        if not 1<=l<=h<=9999:raise ValueError('invalid year range')
        where+=['r.year<=?','r.end_year>=?'];args += [h,l]
    w=' WHERE '+' AND '.join(where) if where else ''
    with db() as c:
        count=c.execute('SELECT count(*) FROM records r'+join+w,args).fetchone()[0]
        rows=c.execute('SELECT r.pk,r.collection,r.source_id,r.kind,r.label,substr(r.detail,1,700) detail,r.year,r.end_year,r.source,r.rights,r.status FROM records r'+join+w+' ORDER BY r.pk LIMIT ? OFFSET ?',args+[limit,offset]).fetchall()
    return {'total':count,'rows':[dict(r) for r in rows],'offset':offset,'limit':limit}

def stats():
    with db() as c:
        scalar=lambda sql:c.execute(sql).fetchone()[0]
        return {'version':atlas02.VERSION,'pilot':scalar("SELECT count(*) FROM records WHERE collection='pilot'"),'master':scalar("SELECT count(*) FROM records WHERE collection LIKE 'master:%'"),'frus':scalar("SELECT count(*) FROM records WHERE collection LIKE 'frus:%'"),'collections':scalar("SELECT count(*) FROM collections WHERE status='indexed'"),'catalogued':scalar('SELECT count(*) FROM collections'),'bytes':scalar('SELECT coalesce(sum(bytes),0) FROM objects'),'paused':scalar("SELECT value FROM meta WHERE key='paused'")=='1','jobs':dict(c.execute('SELECT status,count(*) FROM jobs GROUP BY status').fetchall()),'node':bool(os.environ.get('ATLAS_NODE') or shutil.which('node')),'pilot_commit':PILOT,'master_commit':MASTER}

def economics():
    with db() as c:rows=c.execute("SELECT payload FROM records WHERE collection='pilot' AND kind='financial_observation'").fetchall()
    groups={}
    for row in rows:
        r=json.loads(row[0]);v=r.get('amount');date=r.get('date','')
        if isinstance(v,(int,float)) and not isinstance(v,bool) and re.fullmatch(r'\d{4}',str(date)):
            key=(str(r.get('subject','')),str(r.get('object','')),str(r.get('predicate','')),str(r.get('unit','')))
            groups.setdefault(key,[]).append({'year':int(date),'value':v,'id':r['id'],'source':r.get('source','')})
    return [{'label':' · '.join(k),'points':sorted(v,key=lambda x:x['year'])} for k,v in sorted(groups.items()) if len(v)>=2]

def verify():
    with db() as c:
        integrity=c.execute('PRAGMA integrity_check').fetchone()[0];fk=len(c.execute('PRAGMA foreign_key_check').fetchall());rows=c.execute('SELECT count(*) FROM records').fetchone()[0];fts=c.execute('SELECT count(*) FROM search_index').fetchone()[0];missing=c.execute('SELECT count(*) FROM records r LEFT JOIN search_index s ON r.pk=s.rowid WHERE s.rowid IS NULL').fetchone()[0];mismatch=c.execute("SELECT count(*) FROM collections c LEFT JOIN (SELECT collection,count(*) n FROM records GROUP BY collection) r ON c.id=r.collection WHERE c.status='indexed' AND (c.actual IS NULL OR c.actual<>coalesce(r.n,0) OR (c.expected IS NOT NULL AND c.actual<>c.expected))").fetchone()[0]
    return {'integrity':integrity,'foreign_key_errors':fk,'records':rows,'fts':fts,'missing_index':missing,'collection_count_mismatch':mismatch,'pass':integrity=='ok' and fk==0 and rows==fts and missing==0 and mismatch==0}

def backup():
    dest=DATA/'backups';dest.mkdir(exist_ok=True);target=dest/('atlas-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite');tmp=target.with_suffix('.tmp')
    with db() as src,sqlite3.connect(tmp,factory=ClosingConnection) as out:src.backup(out)
    os.replace(tmp,target);return str(target)

TOKEN=secrets.token_urlsafe(32)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,v,code=200,typ='application/json; charset=utf-8'):
        b=dumps(v).encode() if typ.startswith('application/json') else v;self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}':return self.reply({'error':'invalid host'},403)
        u=urllib.parse.urlsplit(self.path);p={k:v[-1] for k,v in urllib.parse.parse_qs(u.query).items()}
        try:
            if u.path in ('/','/app.js','/style.css'):
                name={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[u.path];return self.reply((ROOT/'web'/name).read_bytes(),typ={'index.html':'text/html; charset=utf-8','app.js':'text/javascript; charset=utf-8','style.css':'text/css; charset=utf-8'}[name])
            if u.path in ('/api/pages','/api/page-image'):
                import atlas_pages
                with db() as c:
                    image=u.path=='/api/page-image'
                    data=atlas_pages.read(c,DATA,p,image)
                    if image:return self.reply(data,typ='image/jpeg')
                    return self.reply(data)
            if u.path=='/api/frus-subjects':
                import atlas_frus
                with db() as c:
                    return self.reply(atlas_frus.subjects(c,DATA,p))
            if u.path=='/api/newspapers':
                import atlas_newspapers
                with db() as c:
                    return self.reply(atlas_newspapers.browse(c,DATA,p))
            if u.path=='/api/period':
                import atlas_period
                with db() as c:
                    return self.reply(atlas_period.period(c,DATA,p))

            if u.path=='/api/review':
                import atlas_review
                return self.reply(atlas_review.read(DATA,p))
            if u.path=='/api/mentions':
                import atlas_mentions
                return self.reply(atlas_mentions.read(DATA,p))
            if u.path=='/api/ownership':
                import atlas_ownership
                return self.reply(atlas_ownership.read(DATA,p))
            if u.path=='/api/knowledge':
                import atlas_knowledge
                return self.reply(atlas_knowledge.read(DATA,p))
            if u.path=='/api/register':
                import atlas_register
                with db() as c:
                    return self.reply(atlas_register.register(c,DATA,fold,p))
            if u.path=='/api/history':
                import atlas_history
                with db() as c:
                    return self.reply(atlas_history.browse(c,DATA,p))
            if u.path=='/api/network':
                import atlas_network
                with db() as c:
                    return self.reply(atlas_network.explore(c,fold,p))
            if u.path=='/api/library':return self.reply(atlas02.library(sys.modules[__name__],p))
            if u.path=='/api/object':
                r=atlas02.object_info(sys.modules[__name__],p.get('sha',''));return self.reply(r or {'error':'not found'},200 if r else 404)
            if u.path=='/api/notes':return self.reply(atlas02.notes(sys.modules[__name__]))
            if u.path=='/api/claims':return self.reply(atlas02.claims(sys.modules[__name__],p))
            if u.path=='/api/object-qa':return self.reply(atlas02.audit_objects(sys.modules[__name__]))
            if u.path=='/api/session':return self.reply({'token':TOKEN})
            if u.path=='/api/stats':return self.reply(dict(stats(),harvest=atlas03.stats(sys.modules[__name__])))
            if u.path=='/api/records':return self.reply(query(p))
            if u.path=='/api/economics':return self.reply(economics())
            if u.path=='/api/qa':return self.reply(verify())
            if u.path=='/api/export':return self.reply(query(p,limit=1000))
            with db() as c:
                if u.path=='/api/collections':return self.reply([dict(r) for r in c.execute('SELECT id,label,domain,expected,actual,rights,origin,status FROM collections ORDER BY domain,label')])
                if u.path=='/api/jobs':return self.reply([dict(r) for r in c.execute("SELECT id,kind,label,status,attempts,error,updated FROM jobs ORDER BY CASE status WHEN 'running' THEN 0 WHEN 'failed' THEN 1 WHEN 'queued' THEN 2 ELSE 3 END,updated DESC LIMIT 500")])
                if u.path=='/api/record':
                    r=c.execute('SELECT * FROM records WHERE pk=?',(int(p.get('id','0')),)).fetchone()
                    if not r:return self.reply({'error':'not found'},404)
                    result=dict(r)
                    if r['collection'] in ('master:eurostat_fiscal','master:seemhn_fiscal_trade'):
                        from atlas_ds_fiscal import eurostat_observation, seemhn_observation
                        try:
                            observation=(eurostat_observation(r) if r['collection']=='master:eurostat_fiscal'
                                         else seemhn_observation(r))
                        except ValueError as exc:
                            result['fiscal_observation']={'status':'unverified','reason':str(exc)}
                        else:
                            if observation['value'] is not None:
                                observation['value']=format(observation['value'],'f')
                            observation.setdefault('status','reported_value')
                            result['fiscal_observation']=observation
                    base,sep,num=r['source'].partition('#page=')
                    if sep and num.isdecimal() and (DATA/'pages.sqlite').exists():
                        doc=c.execute('SELECT id FROM library_documents WHERE source=?',(base,)).fetchone()
                        if doc:result['pdf']=dict(id=doc[0],page=int(num))
                    return self.reply(result)
            return self.reply({'error':'not found'},404)
        except (ValueError,TypeError) as e:return self.reply({'error':str(e)},400)
        except Exception as e:return self.reply({'error':str(e)},500)
    def do_POST(self):
        host=f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host')!=host or self.headers.get('X-Atlas-Token')!=TOKEN or self.headers.get('Origin') not in (None,'http://'+host):return self.reply({'error':'forbidden'},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<=n<=65536:raise ValueError('request too large')
            raw=self.rfile.read(n)
            if self.path=='/api/review':
                import atlas_review
                return self.reply(
                    atlas_review.write(DATA,json.loads(raw))
                )
            if self.path=='/api/note':return self.reply({'id':atlas02.save_note(sys.modules[__name__],json.loads(raw))})
            with db() as c:
                if self.path=='/api/pause':c.execute("UPDATE meta SET value='1' WHERE key='paused'")
                elif self.path=='/api/resume':c.execute("UPDATE meta SET value='0' WHERE key='paused'")
                elif self.path=='/api/retry':c.execute("UPDATE jobs SET status='queued',error=NULL,updated=? WHERE status='failed'",(now(),))
                elif self.path=='/api/harvest':atlas03.enqueue_plan(sys.modules[__name__],c)
                elif self.path=='/api/frus':
                    for v in VOLUMES:enqueue(c,'frus:'+v,'frus',v,{'volume':v})
                elif self.path=='/api/pdfs':
                    for key,(title,url) in atlas02.PDFS.items():enqueue(c,'pdf:'+key,'pdf',title,{'key':key})
                elif self.path=='/api/backup':return self.reply({'path':backup()})
                else:return self.reply({'error':'not found'},404)
            return self.reply({'ok':True})
        except Exception as e:return self.reply({'error':str(e)},400)

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['serve','qa','backup'],nargs='?',default='serve');p.add_argument('--port',type=int,default=8765);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    if a.action!='serve':
        if not (DATA/'atlas.sqlite').exists():raise SystemExit('Start Atlas first.')
        print(dumps(verify()) if a.action=='qa' else backup());return
    # Bind first: a second server cannot reset an active worker's job state.
    server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler);init();t=threading.Thread(target=worker,daemon=True);t.start();other=threading.Thread(target=atlas03.worker,args=(sys.modules[__name__],True),daemon=True);other.start();url=f'http://127.0.0.1:{a.port}/';print('Atlas Workstation:',url,'\nData:',DATA,'\nCtrl+C to stop; work resumes next start.',flush=True)
    if not a.no_browser:threading.Timer(.6,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:STOP.set();server.server_close();t.join(timeout=3);other.join(timeout=3)
if __name__=='__main__':main()
