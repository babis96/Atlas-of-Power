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


/* ATLAS 6.0D INPUT OUTPUT LABORATORY */

function h63Solve(table,shock){

    const {sectors,Z,x,y,other}=table;

    const n=sectors?.length;

    const integer=(v,lo=0)=>
        Number.isSafeInteger(v)&&v>=lo&&v<=1e9;

    const vector=(v,lo=0)=>
        Array.isArray(v)
        &&v.length===n
        &&v.every(t=>integer(t,lo));

    if(
        !Array.isArray(sectors)
        ||n<2||n>6
        ||sectors.some(s=>
            typeof s!=='string'
            ||!s.trim()
            ||s!==s.trim()
            ||s.length>60
        )
        ||new Set(sectors).size!==n
        ||!vector(x,1)
        ||!vector(y)
        ||!vector(other,1)
        ||!vector(shock,-1e9)
        ||!Array.isArray(Z)
        ||Z.length!==n
        ||!Z.every(r=>vector(r))
    )throw Error('Invalid synthetic table');

    for(let i=0;i<n;i++){

        if(
            Z[i].reduce((a,b)=>a+b,0)+y[i]!==x[i]
            ||Z.reduce((a,r)=>a+r[i],0)+other[i]!==x[i]
        )throw Error(
            'Unbalanced row or column '+sectors[i]
        );

        if(y[i]+shock[i]<0)
            throw Error('Negative final demand');
    }

    const gcd=(a,b)=>{
        a=a<0n?-a:a;
        b=b<0n?-b:b;
        while(b)[a,b]=[b,a%b];
        return a;
    };

    function F(a,b=1n){
        a=BigInt(a);
        b=BigInt(b);
        if(!b)throw Error('Zero denominator');
        if(b<0n){a=-a;b=-b;}
        const g=gcd(a,b);
        return [a/g,b/g];
    }

    const add=(a,b)=>F(
        a[0]*b[1]+b[0]*a[1],a[1]*b[1]
    );

    const sub=(a,b)=>F(
        a[0]*b[1]-b[0]*a[1],a[1]*b[1]
    );

    const mul=(a,b)=>F(
        a[0]*b[0],a[1]*b[1]
    );

    const div=(a,b)=>F(
        a[0]*b[1],a[1]*b[0]
    );

    const str=a=>
        a[1]===1n
        ?String(a[0])
        :a[0]+'/'+a[1];

    const A=Z.map(
        r=>r.map((v,j)=>F(v,x[j]))
    );

    const B=A.map(
        (r,i)=>r.map(
            (v,j)=>sub(F(i===j?1:0),v)
        )
    );

    const M=B.map(
        (r,i)=>[...r,F(y[i]+shock[i])]
    );

    for(let j=0;j<n;j++){

        const pivot=M.findIndex(
            (r,i)=>i>=j&&r[j][0]!==0n
        );

        if(pivot<0)
            throw Error('Singular system');

        [M[j],M[pivot]]=[M[pivot],M[j]];

        const v=M[j][j];

        M[j]=M[j].map(t=>div(t,v));

        for(let i=0;i<n;i++){

            if(i===j)continue;

            const f=M[i][j];

            M[i]=M[i].map(
                (t,k)=>sub(t,mul(f,M[j][k]))
            );
        }
    }

    const out=M.map(r=>r[n]);

    for(let i=0;i<n;i++){

        const check=B[i].reduce(
            (sum,v,j)=>add(sum,mul(v,out[j])),
            F(0)
        );

        if(
            str(check)!==String(y[i]+shock[i])
            ||out[i][0]<0n
        )throw Error('Solution validation failed');
    }

    const delta=out.map(
        (v,i)=>sub(v,F(x[i]))
    );

    return {
        coefficients:A.map(r=>r.map(str)),
        final_demand:y.map((v,i)=>v+shock[i]),
        output:out.map(str),
        delta:delta.map(str),
        total_delta:str(delta.reduce(add,F(0))),
        balance_verified:true
    };
}

