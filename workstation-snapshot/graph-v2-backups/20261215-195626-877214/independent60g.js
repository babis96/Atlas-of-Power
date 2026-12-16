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

const cases=[{"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]}, "shock": [0, 0], "expected": {"reference": {"year": 1961, "gap": 22}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 22, "placebo_from_first": 2, "annual_gap_change": "2"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 130, "comparison": 95, "counterfactual": 117, "contrast": 13, "lower": 13, "upper": 13}, {"year": 1964, "years_since_reference": 3, "treated": 160, "comparison": 110, "counterfactual": 132, "contrast": 28, "lower": 28, "upper": 28}], "mean": {"contrast": "41/2", "lower": "41/2", "upper": "41/2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]}, "shock": [0, 2], "expected": {"reference": {"year": 1961, "gap": 22}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 22, "placebo_from_first": 2, "annual_gap_change": "2"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 130, "comparison": 95, "counterfactual": 117, "contrast": 13, "lower": 11, "upper": 15}, {"year": 1964, "years_since_reference": 3, "treated": 160, "comparison": 110, "counterfactual": 132, "contrast": 28, "lower": 22, "upper": 34}], "mean": {"contrast": "41/2", "lower": "33/2", "upper": "49/2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]}, "shock": [2, 1], "expected": {"reference": {"year": 1961, "gap": 22}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 22, "placebo_from_first": 2, "annual_gap_change": "2"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 130, "comparison": 95, "counterfactual": 119, "contrast": 11, "lower": 10, "upper": 12}, {"year": 1964, "years_since_reference": 3, "treated": 160, "comparison": 110, "counterfactual": 138, "contrast": 22, "lower": 19, "upper": 25}], "mean": {"contrast": "33/2", "lower": "29/2", "upper": "37/2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]}, "shock": [-5, 10], "expected": {"reference": {"year": 1961, "gap": 22}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 22, "placebo_from_first": 2, "annual_gap_change": "2"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 130, "comparison": 95, "counterfactual": 112, "contrast": 18, "lower": 8, "upper": 28}, {"year": 1964, "years_since_reference": 3, "treated": 160, "comparison": 110, "counterfactual": 117, "contrast": 43, "lower": 13, "upper": 73}], "mean": {"contrast": "61/2", "lower": "21/2", "upper": "101/2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]}, "shock": [1000000000, 1000000000], "expected": {"reference": {"year": 1961, "gap": 22}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 22, "placebo_from_first": 2, "annual_gap_change": "2"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 130, "comparison": 95, "counterfactual": 1000000117, "contrast": -999999987, "lower": -1999999987, "upper": 13}, {"year": 1964, "years_since_reference": 3, "treated": 160, "comparison": 110, "counterfactual": 3000000132, "contrast": -2999999972, "lower": -5999999972, "upper": 28}], "mean": {"contrast": "-3999999959/2", "lower": "-7999999959/2", "upper": "41/2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1903, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1900, "treated": 10, "comparison": 20}, {"year": 1902, "treated": 15, "comparison": 25}, {"year": 1903, "treated": 20, "comparison": 30}]}, "shock": [0, 0], "expected": {"reference": {"year": 1902, "gap": -10}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1900, "gap": -10, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1902, "gap": -10, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1903, "years_since_reference": 1, "treated": 20, "comparison": 30, "counterfactual": 20, "contrast": 0, "lower": 0, "upper": 0}], "mean": {"contrast": "0", "lower": "0", "upper": "0"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1903, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1900, "treated": 10, "comparison": 20}, {"year": 1902, "treated": 15, "comparison": 25}, {"year": 1903, "treated": 20, "comparison": 30}]}, "shock": [0, 2], "expected": {"reference": {"year": 1902, "gap": -10}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1900, "gap": -10, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1902, "gap": -10, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1903, "years_since_reference": 1, "treated": 20, "comparison": 30, "counterfactual": 20, "contrast": 0, "lower": -2, "upper": 2}], "mean": {"contrast": "0", "lower": "-2", "upper": "2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1903, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1900, "treated": 10, "comparison": 20}, {"year": 1902, "treated": 15, "comparison": 25}, {"year": 1903, "treated": 20, "comparison": 30}]}, "shock": [2, 1], "expected": {"reference": {"year": 1902, "gap": -10}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1900, "gap": -10, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1902, "gap": -10, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1903, "years_since_reference": 1, "treated": 20, "comparison": 30, "counterfactual": 22, "contrast": -2, "lower": -3, "upper": -1}], "mean": {"contrast": "-2", "lower": "-3", "upper": "-1"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1903, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1900, "treated": 10, "comparison": 20}, {"year": 1902, "treated": 15, "comparison": 25}, {"year": 1903, "treated": 20, "comparison": 30}]}, "shock": [-5, 10], "expected": {"reference": {"year": 1902, "gap": -10}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1900, "gap": -10, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1902, "gap": -10, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1903, "years_since_reference": 1, "treated": 20, "comparison": 30, "counterfactual": 15, "contrast": 5, "lower": -5, "upper": 15}], "mean": {"contrast": "5", "lower": "-5", "upper": "15"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1903, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1900, "treated": 10, "comparison": 20}, {"year": 1902, "treated": 15, "comparison": 25}, {"year": 1903, "treated": 20, "comparison": 30}]}, "shock": [1000000000, 1000000000], "expected": {"reference": {"year": 1902, "gap": -10}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 1}, "pretrend": [{"year": 1900, "gap": -10, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1902, "gap": -10, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1903, "years_since_reference": 1, "treated": 20, "comparison": 30, "counterfactual": 1000000020, "contrast": -1000000000, "lower": -2000000000, "upper": 0}], "mean": {"contrast": "-1000000000", "lower": "-2000000000", "upper": "0"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1952, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1950, "treated": 30, "comparison": 10}, {"year": 1951, "treated": 10, "comparison": 20}, {"year": 1952, "treated": -10, "comparison": 30}, {"year": 1960, "treated": -20, "comparison": 40}]}, "shock": [0, 0], "expected": {"reference": {"year": 1951, "gap": -10}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 7}, "pretrend": [{"year": 1950, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1951, "gap": -10, "placebo_from_first": -30, "annual_gap_change": "-30"}], "contrasts": [{"year": 1952, "years_since_reference": 1, "treated": -10, "comparison": 30, "counterfactual": 20, "contrast": -30, "lower": -30, "upper": -30}, {"year": 1960, "years_since_reference": 9, "treated": -20, "comparison": 40, "counterfactual": 30, "contrast": -50, "lower": -50, "upper": -50}], "mean": {"contrast": "-40", "lower": "-40", "upper": "-40"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1952, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1950, "treated": 30, "comparison": 10}, {"year": 1951, "treated": 10, "comparison": 20}, {"year": 1952, "treated": -10, "comparison": 30}, {"year": 1960, "treated": -20, "comparison": 40}]}, "shock": [0, 2], "expected": {"reference": {"year": 1951, "gap": -10}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 7}, "pretrend": [{"year": 1950, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1951, "gap": -10, "placebo_from_first": -30, "annual_gap_change": "-30"}], "contrasts": [{"year": 1952, "years_since_reference": 1, "treated": -10, "comparison": 30, "counterfactual": 20, "contrast": -30, "lower": -32, "upper": -28}, {"year": 1960, "years_since_reference": 9, "treated": -20, "comparison": 40, "counterfactual": 30, "contrast": -50, "lower": -68, "upper": -32}], "mean": {"contrast": "-40", "lower": "-50", "upper": "-30"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1952, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1950, "treated": 30, "comparison": 10}, {"year": 1951, "treated": 10, "comparison": 20}, {"year": 1952, "treated": -10, "comparison": 30}, {"year": 1960, "treated": -20, "comparison": 40}]}, "shock": [2, 1], "expected": {"reference": {"year": 1951, "gap": -10}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 7}, "pretrend": [{"year": 1950, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1951, "gap": -10, "placebo_from_first": -30, "annual_gap_change": "-30"}], "contrasts": [{"year": 1952, "years_since_reference": 1, "treated": -10, "comparison": 30, "counterfactual": 22, "contrast": -32, "lower": -33, "upper": -31}, {"year": 1960, "years_since_reference": 9, "treated": -20, "comparison": 40, "counterfactual": 48, "contrast": -68, "lower": -77, "upper": -59}], "mean": {"contrast": "-50", "lower": "-55", "upper": "-45"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1952, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1950, "treated": 30, "comparison": 10}, {"year": 1951, "treated": 10, "comparison": 20}, {"year": 1952, "treated": -10, "comparison": 30}, {"year": 1960, "treated": -20, "comparison": 40}]}, "shock": [-5, 10], "expected": {"reference": {"year": 1951, "gap": -10}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 7}, "pretrend": [{"year": 1950, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1951, "gap": -10, "placebo_from_first": -30, "annual_gap_change": "-30"}], "contrasts": [{"year": 1952, "years_since_reference": 1, "treated": -10, "comparison": 30, "counterfactual": 15, "contrast": -25, "lower": -35, "upper": -15}, {"year": 1960, "years_since_reference": 9, "treated": -20, "comparison": 40, "counterfactual": -15, "contrast": -5, "lower": -95, "upper": 85}], "mean": {"contrast": "-15", "lower": "-65", "upper": "35"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1952, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1950, "treated": 30, "comparison": 10}, {"year": 1951, "treated": 10, "comparison": 20}, {"year": 1952, "treated": -10, "comparison": 30}, {"year": 1960, "treated": -20, "comparison": 40}]}, "shock": [1000000000, 1000000000], "expected": {"reference": {"year": 1951, "gap": -10}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 7}, "pretrend": [{"year": 1950, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1951, "gap": -10, "placebo_from_first": -30, "annual_gap_change": "-30"}], "contrasts": [{"year": 1952, "years_since_reference": 1, "treated": -10, "comparison": 30, "counterfactual": 1000000020, "contrast": -1000000030, "lower": -2000000030, "upper": -30}, {"year": 1960, "years_since_reference": 9, "treated": -20, "comparison": 40, "counterfactual": 9000000030, "contrast": -9000000050, "lower": -18000000050, "upper": -50}], "mean": {"contrast": "-5000000040", "lower": "-10000000040", "upper": "-40"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 2100, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1800, "treated": -1000000000, "comparison": 1000000000}, {"year": 1801, "treated": 1000000000, "comparison": -1000000000}, {"year": 2100, "treated": 0, "comparison": 0}]}, "shock": [0, 0], "expected": {"reference": {"year": 1801, "gap": 2000000000}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 298}, "pretrend": [{"year": 1800, "gap": -2000000000, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1801, "gap": 2000000000, "placebo_from_first": 4000000000, "annual_gap_change": "4000000000"}], "contrasts": [{"year": 2100, "years_since_reference": 299, "treated": 0, "comparison": 0, "counterfactual": 2000000000, "contrast": -2000000000, "lower": -2000000000, "upper": -2000000000}], "mean": {"contrast": "-2000000000", "lower": "-2000000000", "upper": "-2000000000"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 2100, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1800, "treated": -1000000000, "comparison": 1000000000}, {"year": 1801, "treated": 1000000000, "comparison": -1000000000}, {"year": 2100, "treated": 0, "comparison": 0}]}, "shock": [0, 2], "expected": {"reference": {"year": 1801, "gap": 2000000000}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 298}, "pretrend": [{"year": 1800, "gap": -2000000000, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1801, "gap": 2000000000, "placebo_from_first": 4000000000, "annual_gap_change": "4000000000"}], "contrasts": [{"year": 2100, "years_since_reference": 299, "treated": 0, "comparison": 0, "counterfactual": 2000000000, "contrast": -2000000000, "lower": -2000000598, "upper": -1999999402}], "mean": {"contrast": "-2000000000", "lower": "-2000000598", "upper": "-1999999402"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 2100, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1800, "treated": -1000000000, "comparison": 1000000000}, {"year": 1801, "treated": 1000000000, "comparison": -1000000000}, {"year": 2100, "treated": 0, "comparison": 0}]}, "shock": [2, 1], "expected": {"reference": {"year": 1801, "gap": 2000000000}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 298}, "pretrend": [{"year": 1800, "gap": -2000000000, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1801, "gap": 2000000000, "placebo_from_first": 4000000000, "annual_gap_change": "4000000000"}], "contrasts": [{"year": 2100, "years_since_reference": 299, "treated": 0, "comparison": 0, "counterfactual": 2000000598, "contrast": -2000000598, "lower": -2000000897, "upper": -2000000299}], "mean": {"contrast": "-2000000598", "lower": "-2000000897", "upper": "-2000000299"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 2100, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1800, "treated": -1000000000, "comparison": 1000000000}, {"year": 1801, "treated": 1000000000, "comparison": -1000000000}, {"year": 2100, "treated": 0, "comparison": 0}]}, "shock": [-5, 10], "expected": {"reference": {"year": 1801, "gap": 2000000000}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 298}, "pretrend": [{"year": 1800, "gap": -2000000000, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1801, "gap": 2000000000, "placebo_from_first": 4000000000, "annual_gap_change": "4000000000"}], "contrasts": [{"year": 2100, "years_since_reference": 299, "treated": 0, "comparison": 0, "counterfactual": 1999998505, "contrast": -1999998505, "lower": -2000001495, "upper": -1999995515}], "mean": {"contrast": "-1999998505", "lower": "-2000001495", "upper": "-1999995515"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 2100, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1800, "treated": -1000000000, "comparison": 1000000000}, {"year": 1801, "treated": 1000000000, "comparison": -1000000000}, {"year": 2100, "treated": 0, "comparison": 0}]}, "shock": [1000000000, 1000000000], "expected": {"reference": {"year": 1801, "gap": 2000000000}, "coverage": {"pre": 2, "post": 1, "missing": 0, "calendar_gaps": 298}, "pretrend": [{"year": 1800, "gap": -2000000000, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1801, "gap": 2000000000, "placebo_from_first": 4000000000, "annual_gap_change": "4000000000"}], "contrasts": [{"year": 2100, "years_since_reference": 299, "treated": 0, "comparison": 0, "counterfactual": 301000000000, "contrast": -301000000000, "lower": -600000000000, "upper": -2000000000}], "mean": {"contrast": "-301000000000", "lower": "-600000000000", "upper": "-2000000000"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1963, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1962, "treated": 100, "comparison": 80}, {"year": 1963, "treated": 100, "comparison": 80}, {"year": 1965, "treated": 100, "comparison": 80}]}, "shock": [0, 0], "expected": {"reference": {"year": 1962, "gap": 20}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 2}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1962, "gap": 20, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1963, "years_since_reference": 1, "treated": 100, "comparison": 80, "counterfactual": 100, "contrast": 0, "lower": 0, "upper": 0}, {"year": 1965, "years_since_reference": 3, "treated": 100, "comparison": 80, "counterfactual": 100, "contrast": 0, "lower": 0, "upper": 0}], "mean": {"contrast": "0", "lower": "0", "upper": "0"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1963, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1962, "treated": 100, "comparison": 80}, {"year": 1963, "treated": 100, "comparison": 80}, {"year": 1965, "treated": 100, "comparison": 80}]}, "shock": [0, 2], "expected": {"reference": {"year": 1962, "gap": 20}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 2}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1962, "gap": 20, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1963, "years_since_reference": 1, "treated": 100, "comparison": 80, "counterfactual": 100, "contrast": 0, "lower": -2, "upper": 2}, {"year": 1965, "years_since_reference": 3, "treated": 100, "comparison": 80, "counterfactual": 100, "contrast": 0, "lower": -6, "upper": 6}], "mean": {"contrast": "0", "lower": "-4", "upper": "4"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1963, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1962, "treated": 100, "comparison": 80}, {"year": 1963, "treated": 100, "comparison": 80}, {"year": 1965, "treated": 100, "comparison": 80}]}, "shock": [2, 1], "expected": {"reference": {"year": 1962, "gap": 20}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 2}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1962, "gap": 20, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1963, "years_since_reference": 1, "treated": 100, "comparison": 80, "counterfactual": 102, "contrast": -2, "lower": -3, "upper": -1}, {"year": 1965, "years_since_reference": 3, "treated": 100, "comparison": 80, "counterfactual": 106, "contrast": -6, "lower": -9, "upper": -3}], "mean": {"contrast": "-4", "lower": "-6", "upper": "-2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1963, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1962, "treated": 100, "comparison": 80}, {"year": 1963, "treated": 100, "comparison": 80}, {"year": 1965, "treated": 100, "comparison": 80}]}, "shock": [-5, 10], "expected": {"reference": {"year": 1962, "gap": 20}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 2}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1962, "gap": 20, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1963, "years_since_reference": 1, "treated": 100, "comparison": 80, "counterfactual": 95, "contrast": 5, "lower": -5, "upper": 15}, {"year": 1965, "years_since_reference": 3, "treated": 100, "comparison": 80, "counterfactual": 85, "contrast": 15, "lower": -15, "upper": 45}], "mean": {"contrast": "10", "lower": "-10", "upper": "30"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1963, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1962, "treated": 100, "comparison": 80}, {"year": 1963, "treated": 100, "comparison": 80}, {"year": 1965, "treated": 100, "comparison": 80}]}, "shock": [1000000000, 1000000000], "expected": {"reference": {"year": 1962, "gap": 20}, "coverage": {"pre": 2, "post": 2, "missing": 0, "calendar_gaps": 2}, "pretrend": [{"year": 1960, "gap": 20, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1962, "gap": 20, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1963, "years_since_reference": 1, "treated": 100, "comparison": 80, "counterfactual": 1000000100, "contrast": -1000000000, "lower": -2000000000, "upper": 0}, {"year": 1965, "years_since_reference": 3, "treated": 100, "comparison": 80, "counterfactual": 3000000100, "contrast": -3000000000, "lower": -6000000000, "upper": 0}], "mean": {"contrast": "-2000000000", "lower": "-4000000000", "upper": "0"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 100}, {"year": 1961, "treated": 100, "comparison": 100}, {"year": 1962, "treated": 120, "comparison": 110}, {"year": 1963, "treated": 130, "comparison": 140}, {"year": 1964, "treated": 170, "comparison": 170}]}, "shock": [0, 0], "expected": {"reference": {"year": 1961, "gap": 0}, "coverage": {"pre": 2, "post": 3, "missing": 0, "calendar_gaps": 0}, "pretrend": [{"year": 1960, "gap": 0, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 0, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 120, "comparison": 110, "counterfactual": 110, "contrast": 10, "lower": 10, "upper": 10}, {"year": 1963, "years_since_reference": 2, "treated": 130, "comparison": 140, "counterfactual": 140, "contrast": -10, "lower": -10, "upper": -10}, {"year": 1964, "years_since_reference": 3, "treated": 170, "comparison": 170, "counterfactual": 170, "contrast": 0, "lower": 0, "upper": 0}], "mean": {"contrast": "0", "lower": "0", "upper": "0"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 100}, {"year": 1961, "treated": 100, "comparison": 100}, {"year": 1962, "treated": 120, "comparison": 110}, {"year": 1963, "treated": 130, "comparison": 140}, {"year": 1964, "treated": 170, "comparison": 170}]}, "shock": [0, 2], "expected": {"reference": {"year": 1961, "gap": 0}, "coverage": {"pre": 2, "post": 3, "missing": 0, "calendar_gaps": 0}, "pretrend": [{"year": 1960, "gap": 0, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 0, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 120, "comparison": 110, "counterfactual": 110, "contrast": 10, "lower": 8, "upper": 12}, {"year": 1963, "years_since_reference": 2, "treated": 130, "comparison": 140, "counterfactual": 140, "contrast": -10, "lower": -14, "upper": -6}, {"year": 1964, "years_since_reference": 3, "treated": 170, "comparison": 170, "counterfactual": 170, "contrast": 0, "lower": -6, "upper": 6}], "mean": {"contrast": "0", "lower": "-4", "upper": "4"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 100}, {"year": 1961, "treated": 100, "comparison": 100}, {"year": 1962, "treated": 120, "comparison": 110}, {"year": 1963, "treated": 130, "comparison": 140}, {"year": 1964, "treated": 170, "comparison": 170}]}, "shock": [2, 1], "expected": {"reference": {"year": 1961, "gap": 0}, "coverage": {"pre": 2, "post": 3, "missing": 0, "calendar_gaps": 0}, "pretrend": [{"year": 1960, "gap": 0, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 0, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 120, "comparison": 110, "counterfactual": 112, "contrast": 8, "lower": 7, "upper": 9}, {"year": 1963, "years_since_reference": 2, "treated": 130, "comparison": 140, "counterfactual": 144, "contrast": -14, "lower": -16, "upper": -12}, {"year": 1964, "years_since_reference": 3, "treated": 170, "comparison": 170, "counterfactual": 176, "contrast": -6, "lower": -9, "upper": -3}], "mean": {"contrast": "-4", "lower": "-6", "upper": "-2"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 100}, {"year": 1961, "treated": 100, "comparison": 100}, {"year": 1962, "treated": 120, "comparison": 110}, {"year": 1963, "treated": 130, "comparison": 140}, {"year": 1964, "treated": 170, "comparison": 170}]}, "shock": [-5, 10], "expected": {"reference": {"year": 1961, "gap": 0}, "coverage": {"pre": 2, "post": 3, "missing": 0, "calendar_gaps": 0}, "pretrend": [{"year": 1960, "gap": 0, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 0, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 120, "comparison": 110, "counterfactual": 105, "contrast": 15, "lower": 5, "upper": 25}, {"year": 1963, "years_since_reference": 2, "treated": 130, "comparison": 140, "counterfactual": 130, "contrast": 0, "lower": -20, "upper": 20}, {"year": 1964, "years_since_reference": 3, "treated": 170, "comparison": 170, "counterfactual": 155, "contrast": 15, "lower": -15, "upper": 45}], "mean": {"contrast": "10", "lower": "-10", "upper": "30"}, "identification": "not_established", "inference": "none"}}, {"table": {"metric": "index", "unit": "points", "treated_group": "A", "comparison_group": "B", "cohort": "test", "treatment_year": 1962, "assumptions": {"parallel_trends": "unknown", "no_anticipation": "unknown", "no_spillover": "unknown", "stable_composition": "unknown", "no_concurrent_shocks": "unknown"}, "rows": [{"year": 1960, "treated": 100, "comparison": 100}, {"year": 1961, "treated": 100, "comparison": 100}, {"year": 1962, "treated": 120, "comparison": 110}, {"year": 1963, "treated": 130, "comparison": 140}, {"year": 1964, "treated": 170, "comparison": 170}]}, "shock": [1000000000, 1000000000], "expected": {"reference": {"year": 1961, "gap": 0}, "coverage": {"pre": 2, "post": 3, "missing": 0, "calendar_gaps": 0}, "pretrend": [{"year": 1960, "gap": 0, "placebo_from_first": 0, "annual_gap_change": null}, {"year": 1961, "gap": 0, "placebo_from_first": 0, "annual_gap_change": "0"}], "contrasts": [{"year": 1962, "years_since_reference": 1, "treated": 120, "comparison": 110, "counterfactual": 1000000110, "contrast": -999999990, "lower": -1999999990, "upper": 10}, {"year": 1963, "years_since_reference": 2, "treated": 130, "comparison": 140, "counterfactual": 2000000140, "contrast": -2000000010, "lower": -4000000010, "upper": -10}, {"year": 1964, "years_since_reference": 3, "treated": 170, "comparison": 170, "counterfactual": 3000000170, "contrast": -3000000000, "lower": -6000000000, "upper": 0}], "mean": {"contrast": "-2000000000", "lower": "-4000000000", "upper": "0"}, "identification": "not_established", "inference": "none"}}];

for(const c of cases){

    assert.deepEqual(

        h66Solve(c.table,c.shock),

        c.expected
    );
}

console.log(

    'INDEPENDENT CAUSAL DESIGN SCENARIOS:',

    cases.length+'/'+cases.length,'PASS'
);

