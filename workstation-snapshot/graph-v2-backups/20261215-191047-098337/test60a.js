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


/* ATLAS 6.0A COMPUTATIONAL HISTORICAL LABORATORY */

function h60Check(scope,g){

    if(
        scope.world!=='historical'
        ||g.method!=='TB150-UX03B'
        ||g.unsupported_layer!==false
        ||g.historical_verification!==false
        ||g.membership_inferred!==false
        ||g.year!==scope.year
        ||g.layer!==scope.category
        ||g.review!==scope.review
        ||g.members.length!==1
        ||g.members[0]!==scope.id
        ||!Array.isArray(g.nodes)
        ||!Array.isArray(g.edges)
        ||g.nodes.length<1
        ||g.nodes.length>80
        ||!/^[a-f0-9]{64}$/.test(g.fingerprint)
    )throw Error('Invalid historical snapshot scope');

    const ids=new Set(g.nodes.map(n=>n.id));

    if(
        ids.size!==g.nodes.length
        ||!ids.has(scope.id)
        ||g.nodes.some(n=>
            typeof n.id!=='string'
            ||!n.id
            ||n.member!==(n.id===scope.id)
        )
    )throw Error('Invalid node set');

    const pairs=new Set(),claims=new Set();

    for(const e of g.edges){

        const key=JSON.stringify([e.a,e.b].sort());

        if(
            e.a===e.b
            ||!ids.has(e.a)
            ||!ids.has(e.b)
            ||pairs.has(key)
            ||!Array.isArray(e.claims)
            ||!e.claims.length
        )throw Error('Invalid edge set');

        pairs.add(key);

        for(const r of e.claims){

            if(
                typeof r.id!=='string'
                ||!r.id
                ||claims.has(r.id)
                ||!(
                    (r.subject===e.a&&r.object===e.b)
                    ||(r.subject===e.b&&r.object===e.a)
                )
            )throw Error('Invalid claim endpoints');

            claims.add(r.id);
        }
    }

    if(
        claims.size!==g.claim_total
        ||![g.boundary_edges,g.omitted_candidates]
            .every(x=>Number.isSafeInteger(x)&&x>=0)
    )throw Error('Invalid graph coverage');
}

const h60Pairs=n=>n*(n-1)/2;

function h60Measure(g,removed=null){

    const ids=g.nodes.map(n=>n.id)
        .filter(id=>id!==removed);

    const adj=new Map(ids.map(id=>[id,[]]));

    let edges=0;

    for(const e of g.edges){

        if(!adj.has(e.a)||!adj.has(e.b))continue;

        adj.get(e.a).push(e.b);

        adj.get(e.b).push(e.a);

        edges++;
    }

    const seen=new Set(),sizes=[];

    let connected=0,isolates=0;

    const sizeByNode=new Map();

    for(const id of ids){

        if(seen.has(id))continue;

        const component=[id];

        seen.add(id);

        for(let i=0;i<component.length;i++){

            for(const peer of adj.get(component[i])){

                if(!seen.has(peer)){

                    seen.add(peer);

                    component.push(peer);
                }
            }
        }

        const n=component.length;

        sizes.push(n);

        connected+=h60Pairs(n);

        if(n===1)isolates++;

        for(const x of component)

            sizeByNode.set(x,n);
    }

    sizes.sort((a,b)=>b-a);

    return {

        nodes:ids.length,
        edges,
        components:sizes,
        connected_pairs:connected,
        isolates,
        largest:sizes[0]||0,
        sizeByNode
    };
}

