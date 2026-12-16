from pathlib import Path
from datetime import datetime
from contextlib import closing
import os,sys,re,json,sqlite3,hashlib,base64
import shutil,subprocess,tempfile
import importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"dc21898483d0896ec10ecee7807643be08e93182e2a7deb416c1db534ce84848",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"4872900e4ffc05f5d0b1d299405e8067776cafeaca823b9cc3e56998bcdd61dd",
    "web/index.html":"088c4864074f22baa26892021e7f332217ae18ebd8ed9dd1778ac9b1efab1c89",
    "web/style.css":"6f03753d4e642a7abb31ad795775b02041fa3606ac6ea6b8c8558b8c7c70afb2"
}

NIBID=(
    "src:18c309cb39f8d52776aa061b7fea6cd2f"
    "610d63b93b784b0a25e7903a928022d"
)

EXTENSION=r"""

# ATLAS 4.3 EVIDENCE VIEWER

from pathlib import Path
from contextlib import closing
import base64,hashlib,re,sqlite3

_read42_viewer=read

E43_LIMIT=30*1024*1024

def e43_document(c,data,p):

    cid=p.get('claim_id','')
    digest=p.get('sha256','')

    if (
        not isinstance(cid,str)
        or not 1<=len(cid)<=250
        or not isinstance(digest,str)
        or not re.fullmatch('[a-f0-9]{64}',digest)
    ):

        raise ValueError(
            'Invalid claim or file identifier'
        )

    c.row_factory=sqlite3.Row

    r=c.execute('''

        SELECT
            a.claim_id,
            a.document_id,
            a.url,
            a.locator,
            a.physical_page,
            a.state,

            v.sha256,
            v.bytes,
            v.path,
            v.page_count,
            v.validation,
            v.retrieved,
            v.final_url

        FROM anchor a

        JOIN version v
            ON v.document_id=a.document_id

        WHERE a.claim_id=?
        AND v.sha256=?

    ''',(cid,digest)).fetchone()

    if r is None:

        raise ValueError(
            'No registered version for this claim'
        )

    data=Path(data).resolve()

    managed=(
        data/'evidence42'/'objects'
    ).resolve()

    path=(
        data.parent/r['path']
    ).resolve()

    if (
        path.parent!=managed
        or path.name!=digest+'.pdf'
        or not 0<r['bytes']<=E43_LIMIT
    ):

        raise ValueError(
            'Invalid managed PDF'
        )

    with path.open('rb') as f:

        blob=f.read(E43_LIMIT+1)

    if (
        len(blob)!=r['bytes']
        or hashlib.sha256(blob).hexdigest()!=digest
        or not blob.startswith(b'%PDF-')
        or b'%%EOF' not in blob[-8192:]
    ):

        raise ValueError(
            'Registered file failed byte integrity check'
        )

    result={
        k:r[k]
        for k in r.keys()
        if k!='path'
    }

    result.update(

        content_b64=base64.b64encode(
            blob
        ).decode('ascii'),

        mime='application/pdf',

        byte_verified=True,

        spatial_certified=False
    )

    return result


def read(data,p):

    if p.get('mode')!='evidence_document':

        return _read42_viewer(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(
            Path(data)/E42_DB
        )
    ) as c:

        return e43_document(c,data,p)

"""