async function h63Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0D'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={
        method:'6.0D-leontief-v1',
        world:'synthetic',
        input,
        input_sha256:await h50Hash(input),
        parameters:{shock,seed:null},
        result:h63Solve(table,shock),
        assumptions:[
            'Synthetic domestic intermediate transactions; all entries use one common unspecified monetary unit.',
            'Fixed technical coefficients; strictly positive other-input residual per column ensures column sums below one.',
            'No capacity constraints, price changes, import feedback, substitution or causal inference.'
        ],
        historical_verification:false,
        automatic_claim_creation:false
    };

    return {
        ...run,
        fingerprint:await h50Hash(run)
    };
}

async function h63Verify(run){

    if(
        run.method!=='6.0D-leontief-v1'
        ||run.world!=='synthetic'
        ||h54Json(
            await h63Experiment(
                run.input.scope,
                run.input.table,
                run.parameters.shock
            )
        )!==h54Json(run)
    )throw Error('Experiment integrity mismatch');

    return run;
}


const assert=require('node:assert/strict');

const cases=[{"table": {"sectors": ["0", "1"], "Z": [[1, 3], [4, 6]], "x": [100, 110], "y": [96, 100], "other": [95, 101]}, "shock": [0, 0], "expected": {"coefficients": [["1/100", "3/110"], ["1/25", "3/55"]], "final_demand": [96, 100], "output": ["100", "110"], "delta": ["0", "0"], "total_delta": "0", "balance_verified": true}}, {"table": {"sectors": ["0", "1"], "Z": [[1, 3], [4, 6]], "x": [100, 110], "y": [96, 100], "other": [95, 101]}, "shock": [10, -5], "expected": {"coefficients": [["1/100", "3/110"], ["1/25", "3/55"]], "final_demand": [106, 95], "output": ["282725/2571", "540595/5142"], "delta": ["25625/2571", "-25025/5142"], "total_delta": "26225/5142", "balance_verified": true}}, {"table": {"sectors": ["0", "1"], "Z": [[1, 3], [4, 6]], "x": [100, 110], "y": [96, 100], "other": [95, 101]}, "shock": [-96, -100], "expected": {"coefficients": [["1/100", "3/110"], ["1/25", "3/55"]], "final_demand": [0, 0], "output": ["0", "0"], "delta": ["-100", "-110"], "total_delta": "-210", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2"], "Z": [[1, 3, 5], [4, 6, 1], [7, 2, 4]], "x": [100, 110, 120], "y": [91, 99, 107], "other": [88, 99, 110]}, "shock": [0, 0, 0], "expected": {"coefficients": [["1/100", "3/110", "1/24"], ["1/25", "3/55", "1/120"], ["7/100", "1/55", "1/30"]], "final_demand": [91, 99, 107], "output": ["100", "110", "120"], "delta": ["0", "0", "0"], "total_delta": "0", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2"], "Z": [[1, 3, 5], [4, 6, 1], [7, 2, 4]], "x": [100, 110, 120], "y": [91, 99, 107], "other": [88, 99, 110]}, "shock": [10, -5, 10], "expected": {"coefficients": [["1/100", "3/110", "1/24"], ["1/25", "3/55", "1/120"], ["7/100", "1/55", "1/30"]], "final_demand": [101, 94, 117], "output": ["26262100/237809", "2275400/21619", "31155600/237809"], "delta": ["2481200/237809", "-102690/21619", "2618520/237809"], "total_delta": "3970130/237809", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2"], "Z": [[1, 3, 5], [4, 6, 1], [7, 2, 4]], "x": [100, 110, 120], "y": [91, 99, 107], "other": [88, 99, 110]}, "shock": [-91, -99, -107], "expected": {"coefficients": [["1/100", "3/110", "1/24"], ["1/25", "3/55", "1/120"], ["7/100", "1/55", "1/30"]], "final_demand": [0, 0, 0], "output": ["0", "0", "0"], "delta": ["-100", "-110", "-120"], "total_delta": "-330", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3"], "Z": [[1, 3, 5, 7], [4, 6, 1, 3], [7, 2, 4, 6], [3, 5, 7, 2]], "x": [100, 110, 120, 130], "y": [84, 96, 101, 113], "other": [85, 94, 103, 112]}, "shock": [0, 0, 0, 0], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130"], ["1/25", "3/55", "1/120", "3/130"], ["7/100", "1/55", "1/30", "3/65"], ["3/100", "1/22", "7/120", "1/65"]], "final_demand": [84, 96, 101, 113], "output": ["100", "110", "120", "130"], "delta": ["0", "0", "0", "0"], "total_delta": "0", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3"], "Z": [[1, 3, 5, 7], [4, 6, 1, 3], [7, 2, 4, 6], [3, 5, 7, 2]], "x": [100, 110, 120, 130], "y": [84, 96, 101, 113], "other": [85, 94, 103, 112]}, "shock": [10, -5, 10, -5], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130"], ["1/25", "3/55", "1/120", "3/130"], ["7/100", "1/55", "1/30", "3/65"], ["3/100", "1/22", "7/120", "1/65"]], "final_demand": [94, 91, 111, 108], "output": ["16667237100/151267441", "15902922860/151267441", "19783184520/151267441", "1462014060/11635957"], "delta": ["1540493000/151267441", "-736495650/151267441", "1631091600/151267441", "-50660350/11635957"], "total_delta": "1776504400/151267441", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3"], "Z": [[1, 3, 5, 7], [4, 6, 1, 3], [7, 2, 4, 6], [3, 5, 7, 2]], "x": [100, 110, 120, 130], "y": [84, 96, 101, 113], "other": [85, 94, 103, 112]}, "shock": [-84, -96, -101, -113], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130"], ["1/25", "3/55", "1/120", "3/130"], ["7/100", "1/55", "1/30", "3/65"], ["3/100", "1/22", "7/120", "1/65"]], "final_demand": [0, 0, 0, 0], "output": ["0", "0", "0", "0"], "delta": ["-100", "-110", "-120", "-130"], "total_delta": "-460", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3", "4"], "Z": [[1, 3, 5, 7, 2], [4, 6, 1, 3, 5], [7, 2, 4, 6, 1], [3, 5, 7, 2, 4], [6, 1, 3, 5, 7]], "x": [100, 110, 120, 130, 140], "y": [82, 91, 100, 109, 118], "other": [79, 93, 100, 107, 121]}, "shock": [0, 0, 0, 0, 0], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130", "1/70"], ["1/25", "3/55", "1/120", "3/130", "1/28"], ["7/100", "1/55", "1/30", "3/65", "1/140"], ["3/100", "1/22", "7/120", "1/65", "1/35"], ["3/50", "1/110", "1/40", "1/26", "1/20"]], "final_demand": [82, 91, 100, 109, 118], "output": ["100", "110", "120", "130", "140"], "delta": ["0", "0", "0", "0", "0"], "total_delta": "0", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3", "4"], "Z": [[1, 3, 5, 7, 2], [4, 6, 1, 3, 5], [7, 2, 4, 6, 1], [3, 5, 7, 2, 4], [6, 1, 3, 5, 7]], "x": [100, 110, 120, 130, 140], "y": [82, 91, 100, 109, 118], "other": [79, 93, 100, 107, 121]}, "shock": [10, -5, 10, -5, 10], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130", "1/70"], ["1/25", "3/55", "1/120", "3/130", "1/28"], ["7/100", "1/55", "1/30", "3/65", "1/140"], ["3/100", "1/22", "7/120", "1/65", "1/35"], ["3/50", "1/110", "1/40", "1/26", "1/20"]], "final_demand": [92, 86, 110, 104, 128], "output": ["553479205150/5014148129", "529368898190/5014148129", "656382576180/5014148129", "631817708470/5014148129", "758465687210/5014148129"], "delta": ["52064392250/5014148129", "-22187396000/5014148129", "54684800700/5014148129", "-20021548300/5014148129", "56484949150/5014148129"], "total_delta": "121025197800/5014148129", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3", "4"], "Z": [[1, 3, 5, 7, 2], [4, 6, 1, 3, 5], [7, 2, 4, 6, 1], [3, 5, 7, 2, 4], [6, 1, 3, 5, 7]], "x": [100, 110, 120, 130, 140], "y": [82, 91, 100, 109, 118], "other": [79, 93, 100, 107, 121]}, "shock": [-82, -91, -100, -109, -118], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130", "1/70"], ["1/25", "3/55", "1/120", "3/130", "1/28"], ["7/100", "1/55", "1/30", "3/65", "1/140"], ["3/100", "1/22", "7/120", "1/65", "1/35"], ["3/50", "1/110", "1/40", "1/26", "1/20"]], "final_demand": [0, 0, 0, 0, 0], "output": ["0", "0", "0", "0", "0"], "delta": ["-100", "-110", "-120", "-130", "-140"], "total_delta": "-600", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3", "4", "5"], "Z": [[1, 3, 5, 7, 2, 4], [4, 6, 1, 3, 5, 7], [7, 2, 4, 6, 1, 3], [3, 5, 7, 2, 4, 6], [6, 1, 3, 5, 7, 2], [2, 4, 6, 1, 3, 5]], "x": [100, 110, 120, 130, 140, 150], "y": [78, 84, 97, 103, 116, 129], "other": [77, 89, 94, 106, 118, 123]}, "shock": [0, 0, 0, 0, 0, 0], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130", "1/70", "2/75"], ["1/25", "3/55", "1/120", "3/130", "1/28", "7/150"], ["7/100", "1/55", "1/30", "3/65", "1/140", "1/50"], ["3/100", "1/22", "7/120", "1/65", "1/35", "1/25"], ["3/50", "1/110", "1/40", "1/26", "1/20", "1/75"], ["1/50", "2/55", "1/20", "1/130", "3/140", "1/30"]], "final_demand": [78, 84, 97, 103, 116, 129], "output": ["100", "110", "120", "130", "140", "150"], "delta": ["0", "0", "0", "0", "0", "0"], "total_delta": "0", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3", "4", "5"], "Z": [[1, 3, 5, 7, 2, 4], [4, 6, 1, 3, 5, 7], [7, 2, 4, 6, 1, 3], [3, 5, 7, 2, 4, 6], [6, 1, 3, 5, 7, 2], [2, 4, 6, 1, 3, 5]], "x": [100, 110, 120, 130, 140, 150], "y": [78, 84, 97, 103, 116, 129], "other": [77, 89, 94, 106, 118, 123]}, "shock": [10, -5, 10, -5, 10, -5], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130", "1/70", "2/75"], ["1/25", "3/55", "1/120", "3/130", "1/28", "7/150"], ["7/100", "1/55", "1/30", "3/65", "1/140", "1/50"], ["3/100", "1/22", "7/120", "1/65", "1/35", "1/25"], ["3/50", "1/110", "1/40", "1/26", "1/20", "1/75"], ["1/50", "2/55", "1/20", "1/130", "3/140", "1/30"]], "final_demand": [88, 79, 107, 98, 126, 124], "output": ["106355380445700/964739167307", "304890315713060/2894217501921", "126179261722840/964739167307", "121369566817460/964739167307", "145850806703980/964739167307", "140501745634550/964739167307"], "delta": ["9881463715000/964739167307", "-13473609498250/2894217501921", "10410561646000/964739167307", "-4046524932450/964739167307", "10787323281000/964739167307", "-4209129461500/964739167307"], "total_delta": "54997473245900/2894217501921", "balance_verified": true}}, {"table": {"sectors": ["0", "1", "2", "3", "4", "5"], "Z": [[1, 3, 5, 7, 2, 4], [4, 6, 1, 3, 5, 7], [7, 2, 4, 6, 1, 3], [3, 5, 7, 2, 4, 6], [6, 1, 3, 5, 7, 2], [2, 4, 6, 1, 3, 5]], "x": [100, 110, 120, 130, 140, 150], "y": [78, 84, 97, 103, 116, 129], "other": [77, 89, 94, 106, 118, 123]}, "shock": [-78, -84, -97, -103, -116, -129], "expected": {"coefficients": [["1/100", "3/110", "1/24", "7/130", "1/70", "2/75"], ["1/25", "3/55", "1/120", "3/130", "1/28", "7/150"], ["7/100", "1/55", "1/30", "3/65", "1/140", "1/50"], ["3/100", "1/22", "7/120", "1/65", "1/35", "1/25"], ["3/50", "1/110", "1/40", "1/26", "1/20", "1/75"], ["1/50", "2/55", "1/20", "1/130", "3/140", "1/30"]], "final_demand": [0, 0, 0, 0, 0, 0], "output": ["0", "0", "0", "0", "0", "0"], "delta": ["-100", "-110", "-120", "-130", "-140", "-150"], "total_delta": "-750", "balance_verified": true}}];

for(const c of cases)
    assert.deepEqual(
        h63Solve(c.table,c.shock),
        c.expected
    );

console.log(
    'INDEPENDENT INPUT OUTPUT SCENARIOS:',
    cases.length+'/'+cases.length,'PASS'
);
