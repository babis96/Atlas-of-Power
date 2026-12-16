from pathlib import Path
from datetime import datetime
import hashlib,json,sys,types
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"dd3b23fd2dd3c89689d5d805f52582bc53a180d4b7ea9ff8d3df444bba3b223e",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"afb47b066af42fa7a6e495ffa7ee883487cd7c7c6643fe9d3118b58ebdd431ef",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"a9b30ac2c0f2dd6b41ce8e4ed6ebc580fc60b004819518d23d29b9625c104122"
}

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

PEER="src:1c82da1f308bd69c8ff8ab8277a2e792d599327db22af5712bfddc9f116b6b04"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXTENSION=r"""

# ATLAS TB150 UX-03B SYSTEM CANVAS

from collections import defaultdict, Counter
from contextlib import closing
from pathlib import Path
import sqlite3

_readux03a_system=read


def ux03b_scope(edges,members,cap=80):

    adj=defaultdict(set)

    for a,b in edges:

        adj[a].add(b)
        adj[b].add(a)

    dist={m:0 for m in members}

    front=set(members)

    omitted=set()

    for depth in (1,2):

        candidates=sorted(
            set().union(
                *(adj[n] for n in front)
            )-dist.keys()
        ) if front else []

        take=candidates[
            :max(0,cap-len(dist))
        ]

        omitted.update(
            candidates[len(take):]
        )

        front=set(take)

        dist.update({
            n:depth for n in take
        })

    inside={
        p:v for p,v in sorted(edges.items())
        if p[0] in dist and p[1] in dist
    }

    boundary=sum(
        (a in dist)!=(b in dist)
        for a,b in edges
    )

    return (
        dist,
        inside,
        boundary,
        len(omitted-dist.keys())
    )


def ux03b_test():

    e={
        ('a','b'):[1],
        ('b','c'):[2],
        ('c','d'):[3],
        ('x','y'):[4]
    }

    d,g,b,o=ux03b_scope(e,['a'])

    assert d=={'a':0,'b':1,'c':2}

    assert len(g)==2 and b==1 and o==0

    d,g,b,o=ux03b_scope(e,['a','x'])

    assert d['x']==0 and d['y']==1 and len(g)==3

    assert ux03b_scope(
        e,['a','x']
    )==ux03b_scope(
        dict(reversed(list(e.items()))),
        ['x','a']
    )

    d,g,b,o=ux03b_scope(e,['a'],2)

    assert d=={'a':0,'b':1} and o==1 and b==1

    assert ux03b_scope(
        {},['a']
    )[0]=={'a':0}

    assert ux03b_scope(
        e,['a','d']
    )[0]['d']==0

    print('SYSTEM SCOPE CORE: 7/7 PASS')


def ux03b_system(c,e,t,decisions,p):

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    year=p.get('year','')

    layer=p.get('category','')

    review=p.get('review','')

    window=t36_bounds(year) if year else None

    if year and window is None:
        raise ValueError('Invalid date')

    if layer and layer not in (
        *T36_LAYERS,'biography'
    ):

        raise ValueError('Unsupported system layer')

    if review not in ('','accepted'):
        raise ValueError('Invalid review')

    supplied=p.get('members','')

    members=sorted(
        set(supplied.split('|'))
    ) if supplied else [eid]

    if (
        not 1<=len(members)<=12
        or any(not info(c,m) for m in members)
    ):

        raise ValueError('Invalid member set')

    unsupported=layer=='biography'

    all_edges={} if unsupported else d45_edges(

        c,decisions,

        d45_pages(e,t),

        window,layer,review
    )

    dist,inside,boundary,omitted=ux03b_scope(
        all_edges,members
    )

    adj=d45d_adj(
        sorted(dist),inside
    )

    partition=d45d_partition(adj)

    nodes=[
        dict(
            info(c,n),
            distance=dist[n],
            member=n in members
        )
        for n in sorted(dist)
    ]

    pairs=[]

    for (a,b),rows in inside.items():

        claims=[]

        for r in sorted(
            rows,key=lambda x:x['id']
        ):

            v=c.execute(
                'SELECT subject,object FROM claim WHERE id=?',
                (r['id'],)
            ).fetchone()

            if v is None or set(v)!={a,b}:

                raise ValueError(
                    'System endpoint mismatch'
                )

            claims.append(dict(

                id=r['id'],

                subject=v[0],

                object=v[1],

                layer=r['layer'],

                predicate=r['predicate'],

                decision=r['decision'],

                pk=r.get('pk')
            ))

        pairs.append(dict(

            a=a,

            b=b,

            internal=a in members and b in members,

            claims=claims
        ))

    result=dict(

        method='TB150-UX03B',

        members=members,

        year=year,

        layer=layer,

        review=review,

        unsupported_layer=unsupported,

        nodes=nodes,

        edges=pairs,

        communities=partition['groups'],

        community_jaccard=partition['jaccard'],

        community_converged=partition['converged'],

        boundary_edges=boundary,

        omitted_candidates=omitted,

        internal_edges=sum(
            x['internal'] for x in pairs
        ),

        claim_total=sum(
            len(x['claims']) for x in pairs
        ),

        node_cap=80,

        historical_verification=False,

        membership_inferred=False,

        geography_inferred=False
    )

    result['fingerprint']=cube_digest(result)

    return result


def ux03b_locate(c,decisions,p):

    c.row_factory=sqlite3.Row

    cid=p.get('claim','')

    eid=p.get('id','')

    year=p.get('year','')

    cat=p.get('category','')

    row=c.execute(
        'SELECT subject,object FROM claim WHERE id=?',
        (cid,)
    ).fetchone()

    if not row or not row[1]:
        raise ValueError('Unknown relation')

    target=eid if eid in tuple(row) else row[0]

    y=network_year(year) if year else None

    if year and y is None:
        raise ValueError('Invalid year')

    rows=[
        r for r in dossier_rows(
            c,decisions,target
        )
        if dossier_at(r,y)
        and (not cat or r['category']==cat)
    ]

    rows.sort(
        key=lambda r:(
            r['start'] is None,
            -(r['start'] or 0),
            r['predicate'],
            r['id']
        )
    )

    for i,r in enumerate(rows):

        if (
            r['id']==cid
            and r['graph_eligible']
            and r['polarity']==1
            and r['decision'] not in (
                'rejected','contested'
            )
        ):

            return dict(
                found=True,
                entity=target,
                offset=25*(i//25),
                claim=cid
            )

    return dict(found=False,claim=cid)


def read(data,p):

    mode=p.get('mode')

    if mode not in (
        'ux03b_context','ux03b_locate'
    ):

        return _readux03a_system(data,p)

    import atlas_ownership as ownership

    data=Path(data)

    with closing(
        ownership.readonly(data/DBNAME)
    ) as c, closing(
        ownership.readonly(
            data/'atlas_review_304.sqlite'
        )
    ) as rc, closing(
        ownership.readonly(data/E42_DB)
    ) as e, closing(
        ownership.readonly(data/E44_DB)
    ) as t:

        for db in (c,rc,e,t):
            db.execute('BEGIN')

        decisions=ownership.latest(rc)

        if mode=='ux03b_locate':

            return ux03b_locate(
                c,decisions,p
            )

        d=ux03_query(
            c,e,t,decisions,p
        )

        d['system']=ux03b_system(
            c,e,t,decisions,p
        )

        return d

"""

