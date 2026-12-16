from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from collections import Counter
import os, sys, re, json, sqlite3, hashlib
import shutil, subprocess, tempfile, time
import urllib.request, urllib.parse
import importlib.util, types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"55dea3507fbbca3e2170f430bac1a87c3d920f3e50f7e8d66d1b970dc617957f",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"94d7faaee47ea2a086ac89a76f6060b05652febd6752b0a1c201db1138e10a59",
    "web/index.html":"5ce105d501e3e74e77633733119cf58cee3e24d382ac4891aa6e3266b6135918",
    "web/style.css":"d7e5d611b21ad544d43380e2b75aecb361993ebc2f3d34cc590cde7915d3f200"
}

NIBID=(
    "src:18c309cb39f8d52776aa061b7fea6cd2f"
    "610d63b93b784b0a25e7903a928022d"
)

EVIDENCE_DB="atlas_evidence_42.sqlite"

KNOWN_DOCUMENTS=(
    "https://documents1.worldbank.org/curated/en/332371468250304921/pdf/multi0page.pdf",
    "https://documents1.worldbank.org/curated/en/337491468253799004/pdf/multi0page.pdf"
)

EXTENSION=r"""

# ATLAS 4.2 EVIDENCE ARCHITECTURE

from urllib.parse import urlsplit, urldefrag
from contextlib import closing
from itertools import zip_longest
from pathlib import Path
import sqlite3,hashlib,json,re

_read41_evidence=read

E42_DB='atlas_evidence_42.sqlite'

E42_SCHEMA='''
CREATE TABLE document(
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL
);

CREATE TABLE anchor(
    claim_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES document(id),
    pk INTEGER,
    url TEXT NOT NULL,
    locator TEXT NOT NULL,
    physical_page INTEGER,
    state TEXT NOT NULL,
    CHECK(physical_page IS NULL OR physical_page>0)
);

CREATE INDEX anchor_document ON anchor(document_id);

CREATE TABLE local_file(
    path TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    kind TEXT NOT NULL
);

CREATE TABLE version(
    document_id TEXT NOT NULL REFERENCES document(id),
    sha256 TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    path TEXT NOT NULL,
    final_url TEXT NOT NULL,
    retrieved TEXT NOT NULL,
    validation TEXT NOT NULL,
    page_count INTEGER,
    PRIMARY KEY(document_id,sha256)
);

CREATE TABLE attempt(
    document_id TEXT PRIMARY KEY REFERENCES document(id),
    status TEXT NOT NULL,
    detail TEXT NOT NULL
);

CREATE TABLE meta(
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
'''

def e42_reference(url,locator):

    url=str(url or '')
    locator=str(locator or '')

    try:

        u=urlsplit(url)

        remote=(
            u.scheme in ('http','https')
            and bool(u.netloc)
            and not u.username
            and not u.password
        )

    except ValueError:

        remote=False
        u=None

    pdf=bool(
        remote
        and u.path.lower().endswith('.pdf')
    )

    fragment=(
        re.fullmatch(
            r'page=([1-9][0-9]{0,6})',
            u.fragment
        )
        if pdf else None
    )

    loc=re.findall(
        r'(?i)\bPDF\s+page\s+([1-9][0-9]{0,6})\b',
        locator
    )

    pages=set(map(int,loc))

    if fragment:

        pages.add(int(fragment[1]))

    doc=urldefrag(url)[0] if fragment else url

    page=(
        next(iter(pages))
        if pdf and len(pages)==1
        else None
    )

    state=(
        'conflicting_page_references'
        if pdf and len(pages)>1
        else 'pdf_page_candidate'
        if page
        else 'unverified_remote_reference'
        if remote
        else 'local_or_unknown_reference'
    )

    return (
        doc,
        'pdf' if pdf else
        'remote' if remote else
        'local_or_unknown',
        page,
        state
    )


def e42_id(text):

    return hashlib.sha256(
        text.encode('utf-8')
    ).hexdigest()


def e42_build_refs(c,k):

    c.executescript(E42_SCHEMA)

    for cid,pk,url,locator in k.execute('''
        SELECT claim_id,pk,url,locator
        FROM import_record
        ORDER BY claim_id
    '''):

        url=str(url or '')
        locator=str(locator or '')

        doc,kind,page,state=e42_reference(
            url,locator
        )

        did=e42_id(doc)

        c.execute(
            'INSERT OR IGNORE INTO document VALUES(?,?,?)',
            (did,doc,kind)
        )

        c.execute(
            'INSERT INTO anchor VALUES(?,?,?,?,?,?,?)',
            (
                cid,did,pk,url,locator,
                page,state
            )
        )


def e42_check(c,k):

    assert c.execute(
        'PRAGMA integrity_check'
    ).fetchone()[0]=='ok'

    assert not list(
        c.execute('PRAGMA foreign_key_check')
    )

    rows=c.execute('''
        SELECT claim_id,pk,url,locator
        FROM anchor
        ORDER BY claim_id
    ''')

    expected=k.execute('''
        SELECT claim_id,pk,
            coalesce(url,''),
            coalesce(locator,'')
        FROM import_record
        ORDER BY claim_id
    ''')

    for a,b in zip_longest(rows,expected):

        assert (
            a is not None
            and b is not None
            and tuple(a)==tuple(b)
        )

    for cid,doc,url,locator,page,state,docurl,kind in c.execute('''
        SELECT a.claim_id,a.document_id,
            a.url,a.locator,a.physical_page,a.state,
            d.url,d.kind
        FROM anchor a
        JOIN document d ON d.id=a.document_id
    '''):

        assert e42_reference(
            url,locator
        )==(docurl,kind,page,state)

        assert doc==e42_id(docurl)

    return c.execute(
        'SELECT count(*) FROM anchor'
    ).fetchone()[0]


def e42_stats(c):

    c.row_factory=sqlite3.Row

    counts={}

    for table in (
        'document','anchor','local_file',
        'version','attempt'
    ):

        counts[table]=c.execute(
            'SELECT count(*) FROM '+table
        ).fetchone()[0]

    counts['distinct_local_hashes']=c.execute('''
        SELECT count(DISTINCT sha256)
        FROM local_file
    ''').fetchone()[0]

    counts['distinct_version_hashes']=c.execute('''
        SELECT count(DISTINCT sha256)
        FROM version
    ''').fetchone()[0]

    counts['anchors_with_retrieved_document']=c.execute('''
        SELECT count(*)
        FROM anchor a
        WHERE EXISTS(
            SELECT 1 FROM version v
            WHERE v.document_id=a.document_id
        )
    ''').fetchone()[0]

    counts['certified_spatial_anchors']=0

    return dict(

        method='4.2.0',

        counts=counts,

        states={
            r[0]:r[1]
            for r in c.execute('''
                SELECT state,count(*)
                FROM anchor
                GROUP BY state
                ORDER BY state
            ''')
        },

        document_kinds={
            r[0]:r[1]
            for r in c.execute('''
                SELECT kind,count(*)
                FROM document
                GROUP BY kind
                ORDER BY kind
            ''')
        },

        acquisition=[
            dict(r)
            for r in c.execute('''
                SELECT d.url,a.status,a.detail
                FROM attempt a
                JOIN document d
                ON d.id=a.document_id
                ORDER BY d.url
            ''')
        ],

        metadata={
            r[0]:json.loads(r[1])
            for r in c.execute(
                'SELECT key,value FROM meta ORDER BY key'
            )
        },

        local_file_association_inferred=False,

        historical_verification=False
    )


def e42_versions(c,did,page=None):

    rows=[]

    for r in c.execute('''
        SELECT *
        FROM version
        WHERE document_id=?
        ORDER BY sha256
    ''',(did,)):

        item=dict(r)

        count=item['page_count']

        item['page_exists_in_parsed_version']=(
            1<=page<=count
            if page is not None
            and count is not None
            else None
        )

        item['quote_verified']=False
        item['bbox_verified']=False

        rows.append(item)

    return rows


def e42_query(c,k,p):

    c.row_factory=sqlite3.Row
    k.row_factory=sqlite3.Row

    if p.get('mode')=='evidence_stats':

        return e42_stats(c)

    eid=p.get('id','')
    node=info(k,eid)

    if not node:

        raise ValueError('Unknown entity')

    offset=max(0,int(p.get('offset',0)))

    state=p.get('state','')

    if state not in (
        '',
        'pdf_page_candidate',
        'conflicting_page_references',
        'unverified_remote_reference',
        'local_or_unknown_reference'
    ):

        raise ValueError('Unknown evidence state')

    linked=p.get('linked','0')=='1'

    summary={}
    rows=[]
    total=0

    for r in k.execute(
        DOSSIER_SQL,(eid,eid)
    ):

        anchor=c.execute('''
            SELECT a.*,d.url AS document_url,
                d.kind AS document_kind
            FROM anchor a
            JOIN document d
                ON d.id=a.document_id
            WHERE a.claim_id=?
        ''',(r['id'],)).fetchone()

        if anchor is None:

            raise RuntimeError(
                'Evidence index requires rebuild'
            )

        st=anchor['state']

        summary[st]=summary.get(st,0)+1

        if state and st!=state:
            continue

        versions=e42_versions(
            c,
            anchor['document_id'],
            anchor['physical_page']
        )

        if linked and not versions:
            continue

        total+=1

        if not offset<total<=offset+25:
            continue

        item=dict(anchor)

        item.update(

            predicate=r['predicate'],

            subject_label=r['subject_label'],

            object_label=r['object_label'],

            versions=versions,

            certified=False
        )

        rows.append(item)

    return dict(

        method='4.2.0',

        node=node,

        total=total,

        rows=rows,

        summary=summary,

        state=state,

        linked=linked,

        global_stats=e42_stats(c),

        spatial_anchor_certification=False
    )


def read(data,p):

    if p.get('mode') not in (
        'evidence_stats',
        'evidence_index'
    ):

        return _read41_evidence(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/E42_DB)
    ) as c:

        with closing(
            ownership.readonly(Path(data)/DBNAME)
        ) as k:

            return e42_query(c,k,p)

"""

