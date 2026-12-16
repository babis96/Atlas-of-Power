from pathlib import Path
from datetime import datetime
import hashlib,json,sys,types,re
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"
PEER="src:1c82da1f308bd69c8ff8ab8277a2e792d599327db22af5712bfddc9f116b6b04"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXPECTED={
    "atlas_knowledge.py":"80f268378b5ea1e67784378407530faaeb2fcc74c0a4a5013a7eb2774eaac0f0",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"b2204ceb933f26987913dfebf92049c219845d3e2b19d4d211f9bd8ae2869286",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"7b60583d19bdbee856788725bf30149f097fc67bf5ec0c99cc53934a6e818c1d"
}

EXTENSION=r"""

# ATLAS TB150 UX-04 RESEARCH DESK

from collections import defaultdict
from contextlib import closing
from pathlib import Path

_readux03b_desk=read


def ux04_bins(rows):

    groups=defaultdict(list)

    for i,r in enumerate(rows):

        groups[r['category']].append(dict(

            id=r['id'],

            offset=25*(i//25),

            predicate=r['predicate'],

            date=r['date'],

            decision=r['decision']
        ))

    return [

        dict(
            category=cat,
            count=len(groups[cat]),
            claims=groups[cat]
        )

        for cat in DOSSIER_CATEGORIES

        if groups[cat]
    ]


def ux04_comparable(a,b):

    reasons=[]

    if not a or not b:

        return dict(
            comparable=False,
            reasons=['missing_observation'],
            delta=None
        )

    x,y=a['record'],b['record']

    sx,sy=x['scope'],y['scope']

    if a['key']!=b['key']:
        reasons.append('different_metric')

    if x['day']!=y['day']:
        reasons.append('different_date')

    if x['metric']!=y['metric']:
        reasons.append('different_original_definition')

    if x['field']!=y['field']:
        reasons.append('different_value_field')

    if x['object'] is not None or y['object'] is not None:
        reasons.append('additional_endpoint_scope')

    if sx!=sy:
        reasons.append('different_dimensions')

    required=(
        'unit',
        'currency',
        'price_basis',
        'accounting_basis',
        'perimeter',
        'metric'
    )

    if any(

        not cube_present(s.get(k))

        for s in (sx,sy)

        for k in required

    ):

        reasons.append('incomplete_dimensions')

    if (
        x['blocked'] or y['blocked']
        or a['state']=='conflicting'
        or b['state']=='conflicting'
    ):

        reasons.append('blocked_or_conflicting')

    v1=econ_number(a['value'])
    v2=econ_number(b['value'])

    if v1 is None or v2 is None:
        reasons.append('missing_numeric_value')

    return dict(

        comparable=not reasons,

        reasons=reasons,

        delta=econ_text(v2-v1)
            if not reasons else None
    )


def ux04_test():

    rows=[dict(
        id=str(i),
        category='finance',
        predicate='observation',
        date='1974',
        decision='unreviewed'
    ) for i in range(26)]

    bins=ux04_bins(rows)

    assert bins[0]['count']==26

    assert bins[0]['claims'][-1]['offset']==25

    assert not ux04_bins([])

    from copy import deepcopy

    a=dict(

        key='assets',

        state='partial',

        value='100',

        record=dict(

            day='1974-12-31',

            metric='total assets',

            field='value',

            object=None,

            blocked=False,

            scope=dict(

                unit='million',

                currency='GRD',

                price_basis='nominal',

                accounting_basis='same_basis',

                perimeter='standalone',

                metric='total assets'
            )
        )
    )

    b=deepcopy(a)
    b['value']='120'

    assert ux04_comparable(a,b)==dict(
        comparable=True,
        reasons=[],
        delta='20'
    )

    b['record']['scope']['currency']='USD'

    assert not ux04_comparable(a,b)['comparable']

    b=deepcopy(a)
    b['record']['day']='1973-12-31'

    assert not ux04_comparable(a,b)['comparable']

    b=deepcopy(a)
    b['record']['scope']['perimeter']=None

    assert 'incomplete_dimensions' in ux04_comparable(
        a,b
    )['reasons']

    b=deepcopy(a)
    b['value']='0'

    assert ux04_comparable(a,b)['delta']=='-100'

    b['value']=None

    assert ux04_comparable(a,b)['delta'] is None

    assert not ux04_comparable(a,None)['comparable']

    b=deepcopy(a)
    b['record']['blocked']=True

    assert not ux04_comparable(a,b)['comparable']

    print('RESEARCH DESK CORE: 11/11 PASS')


def ux04_context(c,e,t,decisions,p):

    d=ux02_query(c,e,t,decisions,p)

    eid=d['node']['id']

    year=(
        network_year(p.get('year'))
        if p.get('year') else None
    )

    cat=p.get('category','')
    review=p.get('review','')
    q=norm(p.get('q',''))

    rows=[

        r for r in dossier_rows(c,decisions,eid)

        if dossier_at(r,year)

        and (not cat or r['category']==cat)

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

    rows.sort(key=lambda r:(

        r['start'] is None,

        -(r['start'] or 0),

        r['predicate'],

        r['id']
    ))

    assert len(rows)==d['total']

    offsets={
        r['id']:25*(i//25)
        for i,r in enumerate(rows)
    }

    snapshots=[]

    if cat in ('','ownership') and review in ('','accepted'):

        econ=d45c_query(

            c,e,t,decisions,

            dict(

                id=eid,

                when=p.get('year',''),

                review=review
            )
        )

        for s in econ['snapshots']:

            # Do not draw a partial snapshot whose displayed
            # claims were truncated or excluded by this scope.

            if (
                s['subtotal_bps'] is None
                or s['conflicts']
                or len(s['claims'])!=s['claim_total']
                or any(
                    r['id'] not in offsets
                    for r in s['claims']
                )
            ):

                continue

            owners=defaultdict(list)

            for r in s['claims']:

                owners[r['owner']].append(r)

            values=[]

            for owner,rs in sorted(owners.items()):

                percentages={r['bps'] for r in rs}

                assert len(percentages)==1

                values.append(dict(

                    owner=owner,

                    label=rs[0]['subject_label'],

                    bps=rs[0]['bps'],

                    claims=[

                        dict(
                            id=r['id'],
                            offset=offsets[r['id']],
                            predicate=r['predicate'],
                            date=r['date'],
                            decision=r['decision']
                        )

                        for r in rs
                    ]
                ))

            values.sort(
                key=lambda r:(-r['bps'],r['owner'])
            )

            assert sum(
                x['bps'] for x in values
            )==s['subtotal_bps']

            snapshots.append(dict(

                day=s['day'],

                basis=s['basis'],

                scope=s['scope'],

                url=s['url'],

                locator=s['locator'],

                subtotal_bps=s['subtotal_bps'],

                complete=False,

                owners=values
            ))

    desk=dict(

        method='TB150-UX04',

        definition=dict(
            id=eid,
            year=p.get('year',''),
            category=cat,
            review=review,
            q=q
        ),

        claim_total=len(rows),

        bins=ux04_bins(rows),

        ownership_snapshots=snapshots,

        historical_verification=False,

        ownership_control_inferred=False,

        complete_shareholder_register_certified=False
    )

    desk['fingerprint']=cube_digest(desk)

    d['desk']=desk

    return d


def ux04_compare(c,e,t,decisions,p):

    a=p.get('id','')
    b=p.get('other','')

    if not a or not b or a==b:

        raise ValueError(
            'Select two distinct stored entities'
        )

    year=p.get('year','')

    x=ux02_query(
        c,e,t,decisions,dict(id=a,year=year)
    )

    y=ux02_query(
        c,e,t,decisions,dict(id=b,year=year)
    )

    left={
        r['key']:r
        for r in x['profile']['readouts']
    }

    right={
        r['key']:r
        for r in y['profile']['readouts']
    }

    metrics=[]

    for key in UX02_METRICS:

        u,v=left.get(key),right.get(key)

        metrics.append(dict(

            key=key,

            a=u,

            b=v,

            comparison=ux04_comparable(u,v)
        ))

    result=dict(

        method='TB150-UX04-COMPARE',

        a=x['node'],

        b=y['node'],

        year=year,

        counts_a=x['profile']['modules'],

        counts_b=y['profile']['modules'],

        metrics=metrics,

        comparable_metrics=sum(
            r['comparison']['comparable']
            for r in metrics
        ),

        historical_verification=False,

        missing_as_zero=False,

        currency_conversion=False,

        financial_aggregation=False
    )

    result['fingerprint']=cube_digest(result)

    return result


def read(data,p):

    mode=p.get('mode')

    if mode not in (
        'ux04_context','ux04_compare'
    ):

        return _readux03b_desk(data,p)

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

        if mode=='ux04_compare':

            return ux04_compare(
                c,e,t,decisions,p
            )

        return ux04_context(
            c,e,t,decisions,p
        )

"""

