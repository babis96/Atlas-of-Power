"""Additive workstation services. No identity joins or automatic publication."""
import hashlib, json, os, re, shutil, sqlite3, urllib.request, urllib.parse
from pathlib import Path
VERSION='0.3.1'
PDFS={
 'usda-pl480':('USDA · PL480 and the Greek economy (1964)','https://esmis.nal.usda.gov/sites/default/release-files/jq085j963/dj52w801q/9306t280t/ERSF-01-07-1964_Contribution_of_Public_Law_480_to_Development_of_the_Greek_Economy.pdf'),
 'wb-db32a':('World Bank · DB-32a (1967)','https://documents1.worldbank.org/curated/en/332371468250304921/pdf/multi0page.pdf'),
 'wb-965':('World Bank · report 965','https://documents1.worldbank.org/curated/en/377941468914980714/pdf/multi0page.pdf'),
}
DDL='''
CREATE TABLE IF NOT EXISTS research_notes(id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, collection TEXT, source_id TEXT, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS library_documents(id TEXT PRIMARY KEY, title TEXT NOT NULL, source TEXT NOT NULL, sha256 TEXT NOT NULL REFERENCES objects(sha256), rights TEXT NOT NULL, created TEXT NOT NULL);
'''
def migrate(c):
    c.executescript(DDL)
    c.execute("INSERT OR REPLACE INTO meta VALUES('schema','2')")
def library(a,p):
    offset=max(0,int(p.get('offset','0')));q=p.get('q','').strip();like='%'+q.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
    with a.db() as c:
        sql="FROM objects o LEFT JOIN (SELECT sha256,min(url) url,count(*) urls FROM acquisitions GROUP BY sha256) x ON x.sha256=o.sha256 LEFT JOIN (SELECT sha256,min(title) title FROM library_documents GROUP BY sha256) l ON l.sha256=o.sha256 WHERE (coalesce(x.url,'') LIKE ? ESCAPE '\\' OR coalesce(l.title,'') LIKE ? ESCAPE '\\' OR o.sha256 LIKE ? ESCAPE '\\')"
        n=c.execute('SELECT count(*) '+sql,(like,like,like)).fetchone()[0]
        rows=c.execute('SELECT o.sha256,o.git_blob,o.bytes,o.created,x.url,x.urls,l.title '+sql+' ORDER BY o.created DESC,o.sha256 LIMIT 60 OFFSET ?',(like,like,like,offset)).fetchall()
    return {'total':n,'rows':[dict(r) for r in rows],'offset':offset}
