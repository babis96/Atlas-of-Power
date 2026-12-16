from pathlib import Path
from datetime import datetime
from contextlib import closing
import os,sys,json,sqlite3,hashlib
import subprocess,shutil,importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"b1d529e5cff89827351c4d45febf1c3973e01a31334eafd283ac9ae6884175d4",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"c5c686ea8649d942c12f0abd8d95fdf096d127f1b0d588663dda5bb771d348d1",
    "web/index.html":"08af7e64ce61b3f33aedf34abfcb88884571e1497e27be8f007161a819dfab5c",
    "web/style.css":"d9b5ecc6cc1a9a53679aba5d387f570c42259f099d47684b90d0dd4c2a57e3ff"
}

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

PEER="src:1c82da1f308bd69c8ff8ab8277a2e792d599327db22af5712bfddc9f116b6b04"

EXTENSION=r"""

# ATLAS 4.5E PRIMARY EVIDENCE DISCOVERY

import sqlite3,json,hashlib
from collections import defaultdict,Counter
from pathlib import Path
from contextlib import closing

_read45d_evidence_discovery=read


def d45e_phrase(value):

    value=str(value or '').strip()

    if (
        not 1<=len(value)<=120
        or not any(ch.isalnum() for ch in value)
    ):

        raise ValueError(
            'Enter a search phrase (1-120 characters)'
        )

    return '"'+value.replace('"','""')+'"'


def d45e_hits(t,q,other=''):

    term=d45e_phrase(q)

    if other:

        term+=' AND '+d45e_phrase(other)

    total=t.execute('''
        SELECT count(*)
        FROM pdf_fts
        WHERE pdf_fts MATCH ?
    ''',(term,)).fetchone()[0]

    rows=t.execute('''
        SELECT
            f.sha256,
            f.page,
            snippet(pdf_fts,2,'[',']',' ... ',32),
            p.body_hash

        FROM pdf_fts f

        JOIN pdf_page p
            ON p.sha256=f.sha256
            AND p.page=f.page

        WHERE pdf_fts MATCH ?

        ORDER BY
            bm25(pdf_fts),
            f.sha256,
            f.page

        LIMIT 5000
    ''',(term,)).fetchall()

    return total,[
        dict(zip(
            ('sha256','page','snippet','body_hash'),
            r
        ))
        for r in rows
    ]


def d45e_refs(c,e,eid):

    adjacent={
        r[0]
        for r in c.execute('''
            SELECT id FROM claim
            WHERE subject=? OR object=?
        ''',(eid,eid))
    }

    refs=defaultdict(set)

    own=defaultdict(set)

    versions=defaultdict(list)

    for digest,doc,url in e.execute('''
        SELECT v.sha256,v.document_id,d.url

        FROM version v

        JOIN document d
            ON d.id=v.document_id

        ORDER BY v.sha256,v.document_id
    '''):

        versions[digest].append(dict(
            document_id=doc,
            url=url
        ))

    for digest,page,cid in e.execute('''
        SELECT
            v.sha256,
            a.physical_page,
            a.claim_id

        FROM anchor a

        JOIN version v
            ON v.document_id=a.document_id

        WHERE a.state='pdf_page_candidate'

        AND a.physical_page IS NOT NULL
    '''):

        key=(digest,page)

        refs[key].add(cid)

        if cid in adjacent:

            own[key].add(cid)

    return refs,own,versions


def d45e_query(c,e,t,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    q=p.get('q',seed['label']).strip()

    other=p.get('other','').strip()

    scope=p.get('scope','all')

    offset=max(0,int(p.get('offset',0)))

    if scope not in (
        'all','linked','unlinked'
    ):

        raise ValueError('Unknown scope')

    total,hits=d45e_hits(t,q,other)

    refs,own,versions=d45e_refs(c,e,eid)

    result=[]

    for hit in hits:

        key=(hit['sha256'],hit['page'])

        row=dict(
            hit,

            versions=versions.get(key[0],[]),

            registered_claim_count=len(refs[key]),

            entity_claim_ids=sorted(own[key]),

            anchor_verified=False
        )

        result.append(row)

    summary=dict(

        matches=total,

        examined=len(result),

        linked=sum(
            bool(r['entity_claim_ids'])
            for r in result
        ),

        unlinked=sum(
            not r['entity_claim_ids']
            for r in result
        ),

        distinct_pdf_hashes=len({
            r['sha256']
            for r in result
        }),

        indexed_pages=t.execute(
            'SELECT count(*) FROM pdf_page'
        ).fetchone()[0],

        text_pages=t.execute(
            "SELECT count(*) FROM pdf_page "
            "WHERE length(trim(body))>0"
        ).fetchone()[0]
    )

    definition=dict(
        id=eid,
        q=q,
        other=other
    )

    digest=cube_digest(dict(

        method='4.5E',

        definition=definition,

        summary=summary,

        rows=result
    ))

    selected=[
        r for r in result

        if scope=='all'

        or bool(r['entity_claim_ids'])==(
            scope=='linked'
        )
    ]

    return dict(

        method='4.5E',

        seed=seed,

        definition=definition,

        scope=scope,

        summary=summary,

        total=len(selected),

        rows=selected[offset:offset+25],

        offset=offset,

        fingerprint=digest,

        truncated=total>len(result),

        historical_verification=False,

        relationship_inferred=False,

        source_independence_verified=False,

        spatial_certification=False
    )


def d45e_test():

    with closing(
        sqlite3.connect(':memory:')
    ) as c, closing(
        sqlite3.connect(':memory:')
    ) as e, closing(
        sqlite3.connect(':memory:')
    ) as t:

        c.executescript('''

            CREATE TABLE claim(id,subject,object);

            INSERT INTO claim VALUES
                ('c1','a','b'),
                ('c2','x','y');

        ''')

        e.executescript('''

            CREATE TABLE document(id,url);

            CREATE TABLE version(sha256,document_id);

            CREATE TABLE anchor(
                claim_id,document_id,physical_page,state
            );

            INSERT INTO document VALUES
                ('d','https://example.org/a.pdf');

            INSERT INTO version VALUES
                ('hash','d');

            INSERT INTO anchor VALUES
                ('c1','d',1,'pdf_page_candidate'),
                ('c2','d',2,'pdf_page_candidate'),
                ('c1','d',3,'conflicting_page_references');

        ''')

        t.executescript('''

            CREATE TABLE pdf_page(
                sha256,page,body,body_hash
            );

            CREATE VIRTUAL TABLE pdf_fts USING fts5(
                sha256 UNINDEXED,
                page UNINDEXED,
                body,
                tokenize='unicode61 remove_diacritics 2'
            );

            INSERT INTO pdf_page VALUES
                ('hash',1,'National Bank Greece','h1'),
                ('hash',2,'National Bank Italy','h2'),
                ('hash',3,'National and Bank','h3'),
                ('hash',4,'','h4');

            INSERT INTO pdf_fts
                SELECT sha256,page,body FROM pdf_page;

        ''')

        assert d45e_hits(
            t,'National Bank'
        )[0]==2

        assert d45e_hits(
            t,'National Bank','Greece'
        )[0]==1

        assert d45e_hits(
            t,'National Bank','missing'
        )[0]==0

        assert d45e_hits(
            t,'National OR Bank'
        )[0]==0

        refs,own,versions=d45e_refs(c,e,'a')

        assert own[('hash',1)]=={'c1'}

        assert (
            not own[('hash',2)]
            and refs[('hash',2)]=={'c2'}
        )

        assert not refs[('hash',3)]

        assert versions['hash'][0][
            'document_id'
        ]=='d'

        try:

            d45e_phrase('!!!')

        except ValueError:

            pass

        else:

            raise AssertionError(
                'Invalid phrase accepted'
            )

    print('EVIDENCE RETRIEVAL CORE: 9/9 PASS')


def read(data,p):

    if p.get('mode')!='primary_evidence_discovery':

        return _read45d_evidence_discovery(data,p)

    import atlas_ownership as ownership

    data=Path(data)

    with closing(
        ownership.readonly(data/DBNAME)
    ) as c, closing(
        ownership.readonly(data/E42_DB)
    ) as e, closing(
        ownership.readonly(data/E44_DB)
    ) as t:

        return d45e_query(c,e,t,p)

"""

