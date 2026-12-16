

/* ATLAS 5.0C COUNTEREVIDENCE ENGINE */

function h52Classify(h,scans){

    const legs=[
        h.example.left,h.example.right
    ];

    const seen=new Map();

    const signature=r=>JSON.stringify([

        r.subject,r.object,r.predicate,
        r.polarity,r.date,r.end_date,
        r.decision,r.url,r.locator
    ]);

    for(const scan of scans){

        if(

            scan.rows.length!==
                Math.min(scan.total,scan.limit)

            ||new Set(
                scan.rows.map(r=>r.id)
            ).size!==scan.rows.length

        )throw Error('Incomplete bounded scan');

        for(const r of scan.rows){

            if(
                r.subject!==scan.id
                &&r.object!==scan.id
            )throw Error('Wrong entity scope');

            if(

                seen.has(r.id)

                &&signature(seen.get(r.id))
                    !==signature(r)

            )throw Error('Conflicting snapshot');

            seen.set(r.id,r);
        }
    }

    const hits=[];

    for(const r of seen.values()){

        const matched=legs.filter(l=>

            r.subject===l.subject

            &&r.object===l.object

            &&r.predicate===l.predicate

            &&r.polarity===-1
        );

        const direct=(

            r.subject===h.seed.id

            &&r.object===h.target.id

        )||(

            r.object===h.seed.id

            &&r.subject===h.target.id
        );

        if(matched.length||direct){

            hits.push({

                record:r,

                kind:matched.length
                    ?'opposite_polarity_candidate'
                    :'direct_context',

                matched_leg_ids:matched.map(
                    l=>l.id
                ),

                verdict:null
            });
        }
    }

    return hits.sort((a,b)=>

        a.record.id<b.record.id?-1:

        a.record.id>b.record.id?1:0
    );
}



const assert=require('node:assert/strict');

const h={

    seed:{id:'a'},

    target:{id:'c'},

    example:{

        left:{
            id:'L',
            subject:'a',
            object:'b',
            predicate:'p'
        },

        right:{
            id:'R',
            subject:'b',
            object:'c',
            predicate:'q'
        }
    }
};

const a={

    id:'n',

    subject:'a',

    object:'b',

    predicate:'p',

    polarity:-1,

    date:'1964'
};

const direct={

    id:'d',

    subject:'a',

    object:'c',

    predicate:'x',

    polarity:1
};

const wrong={

    ...a,

    id:'w',

    subject:'b',

    object:'a'
};

const scans=[

    {

        id:'a',

        total:3,

        limit:200,

        rows:[a,direct,wrong]
    },

    {

        id:'c',

        total:1,

        limit:200,

        rows:[direct]
    }
];

const r=h52Classify(h,scans);

assert.equal(r.length,2);

assert.equal(r[0].kind,'direct_context');

assert.equal(r[1].kind,'opposite_polarity_candidate');

assert.deepEqual(r[1].matched_leg_ids,['L']);

assert.equal(r[1].verdict,null);

assert.throws(()=>h52Classify(

    h,[{...scans[0],total:4}]
));

assert.throws(()=>h52Classify(

    h,[{...scans[0],rows:[a,a,wrong]}]
));

assert.throws(()=>h52Classify(

    h,[{

        ...scans[0],

        rows:[a,direct,{

            ...wrong,subject:'x',object:'y'
        }]
    }]
));

assert.throws(()=>h52Classify(

    h,[scans[0],{

        ...scans[1],

        rows:[{...direct,polarity:-1}]
    }]
));

console.log('COUNTEREVIDENCE CORE: 9/9 PASS');