JS=r'''

/* ATLAS 4.3 EVIDENCE VIEWER */

const AG43=(()=>{

 const KEY='atlas.evidence.notes.v43';

 const MAX_NOTES=500;

 let current=null;

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)
        e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function notes(){

    const raw=JSON.parse(
        localStorage.getItem(KEY)||'[]'
    );

    if(!Array.isArray(raw)){

        throw Error(
            'Μη έγκυρο αρχείο σημειώσεων.'
        );
    }

    return raw;
 }

 function exportNotes(){

    const payload={

        schema:'atlas-evidence-notebook-v43',

        exported_at:new Date().toISOString(),

        revisions:notes(),

        historical_verification:false
    };

    const blob=new Blob(

        [JSON.stringify(payload,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download='atlas-evidence-notebook.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
 }

 function renderNotebook(box){

    const output=box.querySelector(
        '.a43-notebook-list'
    );

    if(!output)return;

    try{

        const all=notes();

        output.replaceChildren(

            E('p',
                all.length+' αποθηκευμένες αναθεωρήσεις.')
        );

        if(!all.length){

            output.append(E(
                'p',

                'Οι σημειώσεις που καταγράφεις κατά την ανάγνωση '+
                'πρωτογενών εγγράφων εμφανίζονται εδώ.',

                'a40-muted'
            ));
        }

        for(const n of all.slice(-30).reverse()){

            const card=E(
                'details',null,'a43-note'
            );

            card.dataset.revisionId=n.id;

            card.append(

                E('summary',
                    'Σελίδα '+n.page+
                    ' · '+n.recorded_at),

                E('small',
                    n.locator||'Χωρίς αρχικό εντοπιστή'),

                E('p',n.note),

                E('small',
                    'SHA-256 έκδοσης: '+n.sha256)
            );

            if(n.quote){

                card.append(

                    E('h4',
                        'Μεταγραφή του ερευνητή'),

                    E('blockquote',n.quote)
                );
            }

            card.append(

                E('small',
                    'Μη πιστοποιημένη ερευνητική σημείωση.'),

                B(
                    'Άνοιγμα πρωτοτύπου',

                    ()=>open(
                        n.claim_id,
                        n.sha256,
                        n.page
                    )
                )
            );

            output.append(card);
        }

        if(all.length>30){

            output.append(E(

                'small',

                'Εμφανίζονται οι 30 νεότερες αναθεωρήσεις. '+
                'Η εξαγωγή περιλαμβάνει όλες.'
            ));
        }

        box.dataset.count=String(all.length);

    }catch(e){

        output.replaceChildren(

            E('p',
                'Αδυναμία ανάγνωσης σημειώσεων: '+
                e.message)
        );
    }
 }

 function refreshNotebooks(){

    for(const box of document.querySelectorAll(
        '.a43-notebook'
    )){

        renderNotebook(box);
    }
 }

 function notebook(host){

    const box=E(
        'details',null,'a43-notebook'
    );

    box.append(

        E('summary',
            'Σημειωματάριο πρωτογενών τεκμηρίων'),

        E('p',

            'Οι αναθεωρήσεις αποθηκεύονται στον συγκεκριμένο browser. '+
            'Δεν μεταβάλλουν τους ιστορικούς ισχυρισμούς '+
            'ή τις αξιολογήσεις τους.',

            'a40-muted'),

        B('Εξαγωγή όλων των σημειώσεων',
            exportNotes),

        E('div',null,'a43-notebook-list')
    );

    host.append(box);

    renderNotebook(box);
 }

 function pageNumber(value,count){

    if(
        !/^[1-9][0-9]{0,6}$/.test(
            String(value)
        )
    ){

        throw Error(
            'Χρησιμοποίησε θετικό αριθμό φυσικής σελίδας.'
        );
    }

    const page=Number(value);

    if(count!==null&&page>count){

        throw Error(
            'Η σελίδα υπερβαίνει το γνωστό πλήθος σελίδων.'
        );
    }

    return page;
 }

 function saveRevision(d,page,quote,note){

    const all=notes();

    if(all.length>=MAX_NOTES){

        throw Error(
            'Έχει συμπληρωθεί το όριο του σημειωματαρίου. '+
            'Εξήγαγε πρώτα τις σημειώσεις σου.'
        );
    }

    if(
        !note.trim()
        &&!quote.trim()
    ){

        throw Error(
            'Η σημείωση και η μεταγραφή είναι κενές.'
        );
    }

    const previous=[...all].reverse().find(

        x=>x.claim_id===d.claim_id
        &&x.sha256===d.sha256
        &&x.page===page
    );

    const revision={

        id:crypto.randomUUID(),

        previous_revision_id:
            previous?.id||null,

        recorded_at:
            new Date().toISOString(),

        claim_id:d.claim_id,

        document_id:d.document_id,

        sha256:d.sha256,

        source_url:d.url,

        locator:d.locator,

        page,

        quote:quote.trim(),

        note:note.trim(),

        verification:'researcher_note_unverified',

        spatial_certified:false
    };

    all.push(revision);

    localStorage.setItem(
        KEY,JSON.stringify(all)
    );

    refreshNotebooks();

    return revision;
 }

 function decode(data){

    const raw=atob(data);

    const bytes=new Uint8Array(raw.length);

    for(let i=0;i<raw.length;i++){

        bytes[i]=raw.charCodeAt(i);
    }

    return bytes;
 }

 async function verifyBytes(bytes,digest){

    const hash=await crypto.subtle.digest(
        'SHA-256',bytes
    );

    const actual=[...new Uint8Array(hash)]
        .map(x=>x.toString(16).padStart(2,'0'))
        .join('');

    if(actual!==digest){

        throw Error(
            'Αποτυχία ακεραιότητας αρχείου στον browser.'
        );
    }
 }

 async function open(cid,digest,initialPage){

    if(current&&current.open){

        current.close();
    }

    const dialog=E(
        'dialog',null,'a43-viewer'
    );

    dialog.setAttribute(
        'aria-label','Προβολή πρωτογενούς τεκμηρίου'
    );

    dialog.dataset.ready='false';

    dialog.dataset.claimId=cid;

    dialog.dataset.sha256=digest;

    current=dialog;

    const header=E(
        'div',null,'a43-header'
    );

    const status=E(
        'p','Έλεγχος τοπικού αρχείου…'
    );

    header.append(

        E('h2','Πρωτογενές τεκμήριο'),

        B(
            'Κλείσιμο',
            ()=>dialog.close(),
            'a43-close'
        )
    );

    const body=E(
        'div',null,'a43-body'
    );

    dialog.append(header,status,body);

    let blobUrl=null;

    dialog.addEventListener(
        'close',()=>{

            if(blobUrl){

                URL.revokeObjectURL(blobUrl);
            }

            dialog.remove();

            if(current===dialog)
                current=null;
        }
    );

    document.body.append(dialog);

    dialog.showModal();

    try{

        const d=await api(

            'knowledge?'+
            new URLSearchParams({

                mode:'evidence_document',

                claim_id:cid,

                sha256:digest
            })
        );

        if(!dialog.open)return;

        if(
            d.claim_id!==cid
            ||d.sha256!==digest
            ||!d.byte_verified
        ){

            throw Error(
                'Ασυμφωνία αναγνωριστικού τεκμηρίου.'
            );
        }

        const bytes=decode(d.content_b64);

        if(bytes.length!==d.bytes){

            throw Error(
                'Ασυμφωνία μεγέθους αρχείου.'
            );
        }

        await verifyBytes(bytes,digest);

        if(!dialog.open)return;

        const blob=new Blob(
            [bytes],{type:'application/pdf'}
        );

        blobUrl=URL.createObjectURL(blob);

        const page=E('input');

        page.type='number';

        page.min='1';

        page.value=String(
            initialPage||d.physical_page||1
        );

        page.className='a43-page';

        page.setAttribute(
            'aria-label','Φυσική σελίδα'
        );

        if(d.page_count!==null){

            page.max=String(d.page_count);
        }

        const frame=E('iframe');

        frame.title='Προβολή τοπικού PDF';

        frame.className='a43-pdf';

        frame.referrerPolicy='no-referrer';

        const original=E(
            'a','Άνοιγμα PDF σε νέα καρτέλα'
        );

        original.target='_blank';

        original.rel='noopener noreferrer';

        function navigate(){

            const p=pageNumber(
                page.value,d.page_count
            );

            const url=blobUrl+'#page='+p;

            original.href=url;

            frame.src=url;

            dialog.dataset.page=String(p);
        }

        const tools=E(
            'div',null,'a43-tools'
        );

        tools.append(

            E('span','Φυσική σελίδα'),

            page,

            B('Μετάβαση',navigate),

            original
        );

        const left=E(
            'section',null,'a43-document'
        );

        left.append(

            tools,

            E('p',

                'Αρχική παραπομπή: '+
                (d.locator||'Άγνωστη')),

            E('small',

                'Η αναφερόμενη σελίδα είναι υποψήφια. '+
                'Η προβολή χρησιμοποιεί τον PDF viewer του browser.',

                'a40-muted'),

            frame
        );

        const right=E(
            'section',null,'a43-research'
        );

        const quote=E('textarea');

        quote.rows=5;

        quote.maxLength=2000;

        quote.placeholder=
            'Προαιρετική χειροκίνητη μεταγραφή του χωρίου';

        quote.className='a43-quote';

        const note=E('textarea');

        note.rows=7;

        note.maxLength=3000;

        note.placeholder=
            'Τι παρατηρείς; Τι παραμένει αβέβαιο;';

        note.className='a43-note-input';

        const saveStatus=E('p');

        const history=E(
            'div',null,'a43-history'
        );

        function renderHistory(){

            history.replaceChildren(

                E('h4','Ιστορικό αναθεωρήσεων')
            );

            const all=notes().filter(

                x=>x.claim_id===cid
                &&x.sha256===digest
            );

            for(const r of all.slice(-10).reverse()){

                const card=E('details');

                card.append(

                    E('summary',

                        'Σελίδα '+r.page+
                        ' · '+r.recorded_at),

                    E('p',r.note),

                    E('blockquote',r.quote),

                    B('Χρήση ως βάση νέας αναθεώρησης',

                        ()=>{

                            page.value=String(r.page);

                            quote.value=r.quote;

                            note.value=r.note;

                            navigate();
                        })
                );

                history.append(card);
            }

            dialog.dataset.revisions=String(
                all.length
            );
        }

        const save=B(

            'Αποθήκευση νέας αναθεώρησης',

            ()=>{

                try{

                    const p=pageNumber(
                        page.value,d.page_count
                    );

                    saveRevision(

                        d,p,

                        quote.value,

                        note.value
                    );

                    renderHistory();

                    saveStatus.textContent=
                        'Η νέα αναθεώρηση αποθηκεύτηκε.';

                }catch(e){

                    saveStatus.textContent=e.message;
                }
            },

            'a43-save a40-primary'
        );

        right.append(

            E('h3','Ταυτότητα τεκμηρίου'),

            E('small',

                'SHA-256: '+d.sha256),

            E('p',

                d.bytes+' bytes · '+
                d.validation),

            E('p',

                'Φυσικές σελίδες: '+
                (d.page_count??'Μη αναλυμένο PDF')),

            E('p',

                'Η ακεραιότητα των bytes ελέγχθηκε '+
                'στον server και στον browser.',

                'a43-success'),

            E('p',

                'Δεν έχει πιστοποιηθεί συγκεκριμένο χωρίο '+
                'ή περιοχή της σελίδας.',

                'a42-warning'),

            E('h3','Ερευνητική σημείωση'),

            E('label','Χειροκίνητη μεταγραφή'),

            quote,

            E('label','Παρατηρήσεις και ερωτήματα'),

            note,

            save,

            saveStatus,

            history
        );

        body.append(left,right);

        navigate();

        renderHistory();

        dialog.dataset.ready='true';

        dialog.dataset.byteVerified='true';

        status.textContent=
            'Τοπικό αρχείο διαθέσιμο — έλεγχος SHA-256: PASS';

    }catch(e){

        if(dialog.open){

            status.textContent=
                'Αδυναμία προβολής: '+e.message;
        }
    }
 }

 return {
    open,
    notebook
 };

})();
'''