async function h60Experiment(scope,g,target){

    h60Check(scope,g);

    if(!g.nodes.some(n=>n.id===target))

        throw Error('Unknown scenario node');

    const {sizeByNode,...baseline}=h60Measure(g);

    const sweep=g.nodes.map(n=>{

        const {
            sizeByNode:ignored,...after
        }=h60Measure(g,n.id);

        const endpoint_loss=sizeByNode.get(n.id)-1;

        const lost_pairs=

            baseline.connected_pairs-after.connected_pairs;

        const fragmentation=lost_pairs-endpoint_loss;

        if(fragmentation<0)

            throw Error('Pair accounting mismatch');

        return {

            id:n.id,
            after,
            endpoint_loss,
            lost_pairs,
            fragmentation
        };

    }).sort((a,b)=>

        b.fragmentation-a.fragmentation

        ||(a.id<b.id?-1:a.id>b.id?1:0)
    );

    const input={scope,system:g};

    const result={

        method:'6.0A-node-removal-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{

            target,

            intervention:'delete_one_vertex_and_incident_edges',

            seed:null
        },

        estimand:

            'lost undirected connected pairs in the frozen induced graph',

        units:'nodes, edges, unordered vertex pairs',

        baseline,

        denominator_pairs:h60Pairs(baseline.nodes),

        selected:sweep.find(r=>r.id===target),

        sweep,

        missingness:{

            boundary_edges:g.boundary_edges,

            omitted_candidates:g.omitted_candidates,

            node_cap:g.node_cap
        },

        assumptions:[

            'Unweighted undirected simple graph; recorded relations only.',

            'Fixed induced node set; no rewiring or behavioral response.',

            'All surviving nodes retain their original identities.'
        ],

        limitations:[

            'Topology sensitivity only; not a causal estimate, economic loss or historical event.',

            'Coverage, temporal and identity uncertainties remain; no inference outside the frozen graph.',

            'No primary source bytes embedded.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {

        ...result,

        fingerprint:await h50Hash(result)
    };
}


async function h60Verify(run){

    if(

        run.world!=='synthetic'

        ||run.method!=='6.0A-node-removal-v1'

    )throw Error('Invalid experiment archive');

    const rebuilt=await h60Experiment(

        run.input.scope,

        run.input.system,

        run.parameters.target
    );

    if(h54Json(rebuilt)!==h54Json(run))

        throw Error('Experiment integrity mismatch');

    return rebuilt;
}





const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const scope={

        world:'historical',

        id:'a',

        year:'1964',

        category:'ownership',

        review:''
    };

    const edge=(a,b)=>({

        a,b,

        claims:[{

            id:a+b,

            subject:a,

            object:b
        }]
    });

    const g={

        method:'TB150-UX03B',

        unsupported_layer:false,

        historical_verification:false,

        membership_inferred:false,

        year:'1964',

        layer:'ownership',

        review:'',

        members:['a'],

        nodes:['a','b','c','d'].map(

            id=>({id,member:id==='a'})
        ),

        edges:[edge('a','b'),edge('b','c')],

        claim_total:2,

        boundary_edges:1,

        omitted_candidates:0,

        node_cap:80,

        fingerprint:'a'.repeat(64)
    };

    const x=await h60Experiment(scope,g,'b');

    assert.equal(x.baseline.connected_pairs,3);

    assert.equal(x.denominator_pairs,6);

    assert.deepEqual(x.baseline.components,[3,1]);

    assert.equal(x.selected.after.connected_pairs,0);

    assert.equal(x.selected.endpoint_loss,2);

    assert.equal(x.selected.fragmentation,1);

    assert.equal(x.sweep.length,4);

    assert.equal(

        x.sweep.find(r=>r.id==='a').fragmentation,0
    );

    assert.equal(

        x.sweep.find(r=>r.id==='d').lost_pairs,0
    );

    assert.equal(x.world,'synthetic');

    assert.deepEqual(x,await h60Experiment(scope,g,'b'));

    assert.notEqual(

        x.fingerprint,

        (await h60Experiment(scope,g,'a')).fingerprint
    );

    await assert.rejects(h60Experiment(scope,g,'z'));

    await assert.rejects(h60Experiment(

        {...scope,world:'synthetic'},g,'b'
    ));

    await assert.rejects(h60Experiment(

        scope,{...g,edges:[...g.edges,g.edges[0]]},'b'
    ));

    await assert.rejects(h60Experiment(

        scope,{...g,claim_total:3},'b'
    ));

    console.log('LAB CORE: 16/16 PASS');

    await h60Verify(x);

    const tampered=structuredClone(x);

    tampered.selected.fragmentation=999;

    await assert.rejects(h60Verify(tampered));

    console.log('EXPERIMENT ARCHIVE INTEGRITY: PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

