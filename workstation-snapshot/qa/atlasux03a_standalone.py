from pathlib import Path
from datetime import datetime
from contextlib import closing
import hashlib,json,sys,types,sqlite3
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"7ec460dfd39138a82c076503170ebe7f556e80c92cfb8ea38e815bedabe6152e",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"fea410a83d6af30b4280e61effff93933dc1545f709954abf094f6d5af12a3d6",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"09c1952e173c04e5ef2c2fabf12f90c1da0607990cf98acee9258daadd1ae3b2"
}

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXTENSION=r"""

# ATLAS TB150 UX-03A COORDINATED CANVAS

from collections import defaultdict
from contextlib import closing
from pathlib import Path

_readux02_canvas=read


def ux03_pack(rows,canonical,cap=80):

    groups=defaultdict(list)

    for i,r in enumerate(rows):

        if r['graph_eligible'] and r['id'] in canonical:

            groups[r['peer']].append(dict(

                id=r['id'],

                offset=25*(i//25),

                direction=r['direction'],

                category=r['category'],

                predicate=r['predicate'],

                date=r['date'],

                end_date=r['end_date'],

                year=r['start'],

                decision=r['decision'],

                status=r['status']
            ))

    peers=sorted(
        groups,
        key=lambda p:(-len(groups[p]),p)
    )

    selected=peers[:cap]

    return dict(

        peer_total=len(peers),

        claim_total=sum(map(len,groups.values())),

        omitted_peers=len(peers)-len(selected),

        displayed_claims=sum(
            len(groups[p]) for p in selected
        ),

        groups=[
            dict(peer=p,claims=groups[p])
            for p in selected
        ]
    )


def ux03_test():

    def r(i,peer='p',**kw):

        return dict(dict(

            id=i,

            peer=peer,

            graph_eligible=True,

            direction='in',

            category='ownership',

            predicate='reported_shareholding',

            date='1964',

            end_date=None,

            start=1964,

            decision='unreviewed',

            status='reported'

        ),**kw)

    rows=[

        r('a'),

        r('b',direction='out'),

        r('c',peer='q'),

        r('d',graph_eligible=False),

        r('e',peer='z')
    ]

    d=ux03_pack(
        rows,{'a','b','c','d'}
    )

    assert (
        d['claim_total']==3
        and d['peer_total']==2
    )

    assert [
        x['id']
        for x in d['groups'][0]['claims']
    ]==['a','b']

    assert d['groups'][0]['claims'][1][
        'direction'
    ]=='out'

    assert ux03_pack(
        rows,{'a','b','c'},1
    )['omitted_peers']==1

    assert ux03_pack(
        rows,{'a','b','c'},1
    )['displayed_claims']==2

    assert not ux03_pack(
        rows,set()
    )['groups']

    filler=[
        r(str(i),graph_eligible=False)
        for i in range(25)
    ]

    assert ux03_pack(
        filler+[r('a')],{'a'}
    )['groups'][0]['claims'][0]['offset']==25

    print('CANVAS CORE: 7/7 PASS')


def ux03_query(c,e,t,decisions,p):

    d=ux02_query(c,e,t,decisions,p)

    eid=d['node']['id']

    year=(
        network_year(p.get('year'))
        if p.get('year') else None
    )

    category=p.get('category','')

    review=p.get('review','')

    q=norm(p.get('q',''))

    rows=[

        r for r in dossier_rows(c,decisions,eid)

        if dossier_at(r,year)

        and (not category or r['category']==category)

        and (not review or r['decision']==review)

        and (
            not q or q in norm(' '.join(
                str(r[k] or '')
                for k in (
                    'subject_label',
                    'object_label',
                    'predicate',
                    'summary'
                )
            ))
        )
    ]

    rows.sort(
        key=lambda r:(
            r['start'] is None,
            -(r['start'] or 0),
            r['predicate'],
            r['id']
        )
    )

    assert len(rows)==d['total']

    canonical={

        r[0]

        for r in c.execute('''

            SELECT rel.claim_id

            FROM relation rel

            JOIN claim cl
                ON cl.id=rel.claim_id

            WHERE cl.subject=?
                OR cl.object=?

        ''',(eid,eid))
    }

    canvas=ux03_pack(
        rows,canonical
    )

    for group in canvas['groups']:

        group['node']=info(
            c,group['peer']
        )

    canvas.update(

        method='TB150-UX03A',

        definition=dict(
            id=eid,
            year=p.get('year',''),
            category=category,
            review=review,
            q=q
        ),

        excluded_non_graph_records=(
            len(rows)-canvas['claim_total']
        ),

        peer_cap=80,

        historical_verification=False,

        direction_is_record_direction=True,

        ownership_control_inferred=False,

        temporal_continuity_inferred=False,

        geographical_coordinates_inferred=False
    )

    canvas['fingerprint']=cube_digest(canvas)

    d['canvas']=canvas

    return d


def read(data,p):

    if p.get('mode')!='ux03_context':

        return _readux02_canvas(data,p)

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

        return ux03_query(

            c,e,t,

            ownership.latest(rc),

            p
        )

"""

