from pathlib import Path
from datetime import datetime
import hashlib,json,sys
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

JS=r'''

/* ATLAS 5.0F INTEGRATED RESEARCH INTELLIGENCE */

async function h55Pages(fetch,p,limit,guard,complete=true){

    const first=await fetch({...p,offset:0});

    guard();

    if(!Number.isInteger(first.total)||first.total<0)

        throw Error('Invalid total');

    if(complete&&first.total>limit)

        throw Error('Scope exceeds '+limit);

    const count=Math.min(first.total,limit),rows=[];

    for(let offset=0;offset<count;offset+=25){

        const page=offset===0

            ?first

            :await fetch({...p,offset});

        guard();

        if(

            page.total!==first.total

            ||!Array.isArray(page.rows)

            ||(first.fingerprint&&

                page.fingerprint!==first.fingerprint)

        )throw Error('Page scope changed');

        if(p.id&&page.node&&page.node.id!==p.id)

            throw Error('Entity mismatch');

        if(page.rows.length!==Math.min(25,count-offset))

            throw Error('Incomplete page');

        rows.push(...page.rows);
    }

    const last=await fetch({...p,offset:0});

    guard();

    if(h54Json(last)!==h54Json(first))

        throw Error('Initial page changed');

    return {first,rows};
}


async function h55Collect(fetch,scope,preset,o,guard){

    if(

        scope.world!=='historical'

        ||!scope.id

        ||!['','accepted'].includes(o.review)

    )throw Error('Invalid scope');

    const p={

        id:scope.id,

        year:scope.year,

        category:scope.category,

        offset:0
    };

    const initial=await fetch({

        ...p,mode:'ux04_context'
    });

    guard();

    const a=await h55Pages(

        fetch,

        {...p,mode:'ux02_context'},

        500,guard
    );

    if(

        a.first.total!==initial.total

        ||a.first.node.id!==scope.id

        ||initial.node.id!==scope.id

    )throw Error('Synthesis scope changed');

    const final=await fetch({

        ...p,mode:'ux04_context'
    });

    guard();

    if(final.desk.fingerprint!==initial.desk.fingerprint)

        throw Error('Desk scope changed');

    const syn=await h50Build(

        scope,initial.desk,a.rows
    );

    guard();

    const plan=await h53Build(syn,preset);

    guard();

    const t={

        mode:'temporal_discovery',

        id:scope.id,

        when:scope.year,

        layer:scope.category,

        review:o.review
    };

    const b=await h55Pages(fetch,t,500,guard);

    for(const k of ['id','when','layer','review']){

        if(b.first.definition[k]!==t[k])

            throw Error('Hypothesis scope changed');
    }

    const hyp=await h51Build(b.first,b.rows);

    guard();

    const counters=[];

    if(o.counter&&hyp.candidates.length){

        const h=o.hid

            ?hyp.candidates.find(x=>x.id===o.hid)

            :hyp.candidates[0];

        if(!h)

            throw Error(

                'Selected hypothesis no longer belongs to this scope'
            );

        const scans=[];

        for(const id of [h.seed.id,h.target.id]){

            const z=await h55Pages(

                fetch,

                {

                    mode:'ux02_context',

                    id,year:'',category:''
                },

                200,guard,false
            );

            if(z.first.node.id!==id)

                throw Error('Counter scan entity mismatch');

            scans.push({

                id,

                total:z.first.total,

                limit:200,

                rows:z.rows
            });
        }

        const structured=h52Classify(h,scans);

        const searches=[];

        const q=o.q.trim()||h.seed.label.slice(0,120);

        const other=o.other.trim()||h.target.label.slice(0,120);

        const rival=o.rival.trim();

        const valid=v=>

            v.length<=120&&/[\p{L}\p{N}]/u.test(v);

        if(!valid(q)||!valid(other)||(rival&&!valid(rival)))

            throw Error('Invalid evidence phrase');

        for(const [kind,term] of [

            ['context',other],

            ['alternative',rival]
        ]){

            if(!term)continue;

            const args={

                mode:'primary_evidence_discovery',

                id:h.seed.id,

                q,

                other:term,

                scope:'all',

                offset:0
            };

            const response=await fetch(args);

            guard();

            if(

                response.definition.id!==args.id

                ||response.definition.q!==q

                ||response.definition.other!==term

            )throw Error('Evidence scope mismatch');

            searches.push({kind,response});
        }

        const payload={

            method:'5.0C',

            parent_fingerprint:hyp.fingerprint,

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

        guard();

        counters.push({result,reviews:{}});

    }else if(o.counter&&o.hid){

        throw Error('Selected hypothesis unavailable');
    }

    return {syn,plan,hyp,counters};
}


function h55Extend(spec,plan,journals){

    if(journals.length!==plan.tasks.length)

        throw Error('Missing task journals');

    const nodes=[...spec.nodes];

    const roots=[...spec.roots];

    const ids=new Set(nodes.map(n=>n.id));

    const deps=[];

    for(let i=0;i<plan.tasks.length;i++){

        const t=plan.tasks[i],j=journals[i];

        const dep=h54Id('task',t.id);

        const id=h54Id('task_journal',t.id);

        if(

            !ids.has(dep)

            ||ids.has(id)

            ||j.task_id!==t.id

            ||j.input!==t.input

            ||j.world!==plan.scope.world

        )throw Error('Journal dependency mismatch');

        nodes.push({

            id,

            kind:'task_journal',

            value:j,

            deps:[dep]
        });

        ids.add(id);

        deps.push(id);
    }

    const id=h54Id('task_progress');

    const parent=h54Id('research_plan');

    if(

        ids.has(id)

        ||!ids.has(parent)

        ||nodes.length+1>10000

    )throw Error('Invalid progress root');

    nodes.push({

        id,

        kind:'task_progress',

        value:{

            method:'5.0F',

            task_total:journals.length
        },

        deps:[parent,...deps].sort(h54Order)
    });

    roots.push(id);

    return {

        scope:{

            ...spec.scope,

            workflow:'5.0F'
        },

        nodes,

        roots
    };
}


async function h55Prepare(bundle,guard){

    const b=clone(bundle);

    const journals=[];

    for(const task of b.plan.tasks){

        journals.push(await h53Journal(task));

        guard();
    }

    function spec(){

        return h55Extend(

            h54Specs(

                b.syn,b.plan,b.hyp,b.counters
            ),

            b.plan,journals
        );
    }

    let definition=spec();

    const key=await h50Hash(definition.scope);

    const prior=await h54Read(key);

    guard();

    const oldNodes=new Map(

        (prior.version?.graph.nodes||[])

            .map(n=>[n.id,n])
    );

    // Reuse researcher reviews only when bound to
    // the identical counterevidence result.

    for(const item of b.counters){

        const v=item.result;

        const hid=v.hypothesis.id;

        const old=oldNodes.get(

            h54Id('counterevidence',hid)
        );

        const reviews=oldNodes.get(

            h54Id('researcher_reviews',hid)
        );

        if(old?.value.fingerprint===v.fingerprint){

            Object.assign(

                item.reviews,

                clone(reviews?.value||{})
            );
        }

        const live=h52Cache.get(

            b.hyp.fingerprint+':'+hid
        );

        if(live?.result?.fingerprint===v.fingerprint){

            Object.assign(

                item.reviews,

                clone(live.reviews||{})
            );
        }
    }

    definition=spec();

    const result=await h54Build(

        definition,

        prior.version?.graph||null
    );

    guard();

    return {

        bundle:b,

        journals,

        result,

        prior:prior.head,

        key,

        archived:null
    };
}


const h55Cache=new Map();

function h55Panel(host,d,s){

    const scope=h50Scope(s);

    const key=h54Json(scope);

    const preset=d.profile?.preset||'generic';

    const box=E('details',null,'h55-panel');

    box.append(

        E('summary','Ενιαία ιστορική έρευνα'),

        E('p',

            'Σύνθεση, υποθέσεις, ερευνητικές εργασίες '+

            'και τεκμήρια σε μία διαδικασία.'),

        E('small',

            'Η διαδικασία εξετάζει την επιλεγμένη οντότητα '+

            'και όχι ολόκληρη την ιστορική βάση. '+

            'Οι υποθέσεις παραμένουν διακριτές από τα γεγονότα.')
    );

    host.append(box);

    if(

        s.world!=='historical'

        ||!['','family','ownership','roles','finance',

            'institutions','other'].includes(s.facet)

    ){

        box.append(E(

            'p',

            'Η θεματική δεν υποστηρίζεται ακόμη '+

            'από όλες τις μηχανές.'
        ));

        return;
    }

    if(!h55Cache.has(key)){

        if(h55Cache.size>=6)

            h55Cache.delete(h55Cache.keys().next().value);

        h55Cache.set(key,{

            options:{

                review:'',

                counter:true,

                hid:'',

                q:'',

                other:'',

                rival:''
            },

            candidates:[],

            current:null
        });
    }

    const model=h55Cache.get(key);

    const controls=E('div',null,'h55-controls');

    const review=options([

        ['','Όλες οι επιλέξιμες σχέσεις'],

        ['accepted','Μόνο αποδεκτές σχέσεις']

    ],'Εύρος παραγωγής υποθέσεων');

    review.className='h55-review';

    review.value=model.options.review;

    const counter=E('input');

    counter.type='checkbox';

    counter.className='h55-counter';

    counter.checked=model.options.counter;

    const counterLabel=E('label');

    counterLabel.append(

        counter,

        E('span','Αναζήτηση αντίθετων τεκμηρίων')
    );

    const hypothesis=E('select');

    hypothesis.className='h55-hypothesis';

    hypothesis.setAttribute(

        'aria-label','Υπόθεση προς διερεύνηση'
    );

    function populate(){

        hypothesis.replaceChildren();

        const auto=E(

            'option',

            'Πρώτη επιλέξιμη υπόθεση στο μοντέλο'
        );

        auto.value='';

        hypothesis.append(auto);

        for(const h of model.candidates){

            const o=E(

                'option',

                h.middle.label+' — '+h.target.label
            );

            o.value=h.id;

            hypothesis.append(o);
        }

        hypothesis.value=model.options.hid||'';
    }

    populate();

    function field(cls,label,value){

        const e=E('input');

        e.className=cls;

        e.maxLength=120;

        e.placeholder=label;

        e.value=value;

        e.setAttribute('aria-label',label);

        return e;
    }

    const phrase=field(

        'h55-phrase',

        'Κύρια φράση (αυτόματη αν είναι κενή)',

        model.options.q
    );

    const other=field(

        'h55-other',

        'Δεύτερη φράση (αυτόματη αν είναι κενή)',

        model.options.other
    );

    const rival=field(

        'h55-rival',

        'Προαιρετική εναλλακτική αναζήτηση',

        model.options.rival
    );

    const message=E('p',null,'h55-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h55-output');

    let serial=0;

    function guard(token){

        if(

            token!==serial

            ||!box.isConnected

            ||!dialog.open

            ||h54Json(h50Scope(S.get()))!==key

        )throw Error('Research context changed');
    }

    function readOptions(){

        return {

            review:review.value,

            counter:counter.checked,

            hid:hypothesis.value,

            q:phrase.value,

            other:other.value,

            rival:rival.value
        };
    }

    function clear(){

        serial++;

        model.options=readOptions();

        model.current=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archivedSeq;

        box.dataset.ready='false';
    }

    for(const e of [review,counter,hypothesis])

        e.addEventListener('change',clear);

    for(const e of [phrase,other,rival])

        e.addEventListener('input',clear);

    function show(current){

        output.replaceChildren();

        const b=current.bundle;

        const graph=current.result.graph;

        const impact=current.result.impact;

        const counts={};

        for(const n of graph.nodes)

            counts[n.kind]=(counts[n.kind]||0)+1;

        box.dataset.fingerprint=graph.fingerprint;

        box.dataset.counts=JSON.stringify(counts);

        box.dataset.changed=JSON.stringify(impact.changed);

        box.dataset.reused=String(impact.reused.length);

        box.dataset.ready='true';

        delete box.dataset.archivedSeq;

        if(current.archived){

            box.dataset.archivedSeq=

                String(current.archived.seq);
        }

        const overview=E('div',null,'h55-metrics');

        for(const [label,value] of [

            ['Καταχωρίσεις',b.syn.claim_total],

            ['Υποθέσεις',b.hyp.candidates.length],

            ['Εργασίες',b.plan.tasks.length],

            ['Κόμβοι εξάρτησης',graph.nodes.length]
        ]){

            const metric=E('article');

            metric.append(

                E('strong',String(value)),

                E('span',label)
            );

            overview.append(metric);
        }

        output.append(

            overview,

            E('p',

                b.hyp.paths.length+

                ' εξετασμένες χρονικές διαδρομές.'),

            E('p',

                impact.added.length+' νέοι · '+

                impact.changed.length+' τροποποιημένοι · '+

                impact.removed.length+' αφαιρεθέντες · '+

                impact.reused.length+' αμετάβλητοι κόμβοι.'),

            E('small',

                'Η επιλογή αποδεκτών σχέσεων αφορά '+

                'τις υποθέσεις. Η σύνθεση διατηρεί '+

                'τις αρχικές αξιολογήσεις των καταχωρίσεων.')
        );

        if(b.hyp.structural_truncated){

            output.append(E(

                'strong',

                'Η δομική αναζήτηση έχει περιορισμένη κάλυψη.'
            ));
        }

        const synthesis=E('details');

        synthesis.append(E(

            'summary','Θεματικές ενότητες σύνθεσης'
        ));

        for(const section of b.syn.sections){

            synthesis.append(E(

                'p',

                (cats[section.category]||section.category)+

                ' · '+section.records.length
            ));
        }

        const hypotheses=E('details');

        hypotheses.append(E(

            'summary',

            'Ερευνητικές υποθέσεις ('+

            b.hyp.candidates.length+')'
        ));

        for(const h of b.hyp.candidates){

            const row=E('article',null,'h55-candidate');

            row.dataset.hypothesisId=h.id;

            row.append(

                E('strong',

                    h.seed.label+' — '+

                    h.middle.label+' — '+h.target.label),

                E('p',h.temporal_status),

                E('small',

                    'Μη αξιολογημένη ερευνητική υπόθεση'),

                E('p',

                    'Εναλλακτική εξήγηση: δύο ανεξάρτητες '+

                    'σχέσεις χωρίς κοινή δραστηριότητα.')
            );

            for(const r of [h.example.left,h.example.right]){

                row.append(E('small','Claim ID: '+r.id));

                if(r.pk!=null)

                    row.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));

                if(r.url)row.append(urlLink(r.url));

                for(const p of r.pages||[])

                    row.append(pageButton(p));
            }

            hypotheses.append(row);
        }

        output.append(synthesis,hypotheses);

        const tasks=E('details',null,'h55-tasks');

        tasks.append(E(

            'summary','Ερευνητικό πρόγραμμα και πρόοδος'
        ));

        for(let i=0;i<b.plan.tasks.length;i++){

            const task=b.plan.tasks[i];

            const journal=current.journals[i];

            const latest=journal.events.at(-1);

            const card=E('article',null,'h55-task');

            card.dataset.taskId=task.id;

            card.dataset.revisions=String(

                journal.events.length
            );

            card.append(

                E('strong',task.title),

                E('p',

                    (cats[task.category]||task.category)+

                    ' · '+task.claim_ids.length+

                    ' καταχωρίσεις · P='+task.priority),

                E('small',

                    'Κατάσταση: '+

                    (latest?.state||'planned')+

                    ' · Αναθεωρήσεις: '+journal.events.length)
            );

            const state=options([

                ['planned','Προς διερεύνηση'],

                ['in_progress','Σε εξέλιξη'],

                ['investigated','Εξετάστηκε'],

                ['deferred','Αναβλήθηκε']

            ],'Κατάσταση εργασίας');

            state.className='h55-task-state';

            state.value=latest?.state||'planned';

            const note=E('textarea');

            note.maxLength=1000;

            note.placeholder='Αιτιολόγηση προόδου';

            note.setAttribute(

                'aria-label','Αιτιολόγηση προόδου'
            );

            card.append(

                state,note,

                B(

                    'Αποθήκευση προόδου και ενημέρωση γράφου',

                    async()=>{

                        if(model.current!==current)

                            throw Error('Stale research result');

                        const token=++serial;

                        guard(token);

                        await h53Journal(

                            task,state.value,note.value
                        );

                        guard(token);

                        const next=await h55Prepare(

                            b,()=>guard(token)
                        );

                        guard(token);

                        model.current=next;

                        show(next);

                        message.textContent=

                            'Η πρόοδος αποθηκεύτηκε. '+

                            'Ο γράφος ενημερώθηκε χωρίς '+

                            'νέα ιστορική αναζήτηση.';
                    },

                    'h55-task-save'
                )
            );

            tasks.append(card);
        }

        output.append(tasks);

        for(const item of b.counters){

            const evidence=E('details',null,'h55-evidence');

            evidence.append(E(

                'summary',

                'Τεκμήρια για '+

                item.result.hypothesis.target.label
            ));

            for(const hit of item.result.structured){

                const r=hit.record;

                evidence.append(

                    E('p',hit.kind+' · '+claimText(r)),

                    E('small',r.id)
                );

                if(r.pk!=null)

                    evidence.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));
            }

            for(const branch of item.result.searches){

                const group=E(

                    'section',null,'h55-branch'
                );

                group.dataset.branch=branch.kind;

                group.dataset.total=String(

                    branch.response.total
                );

                group.append(

                    E('h4',branch.kind),

                    E('p',

                        branch.response.definition.q+

                        ' / '+branch.response.definition.other),

                    E('p',

                        branch.response.rows.length+' από '+

                        branch.response.total+' σελίδες')
                );

                for(const r of branch.response.rows){

                    const btn=B(

                        'Σελίδα '+r.page+' · '+r.snippet,

                        ()=>{

                            if(model.current!==current)

                                throw Error('Stale result');

                            S.raw({

                                ...r,

                                definition:

                                    branch.response.definition,

                                entityLabel:d.node.label
                            });

                            return render();
                        },

                        'h55-source'
                    );

                    btn.dataset.sha256=r.sha256;

                    btn.dataset.page=String(r.page);

                    btn.dataset.bodyHash=r.body_hash;

                    group.append(btn);
                }

                evidence.append(group);
            }

            evidence.append(E(

                'small',

                'Οι σελίδες είναι υποψήφια τεκμήρια, '+

                'όχι αυτόματα επαληθευμένες αντιφάσεις.'
            ));

            output.append(evidence);
        }

        output.append(

            E('small',

                'SHA-256: '+graph.fingerprint),

            E('small',

                'Αποθηκευμένο ερευνητικό στιγμιότυπο, '+

                'όχι ενιαία συναλλαγή ιστορικής βάσης. '+

                'Η ενημέρωση προόδου δεν επανελέγχει πηγές.'),

            B(

                'Αρχειοθέτηση ενιαίου φακέλου',

                async()=>{

                    if(model.current!==current)

                        throw Error('Stale research result');

                    const token=++serial;

                    guard(token);

                    const saved=await h54Save(

                        current.result,current.prior
                    );

                    const stored=await h54Read(

                        saved.key,saved.seq
                    );

                    guard(token);

                    if(

                        stored.version.graph.fingerprint

                            !==graph.fingerprint

                    )throw Error('Archived graph mismatch');

                    current.prior=stored.head;

                    current.archived=saved;

                    show(current);

                    message.textContent=

                        'Αρχειοθετημένη έκδοση '+saved.seq+

                        (saved.reused

                            ?' · Δεν δημιουργήθηκε διπλότυπο.'

                            :' · Νέα έκδοση.');
                },

                'h55-archive'
            ),

            B(

                'Εξαγωγή ενιαίου ερευνητικού φακέλου',

                async()=>{

                    await h54Validate(graph);

                    const payload={

                        schema:'atlas-research-intelligence-v55',

                        bundle:b,

                        journals:current.journals,

                        graph,

                        archived:current.archived,

                        historical_verification:false,

                        full_source_bytes_included:false
                    };

                    h50Download({

                        ...payload,

                        fingerprint:await h50Hash(payload)
                    });
                },

                'h55-export'
            )
        );
    }

    async function run(){

        clear();

        const token=serial;

        const o=model.options;

        message.textContent='Εκτέλεση ενιαίας έρευνας…';

        try{

            const bundle=await h55Collect(

                async p=>{

                    guard(token);

                    message.textContent=

                        'Ανάκτηση: '+p.mode+

                        ' · '+(p.offset||0);

                    return req(p);
                },

                scope,preset,o,

                ()=>guard(token)
            );

            const current=await h55Prepare(

                bundle,()=>guard(token)
            );

            guard(token);

            model.candidates=bundle.hyp.candidates;

            populate();

            model.current=current;

            show(current);

            message.textContent=

                'Η ενιαία ιστορική έρευνα ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    controls.append(

        review,counterLabel,hypothesis,

        phrase,other,rival
    );

    box.append(

        controls,

        B(

            'Εκτέλεση ενιαίας ιστορικής έρευνας',

            run,

            'h55-run'
        ),

        message,output
    );

    if(model.current)show(model.current);
}

'''