CSS=r'''

/* ATLAS 4.3 EVIDENCE VIEWER */

.a43-viewer{
    width:min(1500px,96vw);
    max-width:96vw;
    max-height:94vh;
    padding:20px;
    box-sizing:border-box;
    overflow:auto;
    border:1px solid #cbd9e1;
    border-radius:14px;
    color:#193849;
    background:#fff;
}

.a43-viewer::backdrop{
    background:rgba(20,40,52,.65);
}

.a43-header,.a43-tools{
    display:flex;
    align-items:center;
    flex-wrap:wrap;
    gap:10px;
}

.a43-header{
    justify-content:space-between;
    border-bottom:1px solid #dce5eb;
}

.a43-header h2{
    margin:10px 0 16px;
}

.a43-body{
    display:grid;
    grid-template-columns:minmax(0,2fr) minmax(270px,1fr);
    gap:18px;
}

.a43-document,.a43-research{
    min-width:0;
    overflow-wrap:anywhere;
}

.a43-research{
    display:grid;
    align-content:start;
    gap:10px;
    padding:16px;
    border:1px solid #dce5eb;
    border-radius:9px;
    background:#f7fafb;
}

.a43-research textarea{
    width:100%;
    box-sizing:border-box;
    padding:10px;
    font:inherit;
    resize:vertical;
    color:#193849;
    background:white;
    border:1px solid #cad9e1;
    border-radius:6px;
}

.a43-page{
    width:85px!important;
}

.a43-pdf{
    display:block;
    width:100%;
    height:68vh;
    margin-top:12px;
    border:1px solid #cbd9e1;
    border-radius:7px;
    background:#edf2f5;
}

.a43-success{
    padding:10px;
    background:#edf6ef;
    color:#315d3b;
    border-radius:6px;
}

.a43-notebook{
    margin-top:16px;
    padding:15px;
    border:1px solid #dce5eb;
    background:#f8fafb;
    border-radius:9px;
}

.a43-notebook summary,
.a43-history summary{
    cursor:pointer;
    font-weight:600;
}

.a43-note,.a43-history details{
    padding:12px;
    margin:9px 0;
    border:1px solid #dce5eb;
    border-radius:7px;
    background:#fff;
    overflow-wrap:anywhere;
}

.a43-note p,
.a43-note blockquote,
.a43-history blockquote{
    white-space:pre-wrap;
}

@media(max-width:850px){

    .a43-body{
        grid-template-columns:minmax(0,1fr);
    }

    .a43-pdf{
        height:55vh;
    }

    .a43-viewer{
        padding:12px;
    }
}
'''

