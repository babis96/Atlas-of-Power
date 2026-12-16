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
    "web/app.js":"50c709718f7214c6310e7a0d47952bee0fb196d1222872bf5695110d43061d69",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"6527ca2a48d4c25d05c05222d271a46834f42b8bbe71de55a5bb228d3ae968e0"
}

JS=r'''

/* ATLAS 5.0B HYPOTHESIS ENGINE */

const H51_STATUS=[
    'common_date_in_model',
    'possible_common_date',
    'unknown_time_or_range',
    'disjoint_in_model',
    'not_examined'
];

function h51PairKey(r){

    return JSON.stringify([
        r.middle.id,r.target.id
    ]);
}

async function h51Build(first,rows){

    const d=first.definition;

    const seed=first.seed.id;

    if(

        first.total!==first.path_total

        ||rows.length!==first.total

        ||d.id!==seed

    )throw Error('Incomplete path set');

    const counts=Object.fromEntries(

        H51_STATUS.map(k=>[k,0])
    );

    const pairs={};

    const seen=new Set();

    const candidates=[];

    let examined=0,limited=0;

    for(const r of rows){

        const key=h51PairKey(r);

        if(

            seen.has(key)

            ||new Set([
                seed,r.middle.id,r.target.id
            ]).size!==3

            ||!H51_STATUS.includes(r.status)

        )throw Error('Invalid path');

        seen.add(key);

        counts[r.status]++;

        let n=0;

        for(const [k,v] of Object.entries(

            r.pair_counts
        )){

            if(

                !H51_STATUS.slice(0,4).includes(k)

                ||!Number.isInteger(v)

                ||v<1

            )throw Error('Invalid pair counts');

            n+=v;

            pairs[k]=(pairs[k]||0)+v;
        }

        if(

            n!==r.examined

            ||n>r.total_pairs

            ||r.complete!==(n===r.total_pairs)

            ||r.status!==(

                H51_STATUS.find(
                    k=>r.pair_counts[k]>0
                )||'not_examined'
            )

        )throw Error('Invalid path classification');

        examined+=n;

        if(!r.complete)limited++;

        if(!H51_STATUS.slice(0,2).includes(r.status))
            continue;

        const e=r.examples.find(
            x=>x.status===r.status
        );

        const leg=(x,a,b)=>

            x&&typeof x.id==='string'&&x.id

            &&(

                (x.subject===a&&x.object===b)

                ||(x.subject===b&&x.object===a)
            );

        if(

            !e

            ||!leg(e.left,seed,r.middle.id)

            ||!leg(e.right,r.middle.id,r.target.id)

            ||e.left.id===e.right.id

            ||!e.possible_start

            ||!e.possible_end

            ||e.possible_start>e.possible_end

        )throw Error('Invalid candidate evidence');

        if(

            r.status==='common_date_in_model'

            &&(

                !e.core_start

                ||!e.core_end

                ||e.core_start>e.core_end
            )

        )throw Error('Missing core interval');

        const id=await h50Hash({

            method:'5.0B',

            definition:d,

            middle:r.middle.id,

            target:r.target.id
        });

        candidates.push({

            id,

            status:'unreviewed_hypothesis',

            question_type:'joint_activity_search',

            temporal_status:r.status,

            seed:first.seed,

            middle:r.middle,

            target:r.target,

            example:e,

            pair_counts:r.pair_counts,

            examined:r.examined,

            total_pairs:r.total_pairs,

            complete:r.complete,

            claim_ids:[
                e.left.id,e.right.id
            ],

            rival:

                'Two independent relationships with no joint activity.',

            test:

                'Seek dated primary documents identifying the three entities, the roles, and the same specific activity.',

            falsifiers:[

                'A verified identity mismatch or corrected dates invalidate this example.',

                'Reliable records incompatible with the proposed specific joint activity challenge that proposal.'
            ],

            historical_verification:false,

            inferred_edge:false
        });
    }

    for(const k of H51_STATUS){

        if(

            counts[k]!==(first.summary[k]||0)

            ||(pairs[k]||0)!==(first.pair_counts[k]||0)

        )throw Error('Scope counts mismatch');
    }

    if(

        examined!==first.examined

        ||limited!==first.limited_paths

    )throw Error('Coverage mismatch');

    const payload={

        method:'5.0B',

        definition:d,

        source_fingerprint:first.fingerprint,

        counts,

        pair_counts:pairs,

        examined,

        limited_paths:limited,

        structural_truncated:first.structural_truncated,

        candidates,

        paths:rows,

        historical_verification:false,

        automatic_claim_creation:false,

        limitations:[

            'Only two-step paths in the bounded discovery model.',

            'Coexisting dates do not demonstrate joint activity, direct links, or causation.',

            'Examples are recorded claims, not independently verified evidence.',

            'Unknown and disjoint paths are not positive candidates; no result proves absence.',

            'Multi-request read is not a transactional snapshot.'
        ]
    };

    return {

        ...payload,

        fingerprint:await h50Hash(payload)
    };
}

const h51Cache=new Map();

function h51Scope(s){

    return JSON.stringify([

        s.world,

        s.entity,

        s.year,

        s.facet
    ]);
}

function h51Panel(host,d,s){

    const key=h51Scope(s);

    const box=E('details',null,'h51-panel');

    box.append(

        E('summary','Ερευνητικές υποθέσεις'),

        E('p',

            'Εντοπισμός ερωτημάτων προς διερεύνηση '+

            'γύρω από την οντότητα '+d.node.label+'.'),

        E('small',

            'Οι υποθέσεις δεν αποτελούν ιστορικά γεγονότα. '+

            'Δεν εισάγονται νέες σχέσεις στη βάση.')
    );

    host.append(box);

    if(

        s.world!=='historical'

        ||![
            '',
            'family',
            'ownership',
            'roles',
            'finance',
            'institutions',
            'other'
        ].includes(s.facet)

    ){

        box.append(E(

            'p',

            'Η συγκεκριμένη θεματική δεν υποστηρίζεται '+

            'από το χρονικό μοντέλο.'
        ));

        return;
    }

    if(!h51Cache.has(key)){

        if(h51Cache.size>=6){

            h51Cache.delete(

                h51Cache.keys().next().value
            );
        }

        h51Cache.set(key,{

            review:'',

            result:null
        });
    }

    const model=h51Cache.get(key);

    const review=options([

        ['','Όλες οι επιλέξιμες καταγραφές'],

        ['accepted','Μόνο αποδεκτές καταγραφές']

    ],'Ερευνητική αξιολόγηση');

    review.className='h51-review';

    review.value=model.review;

    const message=E('p',null,'h51-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h51-output');

    let serial=0;

    function clear(){

        serial++;

        model.review=review.value;

        model.result=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';
    }

    review.onchange=clear;

    function show(result){

        output.replaceChildren();

        box.dataset.fingerprint=result.fingerprint;

        box.dataset.ready='true';

        box.dataset.candidates=String(

            result.candidates.length
        );

        box.dataset.paths=String(

            result.paths.length
        );

        const labels={

            common_date_in_model:

                'Κοινή ημερομηνία στο μοντέλο',

            possible_common_date:

                'Πιθανή χρονική συνύπαρξη',

            unknown_time_or_range:

                'Άγνωστη χρονική συμβατότητα',

            disjoint_in_model:

                'Ασύμβατες χρονικές διαδρομές',

            not_examined:

                'Μη εξετασμένες διαδρομές'
        };

        const counts=E('section',null,'h51-counts');

        for(const k of H51_STATUS){

            const row=E(

                'p',

                labels[k]+': '+result.counts[k]
            );

            row.dataset.status=k;

            row.dataset.count=String(

                result.counts[k]
            );

            counts.append(row);
        }

        output.append(

            E('h4',

                result.candidates.length+

                ' υποθέσεις προς διερεύνηση'),

            counts,

            E('p',

                'Εξετασμένα ζεύγη καταχωρίσεων: '+

                result.examined),

            E('p',

                'Διαδρομές με περιορισμένη εξέταση: '+

                result.limited_paths)
        );

        if(result.structural_truncated){

            output.append(E(

                'strong',

                'Η δομική αναζήτηση περιορίστηκε '+

                'από τα όρια της μηχανής. '+

                'Τα αποτελέσματα δεν είναι εξαντλητικά.'
            ));
        }

        for(const h of result.candidates){

            const card=E('details',null,'h51-candidate');

            card.dataset.pathKey=JSON.stringify([

                h.middle.id,h.target.id
            ]);

            card.dataset.hypothesisId=h.id;

            card.dataset.claimIds=JSON.stringify(

                h.claim_ids
            );

            card.append(

                E('summary',

                    h.seed.label+' — '+

                    h.middle.label+' — '+

                    h.target.label),

                E('strong',

                    'Μη αξιολογημένη ερευνητική υπόθεση'),

                E('p',

                    labels[h.temporal_status]),

                E('h4','Ερευνητικό ερώτημα'),

                E('p',

                    'Υπάρχουν ανεξάρτητα τεκμήρια '+

                    'συγκεκριμένης κοινής δραστηριότητας '+

                    'των οντοτήτων '+

                    h.seed.label+', '+

                    h.middle.label+' και '+

                    h.target.label+';'),

                E('p',

                    'Πιθανό χρονικό εύρος: '+

                    h.example.possible_start+' — '+

                    h.example.possible_end)
            );

            if(h.example.core_start){

                card.append(E(

                    'p',

                    'Κοινό χρονικό εύρος στο μοντέλο: '+

                    h.example.core_start+' — '+

                    h.example.core_end
                ));
            }

            card.append(

                E('h4','Εναλλακτική εξήγηση'),

                E('p',

                    'Πρόκειται για δύο ανεξάρτητες '+

                    'σχέσεις, χωρίς κοινή δραστηριότητα.'),

                E('h4','Τρόπος διερεύνησης'),

                E('p',

                    'Αναζήτησε χρονολογημένα πρωτογενή '+

                    'έγγραφα που ταυτοποιούν τις τρεις '+

                    'οντότητες, τους ρόλους και τη '+

                    'συγκεκριμένη δραστηριότητα.'),

                E('h4','Κριτήρια διάψευσης'),

                E('p',

                    'Επαληθευμένη ασυμφωνία ταυτότητας '+

                    'ή διορθωμένη χρονολόγηση μπορεί '+

                    'να ακυρώσει την αρχική διαδρομή.'),

                E('p',

                    'Αξιόπιστα αντίθετα τεκμήρια μπορούν '+

                    'να αντικρούσουν μια συγκεκριμένη '+

                    'πρόταση κοινής δραστηριότητας.'),

                E('small',

                    'Η απουσία τεκμηρίου δεν συνιστά '+

                    'από μόνη της διάψευση.'),

                E('h4','Αρχικές καταχωρίσεις')
            );

            for(const r of [

                h.example.left,

                h.example.right

            ]){

                const evidence=E(

                    'section',null,'h51-evidence'
                );

                evidence.dataset.claimId=r.id;

                evidence.append(

                    E('strong',

                        (r.subject_label||r.subject)+

                        ' → '+

                        (r.object_label||r.object)),

                    E('p',

                        r.predicate+' · '+r.decision),

                    E('small',

                        'Claim ID: '+r.id),

                    E('p',

                        r.locator||'Άγνωστος locator')
                );

                if(r.url)

                    evidence.append(urlLink(r.url));

                if(r.pk!=null){

                    evidence.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));
                }

                for(const p of r.pages||[]){

                    evidence.append(pageButton(p));
                }

                card.append(evidence);
            }

            card.append(E(

                'small',

                'Αναγνωριστικό υπόθεσης: '+h.id
            ));

            output.append(card);
        }

        if(!result.candidates.length){

            output.append(E(

                'p',

                'Δεν βρέθηκαν χρονικά επιλέξιμες '+

                'υποθέσεις στο εξετασμένο εύρος. '+

                'Αυτό δεν αποδεικνύει απουσία ιστορικής σχέσης.'
            ));
        }

        output.append(

            E('small',

                'Η εξαγωγή περιλαμβάνει και τις '+

                'ασύμβατες ή άγνωστες διαδρομές.'),

            E('small',

                'SHA-256: '+result.fingerprint),

            B(

                'Εξαγωγή ερευνητικών υποθέσεων',

                ()=>{

                    const blob=new Blob(

                        [JSON.stringify(result,null,2)],

                        {type:'application/json;charset=utf-8'}
                    );

                    const url=URL.createObjectURL(blob);

                    const a=E('a');

                    a.href=url;

                    a.download=

                        'atlas-hypotheses-'+

                        result.fingerprint.slice(0,16)+'.json';

                    document.body.append(a);

                    a.click();

                    a.remove();

                    setTimeout(

                        ()=>URL.revokeObjectURL(url),

                        1000
                    );
                },

                'h51-export'
            )
        );

        message.textContent='Η διερεύνηση ολοκληρώθηκε.';
    }

    async function run(){

        const token=++serial;

        const live=()=>

            dialog.open

            &&box.isConnected

            &&serial===token

            &&h51Scope(S.get())===key;

        const p={

            mode:'temporal_discovery',

            id:s.entity,

            when:s.year,

            layer:s.facet,

            review:review.value,

            offset:0
        };

        model.review=review.value;

        model.result=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        message.textContent=

            'Εξέταση χρονικών διαδρομών…';

        try{

            const first=await req(p);

            if(!live())return;

            for(const k of [

                'id','when','layer','review'

            ]){

                if(first.definition[k]!==p[k])

                    throw Error('Scope mismatch');
            }

            if(first.total>500){

                throw Error(

                    'Πάνω από 500 διαδρομές. '+

                    'Περιόρισε τη θεματική ή επίλεξε '+

                    'μόνο αποδεκτές καταγραφές.'
                );
            }

            const rows=[...first.rows];

            for(let offset=25;offset<first.total;offset+=25){

                const page=await req({...p,offset});

                if(!live())return;

                if(

                    page.fingerprint!==first.fingerprint

                    ||page.total!==first.total

                )throw Error('Η πηγή της ανάλυσης άλλαξε.');

                rows.push(...page.rows);

                message.textContent=

                    rows.length+' / '+first.total+

                    ' διαδρομές';
            }

            const last=await req(p);

            if(!live())return;

            if(last.fingerprint!==first.fingerprint)

                throw Error('Η πηγή της ανάλυσης άλλαξε.');

            const result=await h51Build(first,rows);

            if(!live())return;

            model.result=result;

            show(result);

        }catch(e){

            if(live()){

                message.textContent=String(e.message||e);
            }
        }
    }

    box.append(

        review,

        B(

            'Παραγωγή ερευνητικών υποθέσεων',

            run,

            'h51-run'
        ),

        message,

        output
    );

    if(model.result)show(model.result);
}

'''

