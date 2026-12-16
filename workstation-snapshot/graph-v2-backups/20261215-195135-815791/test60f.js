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


/* ATLAS 6.0F SOCIAL AND INSTITUTIONAL LABORATORY */

function h65Solve(t,shock){

    const {
        classes,rows,cohort,mapping_version,unit
    }=t;

    const label=v=>
        typeof v==='string'
        &&v.trim()
        &&v===v.trim()
        &&v.length<=120;

    const n=classes?.length;

    const index=v=>
        Number.isInteger(v)&&v>=0&&v<n;

    if(
        !Array.isArray(classes)
        ||n<2||n>8
        ||!classes.every(label)
        ||new Set(classes).size!==n
        ||![cohort,mapping_version,unit].every(label)
        ||!Array.isArray(rows)
        ||rows.length<1||rows.length>500
        ||!Array.isArray(shock)
        ||shock.length!==2
        ||!shock.every(v=>v===-1||index(v))
    )throw Error('Invalid cohort definition');

    if(
        rows.some(r=>
            !r
            ||!label(r.id)
            ||!(r.origin===null||index(r.origin))
            ||!(r.destination===null||index(r.destination))
        )
        ||new Set(rows.map(r=>r.id)).size!==rows.length
    )throw Error('Invalid or duplicate cohort record');

    const keys=['up','down','same','mobile'];

    const all=classes.map((_,i)=>i);

    function calc(scenario){

        const matrix=classes.map(
            ()=>classes.map(()=>0)
        );

        const counts=Object.fromEntries(
            keys.map(k=>[k,0])
        );

        const bounds=Object.fromEntries(
            keys.map(k=>[
                k,{
                    min:0,
                    max:0,
                    denominator:rows.length
                }
            ])
        );

        let complete=0;
        let missing_origin=0;
        let missing_destination=0;
        let imputed_cells=0;

        for(const row of rows){

            let a=row.origin,b=row.destination;

            if(scenario&&a===null&&shock[0]>=0){
                a=shock[0];
                imputed_cells++;
            }

            if(scenario&&b===null&&shock[1]>=0){
                b=shock[1];
                imputed_cells++;
            }

            if(a===null)missing_origin++;

            if(b===null)missing_destination++;

            const type=(i,j)=>
                j>i?'up':j<i?'down':'same';

            if(a!==null&&b!==null){

                complete++;

                matrix[a][b]++;

                const k=type(a,b);

                counts[k]++;

                if(k!=='same')counts.mobile++;
            }

            const possible=new Set();

            for(const i of a===null?all:[a])
                for(const j of b===null?all:[b])
                    possible.add(type(i,j));

            for(const k of keys){

                const yes=[...possible].map(
                    v=>k==='mobile'?v!=='same':v===k
                );

                bounds[k].min+=Number(
                    yes.every(Boolean)
                );

                bounds[k].max+=Number(
                    yes.some(Boolean)
                );
            }
        }

        return {
            total:rows.length,
            complete,
            missing_origin,
            missing_destination,
            missing_either:rows.length-complete,
            imputed_cells,
            matrix,
            counts,
            bounds
        };
    }

    return {
        baseline:calc(false),
        scenario:calc(true)
    };
}


async function h65Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0F'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={

        method:'6.0F-cohort-mobility-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{shock,seed:null},

        result:h65Solve(table,shock),

        assumptions:[

            'One equally weighted distinct pair per record; class order is researcher-defined, lowest to highest.',

            'Null is unknown, not a class. Bounds are marginal over all allowed completions of this fixed cohort.',

            'Scenario assigns only missing origin/destination cells to selected classes; no historical imputation or population inference.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {
        ...run,
        fingerprint:await h50Hash(run)
    };
}


async function h65Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0F-cohort-mobility-v1'
        ||h54Json(
            await h65Experiment(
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

    const t={"classes": ["\u039a\u03b1\u03c4\u03ce\u03c4\u03b5\u03c1\u03b7", "\u039c\u03b5\u03c3\u03b1\u03af\u03b1", "\u0391\u03bd\u03ce\u03c4\u03b5\u03c1\u03b7"], "cohort": "\u03a3\u03c5\u03bd\u03b8\u03b5\u03c4\u03b9\u03ba\u03cc \u03c0\u03b1\u03c1\u03ac\u03b4\u03b5\u03b9\u03b3\u03bc\u03b1 \u03ad\u03be\u03b9 \u03b6\u03b5\u03c5\u03b3\u03ce\u03bd", "mapping_version": "demo-v1", "unit": "parent-child pair", "rows": [{"id": "0", "origin": 0, "destination": 1}, {"id": "1", "origin": 2, "destination": 0}, {"id": "2", "origin": 1, "destination": 1}, {"id": "3", "origin": null, "destination": 2}, {"id": "4", "origin": 0, "destination": null}, {"id": "5", "origin": null, "destination": null}]};

    const r=h65Solve(t,[0,1]);

    assert.equal(r.baseline.complete,3);

    assert.deepEqual(
        r.baseline.matrix,
        [[0,1,0],[0,1,0],[1,0,0]]
    );

    assert.deepEqual(
        r.baseline.counts,
        {up:1,down:1,same:1,mobile:2}
    );

    assert.deepEqual(
        r.baseline.bounds.up,
        {min:1,max:4,denominator:6}
    );

    assert.deepEqual(
        r.baseline.bounds.down,
        {min:1,max:2,denominator:6}
    );

    assert.deepEqual(
        r.baseline.bounds.mobile,
        {min:2,max:5,denominator:6}
    );

    assert.deepEqual(
        r.scenario.counts,
        {up:4,down:1,same:1,mobile:5}
    );

    assert.equal(r.scenario.imputed_cells,4);

    assert.deepEqual(
        h65Solve(t,[-1,-1]).baseline,
        h65Solve(t,[-1,-1]).scenario
    );

    assert.throws(
        ()=>h65Solve(
            {...t,rows:[t.rows[0],t.rows[0]]},
            [0,1]
        )
    );

    assert.throws(()=>h65Solve(t,[3,0]));

    assert.throws(
        ()=>h65Solve(
            {
                ...t,
                rows:[{
                    id:'x',origin:4,destination:0
                }]
            },
            [0,1]
        )
    );

    const scope={
        world:'synthetic',
        method:'6.0F',
        context:{world:'historical',id:'a'}
    };

    const a=await h65Experiment(scope,t,[0,1]);

    assert.deepEqual(await h65Verify(a),a);

    await assert.rejects(
        h65Verify({...a,result:{}})
    );

    assert.equal(
        (await h65Experiment(
            scope,t,[2,0]
        )).input_sha256,
        a.input_sha256
    );

    await assert.rejects(
        h65Experiment(
            {...scope,world:'historical'},
            t,[0,1]
        )
    );

    console.log('SOCIAL MOBILITY CORE: 16/16 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

