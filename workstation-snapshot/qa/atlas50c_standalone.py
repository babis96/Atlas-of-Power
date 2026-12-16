from pathlib import Path
from datetime import datetime
import hashlib,json,sys
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXPECTED={
    "atlas_knowledge.py":"66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"76ec402c005dfc95dcc6183bb680ccd7b7b1f4adadb327cb5757999da1f847fd",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"d578d46387d635d47114ed61967bdbdf25fbee51ad8893e839468c13d92f9fdf"
}

JS=r'''

/* ATLAS 5.0C COUNTEREVIDENCE ENGINE */

function h52Classify(h,scans){

    const legs=[
        h.example.left,h.example.right
    ];

    const seen=new Map();

    const signature=r=>JSON.stringify([

        r.subject,r.object,r.predicate,
        r.polarity,r.date,r.end_date,
        r.decision,r.url,r.locator
    ]);

    for(const scan of scans){

        if(

            scan.rows.length!==
                Math.min(scan.total,scan.limit)

            ||new Set(
                scan.rows.map(r=>r.id)
            ).size!==scan.rows.length

        )throw Error('Incomplete bounded scan');

        for(const r of scan.rows){

            if(
                r.subject!==scan.id
                &&r.object!==scan.id
            )throw Error('Wrong entity scope');

            if(

                seen.has(r.id)

                &&signature(seen.get(r.id))
                    !==signature(r)

            )throw Error('Conflicting snapshot');

            seen.set(r.id,r);
        }
    }

    const hits=[];

    for(const r of seen.values()){

        const matched=legs.filter(l=>

            r.subject===l.subject

            &&r.object===l.object

            &&r.predicate===l.predicate

            &&r.polarity===-1
        );

        const direct=(

            r.subject===h.seed.id

            &&r.object===h.target.id

        )||(

            r.object===h.seed.id

            &&r.subject===h.target.id
        );

        if(matched.length||direct){

            hits.push({

                record:r,

                kind:matched.length
                    ?'opposite_polarity_candidate'
                    :'direct_context',

                matched_leg_ids:matched.map(
                    l=>l.id
                ),

                verdict:null
            });
        }
    }

    return hits.sort((a,b)=>

        a.record.id<b.record.id?-1:

        a.record.id>b.record.id?1:0
    );
}

const h52Cache=new Map();

function h52Panel(host,h,parent,s){

    const key=parent.fingerprint+':'+h.id;

    const box=E('details',null,'h52-panel');

    box.append(

        E('summary',
            'Αντίθετα τεκμήρια και εναλλακτικές εξηγήσεις'),

        E('p',

            'Εξέτασε την υπόθεση αναζητώντας '+

            'και στοιχεία που ενδέχεται να την αντικρούουν.'),

        E('small',

            'Η συνύπαρξη λέξεων ή η αντίθετη πολικότητα '+

            'δεν αποδεικνύουν αυτομάτως αντίφαση.')
    );

    host.append(box);

    if(!h52Cache.has(key)){

        if(h52Cache.size>=20){

            h52Cache.delete(
                h52Cache.keys().next().value
            );
        }

        h52Cache.set(key,{

            q:h.seed.label.slice(0,120),

            other:h.target.label.slice(0,120),

            rival:'',

            result:null,

            reviews:{}
        });
    }

    const model=h52Cache.get(key);

    const controls=E('div',null,'h52-controls');

    function field(label,cls,value){

        const wrap=E('label');

        const input=E('input');

        input.className=cls;

        input.maxLength=120;

        input.value=value;

        input.setAttribute('aria-label',label);

        wrap.append(E('span',label),input);

        controls.append(wrap);

        return input;
    }

    const phrase=field(

        'Κύρια φράση',

        'h52-phrase',

        model.q
    );

    const other=field(

        'Σχετιζόμενη οντότητα ή φράση',

        'h52-other',

        model.other
    );

    const rival=field(

        'Όρος εναλλακτικής αναζήτησης (προαιρετικός)',

        'h52-rival',

        model.rival
    );

    const message=E('p',null,'h52-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h52-output');

    let serial=0;

    function clear(){

        serial++;

        Object.assign(model,{

            q:phrase.value,

            other:other.value,

            rival:rival.value,

            result:null,

            reviews:{}
        });

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';
    }

    for(const input of [phrase,other,rival])

        input.addEventListener('input',clear);

    function active(){

        return dialog.open

            &&box.isConnected

            &&h51Scope(S.get())===h51Scope(s)

            &&h51Cache.get(
                h51Scope(S.get())
            )?.result?.fingerprint===parent.fingerprint;
    }

    function reviewControl(host,id){

        const select=options([

            ['unreviewed','Μη αξιολογημένο'],

            ['support_candidate','Πιθανή υποστήριξη'],

            ['counter_candidate','Πιθανό αντίθετο τεκμήριο'],

            ['context','Συναφές πλαίσιο'],

            ['irrelevant','Μη συναφές'],

            ['uncertain','Αβέβαιο']

        ],'Χειροκίνητη αξιολόγηση ευρήματος');

        select.className='h52-review';

        select.value=

            model.reviews[id]?.classification

            ||'unreviewed';

        const note=E('textarea');

        note.maxLength=2000;

        note.placeholder='Αιτιολόγηση αξιολόγησης';

        note.setAttribute(

            'aria-label','Αιτιολόγηση αξιολόγησης'
        );

        note.value=model.reviews[id]?.note||'';

        const save=B(

            'Καταγραφή αξιολόγησης',

            ()=>{

                if(!active()||!model.result)

                    throw Error('Το εύρος άλλαξε.');

                if(!note.value.trim())

                    throw Error('Προσθέστε αιτιολόγηση.');

                model.reviews[id]={

                    classification:select.value,

                    note:note.value.trim(),

                    reviewed_at:new Date().toISOString(),

                    historical_verification:false
                };

                host.dataset.reviewed='true';

                message.textContent=

                    'Καταγράφηκε αξιολόγηση ερευνητή.';
            },

            'h52-save-review'
        );

        host.append(select,note,save);
    }

    function show(result){

        output.replaceChildren();

        box.dataset.fingerprint=result.fingerprint;

        box.dataset.ready='true';

        box.dataset.structured=String(
            result.structured.length
        );

        const count=result.structured.filter(

            x=>x.kind==='opposite_polarity_candidate'

        ).length;

        output.append(

            E('h4','Έλεγχος αρχικών καταχωρίσεων'),

            E('p',

                'Υποψήφιες καταχωρίσεις αντίθετης '+

                'πολικότητας: '+count)
        );

        for(const scan of result.scans){

            const p=E(

                'p',

                scan.id+' · '+scan.rows.length+

                ' / '+scan.total+

                ' καταχωρίσεις εξετάστηκαν.'
            );

            p.dataset.entityId=scan.id;

            p.dataset.examined=String(scan.rows.length);

            p.dataset.total=String(scan.total);

            p.className='h52-coverage';

            output.append(p);

            if(scan.rows.length<scan.total){

                output.append(E(

                    'strong',

                    'Μερική κάλυψη. Δεν επιτρέπεται '+

                    'συμπέρασμα ιστορικής απουσίας.'
                ));
            }
        }

        for(const hit of result.structured){

            const r=hit.record;

            const card=E('article',null,'h52-record');

            card.dataset.claimId=r.id;

            card.dataset.kind=hit.kind;

            card.append(

                E('strong',

                    hit.kind==='opposite_polarity_candidate'

                    ?'Πιθανή αντίθετη καταχώριση'

                    :'Άμεσο συναφές πλαίσιο'),

                E('p',claimText(r)),

                E('p',

                    r.predicate+' · '+

                    (r.date||'Άγνωστη ημερομηνία')),

                E('p',

                    'Αξιολόγηση καταχώρισης: '+r.decision),

                E('small',

                    r.locator||'Άγνωστος locator'),

                E('small','Claim ID: '+r.id)
            );

            if(r.url)

                card.append(urlLink(r.url));

            if(r.pk!=null)

                card.append(B(

                    'Αρχική καταχώριση',

                    ()=>detail(r.pk)
                ));

            for(const p of r.pages||[])

                card.append(pageButton(p));

            reviewControl(card,'claim:'+r.id);

            output.append(card);
        }

        for(const branch of result.searches){

            const group=E(

                'section',null,'h52-branch'
            );

            group.dataset.branch=branch.kind;

            group.dataset.total=String(

                branch.response.total
            );

            group.dataset.fingerprint=

                branch.response.fingerprint;

            group.append(

                E('h4',

                    branch.kind==='context'

                    ?'Σχετικά πρωτογενή τεκμήρια'

                    :'Ανεξάρτητη εναλλακτική αναζήτηση'),

                E('p',

                    branch.response.definition.q+

                    ' / '+

                    branch.response.definition.other),

                E('p',

                    branch.response.rows.length+

                    ' εμφανιζόμενες από '+

                    branch.response.total+' σελίδες')
            );

            for(const r of branch.response.rows){

                const card=E(

                    'article',null,'h52-page'
                );

                card.dataset.sha256=r.sha256;

                card.dataset.page=String(r.page);

                card.dataset.bodyHash=r.body_hash;

                const button=B(

                    'Επιθεώρηση πρωτογενούς σελίδας '+

                    r.page,

                    ()=>{

                        if(!active())

                            throw Error('Το εύρος άλλαξε.');

                        S.raw({

                            ...r,

                            definition:

                                branch.response.definition,

                            entityLabel:h.seed.label
                        });

                        return render();
                    },

                    'h52-source'
                );

                card.append(

                    E('p',r.snippet),

                    E('small',

                        'Ανεξέταστη συνύπαρξη φράσεων'),

                    E('small',

                        r.sha256+' / '+r.page),

                    button
                );

                reviewControl(

                    card,

                    JSON.stringify([

                        branch.kind,

                        r.sha256,

                        r.page,

                        r.body_hash
                    ])
                );

                group.append(card);
            }

            output.append(group);
        }

        output.append(

            E('small',

                'Οι αναζητήσεις PDF δεν έχουν '+

                'ιστορικό χρονικό φίλτρο. '+

                'Η απουσία αποτελέσματος δεν είναι διάψευση.'),

            E('small',

                'Δεν έχει επιβεβαιωθεί η ανεξαρτησία '+

                'των πηγών ή η χρονική και σημασιολογική '+

                'ισοδυναμία των καταχωρίσεων.'),

            E('small',

                'SHA-256: '+result.fingerprint),

            B(

                'Εξαγωγή φακέλου αξιολόγησης',

                async()=>{

                    if(!active())

                        throw Error('Το εύρος άλλαξε.');

                    const payload={

                        analysis:result,

                        researcher_reviews:

                            clone(model.reviews),

                        historical_verification:false
                    };

                    h50Download({

                        ...payload,

                        fingerprint:await h50Hash(payload)
                    });
                },

                'h52-export'
            )
        );

        message.textContent='Ο έλεγχος ολοκληρώθηκε.';
    }

    async function run(){

        clear();

        const token=++serial;

        const live=()=>

            active()&&token===serial;

        const q=phrase.value.trim();

        const second=other.value.trim();

        const alternative=rival.value.trim();

        const valid=v=>

            v.length<=120&&/[\p{L}\p{N}]/u.test(v);

        try{

            if(

                !valid(q)||!valid(second)

                ||(alternative&&!valid(alternative))

            )throw Error('Μη έγκυρες φράσεις.');

            const scans=[];

            for(const id of [

                h.seed.id,

                h.target.id

            ]){

                const limit=200;

                const rows=[];

                let total=null;

                for(let offset=0;offset<limit;offset+=25){

                    message.textContent=

                        'Εξέταση καταχωρίσεων · '+offset;

                    const page=await req({

                        mode:'ux02_context',

                        id,

                        year:'',

                        category:'',

                        offset
                    });

                    if(!live())return;

                    if(total===null)

                        total=page.total;

                    if(

                        page.node.id!==id

                        ||page.total!==total

                    )throw Error('Το εύρος μεταβλήθηκε.');

                    rows.push(...page.rows);

                    if(rows.length>=total)break;
                }

                scans.push({

                    id,total,limit,rows
                });
            }

            const structured=h52Classify(h,scans);

            const searches=[];

            for(const [kind,term] of [

                ['context',second],

                ['alternative',alternative]

            ]){

                if(!term)continue;

                const response=await req({

                    mode:'primary_evidence_discovery',

                    id:h.seed.id,

                    q,

                    other:term,

                    scope:'all',

                    offset:0
                });

                if(!live())return;

                if(

                    response.definition.id!==h.seed.id

                    ||response.definition.q!==q

                    ||response.definition.other!==term

                )throw Error('Search scope mismatch');

                searches.push({kind,response});
            }

            const payload={

                method:'5.0C',

                parent_fingerprint:parent.fingerprint,

                hypothesis:h,

                scans,

                structured,

                searches,

                historical_verification:false,

                automatic_verdict:false,

                source_independence_verified:false,

                transactional_snapshot:false,

                limits:{

                    records_per_entity:200,

                    pages_per_search:25
                }
            };

            const result={

                ...payload,

                fingerprint:await h50Hash(payload)
            };

            if(!live())return;

            model.result=result;

            show(result);

        }catch(e){

            if(live()){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        controls,

        B(

            'Αναζήτηση αντίθετων τεκμηρίων',

            run,

            'h52-run'
        ),

        message,

        output
    );

    if(model.result)show(model.result);
}

'''

