from pathlib import Path
from datetime import datetime
import hashlib,json,sys
import importlib.util,subprocess,shutil,socket

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

JS=r'''

/* ATLAS 6.0A COMPUTATIONAL HISTORICAL LABORATORY */

function h60Check(scope,g){

    if(
        scope.world!=='historical'
        ||g.method!=='TB150-UX03B'
        ||g.unsupported_layer!==false
        ||g.historical_verification!==false
        ||g.membership_inferred!==false
        ||g.year!==scope.year
        ||g.layer!==scope.category
        ||g.review!==scope.review
        ||g.members.length!==1
        ||g.members[0]!==scope.id
        ||!Array.isArray(g.nodes)
        ||!Array.isArray(g.edges)
        ||g.nodes.length<1
        ||g.nodes.length>80
        ||!/^[a-f0-9]{64}$/.test(g.fingerprint)
    )throw Error('Invalid historical snapshot scope');

    const ids=new Set(g.nodes.map(n=>n.id));

    if(
        ids.size!==g.nodes.length
        ||!ids.has(scope.id)
        ||g.nodes.some(n=>
            typeof n.id!=='string'
            ||!n.id
            ||n.member!==(n.id===scope.id)
        )
    )throw Error('Invalid node set');

    const pairs=new Set(),claims=new Set();

    for(const e of g.edges){

        const key=JSON.stringify([e.a,e.b].sort());

        if(
            e.a===e.b
            ||!ids.has(e.a)
            ||!ids.has(e.b)
            ||pairs.has(key)
            ||!Array.isArray(e.claims)
            ||!e.claims.length
        )throw Error('Invalid edge set');

        pairs.add(key);

        for(const r of e.claims){

            if(
                typeof r.id!=='string'
                ||!r.id
                ||claims.has(r.id)
                ||!(
                    (r.subject===e.a&&r.object===e.b)
                    ||(r.subject===e.b&&r.object===e.a)
                )
            )throw Error('Invalid claim endpoints');

            claims.add(r.id);
        }
    }

    if(
        claims.size!==g.claim_total
        ||![g.boundary_edges,g.omitted_candidates]
            .every(x=>Number.isSafeInteger(x)&&x>=0)
    )throw Error('Invalid graph coverage');
}

const h60Pairs=n=>n*(n-1)/2;

function h60Measure(g,removed=null){

    const ids=g.nodes.map(n=>n.id)
        .filter(id=>id!==removed);

    const adj=new Map(ids.map(id=>[id,[]]));

    let edges=0;

    for(const e of g.edges){

        if(!adj.has(e.a)||!adj.has(e.b))continue;

        adj.get(e.a).push(e.b);

        adj.get(e.b).push(e.a);

        edges++;
    }

    const seen=new Set(),sizes=[];

    let connected=0,isolates=0;

    const sizeByNode=new Map();

    for(const id of ids){

        if(seen.has(id))continue;

        const component=[id];

        seen.add(id);

        for(let i=0;i<component.length;i++){

            for(const peer of adj.get(component[i])){

                if(!seen.has(peer)){

                    seen.add(peer);

                    component.push(peer);
                }
            }
        }

        const n=component.length;

        sizes.push(n);

        connected+=h60Pairs(n);

        if(n===1)isolates++;

        for(const x of component)

            sizeByNode.set(x,n);
    }

    sizes.sort((a,b)=>b-a);

    return {

        nodes:ids.length,
        edges,
        components:sizes,
        connected_pairs:connected,
        isolates,
        largest:sizes[0]||0,
        sizeByNode
    };
}

async function h60Experiment(scope,g,target){

    h60Check(scope,g);

    if(!g.nodes.some(n=>n.id===target))

        throw Error('Unknown scenario node');

    const {sizeByNode,...baseline}=h60Measure(g);

    const sweep=g.nodes.map(n=>{

        const {
            sizeByNode:ignored,...after
        }=h60Measure(g,n.id);

        const endpoint_loss=sizeByNode.get(n.id)-1;

        const lost_pairs=

            baseline.connected_pairs-after.connected_pairs;

        const fragmentation=lost_pairs-endpoint_loss;

        if(fragmentation<0)

            throw Error('Pair accounting mismatch');

        return {

            id:n.id,
            after,
            endpoint_loss,
            lost_pairs,
            fragmentation
        };

    }).sort((a,b)=>

        b.fragmentation-a.fragmentation

        ||(a.id<b.id?-1:a.id>b.id?1:0)
    );

    const input={scope,system:g};

    const result={

        method:'6.0A-node-removal-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{

            target,

            intervention:'delete_one_vertex_and_incident_edges',

            seed:null
        },

        estimand:

            'lost undirected connected pairs in the frozen induced graph',

        units:'nodes, edges, unordered vertex pairs',

        baseline,

        denominator_pairs:h60Pairs(baseline.nodes),

        selected:sweep.find(r=>r.id===target),

        sweep,

        missingness:{

            boundary_edges:g.boundary_edges,

            omitted_candidates:g.omitted_candidates,

            node_cap:g.node_cap
        },

        assumptions:[

            'Unweighted undirected simple graph; recorded relations only.',

            'Fixed induced node set; no rewiring or behavioral response.',

            'All surviving nodes retain their original identities.'
        ],

        limitations:[

            'Topology sensitivity only; not a causal estimate, economic loss or historical event.',

            'Coverage, temporal and identity uncertainties remain; no inference outside the frozen graph.',

            'No primary source bytes embedded.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {

        ...result,

        fingerprint:await h50Hash(result)
    };
}


async function h60Verify(run){

    if(

        run.world!=='synthetic'

        ||run.method!=='6.0A-node-removal-v1'

    )throw Error('Invalid experiment archive');

    const rebuilt=await h60Experiment(

        run.input.scope,

        run.input.system,

        run.parameters.target
    );

    if(h54Json(rebuilt)!==h54Json(run))

        throw Error('Experiment integrity mismatch');

    return rebuilt;
}


let h60DB=null;

function h60Open(){

    if(h60DB)return h60DB;

    h60DB=new Promise((resolve,reject)=>{

        const request=indexedDB.open(

            'atlas.synthetic.laboratory.v60',1
        );

        request.onupgradeneeded=()=>{

            request.result.createObjectStore(

                'runs',{keyPath:'fingerprint'}

            ).createIndex('scopeKey','scopeKey');
        };

        request.onsuccess=()=>{

            const db=request.result;

            db.onversionchange=()=>{

                db.close();

                h60DB=null;
            };

            resolve(db);
        };

        request.onerror=()=>reject(request.error);

        request.onblocked=()=>reject(

            Error('Synthetic laboratory storage blocked')
        );
    });

    h60DB.catch(()=>{h60DB=null;});

    return h60DB;
}


async function h60Catalog(scope){

    const db=await h60Open();

    const key=h54Json(scope);

    return new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readonly');

        let rows=[];

        const request=tx.objectStore('runs')

            .index('scopeKey').getAll(key);

        request.onsuccess=()=>{rows=request.result;};

        tx.oncomplete=()=>resolve(

            rows.sort((a,b)=>

                b.saved_at.localeCompare(a.saved_at)

                ||a.fingerprint.localeCompare(b.fingerprint)
            )
        );

        tx.onerror=()=>reject(tx.error);

        tx.onabort=()=>reject(

            tx.error||Error('Catalog read aborted')
        );
    });
}


async function h60Save(run){

    await h60Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={

        fingerprint:run.fingerprint,

        world:'synthetic',

        scopeKey,

        saved_at:new Date().toISOString(),

        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const existing=store.get(run.fingerprint);

        existing.onsuccess=()=>{

            if(existing.result){

                saved={

                    created:false,

                    record:existing.result
                };

                return;
            }

            const count=store.index('scopeKey')

                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(

                        'Experiment archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(

            problem||tx.error||Error('Archive aborted')
        );
    });

    if(

        result.record.world!=='synthetic'

        ||result.record.scopeKey!==scopeKey

        ||result.record.fingerprint!==run.fingerprint

    )throw Error('Archive identity mismatch');

    await h60Verify(result.record.run);

    return result;
}


function h60Download(run){

    const blob=new Blob(

        [JSON.stringify(run,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download=

        'atlas-synthetic-experiment-'+

        run.fingerprint.slice(0,16)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(()=>URL.revokeObjectURL(url),1000);
}


const h60Cache=new Map();

function h60Panel(host,d,s){

    const base=h50Scope(s);

    const key=h54Json(base);

    const box=E('details',null,'h60-panel');

    box.append(

        E('summary','Υπολογιστικό ιστορικό εργαστήριο'),

        E('p',

            'Πείραμα ευαισθησίας πάνω σε παγωμένο '+

            'στιγμιότυπο του καταγεγραμμένου δικτύου.'),

        E('strong',

            'ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — όχι ιστορικό γεγονός')
    );

    host.append(box);

    if(

        base.world!=='historical'

        ||!['','family','ownership','roles','finance',

            'institutions','other'].includes(base.category)

    ){

        box.append(E(

            'p',

            'Το συγκεκριμένο εύρος δεν υποστηρίζεται '+

            'από το μοντέλο δικτύου.'
        ));

        return;
    }

    if(!h60Cache.has(key)){

        if(h60Cache.size>=6)

            h60Cache.delete(h60Cache.keys().next().value);

        h60Cache.set(key,{

            review:'',

            run:null
        });
    }

    const model=h60Cache.get(key);

    const review=options([

        ['','Όλες οι επιλέξιμες σχέσεις'],

        ['accepted','Μόνο αποδεκτές σχέσεις']

    ],'Εύρος ιστορικού στιγμιοτύπου');

    review.className='h60-review';

    review.value=model.review;

    const message=E('p',null,'h60-message');

    message.setAttribute('role','status');

    const history=E('div',null,'h60-history');

    const output=E('div',null,'h60-output');

    let serial=0;

    function scope(){

        return {

            ...base,

            review:review.value
        };
    }

    function guard(token){

        if(

            token!==serial

            ||!box.isConnected

            ||!dialog.open

            ||h54Json(h50Scope(S.get()))!==key

        )throw Error('Experiment context changed');
    }

    function clear(){

        serial++;

        model.review=review.value;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.target;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    review.addEventListener('change',()=>{

        clear();

        history.replaceChildren();

        message.textContent=

            'Το ιστορικό εύρος άλλαξε. '+

            'Απαιτείται νέο στιγμιότυπο.';
    });

    function show(run){

        output.replaceChildren();

        const g=run.input.system;

        const selected=run.selected;

        const baseline=run.baseline;

        const nodes=new Map(

            g.nodes.map(n=>[n.id,n])
        );

        box.dataset.ready='true';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.target=run.parameters.target;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.world='synthetic';

        box.dataset.baseline=JSON.stringify(baseline);

        box.dataset.sweep=JSON.stringify(run.sweep);

        delete box.dataset.archived;

        const banner=E(

            'div',null,'h60-synthetic'
        );

        banner.append(

            E('strong','Υποθετικό πείραμα'),

            E('p',

                'Δεν τροποποιείται το ιστορικό δίκτυο. '+

                'Η αφαίρεση κόμβου αποτελεί αποκλειστικά '+

                'μαθηματική παρέμβαση στο παγωμένο μοντέλο.')
        );

        const target=E('select');

        target.className='h60-target';

        target.setAttribute(

            'aria-label','Κόμβος υποθετικής αφαίρεσης'
        );

        for(const n of g.nodes){

            const o=E('option',n.label||n.id);

            o.value=n.id;

            target.append(o);
        }

        target.value=run.parameters.target;

        target.addEventListener('change',async()=>{

            const chosen=target.value;

            const token=++serial;

            box.dataset.ready='false';

            delete box.dataset.archived;

            try{

                const next=await h60Experiment(

                    run.input.scope,

                    run.input.system,

                    chosen
                );

                guard(token);

                model.run=next;

                show(next);

                message.textContent=

                    'Το πείραμα υπολογίστηκε '+

                    'χωρίς νέα ιστορική ανάκτηση.';

            }catch(e){

                if(token===serial&&box.isConnected){

                    model.run=null;

                    output.replaceChildren();

                    delete box.dataset.fingerprint;

                    message.textContent=

                        String(e.message||e);
                }
            }
        });

        const metrics=E('div',null,'h60-metrics');

        for(const [label,value] of [

            ['Ιστορικοί κόμβοι',baseline.nodes],

            ['Ιστορικές ακμές',baseline.edges],

            ['Συνδεδεμένα ζεύγη πριν',

                baseline.connected_pairs],

            ['Συνδεδεμένα ζεύγη μετά',

                selected.after.connected_pairs]

        ]){

            const metric=E('article');

            metric.append(

                E('strong',String(value)),

                E('span',label)
            );

            metrics.append(metric);
        }

        output.append(

            banner,

            E('h4','Παράμετρος πειράματος'),

            target,

            metrics,

            E('p',

                'Απώλεια ζευγών λόγω του αφαιρεθέντος '+

                'κόμβου: '+selected.endpoint_loss),

            E('p',

                'Πρόσθετη αποσύνδεση μεταξύ των '+

                'εναπομεινάντων κόμβων: '+

                selected.fragmentation),

            E('p',

                'Μέγιστη συνδεδεμένη συνιστώσα: '+

                baseline.largest+' → '+

                selected.after.largest),

            E('p',

                'Σταθερός αρχικός παρονομαστής: '+

                run.denominator_pairs+' πιθανά ζεύγη.')
        );

        const sweep=E('details');

        sweep.append(E(

            'summary',

            'Ανάλυση ευαισθησίας όλων των κόμβων'
        ));

        const scroll=E('div',null,'h60-scroll');

        const table=E('table',null,'h60-table');

        const head=E('thead');

        const tr=E('tr');

        for(const label of [

            'Υποθετική αφαίρεση',

            'Χαμένα ζεύγη',

            'Πρόσθετη αποσύνδεση',

            'Μεγαλύτερη συνιστώσα'

        ]){

            const th=E('th',label);

            th.scope='col';

            tr.append(th);
        }

        head.append(tr);

        table.append(head);

        const body=E('tbody');

        for(const row of run.sweep){

            const tr=E('tr');

            tr.dataset.nodeId=row.id;

            const name=E(

                'th',

                nodes.get(row.id).label||row.id
            );

            name.scope='row';

            tr.append(

                name,

                E('td',String(row.lost_pairs)),

                E('td',String(row.fragmentation)),

                E('td',String(row.after.largest))
            );

            body.append(tr);
        }

        table.append(body);

        scroll.append(table);

        sweep.append(scroll);

        output.append(sweep);

        const provenance=E('details');

        provenance.append(

            E('summary','Ιστορικό στιγμιότυπο και προέλευση'),

            E('p',

                g.claim_total+

                ' καταγεγραμμένοι ισχυρισμοί '+

                'στο αρχικό δίκτυο.'),

            E('p',

                'Ακμές ορίου: '+g.boundary_edges+

                ' · Παραλειφθέντες υποψήφιοι κόμβοι: '+

                g.omitted_candidates),

            E('small',

                'Αρχικό ιστορικό fingerprint: '+g.fingerprint)
        );

        for(const edge of g.edges){

            const row=E('details');

            row.append(E(

                'summary',

                (nodes.get(edge.a).label||edge.a)+

                ' — '+

                (nodes.get(edge.b).label||edge.b)
            ));

            for(const claim of edge.claims){

                row.append(

                    E('p',claim.predicate+' · '+claim.decision),

                    E('small',claim.id)
                );

                if(claim.pk!=null){

                    row.append(B(

                        'Αρχική ιστορική καταχώριση',

                        ()=>detail(claim.pk)
                    ));
                }
            }

            provenance.append(row);
        }

        output.append(provenance);

        const method=E('details');

        method.append(E('summary','Μέθοδος και περιορισμοί'));

        for(const text of [

            'Μοντέλο: μη κατευθυνόμενος, μη σταθμισμένος γράφος.',

            'Δεν μοντελοποιούνται χρηματικές ροές ή συμπεριφορικές αντιδράσεις.',

            'Δεν εξάγεται αιτιώδες ιστορικό συμπέρασμα.',

            'Δεν υπολογίζεται συνολική βαθμολογία ισχύος.',

            'Τα αποτελέσματα αφορούν μόνο το καταγεγραμμένο στιγμιότυπο.',

            'Η συνθετική προσομοίωση δεν δημιουργεί ιστορικούς ισχυρισμούς.'

        ])method.append(E('p',text));

        output.append(

            method,

            E('small','Input SHA-256: '+run.input_sha256),

            E('small','Experiment SHA-256: '+run.fingerprint),

            B(

                'Αρχειοθέτηση συνθετικού πειράματος',

                async()=>{

                    if(

                        model.run!==run

                        ||box.dataset.ready!=='true'

                    )throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h60Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created

                        ?'Το συνθετικό πείραμα αποθηκεύτηκε.'

                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },

                'h60-save'
            ),

            B(

                'Εξαγωγή αναπαραγώγιμου πειράματος',

                async()=>{

                    if(

                        model.run!==run

                        ||box.dataset.ready!=='true'

                    )throw Error('Stale experiment');

                    await h60Verify(run);

                    h60Download(run);
                },

                'h60-export'
            )
        );
    }


    async function refreshHistory(){

        const token=serial;

        const currentScope=scope();

        const rows=await h60Catalog(currentScope);

        guard(token);

        if(h54Json(scope())!==h54Json(currentScope))

            return;

        history.replaceChildren();

        const select=E('select');

        select.className='h60-history-select';

        select.setAttribute(

            'aria-label','Αποθηκευμένα συνθετικά πειράματα'
        );

        for(const row of rows){

            const o=E(

                'option',

                row.saved_at+' · '+

                row.fingerprint.slice(0,12)
            );

            o.value=row.fingerprint;

            select.append(o);
        }

        history.append(

            E('p','Αποθηκευμένα πειράματα: '+rows.length),

            select,

            B(

                'Άνοιγμα αποθηκευμένου πειράματος',

                async()=>{

                    const row=rows.find(

                        r=>r.fingerprint===select.value
                    );

                    if(!row)

                        throw Error('Experiment not found');

                    const token=++serial;

                    guard(token);

                    if(

                        row.world!=='synthetic'

                        ||row.scopeKey!==h54Json(scope())

                        ||row.fingerprint!==row.run.fingerprint

                    )throw Error('Archive scope mismatch');

                    const run=await h60Verify(row.run);

                    guard(token);

                    model.run=run;

                    show(run);

                    box.dataset.archived='true';

                    message.textContent=

                        'Το παγωμένο πείραμα '+

                        'επαναφέρθηκε και επαληθεύτηκε.';
                },

                'h60-load'
            )
        );
    }


    async function capture(){

        clear();

        const token=serial;

        const currentScope=scope();

        message.textContent=

            'Ανάκτηση ιστορικού στιγμιοτύπου…';

        try{

            const params={

                mode:'ux03b_context',

                id:base.id,

                year:base.year,

                category:base.category,

                review:currentScope.review,

                members:base.id
            };

            const first=await req(params);

            guard(token);

            h60Check(currentScope,first.system);

            const second=await req(params);

            guard(token);

            if(

                h54Json(first.system)!==

                    h54Json(second.system)

            )throw Error('Historical snapshot changed');

            const run=await h60Experiment(

                currentScope,

                clone(first.system),

                base.id
            );

            guard(token);

            model.run=run;

            show(run);

            message.textContent=

                'Το ιστορικό στιγμιότυπο πάγωσε. '+

                'Η συνθετική ανάλυση ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        review,

        B(

            'Πάγωμα δικτύου και εκτέλεση πειράματος',

            capture,

            'h60-run'
        ),

        B(

            'Ιστορικό συνθετικών πειραμάτων',

            refreshHistory,

            'h60-history-button'
        ),

        message,history,output
    );

    if(model.run)show(model.run);
}

'''