CSS=r'''

/* ATLAS 5.0B */

.h51-panel{
    padding:16px;
    margin:20px 0;
    border:1px solid #d6ded5;
    border-left:4px solid #ab763b;
    border-radius:7px;
    background:#fffefa;
    overflow-wrap:anywhere;
}

.h51-panel>summary{
    font:24px Georgia,serif;
    color:#185a4c;
    cursor:pointer;
    padding:10px 0;
}

.h51-candidate{
    padding:14px;
    margin:12px 0;
    border:1px solid #d6ded5;
    border-radius:6px;
}

.h51-candidate>summary{
    cursor:pointer;
    font:19px Georgia,serif;
    line-height:1.5;
}

.h51-evidence{
    padding:12px;
    margin:10px 0;
    background:#f4f4ee;
    border-left:3px solid #185a4c;
}

.h51-counts{
    padding:12px;
    background:#f4f4ee;
    border-radius:6px;
}

.h51-panel button{
    margin:6px 4px 6px 0;
    max-width:100%;
}

.h51-panel small{
    display:block;
    line-height:1.6;
}

.h51-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas50a_standalone.py'

    baseline=json.loads(

        (ROOT/'qa'/'atlas50a_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    assert baseline['version']=='5.0A'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(

        'atlas50a_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    print('PERMANENT 5.0A QA: VERIFIED')

    return old,chain,baseline


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        JS+'\n'+anchor,

        1
    )

    anchor='h50Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+'\n    h51Panel(box,d,s);',

        1
    )

    return source[:a]+section+source[b:]


def core_qa(source,backup):

    a=source.index('function h50Canonical(v){')

    b=source.index('const h50Cache',a)

    core=source[a:b]+JS[:JS.index('const h51Cache')]

    test=r"""

const crypto=require('node:crypto').webcrypto;

const assert=require('node:assert/strict');

(async()=>{

    const seed={id:'a'};

    const middle={id:'b'};

    const target={id:'c'};

    const e={

        status:'common_date_in_model',

        possible_start:'1964-01-01',

        possible_end:'1964-01-01',

        core_start:'1964-01-01',

        core_end:'1964-01-01',

        left:{id:'L',subject:'a',object:'b'},

        right:{id:'R',subject:'c',object:'b'}
    };

    const r={

        middle,target,

        status:e.status,

        pair_counts:{[e.status]:1},

        examined:1,

        total_pairs:1,

        complete:true,

        examples:[e]
    };

    const f={

        seed,

        definition:{id:'a'},

        total:1,

        path_total:1,

        summary:r.pair_counts,

        pair_counts:r.pair_counts,

        examined:1,

        limited_paths:0,

        structural_truncated:false,

        fingerprint:'demo'
    };

    const x=await h51Build(f,[r]);

    assert.equal(x.candidates.length,1);

    assert.deepEqual(x,await h51Build(f,[r]));

    assert.equal(x.candidates[0].inferred_edge,false);

    await assert.rejects(h51Build(f,[]));

    await assert.rejects(h51Build(f,[{

        ...r,

        examples:[{

            ...e,

            right:{...e.right,object:'z'}
        }]
    }]));

    await assert.rejects(h51Build(f,[{

        ...r,complete:false
    }]));

    await assert.rejects(h51Build({

        ...f,summary:{}

    },[r]));

    const status='disjoint_in_model';

    const y=await h51Build({

        ...f,

        summary:{[status]:1},

        pair_counts:{[status]:1}

    },[{

        ...r,

        status,

        pair_counts:{[status]:1},

        examples:[]
    }]);

    assert.equal(y.candidates.length,0);

    assert.equal(y.paths.length,1);

    console.log('HYPOTHESIS CORE: 9/9 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

"""

    path=backup/'test50b.js'

    path.write_text(core+'\n'+test,encoding='utf-8')

    subprocess.run(

        [shutil.which('node'),str(path)],

        check=True
    )


def prepare_browser(old,chain):

    q06b,q06a,q05,inner,b06b=chain

    q=inner[4]

    old.prepare_browser(q06b,q06a,q05,inner)

    previous=q.qa_namespace['run_browser']

    def run50b(c):

        previous(c)

        print('=== ATLAS 5.0B BROWSER QA ===')

        c.ev(

            "(async()=>{await AGUX.open({id:"+

            json.dumps(NIBID)+

            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().entity==="+

            json.dumps(NIBID),

            'REAL HYPOTHESIS ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='desk'"

            "&&!!document.querySelector('.h51-panel')",

            'HYPOTHESIS WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        p=dict(

            mode='temporal_discovery',

            id=NIBID,

            when=state['year'],

            layer=state['facet'],

            review='',

            offset='0'
        )

        first=q.get(p)

        paths=[]

        for offset in range(0,first['total'],25):

            page=q.get(dict(p,offset=str(offset)))

            assert page['fingerprint']==first['fingerprint']

            paths.extend(page['rows'])

        assert len(paths)==first['total']

        expected={}

        for r in paths:

            if r['status'] not in (

                'common_date_in_model',

                'possible_common_date'

            ):

                continue

            e=next(

                x for x in r['examples']

                if x['status']==r['status']
            )

            key=(r['middle']['id'],r['target']['id'])

            expected[key]=[

                e['left']['id'],e['right']['id']
            ]

        assert expected,'Real candidate set is empty'

        c.ev(

            "document.querySelector('.h51-panel')"

            ".open=true;true"
        )

        q.click(c,'.h51-run')

        q.wait(

            c,

            "document.querySelector('.h51-panel')"

            "?.dataset.ready==='true'",

            'REAL HYPOTHESIS GENERATION',

            timeout=120
        )

        got=c.ev("""

            Array.from(

                document.querySelectorAll('.h51-candidate')

            ).map(e=>({

                key:JSON.parse(e.dataset.pathKey),

                claims:JSON.parse(e.dataset.claimIds)

            }))

        """)

        actual={

            tuple(r['key']):r['claims']

            for r in got
        }

        assert actual==expected

        assert len(actual)==len(got)

        assert c.ev('AGUX.state()')==state

        counts=c.ev("""

            Object.fromEntries(

                Array.from(

                    document.querySelectorAll(

                        '.h51-counts [data-status]'
                    )

                ).map(x=>[

                    x.dataset.status,

                    Number(x.dataset.count)
                ])
            )

        """)

        for k,v in counts.items():

            assert v==first['summary'].get(k,0)

        assert sum(counts.values())==first['path_total']

        print('REAL TEMPORAL PARTITION: PASS')

        print('EXACT CANDIDATE CLAIM PROVENANCE: PASS')

        print('DISJOINT AND UNKNOWN PATH EXCLUSION: PASS')

        print('REAL PATHS:',len(paths))

        print('REAL HYPOTHESES:',len(expected))

        fingerprint=c.ev(

            "document.querySelector('.h51-panel')"

            ".dataset.fingerprint"
        )

        q.click(c,'.h51-run')

        q.wait(

            c,

            "document.querySelector('.h51-panel')"

            "?.dataset.ready==='true'",

            'REPEATED HYPOTHESIS GENERATION',

            timeout=120
        )

        assert c.ev(

            "document.querySelector('.h51-panel')"

            ".dataset.fingerprint"

        )==fingerprint

        print('REPRODUCIBLE HYPOTHESIS SET: PASS')

        for mode in ('profile','canvas','desk'):

            q.click(

                c,'.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="

                +json.dumps(mode),

                'HYPOTHESIS CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(

                state,mode=mode
            )

        assert c.ev(

            "document.querySelector('.h51-panel')"

            ".dataset.fingerprint"

        )==fingerprint

        print('CROSS-MODE HYPOTHESIS RETENTION: PASS')

        # Validate a different review scope.

        c.ev("""

            (()=>{

                const b=document.querySelector('.h51-panel');

                b.open=true;

                const r=b.querySelector('.h51-review');

                r.value='accepted';

                r.dispatchEvent(new Event('change'));

                return true;
            })()

        """)

        assert c.ev(

            "!document.querySelector('.h51-export')"

            "&&!document.querySelector('.h51-panel')"

            ".dataset.fingerprint"
        )

        print('STALE HYPOTHESIS EXPORT INVALIDATION: PASS')

        accepted=q.get(dict(p,review='accepted'))

        q.click(c,'.h51-run')

        q.wait(

            c,

            "document.querySelector('.h51-panel')"

            "?.dataset.ready==='true'",

            'ACCEPTED ONLY HYPOTHESIS SCOPE',

            timeout=120
        )

        expected_count=sum(

            accepted['summary'].get(k,0)

            for k in (

                'common_date_in_model',

                'possible_common_date'
            )
        )

        assert c.ev(

            "Number(document.querySelector('.h51-panel')"

            ".dataset.candidates)"

        )==expected_count

        print('REVIEW-SCOPED HYPOTHESES: PASS')

        print('REAL HYPOTHESIS FINGERPRINT:',fingerprint)

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        q.click(c,'.ux01-close')

        print('ATLAS 5.0B BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run50b


def verify_only():

    old,chain,baseline=load_qa()

    q05=chain[2]

    inner=chain[3]

    q43,q=inner[3:5]

    manifest=json.loads(

        (ROOT/'qa'/'atlas50b_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,chain)

    q.browser_qa()

    print('STANDALONE 5.0B QA: PASS')


def main():

    print('=== ATLAS 5.0B HYPOTHESIS ENGINE ===')

    old,chain,baseline=load_qa()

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

    print('CERTIFIED 5.0A BASELINE: PASS')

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

    candidate=backup/'candidate50b.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(

        [node,'--check',str(candidate)],

        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    core_qa(source,backup)

    permanent=ROOT/'qa'/'atlas50b_standalone.py'

    manifest_path=ROOT/'qa'/'atlas50b_manifest.json'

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

        prepare_browser(old,chain)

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

            version='5.0B',

            previous_version='5.0A',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            automatic_candidate_generation=True,

            temporal_path_classification=True,

            exact_claim_provenance=True,

            rival_explanation_templates=True,

            falsifier_templates=True,

            unknown_and_disjoint_preserved=True,

            review_scoped_generation=True,

            deterministic_hypothesis_fingerprints=True,

            max_scope_paths=500,

            transactional_cross_request_snapshot=False,

            independent_counterevidence_review=False,

            persistent_hypothesis_versions=False,

            full_dependency_graph=False,

            automated_causal_inference=False,

            inferred_edges=False,

            historical_verification=False,

            automatic_claim_creation=False,

            human_ux_validation=False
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

        print('PERMANENT 5.0B QA:',permanent)

        print('HYPOTHESIS ENGINE MANIFEST: PASS')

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

        print('CERTIFIED 5.0A RESTORED: PASS')

        raise

    print('ATLAS 5.0B: CERTIFIED')

    print('AUTOMATIC HYPOTHESIS CANDIDATES: ENABLED')
    print('TEMPORAL CLASSIFICATION: ENABLED')
    print('EXACT CLAIM PROVENANCE: ENABLED')
    print('RIVAL EXPLANATION TEMPLATES: ENABLED')
    print('FALSIFIER TEMPLATES: ENABLED')
    print('REVIEW SCOPED GENERATION: ENABLED')
    print('REPRODUCIBLE HYPOTHESIS EXPORT: ENABLED')
    print('UNKNOWN AND DISJOINT PATH PRESERVATION: ENABLED')
    print('AUTOMATIC CAUSAL INFERENCE: DISABLED')
    print('AUTOMATIC CLAIM CREATION: DISABLED')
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