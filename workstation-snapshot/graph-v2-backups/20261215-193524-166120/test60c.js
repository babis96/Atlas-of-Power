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

const h54Json=x=>JSON.stringify(h50Canonical(x));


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

