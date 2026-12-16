from pathlib import Path
from datetime import datetime
import hashlib,json,sys,time,socket
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

FULL='--full-qa' in sys.argv

JS=r'''

/* ATLAS 6.0C FINANCIAL DYNAMICS */

function h62Schedule(p){

    const {principal,rate_bps,years,currency}=p;

    if(
        !Number.isSafeInteger(principal)
        ||principal<1
        ||principal>1e12
        ||!Number.isInteger(rate_bps)
        ||rate_bps<0
        ||rate_bps>10000
        ||!Number.isInteger(years)
        ||years<1
        ||years>30
        ||principal<years
        ||!['EUR','USD','GRD'].includes(currency)
    )throw Error('Invalid scenario parameters');

    const P=BigInt(principal);

    const N=BigInt(years);

    const R=BigInt(rate_bps);

    const q=P/N,rem=P%N;

    let balance=P,total=0n;

    const rows=[];

    for(let i=1;i<=years;i++){

        const repayment=q+(BigInt(i)<=rem?1n:0n);

        const interest=(balance*R+5000n)/10000n;

        rows.push({

            year:i,

            opening:Number(balance),

            principal:Number(repayment),

            interest:Number(interest),

            payment:Number(repayment+interest),

            closing:Number(balance-repayment)
        });

        balance-=repayment;

        total+=interest;
    }

    if(balance!==0n)
        throw Error('Principal conservation failure');

    return {

        rows,

        total_interest:Number(total),

        total_payment:Number(P+total)
    };
}


async function h62Experiment(input,p){

    if(
        input.scope.world!=='historical'
        ||input.scope.method!=='6.0C'
        ||input.rows.length!==input.total
        ||input.rows.length>500
        ||new Set(
            input.rows.map(r=>r.id)
        ).size!==input.total
        ||input.rows.some(r=>
            r.category!=='finance'
            ||(
                r.subject!==input.scope.id
                &&r.object!==input.scope.id
            )
        )
    )throw Error('Invalid frozen ledger');

    const result={

        method:'6.0C-equal-principal-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:p,

        schedule:h62Schedule(p),

        assumptions:[

            'User-entered hypothetical terms; no historical amounts or interest rates inferred.',

            'Annual payments, fixed rate, equal principal to minor-unit precision, half-up interest rounding, no fees or default.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {

        ...result,

        fingerprint:await h50Hash(result)
    };
}


async function h62Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0C-equal-principal-v1'
        ||h54Json(
            await h62Experiment(
                run.input,run.parameters
            )
        )!==h54Json(run)
    )throw Error('Archive integrity mismatch');

    return run;
}


/* REUSE_CERTIFIED_ARCHIVE */


const h62Cache=new Map();

function h62Panel(host,d,s){

    const base=h50Scope(s);

    const key=h54Json(base);

    const box=E('details',null,'h62-panel');

    box.append(

        E('summary','Εργαστήριο χρηματοοικονομικής δυναμικής'),

        E('p',

            'Ιστορικές χρηματοοικονομικές καταχωρίσεις '+

            'και ανεξάρτητα παραμετρικά δανειακά πειράματα.')
    );

    host.append(box);

    if(
        base.world!=='historical'
        ||!['','finance'].includes(base.category)
    ){

        box.append(E(

            'p',

            'Επίλεξε όλες τις θεματικές ή χρηματοδότηση.'
        ));

        return;
    }

    if(!h62Cache.has(key)){

        if(h62Cache.size>=6)
            h62Cache.delete(
                h62Cache.keys().next().value
            );

        h62Cache.set(key,{

            input:null,

            run:null
        });
    }

    const model=h62Cache.get(key);

    const scope={

        world:'historical',

        method:'6.0C',

        id:base.id,

        year:base.year,

        category:'finance'
    };

    const message=E('p',null,'h62-message');

    message.setAttribute('role','status');

    const ledger=E('div',null,'h62-ledger');

    const controls=E('div',null,'h62-controls');

    const output=E('div',null,'h62-output');

    const history=E('div',null,'h62-history');

    let serial=0;

    function guard(token){

        if(
            token!==serial
            ||!dialog.open
            ||!box.isConnected
            ||h54Json(h50Scope(S.get()))!==key
        )throw Error('Financial context changed');
    }

    function field(cls,label,value,min,max){

        const wrapper=E('label');

        const input=E('input');

        input.type='number';

        input.step='1';

        input.min=String(min);

        input.max=String(max);

        input.value=String(value);

        input.className=cls;

        input.setAttribute('aria-label',label);

        wrapper.append(E('span',label),input);

        controls.append(wrapper);

        return input;
    }

    const principal=field(

        'h62-principal',

        'Κεφάλαιο σε εκατοστά νομισματικής μονάδας',

        1000000,1,1e12
    );

    const rate=field(

        'h62-rate',

        'Ετήσιο επιτόκιο (bps, 500 = 5%)',

        500,0,10000
    );

    const years=field(

        'h62-years',

        'Έτη αποπληρωμής',

        10,1,30
    );

    const currency=options([

        ['EUR','EUR'],

        ['USD','USD'],

        ['GRD','GRD']

    ],'Νόμισμα συνθετικού σεναρίου');

    currency.className='h62-currency';

    controls.append(currency);

    function invalidate(){

        serial++;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    for(const input of [principal,rate,years,currency])

        input.addEventListener('input',invalidate);

    currency.addEventListener('change',invalidate);

    function parameters(){

        if(
            !principal.value.trim()
            ||!rate.value.trim()
            ||!years.value.trim()
        )throw Error('Συμπλήρωσε όλες τις παραμέτρους.');

        return {

            principal:Number(principal.value),

            rate_bps:Number(rate.value),

            years:Number(years.value),

            currency:currency.value
        };
    }

    function showLedger(input){

        ledger.replaceChildren();

        box.dataset.ledgerTotal=String(input.total);

        box.dataset.ledgerIds=JSON.stringify(

            input.rows.map(r=>r.id).sort()
        );

        ledger.append(

            E('h4','Ιστορικά δεδομένα'),

            E('p',

                input.total+

                ' χρηματοοικονομικές καταχωρίσεις.'),

            E('small',

                'Τα ποσά παρουσιάζονται αυτοτελώς. '+

                'Δεν αθροίζονται αποθέματα, ροές, '+

                'διαφορετικά νομίσματα ή ασύμβατες μονάδες.')
        );

        const groups=new Map();

        for(const r of input.rows){

            if(!groups.has(r.predicate))

                groups.set(r.predicate,[]);

            groups.get(r.predicate).push(r);
        }

        for(const [predicate,rows] of groups){

            const section=E('details');

            section.append(E(

                'summary',

                predicate+' · '+rows.length
            ));

            for(const r of rows){

                const article=E('article',null,'h62-record');

                article.dataset.claimId=r.id;

                article.append(

                    E('strong',claimText(r)),

                    E('p',

                        (r.date||'Άγνωστη ημερομηνία')+

                        ' · '+r.decision),

                    E('p',

                        r.summary||r.literal||''),

                    E('small',

                        'Amount: '+(r.amount??'—')+

                        ' | Value: '+(r.value??'—')+

                        ' | Unit: '+(r.unit??'—')),

                    E('small',

                        r.locator||'Άγνωστος locator'),

                    E('small',r.id)
                );

                if(r.url)

                    article.append(urlLink(r.url));

                if(r.pk!=null)

                    article.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));

                for(const p of r.pages||[])

                    article.append(pageButton(p));

                section.append(article);
            }

            ledger.append(section);
        }
    }

    async function refreshHistory(){

        const token=serial;

        const rows=await h60Catalog(scope);

        guard(token);

        history.replaceChildren();

        const select=E('select');

        select.className='h62-history-select';

        select.setAttribute(

            'aria-label','Αποθηκευμένα οικονομικά πειράματα'
        );

        for(const r of rows){

            const o=E(

                'option',

                r.saved_at+' · '+r.fingerprint.slice(0,12)
            );

            o.value=r.fingerprint;

            select.append(o);
        }

        history.append(

            E('p','Αποθηκευμένα πειράματα: '+rows.length),

            select,

            B(

                'Επαναφορά οικονομικού πειράματος',

                async()=>{

                    const r=rows.find(

                        v=>v.fingerprint===select.value
                    );

                    if(
                        !r
                        ||r.world!=='synthetic'
                        ||r.scopeKey!==h54Json(scope)
                        ||r.fingerprint!==r.run.fingerprint
                    )throw Error('Archive scope mismatch');

                    const token=++serial;

                    const run=await h62Verify(r.run);

                    guard(token);

                    model.input=run.input;

                    model.run=run;

                    showLedger(run.input);

                    show(run);

                    box.dataset.archived='true';
                },

                'h62-load'
            )
        );
    }

    function show(run){

        const p=run.parameters;

        principal.value=String(p.principal);

        rate.value=String(p.rate_bps);

        years.value=String(p.years);

        currency.value=p.currency;

        output.replaceChildren();

        box.dataset.ready='true';

        box.dataset.world='synthetic';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.schedule=JSON.stringify(run.schedule);

        delete box.dataset.archived;

        const money=v=>

            (v/100).toFixed(2)+' '+p.currency;

        output.append(

            E('strong',

                'ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — όχι ιστορικό δάνειο'),

            E('p',

                'Κεφάλαιο: '+money(p.principal)),

            E('p',

                'Συνολικοί τόκοι: '+

                money(run.schedule.total_interest)),

            E('p',

                'Συνολικές πληρωμές: '+

                money(run.schedule.total_payment))
        );

        const scroll=E('div',null,'h62-scroll');

        const table=E('table',null,'h62-table');

        const head=E('thead');

        const header=E('tr');

        for(const v of [

            'Έτος','Αρχικό υπόλοιπο',

            'Κεφάλαιο','Τόκοι',

            'Πληρωμή','Τελικό υπόλοιπο'

        ]){

            const th=E('th',v);

            th.scope='col';

            header.append(th);
        }

        head.append(header);

        table.append(head);

        const body=E('tbody');

        for(const r of run.schedule.rows){

            const tr=E('tr');

            tr.append(E('td',String(r.year)));

            for(const k of [

                'opening','principal','interest',

                'payment','closing'

            ])tr.append(E('td',money(r[k])));

            body.append(tr);
        }

        table.append(body);

        scroll.append(table);

        output.append(

            scroll,

            E('small',

                'Σταθερό ετήσιο επιτόκιο, ίσα μερίδια '+

                'αποπληρωμής κεφαλαίου και τόκοι επί '+

                'του αρχικού ετήσιου υπολοίπου.'),

            E('small',

                'Δεν υπολογίζονται προμήθειες, φόροι, '+

                'πληθωρισμός, συναλλαγματικές μεταβολές '+

                'ή αθέτηση πληρωμών.'),

            E('small',

                'Οι παράμετροι είναι υποθετικές και '+

                'δεν αποδίδονται στην ιστορική οντότητα.'),

            E('small','Input SHA-256: '+run.input_sha256),

            E('small','Experiment SHA-256: '+run.fingerprint),

            B(

                'Αρχειοθέτηση πειράματος',

                async()=>{

                    if(model.run!==run)

                        throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h62Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created

                        ?'Το πείραμα αποθηκεύτηκε.'

                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },

                'h62-save'
            ),

            B(

                'Εξαγωγή πλήρους πειράματος',

                async()=>{

                    if(model.run!==run)

                        throw Error('Stale experiment');

                    await h62Verify(run);

                    h60Download(run);
                },

                'h62-export'
            )
        );
    }

    async function capture(){

        invalidate();

        model.input=null;

        ledger.replaceChildren();

        delete box.dataset.ledgerTotal;

        delete box.dataset.ledgerIds;

        const token=serial;

        message.textContent=

            'Ανάκτηση ιστορικών χρηματοοικονομικών δεδομένων…';

        try{

            const z=await h55Pages(

                req,

                {

                    mode:'ux02_context',

                    id:scope.id,

                    year:scope.year,

                    category:'finance'
                },

                500,

                ()=>guard(token)
            );

            guard(token);

            const input={

                scope,

                total:z.first.total,

                rows:z.rows
            };

            await h62Experiment(input,parameters());

            guard(token);

            model.input=input;

            showLedger(input);

            message.textContent=

                'Τα ιστορικά δεδομένα πάγωσαν. '+

                'Οι παράμετροι του σεναρίου είναι ανεξάρτητες.';

        }catch(e){

            if(token===serial&&box.isConnected)

                message.textContent=String(e.message||e);
        }
    }

    async function run(){

        invalidate();

        const token=serial;

        try{

            if(!model.input)

                throw Error(

                    'Πάγωσε πρώτα τα ιστορικά δεδομένα.'
                );

            const result=await h62Experiment(

                model.input,parameters()
            );

            guard(token);

            model.run=result;

            show(result);

            message.textContent=

                'Το πείραμα υπολογίστηκε χωρίς νέα ανάκτηση.';

        }catch(e){

            if(token===serial&&box.isConnected)

                message.textContent=String(e.message||e);
        }
    }

    box.append(

        B(

            'Πάγωμα χρηματοοικονομικών καταχωρίσεων',

            capture,

            'h62-capture'
        ),

        ledger,

        E('h4','Υποθετικές παράμετροι δανείου'),

        E('small',

            'Οι αρχικές τιμές είναι παραδείγματα, '+

            'όχι ιστορικά δεδομένα.'),

        controls,

        B(

            'Εκτέλεση χρηματοοικονομικού πειράματος',

            run,

            'h62-run'
        ),

        B(

            'Ιστορικό οικονομικών πειραμάτων',

            refreshHistory,

            'h62-history-button'
        ),

        message,output,history
    );

    if(model.input)showLedger(model.input);

    if(model.run)show(model.run);
}

'''

