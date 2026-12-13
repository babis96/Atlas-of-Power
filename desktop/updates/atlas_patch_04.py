"""Atlas 0.4: additive, page-level PDF processing. Originals remain immutable."""
import argparse, ast, hashlib, os, shutil, socket, subprocess, sys, tempfile, urllib.request
from pathlib import Path

MODEL_REF='65727574dfcd264acbb0c3e07860e4e9e9b22185'
MODELS={'eng':('bbef4675053b5b468cdb477053e28b1c698ba08e',4113088),
        'ell':('ed98ae1a88d84414da316e6eeab3232f2c68639b',1419514)}
def git_blob(b):
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def prepare(target):
    import pymupdf
    data=Path(os.environ.get('ATLAS_DATA',target/'data')).resolve()
    td=data/'tessdata';td.mkdir(parents=True,exist_ok=True)
    for lang,(sha,size) in MODELS.items():
        dest=td/(lang+'.traineddata')
        if dest.exists() and dest.stat().st_size==size and git_blob(dest.read_bytes())==sha:
            print('OCR model cached:',lang,flush=True);continue
        url='https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/'+MODEL_REF+'/'+lang+'.traineddata'
        with urllib.request.urlopen(url,timeout=60) as r:
            b=r.read(size+1)
        if len(b)!=size or git_blob(b)!=sha:raise ValueError('OCR model integrity mismatch: '+lang)
        temp=dest.with_suffix('.tmp');temp.write_bytes(b);os.replace(temp,dest)
        print('OCR model verified:',lang,hashlib.sha256(b).hexdigest(),flush=True)
    # Genuine bitmap OCR smoke test; the source page contains no text layer.
    with pymupdf.open() as src,pymupdf.open() as scan:
        p=src.new_page(width=400,height=180)
        p.insert_text((30,95),'ATLAS 1948',fontsize=42)
        image=p.get_pixmap(dpi=200,alpha=False)
        q=scan.new_page(width=400,height=180);q.insert_image(q.rect,pixmap=image)
        if q.get_text().strip():raise RuntimeError('Invalid smoke fixture')
        tp=q.get_textpage_ocr(language='ell+eng',dpi=180,full=True,tessdata=str(td))
        found=q.get_text(textpage=tp)
        if '1948' not in found or sum(ch.isalpha() for ch in found)<4:raise RuntimeError('OCR smoke test failed: '+repr(found))
    print('OCR ENGINE PASS:',pymupdf.VersionBind,'ell+eng bitmap fixture',flush=True)