JS=r'''

 const ux04Peers=new Map();
 const ux04Snapshot=new Map();

 function ux04Desk(d,s){

    const model=d.desk;

    const box=E('section',null,'ux04-desk');

    box.dataset.fingerprint=model.fingerprint;

    box.append(

        E('h3','Ερευνητικό γραφείο'),

        E('p',
            'Διάγραμμα · Πίνακας · Τεκμήριο')
    );

    const go=r=>{

        S.scope({offset:r.offset});

        S.claim(r.id);

        return render();
    };

    function groupSelect(rs){

        return go(
            rs.find(r=>r.id===s.selected)||rs[0]
        );
    }

    function bar(label,value,width,rs,cls){

        const row=E('div',null,'ux04-bar-row');

        const b=B(
            label+' · '+value,
            ()=>groupSelect(rs),
            cls
        );

        b.dataset.claimIds=JSON.stringify(
            rs.map(r=>r.id)
        );

        b.setAttribute(
            'aria-pressed',
            String(rs.some(r=>r.id===s.selected))
        );

        const track=E('div',null,'ux04-track');

        const fill=E('span');

        fill.style.width=
            Math.max(0,Math.min(100,width))+'%';

        track.append(fill);

        row.append(b,track);

        return row;
    }

    const coverage=E(
        'section',null,'ux04-panel'
    );

    coverage.append(

        E('h4',
            'Κατανομή ιστορικών καταχωρίσεων'),

        E('small',

            'Πλήρες επιλεγμένο εύρος: '+

            model.claim_total+

            ' ισχυρισμοί. Οι αριθμοί μετρούν '+

            'καταχωρίσεις, όχι ιστορική ισχύ ή επιρροή.')
    );

    const maximum=Math.max(
        1,...model.bins.map(x=>x.count)
    );

    for(const g of model.bins){

        coverage.append(bar(

            cats[g.category]||g.category,

            g.count,

            100*g.count/maximum,

            g.claims,

            'ux04-count-bar'
        ));
    }

    const table=E(
        'table',null,'ux01-table ux04-count-table'
    );

    for(const g of model.bins){

        const tr=E('tr');

        const td=E('td');

        const b=B(

            g.count+' καταχωρίσεις',

            ()=>groupSelect(g.claims),

            'ux04-count-cell'
        );

        b.dataset.claimIds=JSON.stringify(
            g.claims.map(r=>r.id)
        );

        td.append(b);

        tr.append(
            E('th',cats[g.category]||g.category),
            td
        );

        table.append(tr);
    }

    coverage.append(table);

    if(!model.bins.length)
        coverage.append(
            E('p','Δεν βρέθηκαν καταχωρίσεις.')
        );

    box.append(coverage);

    const ownership=E(
        'section',null,'ux04-panel'
    );

    ownership.append(
        E('h4','Αναφερόμενη μετοχική σύνθεση')
    );

    const snapshots=model.ownership_snapshots;

    if(!snapshots.length){

        ownership.append(E(

            'p',

            'Δεν υπάρχει κατάλληλο μετοχικό στιγμιότυπο '+

            'στο επιλεγμένο εύρος. '+

            'Δεν υποτίθεται μηδενική ιδιοκτησία.'
        ));

    }else{

        const key=JSON.stringify([
            s.world,s.entity,s.year,s.facet
        ]);

        const selectedIndex=snapshots.findIndex(

            x=>x.owners.some(

                g=>g.claims.some(
                    r=>r.id===s.selected
                )
            )
        );

        const index=Math.min(

            snapshots.length-1,

            selectedIndex>=0
                ?selectedIndex
                :(ux04Snapshot.get(key)||0)
        );

        const snapshot=snapshots[index];

        const pick=options(

            snapshots.map((x,i)=>[

                String(i),

                x.day+' · '+x.locator
            ]),

            'Μετοχικό στιγμιότυπο'
        );

        pick.className='ux04-snapshot';

        pick.value=String(index);

        pick.onchange=()=>{

            ux04Snapshot.set(
                key,Number(pick.value)
            );

            S.claim(null);

            render();
        };

        ownership.append(

            pick,

            E('p',

                'Αναφερόμενο υποσύνολο: '+

                snapshot.subtotal_bps/100+'%'),

            E('small',

                'Μία ημερομηνία, μία πηγή και '+

                'μία καταχωρισμένη βάση ποσοστών. '+

                'Η πληρότητα δεν έχει πιστοποιηθεί.'),

            E('small',snapshot.basis),

            E('small',snapshot.locator)
        );

        if(snapshot.url)
            ownership.append(urlLink(snapshot.url));

        for(const g of snapshot.owners){

            ownership.append(bar(

                g.label,

                g.bps/100+'%',

                g.bps/100,

                g.claims,

                'ux04-share-bar'
            ));
        }

        const t=E(
            'table',null,'ux01-table ux04-share-table'
        );

        for(const g of snapshot.owners){

            const tr=E('tr');

            const cell=E('td');

            const b=B(

                g.bps/100+'%',

                ()=>groupSelect(g.claims),

                'ux04-share-cell'
            );

            b.dataset.claimIds=JSON.stringify(
                g.claims.map(r=>r.id)
            );

            cell.append(b);

            tr.append(E('th',g.label),cell);

            t.append(tr);
        }

        ownership.append(t);
    }

    box.append(ownership);

    ux04Comparison(box,d,s);

    body.append(

        box,

        E('h3','Αναλυτικές καταχωρίσεις'),

        E('small',
            'Ο πίνακας που ακολουθεί δείχνει '+

            '25 ισχυρισμούς ανά σελίδα. '+

            'Τα διαγράμματα καλύπτουν το δηλωμένο εύρος.')
    );
 }

 function ux04Comparison(host,d,s){

    const box=E(
        'section',null,'ux04-panel ux04-comparison'
    );

    box.append(

        E('h4','Σύγκριση δύο οντοτήτων'),

        E('p',

            'Κοινό χρονικό εύρος: '+

            (s.year||'όλες οι χρονολογίες')+'. '+

            'Κάθε μέγεθος διατηρεί τη δική του '+

            'ημερομηνία, μονάδα και περίμετρο.')
    );

    const input=E('input');

    input.placeholder='Δεύτερη οντότητα';

    input.className='ux04-peer-query';

    input.setAttribute(
        'aria-label','Αναζήτηση δεύτερης οντότητας'
    );

    const matches=E('div',null,'ux04-peer-results');

    const output=E('div',null,'ux04-comparison-output');

    let searchTicket=0;

    const live=()=>box.isConnected&&dialog.open;

    async function search(){

        const q=input.value.trim();

        const token=++searchTicket;

        if(!q)return;

        const found=await req({
            mode:'search',q
        });

        if(!live()||token!==searchTicket)return;

        matches.replaceChildren();

        for(const n of found.rows.filter(
            n=>n.id!==s.entity
        )){

            const b=B(

                n.label+' · '+n.kind,

                ()=>{

                    ux04Peers.set(s.world,n.id);

                    return render();
                },

                'ux04-peer'
            );

            b.dataset.entityId=n.id;

            matches.append(b);
        }

        if(!matches.children.length)
            matches.append(
                E('p','Δεν βρέθηκε δεύτερη οντότητα.')
            );
    }

    box.append(

        input,

        B(
            'Αναζήτηση για σύγκριση',
            search,
            'ux04-peer-search'
        ),

        matches,

        output
    );

    host.append(box);

    const peer=ux04Peers.get(s.world);

    if(!peer||peer===s.entity)return;

    const clear=B(

        'Κατάργηση σύγκρισης',

        ()=>{

            ux04Peers.delete(s.world);

            return render();
        }
    );

    box.append(clear);

    async function compare(){

        output.replaceChildren(
            E('p','Ανάκτηση συγκριτικών δεδομένων…')
        );

        try{

            const v=await req({

                mode:'ux04_compare',

                id:s.entity,

                other:peer,

                year:s.year
            });

            if(!live())return;

            output.replaceChildren(

                E('h4',v.a.label+' / '+v.b.label),

                E('p',

                    'Κοινή χρονολογία έρευνας: '+

                    (v.year||'όλες οι χρονολογίες')),

                E('small',

                    'Η οικονομική σύγκριση δεν εφαρμόζει '+

                    'το θεματικό φίλτρο του πίνακα.')
            );

            const names={

                assets:'Ενεργητικό',

                equity:'Ίδια κεφάλαια',

                disbursements:'Ετήσιες εκταμιεύσεις',

                capital:'Ονομαστικό κεφάλαιο'
            };

            function cell(x,n,other){

                const td=E('td');

                if(!x){

                    td.append(
                        E('p','Άγνωστο')
                    );

                    return td;
                }

                const r=x.record;

                td.append(

                    E('strong',
                        x.value??'Μη υπολογίσιμο'),

                    E('small',r.day),

                    E('small',
                        r.scope.unit||'Άγνωστη μονάδα'),

                    E('small',
                        r.scope.currency||'Άγνωστο νόμισμα'),

                    E('small',
                        r.scope.perimeter||'Άγνωστη περίμετρος'),

                    E('small',r.decision),

                    B(

                        'Τεκμήριο',

                        ()=>{

                            ux04Peers.set(
                                s.world,other.id
                            );

                            S.scope({

                                entity:n.id,

                                page:'entity',

                                facet:x.category,

                                offset:x.offset
                            });

                            S.claim(r.id);

                            return render();
                        }
                    )
                );

                return td;
            }

            const wrap=E('div',null,'ux01-scroll');

            const table=E(
                'table',null,'ux04-compare-table'
            );

            const head=E('tr');

            for(const title of [
                'Μέγεθος',
                v.a.label,
                v.b.label,
                'Συμβατότητα'
            ]){

                head.append(E('th',title));
            }

            table.append(head);

            const reasons={

                missing_observation:
                    'Λείπει παρατήρηση',

                different_metric:
                    'Διαφορετικό μέγεθος',

                different_date:
                    'Διαφορετική ημερομηνία',

                different_original_definition:
                    'Διαφορετικός αρχικός ορισμός',

                different_value_field:
                    'Διαφορετικό πεδίο τιμής',

                additional_endpoint_scope:
                    'Πρόσθετη οντότητα στην περίμετρο',

                different_dimensions:
                    'Διαφορετικές διαστάσεις',

                incomplete_dimensions:
                    'Ελλιπείς διαστάσεις',

                blocked_or_conflicting:
                    'Αμφισβητούμενη ή αντικρουόμενη τιμή',

                missing_numeric_value:
                    'Απουσία αριθμητικής τιμής'
            };

            for(const m of v.metrics){

                const tr=E('tr');

                const state=E('td');

                state.dataset.comparable=String(
                    m.comparison.comparable
                );

                if(m.comparison.comparable){

                    state.append(

                        E('strong',
                            'Συμβατό στο μοντέλο'),

                        E('p',

                            'Β − Α: '+

                            m.comparison.delta+' '+

                            m.a.record.scope.unit)
                    );

                }else{

                    state.append(
                        E('strong','Μη συγκρίσιμο')
                    );

                    for(const reason of m.comparison.reasons)
                        state.append(
                            E('small',reasons[reason]||reason)
                        );
                }

                tr.append(

                    E('th',names[m.key]||m.key),

                    cell(m.a,v.a,v.b),

                    cell(m.b,v.b,v.a),

                    state
                );

                table.append(tr);
            }

            wrap.append(table);

            output.append(

                wrap,

                E('p',

                    v.comparable_metrics+

                    ' από 4 μεγέθη συμβατά στο μοντέλο.'),

                E('small',

                    'Δεν πραγματοποιείται μετατροπή νομισμάτων, '+

                    'άθροιση ασύμβατων τιμών ή συμπλήρωση '+

                    'αγνώστων με μηδενικά.'),

                E('small',
                    'SHA-256: '+v.fingerprint)
            );

            box.dataset.fingerprint=v.fingerprint;

            box.dataset.ready='true';

        }catch(e){

            if(live())
                output.replaceChildren(
                    E('p',String(e.message||e))
                );
        }
    }

    compare();
 }

'''