JS=r'''

/* ATLAS 4.2 EVIDENCE ARCHITECTURE */

const AG42=(()=>{

 const labels={
    pdf_page_candidate:
        'Υποψήφια σελίδα PDF',

    conflicting_page_references:
        'Αντικρουόμενες αναφορές σελίδας',

    unverified_remote_reference:
        'Μη πιστοποιημένη διαδικτυακή παραπομπή',

    local_or_unknown_reference:
        'Τοπική ή άγνωστη αναφορά'
 };

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn){

    const b=E('button',text);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function mount(host,n){

    const box=E('details',null,'a42');

    box.dataset.entityId=n.id;

    box.append(
        E('summary','Πρωτογενή αρχεία και τεκμήρια')
    );

    const inner=E('div',null,'a42-inner');

    const state=E('select');

    state.append(
        new Option('Όλες οι παραπομπές','')
    );

    for(const [k,v] of Object.entries(labels)){

        state.append(new Option(v,k));
    }

    const linked=E('input');

    linked.type='checkbox';

    const label=E('label');

    label.append(
        linked,
        document.createTextNode(
            ' Μόνο με καταγεγραμμένο τοπικό αρχείο πηγής'
        )
    );

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(state,label);

    const output=E('div',null,'a42-output');

    inner.append(

        E('p',
            'Η παραπομπή, το έγγραφο και η έκδοση του αρχείου '+
            'είναι διαφορετικά αντικείμενα. Η ύπαρξη PDF δεν '+
            'πιστοποιεί από μόνη της τον ιστορικό ισχυρισμό.',
            'a40-muted'),

        controls,output
    );

    box.append(inner);

    host.append(box);

    let offset=0,ticket=0,loaded=false;

    function reset(){

        offset=0;

        return load();
    }

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Ανάκτηση τεκμηρίων…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'evidence_index',
                    id:n.id,
                    offset,
                    state:state.value,
                    linked:linked.checked?'1':'0'
                })
            );

            if(t!==ticket||!box.isConnected)return;

            const g=d.global_stats.counts;

            output.replaceChildren(

                E('h4','Κάλυψη αρχείου'),

                E('p',
                    g.document+' αναγνωριστικά εγγράφων · '+
                    g.anchor+' συνδέσεις ισχυρισμών · '+
                    g.version+' καταγεγραμμένες εκδόσεις'),

                E('p',
                    g.local_file+' τοπικά αρχεία που απογράφηκαν · '+
                    g.certified_spatial_anchors+
                    ' πιστοποιημένες χωρικές παραπομπές',
                    'a40-muted')
            );

            const quality=E('details');

            quality.append(
                E('summary','Κατάσταση παραπομπών')
            );

            for(const [k,v] of Object.entries(
                d.summary
            )){

                quality.append(
                    E('p',(labels[k]||k)+': '+v)
                );
            }

            output.append(quality);

            for(const r of d.rows){

                const card=E(
                    'details',null,'a42-record'
                );

                card.append(

                    E('summary',
                        r.subject_label+' / '+
                        (r.object_label||r.predicate)),

                    E('p',
                        labels[r.state]||r.state),

                    E('p',
                        r.locator||'Χωρίς εντοπιστή'),

                    E('small',
                        'Υποψήφια φυσική σελίδα: '+
                        (r.physical_page??'Άγνωστη')),

                    E('small',
                        'Αναγνωριστικό εγγράφου: '+
                        r.document_id)
                );

                if(r.pk!=null){

                    card.append(
                        B('Αρχική καταχώριση',
                            ()=>detail(r.pk))
                    );
                }

                if(/^https?:\/\//i.test(r.url)){

                    card.append(urlLink(r.url));
                }

                if(!r.versions.length){

                    card.append(E(
                        'p',
                        'Δεν έχει συνδεθεί πραγματικό αρχείο '+
                        'με αυτή την παραπομπή.',
                        'a42-warning'
                    ));
                }

                for(const v of r.versions){

                    const version=E(
                        'div',null,'a42-version'
                    );

                    version.append(

                        E('strong',
                            'Ανακτημένο αρχείο'),

                        E('small',
                            'SHA-256: '+v.sha256),

                        E('small',
                            'Μέγεθος: '+v.bytes+' bytes'),

                        E('small',
                            'Τοπική διαδρομή: '+v.path),

                        E('small',
                            'Ανάκτηση: '+v.retrieved),

                        E('small',
                            'Έλεγχος: '+v.validation),

                        E('small',
                            'Αριθμός σελίδων: '+
                            (v.page_count??'Μη αναλυμένος')),

                        E('p',
                            v.page_exists_in_parsed_version===true
                            ?'Η αναφερόμενη σελίδα υπάρχει στην αναλυμένη έκδοση.'
                            :v.page_exists_in_parsed_version===false
                            ?'Η σελίδα βρίσκεται εκτός ορίων της έκδοσης.'
                            :'Η φυσική σελίδα δεν έχει ακόμη ελεγχθεί.'),

                        E('p',
                            'Το χωρίο και οι συντεταγμένες '+
                            'δεν έχουν πιστοποιηθεί.',
                            'a42-warning')
                    );

                    card.append(version);
                }

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return load();
            });

            const next=B('→',()=>{

                offset+=25;

                return load();
            });

            prev.disabled=offset===0;
            next.disabled=offset+25>=d.total;

            output.append(

                prev,

                E('span',
                    ' '+d.total+' παραπομπές '),

                next
            );

            box.dataset.total=String(d.total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(t===ticket){

                output.replaceChildren(
                    E('p',
                        'Αδυναμία ανάκτησης: '+e.message)
                );
            }
        }
    }

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)load();
    });

    state.onchange=reset;

    linked.onchange=reset;
 }

 return {mount};

})();
'''

