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
function h61List(scope,response,path){

    if(
        scope.world!=='historical'
        ||scope.method!=='6.0B'
        ||!['','accepted'].includes(scope.review)
        ||response.seed?.id!==scope.id
        ||!Number.isSafeInteger(
            response.totals?.snapshots
        )
        ||response.totals.snapshots<0
        ||response.totals.snapshots>25
        ||JSON.stringify(path)!=='["snapshots"]'
    )throw Error('Invalid capital scope');

    const raw=response.snapshots;

    if(
        !Array.isArray(raw)
        ||raw.length!==response.totals.snapshots
    )throw Error('Incomplete snapshot set');

    const flagged=v=>
        Array.isArray(v)
        ?v.length>0
        :v&&typeof v==='object'
            ?Object.keys(v).length>0
            :!!v&&v!=='false'&&v!=='0'&&v!=='none';

    const rows=raw.map(r=>({

        ...r,

        date:r.day,

        conflicting:[
            'conflict',
            'conflicting',
            'conflicts',
            'over_100',
            'invalid',
            'invalid_shares',
            'blocked'
        ].some(k=>flagged(r[k]))
    }));

    if(rows.some(r=>
        typeof r.date!=='string'
        ||!/^\d{4}-\d{2}-\d{2}$/.test(r.date)
        ||(
            scope.year
            &&!r.date.startsWith(scope.year+'-')
        )
    ))throw Error('Incompatible snapshot date');

    return rows;
}

function h61Numbers(row){

    const t=row.subtotal_bps;

    const m=/^(\d+)(?:\/(\d+)|\.(\d+))?$/
        .exec(String(row.reported_square_sum));

    if(
        !Number.isSafeInteger(t)
        ||t<0||t>10000||!m
        ||row.conflict===true
        ||row.conflicting===true
    )throw Error('Unusable source subtotal');

    const d=m[3]
        ?10n**BigInt(m[3].length)
        :BigInt(m[2]||1);

    const n=(
        m[3]
        ?BigInt(m[1]+m[3])
        :BigInt(m[1])
    )*10000n;

    if(d===0n||n%d!==0n)
        throw Error('Invalid squared-share precision');

    const s=Number(n/d);

    if(
        !Number.isSafeInteger(s)
        ||s<t||s>t*t
    )throw Error('Invalid squared-share sum');

    return {t,s,r:10000-t};
}


async function h61Experiment(
    scope,response,path,index,k
){

    const rows=h61List(scope,response,path);

    if(
        !Number.isInteger(index)
        ||index<0||index>=rows.length
    )throw Error('Invalid snapshot selection');

    const row=rows[index];

    const {t,s,r}=h61Numbers(row);

    const max=Math.min(r,100);

    if(
        !Number.isInteger(k)
        ||(r===0?k!==0:k<1||k>max)
    )throw Error('Invalid synthetic owner count');

    function split(n){

        if(!n)return {
            unknown_owners:0,
            allocation_bps:[],
            hhi_numerator:s
        };

        const q=Math.floor(r/n);

        const rem=r%n;

        return {
            unknown_owners:n,
            allocation_bps:Array.from(
                {length:n},
                (_,i)=>q+(i<rem?1:0)
            ),
            hhi_numerator:
                s+(n-rem)*q*q+rem*(q+1)*(q+1)
        };
    }

    const input={scope,response,path,index};

    const payload={

        method:'6.0B-residual-concentration-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{
            unknown_owners:k,
            seed:null
        },

        units:
            'HHI points (numerator / 10000); shares in basis points',

        estimand:
            'conditional concentration of one source-scoped reported equity distribution',

        reported:{
            subtotal_bps:t,
            square_sum_bps2:s,
            residual_bps:r,
            complete_certified:false
        },

        conditional_bounds:{
            continuous_infimum_numerator:s,
            integer_bps_min_numerator:s+r,
            max_numerator:s+r*r
        },

        selected:split(k),

        sweep:r
            ?Array.from(
                {length:max},(_,i)=>split(i+1)
            )
            :[split(0)],

        assumptions:[

            'Reported shares are distinct, non-overlapping holdings in one fixed equity denominator.',

            'Residual allocated only to new distinct owners; no change to recorded shares.',

            'Shares in scenario are integer basis points; equal split up to rounding.'
        ],

        limitations:[

            'Bounds conditional on distinct holders and fixed denominator, not unconditional historical estimates.',

            'A 100% subtotal is not independent proof of completeness or owner identity.',

            'Source scopes never merged. No voting, ultimate ownership, legal control or causality inferred.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {
        ...payload,
        fingerprint:await h50Hash(payload)
    };
}