MODULE=r'''
"""Derived page text and evidence links. Never rewrite a source PDF."""
import hashlib, re, shutil
from pathlib import Path
PAGE_LIMIT=500
LANG='ell+eng'
MODELS={'eng':('bbef4675053b5b468cdb477053e28b1c698ba08e',4113088),
        'ell':('ed98ae1a88d84414da316e6eeab3232f2c68639b',1419514)}
DDL="""
CREATE TABLE IF NOT EXISTS document_runs(
 doc_id TEXT NOT NULL REFERENCES library_documents(id),sha256 TEXT NOT NULL REFERENCES objects(sha256),
 total_pages INTEGER NOT NULL, target_pages INTEGER NOT NULL, status TEXT NOT NULL,
 engine TEXT NOT NULL, updated TEXT NOT NULL, error TEXT,
 PRIMARY KEY(doc_id,sha256));
CREATE TABLE IF NOT EXISTS document_pages(
 pk INTEGER PRIMARY KEY,doc_id TEXT NOT NULL,sha256 TEXT NOT NULL,page INTEGER NOT NULL CHECK(page>0),
 method TEXT NOT NULL, text TEXT NOT NULL,text_sha256 TEXT NOT NULL,dpi INTEGER,
 UNIQUE(doc_id,sha256,page),
 FOREIGN KEY(doc_id,sha256) REFERENCES document_runs(doc_id,sha256));
CREATE VIRTUAL TABLE IF NOT EXISTS document_fts USING fts5(text, tokenize='unicode61 remove_diacritics 2');
"""
def migrate(c):
    c.executescript(DDL)
def enqueue(a,c):
    for r in c.execute('SELECT id,title,sha256 FROM library_documents').fetchall():
        a.enqueue(c,'document_text:'+r['id']+':'+r['sha256'],'document_text',r['title']+' / text',{'id':r['id'],'sha':r['sha256']})
def get_pdf(a,key):
    a.atlas02.get_pdf(a,key)
    with a.db() as c:enqueue(a,c)
def model_dir(a):
    td=a.DATA/'tessdata'
    for lang,(sha,n) in MODELS.items():
        p=td/(lang+'.traineddata')
        if not p.is_file() or p.stat().st_size!=n or a.git_blob(p.read_bytes())!=sha:raise RuntimeError('Missing or invalid OCR model: '+lang)
    return td
def extract(page,tessdata):
    native=page.get_text('text',sort=True)
    if sum(ch.isalnum() for ch in native)>=20:return native,'native_text',None
    # Bound raster memory. Mixed native/image pages may need separate review.
    rect=page.rect
    area=rect.width*rect.height
    if not 0<area<10**8:raise ValueError('Invalid page size')
    dpi=min(200,int(72*(16_000_000/area)**.5))
    if dpi<100:raise ValueError('Page exceeds OCR raster limit')
    tp=page.get_textpage_ocr(language=LANG,dpi=dpi,full=True,tessdata=str(tessdata))
    txt=page.get_text('text',textpage=tp,sort=True)
    return txt,'ocr_unreviewed' if txt.strip() else 'empty_after_ocr',dpi
def store(a,doc_id,sha,page,txt,method,dpi):
    if len(txt)>250000:raise ValueError('Page text exceeds safety limit')
    digest=hashlib.sha256(txt.encode()).hexdigest()
    with a.db() as c:
        old=c.execute('SELECT pk,text_sha256 FROM document_pages WHERE doc_id=? AND sha256=? AND page=?',(doc_id,sha,page)).fetchone()
        if old:
            if old['text_sha256']!=digest:raise ValueError('Existing page differs; immutable processing version')
            return
        pk=c.execute('INSERT INTO document_pages(doc_id,sha256,page,method,text,text_sha256,dpi) VALUES(?,?,?,?,?,?,?)',(doc_id,sha,page,method,txt,digest,dpi)).lastrowid
        c.execute('INSERT INTO document_fts(rowid,text) VALUES(?,?)',(pk,a.fold(txt)))
def process(a,p):
    import pymupdf
    ident,sha=p['id'],p['sha']
    with a.db() as c:
        row=c.execute('SELECT * FROM library_documents WHERE id=? AND sha256=?',(ident,sha)).fetchone()
        if not row:raise ValueError('Unknown document version')
    if shutil.disk_usage(a.DATA).free<2*1024**3:raise RuntimeError('Less than 2 GiB free')
    raw=a.read_object(sha)
    if not raw.startswith(b'%PDF-'):raise ValueError('Not a PDF')
    td=model_dir(a)
    with pymupdf.open(stream=raw,filetype='pdf') as doc:
        if doc.needs_pass:raise ValueError('Encrypted PDF; not processed')
        count=len(doc);limit=min(count,PAGE_LIMIT)
        if not count:raise ValueError('Empty PDF')
        engine='PyMuPDF '+pymupdf.VersionBind+'; '+LANG+'; tessdata_fast 4.1.0; pipeline 1'
        with a.db() as c:
            old=c.execute('SELECT total_pages,target_pages,engine FROM document_runs WHERE doc_id=? AND sha256=?',(ident,sha)).fetchone()
            if old and tuple(old)!=(count,limit,engine):raise RuntimeError('Existing extraction version differs')
            c.execute('INSERT OR IGNORE INTO document_runs VALUES(?,?,?,?,?,?,?,NULL)',(ident,sha,count,limit,'processing',engine,a.now()))
            c.execute("UPDATE document_runs SET status='processing',error=NULL,updated=? WHERE doc_id=? AND sha256=?",(a.now(),ident,sha))
            done={r[0] for r in c.execute('SELECT page FROM document_pages WHERE doc_id=? AND sha256=?',(ident,sha))}
        try:
            for i in range(limit):
                if i+1 in done:continue
                if a.STOP.is_set():raise RuntimeError('Interrupted; completed pages preserved')
                if i%10==0 and shutil.disk_usage(a.DATA).free<2*1024**3:raise RuntimeError('Low disk space')
                txt,method,dpi=extract(doc[i],td)
                store(a,ident,sha,i+1,txt,method,dpi)
                if (i+1)%10==0:print('DOCUMENT',ident,i+1,'/',limit,flush=True)
            with a.db() as c:
                actual=c.execute('SELECT count(*) FROM document_pages WHERE doc_id=? AND sha256=?',(ident,sha)).fetchone()[0]
                if actual!=limit:raise RuntimeError('Page checkpoint mismatch')
                c.execute('UPDATE document_runs SET status=?,updated=? WHERE doc_id=? AND sha256=?',('complete' if count==limit else 'capped',a.now(),ident,sha))
        except Exception as e:
            with a.db() as c:c.execute("UPDATE document_runs SET status='failed',updated=?,error=? WHERE doc_id=? AND sha256=?",(a.now(),str(e)[:1000],ident,sha))
            raise
def status(a):
    with a.db() as c:
        docs=[dict(r) for r in c.execute("""SELECT d.id,d.title,d.source,d.sha256,r.total_pages,r.target_pages,
            coalesce(r.status,'pending') status,r.engine,r.error,
            (SELECT count(*) FROM document_pages p WHERE p.doc_id=d.id AND p.sha256=d.sha256) pages
            FROM library_documents d LEFT JOIN document_runs r ON r.doc_id=d.id AND r.sha256=d.sha256 ORDER BY d.id""")]
        methods=dict(c.execute('SELECT method,count(*) FROM document_pages GROUP BY method'))
        indexed=c.execute('SELECT count(*) FROM document_fts').fetchone()[0]
        missing=c.execute('SELECT count(*) FROM document_pages p LEFT JOIN document_fts f ON p.pk=f.rowid WHERE f.rowid IS NULL').fetchone()[0]
    return {'documents':docs,'pages':sum(methods.values()),'methods':methods,'fts':indexed,'missing_index':missing,'ocr_review_required':True}
def search(a,p):
    tokens=re.findall(r'[^\W_]+',a.fold(p.get('q','')))[:20]
    ident=p.get('id','');offset=max(0,min(100000,int(p.get('offset',0))))
    args=[];where=[];join=''
    if tokens:
        join=' JOIN document_fts f ON f.rowid=p.pk'
        where.append('f.text MATCH ?');args.append(' AND '.join('"'+x+'"*' for x in tokens))
    if ident:where.append('p.doc_id=?');args.append(ident)
    if p.get('q','').strip() and not tokens:return {'total':0,'rows':[]}
    base=' FROM document_pages p JOIN library_documents d ON d.id=p.doc_id AND d.sha256=p.sha256'+join+(' WHERE '+' AND '.join(where) if where else '')
    with a.db() as c:
        n=c.execute('SELECT count(*)'+base,args).fetchone()[0]
        rows=[dict(r) for r in c.execute('SELECT p.pk,p.doc_id,p.sha256,p.page,p.method,p.dpi,substr(p.text,1,1000) text,d.title,d.source'+base+' ORDER BY p.doc_id,p.page LIMIT 60 OFFSET ?',args+[offset])]
    return {'total':n,'rows':rows,'offset':offset}
def page(a,pk):
    with a.db() as c:
        r=c.execute('SELECT p.*,d.title,d.source,d.rights FROM document_pages p JOIN library_documents d ON d.id=p.doc_id AND d.sha256=p.sha256 WHERE p.pk=?',(int(pk),)).fetchone()
    return dict(r) if r else None
'''

