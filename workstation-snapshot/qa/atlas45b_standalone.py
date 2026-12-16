from pathlib import Path
from datetime import datetime
from contextlib import closing
from collections import Counter
import os,sys,json,sqlite3,hashlib
import subprocess,shutil,importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"663c9693815389894ca10f45cecd3c4147a5d2cee7636c50af99b4acb4349551",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"7b57dac2e5b78b343283f7272e0e14d55612b042c1f5d50eecd3b0cdda940c20",
    "web/index.html":"d1774e441ee1370554e336f9f6c45bbe2d2e271d01a800115efa5544a1378b73",
    "web/style.css":"12226d7a73c263d5cad367f3b0dbcfb2625a18f3b985ce05636d99e273ae4bdb"
}

NIBID=(
    "src:18c309cb39f8d52776aa061b7fea6cd2f"
    "610d63b93b784b0a25e7903a928022d"
)

PEER=(
    "src:1c82da1f308bd69c8ff8ab8277a2e792d"
    "599327db22af5712bfddc9f116b6b04"
)

EXTENSION=r"""

# ATLAS 4.5B TEMPORAL DISCOVERY

_read45a_temporal_discovery=read

D45B_PAIR_LIMIT=200
D45B_GLOBAL_LIMIT=20000


def d45b_bounds(period):

    kind=period['kind']

    if kind=='point':

        a,b=period['start']

        return (
            (a,b),
            (a,a) if a==b else None
        )

    if kind=='tenure':

        a,b=period['start']
        c,d=period['end']

        return (
            (a,d-1),
            (b,c-1) if b<c else None
        )

    return None,None


def d45b_pair(a,b,window=None):

    x,xc=d45b_bounds(a)
    y,yc=d45b_bounds(b)

    if x is None or y is None:

        return {
            'status':'unknown_time_or_range'
        }

    lo=max(x[0],y[0])
    hi=min(x[1],y[1])

    if window:

        lo=max(lo,window[0])
        hi=min(hi,window[1])

    if lo>hi:

        return {
            'status':'disjoint_in_model'
        }

    result={

        'status':'possible_common_date',

        'possible_start':
            T36Date.fromordinal(lo).isoformat(),

        'possible_end':
            T36Date.fromordinal(hi).isoformat()
    }

    if xc and yc:

        l=max(lo,xc[0],yc[0])
        h=min(hi,xc[1],yc[1])

        if l<=h:

            result.update(

                status='common_date_in_model',

                core_start=
                    T36Date.fromordinal(l).isoformat(),

                core_end=
                    T36Date.fromordinal(h).isoformat()
            )

    return result


def d45b_paths(edges,seed,window=None):

    raw=d45_scan(edges,seed,1)

    counts=Counter()

    results=[]

    examined=0
    limited=0

    rank={
        'common_date_in_model':0,
        'possible_common_date':1,
        'unknown_time_or_range':2,
        'disjoint_in_model':3
    }

    for target in raw['candidates']:

        for path in target['paths']:

            mid=path['middle']

            left=sorted(
                edges[tuple(sorted((seed,mid)))],
                key=lambda r:r['id']
            )

            right=sorted(
                edges[tuple(sorted(
                    (mid,target['target'])
                ))],
                key=lambda r:r['id']
            )

            size=len(left)*len(right)

            n=0

            local=Counter()

            examples={}

            for a in left:

                for b in right:

                    if (
                        n>=D45B_PAIR_LIMIT
                        or examined>=D45B_GLOBAL_LIMIT
                    ):

                        break

                    hit=d45b_pair(
                        a['period'],
                        b['period'],
                        window
                    )

                    s=hit['status']

                    local[s]+=1

                    n+=1
                    examined+=1

                    if s not in examples:

                        examples[s]=dict(
                            hit,left=a,right=b
                        )

                if (
                    n>=D45B_PAIR_LIMIT
                    or examined>=D45B_GLOBAL_LIMIT
                ):

                    break

            counts.update(local)

            if n<size:
                limited+=1

            status=(
                min(local,key=lambda s:rank[s])
                if local
                else 'not_examined'
            )

            results.append(dict(

                target=target['target'],

                middle=mid,

                status=status,

                pair_counts=dict(local),

                examined=n,

                total_pairs=size,

                complete=n==size,

                examples=sorted(
                    examples.values(),
                    key=lambda x:rank[x['status']]
                )
            ))

    results.sort(
        key=lambda r:(
            rank.get(r['status'],4),
            r['target'],
            r['middle']
        )
    )

    return dict(

        rows=results,

        pair_counts=dict(counts),

        examined=examined,

        limited_paths=limited,

        structural_truncated=raw['truncated'],

        path_total=len(results)
    )


def d45b_query(c,e,t,decisions,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    when=p.get('when','').strip()

    window=t36_bounds(when) if when else None

    if when and window is None:

        raise ValueError(
            'Use YYYY, YYYY-MM or YYYY-MM-DD'
        )

    layer=p.get('layer','')

    review=p.get('review','')

    status=p.get('status','')

    if layer and layer not in T36_LAYERS:

        raise ValueError('Unknown layer')

    if review not in ('','accepted'):

        raise ValueError('Unknown review filter')

    if status not in (
        '',
        'common_date_in_model',
        'possible_common_date',
        'unknown_time_or_range',
        'disjoint_in_model',
        'not_examined'
    ):

        raise ValueError('Unknown status')

    offset=max(0,int(p.get('offset',0)))

    edges=d45_edges(
        c,decisions,d45_pages(e,t),
        None,layer,review
    )

    raw=d45b_paths(edges,eid,window)

    rows=raw.pop('rows')

    summary=dict(
        Counter(r['status'] for r in rows)
    )

    definition=dict(
        id=eid,
        when=when,
        layer=layer,
        review=review
    )

    fingerprint=cube_digest(dict(

        definition=definition,

        scope=raw,

        rows=rows
    ))

    selected=[
        r for r in rows
        if not status or r['status']==status
    ]

    result=[]

    for r in selected[offset:offset+25]:

        result.append(dict(
            r,
            target=info(c,r['target']),
            middle=info(c,r['middle'])
        ))

    return dict(

        method='4.5B',

        seed=seed,

        definition=definition,

        summary=summary,

        **raw,

        total=len(selected),

        rows=result,

        fingerprint=fingerprint,

        status=status,

        limits=dict(
            pairs_per_path=D45B_PAIR_LIMIT,
            total_pairs=D45B_GLOBAL_LIMIT
        ),

        historical_verification=False,

        simultaneous_relationships_verified=False,

        identity_merges=False
    )


def d45b_test():

    global D45B_PAIR_LIMIT

    a=t36_period({'date':'1964-01-01'},False)
    b=t36_period({'year':1964},False)
    c=t36_period({'date':'1974-01-01'},False)

    t=t36_period({
        'start':'1963',
        'end':'1965'
    },True)

    r=t36_period({
        'start':'1963',
        'end':'1965'
    },False)

    assert d45b_pair(a,a)['status']==(
        'common_date_in_model'
    )

    assert d45b_pair(a,b)['status']==(
        'possible_common_date'
    )

    assert d45b_pair(a,c)['status']==(
        'disjoint_in_model'
    )

    assert d45b_pair(a,t)['status']==(
        'common_date_in_model'
    )

    assert d45b_pair(a,r)['status']==(
        'unknown_time_or_range'
    )

    assert d45b_pair(
        a,a,t36_bounds('1974')
    )['status']=='disjoint_in_model'

    assert d45b_pair(
        t36_period({
            'date':'1965-12-31'
        },False),
        t
    )['status']=='disjoint_in_model'

    assert d45b_pair(
        t36_period({},False),a
    )['status']=='unknown_time_or_range'

    def row(i,p):

        return dict(
            id=i,
            period=p,
            pages=[],
            layer='ownership'
        )

    e={
        ('a','b'):[
            row('1',a),
            row('2',b)
        ],
        ('b','c'):[
            row('3',a),
            row('4',c)
        ]
    }

    d=d45b_paths(e,'a')

    assert (
        d['examined']==4
        and d['path_total']==1
        and d['rows'][0]['status']
            =='common_date_in_model'
    )

    assert d==d45b_paths(
        dict(reversed(list(e.items()))),
        'a'
    )

    limit=D45B_PAIR_LIMIT

    try:

        D45B_PAIR_LIMIT=1

        limited=d45b_paths(e,'a')

        assert (
            limited['limited_paths']==1
            and limited['examined']==1
        )

    finally:

        D45B_PAIR_LIMIT=limit

    print('TEMPORAL DISCOVERY CORE: 11/11 PASS')


def read(data,p):

    if p.get('mode')!='temporal_discovery':

        return _read45a_temporal_discovery(data,p)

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

        return d45b_query(
            c,e,t,ownership.latest(rc),p
        )

"""