JS=r'''

 const ux03Pages=new Map();

 function ux03Canvas(d,s){

    const c=d.canvas;

    const box=E('section',null,'ux03-canvas');

    box.dataset.fingerprint=c.fingerprint;

    const select=r=>{

        S.scope({offset:r.offset});

        S.claim(r.id);

        return render();
    };

    const title=r=>
        r.predicate+' · '+
        (r.date??'Άγνωστη ημερομηνία')+
        (r.end_date?' – '+r.end_date:'')+
        ' · '+r.decision+
        (r.status?' · '+r.status:'');

    const types=[
        'family','ownership','roles',
        'finance','institutions',
        'biography','other'
    ];

    const colors=[
        '#875c73','#185a4c','#506b98',
        '#ab763b','#6c7253','#7b6350',
        '#52645d'
    ];

    const levelNames=[
        'Επισκόπηση',
        'Γράφος',
        'Μήτρα',
        'Χρονολόγιο'
    ];

    const nav=E('div',null,'ux03-nav');

    for(let i=0;i<4;i++){

        const b=B(
            levelNames[i],
            ()=>move({level:i})
        );

        b.dataset.level=String(i);

        b.setAttribute(
            'aria-pressed',
            String(s.level===i)
        );

        nav.append(b);
    }

    box.append(

        E('h3','Atlas Canvas · '+d.node.label),

        nav,

        E('p',

            c.peer_total+' γείτονες · '+

            c.claim_total+' επιλέξιμοι ισχυρισμοί. '+

            c.omitted_peers+' γείτονες εκτός ορίου.'),

        E('small',

            'Ακμές καταχωρίσεων, όχι επιβεβαιωμένα γεγονότα. '+

            'Βέλος = υποκείμενο προς αντικείμενο, '+

            'όχι κατ’ ανάγκη ροή χρήματος ή έλεγχος.')
    );

    const key=JSON.stringify([
        s.world,s.entity,s.year,s.facet,s.selected
    ]);

    const size=12;

    const max=Math.max(
        0,Math.ceil(c.groups.length/size)-1
    );

    const found=c.groups.findIndex(
        g=>g.claims.some(r=>r.id===s.selected)
    );

    const page=Math.min(
        max,
        ux03Pages.get(key)??
            Math.max(0,Math.floor(found/size))
    );

    const groups=c.groups.slice(
        page*size,(page+1)*size
    );

    const change=p=>{

        ux03Pages.set(key,p);

        return render();
    };

    const prev=B(
        '← Γείτονες',
        ()=>change(page-1)
    );

    const next=B(
        'Γείτονες →',
        ()=>change(page+1)
    );

    prev.disabled=page===0;

    next.disabled=page===max;

    box.append(
        prev,
        E('span',' '+(page+1)+' / '+(max+1)+' '),
        next
    );

    const batch=(parent,rs,fn)=>{

        parent.dataset.claimIds=JSON.stringify(
            rs.map(r=>r.id)
        );

        if(rs.some(r=>r.id===s.selected))
            parent.classList.add('ux03-selected');

        fn(parent);
    };

    const bins=(rs,f)=>{

        const m=new Map();

        for(const r of rs){

            const k=f(r);

            if(!m.has(k))m.set(k,[]);

            m.get(k).push(r);
        }

        return m;
    };

    const col=r=>r.category+'|'+r.direction;

    const color=r=>
        colors[types.indexOf(r.category)]||colors[6];

    const svg=(tag,attrs={},text=null)=>{

        const e=document.createElementNS(
            'http://www.w3.org/2000/svg',tag
        );

        for(const [k,v] of Object.entries(attrs))
            e.setAttribute(k,String(v));

        if(text!==null)e.textContent=String(text);

        return e;
    };

    const activate=(el,rs)=>batch(el,rs,g=>{

        g.setAttribute('role','button');

        g.setAttribute('tabindex','0');

        g.setAttribute(

            'aria-label',

            rs.map(title).slice(0,3).join('; ')+

            ' · '+rs.length+' ισχυρισμοί'
        );

        g.addEventListener(
            'click',
            ()=>select(
                rs.find(r=>r.id===s.selected)||rs[0]
            )
        );

        g.addEventListener('keydown',e=>{

            if(e.key==='Enter'||e.key===' '){

                e.preventDefault();

                g.dispatchEvent(new Event('click'));
            }
        });
    });

    const graphic=()=>{

        const wrap=E('div',null,'ux03-scroll');

        const v=svg('svg',{

            viewBox:'0 0 1000 620',

            class:'ux03-svg',

            role:'group',

            'aria-label':levelNames[s.level]
        });

        wrap.append(v);

        box.append(wrap);

        return v;
    };

    if(s.level===1){

        const v=graphic();

        const defs=svg('defs');

        for(let i=0;i<types.length;i++){

            const marker=svg('marker',{

                id:'ux03-arrow-'+i,

                viewBox:'0 0 10 10',

                refX:9,

                refY:5,

                markerWidth:6,

                markerHeight:6,

                orient:'auto'
            });

            marker.append(svg('path',{

                d:'M0 0 L10 5 L0 10 Z',

                fill:colors[i]
            }));

            defs.append(marker);
        }

        v.append(defs);

        groups.forEach((g,i)=>{

            const left=i%2===0;

            const x=left?220:780;

            const y=60+Math.floor(i/2)*98;

            const bundles=Array.from(
                bins(g.claims,col).values()
            );

            bundles.forEach((rs,j)=>{

                const off=(
                    j-(bundles.length-1)/2
                )*5;

                const start=[
                    500+(left?-70:70),
                    310+off
                ];

                const end=[
                    x+(left?24:-24),
                    y+off
                ];

                const [a,b]=rs[0].direction==='out'
                    ?[start,end]:[end,start];

                const t=svg(
                    'g',{class:'ux03-edge'}
                );

                const path=
                    `M${a[0]} ${a[1]} Q500 ${y+off} ${b[0]} ${b[1]}`;

                t.append(

                    svg('path',{

                        d:path,

                        fill:'none',

                        stroke:'transparent',

                        'stroke-width':15
                    }),

                    svg('path',{

                        d:path,

                        fill:'none',

                        stroke:color(rs[0]),

                        'stroke-width':2,

                        'stroke-dasharray':
                            rs.every(
                                r=>r.decision==='accepted'
                            )?'none':'6 3',

                        'marker-end':

                            'url(#ux03-arrow-'+

                            Math.max(
                                0,
                                types.indexOf(rs[0].category)
                            )+')'
                    }),

                    svg('title',{},
                        cats[rs[0].category]+
                        ' · '+rs[0].direction+
                        ' · '+rs.length)
                );

                activate(t,rs);

                v.append(t);
            });

            v.append(

                svg('circle',{

                    cx:x,cy:y,r:19,

                    fill:'#fffefa',

                    stroke:'#185a4c',

                    'stroke-width':2
                }),

                svg('text',{

                    x:left?10:805,

                    y:y-4,

                    'font-size':15

                },g.node.label.slice(0,23)),

                svg('text',{

                    x:left?10:805,

                    y:y+15,

                    'font-size':12,

                    fill:'#52645d'

                },g.claims.length+' καταχωρίσεις')
            );
        });

        v.append(

            svg('rect',{

                x:430,y:286,

                width:140,height:48,

                rx:9,

                fill:'#185a4c'
            }),

            svg('text',{

                x:500,y:315,

                'text-anchor':'middle',

                fill:'white',

                'font-size':15

            },d.node.label.slice(0,18))
        );

        const legend=E(
            'div',null,'ux03-legend'
        );

        for(const [i,t] of types.entries()){

            const l=E('span',cats[t]);

            l.style.borderLeft=
                '5px solid '+colors[i];

            legend.append(l);
        }

        box.append(

            legend,

            E('small',

                'Διακεκομμένη ακμή: περιλαμβάνει '+

                'μη αποδεκτούς ακόμη ισχυρισμούς.')
        );

    }else if(s.level===2){

        const columns=types.flatMap(
            t=>['in','out'].map(
                dir=>t+'|'+dir
            )
        ).filter(
            k=>groups.some(
                g=>g.claims.some(r=>col(r)===k)
            )
        );

        const wrap=E(
            'div',null,'ux03-scroll'
        );

        const table=E(
            'table',null,'ux03-matrix'
        );

        const head=E('tr');

        head.append(E('th','Οντότητα'));

        for(const k of columns){

            const [t,dir]=k.split('|');

            head.append(E(

                'th',

                cats[t]+
                (dir==='in'?' → κέντρο':' κέντρο →')
            ));
        }

        table.append(head);

        for(const g of groups){

            const tr=E('tr');

            tr.append(E('th',g.node.label));

            for(const k of columns){

                const td=E('td');

                const rs=g.claims.filter(
                    r=>col(r)===k
                );

                if(rs.length){

                    const b=B(

                        rs.length,

                        ()=>select(
                            rs.find(
                                r=>r.id===s.selected
                            )||rs[0]
                        )
                    );

                    batch(b,rs,()=>{});

                    td.append(b);

                }else{

                    td.append(E('span','—'));
                }

                tr.append(td);
            }

            table.append(tr);
        }

        wrap.append(table);

        box.append(

            wrap,

            E('small',

                '— : δεν υπάρχει επιλέξιμη καταχώριση '+

                'στο συγκεκριμένο κελί· όχι ιστορικό μηδέν.')
        );

    }else if(s.level===3){

        const v=graphic();

        const years=groups.flatMap(
            g=>g.claims.map(
                r=>r.year
            ).filter(Number.isInteger)
        );

        const lo=years.length?Math.min(...years):0;

        const hi=years.length?Math.max(...years):0;

        const pos=y=>Number.isInteger(y)

            ?(hi===lo?550:250+620*(y-lo)/(hi-lo))

            :945;

        v.append(

            svg('text',{x:250,y:28},

                years.length?lo:'Χωρίς χρονολογία'),

            svg('text',{

                x:870,y:28,

                'text-anchor':'end'

            },years.length?hi:''),

            svg('text',{

                x:945,y:28,

                'text-anchor':'middle',

                'font-size':12

            },'Άγνωστο')
        );

        groups.forEach((g,i)=>{

            const y=65+i*44;

            v.append(

                svg('text',{

                    x:8,y:y+4,

                    'font-size':14

                },g.node.label.slice(0,29)),

                svg('line',{

                    x1:240,y1:y,

                    x2:970,y2:y,

                    stroke:'#d6ded5'
                })
            );

            for(const rs of bins(

                g.claims,

                r=>r.year??'unknown'

            ).values()){

                const x=pos(rs[0].year);

                const n=svg(
                    'g',{class:'ux03-edge'}
                );

                n.append(

                    svg('circle',{

                        cx:x,cy:y,r:9,

                        fill:'#fffefa',

                        stroke:'#185a4c',

                        'stroke-width':2
                    }),

                    svg('text',{

                        x,y:y-13,

                        'text-anchor':'middle',

                        'font-size':12

                    },rs.length),

                    svg('title',{},
                        rs.map(title).slice(0,5).join('\n'))
                );

                activate(n,rs);

                v.append(n);
            }
        });

        box.append(E(

            'small',

            'Σημεία στο καταχωρισμένο αρχικό έτος· '+

            'δεν υποδηλώνουν διάρκεια. '+

            'Ακριβής ημερομηνία και δηλωμένη λήξη '+

            'στις καταχωρίσεις.'
        ));

    }else{

        box.append(E(

            'p',

            'Οι ίδιοι γείτονες παρουσιάζονται παρακάτω. '+

            'Επίλεξε γράφο, μήτρα ή χρονολόγιο.'
        ));
    }

    const list=E(
        'section',null,'ux03-claims'
    );

    for(const g of groups){

        const item=E('details');

        item.open=g.claims.some(
            r=>r.id===s.selected
        );

        item.append(

            E('summary',
                g.node.label+' · '+g.claims.length),

            B('Προφίλ οντότητας',
                ()=>choose(g.node))
        );

        for(const r of g.claims){

            const b=B(

                (cats[r.category]||r.category)+

                ' · '+title(r),

                ()=>select(r),

                'ux03-claim'
            );

            b.dataset.claimId=r.id;

            b.setAttribute(
                'aria-pressed',
                String(s.selected===r.id)
            );

            item.append(b);
        }

        list.append(item);
    }

    box.append(list);

    if(!groups.length){

        box.append(E(

            'p',

            'Δεν βρέθηκαν επιλέξιμες άμεσες '+

            'σχέσεις στο εύρος.'
        ));
    }

    if(
        s.selected&&!groups.some(
            g=>g.claims.some(
                r=>r.id===s.selected
            )
        )
    ){

        box.append(E(

            'p',

            'Ο επιλεγμένος ισχυρισμός παραμένει '+

            'στον επιθεωρητή, αλλά δεν ανήκει '+

            'στο τρέχον δείγμα σχέσεων.'
        ));
    }

    const rest=E('details');

    rest.append(E(

        'summary',

        'Καταχωρίσεις τρέχουσας σελίδας '+

        '(και τιμές χωρίς ακμή)'
    ));

    for(const r of d.rows)
        rest.append(selectButton(r));

    box.append(rest);

    body.append(box);
 }

'''