def get_pdf(a,key):
    title,url=PDFS[key]
    with a.db() as c:
        existing=c.execute('SELECT sha256 FROM library_documents WHERE id=?',(key,)).fetchone()
    if existing:
        a.read_object(existing[0]);return
    if shutil.disk_usage(a.DATA).free<2*1024**3:raise RuntimeError('Less than 2 GiB free')
    host=urllib.parse.urlsplit(url).hostname
    class SameHost(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            u=urllib.parse.urlsplit(newurl)
            if u.scheme!='https' or u.hostname!=host:raise ValueError('PDF redirect outside approved host')
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    req=urllib.request.Request(url,headers={'User-Agent':'Atlas-Workstation/0.2 (local research)'})
    try:
        with urllib.request.build_opener(SameHost()).open(req,timeout=60) as r:raw=r.read(a.MAX_BYTES+1)
    except urllib.error.URLError as e:
        import ssl
        if os.name!='nt' or host!='documents1.worldbank.org' or not isinstance(e.reason,ssl.SSLCertVerificationError):raise
        raw=windows_pdf(a,url)
    if len(raw)>a.MAX_BYTES or not raw.startswith(b'%PDF-'):raise ValueError('Not a valid PDF header or exceeds limit')
    sha=a.put_object(raw,url)
    with a.db() as c:c.execute('INSERT OR IGNORE INTO library_documents VALUES(?,?,?,?,?,?)',(key,title,url,sha,'Publicly accessible report; local research only; redistribution rights not verified',a.now()))
def object_info(a,sha):
    if not re.fullmatch('[a-f0-9]{64}',sha):raise ValueError('Invalid SHA-256')
    with a.db() as c:
        obj=c.execute('SELECT * FROM objects WHERE sha256=?',(sha,)).fetchone()
        if not obj:return None
        urls=[dict(r) for r in c.execute('SELECT url,retrieved FROM acquisitions WHERE sha256=?',(sha,))]
        linked=[dict(r) for r in c.execute('SELECT id,label,rights,actual FROM collections WHERE object_sha=?',(sha,))]
    return {'object':dict(obj),'urls':urls,'collections':linked}
def audit_objects(a):
    with a.db() as c:rows=c.execute('SELECT sha256,path,bytes FROM objects').fetchall()
    errors=[]
    for r in rows:
        try:
            p=(a.DATA/r['path']).resolve()
            if not p.is_relative_to(a.DATA.resolve()/'objects'):raise ValueError('invalid object path')
            h=hashlib.sha256();n=0
            with p.open('rb') as f:
                for block in iter(lambda:f.read(1024*1024),b''):h.update(block);n+=len(block)
            if h.hexdigest()!=r['sha256'] or n!=r['bytes']:raise ValueError('checksum/size mismatch')
        except Exception as e:errors.append({'sha256':r['sha256'],'error':str(e)})
    return {'checked':len(rows),'errors':errors,'pass':not errors}
def notes(a):
    with a.db() as c:return [dict(r) for r in c.execute('SELECT * FROM research_notes ORDER BY id DESC LIMIT 500')]
def save_note(a,p):
    title=str(p.get('title','')).strip();body=str(p.get('body','')).strip();cid=p.get('collection');sid=p.get('source_id')
    if not title or len(title)>200 or not body or len(body)>12000:raise ValueError('Title/body missing or too long')
    with a.db() as c:
        if cid or sid:
            if not cid or not sid or not c.execute('SELECT 1 FROM records WHERE collection=? AND source_id=?',(cid,sid)).fetchone():raise ValueError('Record reference not found')
        return c.execute('INSERT INTO research_notes(title,body,collection,source_id,created) VALUES(?,?,?,?,?)',(title,body,cid,sid,a.now())).lastrowid
def claims(a,p):
    # Exact source-local statements; no identity inference, no weighted graph.
    q=p.get('q','').strip();lo=int(p.get('from') or 1);hi=int(p.get('to') or 9999)
    if not 1<=lo<=hi<=9999:raise ValueError('Invalid years')
    with a.db() as c:rows=c.execute("SELECT source_id,payload FROM records WHERE collection='pilot' AND kind='relation' AND ((?=1 AND ?=9999 AND year IS NULL) OR (year<=? AND end_year>=?))",(lo,hi,hi,lo)).fetchall()
    out=[]
    for r in rows:
        x=json.loads(r['payload']);s=x.get('subject','');o=x.get('object','')
        if not s or not o or (q and a.fold(q) not in a.fold(str(s)+' '+str(o)+' '+str(x.get('predicate','')))):continue
        out.append({k:x.get(k) for k in ('id','subject','object','predicate','date','source','grade','limit')})
    return {'total':len(out),'rows':out[:200]}

def windows_pdf(a,url):
    import os, subprocess, tempfile
    from pathlib import Path
    from urllib.parse import urlsplit
    host='documents1.worldbank.org'
    curl=Path(os.environ['SystemRoot'])/'System32'/'curl.exe'
    if not curl.is_file():raise RuntimeError('Windows curl.exe unavailable')
    with tempfile.TemporaryDirectory(dir=a.DATA) as td:
        out=Path(td)/'report.pdf'
        for _ in range(5):
            u=urlsplit(url)
            if u.scheme!='https' or u.hostname!=host or u.username or u.password or u.port not in (None,443):
                raise ValueError('Unapproved PDF URL or redirect')
            cmd=[str(curl),'--disable','--silent','--show-error','--fail','--proto','=https','--connect-timeout','20','--max-time','90','--max-filesize',str(a.MAX_BYTES),'--output',str(out),'--write-out','%{http_code}\n%{redirect_url}','--',url]
            r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=100)
            if r.returncode:raise RuntimeError('Windows HTTPS failed: '+r.stderr.strip()[:500])
            code,_,nxt=r.stdout.partition('\n')
            if code=='200':
                if out.stat().st_size>a.MAX_BYTES:raise ValueError('PDF too large')
                return out.read_bytes()
            if code not in ('301','302','303','307','308') or not nxt.strip():raise ValueError('Unexpected HTTP status: '+code)
            url=nxt.strip()
        raise ValueError('Too many PDF redirects')