JS=r'''

/* ATLAS 4.5B TEMPORAL DISCOVERY */

const AG45B=(()=>{

 const labels={

    common_date_in_model:
        'Κοινή ημερομηνία στο μοντέλο',

    possible_common_date:
        'Πιθανή κοινή ημερομηνία',

    unknown_time_or_range:
        'Ανεπαρκή χρονικά στοιχεία',

    disjoint_in_model:
        'Χωρίς κοινή ημερομηνία στο εξεταζόμενο εύρος',

    not_examined:
        'Δεν εξετάστηκε'
 };

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function select(items){

    const s=E('select');

    for(const [v,t] of items)
        s.append(new Option(t,v));

    return s;
 }

 function evidence(r){

    const box=E(
        'div',null,'a45-evidence'
    );

    box.dataset.claimId=r.id;

    box.append(

        E('strong',
            r.subject_label+' → '+r.object_label),

        E('p',
            r.predicate+' · '+r.decision),

        E('p',
            'Χρονικός τύπος: '+r.period.kind),

        E('p',
            'Κατάσταση: '+
            (r.reported_status||'Μη προσδιορισμένη')),

        E('small',
            r.locator||'Χωρίς εντοπιστή')
    );

    if(r.pk!=null)
        box.append(
            B('Αρχική εγγραφή',()=>detail(r.pk))
        );

    if(/^https?:\/\//i.test(r.url||''))
        box.append(urlLink(r.url));

    for(const p of r.pages||[]){

        box.append(
            B(
                'Πρωτογενής σελίδα '+p.page,

                ()=>AG44.open(
                    p.sha256,p.page
                )
            )
        );
    }

    return box;
 }

 function mount(host,n){

    const box=E('details',null,'a45b');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45b-when';

    when.placeholder=
        'Προαιρετικό έτος, μήνας ή ημερομηνία';

    const status=select([
        ['','Όλες οι διαδρομές'],
        ...Object.entries(labels)
    ]);

    status.className='a45b-status';

    const layer=select([
        ['','Όλα τα επίπεδα'],
        ['family','Οικογένεια'],
        ['ownership','Ιδιοκτησία'],
        ['roles','Θητείες'],
        ['finance','Οικονομικές σχέσεις'],
        ['institutions','Θεσμοί'],
        ['other','Λοιπά']
    ]);

    const review=select([
        ['','Μη απορριφθέντες / μη αμφισβητούμενοι'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const output=E(
        'div',null,'a45b-output'
    );

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Χρονική ανάλυση…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'temporal_discovery',
                    id:n.id,
                    when:when.value.trim(),
                    status:status.value,
                    layer:layer.value,
                    review:review.value,
                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',

                    'Η χρονική συμβατότητα δεν πιστοποιεί '+
                    'ότι οι δύο ιστορικές σχέσεις υπήρχαν '+
                    'πράγματι ταυτόχρονα.',

                    'a42-warning'),

                E('h4',
                    d.path_total+
                    ' καταχωρισμένες διαδρομές δύο βημάτων'),

                E('p',
                    d.examined+
                    ' εξετασμένα ζεύγη ισχυρισμών'),

                E('p',
                    d.limited_paths+
                    ' διαδρομές με μη πλήρη εξέταση')
            );

            if(d.structural_truncated){

                output.append(E(
                    'p',
                    'Ενεργοποιήθηκε και το όριο δομικής εξερεύνησης.',
                    'a42-warning'
                ));
            }

            const summary=E(
                'div',null,'a45b-summary'
            );

            for(const [key,text] of Object.entries(labels)){

                const item=E(
                    'article',null,'a45b-metric'
                );

                item.append(

                    E('strong',d.summary[key]||0),

                    E('small',text)
                );

                summary.append(item);
            }

            output.append(summary);

            output.append(E(

                'p',

                'Η κατάταξη κάθε διαδρομής δείχνει την καλύτερη '+
                'χρονική συμβατότητα που βρέθηκε, όχι την '+
                'κατάσταση όλων των ζευγών ισχυρισμών.',

                'a40-muted'
            ));

            for(const r of d.rows){

                const card=E(
                    'details',null,'a45b-path'
                );

                card.dataset.status=r.status;

                card.dataset.target=r.target.id;

                card.dataset.middle=r.middle.id;

                card.append(

                    E('summary',
                        r.target.label+' μέσω '+r.middle.label),

                    E('strong',
                        labels[r.status]||r.status),

                    E('p',
                        r.examined+'/'+r.total_pairs+
                        ' ζεύγη εξετάστηκαν'),

                    B(
                        r.middle.label,
                        ()=>AG30.open(r.middle.id)
                    ),

                    B(
                        r.target.label,
                        ()=>AG30.open(r.target.id)
                    )
                );

                if(!r.complete){

                    card.append(E(
                        'p',
                        'Η εξέταση είναι ελλιπής. Δεν τεκμηριώνεται απουσία.',
                        'a42-warning'
                    ));
                }

                for(const [key,count] of Object.entries(
                    r.pair_counts
                )){

                    card.append(E(
                        'small',
                        (labels[key]||key)+': '+count
                    ));
                }

                for(const hit of r.examples){

                    const section=E('details');

                    section.append(
                        E('summary',
                            labels[hit.status]||hit.status)
                    );

                    if(hit.possible_start){

                        section.append(E(
                            'p',

                            'Πιθανό χρονικό εύρος: '+

                            hit.possible_start+' — '+

                            hit.possible_end
                        ));
                    }

                    if(hit.core_start){

                        section.append(E(
                            'p',

                            'Κοινό χρονικό εύρος στο μοντέλο: '+

                            hit.core_start+' — '+

                            hit.core_end
                        ));
                    }

                    section.append(

                        E('h4','Πρώτος ισχυρισμός'),

                        evidence(hit.left),

                        E('h4','Δεύτερος ισχυρισμός'),

                        evidence(hit.right)
                    );

                    card.append(section);
                }

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.total;

            output.append(

                prev,

                E('span',
                    ' '+d.total+' αποτελέσματα '),

                next,

                E('p',
                    'SHA-256 ανάλυσης: '+d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.total=String(d.total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(t===ticket){

                output.replaceChildren(
                    E('p',e.message)
                );
            }
        }
    }

    function invalidate(){

        ticket++;

        loaded=false;

        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(E(
            'p',
            'Εκτέλεσε νέα χρονική ανάλυση.'
        ));
    }

    for(const field of [
        when,status,layer,review
    ]){

        field.addEventListener(
            'input',invalidate
        );
    }

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        when,status,layer,review,

        B(
            'Έλεγχος χρονικής συμβατότητας',

            ()=>{
                offset=0;
                return run();
            },

            'a45b-run a40-primary'
        )
    );

    box.append(

        E('summary',
            'Χρονική ανακάλυψη ιστορικών διαδρομών'),

        E('p',

            'Εξετάζει τα χρονικά όρια των καταχωρισμένων '+
            'ισχυρισμών χωρίς να υποθέτει διάρκεια '+
            'όπου αυτή δεν έχει καταγραφεί.',

            'a40-muted'),

        controls,

        output
    );

    host.append(box);

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)run();
    });
 }

 return {mount};

})();
'''