CSS=r'''

/* ATLAS 4.2 EVIDENCE */

.a42{
    border:1px solid #dce5eb;
    border-radius:9px;
    background:#f8fafb;
    margin:14px 0;
}

.a42>summary{
    padding:13px;
    cursor:pointer;
    color:#294e64;
    font-weight:600;
}

.a42-inner{
    padding:15px;
}

.a42-output{
    overflow-wrap:anywhere;
}

.a42-record{
    background:white;
    border:1px solid #dce5eb;
    border-radius:7px;
    padding:13px;
    margin:9px 0;
}

.a42-record summary{
    cursor:pointer;
    font-weight:600;
}

.a42-record small{
    display:block;
    margin:7px 0;
    color:#617582;
}

.a42-version{
    border:1px solid #cbdde5;
    background:#f2f7f9;
    padding:13px;
    border-radius:8px;
    margin:12px 0;
}

.a42-warning{
    color:#78591f;
    background:#fff6e3;
    padding:10px;
    border-radius:5px;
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

    path=ROOT/'qa'/'atlas41_standalone.py'

    assert path.is_file(),(
        'Permanent Atlas 4.1 QA is missing'
    )

    manifest_path=ROOT/'qa'/'atlas41_manifest.json'

    manifest=json.loads(
        manifest_path.read_text(encoding='utf-8')
    )

    assert manifest['version']=='4.1.0'

    assert manifest['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas41_permanent_qa',path
    )

    module=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(module)

    print('PERMANENT ATLAS 4.1 QA: VERIFIED')

    return module


def synthetic_qa(k):

    u='https://example.org/a.pdf'

    assert k.e42_reference(
        u+'#page=31','Annex PDF page 31'
    )==(
        u,'pdf',31,'pdf_page_candidate'
    )

    assert k.e42_reference(
        u+'#page=32','Annex PDF page 31'
    )[2:]==(
        None,'conflicting_page_references'
    )

    assert k.e42_reference(
        u+'#section=3','printed page 31'
    )[0]==u+'#section=3'

    assert k.e42_reference(
        u,'printed page 31'
    )[2] is None

    assert k.e42_reference(
        'atlas://pk/7','Atlas pk 7'
    )[3]=='local_or_unknown_reference'

    assert k.e42_reference(
        u,'PDF page 0'
    )[2] is None

    assert k.e42_reference(
        u+'?v=1#page=3',''
    )[0]==u+'?v=1'

    with closing(sqlite3.connect(':memory:')) as old:

        with closing(sqlite3.connect(':memory:')) as c:

            c.execute('PRAGMA foreign_keys=ON')

            old.execute('''
                CREATE TABLE import_record(
                    claim_id TEXT,pk INTEGER,
                    url TEXT,locator TEXT
                )
            ''')

            old.executemany('''
                INSERT INTO import_record VALUES(?,?,?,?)
            ''',[
                ('a',1,u+'#page=31','PDF page 31'),
                ('b',2,u+'#page=32','PDF page 32'),
                ('c',3,None,None)
            ])

            k.e42_build_refs(c,old)

            assert k.e42_check(c,old)==3

            assert c.execute(
                'SELECT count(*) FROM document'
            ).fetchone()[0]==2

            c.execute('''
                UPDATE anchor
                SET locator='bad'
                WHERE claim_id='a'
            ''')

            try:

                k.e42_check(c,old)

            except AssertionError:

                pass

            else:

                raise AssertionError(
                    'Tampering not detected'
                )

    print('EVIDENCE CORE: 10/10 PASS')


def inventory_local(c):

    maximum_files=3000
    maximum_bytes=2*1024**3
    maximum_single=100*1024**2

    count=0
    size=0
    skipped=0
    errors=0
    truncated=False

    ignore={
        '.git','.venv','venv','node_modules',
        '__pycache__','web','qa',
        'graph-v2-backups','runtime-logs',
        'evidence42'
    }

    suffixes={
        '.pdf':'pdf',
        '.html':'html',
        '.htm':'html'
    }

    for directory,dirs,files in os.walk(
        ROOT,followlinks=False
    ):

        dirs[:]=sorted(
            d for d in dirs

            if d not in ignore

            and not (Path(directory)/d).is_symlink()
        )

        for name in sorted(files):

            path=Path(directory)/name

            kind=suffixes.get(
                path.suffix.lower()
            )

            if not kind or path.is_symlink():
                continue

            try:

                initial=path.stat()

                if initial.st_size>maximum_single:

                    skipped+=1
                    continue

                if (
                    count>=maximum_files
                    or size+initial.st_size>maximum_bytes
                ):

                    truncated=True
                    break

                digest=file_sha(path)

                final=path.stat()

                if (
                    initial.st_size!=final.st_size
                    or initial.st_mtime_ns!=final.st_mtime_ns
                ):

                    skipped+=1
                    continue

                c.execute('''
                    INSERT INTO local_file
                    VALUES(?,?,?,?)
                ''',(
                    str(path.relative_to(ROOT)),
                    digest,
                    final.st_size,
                    kind
                ))

                count+=1
                size+=final.st_size

            except OSError:

                errors+=1

        if truncated:
            break

    report=dict(
        files=count,
        bytes=size,
        skipped=skipped,
        errors=errors,
        truncated=truncated,
        maximum_files=maximum_files,
        maximum_bytes=maximum_bytes,
        automatic_url_association=False
    )

    c.execute(
        'INSERT INTO meta VALUES(?,?)',
        ('local_inventory',json.dumps(report))
    )

    print(
        'REAL LOCAL SOURCE INVENTORY:',
        json.dumps(report)
    )

    return report


class RestrictedRedirect(
    urllib.request.HTTPRedirectHandler
):

    def redirect_request(
        self,req,fp,code,msg,headers,newurl
    ):

        u=urllib.parse.urlsplit(newurl)

        if (
            u.scheme!='https'
            or u.hostname!='documents1.worldbank.org'
            or u.username
            or u.password
            or u.port not in (None,443)
        ):

            raise ValueError(
                'External redirect blocked'
            )

        return super().redirect_request(
            req,fp,code,msg,headers,newurl
        )


def acquire_document(c,url):

    did=c.execute(
        'SELECT id FROM document WHERE url=?',
        (url,)
    ).fetchone()

    if did is None:

        print(
            'SOURCE NOT IN CURRENT INDEX:',url
        )

        return

    did=did[0]

    folder=ROOT/'data'/'evidence42'/'objects'

    folder.mkdir(
        parents=True,exist_ok=True
    )

    maximum=30*1024*1024

    fd,tmp=tempfile.mkstemp(
        prefix='source-',
        suffix='.part',
        dir=folder
    )

    tmp=Path(tmp)

    try:

        opener=urllib.request.build_opener(
            RestrictedRedirect()
        )

        request=urllib.request.Request(
            url,
            headers={
                'User-Agent':
                    'AtlasLocalHistoricalResearch/4.2',
                'Accept':'application/pdf',
                'Accept-Encoding':'identity'
            }
        )

        h=hashlib.sha256()
        total=0

        deadline=time.monotonic()+90

        with os.fdopen(fd,'wb') as f:

            with opener.open(
                request,timeout=20
            ) as response:

                final_url=response.geturl()

                parsed=urllib.parse.urlsplit(
                    final_url
                )

                assert (
                    parsed.scheme=='https'
                    and parsed.hostname==
                        'documents1.worldbank.org'
                    and not parsed.username
                    and not parsed.password
                )

                content_type=response.headers.get(
                    'Content-Type',''
                ).split(';')[0].strip().lower()

                if content_type not in (
                    'application/pdf',
                    'application/octet-stream'
                ):

                    raise ValueError(
                        'Unexpected content type: '+content_type
                    )

                length=response.headers.get(
                    'Content-Length'
                )

                if length and int(length)>maximum:

                    raise ValueError(
                        'Source exceeds download limit'
                    )

                while True:

                    if time.monotonic()>deadline:

                        raise TimeoutError(
                            'Source retrieval deadline exceeded'
                        )

                    block=response.read(65536)

                    if not block:
                        break

                    total+=len(block)

                    if total>maximum:

                        raise ValueError(
                            'Source exceeds download limit'
                        )

                    f.write(block)
                    h.update(block)

                if length and total!=int(length):

                    raise ValueError(
                        'Content length mismatch'
                    )

            f.flush()

            os.fsync(f.fileno())

        with tmp.open('rb') as f:

            head=f.read(1024)

            f.seek(
                max(0,total-8192)
            )

            tail=f.read()

        if (
            not head.startswith(b'%PDF-')
            or b'%%EOF' not in tail
        ):

            raise ValueError(
                'PDF signature or EOF missing'
            )

        digest=h.hexdigest()

        assert file_sha(tmp)==digest

        dest=folder/(digest+'.pdf')

        if dest.exists():

            assert file_sha(dest)==digest

        else:

            os.replace(tmp,dest)

        validation='pdf_signature_and_eof_only'

        pages=None

        # No package is installed. Optional parser
        # is used only if already available.

        try:

            import fitz

            with fitz.open(str(dest)) as doc:

                if doc.is_pdf and not doc.needs_pass:

                    pages=doc.page_count

                    if pages>0:

                        validation='pdf_structure_opened'

                    else:

                        pages=None

        except Exception:

            pages=None

        retrieved=datetime.now(
            timezone.utc
        ).isoformat()

        c.execute('''
            INSERT INTO version
            VALUES(?,?,?,?,?,?,?,?)
        ''',(
            did,digest,total,
            str(dest.relative_to(ROOT)),
            final_url,retrieved,
            validation,pages
        ))

        c.execute('''
            INSERT INTO attempt
            VALUES(?,?,?)
        ''',(
            did,'retrieved',
            validation
        ))

        print(
            'PRIMARY DOCUMENT RETRIEVED:',
            json.dumps({
                'url':url,
                'sha256':digest,
                'bytes':total,
                'page_count':pages,
                'validation':validation
            })
        )

    except Exception as e:

        c.execute('''
            INSERT INTO attempt
            VALUES(?,?,?)
        ''',(
            did,'failed_or_blocked',
            str(e)[:1000]
        ))

        print(
            'PRIMARY DOCUMENT NOT RETRIEVED:',
            url,str(e)
        )

    finally:

        if tmp.exists():
            tmp.unlink()


def verify_versions(c):

    for path,digest,size in c.execute('''
        SELECT path,sha256,bytes FROM version
    '''):

        file=(ROOT/path).resolve()

        managed=(
            ROOT/'data'/'evidence42'/'objects'
        ).resolve()

        assert file.parent==managed

        assert file.name==digest+'.pdf'

        assert file.stat().st_size==size

        assert file_sha(file)==digest

    print('RETRIEVED DOCUMENT BYTE INTEGRITY: PASS')


def prepare_browser(q):

    q.prepare_browser_qa()

    previous=q.qa_namespace['run_browser']

    def run42(c):

        previous(c)

        print('=== ATLAS 4.2 EVIDENCE BROWSER QA ===')

        c.ev(
            "(async()=>{await AG30.open("+
            json.dumps(NIBID)+");return true})()"
        )

        q.wait(
            c,
            "document.querySelector('.a42')"
            "?.dataset.entityId==="+json.dumps(NIBID),
            'EVIDENCE EXACT PROFILE'
        )

        q.click(c,'.a42 > summary')

        q.wait(
            c,
            "!!document.querySelector("
            "'.a42[data-ready=true]')",
            'EVIDENCE INDEX RENDER'
        )

        d=q.get({
            'mode':'evidence_index',
            'id':NIBID
        })

        assert c.ev(
            "Number(document.querySelector("
            "'.a42').dataset.total)"
        )==d['total']==197

        assert c.ev(
            "document.querySelectorAll("
            "'.a42-record').length"
        )==len(d['rows'])

        assert not d[
            'spatial_anchor_certification'
        ]

        print('REAL ENTITY EVIDENCE COUNTS: PASS')

        c.ev("""
            (()=>{
                const select=document.querySelector(
                    '.a42 select'
                );

                select.value='pdf_page_candidate';

                select.dispatchEvent(
                    new Event('change',{bubbles:true})
                );

                return true;
            })()
        """)

        filtered=q.get({
            'mode':'evidence_index',
            'id':NIBID,
            'state':'pdf_page_candidate'
        })

        q.wait(
            c,
            "document.querySelector('.a42')"
            "?.dataset.ready==='true'"
            "&&Number(document.querySelector("
            "'.a42').dataset.total)==="+
            str(filtered['total']),
            'PDF PAGE CANDIDATE FILTER'
        )

        assert filtered['total']>0

        assert not c.errors

        print('EVIDENCE BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run42


def verify_only():

    import atlas_knowledge as k

    q=load_qa()

    data=ROOT/'data'

    with closing(
        readonly(data/EVIDENCE_DB)
    ) as c:

        with closing(
            readonly(data/k.DBNAME)
        ) as old:

            assert k.e42_check(c,old)==16287

            verify_versions(c)

    synthetic_qa(k)

    prepare_browser(q)

    q.browser_qa()

    print('STANDALONE ATLAS 4.2 QA: PASS')


def main():

    print(
        '=== ATLAS PRIMARY SOURCE ARCHITECTURE 4.2 ==='
    )

    import atlas_knowledge as oldk

    q=load_qa()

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

    tests=dict(q.TESTS)

    tests['ontology']={
        'mode':'ontology_projection',
        'id':NIBID
    }

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['stats']['entities']==8402

    assert sum(
        before['stats']['claims'].values()
    )==16287

    assert before['stats']['canonical']=={
        'relation':14528,
        'event':0,
        'interest':54,
        'money':0,
        'observation':0
    }

    assert before['ontology']['total']==197

    print('CERTIFIED 4.1 LIVE BASELINE: PASS')

    data=ROOT/'data'

    original_db=data/oldk.DBNAME

    knowledge_hash=file_sha(original_db)

    review=data/'atlas_review_304.sqlite'

    review_hash=file_sha(review)

    final_index=data/EVIDENCE_DB

    assert not final_index.exists(),(
        'Evidence database already exists'
    )

    candidate=data/(
        'atlas42_candidate_'+
        datetime.now().strftime(
            '%Y%m%d_%H%M%S_%f'
        )+'.sqlite'
    )

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas42_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(
        compile(
            knowledge,
            'atlas42_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    synthetic_qa(k)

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

    print('VERIFIED SOURCE BACKUP:',backup)

    written=[]
    stopped=False
    installed_index=False
    process=None

    permanent=ROOT/'qa'/'atlas42_standalone.py'
    manifest_path=ROOT/'qa'/'atlas42_manifest.json'

    assert not permanent.exists()
    assert not manifest_path.exists()

    qa_written=[]

    try:

        with closing(
            readonly(original_db)
        ) as old:

            with closing(
                sqlite3.connect(candidate)
            ) as c:

                c.execute('PRAGMA foreign_keys=ON')

                k.e42_build_refs(c,old)

                assert k.e42_check(c,old)==16287

                print(
                    'COMPLETE CLAIM REFERENCE LEDGER: PASS'
                )

                inventory_local(c)

                for url in KNOWN_DOCUMENTS:

                    acquire_document(c,url)

                c.execute(
                    'INSERT INTO meta VALUES(?,?)',
                    (
                        'knowledge_sha256',
                        json.dumps(knowledge_hash)
                    )
                )

                c.execute(
                    'INSERT INTO meta VALUES(?,?)',
                    (
                        'spatial_certification',
                        json.dumps(False)
                    )
                )

                c.commit()

                assert k.e42_check(c,old)==16287

                verify_versions(c)

                stats=k.e42_stats(c)

                print(
                    'REAL EVIDENCE INVENTORY:',
                    json.dumps(
                        stats,
                        ensure_ascii=False
                    )
                )

                d=k.e42_query(
                    c,old,{
                        'mode':'evidence_index',
                        'id':NIBID
                    }
                )

                assert d['total']==197

                assert (
                    stats['counts']['anchor']==16287
                )

                doc_url=KNOWN_DOCUMENTS[0]

                rows=c.execute('''
                    SELECT DISTINCT physical_page
                    FROM anchor a
                    JOIN document d
                        ON d.id=a.document_id
                    WHERE d.url=?
                    ORDER BY physical_page
                ''',(doc_url,)).fetchall()

                pages={
                    r[0] for r in rows
                }

                assert {31,32}.issubset(pages)

                print(
                    'REAL MULTIPAGE DOCUMENT IDENTITY: PASS'
                )

                print(
                    'REAL NIBID EVIDENCE SUMMARY:',
                    json.dumps(d['summary'])
                )

                seen=set()

                for offset in range(
                    0,d['total'],25
                ):

                    page=k.e42_query(
                        c,old,{
                            'mode':'evidence_index',
                            'id':NIBID,
                            'offset':str(offset)
                        }
                    )

                    for r in page['rows']:

                        assert (
                            r['claim_id'] not in seen
                        )

                        seen.add(r['claim_id'])

                        assert not r['certified']

                assert len(seen)==197

                print('EVIDENCE PAGINATION: PASS')

        index_hash=file_sha(candidate)

        js=originals['web/app.js'].decode(
            'utf-8-sig'
        )

        js=once(
            js,
            'const AG40=(()=>{',
            JS+'\nconst AG40=(()=>{'
        )

        js=once(
            js,
            'AG41.mount(panel,n);',
            'AG41.mount(panel,n);\n'
            '    AG42.mount(panel,n);'
        )

        html=once(
            originals['web/index.html'].decode(
                'utf-8-sig'
            ),
            'Research workstation / Historical Ontology 4.1',
            'Research workstation / Primary Sources 4.2'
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

        check=backup/'candidate42.js'

        check.write_bytes(new['web/app.js'])

        node=shutil.which('node')

        assert node

        subprocess.run(
            [node,'--check',str(check)],
            check=True
        )

        check.unlink()

        print('COMPLETE JAVASCRIPT SYNTAX: PASS')

        assert file_sha(original_db)==knowledge_hash

        assert file_sha(review)==review_hash

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        subprocess.run(
            [
                'powershell.exe','-NoProfile',
                '-Command',
                'Stop-Process -Id '+
                str(server['ProcessId'])+
                ' -ErrorAction Stop'
            ],
            check=True,timeout=30
        )

        stopped=True

        q.wait_port_free()

        assert not final_index.exists()

        os.replace(candidate,final_index)

        installed_index=True

        assert file_sha(final_index)==index_hash

        print('ATOMIC EVIDENCE INDEX INSTALL: PASS')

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

        live=q.get({
            'mode':'evidence_index',
            'id':NIBID
        })

        assert live==d

        print('LIVE/OFFLINE EVIDENCE MATCH: PASS')

        def regression():

            for name,p in tests.items():

                assert q.get(p)==before[name],name

                print(
                    'ENGINE REGRESSION PASS:',name
                )

        regression()

        prepare_browser(q)

        q.browser_qa()

        regression()

        assert file_sha(original_db)==knowledge_hash

        assert file_sha(review)==review_hash

        assert file_sha(final_index)==index_hash

        for name,blob in new.items():

            assert (ROOT/name).read_bytes()==blob

        assert (
            ROOT/'atlas.py'
        ).read_bytes()==originals['atlas.py']

        with closing(
            readonly(final_index)
        ) as c:

            with closing(
                readonly(original_db)
            ) as old:

                assert k.e42_check(c,old)==16287

                verify_versions(c)

        q.atomic_write(
            permanent,
            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        manifest=dict(
            version='4.2.0',
            evidence_database=EVIDENCE_DB,
            evidence_sha256=index_hash,
            knowledge_sha256=knowledge_hash,
            stats=stats,
            source_hashes={
                name:sha(
                    (ROOT/name).read_bytes()
                )
                for name in EXPECTED
            },
            historical_verification=False,
            certified_spatial_anchors=0,
            original_qa_recovered=False
        )

        q.atomic_write(
            manifest_path,
            json.dumps(
                manifest,
                ensure_ascii=False,
                indent=2
            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT 4.2 QA:',permanent)

        print(
            'ORIGINAL KNOWLEDGE DATABASE: UNCHANGED'
        )

        print('REVIEW DATABASE: UNCHANGED')

        print('PERMANENT EVIDENCE MANIFEST: PASS')

    except BaseException:

        if any(
            (ROOT/name).read_bytes()!=new[name]
            for name in written
        ):

            print(
                'ROLLBACK REFUSED: CONCURRENT SOURCE CHANGE'
            )

            raise

        if installed_index:

            if file_sha(final_index)!=index_hash:

                print(
                    'ROLLBACK REFUSED: EVIDENCE INDEX CHANGED'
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

        if installed_index:

            final_index.unlink()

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

            print('CERTIFIED ATLAS 4.1 RESTORED: PASS')

        print(
            'ANY ACQUIRED SOURCE FILES RETAINED '
            'AS UNPROMOTED LOCAL OBJECTS'
        )

        raise

    finally:

        if candidate.exists():

            candidate.unlink()

    print('ATLAS 4.2: CERTIFIED')

    print(
        'EVIDENCE COUNTS:',
        json.dumps(stats['counts'])
    )

    print('DOCUMENT REGISTRY: ENABLED')

    print('DOCUMENT VERSION REGISTRY: ENABLED')

    print('LOCAL ARCHIVE INVENTORY: ENABLED')

    print('CONTENT SHA256: ENABLED')

    print('SOURCE ACQUISITION LOG: ENABLED')

    print('CLAIM REFERENCE COVERAGE: 16287/16287')

    print('PAGE REFERENCE NORMALIZATION: ENABLED')

    print('CERTIFIED SPATIAL ANCHORS: 0')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('AUTOMATIC LOCAL FILE ASSOCIATION: DISABLED')

    print('ORIGINAL KNOWLEDGE DATABASE WRITES: 0')

    print('PERMANENT INDEPENDENT QA: ENABLED')

    print('EXTERNAL LIBRARIES INSTALLED: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()