JS=r'''

 function ux03bMembers(s){

    return s.collection.startsWith('system:')

        ?s.collection.slice(7):'';
 }

 const ux03bPages=new Map();

 function ux03bRender(box,d,s){

    const g=d.system;

    box.dataset.systemFingerprint=g.fingerprint;

    const nodes=new Map(
        g.nodes.map(n=>[n.id,n])
    );

    const memberSet=new Set(g.members);

    const members=E(
        'section',null,'ux03b-members'
    );

    const setMembers=ids=>move({

        collection:'system:'+

            Array.from(new Set(ids))

            .sort().join('|'),

        offset:0
    });

    members.append(

        E('h4',
            'Ρητά επιλεγμένα μέλη του συστήματος'),

        E('p',

            'Οι υπόλοιποι κόμβοι είναι ερευνητικό '+
            'περιβάλλον, όχι μέλη ή θυγατρικές.')
    );

    for(const id of g.members){

        const row=E(
            'div',null,'ux03b-member'
        );

        row.dataset.memberId=id;

        row.append(E(
            'strong',nodes.get(id).label
        ));

        if(g.members.length>1){

            row.append(B(

                'Αφαίρεση',

                ()=>setMembers(
                    g.members.filter(x=>x!==id)
                )
            ));
        }

        members.append(row);
    }

    const candidates=g.nodes.filter(
        n=>!memberSet.has(n.id)
    );

    const pick=options(

        candidates.map(n=>[n.id,n.label]),

        'Πρόσθεσε μέλος'
    );

    pick.className='ux03b-member-pick';

    const add=B(

        'Προσθήκη μέλους',

        ()=>setMembers([
            ...g.members,pick.value
        ]),

        'ux03b-add'
    );

    add.disabled=
        !candidates.length||g.members.length>=12;

    members.append(

        pick,add,

        B(

            'Νέο σύστημα από την τρέχουσα οντότητα',

            ()=>move({
                collection:'',
                offset:0
            })
        )
    );

    box.append(

        members,

        E('p',

            `${g.nodes.length} κόμβοι · `+

            `${g.edges.length} ζεύγη · `+

            `${g.claim_total} ισχυρισμοί · `+

            `${g.internal_edges} εσωτερικά ζεύγη`),

        E('small',

            `${g.boundary_edges} ακμές προς το εξωτερικό · `+

            `${g.omitted_candidates} υποψήφιοι εκτός ορίου. `+

            'Δύο βήματα, έως 80 κόμβοι, έως 12 ρητά μέλη.')
    );

    if(g.unsupported_layer){

        box.append(E(
            'p',
            'Δεν υπάρχει ειδική δικτυακή προβολή '+
            'για τη βιογραφική θεματική.'
        ));
    }

    const select=async r=>{

        const before=JSON.stringify(S.get());

        const a=await req({

            mode:'ux03b_locate',

            id:s.entity,

            claim:r.id,

            year:s.year,

            category:s.facet
        });

        if(
            before!==JSON.stringify(S.get())
            ||!dialog.open
        )return;

        if(!a.found){

            throw Error(

                'Η εγγραφή δεν ανήκει στο ίδιο '+
                'χρονικό/θεματικό εύρος του φακέλου. '+
                'Δες την αρχική εγγραφή.'
            );
        }

        S.scope({

            page:'entity',

            entity:a.entity,

            offset:a.offset,

            collection:'system:'+g.members.join('|')
        });

        S.claim(r.id);

        return render();
    };

    if(s.level===4){

        const wrap=E(
            'div',null,'ux03-scroll'
        );

        const svg=(tag,attrs={},txt)=>{

            const a=document.createElementNS(
                'http://www.w3.org/2000/svg',tag
            );

            for(const [k,v] of Object.entries(attrs))
                a.setAttribute(k,String(v));

            if(txt!==undefined)a.textContent=txt;

            return a;
        };

        const v=svg('svg',{

            viewBox:'0 0 1000 760',

            class:'ux03-svg',

            role:'group',

            'aria-label':'Δομικό σύστημα δύο βημάτων'
        });

        const pos=new Map();

        for(const depth of [0,1,2]){

            const ns=g.nodes.filter(
                n=>n.distance===depth
            );

            const rad=[75,235,345][depth];

            ns.forEach((n,i)=>{

                const angle=
                    2*Math.PI*i/ns.length-Math.PI/2;

                pos.set(n.id,[

                    500+rad*Math.cos(angle),

                    380+rad*Math.sin(angle)
                ]);
            });
        }

        const visible=g.edges.slice(0,160);

        const selectedEdge=g.edges.find(

            e=>e.claims.some(
                r=>r.id===s.selected
            )
        );

        if(
            selectedEdge&&
            !visible.includes(selectedEdge)
        ){

            visible[visible.length-1]=selectedEdge;
        }

        for(const e of visible){

            const [x1,y1]=pos.get(e.a);

            const [x2,y2]=pos.get(e.b);

            const selected=e.claims.some(
                r=>r.id===s.selected
            );

            const line=svg('line',{

                x1,y1,x2,y2,

                stroke:selected?'#ab763b':

                    e.internal?'#185a4c':'#a6b4ae',

                'stroke-width':

                    selected?4:e.internal?2:1,

                opacity:selected?1:.7
            });

            line.append(svg('title',{},

                nodes.get(e.a).label+' / '+

                nodes.get(e.b).label+' · '+

                e.claims.length
            ));

            v.append(line);
        }

        for(const n of g.nodes){

            const [cx,cy]=pos.get(n.id);

            const el=svg('g',{

                role:'button',

                tabindex:0,

                'aria-label':n.label,

                'data-node-id':n.id
            });

            el.append(

                svg('circle',{

                    cx,cy,

                    r:n.member?12:6,

                    fill:n.member?'#185a4c':'#fffefa',

                    stroke:'#185a4c',

                    'stroke-width':2
                }),

                svg('title',{},n.label)
            );

            if(n.member){

                el.append(svg('text',{

                    x:cx+15,

                    y:cy+4,

                    'font-size':14

                },n.label.slice(0,24)));
            }

            const go=()=>{

                S.scope({

                    entity:n.id,

                    page:'entity',

                    offset:0,

                    collection:'system:'+g.members.join('|')
                });

                return render();
            };

            el.addEventListener('click',go);

            el.addEventListener('keydown',e=>{

                if(e.key==='Enter'||e.key===' '){

                    e.preventDefault();

                    go();
                }
            });

            v.append(el);
        }

        wrap.append(v);

        box.append(

            wrap,

            E('small',

                `Δομική θέση, όχι γεωγραφία. `+

                `${visible.length}/${g.edges.length} ζεύγη στον γράφο· `+

                'όλες οι καταχωρίσεις στον πίνακα. '+

                'Οι γραμμές ομαδοποιούν σχέσεις '+
                'χωρίς να υποδηλώνουν κατεύθυνση.')
        );

    }else{

        box.append(

            E('h4','Υποψήφιες δομικές κοινότητες'),

            E('p',

                'Αλγοριθμική ομαδοποίηση, όχι ιστορικές ή νομικές ομάδες. '+

                'Συμφωνία δύο σειρών ενημέρωσης: '+

                (g.community_jaccard??'μη ορισμένη')+

                ' · σύγκλιση '+

                g.community_converged.map(
                    x=>x?'ναι':'όχι'
                ).join('/')
            )
        );

        for(const group of g.communities){

            const card=E(
                'details',null,'ux03b-community'
            );

            card.append(E(
                'summary',group.length+' οντότητες'
            ));

            for(const id of group){

                const n=nodes.get(id);

                const b=B(

                    n.label+(n.member?' · ρητό μέλος':''),

                    ()=>move({

                        entity:id,

                        page:'entity',

                        offset:0,

                        collection:'system:'+g.members.join('|')
                    })
                );

                b.dataset.nodeId=id;

                card.append(b);
            }

            box.append(card);
        }
    }

    const index=g.edges.findIndex(

        e=>e.claims.some(
            r=>r.id===s.selected
        )
    );

    const key=g.fingerprint+'|'+(s.selected||'');

    const max=Math.max(
        0,Math.ceil(g.edges.length/20)-1
    );

    const page=Math.min(

        max,

        ux03bPages.get(key)??

            Math.max(0,Math.floor(index/20))
    );

    const list=E(
        'section',null,'ux03b-edges'
    );

    list.append(E(
        'h4','Καταχωρίσεις συστήματος'
    ));

    for(const e of g.edges.slice(
        page*20,(page+1)*20
    )){

        const card=E(
            'details',null,'ux03b-pair'
        );

        card.dataset.pair=JSON.stringify([
            e.a,e.b
        ]);

        card.open=e.claims.some(
            r=>r.id===s.selected
        );

        card.append(E(

            'summary',

            nodes.get(e.a).label+' / '+

            nodes.get(e.b).label+' · '+

            e.claims.length+

            (e.internal?' · εσωτερικό':'')
        ));

        for(const r of e.claims){

            const row=E(
                'div',null,'ux03b-evidence'
            );

            const b=B(

                nodes.get(r.subject).label+' → '+

                nodes.get(r.object).label+' · '+

                r.predicate+' · '+r.decision,

                ()=>select(r),

                'ux03b-claim'
            );

            b.dataset.claimId=r.id;

            b.setAttribute(

                'aria-pressed',

                String(s.selected===r.id)
            );

            row.append(b);

            if(r.pk!=null){

                row.append(B(
                    'Αρχική εγγραφή',
                    ()=>detail(r.pk)
                ));
            }

            card.append(row);
        }

        list.append(card);
    }

    const turn=i=>{

        ux03bPages.set(key,i);

        return render();
    };

    const prev=B(
        '← Ζεύγη',()=>turn(page-1)
    );

    const next=B(
        'Ζεύγη →',()=>turn(page+1)
    );

    prev.disabled=page===0;

    next.disabled=page===max;

    list.append(

        prev,

        E('span',` ${page+1}/${max+1} `),

        next
    );

    box.append(list);
 }

'''

