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

async function h50Build(scope,model,rows){

    const refs=model.bins.flatMap(

        g=>g.claims.map(
            r=>({...r,category:g.category})
        )
    );

    const map=new Map(rows.map(
        r=>[r.id,r]
    ));

    if(

        refs.length!==model.claim_total

        ||new Set(
            refs.map(r=>r.id)
        ).size!==refs.length

        ||map.size!==rows.length

        ||rows.length!==refs.length

    )throw Error('Incomplete or duplicate scope');

    const sections=[];

    for(const g of model.bins){

        const records=g.claims.map(ref=>{

            const r=map.get(ref.id);

            if(

                !r

                ||r.category!==g.category

                ||r.predicate!==ref.predicate

                ||r.date!==ref.date

                ||r.decision!==ref.decision

            )throw Error('Claim scope mismatch');

            return {

                ...r,

                offset:ref.offset
            };
        });

        const content={

            category:g.category,

            query_scope:scope,

            records,

            counts:{

                total:records.length,

                negative:records.filter(
                    r=>r.polarity===-1
                ).length,

                unreviewed:records.filter(
                    r=>r.decision==='unreviewed'
                ).length,

                missing_locator:records.filter(
                    r=>!r.locator
                ).length,

                indexed_page:records.filter(
                    r=>r.pages?.length
                ).length
            }
        };

        sections.push({

            ...content,

            fingerprint:await h50Hash(content)
        });
    }

    const content={

        method:'5.0A',

        scope,

        sections,

        source_scope_fingerprint:model.fingerprint,

        claim_total:rows.length,

        historical_verification:false,

        automatic_claim_creation:false,

        limitations:[

            'Recorded assertions, not a verified historical narrative.',

            'Indexed page references do not establish support.',

            'Cross-request snapshot is not transactional.',

            'Unrecorded claims are unknown, not absent.'
        ]
    };

    return {

        ...content,

        fingerprint:await h50Hash(content)
    };
}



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