JS=r'''

/* ATLAS 4.5E PRIMARY EVIDENCE DISCOVERY */

const AG45E=(()=>{

 const KEY='atlas.rawEvidencePins.v45e';

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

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

 function pins(){

    const rows=JSON.parse(
        localStorage.getItem(KEY)||'[]'
    );

    if(!Array.isArray(rows))
        throw Error('Invalid raw evidence notebook');

    return rows;
 }

 function refreshPins(){

    for(const box of document.querySelectorAll(
        '.a45e-pins'
    )){

        renderPins(box);
    }
 }

 function savePin(n,r,definition){

    const all=pins();

    const key=JSON.stringify([

        n.id,

        r.sha256,

        r.page,

        definition.q,

        definition.other
    ]);

    if(all.some(x=>x.key===key))
        return;

    if(all.length>=200)
        throw Error(
            'Το όριο είναι 200 αποθηκευμένα τεκμήρια.'
        );

    all.push({

        key,

        world:'historical',

        kind:'raw_page_reference',

        entity_context:n.id,

        entity_label:n.label,

        sha256:r.sha256,

        page:r.page,

        body_hash:r.body_hash,

        search_definition:definition,

        snippet:r.snippet,

        versions:r.versions,

        recorded_at:new Date().toISOString(),

        claim_created:false,

        spatial_certified:false,

        historical_verification:false
    });

    localStorage.setItem(
        KEY,JSON.stringify(all)
    );

    refreshPins();
 }

 function exportPins(){

    const blob=new Blob([

        JSON.stringify({

            schema:'atlas-raw-evidence-v45e',

            world:'historical',

            exported_at:new Date().toISOString(),

            references:pins()

        },null,2)

    ],{
        type:'application/json;charset=utf-8'
    });

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download='atlas-raw-evidence.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
 }

 function renderPins(box){

    const rows=pins();

    box.replaceChildren(

        E('h4',
            'Αποθηκευμένα πρωτογενή τεκμήρια ('+
            rows.length+')'),

        E('p',

            'Τοπικές αναφορές του browser. '+
            'Δεν δημιουργούν ιστορικούς ισχυρισμούς.',

            'a40-muted'),

        B('Εξαγωγή τεκμηρίων JSON',exportPins)
    );

    for(const r of rows.slice(-10).reverse()){

        const card=E('article',null,'a45e-pin-item');

        card.append(

            E('strong',
                r.entity_label+' · σελίδα '+r.page),

            E('p',r.snippet),

            B(
                'Άνοιγμα σελίδας',

                ()=>AG44.open(r.sha256,r.page)
            ),

            B(
                'Αφαίρεση αναφοράς',

                ()=>{

                    const next=pins().filter(
                        x=>x.key!==r.key
                    );

                    localStorage.setItem(
                        KEY,JSON.stringify(next)
                    );

                    refreshPins();
                }
            )
        );

        box.append(card);
    }

    box.dataset.count=String(rows.length);
 }

 function mount(host,n){

    const box=E('details',null,'a45e');

    box.dataset.entityId=n.id;

    const q=E('input');

    q.className='a45e-query';

    q.value=n.label.slice(0,120);

    q.maxLength=120;

    q.placeholder='Όνομα ή φράση';

    q.setAttribute('aria-label','Πρώτη φράση');

    const other=E('input');

    other.className='a45e-other';

    other.maxLength=120;

    other.placeholder='Δεύτερη φράση (προαιρετική)';

    other.setAttribute(
        'aria-label','Δεύτερη φράση'
    );

    const scope=E('select');

    scope.className='a45e-scope';

    scope.append(

        new Option('Όλες οι σελίδες','all'),

        new Option(
            'Με ήδη καταχωρισμένη παραπομπή',
            'linked'
        ),

        new Option(
            'Χωρίς καταχωρισμένη παραπομπή',
            'unlinked'
        )
    );

    const output=E('div',null,'a45e-output');

    const notebook=E('section',null,'a45e-pins');

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const token=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Αναζήτηση στα πρωτογενή έγγραφα…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({

                    mode:'primary_evidence_discovery',

                    id:n.id,

                    q:q.value.trim(),

                    other:other.value.trim(),

                    scope:scope.value,

                    offset
                })
            );

            if(token!==ticket||!box.isConnected)
                return;

            output.replaceChildren(

                E('p',

                    'Η εμφάνιση μιας λέξης ή δύο φράσεων στην '+
                    'ίδια σελίδα δεν αποδεικνύει σχέση, '+
                    'ταυτότητα ή ιστορικό γεγονός.',

                    'a42-warning')
            );

            const metrics=E('div',null,'a45c-metrics');

            for(const [label,value] of [

                ['Σελίδες αποτελεσμάτων',d.summary.matches],

                ['Χωρίς καταχωρισμένη παραπομπή',
                    d.summary.unlinked],

                ['Με καταχωρισμένη παραπομπή',
                    d.summary.linked],

                ['Διαφορετικά PDF',
                    d.summary.distinct_pdf_hashes]
            ]){

                const card=E('article');

                card.append(

                    E('strong',value),

                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(

                metrics,

                E('p',

                    'Εξετάστηκαν '+d.summary.examined+

                    ' αποτελέσματα σε αρχείο '+

                    d.summary.indexed_pages+

                    ' σελίδων, από τις οποίες '+

                    d.summary.text_pages+

                    ' διαθέτουν εξαγόμενο κείμενο.')
            );

            if(d.truncated){

                output.append(E(
                    'p',
                    'Ενεργοποιήθηκε το όριο αποτελεσμάτων.',
                    'a42-warning'
                ));
            }

            for(const r of d.rows){

                const card=E(
                    'article',null,'a45e-result'
                );

                card.dataset.sha256=r.sha256;

                card.dataset.page=String(r.page);

                card.append(

                    E('h4','Φυσική σελίδα '+r.page),

                    E('p',

                        r.entity_claim_ids.length

                        ?'Υπάρχουν ήδη υποψήφιες παραπομπές '+
                         'ισχυρισμών της οντότητας σε αυτή τη σελίδα.'

                        :'Δεν υπάρχει καταχωρισμένη παραπομπή '+
                         'της επιλεγμένης οντότητας στην ίδια σελίδα.'),

                    E('blockquote',r.snippet),

                    E('small',

                        'Καταχωρισμένοι ισχυρισμοί στη σελίδα: '+

                        r.registered_claim_count),

                    E('small',

                        'SHA-256 έκδοσης: '+r.sha256)
                );

                for(const v of r.versions){

                    if(/^https?:\/\//i.test(v.url||''))
                        card.append(urlLink(v.url));
                }

                if(r.entity_claim_ids.length){

                    const ids=E('details');

                    ids.append(
                        E('summary',
                            'Υπάρχουσες παραπομπές ισχυρισμών')
                    );

                    for(const id of r.entity_claim_ids){

                        ids.append(E('small',id));
                    }

                    card.append(ids);
                }

                const open=B(

                    'Προβολή πραγματικής σελίδας',

                    ()=>AG44.open(
                        r.sha256,r.page
                    ),

                    'a45e-open'
                );

                const pin=B(

                    'Κράτησε το πρωτογενές τεκμήριο',

                    ()=>{

                        savePin(
                            n,r,d.definition
                        );

                        pin.textContent='Αποθηκεύτηκε';
                    },

                    'a45e-pin'
                );

                card.append(open,pin);

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.total;

            output.append(

                prev,

                E('span',
                    ' '+d.total+' αποτελέσματα '),

                next,

                E('p',

                    'SHA-256 αναζήτησης: '+

                    d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.total=String(d.total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(token===ticket){

                output.replaceChildren(
                    E('p',e.message)
                );
            }
        }
    }

    function invalidate(){

        ticket++;

        loaded=false;

        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(
            E('p','Εκτέλεσε νέα αναζήτηση.')
        );
    }

    for(const field of [q,other,scope]){

        field.addEventListener(
            'input',invalidate
        );

        field.addEventListener(
            'change',invalidate
        );
    }

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        q,other,scope,

        B(

            'Ανακάλυψη πρωτογενών τεκμηρίων',

            ()=>{
                offset=0;
                return run();
            },

            'a45e-run a40-primary'
        )
    );

    box.append(

        E('summary',
            'Ανακάλυψη μέσα στις πρωτογενείς πηγές'),

        E('p',

            'Αναζήτηση ακριβών φράσεων στο τοπικό '+
            'ευρετήριο PDF. Η δεύτερη φράση απαιτεί '+
            'εμφάνιση στην ίδια φυσική σελίδα.',

            'a40-muted'),

        controls,

        output,

        notebook
    );

    host.append(box);

    renderPins(notebook);

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)run();
    });
 }

 return {mount};

})();
'''

