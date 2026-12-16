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



/* ATLAS 5.0D RESEARCH BRAIN */

async function h53Build(synthesis,preset){

    const {scope,sections,fingerprint}=synthesis;

    if(scope.world!=='historical')
        throw Error('World mismatch');

    const rows=sections.flatMap(x=>x.records);

    if(

        rows.length!==synthesis.claim_total

        ||new Set(
            rows.map(r=>r.id)
        ).size!==rows.length

    )throw Error('Invalid synthesis');

    const rules=[

        [
            'contested',

            r=>r.decision==='contested',

            3,2,

            'Επανεξέταση αμφισβητούμενων καταχωρίσεων'
        ],

        [
            'missing_locator',

            r=>!r.locator||!r.url,

            3,2,

            'Αναζήτηση ακριβούς πηγής και locator'
        ],

        [
            'missing_date',

            r=>!r.date,

            2,2,

            'Αναζήτηση χρονολόγησης'
        ],

        [
            'unreviewed',

            r=>r.decision==='unreviewed',

            2,1,

            'Αξιολόγηση καταχωρίσεων'
        ],

        [
            'not_indexed',

            r=>!r.pages?.length,

            1,2,

            'Έλεγχος πρόσβασης σε πρωτογενή σελίδα'
        ]
    ];

    const tasks=[];

    async function add(
        kind,category,records,impact,effort,title
    ){

        records=[...records].sort(

            (a,b)=>a.id<b.id?-1:a.id>b.id?1:0
        );

        const identity={

            method:'5.0D',

            scope,

            kind,

            category
        };

        const id=await h50Hash(identity);

        const input=await h50Hash({

            identity,records
        });

        tasks.push({

            ...identity,

            id,input,title,impact,effort,

            claim_ids:records.map(r=>r.id),

            records,

            priority:impact*3-effort,

            historical_verification:false
        });
    }

    for(const section of sections){

        for(const [

            kind,test,impact,effort,title

        ] of rules){

            const hits=section.records.filter(test);

            if(hits.length){

                await add(

                    kind,section.category,

                    hits,impact,effort,title
                );
            }
        }
    }

    const expected={

        bank:['ownership','finance','roles'],

        person:['biography','roles','family']
    };

    if(!scope.category){

        const present=new Set(

            rows.map(r=>r.category)
        );

        for(const category of expected[preset]||[]){

            if(!present.has(category)){

                await add(

                    'unrecorded_topic',

                    category,

                    [],1,3,

                    'Διερεύνηση μη καταγεγραμμένης θεματικής'
                );
            }
        }
    }

    tasks.sort(

        (a,b)=>b.priority-a.priority||

        (a.id<b.id?-1:a.id>b.id?1:0)
    );

    const payload={

        method:'5.0D',

        scope,preset,

        source_fingerprint:fingerprint,

        tasks,

        priority_model:

            'ordinal heuristic: 3*impact-effort; neither calibrated probability nor measured cost',

        historical_verification:false
    };

    return {

        ...payload,

        fingerprint:await h50Hash(payload)
    };
}





const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const a={

        id:'a',

        category:'finance',

        decision:'unreviewed',

        date:'',

        url:'',

        locator:'',

        pages:[]
    };

    const b={

        id:'b',

        category:'finance',

        decision:'contested',

        date:'1974',

        url:'x',

        locator:'p',

        pages:[{}]
    };

    const s={

        scope:{

            world:'historical',

            id:'n',

            year:'',

            category:''
        },

        sections:[{

            category:'finance',

            records:[a,b]
        }],

        claim_total:2,

        fingerprint:'demo'
    };

    const r=await h53Build(s,'bank');

    assert.equal(r.tasks.length,7);

    assert.equal(

        r.tasks.filter(

            x=>x.kind==='unrecorded_topic'

        ).length,2
    );

    assert.equal(

        r.tasks.find(

            x=>x.kind==='missing_locator'

        ).claim_ids[0],'a'
    );

    assert.deepEqual(

        r,await h53Build(s,'bank')
    );

    assert.equal(

        (await h53Build({

            ...s,

            scope:{...s.scope,category:'finance'}

        },'bank')).tasks.length,5
    );

    await assert.rejects(

        h53Build({...s,claim_total:3},'bank')
    );

    await assert.rejects(

        h53Build({

            ...s,

            scope:{...s.scope,world:'synthetic'}

        },'bank')
    );

    const c=await h53Build({

        ...s,

        sections:[{

            category:'finance',

            records:[{...a,date:'1974'},b]
        }]

    },'bank');

    assert(

        !c.tasks.some(x=>x.kind==='missing_date')
    );

    assert.equal(

        c.tasks.find(x=>x.kind==='contested').input,

        r.tasks.find(x=>x.kind==='contested').input
    );

    console.log('RESEARCH BRAIN CORE: 9/9 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

