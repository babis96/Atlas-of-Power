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

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const t={
        sectors:['A','B'],
        Z:[[20,10],[30,20]],
        x:[100,100],
        y:[70,50],
        other:[50,70]
    };

    const r=h63Solve(t,[10,0]);

    assert.deepEqual(r.output,['6900/61','6400/61']);
    assert.deepEqual(r.delta,['800/61','300/61']);
    assert.equal(r.total_delta,'1100/61');

    assert.deepEqual(
        h63Solve(t,[0,0]).output,['100','100']
    );

    assert.deepEqual(
        h63Solve(t,[-70,-50]).output,['0','0']
    );

    assert.throws(
        ()=>h63Solve({...t,y:[71,50]},[0,0])
    );

    assert.throws(
        ()=>h63Solve({...t,other:[49,70]},[0,0])
    );

    assert.throws(()=>h63Solve(t,[-71,0]));

    assert.throws(
        ()=>h63Solve({...t,other:[0,70]},[0,0])
    );

    assert.throws(
        ()=>h63Solve({...t,sectors:['A','A']},[0,0])
    );

    assert.throws(()=>h63Solve(t,[0.5,0]));

    const scope={
        world:'synthetic',
        method:'6.0D',
        context:{world:'historical',id:'a'}
    };

    const a=await h63Experiment(scope,t,[10,0]);

    assert.deepEqual(await h63Verify(a),a);

    await assert.rejects(h63Verify({...a,result:{}}));

    await assert.rejects(
        h63Experiment(
            {...scope,world:'historical'},t,[10,0]
        )
    );

    assert.equal(
        (await h63Experiment(scope,t,[0,0])).input_sha256,
        a.input_sha256
    );

    console.log('INPUT OUTPUT CORE: 15/15 PASS');

})().catch(e=>{
    console.error(e);
    process.exitCode=1;
});