CSS=r'''

/* ATLAS 5.0F */

.h55-panel{
    padding:20px;
    margin:20px 0;
    border:1px solid #d6ded5;
    border-left:5px solid #185a4c;
    background:#fffefa;
    border-radius:8px;
    overflow-wrap:anywhere;
}

.h55-panel>summary{
    font:26px Georgia,serif;
    color:#185a4c;
    cursor:pointer;
    padding:12px 0;
}

.h55-controls{
    display:flex;
    flex-wrap:wrap;
    gap:10px;
    margin:14px 0;
}

.h55-controls>*{
    flex:1 1 200px;
    min-width:0;
    max-width:100%;
}

.h55-controls label{
    display:flex;
    align-items:center;
    gap:8px;
}

.h55-metrics{
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(min(100%,140px),1fr));
    gap:10px;
    margin:20px 0;
}

.h55-metrics article{
    background:#f4f4ee;
    border:1px solid #d6ded5;
    padding:14px;
    border-radius:6px;
}

.h55-metrics strong{
    display:block;
    font:34px Georgia,serif;
    color:#185a4c;
}

.h55-metrics span{
    font-size:14px;
    color:#52645d;
}

.h55-output details{
    padding:12px;
    margin:10px 0;
    border:1px solid #d6ded5;
    border-radius:5px;
}

.h55-output summary{
    font:19px Georgia,serif;
    cursor:pointer;
}

.h55-task,.h55-candidate,.h55-branch{
    padding:12px;
    margin:12px 0;
    border-bottom:1px solid #d6ded5;
}

.h55-task textarea{
    display:block;
    box-sizing:border-box;
    width:100%;
    min-height:80px;
    margin:10px 0;
}

.h55-source{
    display:block;
    width:100%;
    text-align:left;
}

.h55-panel small{
    display:block;
    line-height:1.6;
    margin:8px 0;
}

.h55-panel button{
    margin:5px 3px;
    max-width:100%;
    white-space:normal;
}

.h55-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

TEST=r"""

const assert=require('node:assert/strict');

const h54Json=x=>JSON.stringify(x);

const h50Hash=async x=>JSON.stringify(x);

const h50Build=async(scope,desk,rows)=>({scope,rows});

const h53Build=async(s,p)=>({scope:s.scope,preset:p});

const h51Build=async(f,rows)=>({

    fingerprint:'h',candidates:rows
});

const h52Classify=()=>[];

const scope={

    world:'historical',id:'a',year:'',category:''
};

const h={

    id:'h',

    seed:{id:'a',label:'A'},

    target:{id:'b',label:'B'}
};

const fetch=async p=>{

    if(p.mode==='ux04_context')

        return {

            node:{id:p.id},

            total:1,

            desk:{fingerprint:'d'}
        };

    if(p.mode==='ux02_context')

        return {

            node:{id:p.id},

            total:1,

            rows:[{id:p.id}]
        };

    if(p.mode==='temporal_discovery')

        return {

            definition:{

                id:p.id,

                when:p.when,

                layer:p.layer,

                review:p.review
            },

            total:1,

            rows:[h],

            fingerprint:'t'
        };

    if(p.mode==='primary_evidence_discovery')

        return {

            definition:{

                id:p.id,q:p.q,other:p.other
            },

            total:0,

            rows:[]
        };

    throw Error('unknown');
};

const h54Id=(...x)=>JSON.stringify(x);

const h54Order=(a,b)=>a<b?-1:a>b?1:0;

(async()=>{

    const o={

        review:'',

        counter:true,

        hid:'',

        q:'',

        other:'',

        rival:'loan'
    };

    let n=0;

    const guard=()=>{n++};

    const r=await h55Collect(

        fetch,scope,'bank',o,guard
    );

    assert.equal(r.syn.rows.length,1);

    assert.equal(r.counters.length,1);

    assert.equal(r.counters[0].result.searches.length,2);

    assert.equal(

        r.counters[0].result.searches[0]

            .response.definition.other,'B'
    );

    assert(n>10);

    assert.equal(

        (await h55Collect(

            fetch,scope,'bank',

            {...o,counter:false},guard

        )).counters.length,0
    );

    await assert.rejects(

        h55Collect(

            fetch,scope,'bank',{...o,hid:'wrong'},guard
        )
    );

    await assert.rejects(

        h55Collect(

            fetch,{...scope,world:'synthetic'},

            'bank',o,guard
        )
    );

    await assert.rejects(

        h55Pages(

            async()=>({total:501,rows:[]}),

            {},500,guard
        )
    );

    await assert.rejects(

        h55Pages(

            async()=>({total:1,rows:[]}),

            {},500,guard
        )
    );

    let calls=0;

    await assert.rejects(

        h55Pages(

            async()=>({

                total:1,rows:[{id:++calls}]
            }),

            {},500,guard
        )
    );

    await assert.rejects(

        h55Collect(

            fetch,scope,'bank',o,

            ()=>{throw Error('cancelled')}
        )
    );

    console.log('WORKFLOW CORE MOCK TESTS: 12/12 PASS');

    const plan={

        scope,

        tasks:[{id:'a',input:'v'}]
    };

    const spec={

        scope:{base:scope},

        nodes:[

            {id:h54Id('task','a')},

            {id:h54Id('research_plan')}
        ],

        roots:[h54Id('research_plan')]
    };

    const j={

        task_id:'a',

        input:'v',

        world:'historical',

        events:[]
    };

    const out=h55Extend(spec,plan,[j]);

    assert.equal(out.nodes.length,4);

    assert.equal(out.roots.length,2);

    assert.equal(spec.nodes.length,2);

    assert.equal(out.scope.workflow,'5.0F');

    assert.throws(

        ()=>h55Extend(spec,plan,[{...j,input:'bad'}])
    );

    assert.throws(()=>h55Extend(spec,plan,[]));

    console.log('TASK JOURNAL DEPENDENCIES: 6/6 PASS');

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

    baseline=read_manifest('50e')

    parent=read_manifest('50d')

    assert baseline['version']=='5.0E'

    assert parent['version']=='5.0D'

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    assert parent['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':

            '0537818878be9fcd7ccba61c1b966d0752ff56dc0d32a2b1f21a4b481e7de7bd',

        'web/style.css':

            'aa157b7e134f03235e0d9d9ff40dfb82cee8cfeb5fafc8a54ea6295c3b6047c6'
    })

    assert baseline['source_hashes']==trusted

    assert baseline['database_hashes']==parent['database_hashes']

    path=ROOT/'qa'/'atlas50e_standalone.py'

    spec=importlib.util.spec_from_file_location(

        'atlas50e_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q50d,chain,b50d=old.load_qa()

    assert b50d==parent

    print('CERTIFIED 5.0E MANIFEST CHAIN: PASS')

    return old,q50d,chain,baseline


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,JS+'\n'+anchor,1
    )

    anchor='h54Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+'\n    h55Panel(box,d,s);',

        1
    )

    return source[:a]+section+source[b:]


def prepare_browser(old,q50d,chain):

    q05,inner,q43,q=old.qa_parts(chain)

    old.prepare_browser(q50d,chain)

    previous=q.qa_namespace['run_browser']

    def run50f(c):

        previous(c)

        print('=== ATLAS 5.0F BROWSER QA ===')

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

            'INTEGRATED RESEARCH ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h55-panel')",

            'INTEGRATED RESEARCH WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        c.ev("""

            (()=>{

                const box=document.querySelector('.h55-panel');

                box.open=true;

                box.querySelector('.h55-counter').checked=true;

                for(const [selector,value] of [

                    ['.h55-phrase','NIBID'],

                    ['.h55-other','Bank'],

                    ['.h55-rival','loan']

                ]){

                    const e=box.querySelector(selector);

                    e.value=value;

                    e.dispatchEvent(new Event('input'));
                }

                return true;
            })()

        """)

        q.click(c,'.h55-run')

        try:

            q.wait(

                c,

                "document.querySelector('.h55-panel')"

                "?.dataset.ready==='true'",

                'COMPLETE INTEGRATED RESEARCH',

                timeout=180
            )

        except AssertionError:

            print('WORKFLOW STATUS:',c.ev(

                "document.querySelector('.h55-message')"

                "?.innerText"
            ))

            raise

        def summary():

            return c.ev("""

                (()=>{

                    const e=document.querySelector('.h55-panel');

                    return {

                        fingerprint:e.dataset.fingerprint,

                        counts:JSON.parse(e.dataset.counts),

                        changed:JSON.parse(e.dataset.changed),

                        reused:Number(e.dataset.reused),

                        archived:Number(e.dataset.archivedSeq||0)
                    };
                })()

            """)

        first=summary()

        assert first['counts']['claim']==197

        assert first['counts']['hypothesis']==15

        assert first['counts']['path']==126

        assert first['counts']['task']==5

        assert first['counts']['task_journal']==5

        assert first['counts']['task_progress']==1

        assert first['counts']['counterevidence']==1

        assert first['counts']['page_search']==2

        assert c.ev('AGUX.state()')==state

        print('SINGLE ACTION RESEARCH PIPELINE: PASS')

        print('ALL FIVE RESEARCH OUTPUT ROOTS: PASS')

        print('REAL GRAPH COUNTS:',json.dumps(first['counts']))

        branches=c.ev("""

            Array.from(

                document.querySelectorAll('.h55-branch')

            ).map(e=>({

                kind:e.dataset.branch,

                total:Number(e.dataset.total),

                rows:Array.from(

                    e.querySelectorAll('.h55-source')

                ).map(x=>({

                    sha256:x.dataset.sha256,

                    page:Number(x.dataset.page),

                    body_hash:x.dataset.bodyHash
                }))
            }))

        """)

        assert len(branches)==2

        for branch in branches:

            term={

                'context':'Bank',

                'alternative':'loan'

            }[branch['kind']]

            expected=q.get(dict(

                mode='primary_evidence_discovery',

                id=NIBID,

                q='NIBID',

                other=term,

                scope='all',

                offset='0'
            ))

            assert branch['total']==expected['total']

            assert branch['rows']==[

                {k:r[k] for k in (

                    'sha256','page','body_hash'

                )}

                for r in expected['rows']
            ]

        print('EXACT INTEGRATED EVIDENCE RETRIEVAL: PASS')

        q.click(c,'.h55-archive')

        q.wait(

            c,

            "document.querySelector('.h55-panel')"

            "?.dataset.archivedSeq==='1'",

            'FIRST INTEGRATED ARCHIVE',

            timeout=120
        )

        archived=summary()

        assert archived['fingerprint']==first['fingerprint']

        assert archived['archived']==1

        q.click(c,'.h55-archive')

        q.wait(

            c,

            "document.querySelector('.h55-message')"

            "?.innerText.includes('Δεν δημιουργήθηκε διπλότυπο')",

            'INTEGRATED ARCHIVE DEDUPLICATION',

            timeout=120
        )

        assert summary()['archived']==1

        print('INTEGRATED ARCHIVE DEDUPLICATION: PASS')

        c.ev("""

            (()=>{

                const container=document.querySelector(

                    '.h55-tasks'
                );

                container.open=true;

                const task=container.querySelector('.h55-task');

                task.querySelector('.h55-task-state').value=

                    'in_progress';

                task.querySelector('textarea').value=

                    'QA: integrated progress revision';

                return true;
            })()

        """)

        before_requests=len(c.responses)

        q.click(c,'.h55-task-save')

        q.wait(

            c,

            "document.querySelector('.h55-panel')"

            "?.dataset.fingerprint!=="+

            json.dumps(first['fingerprint'])+

            "&&document.querySelector('.h55-message')"

            "?.innerText.includes('χωρίς νέα ιστορική αναζήτηση')",

            'SELECTIVE PROGRESS RECOMPUTATION',

            timeout=120
        )

        second=summary()

        assert sorted(

            json.loads(x)[0]

            for x in second['changed']

        )==[

            'task_journal',

            'task_progress'
        ]

        assert second['reused']==(

            sum(first['counts'].values())-2
        )

        assert len(c.responses)==before_requests

        print('ONLY PROGRESS DEPENDENCIES CHANGED: PASS')

        print('NEW API CALLS FOR PROGRESS UPDATE: 0')

        q.click(c,'.h55-archive')

        q.wait(

            c,

            "document.querySelector('.h55-panel')"

            "?.dataset.archivedSeq==='2'",

            'SECOND INTEGRATED ARCHIVE',

            timeout=120
        )

        assert summary()['fingerprint']==second['fingerprint']

        for mode in ('profile','canvas','desk'):

            q.click(

                c,'.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="+json.dumps(mode),

                'INTEGRATED CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(state,mode=mode)

        assert summary()['fingerprint']==second['fingerprint']

        print('INTEGRATED RESEARCH MODE RETENTION: PASS')

        c.ev("""

            (()=>{

                const box=document.querySelector('.h55-panel');

                box.open=true;

                box.querySelector('.h55-evidence').open=true;

                return true;
            })()

        """)

        raw=c.ev("""

            (()=>{

                const e=document.querySelector('.h55-source');

                return {

                    sha256:e.dataset.sha256,

                    page:Number(e.dataset.page),

                    body_hash:e.dataset.bodyHash
                };
            })()

        """)

        q.click(c,'.h55-source')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().raw?.sha256==="

            +json.dumps(raw['sha256'])+

            "&&AGUX.state().raw?.page==="

            +str(raw['page']),

            'INTEGRATED RESEARCH TO RAW EVIDENCE'
        )

        selected=c.ev('AGUX.state()')

        assert selected['raw']['body_hash']==raw['body_hash']

        assert selected['selected'] is None

        print('EXACT INTEGRATED SOURCE INSPECTOR: PASS')

        print('INTEGRATED GRAPH V1:',first['fingerprint'])

        print('INTEGRATED GRAPH V2:',second['fingerprint'])

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses if x['status']>=400

        ],c.responses

        q.click(c,'.ux01-close')

        print('ATLAS 5.0F BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run50f


def verify_only():

    old,q50d,chain,baseline=load_qa()

    q05,inner,q43,q=old.qa_parts(chain)

    manifest=read_manifest('50f')

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,q50d,chain)

    q.browser_qa()

    print('STANDALONE 5.0F QA: PASS')


def main():

    print('=== ATLAS 5.0F INTEGRATED RESEARCH INTELLIGENCE ===')

    old,q50d,chain,baseline=load_qa()

    q05,inner,q43,q=old.qa_parts(chain)

    server=q.server_identity()

    originals={}

    for name,digest in baseline['source_hashes'].items():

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

    print('CERTIFIED 5.0E BASELINE: PASS')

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

    path=backup/'candidate50f.js'

    path.write_bytes(new['web/app.js'])

    subprocess.run(

        [node,'--check',str(path)],check=True
    )

    path.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    path=backup/'test50f.js'

    path.write_text(

        JS[:JS.index('async function h55Prepare')]+TEST,

        encoding='utf-8'
    )

    subprocess.run([node,str(path)],check=True)

    permanent=ROOT/'qa'/'atlas50f_standalone.py'

    manifest_path=ROOT/'qa'/'atlas50f_manifest.json'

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

        prepare_browser(old,q50d,chain)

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

            version='5.0F',

            previous_version='5.0E',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in originals
            },

            database_hashes=baseline['database_hashes'],

            integrated_research_pipeline=True,

            synthesis_integration=True,

            hypothesis_integration=True,

            counterevidence_integration=True,

            research_plan_integration=True,

            task_journal_graph_dependencies=True,

            selective_progress_recomputation=True,

            progress_update_without_history_api_calls=True,

            versioned_integrated_archive=True,

            integrated_archive_deduplication=True,

            source_inspector_integration=True,

            preserved_mode_context=True,

            source_scope_recheck=True,

            automatic_source_change_monitoring=False,

            selective_historical_engine_execution=False,

            transactional_historical_snapshot=False,

            independently_reviewed_historical_cases=False,

            full_primary_source_byte_closure=False,

            automatic_claim_creation=False,

            historical_verification=False,

            human_ux_validation=False
        )

        q.atomic_write(

            manifest_path,

            json.dumps(

                report,ensure_ascii=False,indent=2

            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT 5.0F QA:',permanent)

        print('RESEARCH INTELLIGENCE MANIFEST: PASS')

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

        print('CERTIFIED 5.0E RESTORED: PASS')

        raise

    print('ATLAS 5.0F: CERTIFIED')

    print('INTEGRATED RESEARCH PIPELINE: ENABLED')
    print('FIVE RESEARCH OUTPUT TYPES: ENABLED')
    print('TASK JOURNAL DEPENDENCY GRAPH: ENABLED')
    print('SELECTIVE PROGRESS RECOMPUTATION: ENABLED')
    print('VERSIONED INTEGRATED RESEARCH ARCHIVE: ENABLED')
    print('INTEGRATED RESEARCH EXPORT: ENABLED')
    print('EXACT PRIMARY EVIDENCE INSPECTOR: ENABLED')
    print('SHARED RESEARCH CONTEXT: PRESERVED')
    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')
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