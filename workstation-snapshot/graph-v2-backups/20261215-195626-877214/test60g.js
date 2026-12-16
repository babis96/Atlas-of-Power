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


/* ATLAS 6.0G CAUSAL DESIGN LABORATORY */

function h66Solve(t,shock){

    const {
        metric,unit,treated_group,
        comparison_group,cohort,
        treatment_year,assumptions,rows
    }=t;

    const label=v=>
        typeof v==='string'
        &&v.trim()
        &&v.length<=200;

    const keys=[
        'parallel_trends',
        'no_anticipation',
        'no_spillover',
        'stable_composition',
        'no_concurrent_shocks'
    ];

    const integer=(v,lo,hi)=>
        Number.isSafeInteger(v)
        &&v>=lo&&v<=hi;

    if(
        ![
            metric,unit,treated_group,
            comparison_group,cohort
        ].every(label)
        ||treated_group.trim()===comparison_group.trim()
        ||!integer(treatment_year,1800,2100)
        ||!assumptions
        ||!keys.every(k=>label(assumptions[k]))
        ||!Array.isArray(rows)
        ||rows.length<3||rows.length>100
        ||!Array.isArray(shock)
        ||shock.length!==2
        ||!integer(shock[0],-1e9,1e9)
        ||!integer(shock[1],0,1e9)
    )throw Error('Invalid experiment definition');

    for(let i=0;i<rows.length;i++){

        const r=rows[i];

        if(
            !r
            ||!integer(r.year,1800,2100)
            ||(i&&r.year<=rows[i-1].year)
            ||!integer(r.treated,-1e9,1e9)
            ||!integer(r.comparison,-1e9,1e9)
        )throw Error(
            'Missing, invalid or unordered observation; no imputation'
        );
    }

    const pre=rows.filter(
        r=>r.year<treatment_year
    );

    const post=rows.filter(
        r=>r.year>=treatment_year
    );

    if(pre.length<2||!post.length)
        throw Error(
            'At least two pre-periods and one post-period required'
        );

    const gap=r=>r.treated-r.comparison;

    const ref=pre.at(-1),g0=gap(ref);

    const [drift,width]=shock;

    function fraction(a,b=1){

        a=BigInt(a);
        b=BigInt(b);

        let x=a<0n?-a:a,y=b;

        while(y)[x,y]=[y,x%y];

        a/=x;
        b/=x;

        return b===1n
            ?String(a)
            :a+'/'+b;
    }

    const diagnostic=pre.map((r,i)=>({

        year:r.year,

        gap:gap(r),

        placebo_from_first:gap(r)-gap(pre[0]),

        annual_gap_change:i
            ?fraction(
                gap(r)-gap(pre[i-1]),
                r.year-pre[i-1].year
            )
            :null
    }));

    const contrasts=post.map(r=>{

        const years=r.year-ref.year;

        const counterfactual=
            r.comparison+g0+drift*years;

        const contrast=
            r.treated-counterfactual;

        return {

            year:r.year,

            years_since_reference:years,

            treated:r.treated,

            comparison:r.comparison,

            counterfactual,

            contrast,

            lower:contrast-width*years,

            upper:contrast+width*years
        };
    });

    const avg=k=>fraction(
        contrasts.reduce(
            (s,r)=>s+BigInt(r[k]),0n
        ),
        contrasts.length
    );

    return {

        reference:{
            year:ref.year,
            gap:g0
        },

        coverage:{
            pre:pre.length,
            post:post.length,
            missing:0,
            calendar_gaps:
                rows.at(-1).year-rows[0].year
                +1-rows.length
        },

        pretrend:diagnostic,

        contrasts,

        mean:{
            contrast:avg('contrast'),
            lower:avg('lower'),
            upper:avg('upper')
        },

        identification:'not_established',

        inference:'none'
    };
}