CSS=r'''

/* ATLAS 4.5B TEMPORAL DISCOVERY */

.a45b{
    margin:15px 0;
    padding:16px;
    background:#f8fafb;
    border:1px solid #dce5eb;
    border-radius:10px;
    overflow-wrap:anywhere;
}

.a45b summary{
    cursor:pointer;
    font-weight:600;
}

.a45b-summary{
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(150px,1fr));
    gap:10px;
    margin:14px 0;
}

.a45b-metric{
    display:grid;
    gap:8px;
    padding:13px;
    background:white;
    border:1px solid #dce5eb;
    border-radius:8px;
}

.a45b-metric strong{
    font-size:25px;
}

.a45b-path{
    background:white;
    border:1px solid #dce5eb;
    border-left:4px solid #8398a4;
    border-radius:8px;
    padding:13px;
    margin:10px 0;
}

.a45b-path[data-status="common_date_in_model"]{
    border-left-color:#55856c;
}

.a45b-path[data-status="possible_common_date"]{
    border-left-color:#cba04d;
}

.a45b-path[data-status="disjoint_in_model"]{
    border-left-color:#ad7777;
}

.a45b-path small{
    display:block;
    margin:7px 0;
}

.a45b-path details{
    padding:10px;
    margin-top:10px;
    border:1px solid #dce5eb;
    border-radius:6px;
}
'''

