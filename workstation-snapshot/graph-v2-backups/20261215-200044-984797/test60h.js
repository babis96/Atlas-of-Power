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




const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

const h54Json=x=>JSON.stringify(h50Canonical(x));

const verifier=async r=>{

    if(r.invalid)throw Error('Invalid experiment');

    return r;
};

const h60Verify=verifier;

const h61Verify=verifier;

const h62Verify=verifier;

const h63Verify=verifier;

const h64Verify=verifier;

const h65Verify=verifier;

const h66Verify=verifier;



/* ATLAS 6.0H INTEGRATED HISTORICAL LABORATORY */

const h67Kinds=[

    [
        '6.0A-node-removal-v1',
        'Δίκτυα',
        '.h60-panel',
        h60Verify
    ],

    [
        '6.0B-residual-concentration-v1',
        'Κεφάλαιο',
        '.h61-panel',
        h61Verify
    ],

    [
        '6.0C-equal-principal-v1',
        'Χρηματοδότηση',
        '.h62-panel',
        h62Verify
    ],

    [
        '6.0D-leontief-v1',
        'Παραγωγή',
        '.h63-panel',
        h63Verify
    ],

    [
        '6.0E-macro-deflation-v1',
        'Μακροοικονομία',
        '.h64-panel',
        h64Verify
    ],

    [
        '6.0F-cohort-mobility-v1',
        'Κινητικότητα',
        '.h65-panel',
        h65Verify
    ],

    [
        '6.0G-comparative-design-v1',
        'Συγκριτική ανάλυση',
        '.h66-panel',
        h66Verify
    ]
];


function h67Scopes(b){

    if(
        b.world!=='historical'
        ||typeof b.id!=='string'
        ||!b.id
    )throw Error('Historical context required');

    const out=[];

    const add=(i,scope)=>out.push({

        method:h67Kinds[i][0],

        scope
    });

    for(const review of ['','accepted']){

        if([
            '',
            'family',
            'ownership',
            'roles',
            'finance',
            'institutions',
            'other'
        ].includes(b.category))

            add(0,{...b,review});

        if(['','ownership'].includes(b.category))

            add(1,{

                world:'historical',

                method:'6.0B',

                id:b.id,

                year:b.year,

                review
            });
    }

    if(['','finance'].includes(b.category))

        add(2,{

            world:'historical',

            method:'6.0C',

            id:b.id,

            year:b.year,

            category:'finance'
        });

    for(let i=3;i<7;i++)

        add(i,{

            world:'synthetic',

            method:'6.0'+String.fromCharCode(65+i),

            context:b
        });

    return out;
}


async function h67Build(b,entries){

    const scopes=h67Scopes(b);

    const seen=new Set(),runs=[];

    if(
        !Array.isArray(entries)
        ||entries.length!==scopes.length
    )throw Error('Incomplete archive catalog');

    for(let i=0;i<scopes.length;i++){

        const {method,scope}=scopes[i];

        const key=h54Json(scope);

        const {rows}=entries[i];

        if(
            entries[i].scopeKey!==key
            ||!Array.isArray(rows)
            ||rows.length>20
        )throw Error('Archive scope mismatch');

        const verify=h67Kinds.find(
            k=>k[0]===method
        )[3];

        for(const row of rows){

            if(
                row.world!=='synthetic'
                ||row.scopeKey!==key
                ||row.run?.method!==method
                ||row.fingerprint!==row.run.fingerprint
                ||!/^[a-f0-9]{64}$/.test(
                    row.fingerprint
                )
                ||seen.has(row.fingerprint)
                ||h54Json(row.run.input.scope)!==key
            )throw Error('Archive identity mismatch');

            await verify(row.run);

            seen.add(row.fingerprint);

            runs.push({

                method,

                fingerprint:row.fingerprint,

                run:row.run
            });
        }
    }

    runs.sort((a,b)=>

        a.fingerprint<b.fingerprint?-1:

        a.fingerprint>b.fingerprint?1:0
    );

    const payload={

        method:'6.0H-catalog-v1',

        world:'synthetic',

        context:b,

        runs,

        counts:Object.fromEntries(

            h67Kinds.map(k=>[

                k[0],

                runs.filter(
                    r=>r.method===k[0]
                ).length
            ])
        ),

        historical_verification:false,

        automatic_claim_creation:false,

        limitations:[

            'Only saved experiments matching the selected context; not a historical evidence export.',

            'Independent reads, not a transactional catalog snapshot.',

            'No aggregation or comparison of incompatible estimands.'
        ]
    };

    return {

        ...payload,

        fingerprint:await h50Hash(payload)
    };
}







(async()=>{

    const b={
        world:'historical',
        id:'a',
        year:'',
        category:''
    };

    const scopes=h67Scopes(b);

    assert.equal(scopes.length,9);

    assert.equal(
        h67Scopes({
            ...b,
            category:'biography'
        }).length,4
    );

    assert.throws(
        ()=>h67Scopes({...b,world:'synthetic'})
    );

    const entries=scopes.map(({scope,method},i)=>{

        const fingerprint=(i+1)

            .toString(16)

            .padStart(64,'0');

        const scopeKey=h54Json(scope);

        return {

            scopeKey,

            rows:[{

                world:'synthetic',

                scopeKey,

                fingerprint,

                run:{

                    method,

                    fingerprint,

                    input:{scope}
                }
            }]
        };
    });

    const x=await h67Build(b,entries);

    assert.equal(x.runs.length,9);

    assert.equal(
        Object.keys(x.counts).length,7
    );

    assert.deepEqual(
        x,await h67Build(b,entries)
    );

    const bad=structuredClone(entries);

    bad[0].rows[0].run.invalid=true;

    await assert.rejects(h67Build(b,bad));

    const wrong=structuredClone(entries);

    wrong[0].rows[0].scopeKey='bad';

    await assert.rejects(h67Build(b,wrong));

    await assert.rejects(
        h67Build(b,entries.slice(1))
    );

    console.log('INTEGRATED CATALOG CORE: 9/9 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