def sha(blob):

    return hashlib.sha256(blob).hexdigest()


def file_sha(path):

    h=hashlib.sha256()

    with path.open('rb') as f:

        for block in iter(
            lambda:f.read(1024*1024),b''
        ):

            h.update(block)

    return h.hexdigest()


def once(s,old,new):

    assert s.count(old)==1,(
        'Unexpected source anchor: '+old
    )

    return s.replace(old,new,1)


def readonly(path):

    return sqlite3.connect(
        path.resolve().as_uri()+'?mode=ro',
        uri=True,timeout=30
    )


def load_qa():

    path=ROOT/'qa'/'atlas42_standalone.py'

    manifest_path=ROOT/'qa'/'atlas42_manifest.json'

    assert path.is_file()
    assert manifest_path.is_file()

    manifest=json.loads(
        manifest_path.read_text(
            encoding='utf-8'
        )
    )

    assert manifest['version']=='4.2.0'

    assert manifest['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(

        'atlas42_permanent_qa',path
    )

    q42=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q42)

    q=q42.load_qa()

    print('PERMANENT 4.2 QA: VERIFIED')

    return q42,q,manifest


def synthetic_qa(k):

    with tempfile.TemporaryDirectory() as temp:

        data=Path(temp)/'data'

        folder=data/'evidence42'/'objects'

        folder.mkdir(parents=True)

        blob=b'%PDF-1.4\n%%EOF\n'

        digest=sha(blob)

        file=folder/(digest+'.pdf')

        file.write_bytes(blob)

        with closing(
            sqlite3.connect(':memory:')
        ) as c:

            c.executescript('''

                CREATE TABLE anchor(
                    claim_id,document_id,url,
                    locator,physical_page,state
                );

                CREATE TABLE version(
                    document_id,sha256,bytes,path,
                    page_count,validation,retrieved,
                    final_url
                );

            ''')

            c.execute('''

                INSERT INTO anchor
                VALUES(?,?,?,?,?,?)

            ''',(
                'a','d',
                'https://example.org/a.pdf',
                'PDF page 31',
                31,'pdf_page_candidate'
            ))

            c.execute('''

                INSERT INTO version
                VALUES(?,?,?,?,?,?,?,?)

            ''',(
                'd',digest,len(blob),

                str(file.relative_to(data.parent)),

                None,'signature','now',
                'https://example.org/a.pdf'
            ))

            params={
                'claim_id':'a',
                'sha256':digest
            }

            r=k.e43_document(c,data,params)

            assert base64.b64decode(
                r['content_b64']
            )==blob

            assert r['physical_page']==31

            assert not r['spatial_certified']

            def rejects(p):

                try:

                    k.e43_document(c,data,p)

                except (ValueError,OSError):

                    return

                raise AssertionError(
                    'Invalid file request accepted'
                )

            rejects({
                'claim_id':'unknown',
                'sha256':digest
            })

            rejects({
                'claim_id':'a',
                'sha256':'../outside'
            })

            file.write_bytes(
                b'x'*len(blob)
            )

            rejects(params)

            file.write_bytes(blob)

            c.execute(
                'UPDATE version SET path=?',
                ('outside.pdf',)
            )

            rejects(params)

    print('EVIDENCE DELIVERY CORE: 7/7 PASS')


