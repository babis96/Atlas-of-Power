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
    "web/app.js":"815c6aa2c9a020ee926c1032c8684f0b6056f15802f2d42ae942ae11a152cf0a",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"bda611aa3a00ae47d84e235b12225c8e8cca948c0fab6e23a655bb9303f8c043"
}

JS=r'''

/* ATLAS 5.0D RESEARCH BRAIN */

async function h53Build(synthesis,preset){

    const {scope,sections,fingerprint}=synthesis;

    if(scope.world!=='historical')
        throw Error('World mismatch');

    const rows=sections.flatMap(x=>x.records);

    if(

        rows.length!==synthesis.claim_total

        ||new Set(
            rows.map(r=>r.id)
        ).size!==rows.length

    )throw Error('Invalid synthesis');

    const rules=[

        [
            'contested',

            r=>r.decision==='contested',

            3,2,

            'Επανεξέταση αμφισβητούμενων καταχωρίσεων'
        ],

        [
            'missing_locator',

            r=>!r.locator||!r.url,

            3,2,

            'Αναζήτηση ακριβούς πηγής και locator'
        ],

        [
            'missing_date',

            r=>!r.date,

            2,2,

            'Αναζήτηση χρονολόγησης'
        ],

        [
            'unreviewed',

            r=>r.decision==='unreviewed',

            2,1,

            'Αξιολόγηση καταχωρίσεων'
        ],

        [
            'not_indexed',

            r=>!r.pages?.length,

            1,2,

            'Έλεγχος πρόσβασης σε πρωτογενή σελίδα'
        ]
    ];

    const tasks=[];

    async function add(
        kind,category,records,impact,effort,title
    ){

        records=[...records].sort(

            (a,b)=>a.id<b.id?-1:a.id>b.id?1:0
        );

        const identity={

            method:'5.0D',

            scope,

            kind,

            category
        };

        const id=await h50Hash(identity);

        const input=await h50Hash({

            identity,records
        });

        tasks.push({

            ...identity,

            id,input,title,impact,effort,

            claim_ids:records.map(r=>r.id),

            records,

            priority:impact*3-effort,

            historical_verification:false
        });
    }

    for(const section of sections){

        for(const [

            kind,test,impact,effort,title

        ] of rules){

            const hits=section.records.filter(test);

            if(hits.length){

                await add(

                    kind,section.category,

                    hits,impact,effort,title
                );
            }
        }
    }

    const expected={

        bank:['ownership','finance','roles'],

        person:['biography','roles','family']
    };

    if(!scope.category){

        const present=new Set(

            rows.map(r=>r.category)
        );

        for(const category of expected[preset]||[]){

            if(!present.has(category)){

                await add(

                    'unrecorded_topic',

                    category,

                    [],1,3,

                    'Διερεύνηση μη καταγεγραμμένης θεματικής'
                );
            }
        }
    }

    tasks.sort(

        (a,b)=>b.priority-a.priority||

        (a.id<b.id?-1:a.id>b.id?1:0)
    );

    const payload={

        method:'5.0D',

        scope,preset,

        source_fingerprint:fingerprint,

        tasks,

        priority_model:

            'ordinal heuristic: 3*impact-effort; neither calibrated probability nor measured cost',

        historical_verification:false
    };

    return {

        ...payload,

        fingerprint:await h50Hash(payload)
    };
}


const H53_STATES=[

    'planned',

    'in_progress',

    'investigated',

    'deferred'
];

let h53DB=null;

function h53Open(){

    if(h53DB)return h53DB;

    h53DB=new Promise((resolve,reject)=>{

        const request=indexedDB.open(

            'atlas.research.brain.v53',1
        );

        request.onupgradeneeded=()=>{

            request.result.createObjectStore(

                'tasks',{keyPath:'key'}
            );
        };

        request.onsuccess=()=>{

            const db=request.result;

            db.onversionchange=()=>{

                db.close();

                h53DB=null;
            };

            resolve(db);
        };

        request.onerror=()=>reject(

            request.error
        );

        request.onblocked=()=>reject(

            Error('Research storage blocked')
        );
    });

    h53DB.catch(()=>{h53DB=null;});

    return h53DB;
}

async function h53Journal(task,state=null,note=''){

    if(

        task.scope.world!=='historical'

        ||!(/^[a-f0-9]{64}$/.test(task.id))

        ||!(/^[a-f0-9]{64}$/.test(task.input))

    )throw Error('Invalid task identity');

    if(state!==null){

        if(

            !H53_STATES.includes(state)

            ||typeof note!=='string'

            ||!note.trim()

            ||note.length>1000

        )throw Error('Invalid task revision');
    }

    const db=await h53Open();

    const key=JSON.stringify([

        task.scope.world,task.id,task.input
    ]);

    return new Promise((resolve,reject)=>{

        const tx=db.transaction(

            'tasks',

            state===null?'readonly':'readwrite'
        );

        const store=tx.objectStore('tasks');

        const get=store.get(key);

        let result=null;

        let problem=null;

        get.onsuccess=()=>{

            try{

                result=get.result||{

                    key,

                    world:task.scope.world,

                    task_id:task.id,

                    input:task.input,

                    events:[]
                };

                if(

                    result.key!==key

                    ||result.task_id!==task.id

                    ||result.input!==task.input

                    ||result.world!==task.scope.world

                    ||!Array.isArray(result.events)

                )throw Error('Invalid task journal');

                for(let i=0;i<result.events.length;i++){

                    const event=result.events[i];

                    if(

                        event.seq!==i+1

                        ||event.previous!==i

                        ||!H53_STATES.includes(event.state)

                    )throw Error('Invalid revision chain');
                }

                if(state!==null){

                    if(result.events.length>=100){

                        throw Error(

                            'Task revision limit reached'
                        );
                    }

                    result.events.push({

                        seq:result.events.length+1,

                        previous:result.events.length,

                        state,

                        note:note.trim(),

                        at:new Date().toISOString(),

                        historical_verification:false
                    });

                    store.put(result);
                }

            }catch(e){

                problem=e;

                tx.abort();
            }
        };

        tx.oncomplete=()=>resolve(result);

        tx.onabort=()=>reject(

            problem||tx.error||Error('Transaction aborted')
        );

        tx.onerror=()=>reject(

            tx.error||Error('Task storage failed')
        );
    });
}


function h53Panel(host,d,s){

    const scope=h50Scope(s);

    const key=JSON.stringify(scope);

    const preset=d.profile?.preset||'generic';

    const box=E('details',null,'h53-panel');

    box.append(

        E('summary','Ερευνητικές εργασίες'),

        E('p',

            'Μετατροπή των τεκμηριωτικών κενών '+

            'του ιστορικού φακέλου σε συγκεκριμένες εργασίες.'),

        E('small',

            'Βασίζεται στην τελευταία επιτυχημένη σύνθεση '+

            '5.0A. Δημιούργησε πρώτα τη σύνθεση, '+

            'εάν δεν υπάρχει ήδη.')
    );

    host.append(box);

    const message=E('p',null,'h53-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h53-output');

    let serial=0;

    let report=null;

    function clear(){

        serial++;

        report=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';
    }

    box.addEventListener(

        'atlas53-refresh',

        ()=>{

            clear();

            message.textContent=

                'Η σύνθεση επανυπολογίστηκε. '+

                'Ανανέωσε τις ερευνητικές εργασίες.';
        }
    );

    function active(){

        return dialog.open

            &&box.isConnected

            &&JSON.stringify(

                h50Scope(S.get())

            )===key

            &&report

            &&h50Cache.get(key)?.fingerprint===

                report.source_fingerprint;
    }

    const labels={

        planned:'Προς διερεύνηση',

        in_progress:'Σε εξέλιξη',

        investigated:'Εξετάστηκε',

        deferred:'Αναβλήθηκε'
    };

    async function showTask(task,token){

        const journal=await h53Journal(task);

        if(serial!==token||!active())return;

        const card=E('details',null,'h53-task');

        card.dataset.taskId=task.id;

        card.dataset.input=task.input;

        card.dataset.kind=task.kind;

        card.dataset.category=task.category;

        card.dataset.claimIds=JSON.stringify(

            task.claim_ids
        );

        card.append(

            E('summary',

                task.title+' · '+

                (cats[task.category]||task.category)),

            E('p',

                task.claim_ids.length+

                ' σχετικές καταχωρίσεις'),

            E('p',

                'Προτεραιότητα: '+task.priority+

                ' · Σημασία: '+task.impact+

                ' · Εκτιμώμενη δυσκολία: '+task.effort),

            E('small',

                'Οι βαθμοί αποτελούν κανόνες '+

                'ιεράρχησης, όχι μετρημένο κόστος '+

                'ή πιθανότητα ιστορικής αλήθειας.')
        );

        if(task.kind==='unrecorded_topic'){

            card.append(E(

                'p',

                'Δεν υπάρχουν καταχωρίσεις στην '+

                'εξετασμένη θεματική. Η ιστορική '+

                'ύπαρξη ή εφαρμοσιμότητά της παραμένει άγνωστη.'
            ));
        }

        const state=options(

            H53_STATES.map(v=>[v,labels[v]]),

            'Κατάσταση ερευνητικής εργασίας'
        );

        state.className='h53-state';

        const note=E('textarea');

        note.maxLength=1000;

        note.placeholder='Τι εξετάστηκε ή τι απομένει;';

        note.setAttribute(

            'aria-label','Σημείωση ερευνητικής εργασίας'
        );

        const history=E('div',null,'h53-history');

        function update(j){

            const latest=j.events.at(-1);

            state.value=latest?.state||'planned';

            card.dataset.state=state.value;

            card.dataset.revisions=String(j.events.length);

            history.replaceChildren(

                E('p',

                    'Κατάσταση: '+labels[state.value]+

                    ' · Αναθεωρήσεις: '+j.events.length)
            );

            for(const event of j.events.slice(-10)){

                history.append(E(

                    'p',

                    '#'+event.seq+' · '+

                    labels[event.state]+' · '+event.note
                ));
            }
        }

        update(journal);

        card.append(

            state,note,

            B(

                'Καταγραφή προόδου',

                async()=>{

                    if(!active())

                        throw Error('Το εύρος άλλαξε.');

                    const j=await h53Journal(

                        task,state.value,note.value
                    );

                    if(card.isConnected){

                        update(j);

                        note.value='';

                        message.textContent=

                            'Η πρόοδος αποθηκεύτηκε μόνιμα.';
                    }
                },

                'h53-save'
            ),

            history
        );

        const evidence=E('details');

        evidence.append(E(

            'summary',

            'Αρχικές καταχωρίσεις ('+

            task.claim_ids.length+')'
        ));

        for(const r of task.records){

            const row=E('article',null,'h53-record');

            row.append(

                E('strong',claimText(r)),

                E('p',r.predicate),

                E('small',r.id),

                E('small',

                    r.locator||'Άγνωστος locator'),

                B(

                    'Επιθεώρηση καταχώρισης',

                    async()=>{

                        if(!active())

                            throw Error('Το εύρος άλλαξε.');

                        const check=await req({

                            mode:'ux02_context',

                            id:scope.id,

                            year:scope.year,

                            category:scope.category,

                            offset:r.offset
                        });

                        if(!active())return;

                        if(!check.rows.some(

                            x=>x.id===r.id

                        ))throw Error(

                            'Η αρχική εγγραφή μεταβλήθηκε.'
                        );

                        S.restoreClaim({

                            page:'entity',

                            entity:scope.id,

                            year:scope.year,

                            facet:scope.category,

                            offset:r.offset

                        },r.id);

                        return render();
                    },

                    'h53-claim'
                )
            );

            if(r.url)row.append(urlLink(r.url));

            for(const p of r.pages||[])

                row.append(pageButton(p));

            evidence.append(row);
        }

        card.append(evidence);

        output.append(card);
    }

    async function run(){

        clear();

        const token=serial;

        const synthesis=h50Cache.get(key);

        if(!synthesis){

            message.textContent=

                'Δημιούργησε πρώτα την ιστορική σύνθεση.';

            return;
        }

        message.textContent=

            'Οργάνωση ερευνητικών κενών…';

        try{

            const result=await h53Build(

                synthesis,preset
            );

            if(

                token!==serial

                ||!box.isConnected

                ||!dialog.open

                ||JSON.stringify(h50Scope(S.get()))!==key

                ||h50Cache.get(key)?.fingerprint!==

                    synthesis.fingerprint

            )return;

            report=result;

            output.append(

                E('h4',

                    result.tasks.length+

                    ' ερευνητικές εργασίες'),

                E('p',

                    'Εργασίες που προκύπτουν από '+

                    synthesis.claim_total+

                    ' ιστορικές καταχωρίσεις.'),

                E('small',

                    'Η ίδια καταχώριση μπορεί να '+

                    'συμμετέχει σε περισσότερες εργασίες.')
            );

            for(const task of result.tasks){

                await showTask(task,token);

                if(token!==serial||!active())return;
            }

            output.append(

                E('small',

                    'Η κατάσταση «Εξετάστηκε» δεν '+

                    'πιστοποιεί τον ιστορικό ισχυρισμό.'),

                E('small',

                    'SHA-256: '+result.fingerprint),

                B(

                    'Εξαγωγή ερευνητικού προγράμματος',

                    async()=>{

                        if(!active())

                            throw Error('Το εύρος άλλαξε.');

                        const journals=[];

                        for(const task of result.tasks){

                            journals.push(

                                await h53Journal(task)
                            );
                        }

                        if(!active())return;

                        const payload={

                            research_plan:result,

                            journals,

                            historical_verification:false
                        };

                        h50Download({

                            ...payload,

                            fingerprint:

                                await h50Hash(payload)
                        });
                    },

                    'h53-export'
                )
            );

            box.dataset.fingerprint=result.fingerprint;

            box.dataset.ready='true';

            box.dataset.taskTotal=String(

                result.tasks.length
            );

            message.textContent=

                'Το ερευνητικό πρόγραμμα δημιουργήθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected){

                clear();

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        B(

            'Δημιουργία / ανανέωση ερευνητικών εργασιών',

            run,

            'h53-run'
        ),

        message,output
    );
}

'''

