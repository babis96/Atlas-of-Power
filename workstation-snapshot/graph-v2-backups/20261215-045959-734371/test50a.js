

/* ATLAS 5.0A KNOWLEDGE SYNTHESIS */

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




const crypto=require('node:crypto').webcrypto;
const assert=require('node:assert/strict');

(async()=>{

    const r={

        id:'a',

        category:'finance',

        predicate:'x',

        date:'1974',

        decision:'unreviewed',

        polarity:-1,

        pages:[],

        locator:''
    };

    const z={

        bins:[{

            category:'finance',

            claims:[{

                id:'a',

                predicate:'x',

                date:'1974',

                decision:'unreviewed',

                offset:0
            }]
        }],

        claim_total:1,

        fingerprint:'demo'
    };

    const a=await h50Build({id:'s'},z,[r]);

    assert.equal(a.sections[0].counts.negative,1);

    assert.equal(a.sections[0].counts.missing_locator,1);

    assert.deepEqual(

        a,await h50Build({id:'s'},z,[r])
    );

    assert.notEqual(

        a.fingerprint,

        (await h50Build(

            {id:'s'},z,[{...r,literal:'changed'}]

        )).fingerprint
    );

    await assert.rejects(

        h50Build({id:'s'},z,[])
    );

    await assert.rejects(

        h50Build({id:'s'},z,[r,r])
    );

    await assert.rejects(

        h50Build({id:'s'},z,[{...r,category:'roles'}])
    );

    console.log('SYNTHESIS CORE: 7/7 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

