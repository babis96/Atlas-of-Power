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


/* ATLAS 6.0E MACROECONOMIC LABORATORY */

function h64Solve(t,shock){

    const {
        metric,currency,unit,perimeter,
        vintage,deflator_definition,rows
    }=t;

    if(
        !['GDP','wages','production_value'].includes(metric)
        ||!['GRD','EUR','USD'].includes(currency)
        ||![
            unit,perimeter,vintage,deflator_definition
        ].every(v=>
            typeof v==='string'
            &&v.trim()
            &&v.length<=120
        )
        ||!Array.isArray(rows)
        ||rows.length<2||rows.length>100
        ||!Array.isArray(shock)
        ||shock.length!==2
        ||!shock.every(v=>
            Number.isSafeInteger(v)
            &&v>=-9999&&v<=10000
        )
    )throw Error('Invalid macro definition');

    const positive=v=>
        v===null
        ||(
            Number.isSafeInteger(v)
            &&v>=1&&v<=1e9
        );

    for(let i=0;i<rows.length;i++){

        const r=rows[i];

        if(
            !r
            ||!Number.isInteger(r.year)
            ||r.year<1800||r.year>2100
            ||(i&&r.year<=rows[i-1].year)
            ||!positive(r.nominal)
            ||!positive(r.deflator)
        )throw Error(
            'Invalid observation or chronology'
        );
    }

    function F(a,b=1n){

        a=BigInt(a);
        b=BigInt(b);

        if(!b)throw Error('Zero denominator');

        if(b<0n){a=-a;b=-b;}

        let x=a<0n?-a:a,y=b;

        while(y)[x,y]=[y,x%y];

        return [a/x,b/x];
    }

    const mul=(a,b)=>F(
        a[0]*b[0],a[1]*b[1]
    );

    const div=(a,b)=>F(
        a[0]*b[1],a[1]*b[0]
    );

    const sub=(a,b)=>F(
        a[0]*b[1]-b[0]*a[1],a[1]*b[1]
    );

    const str=a=>
        a===null?null:
        a[1]===1n?String(a[0]):
        a[0]+'/'+a[1];

    const growth=(a,b)=>
        a&&b
        ?mul(sub(div(a,b),F(1)),F(100))
        :null;

    function calc(scenario){

        let previous=null,py=null,first=null;

        const series=rows.map((r,i)=>{

            let n=r.nominal===null
                ?null:F(r.nominal);

            let p=r.deflator===null
                ?null:F(r.deflator);

            if(scenario&&i===rows.length-1){

                if(n)n=mul(
                    n,F(10000+shock[0],10000)
                );

                if(p)p=mul(
                    p,F(10000+shock[1],10000)
                );
            }

            const real=n&&p
                ?div(mul(n,F(100)),p)
                :null;

            if(i===0)first=real;

            const out={

                year:r.year,

                nominal:str(n),

                deflator:str(p),

                real:str(real),

                real_index:str(
                    real&&first
                    ?mul(div(real,first),F(100))
                    :null
                ),

                yoy_real_pct:str(
                    py===r.year-1
                    ?growth(real,previous)
                    :null
                )
            };

            previous=real;

            py=r.year;

            return out;
        });

        const years=
            rows.at(-1).year-rows[0].year;

        let cagr_bps=null;

        if(first&&previous){

            const [a,b]=div(previous,first);

            const k=BigInt(years);

            const scale=10000n;

            const le=v=>
                v**k*b<=a*scale**k;

            let lo=0n,hi=scale;

            while(le(hi))hi*=2n;

            while(hi-lo>1n){

                const mid=(lo+hi)/2n;

                if(le(mid))lo=mid;
                else hi=mid;
            }

            if(
                (2n*lo+1n)**k*b
                <=a*(2n*scale)**k
            )lo++;

            cagr_bps=String(lo-scale);
        }

        return {

            series,

            years,

            period_real_growth_pct:str(
                growth(previous,first)
            ),

            cagr_bps,

            missing_real:series.filter(
                r=>r.real===null
            ).length,

            missing_calendar_years:
                years+1-series.length
        };
    }

    return {
        baseline:calc(false),
        scenario:calc(true)
    };
}


async function h64Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0E'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={

        method:'6.0E-macro-deflation-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{
            shock,
            seed:null
        },

        result:h64Solve(table,shock),

        assumptions:[

            'All observations have a common declared metric, currency, unit, perimeter, vintage and price-index definition.',

            'Deflator is a price index with a base value of 100.',

            'The two shocks change only the final observation: nominal amount and deflator in basis points.',

            'Missing observations are preserved. No interpolation or cross-currency conversion.',

            'CAGR is rounded to the nearest basis point, with ties toward positive infinity.',

            'Inputs are researcher-entered synthetic data, not verified historical observations.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {

        ...run,

        fingerprint:await h50Hash(run)
    };
}


async function h64Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0E-macro-deflation-v1'
        ||h54Json(
            await h64Experiment(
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

    const t={"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic economy", "vintage": "demo-v1", "deflator_definition": "synthetic index, base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]};

    const r=h64Solve(t,[0,0]);

    assert.equal(r.baseline.series[1].real,'1100');

    assert.equal(
        r.baseline.series[1].yoy_real_pct,'10'
    );

    assert.equal(
        r.baseline.series[2].yoy_real_pct,null
    );

    assert.equal(r.baseline.series[2].real,'1220');

    assert.equal(
        r.baseline.missing_calendar_years,1
    );

    assert.equal(
        r.baseline.period_real_growth_pct,'22'
    );

    assert.equal(r.baseline.cagr_bps,'685');

    assert.deepEqual(r.baseline,r.scenario);

    assert.equal(
        h64Solve(t,[1000,0])
        .scenario.series[2].real,
        '1342'
    );

    assert.equal(
        h64Solve(t,[0,1000])
        .scenario.series[2].real,
        '12200/11'
    );

    assert.equal(

        h64Solve({

            ...t,

            rows:[
                t.rows[0],

                {...t.rows[1],nominal:null},

                t.rows[2]
            ]

        },[0,0]).baseline.missing_real,

        1
    );

    assert.throws(
        ()=>h64Solve(t,[-10000,0])
    );

    assert.throws(
        ()=>h64Solve(
            {...t,rows:[t.rows[1],t.rows[0]]},
            [0,0]
        )
    );

    assert.throws(
        ()=>h64Solve(
            {
                ...t,
                rows:[
                    t.rows[0],
                    {...t.rows[1],deflator:0}
                ]
            },
            [0,0]
        )
    );

    const scope={

        world:'synthetic',

        method:'6.0E',

        context:{
            world:'historical',
            id:'a'
        }
    };

    const a=await h64Experiment(scope,t,[0,0]);

    assert.deepEqual(await h64Verify(a),a);

    await assert.rejects(

        h64Verify({...a,result:{}})
    );

    assert.equal(

        (await h64Experiment(
            scope,t,[10,20]
        )).input_sha256,

        a.input_sha256
    );

    console.log('MACROECONOMIC CORE: PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