CSS=r'''

/* ATLAS 6.0C */

.h62-panel{
    padding:20px;
    margin:24px 0;
    border:1px solid #d6ded5;
    border-left:5px solid #ab763b;
    background:#fffefa;
    border-radius:8px;
    overflow-wrap:anywhere;
}

.h62-panel>summary{
    font:26px Georgia,serif;
    color:#185a4c;
    padding:12px 0;
    cursor:pointer;
}

.h62-controls{
    display:flex;
    flex-wrap:wrap;
    gap:12px;
    margin:16px 0;
}

.h62-controls label{
    flex:1 1 200px;
    min-width:0;
}

.h62-controls span{
    display:block;
    margin:6px 0;
}

.h62-controls input{
    box-sizing:border-box;
    width:100%;
}

.h62-ledger details,.h62-record{
    padding:12px;
    margin:8px 0;
    border:1px solid #d6ded5;
    border-radius:5px;
}

.h62-scroll{
    overflow:auto;
    max-width:100%;
}

.h62-table{
    width:100%;
    border-collapse:collapse;
}

.h62-table td,.h62-table th{
    padding:10px;
    border-bottom:1px solid #d6ded5;
    text-align:left;
    white-space:nowrap;
}

.h62-table th{
    background:#f4f4ee;
}

.h62-output>strong{
    display:block;
    padding:14px;
    background:#fff3dc;
}

.h62-panel small{
    display:block;
    margin:8px 0;
    line-height:1.6;
}

.h62-panel button{
    margin:6px 3px;
    max-width:100%;
    white-space:normal;
}

.h62-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

TEST=r"""

const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const p={

        principal:10001,

        rate_bps:500,

        years:3,

        currency:'USD'
    };

    const a=h62Schedule(p);

    assert.deepEqual(

        a.rows.map(r=>r.principal),

        [3334,3334,3333]
    );

    assert.deepEqual(

        a.rows.map(r=>r.interest),

        [500,333,167]
    );

    assert.equal(a.total_interest,1000);

    assert.equal(a.total_payment,11001);

    assert.equal(a.rows.at(-1).closing,0);

    assert.equal(

        h62Schedule({...p,rate_bps:0})

            .total_interest,0
    );

    assert.equal(

        h62Schedule({

            ...p,principal:1,years:1,rate_bps:5000

        }).total_interest,1
    );

    assert.throws(()=>h62Schedule({...p,years:0}));

    assert.throws(()=>h62Schedule({...p,principal:2}));

    assert.throws(()=>h62Schedule({...p,rate_bps:10001}));

    assert.throws(()=>h62Schedule({...p,currency:'???'}));

    const input={

        scope:{

            world:'historical',

            method:'6.0C',

            id:'a'
        },

        rows:[],

        total:0
    };

    const r=await h62Experiment(input,p);

    assert.equal(r.world,'synthetic');

    assert.deepEqual(await h62Verify(r),r);

    await assert.rejects(

        h62Verify({...r,schedule:{}})
    );

    await assert.rejects(

        h62Experiment({...input,total:1},p)
    );

    console.log('FINANCIAL CORE: 15/15 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

"""

def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('60b')

    parent=manifest('60a')

    assert base['version']=='6.0B'

    assert parent['version']=='6.0A'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            '68622451d1093f77420c89c1c978f14386aad82da434e8d18377a20f61f62811',

        'web/style.css':
            'fbef91ad50d4c025a64eab74b695fc8a621971e3b02ac8c49beabbb3d8ab96f6'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlas60b_permanent',

        ROOT/'qa'/'atlas60b_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    previous,chain,verified=old.load_qa()

    assert verified==parent

    print('CERTIFIED 6.0B BASELINE: PASS')

    return old,previous,chain,base


def independent(p):

    P=p['principal']

    n=p['years']

    rate=p['rate_bps']

    q,remainder=divmod(P,n)

    balance=P

    rows=[]

    for i in range(1,n+1):

        principal=q+int(i<=remainder)

        interest,remainder2=divmod(balance*rate,10000)

        interest+=int(remainder2>=5000)

        rows.append(dict(

            year=i,

            opening=balance,

            principal=principal,

            interest=interest,

            payment=principal+interest,

            closing=balance-principal
        ))

        balance-=principal

    assert balance==0

    interest=sum(r['interest'] for r in rows)

    return dict(

        rows=rows,

        total_interest=interest,

        total_payment=P+interest
    )


def patch_js(source):

    # Reuse the certified capital archive transaction
    # without changing its original implementation.

    a=source.index('async function h61Save(run){')

    b=source.index('const h61Cache',a)

    archive=source[a:b].replace(

        'h61Save','h62Save'
    ).replace(

        'h61Verify','h62Verify'
    )

    js=JS.replace(

        '/* REUSE_CERTIFIED_ARCHIVE */',

        archive
    )

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,js+'\n'+anchor,1
    )

    anchor='h61Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+'\n    h62Panel(box,d,s);',

        1
    )

    return source[:a]+section+source[b:]


def core_qa(source,backup,node):

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    core=(

        source[a:b]

        +"const h54Json=x=>JSON.stringify(h50Canonical(x));\n"

        +JS[:JS.index('/* REUSE_CERTIFIED_ARCHIVE */')]
    )

    test=backup/'test60c.js'

    test.write_text(core+'\n'+TEST,encoding='utf-8')

    subprocess.run([node,str(test)],check=True)

    # Deterministic independent arithmetic grid.

    cases=[]

    for amount in (10001,1000000,999999999999):

        for rate in (0,1,333,500,1250,10000):

            for years in (1,3,10,30):

                p=dict(

                    principal=amount,

                    rate_bps=rate,

                    years=years,

                    currency='USD'
                )

                cases.append({

                    'p':p,

                    'expected':independent(p)
                })

    script=core+"""

const assert=require('node:assert/strict');

const cases="""+json.dumps(cases)+""";

for(const c of cases){

    assert.deepEqual(h62Schedule(c.p),c.expected);
}

console.log(

    'INDEPENDENT FINANCIAL SCENARIOS:',

    cases.length+'/'+cases.length,'PASS'
);

"""

    test2=backup/'independent60c.js'

    test2.write_text(script,encoding='utf-8')

    subprocess.run([node,str(test2)],check=True)


def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=old.qa_parts(chain)

    old.prepare_browser(

        previous,

        chain,

        base['snapshot_api_path']
    )

    prior=q.qa_namespace['run_browser']

    def run60c(c):

        if FULL:

            prior(c)

        started=time.perf_counter()

        print('=== ATLAS 6.0C TARGETED BROWSER QA ===')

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

            'FINANCIAL HISTORICAL ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h62-panel')",

            'FINANCIAL LABORATORY'
        )

        state=c.ev('AGUX.state()')

        params=dict(

            mode='ux02_context',

            id=NIBID,

            year=state['year'],

            category='finance',

            offset='0'
        )

        first=q.get(params)

        expected=[]

        for offset in range(0,first['total'],25):

            page=q.get(dict(params,offset=str(offset)))

            expected.extend(r['id'] for r in page['rows'])

        assert expected

        assert len(expected)==first['total']

        c.ev(

            "document.querySelector('.h62-panel').open=true;true"
        )

        q.click(c,'.h62-capture')

        try:

            q.wait(

                c,

                "!!document.querySelector('.h62-panel')"

                "?.dataset.ledgerTotal",

                'FROZEN FINANCIAL LEDGER',

                timeout=60
            )

        except AssertionError:

            print('FINANCIAL STATUS:',c.ev(

                "document.querySelector('.h62-message')?.innerText"
            ))

            raise

        assert c.ev(

            "JSON.parse(document.querySelector('.h62-panel')"

            ".dataset.ledgerIds)"

        )==sorted(expected)

        print('EXACT FINANCIAL CLAIM SET: PASS')

        print('REAL FINANCIAL CLAIMS:',len(expected))

        requests=len(c.responses)

        c.ev("""

            (()=>{

                const panel=document.querySelector('.h62-panel');

                for(const [cls,value] of [

                    ['principal','10001'],

                    ['rate','500'],

                    ['years','3'],

                    ['currency','USD']

                ]){

                    const input=panel.querySelector('.h62-'+cls);

                    input.value=value;

                    input.dispatchEvent(new Event('input'));
                }

                return true;
            })()

        """)

        q.click(c,'.h62-run')

        q.wait(

            c,

            "document.querySelector('.h62-panel')"

            "?.dataset.ready==='true'",

            'REAL FINANCIAL EXPERIMENT'
        )

        p=dict(

            principal=10001,

            rate_bps=500,

            years=3,

            currency='USD'
        )

        def summary():

            return c.ev("""

                (()=>{

                    const e=document.querySelector('.h62-panel');

                    return {

                        fingerprint:e.dataset.fingerprint,

                        inputHash:e.dataset.inputHash,

                        world:e.dataset.world,

                        schedule:JSON.parse(e.dataset.schedule)
                    };
                })()

            """)

        initial=summary()

        assert initial['schedule']==independent(p)

        assert initial['world']=='synthetic'

        assert c.ev('AGUX.state()')==state

        c.ev("""

            (()=>{

                const e=document.querySelector('.h62-rate');

                e.value='1250';

                e.dispatchEvent(new Event('input'));

                return true;
            })()

        """)

        assert not c.ev(

            "!!document.querySelector('.h62-export')"
        )

        q.click(c,'.h62-run')

        q.wait(

            c,

            "document.querySelector('.h62-panel')"

            "?.dataset.ready==='true'",

            'PARAMETRIC FINANCIAL RECOMPUTATION'
        )

        final=summary()

        assert final['schedule']==independent(

            dict(p,rate_bps=1250)
        )

        assert final['inputHash']==initial['inputHash']

        assert final['fingerprint']!=initial['fingerprint']

        assert len(c.responses)==requests

        print('INDEPENDENT CASH FLOW VALIDATION: PASS')

        print('PARAMETER CHANGE API CALLS: 0')

        print('STALE EXPORT INVALIDATION: PASS')

        q.click(c,'.h62-save')

        q.wait(

            c,

            "document.querySelector('.h62-panel')"

            "?.dataset.archived==='true'",

            'FINANCIAL ARCHIVE'
        )

        q.click(c,'.h62-save')

        q.wait(

            c,

            "document.querySelector('.h62-message')"

            "?.innerText.includes('Υπάρχει ήδη')",

            'FINANCIAL ARCHIVE DEDUPLICATION'
        )

        for mode in ('profile','canvas','desk'):

            q.click(

                c,'.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="+json.dumps(mode),

                'FINANCIAL CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(state,mode=mode)

        assert summary()==final

        q.click(c,'.ux01-close')

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?financial60c=1'}
        )

        q.wait(

            c,

            "document.readyState==='complete'"

            "&&!!document.querySelector('.ux06-resume')"

            "&&!document.querySelector('.ux06-resume').disabled",

            'FINANCIAL RESUME'
        )

        q.click(c,'.ux06-resume')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h62-panel')",

            'FINANCIAL WORKSPACE AFTER RELOAD'
        )

        c.ev(

            "document.querySelector('.h62-panel').open=true;true"
        )

        q.click(c,'.h62-history-button')

        q.wait(

            c,

            "document.querySelectorAll("

            "'.h62-history-select option').length===1",

            'PERSISTENT FINANCIAL CATALOG'
        )

        q.click(c,'.h62-load')

        q.wait(

            c,

            "document.querySelector('.h62-panel')"

            "?.dataset.ready==='true'"

            "&&document.querySelector('.h62-panel')"

            ".dataset.archived==='true'",

            'REVALIDATED FINANCIAL EXPERIMENT'
        )

        assert summary()==final

        assert c.ev('AGUX.state()')==state

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses if x['status']>=400

        ],c.responses

        print('EXACT FINANCIAL ARCHIVE RESTORE: PASS')

        print('HISTORICAL CONTEXT PRESERVED: PASS')

        print('FINANCIAL EXPERIMENT SHA256:',final['fingerprint'])

        q.click(c,'.ux01-close')

        print(

            'NEW BROWSER QA SECONDS:',

            round(time.perf_counter()-started,2)
        )

        print('ATLAS 6.0C BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60c


def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=old.qa_parts(chain)

    current=manifest('60c')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE 6.0C QA: PASS')


def main():

    started=time.perf_counter()

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=old.qa_parts(chain)

    originals={}

    for name,digest in base['source_hashes'].items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

    q05.protected(q43,base)

    with socket.socket() as sock:

        sock.settimeout(1)

        running=sock.connect_ex(

            ('127.0.0.1',8765)

        )==0

    if not running:

        q.wait_port_free()

        process=q.start_server(sys.executable)

        q.ready(process)

    server=q.server_identity()

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    all_tests=q05.regression_tests(

        inner[2],inner[5],inner[6]
    )

    affected={

        'stats',

        'cube',

        'economic_discovery',

        'ux02_0',

        'ux04_0'
    }

    assert affected<=set(all_tests)

    tests=all_tests if FULL else {

        k:v for k,v in all_tests.items() if k in affected
    }

    tests['financial_ledger']=dict(

        mode='ux02_context',

        id=NIBID,

        year='',

        category='finance',

        offset='0'
    )

    before={name:q.get(p) for name,p in tests.items()}

    print('QA PROFILE:', 'FULL' if FULL else 'TARGETED')

    print('SELECTED REGRESSION TESTS:',len(tests))

    print('PREFLIGHT SECONDS:',round(time.perf_counter()-started,2))

    source=originals['web/app.js'].decode('utf-8-sig')

    new={

        'web/app.js':patch_js(source).encode('utf-8'),

        'web/style.css':(

            originals['web/style.css']

            .decode('utf-8-sig')+CSS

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

    node=shutil.which('node')

    assert node

    candidate=backup/'candidate60c.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlas60c_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60c_manifest.json'

    assert not permanent.exists()

    assert not manifest_path.exists()

    written=[]

    qa_written=[]

    def regression():

        stage=time.perf_counter()

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

        print(

            'API QA SECONDS:',

            round(time.perf_counter()-stage,2)
        )

    try:

        q05.protected(q43,base)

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

        regression()

        prepare_browser(old,previous,chain,base)

        q.browser_qa()

        regression()

        q05.protected(q43,base)

        assert q.server_identity()==server

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==new.get(name,blob)

        q.atomic_write(

            permanent,Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='6.0C',

            previous_version='6.0B',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in originals
            },

            database_hashes=base['database_hashes'],

            qa_profile='full' if FULL else 'targeted',

            regression_modules=sorted(tests),

            full_cumulative_browser_regression=FULL,

            smart_qa_policy_version=2,

            financial_ledger=True,

            historical_amounts_preserved=True,

            automatic_historical_aggregation=False,

            synthetic_equal_principal_model=True,

            integer_minor_unit_arithmetic=True,

            annual_interest_half_up_rounding=True,

            independent_python_validation=True,

            independent_scenario_count=72,

            persistent_synthetic_archive=True,

            archive_reproduction_after_reload=True,

            parameter_changes_without_history_api_calls=True,

            historical_loan_contract_simulation=False,

            cross_currency_aggregation=False,

            floating_rate_simulation=False,

            default_and_risk_model=False,

            historical_verification=False,

            automatic_claim_creation=False
        )

        q.atomic_write(

            manifest_path,

            json.dumps(

                report,ensure_ascii=False,indent=2

            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

    except BaseException:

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

        q05.protected(q43,base)

        print('CERTIFIED 6.0B RESTORED: PASS')

        raise

    print('ATLAS 6.0C: CERTIFIED')

    print('CERTIFICATION PROFILE:', 'FULL' if FULL else 'TARGETED')

    print('FINANCIAL LEDGER: ENABLED')

    print('PARAMETRIC CASH FLOW MODEL: ENABLED')

    print('INDEPENDENT ARITHMETIC QA: PASS')

    print('PERSISTENT SYNTHETIC ARCHIVES: ENABLED')

    print('HISTORICAL AND SYNTHETIC SEPARATION: PRESERVED')

    print('SMART QA TIMING: ENABLED')

    print('PROTECTED DATABASE WRITES: 0')

    print('BACKEND CHANGES: 0')

    print('NEW LIBRARIES: 0')

    print('DOWNLOADS: 0')

    print('PAID API CALLS: 0')

    print(

        'TOTAL INSTALLATION SECONDS:',

        round(time.perf_counter()-started,2)
    )


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()