CSS=r'''

/* ATLAS 4.5E PRIMARY EVIDENCE */

.a45e{
    margin:15px 0;
    padding:16px;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:9px;
    color:#1d302d;
    overflow-wrap:anywhere;
}

.a45e summary{
    cursor:pointer;
    font-weight:600;
}

.a45e-result{
    display:grid;
    gap:9px;
    padding:16px;
    margin:12px 0;
    background:white;
    border:1px solid #d6ded5;
    border-left:3px solid #185a4c;
    border-radius:7px;
}

.a45e-result blockquote{
    margin:4px 0;
    padding:13px;
    background:#f4f4ee;
    border-left:2px solid #ab763b;
    white-space:pre-wrap;
}

.a45e-result small{
    display:block;
    color:#52645d;
}

.a45e-pins{
    margin-top:20px;
    padding:15px;
    border:1px solid #d6ded5;
    background:#f4f4ee;
    border-radius:7px;
}

.a45e-pin-item{
    margin:10px 0;
    padding:12px;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:6px;
}

.a45e button{
    max-width:100%;
    white-space:normal;
}

.a45e button:focus-visible{
    outline:2px solid #ab763b;
    outline-offset:3px;
}
'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas45d_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlas45d_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='4.5D'

    assert baseline['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas45d_permanent',path
    )

    q45d=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q45d)

    chain=q45d.load_qa()

    print('PERMANENT 4.5D QA: VERIFIED')

    return q45d,chain,baseline


def real_qa(k,data):

    p=dict(
        mode='primary_evidence_discovery',
        id=NIBID,
        q='RESTRICTED'
    )

    d=k.read(data,p)

    assert d['total']>0

    assert d['summary']['indexed_pages']==277

    assert d['summary']['linked']+d[
        'summary'
    ]['unlinked']==d['total']

    assert k.read(data,p)==d

    assert not d['truncated']

    original=k.read(data,dict(
        mode='evidence_text_search',
        q='RESTRICTED'
    ))

    assert original['total']==d['total']

    for scope in ('linked','unlinked'):

        filtered=k.read(data,{
            **p,'scope':scope
        })

        assert filtered['total']==d[
            'summary'
        ][scope]

        assert filtered['fingerprint']==d['fingerprint']

        assert all(
            bool(r['entity_claim_ids'])==(scope=='linked')
            for r in filtered['rows']
        )

    second=k.read(data,{
        **p,'other':'Bank'
    })

    assert second['total']<=d['total']

    same=k.read(data,{
        **p,'other':'RESTRICTED'
    })

    assert same['total']==d['total']

    later=k.read(data,{
        **p,'offset':'25'
    })

    assert later['fingerprint']==d['fingerprint']

    def keys(result):

        return {
            (r['sha256'],r['page'])
            for r in result['rows']
        }

    assert not keys(d)&keys(later)

    with closing(sqlite3.connect(
        (data/k.E44_DB).resolve().as_uri()+'?mode=ro',
        uri=True
    )) as t, closing(sqlite3.connect(
        (data/k.DBNAME).resolve().as_uri()+'?mode=ro',
        uri=True
    )) as c:

        for offset in range(0,d['total'],25):

            page=k.read(data,{
                **p,'offset':str(offset)
            })

            for r in page['rows']:

                body,body_hash=t.execute('''
                    SELECT body,body_hash
                    FROM pdf_page
                    WHERE sha256=? AND page=?
                ''',(
                    r['sha256'],r['page']
                )).fetchone()

                assert sha(
                    body.encode('utf-8')
                )==body_hash==r['body_hash']

                assert r['versions']

                assert not r['anchor_verified']

                for cid in r['entity_claim_ids']:

                    row=c.execute('''
                        SELECT subject,object
                        FROM claim WHERE id=?
                    ''',(cid,)).fetchone()

                    assert row is not None

                    assert NIBID in row

    entity=k.read(data,{
        **p,'q':'NIBID'
    })

    bank=k.read(data,{
        **p,'q':'National Bank'
    })

    assert not entity['relationship_inferred']

    assert not bank['historical_verification']

    print('EXACT PRIMARY PAGE TEXT HASHES: PASS')

    print('LINKED/UNLINKED PARTITION: PASS')

    print('SAME-PAGE DUAL PHRASE FILTER: PASS')

    print('ENTITY CLAIM PROVENANCE: PASS')

    print('REPRODUCIBILITY AND PAGINATION: PASS')

    for label,result in (
        ('RESTRICTED',d),
        ('RESTRICTED AND BANK',second),
        ('NIBID',entity),
        ('NATIONAL BANK',bank)
    ):

        print(
            'REAL EVIDENCE DISCOVERY '+label+':',

            json.dumps({
                'summary':result['summary'],
                'fingerprint':result['fingerprint']
            },ensure_ascii=False)
        )

    return d,second,entity,bank


def prepare_browser(q45d,chain):

    q45c,q45b,q45,modules,_=chain

    q44b,q44,q43,q42,q,m=modules

    q45d.prepare_browser(chain)

    previous=q.qa_namespace['run_browser']

    def run45e(c):

        previous(c)

        print('=== ATLAS 4.5E BROWSER QA ===')

        c.ev(
            "(async()=>{await AG30.open("+
            json.dumps(NIBID)+
            ");return true})()"
        )

        q.wait(
            c,
            "document.querySelector('.a45e')"
            "?.dataset.entityId==="+
            json.dumps(NIBID),
            'EXACT EVIDENCE DISCOVERY PROFILE'
        )

        q.click(c,'.a45e > summary')

        q.wait(
            c,
            "document.querySelector('.a45e')"
            "?.dataset.ready==='true'",
            'DEFAULT ENTITY EVIDENCE SEARCH'
        )

        c.ev("""
            (()=>{
                const e=document.querySelector('.a45e-query');
                e.value='RESTRICTED';
                e.dispatchEvent(new Event('input'));
                return true;
            })()
        """)

        q.click(c,'.a45e-run')

        d=q.get(dict(
            mode='primary_evidence_discovery',
            id=NIBID,
            q='RESTRICTED'
        ))

        q.wait(
            c,
            "document.querySelector('.a45e')"
            "?.dataset.fingerprint==="+
            json.dumps(d['fingerprint']),
            'REAL EVIDENCE SEARCH RESULTS'
        )

        assert c.ev(
            "document.querySelectorAll("
            "'.a45e-result').length"
        )==len(d['rows'])

        first=d['rows'][0]

        assert c.ev(
            "document.querySelector('.a45e-result')"
            ".dataset.sha256"
        )==first['sha256']

        assert c.ev(
            "Number(document.querySelector('.a45e-result')"
            ".dataset.page)"
        )==first['page']

        q.click(c,'.a45e-pin')

        q.wait(
            c,
            "document.querySelector('.a45e-pins')"
            "?.dataset.count==='1'",
            'RAW EVIDENCE PIN'
        )

        pins=c.ev(
            "JSON.parse(localStorage.getItem("
            "'atlas.rawEvidencePins.v45e'))"
        )

        assert len(pins)==1

        assert pins[0]['sha256']==first['sha256']

        assert pins[0]['page']==first['page']

        assert pins[0]['body_hash']==first['body_hash']

        assert pins[0]['entity_context']==NIBID

        assert not pins[0]['claim_created']

        assert not pins[0]['spatial_certified']

        q.click(c,'.a45e-pin')

        assert c.ev(
            "JSON.parse(localStorage.getItem("
            "'atlas.rawEvidencePins.v45e')).length"
        )==1

        print('RAW EVIDENCE PIN DEDUPLICATION: PASS')

        q.click(c,'.a45e-open')

        q.wait(
            c,
            "document.querySelector('.a44-viewer')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.a44-viewer')"
            ".dataset.sha256==="+
            json.dumps(first['sha256']),
            'PRIMARY EVIDENCE VIEWER'
        )

        assert c.ev(
            "Number(document.querySelector('.a44-viewer')"
            ".dataset.page)"
        )==first['page']

        assert c.ev(
            "document.querySelector('.a44-viewer')"
            ".dataset.imageVerified"
        )=='true'

        q.click(c,'.a44-close')

        q.wait(
            c,
            "!document.querySelector('.a44-viewer')",
            'EVIDENCE VIEWER CLOSE'
        )

        c.ev("""
            (()=>{
                const e=document.querySelector('.a45e-other');
                e.value='Bank';
                e.dispatchEvent(new Event('input'));
                return true;
            })()
        """)

        q.click(c,'.a45e-run')

        dual=q.get(dict(
            mode='primary_evidence_discovery',
            id=NIBID,
            q='RESTRICTED',
            other='Bank'
        ))

        q.wait(
            c,
            "document.querySelector('.a45e')"
            "?.dataset.fingerprint==="+
            json.dumps(dual['fingerprint']),
            'DUAL PHRASE SEARCH'
        )

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?evidence45e=1'}
        )

        q.wait(
            c,
            "document.readyState==='complete'"
            "&&!!document.querySelector('.aw31-home-search')",
            'WORKSPACE RELOAD'
        )

        assert c.ev(
            "JSON.parse(localStorage.getItem("
            "'atlas.rawEvidencePins.v45e'))"
        )==pins

        print('RAW EVIDENCE PERSISTENCE: PASS')

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('ATLAS 4.5E BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run45e


def regression_tests(q):

    tests=dict(q.TESTS)

    tests.update(

        ontology=dict(
            mode='ontology_projection',id=NIBID
        ),

        evidence_stats=dict(
            mode='evidence_stats'
        ),

        evidence_index=dict(
            mode='evidence_index',id=NIBID
        ),

        evidence_text_stats=dict(
            mode='evidence_text_stats'
        ),

        evidence_search=dict(
            mode='evidence_text_search',q='RESTRICTED'
        ),

        discovery=dict(
            mode='discovery',id=NIBID
        ),

        discovery_compare=dict(
            mode='discovery',id=NIBID,a='1964',b='1974'
        ),

        temporal_discovery=dict(
            mode='temporal_discovery',id=NIBID
        ),

        temporal_1964=dict(
            mode='temporal_discovery',id=NIBID,when='1964'
        ),

        temporal_1974=dict(
            mode='temporal_discovery',id=NIBID,when='1974'
        ),

        economic_discovery=dict(
            mode='economic_discovery',id=NIBID
        ),

        economic_1964=dict(
            mode='economic_discovery',id=NIBID,when='1964'
        ),

        economic_peer=dict(
            mode='economic_discovery',id=PEER
        ),

        statistical_radius2=dict(
            mode='statistical_discovery',id=NIBID,radius='2'
        ),

        statistical_radius1=dict(
            mode='statistical_discovery',id=NIBID,radius='1'
        ),

        statistical_1964=dict(
            mode='statistical_discovery',
            id=NIBID,radius='2',when='1964'
        ),

        statistical_peer=dict(
            mode='statistical_discovery',id=PEER,radius='2'
        )
    )

    return tests


def verify_only():

    import atlas_knowledge as k

    q45d,chain,baseline=load_qa()

    q45c,q45b,q45,modules,_=chain

    q44b,q44,q43,q42,q,m=modules

    manifest=json.loads(
        (ROOT/'qa'/'atlas45e_manifest.json')
        .read_text(encoding='utf-8')
    )

    for name,digest in manifest[
        'source_hashes'
    ].items():

        assert sha((ROOT/name).read_bytes())==digest

    for name,digest in manifest[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest

    k.d45e_test()

    d,second,entity,bank=real_qa(k,ROOT/'data')

    assert q.get(dict(
        mode='primary_evidence_discovery',
        id=NIBID,q='RESTRICTED'
    ))==d

    prepare_browser(q45d,chain)

    q.browser_qa()

    print('STANDALONE ATLAS 4.5E QA: PASS')


def main():

    print('=== ATLAS 4.5E PRIMARY EVIDENCE DISCOVERY ===')

    q45d,chain,baseline=load_qa()

    q45c,q45b,q45,modules,_=chain

    q44b,q44,q43,q42,q,m=modules

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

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

    def protected():

        for name,digest in baseline[
            'database_hashes'
        ].items():

            assert q43.file_sha(
                data/name
            )==digest,name

    protected()

    tests=regression_tests(q)

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    for key in (
        'statistical_radius2',
        'statistical_radius1',
        'statistical_1964',
        'statistical_peer'
    ):

        assert before[key]==baseline[key]

    assert before['statistical_radius2'][
        'metrics'
    ]['nodes']==162

    assert before['evidence_text_stats'][
        'page_count'
    ]==277

    print('CERTIFIED 4.5D BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlas45e_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlas45e_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.d45e_test()

    d,second,entity,bank=real_qa(k,data)

    js=originals['web/app.js'].decode('utf-8-sig')

    js=q43.once(
        js,
        'const AG40=(()=>{',
        JS+'\nconst AG40=(()=>{'
    )

    js=q43.once(
        js,
        'AG45D.mount(panel,n);',
        'AG45D.mount(panel,n);\n'
        '    AG45E.mount(panel,n);'
    )

    html=q43.once(
        originals['web/index.html'].decode('utf-8-sig'),
        'Research workstation / Statistical Discovery 4.5D',
        'Research workstation / Primary Evidence Discovery 4.5E'
    )

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={
        'atlas_knowledge.py':knowledge.encode('utf-8'),
        'web/app.js':js.encode('utf-8'),
        'web/index.html':html.encode('utf-8'),
        'web/style.css':css.encode('utf-8')
    }

    backup=ROOT/'graph-v2-backups'/datetime.now().strftime(
        '%Y%m%d-%H%M%S-%f'
    )

    backup.mkdir(parents=True,exist_ok=False)

    for name,blob in originals.items():

        path=backup/name

        path.parent.mkdir(parents=True,exist_ok=True)

        path.write_bytes(blob)

        assert path.read_bytes()==blob

    print('VERIFIED SOURCE BACKUP:',backup)

    candidate=backup/'candidate45e.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlas45e_standalone.py'

    manifest_path=ROOT/'qa'/'atlas45e_manifest.json'

    assert not permanent.exists()
    assert not manifest_path.exists()

    written=[]
    qa_written=[]

    stopped=False
    process=None

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        protected()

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
            check=True,
            timeout=30
        )

        stopped=True

        q.wait_port_free()

        for name,blob in new.items():

            q.atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print('WRITE PASS:',name,len(blob),sha(blob))

        process=q.start_server(server['ExecutablePath'])

        q.ready(process)

        for name,route in routes.items():

            assert q.fetch(route)==new[name]

        for p,result in (

            (dict(
                mode='primary_evidence_discovery',
                id=NIBID,q='RESTRICTED'
            ),d),

            (dict(
                mode='primary_evidence_discovery',
                id=NIBID,q='RESTRICTED',other='Bank'
            ),second),

            (dict(
                mode='primary_evidence_discovery',
                id=NIBID,q='NIBID'
            ),entity),

            (dict(
                mode='primary_evidence_discovery',
                id=NIBID,q='National Bank'
            ),bank)
        ):

            assert q.get(p)==result

        print('LIVE/OFFLINE EVIDENCE DISCOVERY: PASS')

        regression()

        prepare_browser(q45d,chain)

        q.browser_qa()

        regression()

        protected()

        for name,blob in new.items():

            assert (ROOT/name).read_bytes()==blob

        assert (
            ROOT/'atlas.py'
        ).read_bytes()==originals['atlas.py']

        q.atomic_write(
            permanent,
            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='4.5E',

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            evidence_restricted=d,

            evidence_dual=second,

            evidence_nibid=entity,

            evidence_national_bank=bank,

            raw_evidence_pins=True,

            pin_storage='browser_local_storage',

            historical_verification=False,

            inferred_relationships=False,

            certified_spatial_anchors=0,

            ux_contract='ATLAS_UI_UX_UNIFIED_DESIGN_TB150',

            ux_contract_full_implementation=False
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

        print('PERMANENT 4.5E QA:',permanent)

        print('PERMANENT EVIDENCE DISCOVERY MANIFEST: PASS')

    except BaseException:

        protected()

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(
                'Rollback refused: concurrent source change'
            )

        if process is not None and process.poll() is None:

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
                tests['statistical_radius2']
            )==before['statistical_radius2']

            assert q.get(
                tests['integrated']
            )==before['integrated']

            print('CERTIFIED ATLAS 4.5D RESTORED: PASS')

        raise

    print('ATLAS 4.5E: CERTIFIED')

    print(
        'REAL NIBID SOURCE DISCOVERY:',
        json.dumps(entity['summary'])
    )

    print(
        'REAL NATIONAL BANK SOURCE DISCOVERY:',
        json.dumps(bank['summary'])
    )

    print('PRIMARY DOCUMENT DISCOVERY: ENABLED')
    print('DUAL PHRASE PAGE SEARCH: ENABLED')
    print('BM25 RETRIEVAL: ENABLED')
    print('UNLINKED EVIDENCE DISCOVERY: ENABLED')
    print('VERSION-BOUND TEXT HASHES: ENABLED')
    print('RAW EVIDENCE PINS: ENABLED')
    print('RAW EVIDENCE EXPORT: ENABLED')
    print('AUTOMATIC CLAIM CREATION: DISABLED')
    print('AUTOMATIC RELATIONSHIP INFERENCE: DISABLED')
    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')
    print('CERTIFIED SPATIAL ANCHORS: 0')
    print('PROTECTED DATABASE WRITES: 0')
    print('TB150 RAW EVIDENCE FOUNDATION: ENABLED')
    print('FULL TB150 UX IMPLEMENTATION: PENDING')
    print('PERMANENT INDEPENDENT QA: ENABLED')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()