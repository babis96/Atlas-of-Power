from pathlib import Path
from datetime import datetime
import hashlib,json,sys
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXPECTED={'atlas.py': '5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62',
 'atlas_knowledge.py': '66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7',
 'web/app.js': '4279cd35c58f03ee49ddff15d0fae59ed4e0e3c8eb3f9481341f3e6512024de6',
 'web/index.html': '0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8',
 'web/style.css': '8f715cb51ff3ce366d37bd3bbd1deac6e30b5b2badbc1051f846eec9a84bef05'}

JS=r'''

/* ATLAS 5.0E DEPENDENCY ENGINE */

const h54Id=(kind,...parts)=>JSON.stringify([kind,...parts]);

const h54Order=(a,b)=>a<b?-1:a>b?1:0;

const h54Json=x=>JSON.stringify(h50Canonical(x));

function h54Specs(syn,plan,hyp=null,counters=[]){

    if(
        syn.scope.world!=='historical'
        ||h54Json(syn.scope)!==h54Json(plan.scope)
        ||plan.source_fingerprint!==syn.fingerprint
    )throw Error('Mismatched research scope');

    const nodes=[],ids=new Set(),roots=[];

    function add(kind,parts,value,deps=[]){

        const id=h54Id(kind,...parts);

        deps=[...new Set(deps)].sort(h54Order);

        if(ids.has(id)||deps.some(x=>!ids.has(x)))
            throw Error('Duplicate or missing dependency '+id);

        ids.add(id);

        nodes.push({id,kind,value,deps});

        return id;
    }

    const claimMap=new Map(),sections=[];

    for(const sec of syn.sections){

        const claims=[];

        for(const r of sec.records){

            if(
                claimMap.has(r.id)
                ||r.category!==sec.category
            )throw Error('Duplicate or mismatched claim');

            const ref=add(
                'source_reference',
                [r.id],
                {
                    claim_id:r.id,
                    pk:r.pk??null,
                    url:r.url??null,
                    locator:r.locator??null,
                    pages:r.pages||[]
                }
            );

            const c=add('claim',[r.id],r,[ref]);

            claimMap.set(r.id,c);

            claims.push(c);
        }

        const query=add(
            'section_query',
            [sec.category],
            {
                scope:syn.scope,
                category:sec.category,
                claim_ids:sec.records.map(
                    r=>r.id
                ).sort(h54Order)
            }
        );

        const {records,...summary}=sec;

        sections.push(
            add(
                'section',
                [sec.category],
                summary,
                [query,...claims]
            )
        );
    }

    if(claimMap.size!==syn.claim_total)
        throw Error('Incomplete synthesis');

    const sq=add(
        'synthesis_query',[],
        {
            scope:syn.scope,
            categories:syn.sections.map(
                x=>x.category
            ).sort(h54Order),
            total:syn.claim_total
        }
    );

    const {sections:ignored,...smeta}=syn;

    const sr=add(
        'synthesis',[],smeta,[sq,...sections]
    );

    roots.push(sr);

    const tasks=[];

    for(const t of plan.tasks){

        if(
            t.claim_ids.some(id=>!claimMap.has(id))
            ||h54Json(t.claim_ids)!==
                h54Json(t.records.map(r=>r.id))
        )throw Error('Unknown task dependency');

        const query=add(
            'task_query',
            [t.id],
            {
                scope:t.scope,
                kind:t.kind,
                category:t.category,
                preset:plan.preset,
                claim_ids:t.claim_ids
            }
        );

        const {records,...meta}=t;

        tasks.push(
            add(
                'task',
                [t.id],
                meta,
                [query,...t.claim_ids.map(
                    id=>claimMap.get(id)
                )]
            )
        );
    }

    const {tasks:ignored2,...pmeta}=plan;

    roots.push(
        add('research_plan',[],pmeta,[sr,...tasks])
    );

    const scope={
        base:syn.scope,
        preset:plan.preset,
        hypothesis:null,
        counters:[]
    };

    if(hyp){

        const d=hyp.definition;

        if(
            d.id!==syn.scope.id
            ||d.when!==syn.scope.year
            ||d.layer!==syn.scope.category
        )throw Error('Wrong hypothesis scope');

        scope.hypothesis=d;

        const paths=new Map(),candidates=new Map();

        for(const p of hyp.paths){

            const key=[p.middle.id,p.target.id];

            const refs=new Map();

            for(const e of p.examples||[]){

                for(const r of [e.left,e.right]){

                    if(!r?.id)
                        throw Error('Missing path claim');

                    if(refs.has(r.id))continue;

                    refs.set(
                        r.id,
                        add(
                            'path_claim',
                            [...key,r.id],
                            r
                        )
                    );
                }
            }

            paths.set(
                h54Json(key),
                add('path',key,p,[...refs.values()])
            );
        }

        for(const h of hyp.candidates){

            const path=paths.get(
                h54Json([h.middle.id,h.target.id])
            );

            if(!path)
                throw Error('Missing candidate path');

            candidates.set(
                h.id,
                add('hypothesis',[h.id],h,[path])
            );
        }

        const {
            paths:ignored3,
            candidates:ignored4,
            ...hmeta
        }=hyp;

        const hq=add(
            'hypothesis_query',[],
            {
                definition:d,
                path_ids:[...paths.keys()].sort(h54Order),
                source_fingerprint:hyp.source_fingerprint
            }
        );

        const hr=add(
            'hypothesis_set',[],hmeta,
            [hq,...paths.values(),...candidates.values()]
        );

        roots.push(hr);

        for(const item of [...counters].sort(
            (a,b)=>h54Order(
                a.result.hypothesis.id,
                b.result.hypothesis.id
            )
        )){

            const v=item.result;

            const hid=v.hypothesis.id;

            if(
                v.parent_fingerprint!==hyp.fingerprint
                ||!candidates.has(hid)
            )throw Error('Wrong counterevidence parent');

            scope.counters.push({
                hypothesis_id:hid,
                searches:v.searches.map(b=>({
                    kind:b.kind,
                    definition:b.response.definition
                }))
            });

            const inputs=[],scanClaims=new Map();

            for(const s of v.scans){

                const refs=s.rows.map(r=>{

                    const ref=add(
                        'scan_claim',
                        [hid,s.id,r.id],
                        r
                    );

                    if(!scanClaims.has(r.id))
                        scanClaims.set(r.id,[]);

                    scanClaims.get(r.id).push(ref);

                    return ref;
                });

                const {rows,...coverage}=s;

                const sq=add(
                    'scan_query',
                    [hid,s.id],
                    {
                        id:s.id,
                        year:'',
                        category:'',
                        coverage,
                        claim_ids:s.rows.map(r=>r.id)
                    }
                );

                inputs.push(
                    add(
                        'scan',[hid,s.id],
                        coverage,[sq,...refs]
                    )
                );
            }

            for(const b of v.searches){

                const refs=b.response.rows.map(
                    r=>add(
                        'raw_page',
                        [
                            hid,b.kind,r.sha256,
                            r.page,r.body_hash
                        ],
                        r
                    )
                );

                const {rows,...meta}=b.response;

                const query=add(
                    'page_query',
                    [hid,b.kind],
                    {
                        definition:b.response.definition,
                        returned_pages:b.response.rows.map(
                            r=>[
                                r.sha256,r.page,r.body_hash
                            ]
                        ),
                        total:b.response.total
                    }
                );

                inputs.push(
                    add(
                        'page_search',
                        [hid,b.kind],
                        meta,
                        [query,...refs]
                    )
                );
            }

            for(const hit of v.structured){

                const refs=scanClaims.get(hit.record.id);

                if(!refs)
                    throw Error('Missing counterevidence claim');

                inputs.push(
                    add(
                        'counter_candidate',
                        [hid,hit.record.id],
                        hit,
                        refs
                    )
                );
            }

            const rv=add(
                'researcher_reviews',
                [hid],
                item.reviews||{},
                inputs
            );

            const {
                scans,searches,structured,hypothesis,
                ...meta
            }=v;

            roots.push(
                add(
                    'counterevidence',
                    [hid],
                    meta,
                    [candidates.get(hid),rv,...inputs]
                )
            );
        }

    }else if(counters.length){

        throw Error('No hypothesis parent');
    }

    if(nodes.length>10000)
        throw Error('Graph node limit exceeded');

    return {scope,nodes,roots};
}

async function h54Validate(graph){

    if(
        graph.method!=='5.0E'
        ||graph.scope.base.world!=='historical'
        ||!Array.isArray(graph.nodes)
        ||graph.nodes.length>10000
    )throw Error('Invalid frozen graph');

    const seen=new Map();

    for(const n of graph.nodes){

        if(
            seen.has(n.id)
            ||!Array.isArray(n.deps)
            ||new Set(n.deps).size!==n.deps.length
            ||n.deps.some(id=>!seen.has(id))
        )throw Error('Broken graph order');

        const input=await h50Hash(n.value);

        const deps=n.deps.map(
            id=>[id,seen.get(id).fingerprint]
        );

        if(
            n.input!==input
            ||n.fingerprint!==await h50Hash({
                id:n.id,kind:n.kind,input,deps
            })
        )throw Error('Frozen node integrity mismatch');

        seen.set(n.id,n);
    }

    if(graph.roots.some(id=>!seen.has(id)))
        throw Error('Unknown graph root');

    const expected=await h50Hash({
        method:graph.method,
        scope:graph.scope,
        roots:graph.roots,
        nodes:graph.nodes.map(
            n=>[n.id,n.fingerprint]
        )
    });

    if(expected!==graph.fingerprint)
        throw Error('Frozen graph integrity mismatch');

    return seen;
}

async function h54Build(spec,previous=null){

    const old=previous
        ?await h54Validate(previous)
        :new Map();

    if(
        previous
        &&h54Json(previous.scope)!==h54Json(spec.scope)
    )throw Error('Different graph scope');

    const next=new Map();

    const impact={
        added:[],
        changed:[],
        removed:[],
        reused:[]
    };

    for(const n of spec.nodes){

        if(
            next.has(n.id)
            ||n.deps.some(id=>!next.has(id))
        )throw Error('Invalid DAG');

        const input=await h50Hash(n.value);

        const deps=n.deps.map(
            id=>[id,next.get(id).fingerprint]
        );

        const prior=old.get(n.id);

        const oldDeps=prior?.deps.map(
            id=>[id,old.get(id).fingerprint]
        );

        if(
            prior
            &&prior.kind===n.kind
            &&prior.input===input
            &&h54Json(deps)===h54Json(oldDeps)
        ){

            next.set(n.id,prior);

            impact.reused.push(n.id);

        }else{

            const fingerprint=await h50Hash({
                id:n.id,kind:n.kind,input,deps
            });

            next.set(n.id,{
                ...n,input,fingerprint
            });

            impact[
                prior?'changed':'added'
            ].push(n.id);
        }
    }

    impact.removed=[...old.keys()].filter(
        id=>!next.has(id)
    );

    const graph={
        method:'5.0E',
        scope:spec.scope,
        roots:spec.roots,
        nodes:[...next.values()]
    };

    graph.fingerprint=await h50Hash({
        method:graph.method,
        scope:graph.scope,
        roots:graph.roots,
        nodes:graph.nodes.map(
            n=>[n.id,n.fingerprint]
        )
    });

    if(
        new TextEncoder().encode(
            JSON.stringify(graph)
        ).length>16*1024*1024
    )throw Error('Graph exceeds 16 MiB');

    return {graph,impact};
}


let h54DB=null;

function h54Open(){

    if(h54DB)return h54DB;

    h54DB=new Promise((resolve,reject)=>{

        const r=indexedDB.open(
            'atlas.dependencies.v54',1
        );

        r.onupgradeneeded=()=>{

            r.result.createObjectStore(
                'heads',{keyPath:'key'}
            ).createIndex('base','base');

            r.result.createObjectStore(
                'versions',{keyPath:'key'}
            );
        };

        r.onsuccess=()=>{

            const db=r.result;

            db.onversionchange=()=>{

                db.close();

                h54DB=null;
            };

            resolve(db);
        };

        r.onerror=()=>reject(r.error);

        r.onblocked=()=>reject(
            Error('Dependency storage blocked')
        );
    });

    h54DB.catch(()=>{h54DB=null;});

    return h54DB;
}

const h54VersionKey=(key,seq)=>
    JSON.stringify([key,seq]);

async function h54Read(key,seq=null){

    const db=await h54Open();

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction(
            ['heads','versions'],'readonly'
        );

        let head=null,version=null;

        const r=tx.objectStore('heads').get(key);

        r.onsuccess=()=>{

            head=r.result||null;

            if(head){

                const v=tx.objectStore('versions').get(
                    h54VersionKey(key,seq??head.seq)
                );

                v.onsuccess=()=>{

                    version=v.result||null;
                };
            }
        };

        tx.oncomplete=()=>resolve({head,version});

        tx.onabort=()=>reject(
            tx.error||Error('Read aborted')
        );

        tx.onerror=()=>reject(
            tx.error||Error('Read failed')
        );
    });

    if(result.head&&!result.version)
        throw Error('Missing archived version');

    if(result.version){

        const {head,version:v}=result;

        if(
            v.key!==h54VersionKey(key,v.seq)
            ||v.seq!==(seq??head.seq)
            ||v.seq>head.seq
            ||await h50Hash(v.graph.scope)!==key
            ||head.base!==h54Json({
                base:v.graph.scope.base,
                preset:v.graph.scope.preset
            })
            ||(
                v.seq===head.seq
                &&v.graph.fingerprint!==head.fingerprint
            )
        )throw Error('Archive identity mismatch');

        await h54Validate(v.graph);
    }

    return result;
}

async function h54Heads(base){

    const db=await h54Open();

    return new Promise((resolve,reject)=>{

        const tx=db.transaction('heads','readonly');

        let rows=[];

        const r=tx.objectStore('heads')
            .index('base').getAll(base);

        r.onsuccess=()=>{rows=r.result;};

        tx.oncomplete=()=>resolve(
            rows.sort(
                (a,b)=>
                    h54Order(b.saved_at,a.saved_at)
                    ||h54Order(a.key,b.key)
            )
        );

        tx.onerror=()=>reject(tx.error);

        tx.onabort=()=>reject(
            tx.error||Error('Read aborted')
        );
    });
}

async function h54Save(result,expected){

    const {graph,impact}=result;

    await h54Validate(graph);

    const key=await h50Hash(graph.scope);

    const base=h54Json({
        base:graph.scope.base,
        preset:graph.scope.preset
    });

    const db=await h54Open();

    return new Promise((resolve,reject)=>{

        const tx=db.transaction(
            ['heads','versions'],'readwrite'
        );

        const heads=tx.objectStore('heads');

        const versions=tx.objectStore('versions');

        let out=null,problem=null;

        const r=heads.get(key);

        r.onsuccess=()=>{

            try{

                const prior=r.result||null;

                if(
                    (prior?.seq??0)!==(expected?.seq??0)
                    ||(prior?.fingerprint??null)!==
                        (expected?.fingerprint??null)
                )throw Error(
                    'Concurrent version: refresh and retry'
                );

                if(prior?.fingerprint===graph.fingerprint){

                    out={
                        key,seq:prior.seq,reused:true
                    };

                    return;
                }

                const seq=(prior?.seq??0)+1;

                if(seq>20)
                    throw Error(
                        'Version limit reached'
                    );

                const saved_at=new Date().toISOString();

                versions.add({
                    key:h54VersionKey(key,seq),
                    seq,saved_at,
                    parent_fingerprint:
                        prior?.fingerprint??null,
                    graph,impact
                });

                heads.put({
                    key,base,seq,saved_at,
                    fingerprint:graph.fingerprint,
                    scope:graph.scope
                });

                out={key,seq,reused:false};

            }catch(e){

                problem=e;

                tx.abort();
            }
        };

        tx.oncomplete=()=>resolve(out);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Save aborted')
        );
    });
}


function h54Panel(host,d,s){

    const scope=h50Scope(s);

    const synthesisKey=JSON.stringify(scope);

    const preset=d.profile?.preset||'generic';

    const base=h54Json({base:scope,preset});

    const box=E('details',null,'h54-panel');

    box.append(
        E('summary','Εξαρτήσεις και εκδόσεις έρευνας'),
        E('p',
            'Αποθήκευση της σύνθεσης, των εργασιών, '+
            'των υποθέσεων και των αξιολογήσεων '+
            'ως εκδόσιμος γράφος εξαρτήσεων.'),
        E('small',
            'Δημιούργησε ή ανανέωσε πρώτα τα αποτελέσματα '+
            'στις προηγούμενες μηχανές. Η παρούσα λειτουργία '+
            'αρχειοθετεί τα υπολογισμένα αποτελέσματα· '+
            'δεν ανακτά αυτόματα νέες ιστορικές πηγές.')
    );

    host.append(box);

    const include=E('input');

    include.type='checkbox';

    include.className='h54-include';

    const label=E('label');

    label.append(
        include,
        E('span',
            ' Συμπερίληψη υποθέσεων και διαθέσιμων '+
            'αναζητήσεων αντίθετων τεκμηρίων')
    );

    const message=E('p',null,'h54-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h54-output');

    const history=E('div',null,'h54-history');

    let serial=0;

    function live(token){

        return token===serial
            &&dialog.open
            &&box.isConnected
            &&JSON.stringify(h50Scope(S.get()))===
                synthesisKey;
    }

    function start(){

        const token=++serial;

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        output.replaceChildren();

        return token;
    }

    function show(version,key,impact=version.impact){

        const graph=version.graph;

        const counts={};

        for(const node of graph.nodes)
            counts[node.kind]=(counts[node.kind]||0)+1;

        box.dataset.key=key;

        box.dataset.seq=String(version.seq);

        box.dataset.fingerprint=graph.fingerprint;

        box.dataset.counts=JSON.stringify(counts);

        box.dataset.changed=JSON.stringify(
            impact.changed
        );

        box.dataset.reused=String(impact.reused.length);

        box.dataset.ready='true';

        output.replaceChildren();

        output.append(
            E('h4',
                'Αρχειοθετημένη έκδοση '+version.seq),
            E('p',
                graph.nodes.length+' κόμβοι · '+
                graph.roots.length+' κύρια αποτελέσματα'),
            E('p',
                impact.added.length+' νέοι · '+
                impact.changed.length+' τροποποιημένοι · '+
                impact.removed.length+' αφαιρεθέντες · '+
                impact.reused.length+' αμετάβλητοι'),
            E('small',
                'Αρχειοθετήθηκε: '+version.saved_at),
            E('small',
                'SHA-256: '+graph.fingerprint),
            E('small',
                'Η έκδοση είναι αποθηκευμένο snapshot, '+
                'όχι εγγύηση ότι οι σημερινές πηγές '+
                'παραμένουν αμετάβλητες.')
        );

        const map=new Map(
            graph.nodes.map(n=>[n.id,n])
        );

        const inspector=E('section',null,'h54-inspector');

        function inspect(id){

            const node=map.get(id);

            if(!node)throw Error('Unknown dependency');

            inspector.replaceChildren(
                E('h4',node.kind),
                E('small',node.id),
                E('small',node.fingerprint),
                E('p',
                    'Άμεσες εξαρτήσεις: '+node.deps.length),
                E('pre',
                    JSON.stringify(node.value,null,2))
            );

            const deps=E('div',null,'h54-dependencies');

            for(const dep of node.deps){

                const child=map.get(dep);

                deps.append(
                    B(
                        child.kind+' · '+child.id,
                        ()=>inspect(dep)
                    )
                );
            }

            inspector.append(deps);

            if(node.value.url)
                inspector.append(urlLink(node.value.url));

            if(node.value.pk!=null)
                inspector.append(
                    B(
                        'Αρχική καταχώριση',
                        ()=>detail(node.value.pk)
                    )
                );

            for(const p of node.value.pages||[])
                inspector.append(pageButton(p));

            if(node.kind==='raw_page'){
                const p=node.value;
                inspector.append(
                    B(
                        'Άνοιγμα πρωτογενούς σελίδας',
                        ()=>AG44.open(p.sha256,p.page)
                    )
                );
            }
        }

        for(const id of graph.roots){

            const node=map.get(id);

            const button=B(
                node.kind,
                ()=>inspect(id),
                'h54-root'
            );

            button.dataset.kind=node.kind;

            output.append(button);
        }

        const filter=E('input');

        filter.placeholder='Αναζήτηση κόμβων ή claim ID';

        filter.setAttribute(
            'aria-label','Αναζήτηση κόμβων εξάρτησης'
        );

        const matches=E('div',null,'h54-matches');

        function search(){

            const query=filter.value.trim().toLowerCase();

            const found=graph.nodes.filter(
                n=>n.id.toLowerCase().includes(query)
            );

            matches.replaceChildren(
                E('p',
                    Math.min(60,found.length)+' από '+
                    found.length+' κόμβους')
            );

            for(const node of found.slice(0,60))
                matches.append(
                    B(
                        node.kind+' · '+node.id,
                        ()=>inspect(node.id)
                    )
                );
        }

        output.append(
            filter,
            B('Αναζήτηση',search),
            matches,
            inspector
        );

        if(impact.changed.length||impact.removed.length){

            const changes=E('details');

            changes.append(
                E('summary','Μεταβολές εξαρτήσεων'),
                E('pre',JSON.stringify({
                    changed:impact.changed,
                    removed:impact.removed
                },null,2))
            );

            output.append(changes);
        }

        output.append(
            B(
                'Εξαγωγή πλήρους αρχειοθετημένου γράφου',
                async()=>{

                    await h54Validate(graph);

                    const payload={
                        schema:'atlas-dependency-archive-v54',
                        version,
                        historical_verification:false,
                        source_file_bytes_included:false
                    };

                    h50Download({
                        ...payload,
                        fingerprint:await h50Hash(payload)
                    });
                },
                'h54-export'
            )
        );

        message.textContent=
            'Η ακεραιότητα του γράφου επαληθεύτηκε.';
    }

    async function refreshHistory(){

        const heads=await h54Heads(base);

        if(!box.isConnected)return;

        history.replaceChildren();

        const select=E('select');

        select.className='h54-history-select';

        select.setAttribute(
            'aria-label','Αρχειοθετημένο ερευνητικό εύρος'
        );

        for(const h of heads){

            const option=E(
                'option',
                (
                    h.scope.hypothesis
                    ?'Σύνθεση και υποθέσεις'
                    :'Σύνθεση και εργασίες'
                )+' · '+h.scope.counters.length+
                ' αξιολογήσεις · '+h.seq+' εκδόσεις · '+
                h.key.slice(0,10)
            );

            option.value=h.key;

            select.append(option);
        }

        const seq=E('input');

        seq.type='number';

        seq.min='1';

        seq.max='20';

        seq.value='1';

        seq.className='h54-seq';

        seq.setAttribute(
            'aria-label','Αριθμός αρχειοθετημένης έκδοσης'
        );

        history.append(
            E('p',
                'Αποθηκευμένα ερευνητικά εύρη: '+heads.length),
            select,seq,
            B(
                'Άνοιγμα παλαιότερης έκδοσης',
                async()=>{

                    const token=start();

                    try{

                        const n=Number(seq.value);

                        if(
                            !select.value
                            ||!Number.isInteger(n)
                            ||n<1||n>20
                        )throw Error('Invalid version selection');

                        const v=await h54Read(
                            select.value,n
                        );

                        if(!live(token))return;

                        if(!v.version)
                            throw Error('Version not found');

                        show(v.version,select.value);

                    }catch(e){

                        if(live(token))
                            message.textContent=
                                String(e.message||e);
                    }
                },
                'h54-load'
            )
        );
    }

    async function capture(){

        const token=start();

        message.textContent='Κατασκευή γράφου εξαρτήσεων…';

        try{

            const current=h50Cache.get(synthesisKey);

            if(!current)
                throw Error(
                    'Δημιούργησε πρώτα την ιστορική σύνθεση.'
                );

            const syn=clone(current);

            let hyp=null;

            const counters=[];

            if(include.checked){

                const currentHyp=h51Cache.get(
                    h51Scope(s)
                )?.result;

                if(!currentHyp)
                    throw Error(
                        'Δημιούργησε πρώτα τις υποθέσεις.'
                    );

                hyp=clone(currentHyp);

                for(const h of hyp.candidates){

                    const model=h52Cache.get(
                        hyp.fingerprint+':'+h.id
                    );

                    if(model?.result){

                        counters.push({
                            result:clone(model.result),
                            reviews:clone(model.reviews)
                        });
                    }
                }
            }

            const plan=await h53Build(syn,preset);

            if(!live(token))return;

            const spec=h54Specs(
                syn,plan,hyp,counters
            );

            const key=await h50Hash(spec.scope);

            const prior=await h54Read(key);

            const result=await h54Build(
                spec,prior.version?.graph||null
            );

            if(!live(token))return;

            if(
                h50Cache.get(synthesisKey)?.fingerprint!==
                    syn.fingerprint
            )throw Error('Η σύνθεση μεταβλήθηκε.');

            const saved=await h54Save(
                result,prior.head
            );

            const stored=await h54Read(
                saved.key,saved.seq
            );

            if(!live(token))return;

            show(
                stored.version,
                saved.key,
                result.impact
            );

            message.textContent=saved.reused
                ?'Ίδιο αποτύπωμα: δεν δημιουργήθηκε διπλή έκδοση.'
                :'Δημιουργήθηκε νέα αμετάβλητη έκδοση.';

            await refreshHistory();

        }catch(e){

            if(live(token))
                message.textContent=String(e.message||e);
        }
    }

    box.append(
        label,
        B(
            'Αρχειοθέτηση / έλεγχος αλλαγών',
            capture,
            'h54-run'
        ),
        B(
            'Ιστορικό εκδόσεων',
            refreshHistory,
            'h54-history-button'
        ),
        message,
        history,
        output
    );
}

'''