CSS=r'''

/* ATLAS TB150 UX-04 RESEARCH DESK */

.ux04-desk{
    margin:20px 0;
    border-top:1px solid #d6ded5;
    padding-top:12px;
}

.ux04-panel{
    padding:15px;
    margin:14px 0;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:7px;
}

.ux04-panel h4{
    font-family:Georgia,serif;
    font-size:19px;
    margin:5px 0 12px;
    color:#1d302d;
}

.ux04-bar-row{
    display:grid;
    grid-template-columns:
        minmax(0,1.3fr) minmax(0,1fr);
    gap:10px;
    align-items:center;
    padding:5px 0;
}

.ux04-bar-row button{
    text-align:left;
}

.ux04-track{
    display:block;
    height:16px;
    background:#e9ede7;
    border-radius:3px;
    overflow:hidden;
}

.ux04-track span{
    display:block;
    height:100%;
    background:#185a4c;
}

.ux04-share-table,.ux04-count-table{
    margin-top:15px;
}

.ux04-compare-table{
    width:100%;
    min-width:540px;
    border-collapse:collapse;
}

.ux04-compare-table td,.ux04-compare-table th{
    padding:10px;
    text-align:left;
    border:1px solid #d6ded5;
    vertical-align:top;
}

.ux04-compare-table th{
    background:#f4f4ee;
}

.ux04-compare-table td[data-comparable=false]{
    background:#f8f2e8;
}

.ux04-compare-table td[data-comparable=true]{
    background:#edf5f2;
}

.ux04-peer-results{
    display:grid;
    gap:6px;
    margin:10px 0;
}

.ux04-comparison input,.ux04-comparison button{
    margin:4px;
    max-width:100%;
}

@media(max-width:600px){

    .ux04-panel{
        padding:9px;
    }

    .ux04-bar-row{
        grid-template-columns:minmax(0,1fr);
        gap:4px;
    }

    .ux04-track{
        height:10px;
    }
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlasux03b_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlasux03b_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='TB150-UX03B'
    assert baseline['source_hashes']==EXPECTED
    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(
        'atlasux03b_permanent',path
    )

    old=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)

    chain=old.load_qa()

    q43,q=old.qa_modules(chain)

    print('PERMANENT UX-03B QA: VERIFIED')

    return old,chain,q43,q,baseline


def protected(q43,baseline):

    for name,digest in baseline['database_hashes'].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest,name


def real_qa(k):

    data=ROOT/'data'

    results=[]

    for year,category in (
        ('',''),
        ('1964','ownership'),
        ('1974','finance')
    ):

        p=dict(
            mode='ux04_context',
            id=NIBID,
            year=year,
            category=category
        )

        d=k.read(data,p)

        original=k.read(
            data,dict(p,mode='ux02_context')
        )

        assert {
            a:b for a,b in d.items()
            if a!='desk'
        }==original

        model=d['desk']

        assert model['claim_total']==d['total']

        assert sum(
            g['count'] for g in model['bins']
        )==d['total']

        by_id={}
        pages={}

        for group in model['bins']:

            assert group['count']==len(
                group['claims']
            )

            for r in group['claims']:

                assert r['id'] not in by_id

                by_id[r['id']]=r

                offset=r['offset']

                if offset not in pages:

                    part=k.read(data,dict(

                        p,

                        mode='ux02_context',

                        offset=str(offset)
                    ))

                    pages[offset]={
                        x['id']:x
                        for x in part['rows']
                    }

                source=pages[offset][r['id']]

                assert source['category']==group['category']

        for snapshot in model['ownership_snapshots']:

            assert not snapshot['complete']

            assert sum(

                x['bps']

                for x in snapshot['owners']

            )==snapshot['subtotal_bps']

            for owner in snapshot['owners']:

                for claim in owner['claims']:

                    assert claim['id'] in by_id

        assert k.read(data,p)==d

        print(

            'REAL RESEARCH DESK:',

            json.dumps({

                'year':year,

                'category':category,

                'claims':model['claim_total'],

                'snapshots':len(
                    model['ownership_snapshots']
                ),

                'fingerprint':model['fingerprint']
            })
        )

        results.append((p,d))

    assert results[0][1]['total']==197

    assert results[1][1]['total']==11

    assert results[1][1]['desk'][
        'ownership_snapshots'
    ]

    compare=dict(

        mode='ux04_compare',

        id=NIBID,

        other=PEER,

        year='1974'
    )

    d=k.read(data,compare)

    assert d==k.read(data,compare)

    assert not d['missing_as_zero']

    for metric in d['metrics']:

        if not metric['comparison']['comparable']:

            assert metric['comparison']['delta'] is None

    print(

        'REAL COMPARISON:',

        json.dumps({

            'a':d['a'],

            'b':d['b'],

            'year':d['year'],

            'comparable_metrics':d['comparable_metrics'],

            'fingerprint':d['fingerprint']
        },ensure_ascii=False)
    )

    results.append((compare,d))

    print('CHART / TABLE DATA AGREEMENT: PASS')
    print('EXACT CLAIM PAGE PROVENANCE: PASS')
    print('SOURCE-SCOPED SHARE SNAPSHOTS: PASS')
    print('STRICT COMPARABILITY: PASS')

    return results


def prepare_browser(old,chain,q):

    old.prepare_browser(chain)

    previous=q.qa_namespace['run_browser']

    def runux04(c):

        previous(c)

        print('=== TB150 UX-04 BROWSER QA ===')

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

            'REAL DESK ENTITY'
        )

        q.click(
            c,'.ux01-modes [data-mode=desk]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.ux04-desk')",

            'REAL RESEARCH DESK'
        )

        state=c.ev('AGUX.state()')

        params=dict(

            mode='ux04_context',

            id=NIBID,

            year=state['year'],

            category=state['facet'],

            offset=str(state['offset'])
        )

        model=q.get(params)['desk']

        assert c.ev(

            "document.querySelector('.ux04-desk')"

            ".dataset.fingerprint"

        )==model['fingerprint']

        for selector in (
            '.ux04-count-bar',
            '.ux04-count-cell'
        ):

            ids=c.ev(

                "Array.from(document.querySelectorAll("

                +json.dumps(selector)+

                ")).flatMap(e=>JSON.parse("

                "e.dataset.claimIds)).sort()"
            )

            assert ids==sorted(

                r['id']

                for group in model['bins']

                for r in group['claims']
            )

        print('REAL CHART / TABLE CLAIM SET: PASS')

        chosen=model['bins'][0]['claims'][0]

        q.click(c,'.ux04-count-bar')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().selected==="+

            json.dumps(chosen['id']),

            'CHART TO EXACT INSPECTOR'
        )

        assert chosen['id'] in c.ev(

            "document.querySelector("

            "'.ux01-inspector').innerText"
        )

        c.ev("""

            (()=>{

                document.querySelector(
                    '.ux01-controls input[aria-label="Έτος"]'
                ).value='1964';

                document.querySelector(
                    '.ux01-controls select[aria-label="Θεματική"]'
                ).value='ownership';

                return true;
            })()

        """)

        q.click(c,'.ux01-filter')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().year==='1964'"

            "&&!!document.querySelector('.ux04-share-bar')",

            'REAL 1964 OWNERSHIP CHART'
        )

        chart=c.ev("""

            Array.from(document.querySelectorAll(
                '.ux04-share-bar'
            )).flatMap(
                e=>JSON.parse(e.dataset.claimIds)
            ).sort()

        """)

        table=c.ev("""

            Array.from(document.querySelectorAll(
                '.ux04-share-cell'
            )).flatMap(
                e=>JSON.parse(e.dataset.claimIds)
            ).sort()

        """)

        assert chart==table

        q.click(c,'.ux04-share-bar')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!AGUX.state().selected",

            'OWNERSHIP CHART TO INSPECTOR'
        )

        selected=c.ev('AGUX.state()')

        assert selected['selected'] in chart

        for mode in ('profile','canvas','desk'):

            q.click(
                c,'.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="+

                json.dumps(mode),

                'DESK CONTEXT '+mode
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(selected,mode=mode)

            assert selected['selected'] in c.ev(

                "document.querySelector("

                "'.ux01-inspector').innerText"
            )

        print('CROSS-MODE CHART SELECTION: PASS')

        c.ev("""

            (()=>{

                document.querySelector(
                    '.ux04-peer-query'
                ).value='Banque Lambert';

                return true;
            })()

        """)

        q.click(c,'.ux04-peer-search')

        selector='.ux04-peer[data-entity-id="'+PEER+'"]'

        q.wait(

            c,

            "!!document.querySelector("+

            json.dumps(selector)+")",

            'EXACT SECOND ENTITY'
        )

        q.click(c,selector)

        comparison=q.get(dict(

            mode='ux04_compare',

            id=NIBID,

            other=PEER,

            year='1964'
        ))

        q.wait(

            c,

            "document.querySelector('.ux04-comparison')"

            "?.dataset.fingerprint==="+

            json.dumps(comparison['fingerprint']),

            'REAL COMPARATIVE DESK'
        )

        assert c.ev(

            "document.querySelectorAll("

            "'.ux04-compare-table td[data-comparable=true]')"

            ".length"

        )==comparison['comparable_metrics']

        state=c.ev('AGUX.state()')

        q.click(c,'.ux01-modes [data-mode=profile]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='profile'",

            'PROFILE FROM COMPARISON'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux04-comparison')"

            "?.dataset.fingerprint==="+

            json.dumps(comparison['fingerprint']),

            'COMPARISON CONTEXT RETAINED'
        )

        assert c.ev('AGUX.state()')==state

        q.click(c,'.ux01-close')

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('TB150 UX-04 BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux04


def verify_only():

    import atlas_knowledge as k

    old,chain,q43,q,baseline=load_qa()

    manifest=json.loads(

        (ROOT/'qa'/'atlasux04_manifest.json')

        .read_text(encoding='utf-8')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest

    protected(q43,manifest)

    k.ux04_test()

    for p,d in real_qa(k):

        assert q.get(p)==d

    prepare_browser(old,chain,q)

    q.browser_qa()

    print('STANDALONE UX-04 QA: PASS')


def main():

    print('=== ATLAS TB150 UX-04 RESEARCH DESK ===')

    old,chain,q43,q,baseline=load_qa()

    q03a,q02,q01,modules,b02,b03a=chain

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

    tests=q03a.regression_tests(
        q01,modules,b02
    )

    for i,r in enumerate(
        b03a['real_canvas_tests']
    ):

        tests['ux03a_'+str(i)]=dict(
            r['parameters'],
            mode='ux03_context'
        )

    for i,r in enumerate(
        baseline['system_tests']
    ):

        tests['ux03b_'+str(i)]=r['parameters']

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    for i,r in enumerate(
        baseline['system_tests']
    ):

        assert before[
            'ux03b_'+str(i)
        ]['system']['fingerprint']==r['fingerprint']

    print('CERTIFIED UX-03B BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlasux04_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlasux04_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.ux04_test()

    results=real_qa(k)

    js=originals['web/app.js'].decode('utf-8-sig')

    start=js.index('const AGUX=(()=>{')

    end=js.index('const AG40=(()=>{',start)

    section=js[start:end]

    section=q43.once(

        section,

        ' function entity(d,s){',

        JS+'\n function entity(d,s){'
    )

    # Extend the existing Desk without replacing
    # its original claim table or inspector.

    pattern=r"const table=E\(\s*'table',null,'ux01-table'\s*\);"

    section,count=re.subn(

        pattern,

        lambda m:'ux04Desk(d,s);\n        '+m.group(0),

        section
    )

    assert count==1,count

    section=q43.once(

        section,

        ":'ux02_context',",

        ":(s.mode==='desk'?"

        "'ux04_context':'ux02_context'),"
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

    candidate=backup/'candidateux04.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux04_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux04_manifest.json'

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

        print('LIVE/OFFLINE RESEARCH DESK: PASS')

        regression()

        prepare_browser(old,chain,q)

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

            version='TB150-UX04',

            engine_baseline='4.5F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            coordinated_chart_table_inspector=True,

            comparison_two_entities=True,

            comparison_session_scoped=True,

            strict_metric_comparability=True,

            missing_as_zero=False,

            historical_verification=False,

            full_financial_time_series_ui=False,

            configurable_research_surfaces=False,

            full_semantic_canvas=False,

            transactional_folder=False,

            human_ux_validation=False,

            ux_contract_full_implementation=False,

            desk_tests=[

                dict(

                    parameters=p,

                    fingerprint=(
                        d['desk']['fingerprint']
                        if 'desk' in d
                        else d['fingerprint']
                    )
                )

                for p,d in results
            ]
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

        print('PERMANENT UX-04 QA:',permanent)

        print('RESEARCH DESK MANIFEST: PASS')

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
                tests['ux03b_0']
            )==before['ux03b_0']

            print('CERTIFIED UX-03B RESTORED: PASS')

        raise

    print('TB150 UX-04: CERTIFIED')

    print('COORDINATED CHART / TABLE / INSPECTOR: ENABLED')
    print('FULL-SCOPE CLAIM COUNT CHARTS: ENABLED')
    print('SOURCE-SCOPED OWNERSHIP CHARTS: ENABLED')
    print('EXACT CHART TO CLAIM NAVIGATION: ENABLED')
    print('TWO-ENTITY COMPARISON: ENABLED')
    print('STRICT METRIC COMPARABILITY: ENABLED')
    print('UNKNOWN VALUES AS ZERO: DISABLED')
    print('CROSS-MODE COMPARISON CONTEXT: ENABLED')
    print('LEGACY SCIENTIFIC ENGINES: PRESERVED')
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