def sha(blob):

    return hashlib.sha256(blob).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas45a_standalone.py'

    manifest=json.loads(
        (ROOT/'qa'/'atlas45a_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert manifest['version']=='4.5A'

    assert manifest['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(

        'atlas45a_permanent_qa',path
    )

    q45=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q45)

    modules=q45.load_qa()

    print('PERMANENT 4.5A QA: VERIFIED')

    return q45,modules,manifest


def real_qa(k,data):

    p=dict(
        mode='temporal_discovery',
        id=NIBID
    )

    d=k.read(data,p)

    assert d['path_total']>=123

    assert d['examined']>0

    assert sum(
        d['pair_counts'].values()
    )==d['examined']

    assert sum(
        d['summary'].values()
    )==d['path_total']

    assert k.read(data,p)==d

    assert not d[
        'simultaneous_relationships_verified'
    ]

    later=k.read(data,{
        **p,'offset':'25'
    })

    assert later['fingerprint']==d['fingerprint']

    def keys(result):

        return {
            (
                r['target']['id'],
                r['middle']['id']
            )
            for r in result['rows']
        }

    assert not keys(d)&keys(later)

    accepted=k.read(data,{
        **p,'review':'accepted'
    })

    assert accepted['path_total']==0

    assert accepted['examined']==0

    for status,count in d['summary'].items():

        subset=k.read(data,{
            **p,'status':status
        })

        assert subset['total']==count

        assert subset['fingerprint']==d['fingerprint']

        assert all(
            r['status']==status
            for r in subset['rows']
        )

    with closing(
        sqlite3.connect(
            (data/k.DBNAME).resolve().as_uri()+'?mode=ro',
            uri=True
        )
    ) as c:

        for r in d['rows']:

            assert r['examined']<=r['total_pairs']

            mid=r['middle']['id']

            target=r['target']['id']

            for hit in r['examples']:

                for side,expected in (

                    ('left',{NIBID,mid}),

                    ('right',{mid,target})
                ):

                    claim=c.execute(
                        'SELECT subject,object FROM claim WHERE id=?',
                        (hit[side]['id'],)
                    ).fetchone()

                    assert claim is not None

                    assert set(claim)==expected

                expected=k.d45b_pair(

                    hit['left']['period'],

                    hit['right']['period']
                )

                assert expected['status']==hit['status']

    y64=k.read(data,{
        **p,'when':'1964'
    })

    y74=k.read(data,{
        **p,'when':'1974'
    })

    assert y64['fingerprint']!=y74['fingerprint']

    assert y64['path_total']==d['path_total']

    assert y74['path_total']==d['path_total']

    peer=k.read(data,{
        **p,'id':PEER
    })

    assert sum(
        peer['summary'].values()
    )==peer['path_total']

    for title,result in (

        ('ALL TIME',d),

        ('1964',y64),

        ('1974',y74),

        ('SECOND ENTITY',peer)
    ):

        print(

            'REAL TEMPORAL DISCOVERY '+title+':',

            json.dumps({

                key:value

                for key,value in result.items()

                if key!='rows'
            },ensure_ascii=False)
        )

    print('EXACT PATH PROVENANCE: PASS')

    print('REAL TEMPORAL CLASSIFICATION: PASS')

    print('TEMPORAL FILTER AND PAGINATION: PASS')

    print('REPRODUCIBILITY: PASS')

    print('ACCEPTED-ONLY FILTER: PASS')

    return d,y64,y74


def prepare_browser(q45,modules):

    q44b,q44,q43,q42,q,m=modules

    q45.prepare_browser(modules)

    previous=q.qa_namespace['run_browser']

    def run45b(c):

        previous(c)

        print(
            '=== ATLAS 4.5B TEMPORAL BROWSER QA ==='
        )

        c.ev(
            "(async()=>{await AG30.open("+
            json.dumps(NIBID)+");return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.a45b')"
            "?.dataset.entityId==="+json.dumps(NIBID),

            'EXACT TEMPORAL DISCOVERY PROFILE'
        )

        q.click(c,'.a45b > summary')

        d=q.get({
            'mode':'temporal_discovery',
            'id':NIBID
        })

        q.wait(

            c,

            "document.querySelector('.a45b')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.a45b')"
            ".dataset.fingerprint==="+
            json.dumps(d['fingerprint']),

            'REAL TEMPORAL DISCOVERY RESULTS'
        )

        assert c.ev(

            "document.querySelectorAll("
            "'.a45b-path').length"

        )==len(d['rows'])

        assert c.ev(

            "document.querySelector("
            "'.a45b-path').dataset.target"

        )==d['rows'][0]['target']['id']

        assert c.ev(

            "document.querySelector("
            "'.a45b-path').dataset.status"

        )==d['rows'][0]['status']

        assert c.ev(

            "document.querySelectorAll("
            "'.a45b-metric').length"

        )==5

        print('EXACT TEMPORAL RESULT DISPLAY: PASS')

        c.ev("""
            (()=>{
                const e=document.querySelector(
                    '.a45b-when'
                );

                e.value='1964';

                e.dispatchEvent(
                    new Event('input')
                );

                return true;
            })()
        """)

        assert c.ev(

            "document.querySelector("
            "'.a45b').dataset.ready"

        )=='false'

        q.click(c,'.a45b-run')

        result=q.get({
            'mode':'temporal_discovery',
            'id':NIBID,
            'when':'1964'
        })

        q.wait(

            c,

            "document.querySelector('.a45b')"
            "?.dataset.fingerprint==="+
            json.dumps(result['fingerprint']),

            'TIME WINDOW RECOMPUTATION'
        )

        key=next(iter(result['summary']))

        c.ev(

            "(()=>{const e=document.querySelector("
            "'.a45b-status');e.value="+

            json.dumps(key)+

            ";e.dispatchEvent(new Event('input'));"

            "return true})()"
        )

        q.click(c,'.a45b-run')

        filtered=q.get({
            'mode':'temporal_discovery',
            'id':NIBID,
            'when':'1964',
            'status':key
        })

        q.wait(

            c,

            "document.querySelector('.a45b')"
            "?.dataset.ready==='true'"
            "&&Number(document.querySelector("
            "'.a45b').dataset.total)==="+
            str(filtered['total']),

            'TEMPORAL STATUS FILTER'
        )

        assert c.ev(

            "Array.from(document.querySelectorAll("
            "'.a45b-path')).every(r=>r.dataset.status==="

            +json.dumps(key)+")"
        )

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('ATLAS 4.5B BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run45b


def verify_only():

    import atlas_knowledge as k

    q45,modules,baseline=load_qa()

    q44b,q44,q43,q42,q,m=modules

    manifest=json.loads(
        (ROOT/'qa'/'atlas45b_manifest.json')
        .read_text(encoding='utf-8')
    )

    for name,digest in manifest[
        'source_hashes'
    ].items():

        assert sha((ROOT/name).read_bytes())==digest

    for name,digest in manifest[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest

    k.d45b_test()

    d,y64,y74=real_qa(k,ROOT/'data')

    assert q.get({
        'mode':'temporal_discovery',
        'id':NIBID
    })==d

    prepare_browser(q45,modules)

    q.browser_qa()

    print('STANDALONE ATLAS 4.5B QA: PASS')


def main():

    print(
        '=== ATLAS 4.5B TEMPORAL DISCOVERY ENGINE ==='
    )

    q45,modules,baseline=load_qa()

    q44b,q44,q43,q42,q,m=modules

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    data=ROOT/'data'

    def protected():

        for name,digest in baseline[
            'database_hashes'
        ].items():

            assert q43.file_sha(
                data/name
            )==digest,name

    protected()

    tests=dict(q.TESTS)

    tests.update(

        ontology={
            'mode':'ontology_projection',
            'id':NIBID
        },

        evidence_stats={
            'mode':'evidence_stats'
        },

        evidence_index={
            'mode':'evidence_index',
            'id':NIBID
        },

        evidence_text_stats={
            'mode':'evidence_text_stats'
        },

        evidence_search={
            'mode':'evidence_text_search',
            'q':'RESTRICTED'
        },

        discovery={
            'mode':'discovery',
            'id':NIBID
        },

        discovery_compare={
            'mode':'discovery',
            'id':NIBID,
            'a':'1964',
            'b':'1974'
        }
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['discovery']==baseline[
        'real_discovery'
    ]

    assert before['discovery_compare']==baseline[
        'real_temporal_comparison'
    ]

    assert before['discovery']['a'][
        'candidate_total'
    ]==123

    assert before['evidence_text_stats'][
        'page_count'
    ]==277

    print('CERTIFIED 4.5A LIVE BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas45b_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(
        compile(
            knowledge,
            'atlas45b_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.d45b_test()

    offline,y64,y74=real_qa(k,data)

    js=originals['web/app.js'].decode(
        'utf-8-sig'
    )

    js=q43.once(

        js,

        'const AG40=(()=>{',

        JS+'\nconst AG40=(()=>{'
    )

    js=q43.once(

        js,

        'AG45.mount(panel,n);',

        'AG45.mount(panel,n);\n'
        '    AG45B.mount(panel,n);'
    )

    html=q43.once(

        originals['web/index.html']
        .decode('utf-8-sig'),

        'Research workstation / Discovery Engine 4.5A',

        'Research workstation / Temporal Discovery 4.5B'
    )

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={

        'atlas_knowledge.py':
            knowledge.encode('utf-8'),

        'web/app.js':
            js.encode('utf-8'),

        'web/index.html':
            html.encode('utf-8'),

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

    print('VERIFIED SOURCE BACKUP:',backup)

    candidate=backup/'candidate45b.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlas45b_standalone.py'

    manifest_path=ROOT/'qa'/'atlas45b_manifest.json'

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

        protected()

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        subprocess.run(

            [
                'powershell.exe',
                '-NoProfile',
                '-Command',
                'Stop-Process -Id '+
                str(server['ProcessId'])+
                ' -ErrorAction Stop'
            ],

            check=True,
            timeout=30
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

            assert q.fetch(route)==new[name]

        for when,result in (

            ('',offline),

            ('1964',y64),

            ('1974',y74)
        ):

            assert q.get({
                'mode':'temporal_discovery',
                'id':NIBID,
                'when':when
            })==result

        print('LIVE/OFFLINE TEMPORAL RESULTS: PASS')

        regression()

        prepare_browser(q45,modules)

        q.browser_qa()

        regression()

        protected()

        for name,blob in new.items():

            assert (ROOT/name).read_bytes()==blob

        assert (
            ROOT/'atlas.py'
        ).read_bytes()==originals['atlas.py']

        q.atomic_write(

            permanent,

            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='4.5B',

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline[
                'database_hashes'
            ],

            temporal_all_time=offline,

            temporal_1964=y64,

            temporal_1974=y74,

            historical_verification=False,

            simultaneous_relationships_verified=False,

            inferred_relationships=False,

            certified_spatial_anchors=0,

            discovery_scope=
                'bounded temporal compatibility of claim paths'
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

        print('PERMANENT 4.5B QA:',permanent)

        print('PERMANENT TEMPORAL MANIFEST: PASS')

    except BaseException:

        protected()

        for name in written:

            assert (
                ROOT/name
            ).read_bytes()==new[name],(
                'Rollback refused: concurrent source change'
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
                tests['discovery']
            )==before['discovery']

            assert q.get(
                tests['integrated']
            )==before['integrated']

            print('CERTIFIED ATLAS 4.5A RESTORED: PASS')

        raise

    print('ATLAS 4.5B: CERTIFIED')

    print('TEMPORAL PATHS:',offline['path_total'])

    print('CLAIM PAIRS EXAMINED:',offline['examined'])

    print(
        'TEMPORAL CLASSIFICATION:',
        json.dumps(offline['summary'])
    )

    print(
        'PAIR CLASSIFICATION:',
        json.dumps(offline['pair_counts'])
    )

    print(
        'INCOMPLETELY EXAMINED PATHS:',
        offline['limited_paths']
    )

    print('EXACT DATE COMPATIBILITY: ENABLED')

    print('UNCERTAIN DATE COMPATIBILITY: ENABLED')

    print('HALF-OPEN TENURE MODEL: ENABLED')

    print('POINT OBSERVATION CONTINUATION: DISABLED')

    print('UNKNOWN TEMPORAL RANGE PRESERVATION: ENABLED')

    print('EXACT CLAIM PATH PROVENANCE: ENABLED')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('AUTOMATIC IDENTITY MERGES: DISABLED')

    print('PROTECTED DATABASE WRITES: 0')

    print('PERMANENT INDEPENDENT QA: ENABLED')

    print('DOWNLOADS: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()