async function h66Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0G'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={

        method:'6.0G-comparative-design-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{
            shock,
            seed:null
        },

        result:h66Solve(table,shock),

        estimand:
            'Equal-weight mean of post-period descriptive contrasts relative to a conditional comparison trajectory',

        assumptions:[

            'Two aggregate groups with researcher-declared common outcome, units and cohort definition.',

            'Last observed pre-period is the reference.',

            'Counterfactual equals comparison outcome plus reference gap plus assumed annual differential trend.',

            'Sensitivity range varies the assumed differential trend, not sampling uncertainty.',

            'Pre-period gap changes are descriptive diagnostics and cannot establish parallel trends.',

            'No historical identification, statistical inference or causal verdict.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {
        ...run,
        fingerprint:await h50Hash(run)
    };
}


async function h66Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0G-comparative-design-v1'
        ||h54Json(
            await h66Experiment(
                run.input.scope,
                run.input.table,
                run.parameters.shock
            )
        )!==h54Json(run)
    )throw Error('Experiment integrity mismatch');

    return run;
}





const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const t={"metric": "production index", "unit": "index points", "treated_group": "\u03a3\u03c5\u03bd\u03b8\u03b5\u03c4\u03b9\u03ba\u03ae \u03bf\u03bc\u03ac\u03b4\u03b1 \u0391", "comparison_group": "\u03a3\u03c5\u03bd\u03b8\u03b5\u03c4\u03b9\u03ba\u03ae \u03bf\u03bc\u03ac\u03b4\u03b1 \u0392", "cohort": "demo-v1", "treatment_year": 1962, "assumptions": {"parallel_trends": "not established", "no_anticipation": "not established", "no_spillover": "not established", "stable_composition": "not established", "no_concurrent_shocks": "not established"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]};

    const r=h66Solve(t,[0,2]);

    assert.deepEqual(
        r.reference,
        {year:1961,gap:22}
    );

    assert.equal(
        r.pretrend[1].annual_gap_change,
        '2'
    );

    assert.deepEqual(
        r.mean,
        {
            contrast:'41/2',
            lower:'33/2',
            upper:'49/2'
        }
    );

    assert.deepEqual(
        h66Solve(t,[2,1]).mean,
        {
            contrast:'33/2',
            lower:'29/2',
            upper:'37/2'
        }
    );

    assert.equal(r.coverage.calendar_gaps,1);

    assert.equal(
        r.identification,
        'not_established'
    );

    assert.throws(
        ()=>h66Solve(
            {...t,treatment_year:1961},
            [0,2]
        )
    );

    assert.throws(
        ()=>h66Solve(
            {...t,treatment_year:1965},
            [0,2]
        )
    );

    assert.throws(
        ()=>h66Solve(t,[0,-1])
    );

    assert.throws(
        ()=>h66Solve(
            {
                ...t,
                rows:[
                    ...t.rows.slice(0,3),
                    {...t.rows[3],treated:null}
                ]
            },
            [0,2]
        )
    );

    assert.throws(
        ()=>h66Solve(
            {
                ...t,
                rows:[
                    t.rows[1],
                    t.rows[0],
                    ...t.rows.slice(2)
                ]
            },
            [0,2]
        )
    );

    assert.throws(
        ()=>h66Solve(
            {...t,assumptions:{}},
            [0,2]
        )
    );

    const scope={

        world:'synthetic',

        method:'6.0G',

        context:{
            world:'historical',
            id:'a'
        }
    };

    const a=await h66Experiment(scope,t,[0,2]);

    assert.deepEqual(await h66Verify(a),a);

    await assert.rejects(
        h66Verify({...a,result:{}})
    );

    await assert.rejects(
        h66Experiment(
            {...scope,world:'historical'},
            t,[0,2]
        )
    );

    assert.equal(
        (await h66Experiment(
            scope,t,[2,1]
        )).input_sha256,
        a.input_sha256
    );

    console.log('CAUSAL DESIGN CORE: 16/16 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