TESTS=r'''
import tempfile,unittest,urllib.request,json,threading,hashlib
from pathlib import Path
from unittest.mock import patch
import pymupdf,atlas,atlas04
class Atlas04Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=atlas.DATA;atlas.DATA=Path(self.tmp.name);atlas.init()
    def tearDown(self):
        atlas.DATA=self.old;self.tmp.cleanup()
    def fixture(self):
        with pymupdf.open() as d:
            p=d.new_page();p.insert_text((50,50),'Historical Atlas: Greece 1948, reconstruction and finance.')
            d.new_page();raw=d.tobytes()
        sha=atlas.put_object(raw,'https://example.org/historical.pdf')
        with atlas.db() as c:
            c.execute('INSERT INTO library_documents VALUES(?,?,?,?,?,?)',('fixture','Historical Atlas','https://example.org/historical.pdf',sha,'fixture',atlas.now()))
            atlas04.enqueue(atlas,c);atlas04.enqueue(atlas,c)
            self.assertEqual(c.execute("SELECT count(*) FROM jobs WHERE kind='document_text'").fetchone()[0],1)
        return {'id':'fixture','sha':sha}
    def test_native_and_mock_ocr_checkpoint(self):
        p=self.fixture();original=atlas04.extract
        def extract(page,td):
            if page.number==1:return 'Ελληνική τράπεζα','ocr_unreviewed',200
            return original(page,td)
        with patch.object(atlas04,'model_dir',return_value=atlas.DATA),patch.object(atlas04,'extract',side_effect=extract) as x:
            atlas04.process(atlas,p);atlas04.process(atlas,p);self.assertEqual(x.call_count,2)
        s=atlas04.status(atlas)
        self.assertEqual((s['pages'],s['fts'],s['missing_index']),(2,2,0))
        self.assertEqual(s['documents'][0]['status'],'complete')
        self.assertEqual(s['methods'],{'native_text':1,'ocr_unreviewed':1})
        r=atlas04.search(atlas,{'q':'τραπεζα'})['rows'][0]
        self.assertEqual(r['page'],2)
        full=atlas04.page(atlas,r['pk'])
        self.assertEqual(full['text_sha256'],hashlib.sha256(full['text'].encode()).hexdigest())
        self.assertTrue(atlas.verify()['pass'])
    def test_resume_after_error(self):
        p=self.fixture();original=atlas04.extract
        def fail(page,td):
            if page.number==1:raise RuntimeError('fixture failure')
            return original(page,td)
        with patch.object(atlas04,'model_dir',return_value=atlas.DATA),patch.object(atlas04,'extract',side_effect=fail):
            with self.assertRaisesRegex(RuntimeError,'fixture failure'):atlas04.process(atlas,p)
        self.assertEqual(atlas04.status(atlas)['pages'],1)
        with patch.object(atlas04,'model_dir',return_value=atlas.DATA),patch.object(atlas04,'extract',return_value=('', 'empty_after_ocr',200)) as x:
            atlas04.process(atlas,p);self.assertEqual(x.call_count,1)
        self.assertEqual(atlas04.status(atlas)['pages'],2)
    def test_reject_unknown_document(self):
        with self.assertRaisesRegex(ValueError,'Unknown'):atlas04.process(atlas,{'id':'missing','sha':'a'*64})
    def test_model_integrity(self):
        with self.assertRaisesRegex(RuntimeError,'model'):atlas04.model_dir(atlas)
    def test_http_document_routes(self):
        srv=atlas.ThreadingHTTPServer(('127.0.0.1',0),atlas.Handler)
        t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        try:
            base=f'http://127.0.0.1:{srv.server_port}'
            for path in ('documents','document-search'):
                with urllib.request.urlopen(base+'/api/'+path) as r:self.assertEqual(r.status,200)
            req=urllib.request.Request(base+'/api/process-documents',data=b'',headers={'X-Atlas-Token':atlas.TOKEN},method='POST')
            with urllib.request.urlopen(req) as r:self.assertTrue(json.load(r)['ok'])
        finally:srv.shutdown();srv.server_close();t.join()
'''