CSS=r'''

/* ATLAS 5.0C */

.h52-panel{
    margin:16px 0;
    padding:14px;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-left:4px solid #ab763b;
    border-radius:6px;
    overflow-wrap:anywhere;
}

.h52-panel>summary{
    font:19px Georgia,serif;
    cursor:pointer;
    color:#185a4c;
    padding:8px 0;
}

.h52-controls{
    display:flex;
    flex-wrap:wrap;
    gap:10px;
    margin:12px 0;
}

.h52-controls label{
    flex:1 1 200px;
    min-width:0;
}

.h52-controls span{
    display:block;
    font-size:13px;
    margin:5px 0;
}

.h52-controls input,
.h52-panel textarea{
    box-sizing:border-box;
    width:100%;
    max-width:100%;
}

.h52-panel textarea{
    display:block;
    min-height:80px;
    margin:8px 0;
}

.h52-record,.h52-page{
    background:#f4f4ee;
    border:1px solid #d6ded5;
    padding:12px;
    margin:10px 0;
    border-radius:5px;
}

.h52-record[data-kind=opposite_polarity_candidate]{
    border-left:4px solid #ab763b;
}

.h52-panel [data-reviewed=true]{
    border-right:4px solid #185a4c;
}

.h52-panel small{
    display:block;
    margin:8px 0;
}

.h52-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

TEST=r"""

const assert=require('node:assert/strict');

const h={

    seed:{id:'a'},

    target:{id:'c'},

    example:{

        left:{
            id:'L',
            subject:'a',
            object:'b',
            predicate:'p'
        },

        right:{
            id:'R',
            subject:'b',
            object:'c',
            predicate:'q'
        }
    }
};

const a={

    id:'n',

    subject:'a',

    object:'b',

    predicate:'p',

    polarity:-1,

    date:'1964'
};

const direct={

    id:'d',

    subject:'a',

    object:'c',

    predicate:'x',

    polarity:1
};

const wrong={

    ...a,

    id:'w',

    subject:'b',

    object:'a'
};

const scans=[

    {

        id:'a',

        total:3,

        limit:200,

        rows:[a,direct,wrong]
    },

    {

        id:'c',

        total:1,

        limit:200,

        rows:[direct]
    }
];

const r=h52Classify(h,scans);

assert.equal(r.length,2);

assert.equal(r[0].kind,'direct_context');

assert.equal(r[1].kind,'opposite_polarity_candidate');

assert.deepEqual(r[1].matched_leg_ids,['L']);

assert.equal(r[1].verdict,null);

assert.throws(()=>h52Classify(

    h,[{...scans[0],total:4}]
));

assert.throws(()=>h52Classify(

    h,[{...scans[0],rows:[a,a,wrong]}]
));

assert.throws(()=>h52Classify(

    h,[{

        ...scans[0],

        rows:[a,direct,{

            ...wrong,subject:'x',object:'y'
        }]
    }]
));

assert.throws(()=>h52Classify(

    h,[scans[0],{

        ...scans[1],

        rows:[{...direct,polarity:-1}]
    }]
));

console.log('COUNTEREVIDENCE CORE: 9/9 PASS');

"""

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas50b_standalone.py'

    baseline=json.loads(

        (ROOT/'qa'/'atlas50b_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    assert baseline['version']=='5.0B'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(

        'atlas50b_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q50a,chain,b50a=old.load_qa()

    print('PERMANENT 5.0B QA: VERIFIED')

    return old,q50a,chain,baseline


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,JS+'\n'+anchor,1
    )

    a1=section.index('function h51Panel(host,d,s){')

    b1=section.index(

        '/* ATLAS 5.0C COUNTEREVIDENCE ENGINE */',

        a1
    )

    panel=section[a1:b1]

    anchor='output.append(card);'

    assert panel.count(anchor)==1

    panel=panel.replace(

        anchor,

        'h52Panel(card,h,result,s);\n'+anchor,

        1
    )

    section=section[:a1]+panel+section[b1:]

    return source[:a]+section+source[b:]


def prepare_browser(old,q50a,chain):

    inner=chain[3]

    q=inner[4]

    old.prepare_browser(q50a,chain)

    previous=q.qa_namespace['run_browser']

    def run50c(c):

        previous(c)

        print('=== ATLAS 5.0C BROWSER QA ===')

        c.ev(

            "(async()=>{await AGUX.open({id:"+

            json.dumps(NIBID)+

            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().entity==="+json.dumps(NIBID),

            'COUNTEREVIDENCE ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h51-panel')",

            'COUNTEREVIDENCE DESK'
        )

        c.ev("""

            (()=>{

                const box=document.querySelector('.h51-panel');

                box.open=true;

                const review=box.querySelector('.h51-review');

                review.value='';

                review.dispatchEvent(new Event('change'));

                return true;

            })()

        """)

        q.click(c,'.h51-run')

        q.wait(

            c,

            "document.querySelector('.h51-panel')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h52-panel')",

            'REAL COUNTEREVIDENCE HYPOTHESIS',

            timeout=120
        )

        state=c.ev('AGUX.state()')

        c.ev("""

            (()=>{

                const card=document.querySelector(

                    '.h51-candidate'
                );

                card.open=true;

                const box=card.querySelector('.h52-panel');

                box.open=true;

                for(const [selector,value] of [

                    ['.h52-phrase','NIBID'],

                    ['.h52-other','Bank'],

                    ['.h52-rival','loan']

                ]){

                    const input=box.querySelector(selector);

                    input.value=value;

                    input.dispatchEvent(new Event('input'));
                }

                return true;

            })()

        """)

        expected={}

        for branch,term in (

            ('context','Bank'),

            ('alternative','loan')

        ):

            expected[branch]=q.get(dict(

                mode='primary_evidence_discovery',

                id=NIBID,

                q='NIBID',

                other=term,

                scope='all',

                offset='0'
            ))

        assert expected['context']['rows']

        q.click(c,'.h52-run')

        try:

            q.wait(

                c,

                "document.querySelector('.h52-panel')"

                "?.dataset.ready==='true'",

                'REAL COUNTEREVIDENCE SEARCH',

                timeout=120
            )

        except AssertionError:

            print('COUNTEREVIDENCE STATUS:',c.ev(

                "document.querySelector('.h52-message')"

                "?.innerText"
            ))

            raise

        actual=c.ev("""

            Array.from(

                document.querySelectorAll('.h52-branch')

            ).map(group=>({

                kind:group.dataset.branch,

                total:Number(group.dataset.total),

                fingerprint:group.dataset.fingerprint,

                rows:Array.from(

                    group.querySelectorAll('.h52-page')

                ).map(x=>({

                    sha256:x.dataset.sha256,

                    page:Number(x.dataset.page),

                    body_hash:x.dataset.bodyHash

                }))

            }))

        """)

        assert len(actual)==2

        for branch in actual:

            value=expected[branch['kind']]

            assert branch['total']==value['total']

            assert branch['fingerprint']==value['fingerprint']

            assert branch['rows']==[

                {k:r[k] for k in (

                    'sha256','page','body_hash'

                )}

                for r in value['rows']
            ]

        coverage=c.ev("""

            Array.from(

                document.querySelectorAll('.h52-coverage')

            ).map(x=>({

                id:x.dataset.entityId,

                examined:Number(x.dataset.examined),

                total:Number(x.dataset.total)

            }))

        """)

        assert len(coverage)==2

        for scan in coverage:

            d=q.get(dict(

                mode='ux02_context',

                id=scan['id'],

                year='',

                category='',

                offset='0'
            ))

            assert scan['total']==d['total']

            assert scan['examined']==min(

                200,d['total']
            )

        assert c.ev('AGUX.state()')==state

        print('EXACT PRIMARY EVIDENCE RETRIEVAL: PASS')

        print('SEPARATE ALTERNATIVE SEARCH: PASS')

        print('BOUNDED SCAN COVERAGE: PASS')

        c.ev("""

            (()=>{

                const page=document.querySelector(

                    '.h52-branch[data-branch=context] .h52-page'
                );

                page.querySelector('.h52-review').value=

                    'counter_candidate';

                page.querySelector('textarea').value=

                    'QA researcher classification, not a verdict.';

                return true;
            })()

        """)

        q.click(

            c,

            '.h52-branch[data-branch=context] .h52-save-review'
        )

        q.wait(

            c,

            "!!document.querySelector("

            "'.h52-page[data-reviewed=true]')",

            'MANUAL EVIDENCE REVIEW'
        )

        raw=actual[0]['rows'][0]

        q.click(

            c,

            '.h52-branch[data-branch=context] .h52-source'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().raw?.sha256==="

            +json.dumps(raw['sha256'])+

            "&&AGUX.state().raw?.page==="

            +str(raw['page']),

            'COUNTEREVIDENCE TO EXACT INSPECTOR'
        )

        saved=c.ev('AGUX.state()')

        assert saved['selected'] is None

        assert saved['raw']['body_hash']==raw['body_hash']

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print('EXACT RAW EVIDENCE IDENTITY: PASS')

        print('AUTOMATIC VERDICT DISABLED: PASS')

        print('REAL CONTEXT MATCHES:',

              expected['context']['total'])

        print('REAL ALTERNATIVE MATCHES:',

              expected['alternative']['total'])

        q.click(c,'.ux01-close')

        print('ATLAS 5.0C BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run50c


def verify_only():

    old,q50a,chain,baseline=load_qa()

    q05=chain[2]

    q43,q=chain[3][3:5]

    manifest=json.loads(

        (ROOT/'qa'/'atlas50c_manifest.json')

        .read_text(encoding='utf-8-sig')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,q50a,chain)

    q.browser_qa()

    print('STANDALONE 5.0C QA: PASS')


def main():

    print('=== ATLAS 5.0C COUNTEREVIDENCE ENGINE ===')

    old,q50a,chain,baseline=load_qa()

    q05=chain[2]

    inner=chain[3]

    q43,q=inner[3:5]

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    q05.protected(q43,baseline)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    tests=q05.regression_tests(

        inner[2],inner[5],inner[6]
    )

    before={

        name:q.get(p)

        for name,p in tests.items()
    }

    print('CERTIFIED 5.0B BASELINE: PASS')

    new={

        'web/app.js':patch_js(

            originals['web/app.js'].decode('utf-8-sig')

        ).encode('utf-8'),

        'web/style.css':(

            originals['web/style.css'].decode('utf-8-sig')

            +CSS

        ).encode('utf-8')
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

    print('VERIFIED BACKUP:',backup)

    node=shutil.which('node')

    assert node

    path=backup/'candidate50c.js'

    path.write_bytes(new['web/app.js'])

    subprocess.run(

        [node,'--check',str(path)],check=True
    )

    path.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    path=backup/'test50c.js'

    path.write_text(

        JS[:JS.index('const h52Cache')]+TEST,

        encoding='utf-8'
    )

    subprocess.run(

        [node,str(path)],check=True
    )

    permanent=ROOT/'qa'/'atlas50c_standalone.py'

    manifest_path=ROOT/'qa'/'atlas50c_manifest.json'

    assert not permanent.exists()

    assert not manifest_path.exists()

    written=[]

    qa_written=[]

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        q05.protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        for name,blob in new.items():

            q.atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print('WRITE PASS:',name,len(blob),sha(blob))

        for name,route in routes.items():

            assert q.fetch(route)==new.get(

                name,originals[name]
            )

        assert q.server_identity()==server

        print('STATIC LIVE UPDATE: PASS')

        regression()

        prepare_browser(old,q50a,chain)

        q.browser_qa()

        regression()

        q05.protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==new.get(

                name,blob
            )

        q.atomic_write(

            permanent,

            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='5.0C',

            previous_version='5.0B',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            opposite_polarity_candidate_search=True,

            direct_context_search=True,

            separate_alternative_phrase_search=True,

            bounded_coverage_disclosure=True,

            manual_evidence_review=True,

            exact_raw_evidence_navigation=True,

            review_export_implemented=True,

            persistent_review_history=False,

            exhaustive_counterevidence_search=False,

            independently_reviewed_historical_cases=False,

            source_independence_verified=False,

            semantic_contradiction_verified=False,

            transactional_snapshot=False,

            automatic_verdict=False,

            historical_verification=False,

            automatic_claim_creation=False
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

        print('PERMANENT 5.0C QA:',permanent)

        print('COUNTEREVIDENCE MANIFEST: PASS')

    except BaseException:

        q05.protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(

                'Concurrent modification'
            )

        for name in reversed(written):

            q.atomic_write(

                ROOT/name,originals[name]
            )

        for path in qa_written:

            path.unlink()

        for name,route in routes.items():

            assert q.fetch(route)==originals[name]

        print('CERTIFIED 5.0B RESTORED: PASS')

        raise

    print('ATLAS 5.0C: CERTIFIED')

    print('OPPOSITE POLARITY SEARCH: ENABLED')
    print('DIRECT CONTEXT SEARCH: ENABLED')
    print('ALTERNATIVE EVIDENCE SEARCH: ENABLED')
    print('MANUAL EVIDENCE REVIEW: ENABLED')
    print('EVIDENCE REVIEW EXPORT: ENABLED')
    print('BOUNDED COVERAGE DISCLOSURE: ENABLED')
    print('EXACT RAW EVIDENCE INSPECTOR: ENABLED')
    print('AUTOMATIC VERDICT: DISABLED')
    print('HISTORICAL VERIFICATION: DISABLED')
    print('PROTECTED DATABASE WRITES: 0')
    print('BACKEND CHANGES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()