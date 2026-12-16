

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