CSS=r'''

/* ATLAS 6.0A */

.h60-panel{
    padding:20px;
    margin:24px 0;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-left:5px solid #ab763b;
    border-radius:8px;
    overflow-wrap:anywhere;
}

.h60-panel>summary{
    font:26px Georgia,serif;
    color:#185a4c;
    padding:12px 0;
    cursor:pointer;
}

.h60-synthetic{
    background:#fff3dc;
    border:1px solid #d3b27e;
    padding:14px;
    margin:16px 0;
    border-radius:6px;
}

.h60-metrics{
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(min(100%,140px),1fr));
    gap:10px;
    margin:18px 0;
}

.h60-metrics article{
    background:#f4f4ee;
    border:1px solid #d6ded5;
    padding:14px;
    border-radius:6px;
}

.h60-metrics strong{
    display:block;
    font:34px Georgia,serif;
    color:#185a4c;
}

.h60-metrics span{
    font-size:14px;
    color:#52645d;
}

.h60-output details{
    padding:10px;
    margin:10px 0;
    border:1px solid #d6ded5;
    border-radius:5px;
}

.h60-output summary{
    cursor:pointer;
    line-height:1.6;
}

.h60-scroll{
    overflow:auto;
    max-width:100%;
}

.h60-table{
    width:100%;
    border-collapse:collapse;
}

.h60-table th,.h60-table td{
    text-align:left;
    padding:10px;
    border-bottom:1px solid #d6ded5;
}

.h60-table thead th{
    background:#f4f4ee;
}

.h60-panel button,.h60-panel select{
    max-width:100%;
    margin:6px 3px;
    white-space:normal;
}

.h60-panel small{
    display:block;
    margin:8px 0;
    line-height:1.6;
}

.h60-history{
    margin:12px 0;
}

.h60-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

TEST=r"""

const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const scope={

        world:'historical',

        id:'a',

        year:'1964',

        category:'ownership',

        review:''
    };

    const edge=(a,b)=>({

        a,b,

        claims:[{

            id:a+b,

            subject:a,

            object:b
        }]
    });

    const g={

        method:'TB150-UX03B',

        unsupported_layer:false,

        historical_verification:false,

        membership_inferred:false,

        year:'1964',

        layer:'ownership',

        review:'',

        members:['a'],

        nodes:['a','b','c','d'].map(

            id=>({id,member:id==='a'})
        ),

        edges:[edge('a','b'),edge('b','c')],

        claim_total:2,

        boundary_edges:1,

        omitted_candidates:0,

        node_cap:80,

        fingerprint:'a'.repeat(64)
    };

    const x=await h60Experiment(scope,g,'b');

    assert.equal(x.baseline.connected_pairs,3);

    assert.equal(x.denominator_pairs,6);

    assert.deepEqual(x.baseline.components,[3,1]);

    assert.equal(x.selected.after.connected_pairs,0);

    assert.equal(x.selected.endpoint_loss,2);

    assert.equal(x.selected.fragmentation,1);

    assert.equal(x.sweep.length,4);

    assert.equal(

        x.sweep.find(r=>r.id==='a').fragmentation,0
    );

    assert.equal(

        x.sweep.find(r=>r.id==='d').lost_pairs,0
    );

    assert.equal(x.world,'synthetic');

    assert.deepEqual(x,await h60Experiment(scope,g,'b'));

    assert.notEqual(

        x.fingerprint,

        (await h60Experiment(scope,g,'a')).fingerprint
    );

    await assert.rejects(h60Experiment(scope,g,'z'));

    await assert.rejects(h60Experiment(

        {...scope,world:'synthetic'},g,'b'
    ));

    await assert.rejects(h60Experiment(

        scope,{...g,edges:[...g.edges,g.edges[0]]},'b'
    ));

    await assert.rejects(h60Experiment(

        scope,{...g,claim_total:3},'b'
    ));

    console.log('LAB CORE: 16/16 PASS');

    await h60Verify(x);

    const tampered=structuredClone(x);

    tampered.selected.fragmentation=999;

    await assert.rejects(h60Verify(tampered));

    console.log('EXPERIMENT ARCHIVE INTEGRITY: PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

"""

def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_manifest(name):

    return json.loads(

        (ROOT/'qa'/f'atlas{name}_manifest.json')

        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    baseline=read_manifest('50f')

    parent=read_manifest('50e')

    assert baseline['version']=='5.0F'

    assert parent['version']=='5.0E'

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    assert parent['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':

            '2712ce6accca63552e214d68684b2288003e3e50cfca722e2c5194bdb811a183',

        'web/style.css':

            'b41a8e3cb8ed9d4a721f726f1d6dbb694e74b648a1324a7b30d55e71db53c32f'
    })

    assert baseline['source_hashes']==trusted,(
        '5.0F source manifest mismatch'
    )

    assert baseline['database_hashes']==parent['database_hashes']

    path=ROOT/'qa'/'atlas50f_standalone.py'

    spec=importlib.util.spec_from_file_location(

        'atlas50f_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q50e,q50d,chain,b50e=old.load_qa()

    assert b50e==parent

    print('CERTIFIED 5.0F MANIFEST CHAIN: PASS')

    return old,q50e,q50d,chain,baseline


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,JS+'\n'+anchor,1
    )

    anchor='h55Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+'\n    h60Panel(box,d,s);',

        1
    )

    return source[:a]+section+source[b:]


# Independent Python implementation for real graph QA.

def measure(g,removed=None):

    ids={

        n['id'] for n in g['nodes']

        if n['id']!=removed
    }

    adj={n:set() for n in ids}

    edges=0

    for e in g['edges']:

        a,b=e['a'],e['b']

        if a in ids and b in ids:

            adj[a].add(b)

            adj[b].add(a)

            edges+=1

    remaining=set(ids)

    sizes=[]

    component_sizes={}

    while remaining:

        first=min(remaining)

        component={first}

        stack=[first]

        while stack:

            v=stack.pop()

            new=adj[v]-component

            component.update(new)

            stack.extend(new)

        remaining-=component

        n=len(component)

        sizes.append(n)

        for v in component:

            component_sizes[v]=n

    sizes.sort(reverse=True)

    result=dict(

        nodes=len(ids),

        edges=edges,

        components=sizes,

        connected_pairs=sum(

            n*(n-1)//2 for n in sizes
        ),

        isolates=sizes.count(1),

        largest=max(sizes,default=0)
    )

    return result,component_sizes


def independent_sweep(g):

    baseline,sizes=measure(g)

    rows=[]

    for n in g['nodes']:

        eid=n['id']

        after,_=measure(g,eid)

        lost=baseline['connected_pairs']-after['connected_pairs']

        endpoint=sizes[eid]-1

        rows.append(dict(

            id=eid,

            after=after,

            endpoint_loss=endpoint,

            lost_pairs=lost,

            fragmentation=lost-endpoint
        ))

    rows.sort(

        key=lambda r:(-r['fragmentation'],r['id'])
    )

    return baseline,rows


def prepare_browser(old,q50e,q50d,chain):

    q05,inner,q43,q=q50e.qa_parts(chain)

    old.prepare_browser(q50e,q50d,chain)

    previous=q.qa_namespace['run_browser']

    def run60a(c):

        previous(c)

        print('=== ATLAS 6.0A BROWSER QA ===')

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

            'LABORATORY HISTORICAL ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h60-panel')",

            'LABORATORY WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        params=dict(

            mode='ux03b_context',

            id=NIBID,

            year=state['year'],

            category=state['facet'],

            review='',

            members=NIBID
        )

        real=q.get(params)['system']

        expected_baseline,expected_sweep=independent_sweep(real)

        assert len(real['nodes'])>1

        c.ev(

            "document.querySelector('.h60-panel')"

            ".open=true;true"
        )

        q.click(c,'.h60-run')

        try:

            q.wait(

                c,

                "document.querySelector('.h60-panel')"

                "?.dataset.ready==='true'",

                'REAL FROZEN HISTORICAL EXPERIMENT',

                timeout=120
            )

        except AssertionError:

            print('LAB STATUS:',c.ev(

                "document.querySelector('.h60-message')"

                "?.innerText"
            ))

            raise

        def summary():

            return c.ev("""

                (()=>{

                    const e=document.querySelector('.h60-panel');

                    return {

                        fingerprint:e.dataset.fingerprint,

                        inputHash:e.dataset.inputHash,

                        target:e.dataset.target,

                        world:e.dataset.world,

                        baseline:JSON.parse(e.dataset.baseline),

                        sweep:JSON.parse(e.dataset.sweep)
                    };
                })()

            """)

        first=summary()

        assert first['world']=='synthetic'

        assert first['baseline']==expected_baseline

        assert first['sweep']==expected_sweep

        assert c.ev('AGUX.state()')==state

        print('INDEPENDENT PYTHON BASELINE MATCH: PASS')

        print('INDEPENDENT EXHAUSTIVE NODE SWEEP: PASS')

        print('SYNTHETIC AND HISTORICAL ISOLATION: PASS')

        print('REAL NETWORK BASELINE:',json.dumps(expected_baseline))

        print('REAL PARAMETRIC EXPERIMENTS:',len(expected_sweep))

        second_target=next(

            r['id'] for r in expected_sweep

            if r['id']!=NIBID
        )

        before_requests=len(c.responses)

        c.ev(

            "(()=>{const e=document.querySelector('.h60-target');"

            "e.value="+json.dumps(second_target)+";"

            "e.dispatchEvent(new Event('change'));"

            "return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.h60-panel')"

            "?.dataset.ready==='true'"

            "&&document.querySelector('.h60-panel')"

            ".dataset.target==="+json.dumps(second_target),

            'PARAMETRIC EXPERIMENT RECOMPUTATION',

            timeout=60
        )

        second=summary()

        assert second['inputHash']==first['inputHash']

        assert second['fingerprint']!=first['fingerprint']

        assert second['sweep']==expected_sweep

        assert len(c.responses)==before_requests

        assert c.ev('AGUX.state()')==state

        print('FROZEN INPUT RETAINED: PASS')

        print('NEW HISTORY API CALLS FOR EXPERIMENT: 0')

        q.click(c,'.h60-save')

        q.wait(

            c,

            "document.querySelector('.h60-panel')"

            "?.dataset.archived==='true'",

            'PERSISTENT SYNTHETIC EXPERIMENT',

            timeout=60
        )

        q.click(c,'.h60-save')

        q.wait(

            c,

            "document.querySelector('.h60-message')"

            "?.innerText.includes('Υπάρχει ήδη')",

            'EXPERIMENT ARCHIVE DEDUPLICATION',

            timeout=60
        )

        q.wait(

            c,

            "document.querySelectorAll("

            "'.h60-history-select option').length===1",

            'SINGLE IMMUTABLE EXPERIMENT ARCHIVE'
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

                'LABORATORY CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(state,mode=mode)

        assert summary()==second

        print('LABORATORY CONTEXT RETENTION: PASS')

        q.click(c,'.ux01-close')

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?atlas60alab=1'}
        )

        q.wait(

            c,

            "document.readyState==='complete'"

            "&&!!document.querySelector('.ux06-resume')"

            "&&!document.querySelector('.ux06-resume').disabled",

            'LABORATORY RESUME CONTROL'
        )

        q.click(c,'.ux06-resume')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h60-panel')",

            'LABORATORY AFTER RELOAD'
        )

        c.ev(

            "document.querySelector('.h60-panel')"

            ".open=true;true"
        )

        q.click(c,'.h60-history-button')

        q.wait(

            c,

            "document.querySelectorAll("

            "'.h60-history-select option').length===1",

            'PERSISTENT SYNTHETIC CATALOG'
        )

        q.click(c,'.h60-load')

        q.wait(

            c,

            "document.querySelector('.h60-panel')"

            "?.dataset.ready==='true'"

            "&&document.querySelector('.h60-panel')"

            ".dataset.archived==='true'",

            'REVALIDATED EXPERIMENT ARCHIVE',

            timeout=60
        )

        assert summary()==second

        assert c.ev('AGUX.state()')==state

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses if x['status']>=400

        ],c.responses

        print('EXACT EXPERIMENT RESTORE: PASS')

        print('SYNTHETIC ARCHIVE SHA256 VALIDATION: PASS')

        print('HISTORICAL CONTEXT UNCHANGED: PASS')

        print('EXPERIMENT INPUT SHA256:',second['inputHash'])

        print('EXPERIMENT SHA256:',second['fingerprint'])

        q.click(c,'.ux01-close')

        print('ATLAS 6.0A BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60a


def verify_only():

    old,q50e,q50d,chain,baseline=load_qa()

    q05,inner,q43,q=q50e.qa_parts(chain)

    manifest=read_manifest('60a')

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,q50e,q50d,chain)

    q.browser_qa()

    print('STANDALONE 6.0A QA: PASS')


def main():

    print('=== ATLAS 6.0A COMPUTATIONAL HISTORICAL LABORATORY ===')

    old,q50e,q50d,chain,baseline=load_qa()

    q05,inner,q43,q=q50e.qa_parts(chain)

    originals={}

    for name,digest in baseline['source_hashes'].items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    q05.protected(q43,baseline)

    # Restart using the existing certified server helper
    # only if the local Atlas port is free.

    with socket.socket() as sock:

        sock.settimeout(1)

        running=sock.connect_ex(

            ('127.0.0.1',8765)

        )==0

    if not running:

        print('ATLAS SERVER STOPPED: STARTING')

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

    tests=q05.regression_tests(

        inner[2],inner[5],inner[6]
    )

    before={

        name:q.get(p)

        for name,p in tests.items()
    }

    print('CERTIFIED 5.0F BASELINE: PASS')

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

    print('VERIFIED BACKUP:',backup)

    node=shutil.which('node')

    assert node,'Node.js not found'

    candidate=backup/'candidate60a.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run(

        [node,'--check',str(candidate)],check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    core=(

        source[a:b]

        +"const h54Json=x=>JSON.stringify(h50Canonical(x));\n"

        +JS[:JS.index('let h60DB')]
    )

    test_path=backup/'test60a.js'

    test_path.write_text(

        core+'\n'+TEST,encoding='utf-8'
    )

    subprocess.run([node,str(test_path)],check=True)

    permanent=ROOT/'qa'/'atlas60a_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60a_manifest.json'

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

        prepare_browser(old,q50e,q50d,chain)

        q.browser_qa()

        regression()

        q05.protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==new.get(

                name,blob
            )

        q.atomic_write(

            permanent,Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='6.0A',

            previous_version='5.0F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in originals
            },

            database_hashes=baseline['database_hashes'],

            computational_laboratory_foundation=True,

            frozen_historical_input=True,

            synthetic_world_isolation=True,

            deterministic_node_removal=True,

            exhaustive_single_node_sensitivity=True,

            fixed_original_pair_denominator=True,

            endpoint_loss_separated_from_fragmentation=True,

            independent_python_algorithm_validation=True,

            experiment_input_fingerprint=True,

            experiment_output_fingerprint=True,

            persistent_synthetic_archive=True,

            archive_deduplication=True,

            archive_reproduction_after_reload=True,

            parameter_changes_without_history_api_calls=True,

            historical_claim_provenance=True,

            full_source_bytes_in_archive=False,

            max_network_nodes=80,

            max_archives_per_scope=20,

            capital_concentration_lab=False,

            financial_simulation=False,

            input_output_simulation=False,

            macroeconomic_simulation=False,

            causal_identification=False,

            economic_loss_estimation=False,

            independently_reviewed_historical_cases=False,

            full_wcag_audit=False,

            human_ux_validation=False,

            automatic_claim_creation=False,

            historical_verification=False
        )

        q.atomic_write(

            manifest_path,

            json.dumps(

                report,ensure_ascii=False,indent=2

            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT 6.0A QA:',permanent)

        print('HISTORICAL LABORATORY MANIFEST: PASS')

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

        print('CERTIFIED 5.0F RESTORED: PASS')

        raise

    print('ATLAS 6.0A: CERTIFIED')

    print('COMPUTATIONAL LABORATORY FOUNDATION: ENABLED')
    print('FROZEN HISTORICAL SNAPSHOTS: ENABLED')
    print('SYNTHETIC EXPERIMENT WORLD: ISOLATED')
    print('PARAMETRIC NODE REMOVAL: ENABLED')
    print('EXHAUSTIVE SINGLE NODE SENSITIVITY: ENABLED')
    print('INDEPENDENT PYTHON REPRODUCTION: PASS')
    print('PERSISTENT EXPERIMENT ARCHIVES: ENABLED')
    print('REPRODUCIBLE EXPERIMENT EXPORT: ENABLED')
    print('HISTORICAL PROVENANCE: PRESERVED')
    print('CAUSAL HISTORICAL INFERENCE: DISABLED')
    print('AUTOMATIC CLAIM CREATION: DISABLED')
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