def prepare_browser(q42,q):

    q42.prepare_browser(q)

    previous=q.qa_namespace['run_browser']

    def run43(c):

        previous(c)

        print('=== ATLAS 4.3 EVIDENCE VIEWER QA ===')

        filters={

            'mode':'evidence_index',

            'id':NIBID,

            'state':'pdf_page_candidate',

            'linked':'1'
        }

        evidence=q.get(filters)

        assert evidence['total']>0

        first=evidence['rows'][0]

        version=first['versions'][0]

        params={

            'mode':'evidence_document',

            'claim_id':first['claim_id'],

            'sha256':version['sha256']
        }

        live=q.get(params)

        assert live['byte_verified']

        assert sha(
            base64.b64decode(
                live['content_b64'],
                validate=True
            )
        )==version['sha256']

        assert not live['spatial_certified']

        print('REAL PDF DELIVERY BYTE HASH: PASS')

        c.ev("""
            (()=>{
                const select=document.querySelector(
                    '.a42 select'
                );

                const linked=document.querySelector(
                    '.a42 input[type=checkbox]'
                );

                select.value='pdf_page_candidate';

                linked.checked=true;

                linked.dispatchEvent(
                    new Event('change',{bubbles:true})
                );

                return true;
            })()
        """)

        q.wait(

            c,

            "document.querySelector('.a42')"
            "?.dataset.ready==='true'"
            "&&Number(document.querySelector("
            "'.a42').dataset.total)==="+
            str(evidence['total']),

            'RETRIEVED DOCUMENT FILTER'
        )

        q.wait(

            c,

            "document.querySelector('.a43-open')"
            "?.dataset.claimId==="+
            json.dumps(first['claim_id']),

            'EXACT REGISTERED DOCUMENT CONTROL'
        )

        c.ev("""
            (()=>{
                const b=document.querySelector(
                    '.a43-open'
                );

                b.closest('details').open=true;

                return true;
            })()
        """)

        q.click(c,'.a43-open')

        q.wait(

            c,

            "!!document.querySelector("
            "'.a43-viewer[data-ready=true]')",

            'EVIDENCE VIEWER LOADED',

            timeout=90
        )

        assert c.ev(

            "document.querySelector("
            "'.a43-viewer').dataset.sha256"

        )==version['sha256']

        assert c.ev(

            "document.querySelector("
            "'.a43-viewer').dataset.byteVerified"

        )=='true'

        page=first['physical_page']

        assert page is not None

        assert c.ev(

            "document.querySelector("
            "'.a43-pdf').src.endsWith("+
            json.dumps('#page='+str(page))+")"
        )

        print('BROWSER PDF BYTE INTEGRITY: PASS')

        print('PDF PAGE TARGET: PASS')

        print(
            'PDF RENDERER PIXEL VERIFICATION: NOT PERFORMED'
        )

        c.ev("""
            (()=>{
                document.querySelector(
                    '.a43-note-input'
                ).value='QA researcher note, revision one';

                document.querySelector(
                    '.a43-quote'
                ).value='Synthetic QA transcription';

                return true;
            })()
        """)

        q.click(c,'.a43-save')

        q.wait(

            c,

            "document.querySelector("
            "'.a43-viewer').dataset.revisions==='1'",

            'FIRST RESEARCH NOTE'
        )

        c.ev("""
            (()=>{
                document.querySelector(
                    '.a43-note-input'
                ).value='QA researcher note, revision two';

                return true;
            })()
        """)

        q.click(c,'.a43-save')

        q.wait(

            c,

            "document.querySelector("
            "'.a43-viewer').dataset.revisions==='2'",

            'SECOND RESEARCH NOTE'
        )

        all_notes=c.ev(

            "JSON.parse(localStorage.getItem("
            "'atlas.evidence.notes.v43'))"
        )

        assert len(all_notes)==2

        assert (

            all_notes[1]['previous_revision_id']

            ==all_notes[0]['id']
        )

        assert all(

            n['sha256']==version['sha256']

            and n['claim_id']==first['claim_id']

            and not n['spatial_certified']

            for n in all_notes
        )

        print('REVISION CHAIN PRESERVATION: PASS')

        print('NOTE TO FILE VERSION BINDING: PASS')

        print('NO AUTOMATIC EVIDENCE CERTIFICATION: PASS')

        q.click(c,'.a43-close')

        q.wait(

            c,

            "!document.querySelector('.a43-viewer')",

            'VIEWER CLOSE'
        )

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?workspace43=1'}
        )

        q.wait(

            c,

            "document.querySelector("
            "'.a43-notebook')?.dataset.count==='2'",

            'PERSISTENT RESEARCH NOTEBOOK'
        )

        assert c.ev(

            "JSON.parse(localStorage.getItem("
            "'atlas.evidence.notes.v43'))"
        )==all_notes

        print('NOTE HISTORY AFTER RELOAD: PASS')

        assert not c.errors

        assert not [

            r for r in c.responses

            if r['status']>=400
        ]

        print('ATLAS 4.3 BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run43


def verify_only():

    import atlas_knowledge as k

    q42,q,manifest=load_qa()

    synthetic_qa(k)

    data=ROOT/'data'

    with closing(
        readonly(data/k.E42_DB)
    ) as c:

        with closing(
            readonly(data/k.DBNAME)
        ) as old:

            assert k.e42_check(c,old)==16287

            q42.verify_versions(c)

    prepare_browser(q42,q)

    q.browser_qa()

    print('STANDALONE ATLAS 4.3 QA: PASS')


def main():

    print(
        '=== ATLAS EVIDENCE VIEWER 4.3 ==='
    )

    import atlas_knowledge as oldk

    q42,q,manifest=load_qa()

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,(
            'Certified baseline changed: '+name
        )

        originals[name]=blob

        print('BASELINE PASS:',name)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    data=ROOT/'data'

    protected=[

        data/oldk.DBNAME,

        data/oldk.E42_DB,

        data/'atlas_review_304.sqlite'
    ]

    hashes={
        p:file_sha(p)
        for p in protected
    }

    assert hashes[protected[0]]==(
        manifest['knowledge_sha256']
    )

    assert hashes[protected[1]]==(
        manifest['evidence_sha256']
    )

    with closing(
        readonly(protected[1])
    ) as c:

        with closing(
            readonly(protected[0])
        ) as old:

            assert oldk.e42_check(c,old)==16287

            q42.verify_versions(c)

    tests=dict(q.TESTS)

    tests.update(

        ontology={

            'mode':'ontology_projection',

            'id':NIBID
        },

        evidence_stats={

            'mode':'evidence_stats'
        },

        evidence_index={

            'mode':'evidence_index',

            'id':NIBID
        }
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['stats']['entities']==8402

    assert sum(
        before['stats']['claims'].values()
    )==16287

    stats=before['evidence_stats']['counts']

    assert stats['anchor']==16287

    assert stats['version']==2

    assert stats['anchors_with_retrieved_document']==125

    assert stats['certified_spatial_anchors']==0

    print('CERTIFIED 4.2 LIVE BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas43_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(
        compile(
            knowledge,
            'atlas43_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    synthetic_qa(k)

    real_versions=[]

    with closing(
        readonly(protected[1])
    ) as c:

        rows=c.execute('''

            SELECT
                min(a.claim_id),
                v.sha256

            FROM version v

            JOIN anchor a
                ON a.document_id=v.document_id

            GROUP BY
                v.document_id,v.sha256

            ORDER BY v.sha256

        ''').fetchall()

        for cid,digest in rows:

            params={

                'mode':'evidence_document',

                'claim_id':cid,

                'sha256':digest
            }

            d=k.read(data,params)

            blob=base64.b64decode(
                d['content_b64'],
                validate=True
            )

            assert sha(blob)==digest

            assert len(blob)==d['bytes']

            assert not d['spatial_certified']

            real_versions.append(params)

            print(

                'REAL OFFLINE DOCUMENT DELIVERY:',

                json.dumps({

                    'sha256':digest,

                    'bytes':len(blob),

                    'physical_page':d['physical_page'],

                    'page_count':d['page_count']
                })
            )

    assert len(real_versions)==2

    print('BOTH PRIMARY SOURCE FILES: PASS')

    js=originals['web/app.js'].decode(
        'utf-8-sig'
    )

    a=js.index("const AG42=(()=>{")

    b=js.index("const AG40=(()=>{",a)

    section=js[a:b]

    section=once(

        section,

        "                    card.append(version);",

        """                    const viewer=B(

                        'Προβολή πραγματικού PDF',

                        ()=>AG43.open(
                            r.claim_id,v.sha256
                        )
                    );

                    viewer.className=
                        'a43-open a40-primary';

                    viewer.dataset.claimId=
                        r.claim_id;

                    viewer.dataset.sha256=
                        v.sha256;

                    version.append(viewer);

                    card.append(version);"""
    )

    js=js[:a]+section+js[b:]

    js=once(

        js,

        'const AG40=(()=>{',

        JS+'\nconst AG40=(()=>{'
    )

    js=once(

        js,

        "    return panel;\n }\n\n function applyGroup(){",

        "    if(home)AG43.notebook(panel);\n\n"
        "    return panel;\n }\n\n function applyGroup(){"
    )

    html=once(

        originals['web/index.html'].decode(
            'utf-8-sig'
        ),

        'Research workstation / Primary Sources 4.2',

        'Research workstation / Evidence Laboratory 4.3'
    )

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={

        'atlas_knowledge.py':
            knowledge.encode('utf-8'),

        'web/app.js':
            js.encode('utf-8'),

        'web/index.html':
            html.encode('utf-8'),

        'web/style.css':
            css.encode('utf-8')
    }

    backup=ROOT/'graph-v2-backups'/datetime.now().strftime(

        '%Y%m%d-%H%M%S-%f'
    )

    backup.mkdir(
        parents=True,exist_ok=False
    )

    for name,blob in originals.items():

        path=backup/name

        path.parent.mkdir(
            parents=True,exist_ok=True
        )

        path.write_bytes(blob)

        assert path.read_bytes()==blob

    print('VERIFIED APPLICATION BACKUP:',backup)

    candidate=backup/'candidate43.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node,'Node.js unavailable'

    subprocess.run(

        [node,'--check',str(candidate)],

        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlas43_standalone.py'

    manifest_path=ROOT/'qa'/'atlas43_manifest.json'

    assert not permanent.exists()

    assert not manifest_path.exists()

    written=[]

    qa_written=[]

    stopped=False

    process=None

    def protected_unchanged():

        for path,digest in hashes.items():

            assert file_sha(path)==digest,path.name

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        protected_unchanged()

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        subprocess.run(

            [

                'powershell.exe',

                '-NoProfile',

                '-Command',

                'Stop-Process -Id '+
                str(server['ProcessId'])+
                ' -ErrorAction Stop'
            ],

            check=True,

            timeout=30
        )

        stopped=True

        q.wait_port_free()

        for name,blob in new.items():

            q.atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print(

                'WRITE PASS:',

                name,len(blob),sha(blob)
            )

        process=q.start_server(
            server['ExecutablePath']
        )

        q.ready(process)

        for name,route in routes.items():

            assert q.fetch(route)==new[name]

        for p in real_versions:

            live=q.get(p)

            offline=k.read(data,p)

            assert live==offline

            assert sha(

                base64.b64decode(
                    live['content_b64'],
                    validate=True
                )

            )==p['sha256']

        print('BOTH LIVE/OFFLINE PDF RESPONSES: PASS')

        regression()

        prepare_browser(q42,q)

        q.browser_qa()

        regression()

        protected_unchanged()

        for name,blob in new.items():

            assert (ROOT/name).read_bytes()==blob

        assert (
            ROOT/'atlas.py'
        ).read_bytes()==originals['atlas.py']

        with closing(
            readonly(protected[1])
        ) as c:

            with closing(
                readonly(protected[0])
            ) as old:

                assert k.e42_check(c,old)==16287

                q42.verify_versions(c)

        q.atomic_write(

            permanent,

            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='4.3.0',

            source_hashes={

                name:sha(
                    (ROOT/name).read_bytes()
                )

                for name in EXPECTED
            },

            protected_databases={

                p.name:digest

                for p,digest in hashes.items()
            },

            local_pdf_versions=len(real_versions),

            historical_verification=False,

            certified_spatial_anchors=0,

            renderer='native_browser_pdf_viewer',

            renderer_pixel_verification=False,

            notebook_storage='browser_local_storage',

            original_qa_recovered=False
        )

        q.atomic_write(

            manifest_path,

            json.dumps(

                report,

                ensure_ascii=False,

                indent=2

            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT 4.3 QA:',permanent)

        print('PERMANENT CERTIFICATION MANIFEST: PASS')

    except BaseException:

        protected_unchanged()

        if any(

            (ROOT/name).read_bytes()!=new[name]

            for name in written
        ):

            print(
                'ROLLBACK REFUSED: CONCURRENT SOURCE CHANGE'
            )

            raise

        if (
            process is not None
            and process.poll() is None
        ):

            process.terminate()

            process.wait(timeout=20)

        for name in reversed(written):

            q.atomic_write(
                ROOT/name,originals[name]
            )

        for path in qa_written:

            path.unlink()

        if stopped:

            q.wait_port_free()

            restored=q.start_server(
                server['ExecutablePath']
            )

            q.ready(restored)

            assert q.get(
                tests['integrated']
            )==before['integrated']

            assert q.get(
                tests['evidence_stats']
            )==before['evidence_stats']

            print('CERTIFIED ATLAS 4.2 RESTORED: PASS')

        raise

    print('ATLAS 4.3: CERTIFIED')

    print('LOCAL PRIMARY SOURCE DELIVERY: ENABLED')

    print('SERVER AND BROWSER CONTENT HASH: ENABLED')

    print('PDF PAGE TARGETING: ENABLED')

    print('RESEARCH NOTEBOOK: ENABLED')

    print('VERSION-BOUND NOTE REVISIONS: ENABLED')

    print('PORTABLE NOTEBOOK EXPORT: ENABLED')

    print('PDF PIXEL RENDER VERIFICATION: NOT PERFORMED')

    print('CERTIFIED SPATIAL ANCHORS: 0')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('PROTECTED DATABASE WRITES: 0')

    print('PERMANENT INDEPENDENT QA: ENABLED')

    print('EXTERNAL LIBRARIES INSTALLED: 0')

    print('DOWNLOADS: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()