CSS=r'''

/* ATLAS TB150 UX-03A */

.ux03-canvas{
    border-top:1px solid #d6ded5;
    margin:15px 0;
    padding-top:12px;
}

.ux03-nav,.ux03-legend{
    display:flex;
    flex-wrap:wrap;
    gap:8px;
    margin:12px 0;
}

.ux03-legend span{
    padding:3px 8px;
    background:#f4f4ee;
    font-size:12px;
}

.ux03-scroll{
    overflow:auto;
    max-width:100%;
    margin:12px 0;
    border:1px solid #d6ded5;
    border-radius:7px;
}

.ux03-svg{
    display:block;
    width:100%;
    min-width:720px;
    height:auto;
    background:#fffefa;
    font-family:system-ui,sans-serif;
}

.ux03-edge{
    cursor:pointer;
}

.ux03-edge:focus-visible{
    outline:2px solid #ab763b;
}

.ux03-edge.ux03-selected path:last-of-type{
    stroke:#1d302d;
    stroke-width:4;
}

.ux03-edge.ux03-selected circle{
    fill:#ab763b;
    stroke:#1d302d;
    stroke-width:3;
}

.ux03-matrix{
    border-collapse:collapse;
    min-width:100%;
    font-size:13px;
}

.ux03-matrix th,.ux03-matrix td{
    padding:8px;
    border:1px solid #d6ded5;
    text-align:center;
}

.ux03-matrix th{
    background:#f4f4ee;
}

.ux03-matrix th:first-child{
    text-align:left;
}

.ux03-matrix button{
    min-width:44px;
}

.ux03-matrix button.ux03-selected{
    background:#185a4c;
    color:white;
}

.ux03-claims details{
    padding:10px;
    border:1px solid #d6ded5;
    border-radius:6px;
    margin:8px 0;
}

.ux03-claims button{
    display:block;
    text-align:left;
    width:100%;
    margin:5px 0;
}

.ux03-claims summary{
    cursor:pointer;
    font-weight:600;
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlasux02_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlasux02_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='TB150-UX02'

    assert baseline['source_hashes']==EXPECTED

    assert baseline[
        'design_contract_sha256'
    ]==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(
        'atlasux02_permanent',path
    )

    q02=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q02)

    q01,modules,_=q02.load_qa()

    print('PERMANENT UX-02 QA: VERIFIED')

    return q02,q01,modules,baseline


def protected(q43,baseline):

    for name,digest in baseline[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest,name


def real_qa(k,data,person):

    results=[]

    for eid,year,cat in (

        (NIBID,'',''),

        (NIBID,'1964','ownership'),

        (NIBID,'1974','finance'),

        (person,'','')
    ):

        params=dict(
            id=eid,
            year=year,
            category=cat
        )

        old=k.read(
            data,dict(params,mode='ux02_context')
        )

        d=k.read(
            data,dict(params,mode='ux03_context')
        )

        assert {
            a:b for a,b in d.items()
            if a!='canvas'
        }==old

        canvas=d['canvas']

        assert k.read(
            data,dict(params,mode='ux03_context')
        )==d

        assert not canvas['historical_verification']

        assert canvas['displayed_claims']<=canvas[
            'claim_total'
        ]

        ids=[]

        offsets={}

        for group in canvas['groups']:

            assert group['node']['id']==group['peer']

            for r in group['claims']:

                ids.append(r['id'])

                if r['offset'] not in offsets:

                    source=k.read(data,dict(

                        params,

                        mode='ux02_context',

                        offset=str(r['offset'])
                    ))

                    offsets[r['offset']]={
                        v['id']:v for v in source['rows']
                    }

                source=offsets[
                    r['offset']
                ][r['id']]

                assert source['peer']==group['peer']

                assert source['direction']==r['direction']

                assert source['category']==r['category']

                assert source['graph_eligible']

                assert source['polarity']==1

        assert len(ids)==len(set(ids))

        assert len(ids)==canvas['displayed_claims']

        print(

            'REAL CANVAS:',

            json.dumps({

                'entity':d['node']['label'],

                'year':year,

                'category':cat,

                'peer_total':canvas['peer_total'],

                'claim_total':canvas['claim_total'],

                'omitted_peers':canvas['omitted_peers'],

                'excluded_non_graph_records':
                    canvas['excluded_non_graph_records'],

                'fingerprint':canvas['fingerprint']

            },ensure_ascii=False)
        )

        results.append((params,d))

    assert results[0][1]['canvas']['peer_total']==38

    assert results[0][1]['canvas']['claim_total']==106

    assert results[1][1]['canvas']['peer_total']==11

    print('FULL DOSSIER SCOPE AGREEMENT: PASS')
    print('EXACT CLAIM OFFSET PROVENANCE: PASS')
    print('CANONICAL GRAPH ELIGIBILITY: PASS')
    print('REPRODUCIBLE CANVAS: PASS')

    return results


def prepare_browser(q02,q01,modules,person):

    _,_,_,_,q43,q,_=modules

    q02.prepare_browser(
        q01,modules,person
    )

    previous=q.qa_namespace['run_browser']

    def runux03(c):

        previous(c)

        print('=== TB150 UX-03A BROWSER QA ===')

        c.ev(

            "(async()=>{await AGUX.open({id:"+

            json.dumps(NIBID)+

            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().entity==="+

            json.dumps(NIBID),

            'REAL CANVAS ENTITY'
        )

        q.click(
            c,'.ux01-modes [data-mode=canvas]'
        )

        d=q.get(dict(
            mode='ux03_context',
            id=NIBID
        ))

        canvas=d['canvas']

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&document.querySelector('.ux03-canvas')"

            "?.dataset.fingerprint==="+

            json.dumps(canvas['fingerprint']),

            'REAL COORDINATED CANVAS'
        )

        state=c.ev('AGUX.state()')

        assert state['year']==''
        assert state['facet']==''
        assert state['selected'] is None

        expected=sorted(

            r['id']

            for g in canvas['groups'][:12]

            for r in g['claims']
        )

        assert expected

        for level in (1,2,3):

            q.click(
                c,
                '.ux03-nav [data-level="'+str(level)+'"]'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().level==="+str(level),

                'CANVAS LEVEL '+str(level)
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(state,level=level)

            actual=c.ev("""

                Array.from(document.querySelectorAll(
                    '.ux03-canvas [data-claim-ids]'
                )).flatMap(
                    e=>JSON.parse(e.dataset.claimIds)
                ).sort()

            """)

            assert actual==expected,level

            print(
                'EXACT VIEW CLAIM SET:',
                level,len(actual),'PASS'
            )

        print('GRAPH / MATRIX / TIMELINE AGREEMENT: PASS')

        claims=[
            r for g in canvas['groups'][:12]
            for r in g['claims']
        ]

        chosen=next(

            (r for r in claims if r['offset']>=25),

            claims[0]
        )

        c.ev(

            "(()=>{const b=Array.from("

            "document.querySelectorAll('.ux03-claim'))"

            ".find(x=>x.dataset.claimId==="

            +json.dumps(chosen['id'])+

            ");b.closest('details').open=true;"

            "b.click();return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().selected==="

            +json.dumps(chosen['id']),

            'EXACT CANVAS CLAIM INSPECTOR'
        )

        assert c.ev(
            'AGUX.state().offset'
        )==chosen['offset']

        assert chosen['id'] in c.ev(

            "document.querySelector("

            "'.ux01-inspector').innerText"
        )

        selected=c.ev('AGUX.state()')

        for level in (1,2,3):

            q.click(
                c,
                '.ux03-nav [data-level="'+str(level)+'"]'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().level==="+str(level),

                'SELECTED CLAIM AT LEVEL '+str(level)
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(selected,level=level)

            assert c.ev(

                "!!document.querySelector("

                "'.ux03-canvas .ux03-selected')"
            )

            assert chosen['id'] in c.ev(

                "document.querySelector("

                "'.ux01-inspector').innerText"
            )

        print('SELECTION PRESERVED ACROSS LEVELS: PASS')

        state=c.ev('AGUX.state()')

        for mode in ('desk','profile','canvas'):

            q.click(
                c,'.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="+

                json.dumps(mode),

                'CANVAS TO '+mode
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(state,mode=mode)

            assert chosen['id'] in c.ev(

                "document.querySelector("

                "'.ux01-inspector').innerText"
            )

        print('CANVAS / DESK / PROFILE AGREEMENT: PASS')

        q.click(c,'.ux01-close')

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print('TB150 UX-03A BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux03


def regression_tests(q01,modules,baseline):

    _,q45e,_,_,_,q,baseline45f=modules

    tests=q01.regression_tests(
        q45e,q,baseline45f
    )

    tests.update(

        ux01_all=dict(
            mode='ux01_context',id=NIBID
        ),

        ux01_1964=dict(
            mode='ux01_context',id=NIBID,
            year='1964',category='ownership'
        ),

        ux01_1974=dict(
            mode='ux01_context',id=NIBID,
            year='1974',category='finance'
        )
    )

    for i,r in enumerate(
        baseline['real_profile_tests']
    ):

        tests['ux02_'+str(i)]=dict(

            r['parameters'],

            mode='ux02_context'
        )

    return tests


def verify_only():

    import atlas_knowledge as k

    q02,q01,modules,baseline=load_qa()

    _,_,_,_,q43,q,_=modules

    manifest=json.loads(

        (ROOT/'qa'/'atlasux03a_manifest.json')

        .read_text(encoding='utf-8')
    )

    for name,digest in manifest[
        'source_hashes'
    ].items():

        assert sha(
            (ROOT/name).read_bytes()
        )==digest

    protected(q43,manifest)

    k.ux03_test()

    person=baseline['real_person_test']

    for p,result in real_qa(
        k,ROOT/'data',person
    ):

        assert q.get(dict(
            p,mode='ux03_context'
        ))==result

    prepare_browser(
        q02,q01,modules,person
    )

    q.browser_qa()

    print('STANDALONE UX-03A QA: PASS')


def main():

    print('=== ATLAS TB150 UX-03A CANVAS ===')

    q02,q01,modules,baseline=load_qa()

    _,_,_,_,q43,q,_=modules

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

    tests=regression_tests(
        q01,modules,baseline
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    for i,r in enumerate(
        baseline['real_profile_tests']
    ):

        assert before[
            'ux02_'+str(i)
        ]['profile']==r['profile']

    print('CERTIFIED UX-02 BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlasux03a_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlasux03a_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.ux03_test()

    person=baseline['real_person_test']

    results=real_qa(
        k,ROOT/'data',person
    )

    js=originals['web/app.js'].decode(
        'utf-8-sig'
    )

    start=js.index('const AGUX=(()=>{')

    end=js.index(
        'const AG40=(()=>{',start
    )

    section=js[start:end]

    # Presentation scale must not clear evidence.
    # Other scope changes retain their old rules.

    a=section.index('function update(p){')

    b=section.index('return {',a)

    update=section[a:b]

    update=q43.once(

        update,

        "'facet','level','q','kind','offset'",

        "'facet','q','kind','offset'"
    )

    section=section[:a]+update+section[b:]

    section=q43.once(

        section,

        ' function entity(d,s){',

        JS+'\n function entity(d,s){'
    )

    a=section.index(
        "}else if(s.mode==='canvas'){"
    )

    b=section.index(
        '}else{',
        a+len("}else if(s.mode==='canvas'){")
    )

    assert 'ux01-record' in section[a:b]

    section=(

        section[:a]+

        "}else if(s.mode==='canvas'){\n"

        "        ux03Canvas(d,s);\n    "+

        section[b:]
    )

    section=q43.once(

        section,

        "mode:'ux02_context',",

        "mode:s.mode==='canvas'?"

        "'ux03_context':'ux02_context',"
    )

    js=js[:start]+section+js[end:]

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={

        'atlas_knowledge.py':
            knowledge.encode('utf-8'),

        'web/app.js':
            js.encode('utf-8'),

        'web/style.css':
            css.encode('utf-8')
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

    candidate=backup/'candidateux03a.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux03a_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux03a_manifest.json'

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

        for p,result in results:

            assert q.get(dict(
                p,mode='ux03_context'
            ))==result

        print('LIVE/OFFLINE CANVAS MATCH: PASS')

        regression()

        prepare_browser(
            q02,q01,modules,person
        )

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

            version='TB150-UX03A',

            engine_baseline='4.5F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            graph_matrix_timeline_agreement=True,

            shared_claim_selection=True,

            semantic_presentations=4,

            direct_ego_scope=True,

            peer_cap=80,

            peers_per_visual_page=12,

            real_canvas_tests=[
                dict(
                    parameters=p,
                    canvas=d['canvas']
                )
                for p,d in results
            ],

            geography_full=False,

            semantic_canvas_full=False,

            inferred_relationships=False,

            historical_verification=False,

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

        print('PERMANENT UX-03A QA:',permanent)

        print('COORDINATED CANVAS MANIFEST: PASS')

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
                tests['ux02_0']
            )==before['ux02_0']

            assert q.get(
                tests['integrated_all_time']
            )==before['integrated_all_time']

            print('CERTIFIED UX-02 RESTORED: PASS')

        raise

    print('TB150 UX-03A: CERTIFIED')

    print('TYPED DIRECT GRAPH: ENABLED')
    print('RELATIONSHIP MATRIX: ENABLED')
    print('HISTORICAL RECORD TIMELINE: ENABLED')
    print('GRAPH / MATRIX / TIMELINE AGREEMENT: ENABLED')
    print('EXACT CLAIM INSPECTOR NAVIGATION: ENABLED')
    print('CROSS-SCALE SELECTION PRESERVATION: ENABLED')
    print('CROSS-MODE CONTEXT: PRESERVED')
    print('LEGACY SCIENTIFIC ENGINES: PRESERVED')
    print('HISTORICAL CONTINUITY INFERENCE: DISABLED')
    print('GEOGRAPHICAL INVENTION: DISABLED')
    print('FULL L0-L5 SYSTEM CANVAS: PENDING')
    print('PROTECTED DATABASE WRITES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()