CSS=r'''

/* ATLAS 5.0D */

.h53-panel{
    padding:16px;
    margin:20px 0;
    border:1px solid #d6ded5;
    border-left:4px solid #185a4c;
    background:#fffefa;
    border-radius:7px;
    overflow-wrap:anywhere;
}

.h53-panel>summary{
    font:24px Georgia,serif;
    color:#185a4c;
    cursor:pointer;
    padding:10px 0;
}

.h53-task{
    padding:14px;
    margin:12px 0;
    border:1px solid #d6ded5;
    border-radius:6px;
}

.h53-task>summary{
    font:19px Georgia,serif;
    cursor:pointer;
    line-height:1.5;
}

.h53-task[data-state=in_progress]{
    border-left:4px solid #ab763b;
}

.h53-task[data-state=investigated]{
    border-left:4px solid #185a4c;
}

.h53-task textarea{
    display:block;
    box-sizing:border-box;
    width:100%;
    min-height:75px;
    margin:10px 0;
}

.h53-history,.h53-record{
    padding:12px;
    margin:8px 0;
    background:#f4f4ee;
    border-radius:5px;
}

.h53-panel small{
    display:block;
    margin:8px 0;
    line-height:1.6;
}

.h53-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

TEST=r"""

const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const a={

        id:'a',

        category:'finance',

        decision:'unreviewed',

        date:'',

        url:'',

        locator:'',

        pages:[]
    };

    const b={

        id:'b',

        category:'finance',

        decision:'contested',

        date:'1974',

        url:'x',

        locator:'p',

        pages:[{}]
    };

    const s={

        scope:{

            world:'historical',

            id:'n',

            year:'',

            category:''
        },

        sections:[{

            category:'finance',

            records:[a,b]
        }],

        claim_total:2,

        fingerprint:'demo'
    };

    const r=await h53Build(s,'bank');

    assert.equal(r.tasks.length,7);

    assert.equal(

        r.tasks.filter(

            x=>x.kind==='unrecorded_topic'

        ).length,2
    );

    assert.equal(

        r.tasks.find(

            x=>x.kind==='missing_locator'

        ).claim_ids[0],'a'
    );

    assert.deepEqual(

        r,await h53Build(s,'bank')
    );

    assert.equal(

        (await h53Build({

            ...s,

            scope:{...s.scope,category:'finance'}

        },'bank')).tasks.length,5
    );

    await assert.rejects(

        h53Build({...s,claim_total:3},'bank')
    );

    await assert.rejects(

        h53Build({

            ...s,

            scope:{...s.scope,world:'synthetic'}

        },'bank')
    );

    const c=await h53Build({

        ...s,

        sections:[{

            category:'finance',

            records:[{...a,date:'1974'},b]
        }]

    },'bank');

    assert(

        !c.tasks.some(x=>x.kind==='missing_date')
    );

    assert.equal(

        c.tasks.find(x=>x.kind==='contested').input,

        r.tasks.find(x=>x.kind==='contested').input
    );

    console.log('RESEARCH BRAIN CORE: 9/9 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

"""

def sha(b):
    return hashlib.sha256(b).hexdigest()


def once(s,a,b):

    assert s.count(a)==1,(a,s.count(a))

    return s.replace(a,b,1)


def load_qa():

    path=ROOT/'qa'/'atlas50c_standalone.py'

    baseline=json.loads(

        (ROOT/'qa'/'atlas50c_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    assert baseline['version']=='5.0C'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(

        'atlas50c_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q50b,q50a,chain,b50b=old.load_qa()

    print('PERMANENT 5.0C QA: VERIFIED')

    return old,q50b,q50a,chain,baseline


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    section=once(

        section,

        anchor,

        JS+'\n'+anchor
    )

    section=once(

        section,

        'h50Panel(box,d,s);',

        'h50Panel(box,d,s);\n    h53Panel(box,d,s);'
    )

    section=once(

        section,

        'h50Cache.set(key,result);',

        '''h50Cache.set(key,result);

        document.querySelector('.h53-panel')

            ?.dispatchEvent(new Event('atlas53-refresh'));
        '''
    )

    return source[:a]+section+source[b:]


def prepare_browser(old,q50b,q50a,chain):

    q=chain[3][4]

    old.prepare_browser(q50b,q50a,chain)

    previous=q.qa_namespace['run_browser']

    def run50d(c):

        previous(c)

        print('=== ATLAS 5.0D BROWSER QA ===')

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

            'RESEARCH BRAIN ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h53-panel')",

            'RESEARCH BRAIN WORKSPACE'
        )

        def generate():

            c.ev(

                "document.querySelector('.h50-synthesis')"

                ".open=true;true"
            )

            q.click(c,'.h50-run')

            q.wait(

                c,

                "document.querySelector('.h50-synthesis')"

                "?.dataset.ready==='true'",

                'FRESH SYNTHESIS FOR RESEARCH TASKS',

                timeout=120
            )

            c.ev(

                "document.querySelector('.h53-panel')"

                ".open=true;true"
            )

            q.click(c,'.h53-run')

            try:

                q.wait(

                    c,

                    "document.querySelector('.h53-panel')"

                    "?.dataset.ready==='true'",

                    'RESEARCH TASK GENERATION',

                    timeout=120
                )

            except AssertionError:

                print('RESEARCH BRAIN STATUS:',c.ev(

                    "document.querySelector('.h53-message')"

                    "?.innerText"
                ))

                raise

        generate()

        state=c.ev('AGUX.state()')

        p=dict(

            mode='ux02_context',

            id=NIBID,

            year=state['year'],

            category=state['facet'],

            offset='0'
        )

        initial=q.get(p)

        records=[]

        for offset in range(0,initial['total'],25):

            page=q.get(dict(p,offset=str(offset)))

            records.extend(page['rows'])

        assert len(records)==initial['total']

        rules={

            'contested':

                lambda r:r['decision']=='contested',

            'missing_locator':

                lambda r:not r.get('locator') or not r.get('url'),

            'missing_date':

                lambda r:not r.get('date'),

            'unreviewed':

                lambda r:r['decision']=='unreviewed',

            'not_indexed':

                lambda r:not r.get('pages')
        }

        expected={}

        for r in records:

            for kind,test in rules.items():

                if test(r):

                    expected.setdefault(

                        (kind,r['category']),[]

                    ).append(r['id'])

        actual=c.ev("""

            Array.from(

                document.querySelectorAll('.h53-task')

            ).map(e=>({

                id:e.dataset.taskId,

                input:e.dataset.input,

                kind:e.dataset.kind,

                category:e.dataset.category,

                claims:JSON.parse(e.dataset.claimIds)
            }))

        """)

        observed={

            (r['kind'],r['category']):sorted(r['claims'])

            for r in actual

            if r['kind']!='unrecorded_topic'
        }

        assert observed=={

            k:sorted(v) for k,v in expected.items()
        }

        assert len({r['id'] for r in actual})==len(actual)

        assert c.ev('AGUX.state()')==state

        print('EXACT REAL GAP INVENTORY: PASS')

        print('REAL SOURCE CLAIMS:',len(records))

        print('REAL RESEARCH TASKS:',len(actual))

        fingerprint=c.ev(

            "document.querySelector('.h53-panel')"

            ".dataset.fingerprint"
        )

        assert len(fingerprint)==64

        first=actual[0]

        selector=(

            '.h53-task[data-task-id="'+first['id']+'"]'
        )

        c.ev(

            "(()=>{const e=document.querySelector("+

            json.dumps(selector)+");"

            "e.open=true;"

            "e.querySelector('.h53-state').value='in_progress';"

            "e.querySelector('textarea').value="

            "'QA: initial research review';"

            "return true})()"
        )

        q.click(c,selector+' .h53-save')

        q.wait(

            c,

            "document.querySelector("+

            json.dumps(selector)+

            ")?.dataset.revisions==='1'",

            'FIRST TRANSACTIONAL TASK REVISION'
        )

        c.ev(

            "(()=>{const e=document.querySelector("+

            json.dumps(selector)+");"

            "e.querySelector('.h53-state').value='deferred';"

            "e.querySelector('textarea').value="

            "'QA: preserve first revision';"

            "return true})()"
        )

        q.click(c,selector+' .h53-save')

        q.wait(

            c,

            "document.querySelector("+

            json.dumps(selector)+

            ")?.dataset.revisions==='2'",

            'SECOND TRANSACTIONAL TASK REVISION'
        )

        assert c.ev(

            "document.querySelector("+

            json.dumps(selector)+

            ").dataset.state"

        )=='deferred'

        assert c.ev('AGUX.state()')==state

        print('RESEARCH PROGRESS REVISION CHAIN: PASS')

        q.click(c,'.ux01-close')

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?researchbrain=1'}
        )

        q.wait(

            c,

            "document.readyState==='complete'"

            "&&!!document.querySelector('.ux06-resume')"

            "&&!document.querySelector('.ux06-resume').disabled",

            'PERSISTENT RESEARCH RESUME'
        )

        q.click(c,'.ux06-resume')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h53-panel')",

            'RESEARCH BRAIN AFTER RELOAD'
        )

        assert c.ev('AGUX.state()')==state

        generate()

        assert c.ev(

            "document.querySelector('.h53-panel')"

            ".dataset.fingerprint"

        )==fingerprint

        assert c.ev(

            "document.querySelector("+

            json.dumps(selector)+

            ").dataset.revisions"

        )=='2'

        assert c.ev(

            "document.querySelector("+

            json.dumps(selector)+

            ").dataset.state"

        )=='deferred'

        history=c.ev(

            "document.querySelector("+

            json.dumps(selector)+

            ").querySelector('.h53-history').textContent"
        )

        assert 'QA: initial research review' in history

        assert 'QA: preserve first revision' in history

        print('DETERMINISTIC RESEARCH PLAN: PASS')

        print('TASK REVISION PERSISTENCE AFTER RELOAD: PASS')

        print('RESEARCH PLAN FINGERPRINT:',fingerprint)

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses if x['status']>=400

        ],c.responses

        q.click(c,'.ux01-close')

        print('ATLAS 5.0D BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run50d


def verify_only():

    old,q50b,q50a,chain,baseline=load_qa()

    q05=chain[2]

    q43,q=chain[3][3:5]

    manifest=json.loads(

        (ROOT/'qa'/'atlas50d_manifest.json')

        .read_text(encoding='utf-8-sig')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,q50b,q50a,chain)

    q.browser_qa()

    print('STANDALONE 5.0D QA: PASS')


def main():

    print('=== ATLAS 5.0D RESEARCH BRAIN ===')

    old,q50b,q50a,chain,baseline=load_qa()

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

    print('CERTIFIED 5.0C BASELINE: PASS')

    source=originals['web/app.js'].decode('utf-8-sig')

    new={

        'web/app.js':patch_js(source).encode('utf-8'),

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

    path=backup/'candidate50d.js'

    path.write_bytes(new['web/app.js'])

    subprocess.run(

        [node,'--check',str(path)],check=True
    )

    path.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    core=source[a:b]+JS[:JS.index('const H53_STATES')]

    path=backup/'test50d.js'

    path.write_text(core+'\n'+TEST,encoding='utf-8')

    subprocess.run([node,str(path)],check=True)

    permanent=ROOT/'qa'/'atlas50d_standalone.py'

    manifest_path=ROOT/'qa'/'atlas50d_manifest.json'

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

        prepare_browser(old,q50b,q50a,chain)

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

            version='5.0D',

            previous_version='5.0C',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            structured_gap_inventory=True,

            ordinal_task_priority=True,

            exact_claim_dependencies=True,

            stable_task_identity=True,

            version_scoped_task_progress=True,

            transactional_indexeddb_journal=True,

            persistent_task_revisions=True,

            research_plan_export=True,

            synthesis_change_invalidation=True,

            full_dependency_graph=False,

            calibrated_information_gain=False,

            measured_research_cost=False,

            automatic_external_research=False,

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

        print('PERMANENT 5.0D QA:',permanent)

        print('RESEARCH BRAIN MANIFEST: PASS')

    except BaseException:

        q05.protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(

                'Concurrent modification'
            )

        for name in reversed(written):

            q.atomic_write(ROOT/name,originals[name])

        for path in qa_written:

            path.unlink()

        for name,route in routes.items():

            assert q.fetch(route)==originals[name]

        print('CERTIFIED 5.0C RESTORED: PASS')

        raise

    print('ATLAS 5.0D: CERTIFIED')

    print('AUTOMATIC GAP INVENTORY: ENABLED')
    print('RESEARCH TASK PRIORITIZATION: ENABLED')
    print('EXACT CLAIM DEPENDENCIES: ENABLED')
    print('TRANSACTIONAL RESEARCH TASK JOURNAL: ENABLED')
    print('TASK VERSION ISOLATION: ENABLED')
    print('PERSISTENT TASK REVISIONS: ENABLED')
    print('REPRODUCIBLE RESEARCH PLAN: ENABLED')
    print('RESEARCH PLAN EXPORT: ENABLED')
    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')
    print('AUTOMATIC EXTERNAL RESEARCH: DISABLED')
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