async function h61Verify(run){

    if(
        run.method!=='6.0B-residual-concentration-v1'
        ||run.world!=='synthetic'
    )throw Error('Wrong experiment type');

    const rebuilt=await h61Experiment(
        run.input.scope,
        run.input.response,
        run.input.path,
        run.input.index,
        run.parameters.unknown_owners
    );

    if(h54Json(rebuilt)!==h54Json(run))
        throw Error('Capital archive integrity mismatch');

    return rebuilt;
}





const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const s={
        world:'historical',
        method:'6.0B',
        id:'a',
        year:'1965',
        review:''
    };

    const g={
        seed:{id:'a'},
        totals:{snapshots:1},
        snapshots:[{
            day:'1965-06-30',
            subtotal_bps:9670,
            reported_square_sum:'64607/20'
        }]
    };

    const x=await h61Experiment(
        s,g,['snapshots'],0,4
    );

    assert.equal(x.reported.square_sum_bps2,32303500);

    assert.equal(x.reported.residual_bps,330);

    assert.deepEqual(
        x.selected.allocation_bps,[83,83,82,82]
    );

    assert.equal(x.selected.hhi_numerator,32330726);

    assert.equal(
        x.conditional_bounds.max_numerator,32412400
    );

    assert.equal(
        x.conditional_bounds.integer_bps_min_numerator,
        32303830
    );

    assert.equal(x.sweep.length,100);

    assert.equal(x.world,'synthetic');

    assert.deepEqual(
        x,await h61Experiment(s,g,['snapshots'],0,4)
    );

    assert.notEqual(
        x.fingerprint,
        (await h61Experiment(
            s,g,['snapshots'],0,5
        )).fingerprint
    );

    await assert.rejects(
        h61Experiment(s,g,['snapshots'],0,0)
    );

    await assert.rejects(
        h61Experiment(
            {...s,year:'1964'},g,['snapshots'],0,4
        )
    );

    await assert.rejects(
        h61Experiment(
            {...s},
            {...g,totals:{snapshots:2}},
            ['snapshots'],0,4
        )
    );

    assert.throws(()=>h61Numbers({
        subtotal_bps:10001,
        reported_square_sum:'1'
    }));

    assert.throws(()=>h61Numbers({
        subtotal_bps:10,
        reported_square_sum:'1/3'
    }));

    const y=await h61Experiment(
        s,
        {
            ...g,
            snapshots:[{
                day:'1965-06-30',
                subtotal_bps:10000,
                reported_square_sum:'16352/5'
            }]
        },
        ['snapshots'],0,0
    );

    assert.equal(y.selected.hhi_numerator,32704000);

    await h61Verify(x);

    await assert.rejects(
        h61Verify({
            ...x,
            selected:{
                ...x.selected,
                hhi_numerator:0
            }
        })
    );

    
    await assert.rejects(
        h61Experiment(
            s,
            {
                ...g,
                snapshots:[{
                    ...g.snapshots[0],
                    conflicts:['duplicate']
                }]
            },
            ['snapshots'],0,4
        )
    );

    assert.equal(
        h61Numbers({
            subtotal_bps:10000,
            reported_square_sum:'10000'
        }).s,
        100000000
    );

    console.log('CAPITAL CORE: 20/20 PASS');


})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