CSS=r'''

/* ATLAS 5.0E */

.h54-panel{
    padding:16px;
    margin:20px 0;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-left:4px solid #185a4c;
    border-radius:7px;
    overflow-wrap:anywhere;
}

.h54-panel>summary{
    font:24px Georgia,serif;
    color:#185a4c;
    padding:10px 0;
    cursor:pointer;
}

.h54-panel small{
    display:block;
    margin:8px 0;
    line-height:1.6;
}

.h54-panel label{
    display:flex;
    align-items:center;
    gap:8px;
    margin:12px 0;
}

.h54-panel button{
    max-width:100%;
    margin:5px 3px;
    white-space:normal;
}

.h54-panel input,.h54-panel select{
    max-width:100%;
}

.h54-history,.h54-inspector{
    margin:14px 0;
    padding:12px;
    background:#f4f4ee;
    border:1px solid #d6ded5;
    border-radius:5px;
}

.h54-panel pre{
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    max-height:450px;
    overflow:auto;
}

.h54-matches button,.h54-dependencies button{
    display:block;
    text-align:left;
}

.h54-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

TEST=r"""

const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const scope={
        world:'historical',id:'n',year:'',category:''
    };

    const a={
        id:'a',category:'finance',date:'',
        decision:'unreviewed',url:'',locator:'',pages:[]
    };

    const b={
        id:'b',category:'roles',date:'1974',
        decision:'unreviewed',url:'x',locator:'p',pages:[]
    };

    async function syn(rows){

        const sections=[];

        for(const c of [
            ...new Set(rows.map(r=>r.category))
        ]){

            const data={
                category:c,
                query_scope:scope,
                records:rows.filter(r=>r.category===c),
                counts:{
                    total:rows.filter(
                        r=>r.category===c
                    ).length
                }
            };

            sections.push({
                ...data,fingerprint:await h50Hash(data)
            });
        }

        const data={
            scope,sections,claim_total:rows.length
        };

        return {
            ...data,fingerprint:await h50Hash(data)
        };
    }

    async function spec(rows){

        const s=await syn(rows);

        return h54Specs(
            s,await h53Build(s,'bank')
        );
    }

    const x=await h54Build(await spec([a,b]));

    await h54Validate(x.graph);

    const y=await h54Build(
        await spec([a,b]),x.graph
    );

    assert.equal(x.graph.fingerprint,y.graph.fingerprint);

    assert.equal(
        y.impact.reused.length,x.graph.nodes.length
    );

    assert.equal(y.impact.changed.length,0);

    const z=await h54Build(
        await spec([{...a,date:'1974'},b]),x.graph
    );

    assert(z.impact.changed.includes(h54Id('claim','a')));

    assert(z.impact.changed.includes(
        h54Id('section','finance')
    ));

    assert(z.impact.changed.includes(h54Id('synthesis')));

    assert(z.impact.changed.includes(
        h54Id('research_plan')
    ));

    assert(z.impact.reused.includes(
        h54Id('section','roles')
    ));

    assert(z.impact.removed.some(
        id=>JSON.parse(id)[0]==='task'
    ));

    const t=await h54Build(
        await spec([a,b,{...b,id:'c'}]),x.graph
    );

    assert(t.impact.changed.includes(
        h54Id('section_query','roles')
    ));

    assert(t.impact.added.includes(h54Id('claim','c')));

    assert(t.impact.reused.includes(
        h54Id('section','finance')
    ));

    const bad=structuredClone(x.graph);

    bad.nodes[0].value.locator='tampered';

    await assert.rejects(h54Validate(bad));

    const missing=await spec([a,b]);

    missing.nodes[0].deps=['no'];

    await assert.rejects(h54Build(missing));

    console.log('DEPENDENCY CORE: 14/14 PASS');

    const s=await syn([a,b]);

    const plan=await h53Build(s,'bank');

    const candidate={
        id:'h',middle:{id:'b'},target:{id:'c'}
    };

    const hyp={
        definition:{
            id:'n',when:'',layer:'',review:''
        },
        paths:[{
            middle:{id:'b'},target:{id:'c'},
            examples:[{
                left:{id:'l'},right:{id:'r'}
            }]
        }],
        candidates:[candidate],
        fingerprint:'hfp',
        source_fingerprint:'t'
    };

    const result={
        hypothesis:candidate,
        parent_fingerprint:'hfp',
        scans:[{
            id:'n',rows:[{id:'c1'}],total:1,limit:200
        }],
        searches:[{
            kind:'context',
            response:{
                definition:{id:'n',q:'n',other:'c'},
                total:1,
                rows:[{
                    sha256:'sha',page:1,body_hash:'hash'
                }]
            }
        }],
        structured:[{
            record:{id:'c1'},kind:'direct_context'
        }],
        fingerprint:'cfp'
    };

    const first=await h54Build(
        h54Specs(s,plan,hyp,[{result,reviews:{}}])
    );

    const second=await h54Build(
        h54Specs(
            s,plan,hyp,
            [{result,reviews:{c1:{note:'new'}}}]
        ),
        first.graph
    );

    assert.equal(first.graph.roots.length,4);

    assert.deepEqual(second.impact.changed,[
        h54Id('researcher_reviews','h'),
        h54Id('counterevidence','h')
    ]);

    assert.equal(second.impact.added.length,0);

    assert.equal(second.impact.removed.length,0);

    assert.equal(
        second.impact.reused.length,
        first.graph.nodes.length-2
    );

    await assert.rejects(
        async()=>h54Specs(
            s,plan,hyp,
            [{
                result:{
                    ...result,parent_fingerprint:'bad'
                }
            }]
        )
    );

    console.log('COMBINED DEPENDENCY CORE: 6/6 PASS');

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

    path=ROOT/'qa'/'atlas50d_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlas50d_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    assert baseline['version']=='5.0D'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(
        'atlas50d_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    print('PERMANENT 5.0D QA: VERIFIED')

    return old,chain,baseline


def qa_parts(chain):

    previous=chain[3]

    q05=previous[2]

    inner=previous[3]

    q43,q=inner[3:5]

    return q05,inner,q43,q


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    section=once(
        section,anchor,JS+'\n'+anchor
    )

    section=once(
        section,
        'h53Panel(box,d,s);',
        'h53Panel(box,d,s);\n    h54Panel(box,d,s);'
    )

    return source[:a]+section+source[b:]


def prepare_browser(old,chain):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain[:4])

    previous=q.qa_namespace['run_browser']

    def run50e(c):

        previous(c)

        print('=== ATLAS 5.0E BROWSER QA ===')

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
            'DEPENDENCY ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h54-panel')",
            'DEPENDENCY WORKSPACE'
        )

        def wait_ready(selector,label):

            try:

                q.wait(
                    c,
                    "document.querySelector("+
                    json.dumps(selector)+
                    ")?.dataset.ready==='true'",
                    label,
                    timeout=120
                )

            except AssertionError:

                print('PANEL STATUS:',c.ev(
                    "document.querySelector("+
                    json.dumps(selector)+
                    ")?.innerText.slice(-2000)"
                ))

                raise

        c.ev("""
            (()=>{

                document.querySelector(
                    '.h50-synthesis'
                ).open=true;

                return true;
            })()
        """)

        q.click(c,'.h50-run')

        wait_ready(
            '.h50-synthesis',
            'SYNTHESIS FOR DEPENDENCY GRAPH'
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

        wait_ready(
            '.h51-panel',
            'HYPOTHESES FOR DEPENDENCY GRAPH'
        )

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

                    const field=box.querySelector(selector);

                    field.value=value;

                    field.dispatchEvent(new Event('input'));
                }

                return true;
            })()
        """)

        q.click(c,'.h52-run')

        wait_ready(
            '.h52-panel',
            'COUNTEREVIDENCE FOR DEPENDENCY GRAPH'
        )

        state=c.ev('AGUX.state()')

        c.ev("""
            (()=>{

                const panel=document.querySelector('.h54-panel');

                panel.open=true;

                panel.querySelector('.h54-include').checked=true;

                return true;
            })()
        """)

        q.click(c,'.h54-run')

        wait_ready(
            '.h54-panel',
            'REAL COMBINED DEPENDENCY GRAPH'
        )

        def graph_summary():

            return c.ev("""
                (()=>{

                    const e=document.querySelector('.h54-panel');

                    return {
                        key:e.dataset.key,
                        seq:Number(e.dataset.seq),
                        fingerprint:e.dataset.fingerprint,
                        counts:JSON.parse(e.dataset.counts),
                        changed:JSON.parse(e.dataset.changed),
                        reused:Number(e.dataset.reused)
                    };
                })()
            """)

        first=graph_summary()

        assert first['seq']==1

        assert first['counts']['claim']==197

        assert first['counts']['path']==126

        assert first['counts']['hypothesis']==15

        assert first['counts']['task']==5

        assert first['counts']['page_search']==2

        assert first['counts']['counterevidence']==1

        assert c.ev(
            "document.querySelectorAll('.h54-root').length"
        )==4

        assert c.ev('AGUX.state()')==state

        print(
            'REAL DEPENDENCY GRAPH COUNTS:',
            json.dumps(first['counts'])
        )

        print('ALL FOUR RESEARCH OUTPUT TYPES: PASS')

        print('SHARED RESEARCH CONTEXT PRESERVED: PASS')

        q.click(c,'.h54-run')

        wait_ready(
            '.h54-panel',
            'UNCHANGED GRAPH RECOMPUTATION'
        )

        same=graph_summary()

        assert same['seq']==1

        assert same['fingerprint']==first['fingerprint']

        assert same['changed']==[]

        assert same['reused']==sum(first['counts'].values())

        print('IDENTICAL GRAPH VERSION DEDUPLICATION: PASS')

        print('UNCHANGED NODE REUSE: PASS')

        c.ev("""
            (()=>{

                const e=document.querySelector(
                    '.h52-branch[data-branch=context] .h52-page'
                );

                e.querySelector('.h52-review').value='context';

                e.querySelector('textarea').value=
                    'QA: revised research context, not a verdict.';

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
            'REAL RESEARCH REVIEW INPUT CHANGE'
        )

        q.click(c,'.h54-run')

        q.wait(
            c,
            "document.querySelector('.h54-panel')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.h54-panel')"
            ".dataset.seq==='2'",
            'DEPENDENT GRAPH VERSION',
            timeout=120
        )

        second=graph_summary()

        assert second['key']==first['key']

        assert second['fingerprint']!=first['fingerprint']

        assert sorted(
            json.loads(x)[0]
            for x in second['changed']
        )==[
            'counterevidence',
            'researcher_reviews'
        ]

        assert second['reused']==(
            sum(first['counts'].values())-2
        )

        print('REAL SELECTIVE GRAPH INVALIDATION: PASS')

        print('ONLY TWO DEPENDENT NODES CHANGED: PASS')

        assert c.ev('AGUX.state()')==state

        q.click(c,'.ux01-close')

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?dependencyarchive=1'}
        )

        q.wait(
            c,
            "document.readyState==='complete'"
            "&&!!document.querySelector('.ux06-resume')"
            "&&!document.querySelector('.ux06-resume').disabled",
            'PERSISTENT DEPENDENCY WORKSPACE'
        )

        q.click(c,'.ux06-resume')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h54-panel')",
            'DEPENDENCY WORKSPACE AFTER RELOAD'
        )

        c.ev(
            "document.querySelector('.h54-panel').open=true;true"
        )

        q.click(c,'.h54-history-button')

        q.wait(
            c,
            "!!document.querySelector('.h54-history-select')",
            'PERSISTENT VERSION CATALOG'
        )

        def open_version(seq):

            c.ev(
                "(()=>{"
                "document.querySelector('.h54-history-select')"
                ".value="+json.dumps(first['key'])+";"
                "document.querySelector('.h54-seq')"
                ".value="+json.dumps(str(seq))+";"
                "return true})()"
            )

            q.click(c,'.h54-load')

            q.wait(
                c,
                "document.querySelector('.h54-panel')"
                "?.dataset.ready==='true'"
                "&&document.querySelector('.h54-panel')"
                ".dataset.seq==="+json.dumps(str(seq)),
                'ARCHIVED VERSION '+str(seq),
                timeout=120
            )

            return graph_summary()

        restored1=open_version(1)

        assert restored1['fingerprint']==first['fingerprint']

        restored2=open_version(2)

        assert restored2['fingerprint']==second['fingerprint']

        assert c.ev('AGUX.state()')==state

        print('ORIGINAL VERSION PRESERVED: PASS')

        print('NEW VERSION PRESERVED: PASS')

        print('ARCHIVE PERSISTENCE AFTER RELOAD: PASS')

        print('ORIGINAL GRAPH FINGERPRINT:',first['fingerprint'])

        print('UPDATED GRAPH FINGERPRINT:',second['fingerprint'])

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses if x['status']>=400
        ],c.responses

        q.click(c,'.ux01-close')

        print('ATLAS 5.0E BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run50e


def verify_only():

    old,chain,baseline=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    manifest=json.loads(
        (ROOT/'qa'/'atlas50e_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    for name,digest in manifest['source_hashes'].items():
        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,chain)

    q.browser_qa()

    print('STANDALONE 5.0E QA: PASS')


def main():

    print('=== ATLAS 5.0E DEPENDENCY ENGINE ===')

    old,chain,baseline=load_qa()

    q05,inner,q43,q=qa_parts(chain)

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

    print('CERTIFIED 5.0D BASELINE: PASS')

    source=originals['web/app.js'].decode('utf-8-sig')

    new={
        'web/app.js':patch_js(source).encode('utf-8'),
        'web/style.css':(
            originals['web/style.css'].decode('utf-8-sig')+CSS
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

    path=backup/'candidate50e.js'

    path.write_bytes(new['web/app.js'])

    subprocess.run(
        [node,'--check',str(path)],check=True
    )

    path.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    c=source.index('async function h53Build(')

    d=source.index('const H53_STATES',c)

    core=(
        source[a:b]+source[c:d]+
        JS[:JS.index('let h54DB')]
    )

    path=backup/'test50e.js'

    path.write_text(core+'\n'+TEST,encoding='utf-8')

    subprocess.run([node,str(path)],check=True)

    permanent=ROOT/'qa'/'atlas50e_standalone.py'

    manifest_path=ROOT/'qa'/'atlas50e_manifest.json'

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
            permanent,Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(
            version='5.0E',
            previous_version='5.0D',
            design_contract_sha256=CONTRACT_SHA,
            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },
            database_hashes=baseline['database_hashes'],
            versioned_dependency_dag=True,
            claim_and_query_scope_dependencies=True,
            synthesis_dependencies=True,
            research_plan_dependencies=True,
            hypothesis_dependencies=True,
            counterevidence_dependencies=True,
            raw_page_identity_preservation=True,
            transitive_graph_invalidation=True,
            unchanged_graph_node_reuse=True,
            immutable_graph_archive=True,
            version_deduplication=True,
            archive_integrity_validation=True,
            persistent_indexeddb_versions=True,
            compare_and_swap_storage=True,
            concurrent_writer_browser_test=False,
            real_review_change_test=True,
            max_nodes=10000,
            max_graph_bytes=16*1024*1024,
            max_versions_per_scope=20,
            automatic_source_change_monitoring=False,
            selective_underlying_engine_execution=False,
            complete_source_bytes_in_archive=False,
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

        print('PERMANENT 5.0E QA:',permanent)

        print('DEPENDENCY ENGINE MANIFEST: PASS')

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

        print('CERTIFIED 5.0D RESTORED: PASS')

        raise

    print('ATLAS 5.0E: CERTIFIED')

    print('VERSIONED DEPENDENCY GRAPH: ENABLED')
    print('CLAIM AND QUERY SCOPE TRACKING: ENABLED')
    print('TRANSITIVE GRAPH INVALIDATION: ENABLED')
    print('UNCHANGED GRAPH NODE REUSE: ENABLED')
    print('SYNTHESIS DEPENDENCIES: ENABLED')
    print('HYPOTHESIS DEPENDENCIES: ENABLED')
    print('COUNTEREVIDENCE DEPENDENCIES: ENABLED')
    print('RESEARCH PLAN DEPENDENCIES: ENABLED')
    print('PERSISTENT ARCHIVED VERSIONS: ENABLED')
    print('ARCHIVE SHA256 VALIDATION: ENABLED')
    print('FULL GRAPH EXPORT: ENABLED')
    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')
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