CSS=r'''

/* ATLAS TB150 UX-03B */

.ux03b-members,.ux03b-edges{
    padding:13px;
    margin:14px 0;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:7px;
}

.ux03b-member{
    display:flex;
    flex-wrap:wrap;
    align-items:center;
    justify-content:space-between;
    gap:8px;
    padding:9px;
    margin:6px 0;
    background:#edf5f2;
    border-left:3px solid #185a4c;
}

.ux03b-members select{
    max-width:100%;
    margin:5px 0;
}

.ux03b-members button{
    margin:4px;
}

.ux03b-pair,.ux03b-community{
    padding:12px;
    margin:8px 0;
    border:1px solid #d6ded5;
    border-radius:6px;
}

.ux03b-pair summary,.ux03b-community summary{
    cursor:pointer;
    font-weight:600;
}

.ux03b-evidence{
    display:flex;
    flex-wrap:wrap;
    gap:6px;
    margin:8px 0;
}

.ux03b-evidence button:first-child{
    flex:1 1 200px;
    text-align:left;
}

.ux03b-community button{
    margin:4px;
}

.ux03-svg g[data-node-id]{
    cursor:pointer;
}

.ux03-svg g[data-node-id]:focus-visible{
    outline:3px solid #ab763b;
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlasux03a_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlasux03a_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='TB150-UX03A'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(
        'atlasux03a_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q02,q01,modules,b02=old.load_qa()

    print('PERMANENT UX-03A QA: VERIFIED')

    return old,q02,q01,modules,b02,baseline


def qa_modules(chain):

    _,_,_,modules,_,_=chain

    _,_,_,_,q43,q,_=modules

    return q43,q


def real_qa(k):

    from contextlib import closing
    import sqlite3

    data=ROOT/'data'

    base=dict(
        mode='ux03b_context',
        id=NIBID
    )

    results=[]

    for p in (

        base,

        dict(base,members=NIBID+'|'+PEER),

        dict(base,year='1964',category='ownership'),

        dict(base,review='accepted')
    ):

        d=k.read(data,p)

        g=d['system']

        assert k.read(data,p)==d

        original=k.read(
            data,dict(p,mode='ux03_context')
        )

        assert {
            a:b for a,b in d.items()
            if a!='system'
        }==original

        ids={n['id'] for n in g['nodes']}

        assert len(ids)<=80

        assert set(g['members'])<=ids

        assert sorted(
            n for group in g['communities']
            for n in group
        )==sorted(ids)

        assert {
            n['id'] for n in g['nodes']
            if n['member']
        }==set(g['members'])

        assert not g['membership_inferred']

        assert not g['historical_verification']

        total=0

        with closing(sqlite3.connect(

            (data/k.DBNAME).resolve().as_uri()+'?mode=ro',

            uri=True

        )) as c:

            for edge in g['edges']:

                assert {edge['a'],edge['b']}<=ids

                for r in edge['claims']:

                    total+=1

                    found=c.execute(

                        'SELECT subject,object FROM claim WHERE id=?',

                        (r['id'],)

                    ).fetchone()

                    assert found==(
                        r['subject'],r['object']
                    )

                    assert set(found)=={
                        edge['a'],edge['b']
                    }

        assert total==g['claim_total']

        print(

            'REAL HISTORICAL SYSTEM:',

            json.dumps({

                'parameters':p,

                'nodes':len(g['nodes']),

                'edges':len(g['edges']),

                'claims':total,

                'members':g['members'],

                'communities':len(g['communities']),

                'internal_edges':g['internal_edges'],

                'omitted_candidates':g['omitted_candidates'],

                'fingerprint':g['fingerprint']

            },ensure_ascii=False)
        )

        results.append((p,d))

    assert len(results[0][1]['system']['nodes'])>38

    assert len(results[1][1]['system']['members'])==2

    assert not results[3][1]['system']['edges']

    g=results[0][1]['system']

    direct=next(
        r for e in g['edges']
        if NIBID in (e['a'],e['b'])
        for r in e['claims']
    )

    located=k.read(data,dict(

        mode='ux03b_locate',

        id=NIBID,

        claim=direct['id']
    ))

    assert located['found']

    dossier=k.read(data,dict(

        mode='ux03_context',

        id=located['entity'],

        offset=str(located['offset'])
    ))

    assert direct['id'] in {
        r['id'] for r in dossier['rows']
    }

    print('EXACT SYSTEM CLAIM PROVENANCE: PASS')
    print('EXPLICIT MEMBERSHIP SEPARATION: PASS')
    print('REAL COMMUNITY PARTITION: PASS')
    print('TWO-HOP BOUNDARY REPORTING: PASS')
    print('REPRODUCIBLE SYSTEM: PASS')
    print('EXACT CLAIM INSPECTOR LOCATION: PASS')

    return results


def prepare_browser(chain):

    old,q02,q01,modules,b02,baseline=chain

    q43,q=qa_modules(chain)

    old.prepare_browser(

        q02,q01,modules,b02['real_person_test']
    )

    previous=q.qa_namespace['run_browser']

    def runux03b(c):

        previous(c)

        print('=== TB150 UX-03B BROWSER QA ===')

        c.ev(

            "(async()=>{await AGUX.open({id:"+

            json.dumps(NIBID)+

            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().entity==="+json.dumps(NIBID),

            'REAL SYSTEM WORKSPACE'
        )

        q.click(
            c,'.ux01-modes [data-mode=canvas]'
        )

        state=c.ev('AGUX.state()')

        d=q.get(dict(
            mode='ux03b_context',
            id=NIBID
        ))

        g=d['system']

        for level in (4,5):

            q.click(

                c,

                '.ux03-nav [data-level="'+str(level)+'"]'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&document.querySelector('.ux03-canvas')"

                "?.dataset.systemFingerprint==="+

                json.dumps(g['fingerprint']),

                'SYSTEM LEVEL '+str(level)
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(state,level=level)

        assert c.ev(

            "document.querySelectorAll("

            "'.ux03b-community').length"

        )==len(g['communities'])

        print('SYSTEM / COMMUNITY AGREEMENT: PASS')

        print('SELECTION RETAINED BETWEEN SYSTEM SCALES: PASS')

        candidate=next(
            n['id'] for n in g['nodes']
            if not n['member']
        )

        c.ev(

            "(()=>{const e=document.querySelector("

            "'.ux03b-member-pick');e.value="+

            json.dumps(candidate)+

            ";return true})()"
        )

        q.click(c,'.ux03b-add')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&document.querySelectorAll("

            "'.ux03b-member').length===2",

            'REAL MULTI-ENTITY SYSTEM'
        )

        assert c.ev(
            'AGUX.state().selected'
        ) is None

        members='|'.join(
            sorted([NIBID,candidate])
        )

        assert c.ev(
            'AGUX.state().collection'
        )=='system:'+members

        result=q.get(dict(

            mode='ux03b_context',

            id=NIBID,

            members=members
        ))

        assert c.ev(

            "document.querySelector('.ux03-canvas')"

            ".dataset.systemFingerprint"

        )==result['system']['fingerprint']

        state=c.ev('AGUX.state()')

        for mode in ('desk','profile','canvas'):

            q.click(

                c,

                '.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="+

                json.dumps(mode),

                'MULTI-ENTITY CONTEXT '+mode
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(state,mode=mode)

        print('MULTI-ENTITY CONTEXT PRESERVED: PASS')

        cid=c.ev(

            "document.querySelector("

            "'.ux03b-claim')?.dataset.claimId"
        )

        assert cid

        location=q.get(dict(

            mode='ux03b_locate',

            id=NIBID,

            claim=cid
        ))

        assert location['found']

        c.ev("""

            (()=>{

                const b=document.querySelector('.ux03b-claim');

                b.closest('details').open=true;

                b.click();

                return true;

            })()

        """)

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().selected==="+

            json.dumps(cid),

            'SYSTEM CLAIM TO SHARED INSPECTOR'
        )

        assert c.ev(
            'AGUX.state().entity'
        )==location['entity']

        assert c.ev(
            'AGUX.state().collection'
        )=='system:'+members

        assert cid in c.ev(

            "document.querySelector("

            "'.ux01-inspector').innerText"
        )

        q.click(
            c,'.ux01-modes [data-mode=profile]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='profile'",

            'SYSTEM EVIDENCE TO ENTITY PROFILE'
        )

        assert cid in c.ev(

            "document.querySelector("

            "'.ux01-inspector').innerText"
        )

        q.click(c,'.ux01-close')

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('TB150 UX-03B BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux03b


def protected(q43,baseline):

    for name,digest in baseline[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest,name


def verify_only():

    import atlas_knowledge as k

    chain=load_qa()

    q43,q=qa_modules(chain)

    manifest=json.loads(

        (ROOT/'qa'/'atlasux03b_manifest.json')

        .read_text(encoding='utf-8')
    )

    for name,digest in manifest[
        'source_hashes'
    ].items():

        assert sha((ROOT/name).read_bytes())==digest

    protected(q43,manifest)

    k.ux03b_test()

    for p,d in real_qa(k):

        assert q.get(p)==d

    prepare_browser(chain)

    q.browser_qa()

    print('STANDALONE UX-03B QA: PASS')


def main():

    print('=== ATLAS TB150 UX-03B HISTORICAL SYSTEMS ===')

    chain=load_qa()

    old,q02,q01,modules,b02,baseline=chain

    q43,q=qa_modules(chain)

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    protected(q43,baseline)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    tests=old.regression_tests(
        q01,modules,b02
    )

    for i,r in enumerate(
        baseline['real_canvas_tests']
    ):

        tests['ux03a_'+str(i)]=dict(
            r['parameters'],
            mode='ux03_context'
        )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    for i,r in enumerate(
        baseline['real_canvas_tests']
    ):

        assert before[
            'ux03a_'+str(i)
        ]['canvas']==r['canvas']

    print('CERTIFIED UX-03A BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlasux03b_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlasux03b_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.ux03b_test()

    results=real_qa(k)

    js=originals['web/app.js'].decode('utf-8-sig')

    start=js.index('const AGUX=(()=>{')

    end=js.index('const AG40=(()=>{',start)

    section=js[start:end]

    a=section.index(' function ux03Canvas(d,s){')

    b=section.index(' function entity(d,s){',a)

    canvas=section[a:b]

    canvas=q43.once(

        canvas,

        "'Χρονολόγιο'\n    ];",

        "'Χρονολόγιο',\n"
        "        'Σύστημα',\n"
        "        'Κοινότητες'\n    ];"
    )

    canvas=q43.once(

        canvas,

        'for(let i=0;i<4;i++){',

        'for(let i=0;i<levelNames.length;i++){'
    )

    pos=canvas.index('    const key=JSON.stringify([')

    canvas=(

        canvas[:pos]+

        "    if(s.level>=4){\n"

        "        ux03bRender(box,d,s);\n"

        "        body.append(box);\n"

        "        return;\n"

        "    }\n\n"+

        canvas[pos:]
    )

    section=section[:a]+JS+canvas+section[b:]

    section=q43.once(

        section,

        "mode:s.mode==='canvas'?'ux03_context':'ux02_context',",

        "mode:s.mode==='canvas'?"

        "(s.level>=4?'ux03b_context':'ux03_context')"

        ":'ux02_context',\n"

        "                members:s.mode==='canvas'&&s.level>=4?"

        "ux03bMembers(s):'',"
    )

    js=js[:start]+section+js[end:]

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={

        'atlas_knowledge.py':knowledge.encode('utf-8'),

        'web/app.js':js.encode('utf-8'),

        'web/style.css':css.encode('utf-8')
    }

    backup=ROOT/'graph-v2-backups'/datetime.now().strftime(

        '%Y%m%d-%H%M%S-%f'
    )

    backup.mkdir(parents=True,exist_ok=False)

    for name,blob in originals.items():

        path=backup/name

        path.parent.mkdir(
            parents=True,exist_ok=True
        )

        path.write_bytes(blob)

        assert path.read_bytes()==blob

    print('VERIFIED BACKUP:',backup)

    candidate=backup/'candidateux03b.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux03b_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux03b_manifest.json'

    assert not permanent.exists()
    assert not manifest_path.exists()

    written=[]
    qa_written=[]

    stopped=False
    process=None

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        subprocess.run(

            [
                'powershell.exe','-NoProfile',
                '-Command',
                'Stop-Process -Id '+
                str(server['ProcessId'])+
                ' -ErrorAction Stop'
            ],

            check=True,timeout=30
        )

        stopped=True

        q.wait_port_free()

        for name,blob in new.items():

            q.atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print(
                'WRITE PASS:',
                name,len(blob),sha(blob)
            )

        process=q.start_server(
            server['ExecutablePath']
        )

        q.ready(process)

        for name,route in routes.items():

            assert q.fetch(route)==new.get(
                name,originals[name]
            )

        for p,d in results:

            assert q.get(p)==d

        print('LIVE/OFFLINE HISTORICAL SYSTEMS: PASS')

        regression()

        prepare_browser(chain)

        q.browser_qa()

        regression()

        protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==new.get(
                name,blob
            )

        q.atomic_write(

            permanent,

            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='TB150-UX03B',

            engine_baseline='4.5F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            six_navigation_levels=True,

            system_scope='bounded two-hop induced graph',

            explicit_membership=True,

            membership_inferred=False,

            maximum_explicit_members=12,

            maximum_nodes=80,

            community_discovery=True,

            system_tests=[

                dict(

                    parameters=p,

                    fingerprint=d['system']['fingerprint'],

                    nodes=len(d['system']['nodes']),

                    claims=d['system']['claim_total']

                )

                for p,d in results
            ],

            historical_verification=False,

            geography_full=False,

            full_semantic_canvas=False,

            transactional_folder=False,

            human_ux_validation=False,

            ux_contract_full_implementation=False
        )

        q.atomic_write(

            manifest_path,

            json.dumps(
                report,
                ensure_ascii=False,
                indent=2
            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT UX-03B QA:',permanent)

        print('HISTORICAL SYSTEMS MANIFEST: PASS')

    except BaseException:

        protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(
                'Concurrent source modification'
            )

        if process is not None and process.poll() is None:

            process.terminate()

            process.wait(timeout=20)

        for name in reversed(written):

            q.atomic_write(
                ROOT/name,originals[name]
            )

        for path in qa_written:

            path.unlink()

        if stopped:

            q.wait_port_free()

            restored=q.start_server(
                server['ExecutablePath']
            )

            q.ready(restored)

            assert q.get(
                tests['ux03a_0']
            )==before['ux03a_0']

            print('CERTIFIED UX-03A RESTORED: PASS')

        raise

    print('TB150 UX-03B: CERTIFIED')

    print('SIX CANVAS NAVIGATION LEVELS: ENABLED')
    print('MULTI-ENTITY HISTORICAL SYSTEMS: ENABLED')
    print('TWO-HOP NETWORK EXPLORATION: ENABLED')
    print('EXPLICIT SYSTEM MEMBERSHIP: ENABLED')
    print('INTERNAL / EXTERNAL RELATION SEPARATION: ENABLED')
    print('COMMUNITY DISCOVERY: ENABLED')
    print('SHARED SYSTEM FINGERPRINT: ENABLED')
    print('SYSTEM TO EXACT CLAIM INSPECTOR: ENABLED')
    print('CROSS-MODE SYSTEM CONTEXT: PRESERVED')
    print('AUTOMATIC MEMBERSHIP INFERENCE: DISABLED')
    print('GEOGRAPHICAL INVENTION: DISABLED')
    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')
    print('PROTECTED DATABASE WRITES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()