HTML='''<section id="documents" class="view" hidden><article><h2>Κείμενα πρωτογενών εγγράφων</h2><p>Κείμενο ανά φυσική σελίδα PDF. OCR ελληνικών και αγγλικών, μη ελεγμένο από άνθρωπο. Η απουσία κειμένου δεν αποδεικνύει απουσία πληροφοριών.</p><div class="actions"><button data-action="process-documents">Επεξεργασία διαθέσιμων PDF</button><button id="doc-refresh">Ανανέωση</button></div><div id="doc-status"></div><label>Αναζήτηση πλήρους κειμένου<input id="doc-q"></label><label>Έγγραφο<select id="doc-select"><option value="">Όλα</option></select></label><div class="actions"><button id="doc-search">Αναζήτηση</button><button id="doc-prev">Προηγούμενα</button><button id="doc-next">Επόμενα</button></div><p id="doc-count"></p><div id="doc-results"></div></article></section>'''
JS=r'''
let docOffset=0,docTotal=0;
async function docView(){
 const s=await api('documents'),sel=$('doc-select'),v=sel.value;
 sel.replaceChildren(new Option('Όλα',''),...s.documents.map(d=>new Option(d.title,d.id)));sel.value=v;
 $('doc-status').replaceChildren(...s.documents.map(d=>{
 const el=E('article',null,'card');el.append(E('h3',d.title),E('p',d.status+' · '+d.pages+' / '+(d.total_pages??'—')+' σελίδες'),urlLink(d.source));
 if(d.error)el.append(E('pre',d.error));return el}));
 await docSearch();
}
async function docSearch(){
 const d=await api('document-search?'+new URLSearchParams({q:$('doc-q').value,id:$('doc-select').value,offset:docOffset}));
 docTotal=d.total;$('doc-count').textContent=fmt(d.total)+' σελίδες · '+JSON.stringify(d.rows.reduce((a,x)=>(a[x.method]=(a[x.method]||0)+1,a),{}));
 $('doc-prev').disabled=docOffset===0;$('doc-next').disabled=docOffset+60>=docTotal;
 $('doc-results').replaceChildren(...d.rows.map(r=>{
 let el=E('article',null,'card'),b=E('button','Πλήρες κείμενο σελίδας');
 b.onclick=async()=>{try{const p=await api('document-page?pk='+r.pk);$('detail-body').replaceChildren(E('h2',p.title+' · PDF '+p.page),E('p',p.method+' · SHA-256 '+p.sha256),urlLink(p.source+'#page='+p.page),E('pre',p.text));$('detail').showModal()}catch(e){err(e)}};
 el.append(E('h3',r.title+' · PDF '+r.page),E('span',r.method,'tag'),E('p',r.text),b,E('span',' '),urlLink(r.source+'#page='+r.page));return el}));
}
$('doc-refresh').onclick=()=>docView().catch(err);
$('doc-search').onclick=()=>{docOffset=0;docSearch().catch(err)};
$('doc-prev').onclick=()=>{docOffset=Math.max(0,docOffset-60);docSearch().catch(err)};
$('doc-next').onclick=()=>{if(docOffset+60<docTotal)docOffset+=60;docSearch().catch(err)};
'''

