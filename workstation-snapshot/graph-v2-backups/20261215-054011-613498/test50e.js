function h50Canonical(v){

    if(Array.isArray(v))
        return v.map(h50Canonical);

    if(v&&typeof v==='object')
        return Object.fromEntries(

            Object.keys(v).sort().map(
                k=>[k,h50Canonical(v[k])]
            )
        );

    return v;
}

async function h50Hash(v){

    const bytes=await crypto.subtle.digest(

        'SHA-256',

        new TextEncoder().encode(

            JSON.stringify(h50Canonical(v))
        )
    );

    return Array.from(

        new Uint8Array(bytes),

        b=>b.toString(16).padStart(2,'0')

    ).join('');
}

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

