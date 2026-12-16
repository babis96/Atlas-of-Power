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

const cases=[{"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]}, "shock": [0, 0], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "1464", "deflator": "120", "real": "1220", "real_index": "122", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "22", "cagr_bps": "685", "missing_real": 0, "missing_calendar_years": 1}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "1464", "deflator": "120", "real": "1220", "real_index": "122", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "22", "cagr_bps": "685", "missing_real": 0, "missing_calendar_years": 1}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]}, "shock": [1000, 0], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "1464", "deflator": "120", "real": "1220", "real_index": "122", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "22", "cagr_bps": "685", "missing_real": 0, "missing_calendar_years": 1}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "8052/5", "deflator": "120", "real": "1342", "real_index": "671/5", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "171/5", "cagr_bps": "1030", "missing_real": 0, "missing_calendar_years": 1}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]}, "shock": [0, 1000], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "1464", "deflator": "120", "real": "1220", "real_index": "122", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "22", "cagr_bps": "685", "missing_real": 0, "missing_calendar_years": 1}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "1464", "deflator": "132", "real": "12200/11", "real_index": "1220/11", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "120/11", "cagr_bps": "351", "missing_real": 0, "missing_calendar_years": 1}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]}, "shock": [-2000, 1500], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "1464", "deflator": "120", "real": "1220", "real_index": "122", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "22", "cagr_bps": "685", "missing_real": 0, "missing_calendar_years": 1}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "5856/5", "deflator": "138", "real": "19520/23", "real_index": "1952/23", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "-348/23", "cagr_bps": "-532", "missing_real": 0, "missing_calendar_years": 1}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]}, "shock": [10000, -9999], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "1464", "deflator": "120", "real": "1220", "real_index": "122", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "22", "cagr_bps": "685", "missing_real": 0, "missing_calendar_years": 1}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1961, "nominal": "1210", "deflator": "110", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}, {"year": 1963, "nominal": "2928", "deflator": "3/250", "real": "24400000", "real_index": "2440000", "yoy_real_pct": null}], "years": 3, "period_real_growth_pct": "2439900", "cagr_bps": "280044", "missing_real": 0, "missing_calendar_years": 1}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1900, "nominal": 2000, "deflator": 100}, {"year": 1901, "nominal": 1800, "deflator": 120}, {"year": 1902, "nominal": 1700, "deflator": 130}]}, "shock": [0, 0], "expected": {"baseline": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1700", "deflator": "130", "real": "17000/13", "real_index": "850/13", "yoy_real_pct": "-500/39"}], "years": 2, "period_real_growth_pct": "-450/13", "cagr_bps": "-1914", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1700", "deflator": "130", "real": "17000/13", "real_index": "850/13", "yoy_real_pct": "-500/39"}], "years": 2, "period_real_growth_pct": "-450/13", "cagr_bps": "-1914", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1900, "nominal": 2000, "deflator": 100}, {"year": 1901, "nominal": 1800, "deflator": 120}, {"year": 1902, "nominal": 1700, "deflator": 130}]}, "shock": [1000, 0], "expected": {"baseline": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1700", "deflator": "130", "real": "17000/13", "real_index": "850/13", "yoy_real_pct": "-500/39"}], "years": 2, "period_real_growth_pct": "-450/13", "cagr_bps": "-1914", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1870", "deflator": "130", "real": "18700/13", "real_index": "935/13", "yoy_real_pct": "-160/39"}], "years": 2, "period_real_growth_pct": "-365/13", "cagr_bps": "-1519", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1900, "nominal": 2000, "deflator": 100}, {"year": 1901, "nominal": 1800, "deflator": 120}, {"year": 1902, "nominal": 1700, "deflator": 130}]}, "shock": [0, 1000], "expected": {"baseline": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1700", "deflator": "130", "real": "17000/13", "real_index": "850/13", "yoy_real_pct": "-500/39"}], "years": 2, "period_real_growth_pct": "-450/13", "cagr_bps": "-1914", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1700", "deflator": "143", "real": "170000/143", "real_index": "8500/143", "yoy_real_pct": "-8900/429"}], "years": 2, "period_real_growth_pct": "-5800/143", "cagr_bps": "-2290", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1900, "nominal": 2000, "deflator": 100}, {"year": 1901, "nominal": 1800, "deflator": 120}, {"year": 1902, "nominal": 1700, "deflator": 130}]}, "shock": [-2000, 1500], "expected": {"baseline": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1700", "deflator": "130", "real": "17000/13", "real_index": "850/13", "yoy_real_pct": "-500/39"}], "years": 2, "period_real_growth_pct": "-450/13", "cagr_bps": "-1914", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1360", "deflator": "299/2", "real": "272000/299", "real_index": "13600/299", "yoy_real_pct": "-35300/897"}], "years": 2, "period_real_growth_pct": "-16300/299", "cagr_bps": "-3256", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1900, "nominal": 2000, "deflator": 100}, {"year": 1901, "nominal": 1800, "deflator": 120}, {"year": 1902, "nominal": 1700, "deflator": 130}]}, "shock": [10000, -9999], "expected": {"baseline": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "1700", "deflator": "130", "real": "17000/13", "real_index": "850/13", "yoy_real_pct": "-500/39"}], "years": 2, "period_real_growth_pct": "-450/13", "cagr_bps": "-1914", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1900, "nominal": "2000", "deflator": "100", "real": "2000", "real_index": "100", "yoy_real_pct": null}, {"year": 1901, "nominal": "1800", "deflator": "120", "real": "1500", "real_index": "75", "yoy_real_pct": "-25"}, {"year": 1902, "nominal": "3400", "deflator": "13/1000", "real": "340000000/13", "real_index": "17000000/13", "yoy_real_pct": "67996100/39"}], "years": 2, "period_real_growth_pct": "16998700/13", "cagr_bps": "1133544", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1950, "nominal": 1000, "deflator": 100}, {"year": 1951, "nominal": null, "deflator": 110}, {"year": 1955, "nominal": 1500, "deflator": 125}]}, "shock": [0, 0], "expected": {"baseline": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1500", "deflator": "125", "real": "1200", "real_index": "120", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "20", "cagr_bps": "371", "missing_real": 1, "missing_calendar_years": 3}, "scenario": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1500", "deflator": "125", "real": "1200", "real_index": "120", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "20", "cagr_bps": "371", "missing_real": 1, "missing_calendar_years": 3}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1950, "nominal": 1000, "deflator": 100}, {"year": 1951, "nominal": null, "deflator": 110}, {"year": 1955, "nominal": 1500, "deflator": 125}]}, "shock": [1000, 0], "expected": {"baseline": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1500", "deflator": "125", "real": "1200", "real_index": "120", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "20", "cagr_bps": "371", "missing_real": 1, "missing_calendar_years": 3}, "scenario": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1650", "deflator": "125", "real": "1320", "real_index": "132", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "32", "cagr_bps": "571", "missing_real": 1, "missing_calendar_years": 3}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1950, "nominal": 1000, "deflator": 100}, {"year": 1951, "nominal": null, "deflator": 110}, {"year": 1955, "nominal": 1500, "deflator": 125}]}, "shock": [0, 1000], "expected": {"baseline": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1500", "deflator": "125", "real": "1200", "real_index": "120", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "20", "cagr_bps": "371", "missing_real": 1, "missing_calendar_years": 3}, "scenario": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1500", "deflator": "275/2", "real": "12000/11", "real_index": "1200/11", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "100/11", "cagr_bps": "176", "missing_real": 1, "missing_calendar_years": 3}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1950, "nominal": 1000, "deflator": 100}, {"year": 1951, "nominal": null, "deflator": 110}, {"year": 1955, "nominal": 1500, "deflator": 125}]}, "shock": [-2000, 1500], "expected": {"baseline": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1500", "deflator": "125", "real": "1200", "real_index": "120", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "20", "cagr_bps": "371", "missing_real": 1, "missing_calendar_years": 3}, "scenario": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1200", "deflator": "575/4", "real": "19200/23", "real_index": "1920/23", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "-380/23", "cagr_bps": "-355", "missing_real": 1, "missing_calendar_years": 3}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1950, "nominal": 1000, "deflator": 100}, {"year": 1951, "nominal": null, "deflator": 110}, {"year": 1955, "nominal": 1500, "deflator": 125}]}, "shock": [10000, -9999], "expected": {"baseline": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "1500", "deflator": "125", "real": "1200", "real_index": "120", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "20", "cagr_bps": "371", "missing_real": 1, "missing_calendar_years": 3}, "scenario": {"series": [{"year": 1950, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1951, "nominal": null, "deflator": "110", "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1955, "nominal": "3000", "deflator": "1/80", "real": "24000000", "real_index": "2400000", "yoy_real_pct": null}], "years": 5, "period_real_growth_pct": "2399900", "cagr_bps": "65170", "missing_real": 1, "missing_calendar_years": 3}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": null}, {"year": 1961, "nominal": 1100, "deflator": 110}, {"year": 1962, "nominal": 1200, "deflator": 120}]}, "shock": [0, 0], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1200", "deflator": "120", "real": "1000", "real_index": null, "yoy_real_pct": "0"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1200", "deflator": "120", "real": "1000", "real_index": null, "yoy_real_pct": "0"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": null}, {"year": 1961, "nominal": 1100, "deflator": 110}, {"year": 1962, "nominal": 1200, "deflator": 120}]}, "shock": [1000, 0], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1200", "deflator": "120", "real": "1000", "real_index": null, "yoy_real_pct": "0"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1320", "deflator": "120", "real": "1100", "real_index": null, "yoy_real_pct": "10"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": null}, {"year": 1961, "nominal": 1100, "deflator": 110}, {"year": 1962, "nominal": 1200, "deflator": 120}]}, "shock": [0, 1000], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1200", "deflator": "120", "real": "1000", "real_index": null, "yoy_real_pct": "0"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1200", "deflator": "132", "real": "10000/11", "real_index": null, "yoy_real_pct": "-100/11"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": null}, {"year": 1961, "nominal": 1100, "deflator": 110}, {"year": 1962, "nominal": 1200, "deflator": 120}]}, "shock": [-2000, 1500], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1200", "deflator": "120", "real": "1000", "real_index": null, "yoy_real_pct": "0"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "960", "deflator": "138", "real": "16000/23", "real_index": null, "yoy_real_pct": "-700/23"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": null}, {"year": 1961, "nominal": 1100, "deflator": 110}, {"year": 1962, "nominal": 1200, "deflator": 120}]}, "shock": [10000, -9999], "expected": {"baseline": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "1200", "deflator": "120", "real": "1000", "real_index": null, "yoy_real_pct": "0"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1960, "nominal": "1000", "deflator": null, "real": null, "real_index": null, "yoy_real_pct": null}, {"year": 1961, "nominal": "1100", "deflator": "110", "real": "1000", "real_index": null, "yoy_real_pct": null}, {"year": 1962, "nominal": "2400", "deflator": "3/250", "real": "20000000", "real_index": null, "yoy_real_pct": "1999900"}], "years": 2, "period_real_growth_pct": null, "cagr_bps": null, "missing_real": 1, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1970, "nominal": 1000, "deflator": 100}, {"year": 1971, "nominal": 1000, "deflator": 100}]}, "shock": [0, 0], "expected": {"baseline": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": "0"}], "years": 1, "period_real_growth_pct": "0", "cagr_bps": "0", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": "0"}], "years": 1, "period_real_growth_pct": "0", "cagr_bps": "0", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1970, "nominal": 1000, "deflator": 100}, {"year": 1971, "nominal": 1000, "deflator": 100}]}, "shock": [1000, 0], "expected": {"baseline": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": "0"}], "years": 1, "period_real_growth_pct": "0", "cagr_bps": "0", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1100", "deflator": "100", "real": "1100", "real_index": "110", "yoy_real_pct": "10"}], "years": 1, "period_real_growth_pct": "10", "cagr_bps": "1000", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1970, "nominal": 1000, "deflator": 100}, {"year": 1971, "nominal": 1000, "deflator": 100}]}, "shock": [0, 1000], "expected": {"baseline": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": "0"}], "years": 1, "period_real_growth_pct": "0", "cagr_bps": "0", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1000", "deflator": "110", "real": "10000/11", "real_index": "1000/11", "yoy_real_pct": "-100/11"}], "years": 1, "period_real_growth_pct": "-100/11", "cagr_bps": "-909", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1970, "nominal": 1000, "deflator": 100}, {"year": 1971, "nominal": 1000, "deflator": 100}]}, "shock": [-2000, 1500], "expected": {"baseline": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": "0"}], "years": 1, "period_real_growth_pct": "0", "cagr_bps": "0", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "800", "deflator": "115", "real": "16000/23", "real_index": "1600/23", "yoy_real_pct": "-700/23"}], "years": 1, "period_real_growth_pct": "-700/23", "cagr_bps": "-3043", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1970, "nominal": 1000, "deflator": 100}, {"year": 1971, "nominal": 1000, "deflator": 100}]}, "shock": [10000, -9999], "expected": {"baseline": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": "0"}], "years": 1, "period_real_growth_pct": "0", "cagr_bps": "0", "missing_real": 0, "missing_calendar_years": 0}, "scenario": {"series": [{"year": 1970, "nominal": "1000", "deflator": "100", "real": "1000", "real_index": "100", "yoy_real_pct": null}, {"year": 1971, "nominal": "2000", "deflator": "1/100", "real": "20000000", "real_index": "2000000", "yoy_real_pct": "1999900"}], "years": 1, "period_real_growth_pct": "1999900", "cagr_bps": "199990000", "missing_real": 0, "missing_calendar_years": 0}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1800, "nominal": 1, "deflator": 1000}, {"year": 2100, "nominal": 1000000000, "deflator": 1}]}, "shock": [0, 0], "expected": {"baseline": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1000000000", "deflator": "1", "real": "100000000000", "real_index": "100000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "99999999999900", "cagr_bps": "965", "missing_real": 0, "missing_calendar_years": 299}, "scenario": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1000000000", "deflator": "1", "real": "100000000000", "real_index": "100000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "99999999999900", "cagr_bps": "965", "missing_real": 0, "missing_calendar_years": 299}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1800, "nominal": 1, "deflator": 1000}, {"year": 2100, "nominal": 1000000000, "deflator": 1}]}, "shock": [1000, 0], "expected": {"baseline": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1000000000", "deflator": "1", "real": "100000000000", "real_index": "100000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "99999999999900", "cagr_bps": "965", "missing_real": 0, "missing_calendar_years": 299}, "scenario": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1100000000", "deflator": "1", "real": "110000000000", "real_index": "110000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "109999999999900", "cagr_bps": "968", "missing_real": 0, "missing_calendar_years": 299}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1800, "nominal": 1, "deflator": 1000}, {"year": 2100, "nominal": 1000000000, "deflator": 1}]}, "shock": [0, 1000], "expected": {"baseline": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1000000000", "deflator": "1", "real": "100000000000", "real_index": "100000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "99999999999900", "cagr_bps": "965", "missing_real": 0, "missing_calendar_years": 299}, "scenario": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1000000000", "deflator": "11/10", "real": "1000000000000/11", "real_index": "1000000000000000/11", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "999999999998900/11", "cagr_bps": "961", "missing_real": 0, "missing_calendar_years": 299}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1800, "nominal": 1, "deflator": 1000}, {"year": 2100, "nominal": 1000000000, "deflator": 1}]}, "shock": [-2000, 1500], "expected": {"baseline": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1000000000", "deflator": "1", "real": "100000000000", "real_index": "100000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "99999999999900", "cagr_bps": "965", "missing_real": 0, "missing_calendar_years": 299}, "scenario": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "800000000", "deflator": "23/20", "real": "1600000000000/23", "real_index": "1600000000000000/23", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "1599999999997700/23", "cagr_bps": "952", "missing_real": 0, "missing_calendar_years": 299}}}, {"table": {"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic", "vintage": "test-v1", "deflator_definition": "base=100", "rows": [{"year": 1800, "nominal": 1, "deflator": 1000}, {"year": 2100, "nominal": 1000000000, "deflator": 1}]}, "shock": [10000, -9999], "expected": {"baseline": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "1000000000", "deflator": "1", "real": "100000000000", "real_index": "100000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "99999999999900", "cagr_bps": "965", "missing_real": 0, "missing_calendar_years": 299}, "scenario": {"series": [{"year": 1800, "nominal": "1", "deflator": "1000", "real": "1/10", "real_index": "100", "yoy_real_pct": null}, {"year": 2100, "nominal": "2000000000", "deflator": "1/10000", "real": "2000000000000000", "real_index": "2000000000000000000", "yoy_real_pct": null}], "years": 300, "period_real_growth_pct": "1999999999999999900", "cagr_bps": "1333", "missing_real": 0, "missing_calendar_years": 299}}}];

for(const c of cases){

    assert.deepEqual(

        h64Solve(c.table,c.shock),

        c.expected
    );
}

console.log(

    'INDEPENDENT MACROECONOMIC SCENARIOS:',

    cases.length+'/'+cases.length,'PASS'
);