def replace(s,old,new):
    if s.count(old)!=1:raise RuntimeError('Unexpected base code: '+old[:100])
    return s.replace(old,new,1)
def stage(target,root):
    updater=(target/'apply_update.py').read_text(encoding='utf-8-sig')
    files=next(ast.literal_eval(n.value) for n in ast.parse(updater).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FILES' for t in n.targets))
    for name in files:
        dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target/name,dest)
    def edit(name,fn):
        p=root/name;p.write_text(fn(p.read_text(encoding='utf-8-sig')),encoding='utf-8')
    (root/'atlas04.py').write_text(MODULE,encoding='utf-8')
    (root/'tests/test_atlas04.py').write_text(TESTS,encoding='utf-8')
    edit('atlas02.py',lambda s:replace(s,"VERSION='0.3.1'","VERSION='0.4.0'"))
    def core(s):
        s=replace(s,'import atlas02, atlas03, sys','import atlas02, atlas03, atlas04, sys')
        s=replace(s,';atlas02.migrate(c)',';atlas02.migrate(c);atlas04.migrate(c)')
        s=replace(s,'def enqueue(c,id,kind,label,payload):','        atlas04.enqueue(sys.modules[__name__],c)\n\ndef enqueue(c,id,kind,label,payload):')
        s=replace(s,"if u.path=='/api/library':","if u.path=='/api/documents':return self.reply(atlas04.status(sys.modules[__name__]))\n            if u.path=='/api/document-search':return self.reply(atlas04.search(sys.modules[__name__],p))\n            if u.path=='/api/document-page':\n                r=atlas04.page(sys.modules[__name__],p.get('pk','0'));return self.reply(r or {'error':'not found'},200 if r else 404)\n            if u.path=='/api/library':")
        s=replace(s,"elif self.path=='/api/harvest':","elif self.path=='/api/process-documents':atlas04.enqueue(sys.modules[__name__],c)\n                elif self.path=='/api/harvest':")
        s=replace(s,"if self.path=='/api/note':","if self.path=='/api/shutdown':\n                with db() as c:\n                    if c.execute(\"SELECT value FROM meta WHERE key='paused'\").fetchone()[0]!='1' or c.execute(\"SELECT count(*) FROM jobs WHERE status='running'\").fetchone()[0]:raise ValueError('Pause and finish active jobs first')\n                self.reply({'ok':True});STOP.set();threading.Thread(target=self.server.shutdown,daemon=True).start();return\n            if self.path=='/api/note':")
        return s
    edit('atlas.py',core)
    def harvest(s):
        if s.count("'oai','iiif','pdf'")!=2:raise RuntimeError('Unexpected worker routing')
        s=s.replace("'oai','iiif','pdf'","'oai','iiif','pdf','document_text'")
        s=replace(s,"WHEN 'pdf' THEN 3 WHEN 'oai' THEN 4 WHEN 'iiif' THEN 5","WHEN 'pdf' THEN 3 WHEN 'document_text' THEN 4 WHEN 'iiif' THEN 5 WHEN 'oai' THEN 6")
        s=replace(s,"'pdf':lambda:a.atlas02.get_pdf(a,p['key']),","'pdf':lambda:a.atlas04.get_pdf(a,p['key']),'document_text':lambda:a.atlas04.process(a,p),")
        return s
    edit('atlas03.py',harvest)
    def updater_edit(s):
        line=next(x for x in s.splitlines() if x.startswith('FILES='))
        s=replace(s,line,'FILES='+repr(tuple(files)+('atlas04.py','tests/test_atlas04.py')))
        return s.replace('0.3.1','0.4.0').replace('upgrade-031-','upgrade-04-')
    edit('apply_update.py',updater_edit)
    edit('web/index.html',lambda s:replace(replace(replace(s,'Research workstation / 0.3','Research workstation / 0.4'),'<button data-view="library">','<button data-view="documents">Κείμενα και OCR</button><button data-view="library">'),'<section id="claims"',HTML+'<section id="claims"'))
    edit('web/app.js',lambda s:replace(s,"if(v==='notes')await notesView()","if(v==='documents'){docOffset=0;await docView()}if(v==='notes')await notesView()")+JS)
    with (root/'README.md').open('a',encoding='utf-8') as f:f.write('\n## 0.4\nPDF text per physical page; PyMuPDF and tessdata_fast eng+ell; bounded OCR, source hashes and independent page FTS; 500 pages per document. Mixed pages and OCR require review. No automatic claims or image harvesting.\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--target',required=True);a=p.parse_args();target=Path(a.target).resolve()
    with socket.socket() as sock:
        sock.settimeout(.5)
        if sock.connect_ex(('127.0.0.1',8765))==0:raise RuntimeError('Stop existing Atlas server before update')
    s=(target/'atlas02.py').read_text(encoding='utf-8-sig')
    if "VERSION='0.4.0'" in s:print('0.4.0 already installed');return
    if "VERSION='0.3.1'" not in s:raise RuntimeError('Expected Atlas 0.3.1')
    try:import pymupdf
    except ImportError:
        subprocess.run([sys.executable,'-m','pip','--disable-pip-version-check','install','--only-binary=:all:','--user','pymupdf==1.26.7'],check=True)
        import site,importlib
        site.addsitedir(site.getusersitepackages());importlib.invalidate_caches()
    prepare(target)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);stage(target,root)
        subprocess.run([sys.executable,str(root/'apply_update.py'),'--target',str(target),'--port','8765'],check=True)
if __name__=='__main__':main()
