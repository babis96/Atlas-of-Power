from pathlib import Path
from datetime import datetime
import os,sys,json,sqlite3,hashlib
import subprocess,shutil,importlib.util,types
from contextlib import closing

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"2090e6c92bbe4ffc2b08450e8f7512b0446394ebebb915523067d332ce1f9bfd",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"9a1e963f65ea88b8b8565d6b73147a7c7e93e59d3065e6204086500cfaa1c111",
    "web/index.html":"87b322956ff9ed75756b67560b0e7899409b47bddc5fb7b3ca3941a62c53cc82",
    "web/style.css":"5c201ca4952c249626cfc06aef6d3014f130df544ae26094c0fe2e785b5822ea"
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

# ATLAS 4.5D STATISTICAL DISCOVERY

from collections import defaultdict, Counter
from fractions import Fraction
from contextlib import closing
from pathlib import Path
import random,hashlib,json,sqlite3

_read45c_statistical=read

D45D_CAP=200
D45D_SAMPLES=32


def d45d_scope(edges,seed,radius,cap=D45D_CAP):

    adj=defaultdict(set)

    for a,b in edges:
        adj[a].add(b)
        adj[b].add(a)

    found={seed}
    frontier={seed}
    excluded=set()

    for _ in range(radius):

        candidates=sorted(
            set().union(
                *(adj[n] for n in frontier)
            )-found
        ) if frontier else []

        take=candidates[
            :max(0,cap-len(found))
        ]

        excluded.update(
            candidates[len(take):]
        )

        frontier=set(take)

        found.update(frontier)

        if not frontier:
            break

    inside={
        p:r
        for p,r in sorted(edges.items())
        if p[0] in found and p[1] in found
    }

    boundary=sum(
        (a in found)!=(b in found)
        for a,b in edges
    )

    return (
        sorted(found),
        inside,
        boundary,
        len(excluded-found)
    )


def d45d_adj(nodes,pairs):

    adj={n:set() for n in nodes}

    for a,b in pairs:
        adj[a].add(b)
        adj[b].add(a)

    return adj


def d45d_tri(adj,seed):

    return sum(
        len(adj[v]&adj[seed])
        for v in adj[seed]
    )//2


def d45d_components(adj):

    unseen=set(adj)
    sizes=[]

    while unseen:

        root=min(unseen)
        unseen.remove(root)

        stack=[root]
        size=0

        while stack:

            v=stack.pop()
            size+=1

            for u in sorted(adj[v]&unseen):

                unseen.remove(u)
                stack.append(u)

        sizes.append(size)

    return sorted(sizes,reverse=True)


def d45d_labels(adj,reverse=False):

    label={v:v for v in adj}

    for step in range(25):

        changed=False

        for v in sorted(adj,reverse=reverse):

            votes=Counter(
                label[w] for w in adj[v]
            )

            if not votes:
                continue

            best=max(votes.values())

            if votes.get(label[v],0)==best:
                continue

            label[v]=min(
                k for k,n in votes.items()
                if n==best
            )

            changed=True

        if not changed:
            break

    groups=defaultdict(list)

    for v,l in sorted(label.items()):
        groups[l].append(v)

    return (
        sorted(
            groups.values(),
            key=lambda g:(-len(g),g)
        ),
        not changed,
        step+1
    )


def d45d_partition(adj):

    a,ca,ia=d45d_labels(adj)

    b,cb,ib=d45d_labels(adj,True)

    x={
        n:i
        for i,g in enumerate(a)
        for n in g
    }

    y={
        n:i
        for i,g in enumerate(b)
        for n in g
    }

    nodes=sorted(adj)

    both=union=0

    for i,u in enumerate(nodes):

        for v in nodes[i+1:]:

            p=x[u]==x[v]
            q=y[u]==y[v]

            both+=p and q
            union+=p or q

    return dict(

        groups=a,

        alternative_groups=b,

        converged=[ca,cb],

        iterations=[ia,ib],

        coassigned_both=both,

        coassigned_either=union,

        jaccard=str(
            Fraction(both,union)
        ) if union else None
    )


def d45d_swaps(nodes,pairs,rng,attempts):

    edges=sorted(pairs)
    current=set(edges)
    accepted=0

    for _ in range(
        attempts if len(edges)>=2 else 0
    ):

        i,j=rng.sample(
            range(len(edges)),2
        )

        a,b=edges[i]
        c,d=edges[j]

        if len({a,b,c,d})!=4:
            continue

        if rng.randrange(2):
            c,d=d,c

        x=tuple(sorted((a,c)))
        y=tuple(sorted((b,d)))

        if x in current or y in current:
            continue

        current.remove(edges[i])
        current.remove(edges[j])

        current.update((x,y))

        edges[i]=x
        edges[j]=y

        accepted+=1

    return current,accepted


def d45d_null(nodes,pairs,seed,material):

    adj=d45d_adj(nodes,pairs)

    observed=d45d_tri(adj,seed)

    if len(pairs)<2 or len(adj[seed])<2:

        return dict(
            status='insufficient_edges_or_seed_degree',
            observed=observed,
            samples=[],
            accepted_swaps=[]
        )

    rng=random.Random(
        int(
            hashlib.sha256(
                material.encode('utf-8')
            ).hexdigest(),
            16
        )
    )

    attempts=min(2500,6*len(pairs))

    values=[]
    moved=[]

    degrees={
        n:len(v)
        for n,v in adj.items()
    }

    for _ in range(D45D_SAMPLES):

        e,n=d45d_swaps(
            nodes,pairs,rng,attempts
        )

        a=d45d_adj(nodes,e)

        assert {
            k:len(v)
            for k,v in a.items()
        }==degrees

        values.append(
            d45d_tri(a,seed)
        )

        moved.append(n)

    return dict(

        status='descriptive_only'
            if any(moved)
            else 'no_accepted_swaps',

        observed=observed,

        samples=values,

        accepted_swaps=moved,

        attempts_per_sample=attempts,

        at_least_observed=sum(
            v>=observed for v in values
        ),

        mean=str(
            Fraction(sum(values),len(values))
        ),

        distinct_values=len(set(values)),

        mixing_verified=False
    )


def d45d_sensitivity(nodes,edges,seed):

    def source(r):

        url=r.get('url') or ''
        locator=r.get('locator') or ''

        if not url.startswith(
            ('https://','http://')
        ):
            return None

        return e42_reference(
            url,locator
        )[0]

    counts=Counter(
        source(r)
        for rows in edges.values()
        for r in rows
    )

    counts.pop(None,None)

    out=[]

    for url,count in sorted(
        counts.items(),
        key=lambda x:(-x[1],x[0])
    )[:3]:

        keep={
            p
            for p,rows in edges.items()
            if any(
                source(r)!=url
                for r in rows
            )
        }

        a=d45d_adj(nodes,keep)

        out.append(dict(

            url=url,

            removed_claims=count,

            removed_edges=len(edges)-len(keep),

            seed_degree=len(a[seed]),

            seed_triangles=d45d_tri(a,seed),

            component_sizes=d45d_components(a)
        ))

    return out


def d45d_test():

    edges={
        ('a','b'):[],
        ('a','c'):[],
        ('b','c'):[],
        ('b','d'):[],
        ('c','d'):[],
        ('d','e'):[]
    }

    nodes,inside,boundary,omitted=d45d_scope(
        edges,'a',1
    )

    assert (
        nodes==['a','b','c']
        and len(inside)==3
        and boundary==2
        and omitted==0
    )

    nodes,inside,boundary,omitted=d45d_scope(
        edges,'a',2
    )

    assert (
        nodes==['a','b','c','d']
        and len(inside)==5
        and boundary==1
    )

    assert d45d_scope(
        edges,'a',2,2
    )[3]>0

    a=d45d_adj(nodes,inside)

    assert d45d_tri(a,'a')==1

    assert d45d_components(a)==[4]

    assert d45d_components(
        d45d_adj(['a','b'],[])
    )==[1,1]

    p=d45d_partition(a)

    assert sorted(
        n for g in p['groups'] for n in g
    )==nodes

    assert p==d45d_partition(
        d45d_adj(
            nodes,reversed(list(inside))
        )
    )

    null=d45d_null(
        nodes,inside,'a','test'
    )

    assert null==d45d_null(
        nodes,inside,'a','test'
    )

    assert (
        len(null['samples'])==32
        and all(
            v>=0 for v in null['samples']
        )
    )

    assert d45d_null(
        ['a'],{},'a','test'
    )['status']=='insufficient_edges_or_seed_degree'

    pairs={
        ('a','b'),
        ('c','d')
    }

    new,m=d45d_swaps(
        ['a','b','c','d'],
        pairs,
        random.Random(1),
        20
    )

    assert (
        m>0
        and len(new)==2
        and all(
            len(v)==1
            for v in d45d_adj(
                ['a','b','c','d'],new
            ).values()
        )
    )

    url_a='https://example.org/a.pdf'
    url_b='https://example.org/b.pdf'

    def r(url):
        return dict(url=url,locator='')

    rows={
        ('a','b'):[
            r(url_a+'#page=1'),
            r(url_b)
        ],
        ('b','c'):[
            r(url_a+'#page=2')
        ],
        ('a','c'):[
            r(url_b)
        ]
    }

    result=d45d_sensitivity(
        ['a','b','c'],rows,'a'
    )

    assert (
        result[0]['removed_claims']==2
        and result[0]['removed_edges']==1
        and result[0]['seed_triangles']==0
        and result[0]['seed_degree']==2
    )

    print('STATISTICAL DISCOVERY CORE: 13/13 PASS')


def d45d_query(c,e,t,decisions,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')
    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    radius=int(p.get('radius','2'))

    if radius not in (1,2):
        raise ValueError('Invalid radius')

    when=p.get('when','').strip()

    window=t36_bounds(when) if when else None

    if when and window is None:

        raise ValueError(
            'Use YYYY, YYYY-MM or YYYY-MM-DD'
        )

    review=p.get('review','')
    layer=p.get('layer','')

    if review not in ('','accepted'):
        raise ValueError('Unknown review filter')

    if layer and layer not in T36_LAYERS:
        raise ValueError('Unknown layer')

    offset=max(0,int(p.get('offset','0')))

    all_edges=d45_edges(
        c,decisions,
        d45_pages(e,t),
        window,layer,review
    )

    nodes,edges,boundary,omitted=d45d_scope(
        all_edges,eid,radius
    )

    adj=d45d_adj(nodes,edges)

    definition=dict(
        id=eid,
        radius=radius,
        when=when,
        review=review,
        layer=layer
    )

    input_digest=cube_digest(dict(

        definition=definition,

        nodes=nodes,

        edges=[
            [list(key),sorted(
                rows,key=lambda r:r['id']
            )]
            for key,rows in edges.items()
        ]
    ))

    partition=d45d_partition(adj)

    null=d45d_null(
        nodes,edges,eid,input_digest
    )

    sensitivity=d45d_sensitivity(
        nodes,edges,eid
    )

    neighbors=sorted(adj[eid])

    motifs=[]

    for i,a in enumerate(neighbors):

        for b in neighbors[i+1:]:

            if b in adj[a]:

                motifs.append((a,b))

    assert len(motifs)==null['observed']

    records=[]

    for a,b in motifs[offset:offset+25]:

        legs=[]

        for u,v in (
            (eid,a),
            (eid,b),
            (a,b)
        ):

            claims=sorted(

                edges[tuple(sorted((u,v)))],

                key=lambda r:(
                    not bool(r['pages']),
                    r['id']
                )
            )

            legs.append(dict(

                a=info(c,u),

                b=info(c,v),

                claim_count=len(claims),

                claim_ids=[
                    r['id']
                    for r in claims
                ],

                evidence=claims[:3]
            ))

        records.append(dict(

            a=info(c,a),

            b=info(c,b),

            legs=legs
        ))

    degree=len(adj[eid])

    n=len(nodes)

    metrics=dict(

        nodes=n,

        edges=len(edges),

        claims=sum(
            len(r) for r in edges.values()
        ),

        indexed_page_claims=sum(
            bool(r['pages'])
            for rows in edges.values()
            for r in rows
        ),

        boundary_edges=boundary,

        omitted_candidates=omitted,

        seed_degree=degree,

        seed_triangles=len(motifs),

        density=str(
            Fraction(
                2*len(edges),n*(n-1)
            )
        ) if n>1 else None,

        seed_clustering=str(
            Fraction(
                2*len(motifs),
                degree*(degree-1)
            )
        ) if degree>1 else None,

        component_sizes=d45d_components(adj),

        communities=len(
            partition['groups']
        )
    )

    fingerprint=cube_digest(dict(

        method='4.5D',

        input_digest=input_digest,

        metrics=metrics,

        partition=partition,

        null=null,

        sensitivity=sensitivity
    ))

    groups=[

        [
            info(c,e)
            for e in group
        ]

        for group in partition['groups']
    ]

    return dict(

        method='4.5D',

        seed=seed,

        definition=definition,

        metrics=metrics,

        partition=partition,

        groups=groups,

        null_model=null,

        source_sensitivity=sensitivity,

        triangles=records,

        triangle_total=len(motifs),

        offset=offset,

        fingerprint=fingerprint,

        input_digest=input_digest,

        synthetic_networks_are_historical=False,

        statistical_significance_certified=False,

        source_independence_verified=False,

        historical_communities_verified=False,

        simultaneous_triangles_verified=False,

        historical_verification=False,

        limits=dict(
            nodes=D45D_CAP,
            samples=D45D_SAMPLES,
            swaps_per_sample=2500,
            source_removals=3
        )
    )


def read(data,p):

    if p.get('mode')!='statistical_discovery':

        return _read45c_statistical(data,p)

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

        return d45d_query(
            c,e,t,
            ownership.latest(rc),
            p
        )

"""

JS=r'''

/* ATLAS 4.5D STATISTICAL DISCOVERY */

const AG45D=(()=>{

 const E=(tag,text=null,cls='')=>{
    const e=document.createElement(tag);
    if(text!==null)e.textContent=String(text);
    if(cls)e.className=cls;
    return e;
 };

 function B(text,fn,cls=''){
    const b=E('button',text,cls);
    b.type='button';
    b.onclick=()=>Promise.resolve().then(fn).catch(err);
    return b;
 }

 function select(items){
    const s=E('select');
    for(const [v,t] of items)
        s.append(new Option(t,v));
    return s;
 }

 function link(n){
    return B(
        n.label,
        ()=>AG30.open(n.id)
    );
 }

 function evidence(r){

    const box=E('article',null,'a45-evidence');

    box.dataset.claimId=r.id;

    box.append(
        E('strong',
            r.subject_label+' → '+r.object_label),
        E('p',
            r.predicate+' · '+r.decision),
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
                'Υποψήφια σελίδα '+p.page,
                ()=>AG44.open(p.sha256,p.page)
            )
        );
    }

    return box;
 }

 function section(title){

    const d=E('details',null,'a45d-section');

    d.append(E('summary',title));

    return d;
 }

 function mount(host,n){

    const box=E('details',null,'a45d');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45d-when';

    when.placeholder='Έτος, μήνας ή ημερομηνία';

    const radius=select([
        ['2','Δίκτυο δύο βημάτων'],
        ['1','Άμεσο περιβάλλον']
    ]);

    radius.className='a45d-radius';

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

    const output=E('div',null,'a45d-output');

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const token=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Στατιστική ανάλυση…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'statistical_discovery',
                    id:n.id,
                    when:when.value.trim(),
                    radius:radius.value,
                    layer:layer.value,
                    review:review.value,
                    offset
                })
            );

            if(token!==ticket||!box.isConnected)
                return;

            const m=d.metrics;

            output.replaceChildren(
                E('p',
                    'Μαθηματικά πρότυπα των διαθέσιμων '+
                    'καταχωρίσεων, όχι αποδείξεις συντονισμού, '+
                    'επιρροής ή ιστορικών κοινοτήτων.',
                    'a42-warning')
            );

            const metrics=E('div',null,'a45c-metrics');

            for(const [label,value] of [
                ['Οντότητες',m.nodes],
                ['Συνδέσεις',m.edges],
                ['Τρίγωνα της οντότητας',m.seed_triangles],
                ['Υποψήφιες κοινότητες',m.communities]
            ]){

                const card=E('article');

                card.append(
                    E('strong',value),
                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(
                metrics,

                E('p',
                    m.claims+' ισχυρισμοί · '+
                    m.indexed_page_claims+
                    ' με αναλυμένη σελίδα'),

                E('p',
                    m.boundary_edges+
                    ' συνδέσεις προς το εξωτερικό του δείγματος · '+
                    m.omitted_candidates+
                    ' υποψήφιοι εκτός ορίου')
            );

            const baseline=section(
                'Σύγκριση με συνθετικά δίκτυα'
            );

            const model=d.null_model;

            baseline.append(
                E('p',
                    'Παρατηρούμενα τρίγωνα: '+model.observed),

                E('p',
                    'Συνθετικά δείγματα: '+model.samples.length),

                E('p',
                    'Διατηρείται ο βαθμός κάθε κόμβου. '+
                    'Δεν διατηρούνται υποχρεωτικά οι '+
                    'συνιστώσες ή η ιστορική δομή.',

                    'a40-muted')
            );

            if(model.samples.length){

                const max=Math.max(
                    1,model.observed,...model.samples
                );

                const bars=E('div',null,'a45d-bars');

                for(const v of model.samples){

                    const bar=E('span');

                    bar.style.height=
                        Math.max(2,100*v/max)+'%';

                    bar.title='Συνθετικό δείγμα: '+v;

                    bars.append(bar);
                }

                baseline.append(
                    bars,

                    E('p',
                        'Ελάχιστο / μέγιστο: '+
                        Math.min(...model.samples)+' / '+
                        Math.max(...model.samples)),

                    E('p',
                        'Μέσος αριθμός: '+model.mean),

                    E('p',
                        model.at_least_observed+
                        ' από '+model.samples.length+
                        ' δείγματα είχαν τουλάχιστον '+
                        'τον παρατηρούμενο αριθμό τριγώνων.'),

                    E('p',
                        'Επιτυχείς ανταλλαγές ακμών: '+
                        model.accepted_swaps.reduce(
                            (a,b)=>a+b,0
                        ))
                );
            }

            baseline.append(
                E('p',
                    'Δεν αποτελεί έλεγχο στατιστικής σημαντικότητας. '+
                    'Η επαρκής ανάμειξη των συνθετικών δικτύων '+
                    'δεν έχει πιστοποιηθεί.',
                    'a42-warning')
            );

            output.append(baseline);

            const communities=section(
                'Υποψήφιες κοινότητες και σταθερότητα'
            );

            communities.append(
                E('p',
                    'Ομάδες με δύο σειρές ενημέρωσης: '+
                    d.partition.groups.length+' / '+
                    d.partition.alternative_groups.length),

                E('p',
                    'Συμφωνία κοινής ομαδοποίησης (Jaccard): '+
                    (d.partition.jaccard??'Μη ορισμένη')),

                E('p',
                    'Σύγκλιση: '+
                    d.partition.converged.map(
                        x=>x?'Ναι':'Όχι'
                    ).join(' / '))
            );

            for(const group of d.groups){

                const item=E('details',null,'a45d-community');

                item.append(
                    E('summary',
                        group.length+' οντότητες')
                );

                for(const entity of group)
                    item.append(link(entity));

                communities.append(item);
            }

            output.append(communities);

            const sensitivity=section(
                'Εξάρτηση από συγκεκριμένες πηγές'
            );

            sensitivity.append(
                E('p',
                    'Αφαιρούμε διαδοχικά τις τρεις πηγές '+
                    'με τους περισσότερους ισχυρισμούς '+
                    'στο εξεταζόμενο δίκτυο. Οι κόμβοι '+
                    'παραμένουν σταθεροί.',
                    'a40-muted')
            );

            for(const r of d.source_sensitivity){

                const card=E('article',null,'a45d-source');

                if(/^https?:\/\//i.test(r.url))
                    card.append(urlLink(r.url));

                card.append(
                    E('p',
                        r.removed_claims+
                        ' αφαιρούμενοι ισχυρισμοί · '+
                        r.removed_edges+
                        ' συνδέσεις χάνονται'),

                    E('p',
                        'Βαθμός οντότητας: '+
                        m.seed_degree+' → '+r.seed_degree),

                    E('p',
                        'Τρίγωνα: '+
                        m.seed_triangles+' → '+r.seed_triangles),

                    E('p',
                        'Συνιστώσες: '+
                        m.component_sizes.length+' → '+
                        r.component_sizes.length)
                );

                sensitivity.append(card);
            }

            output.append(sensitivity);

            const triangles=section(
                'Τριγωνικές δομές ('+d.triangle_total+')'
            );

            for(const r of d.triangles){

                const card=E('details',null,'a45d-triangle');

                card.append(
                    E('summary',
                        n.label+' — '+r.a.label+' — '+r.b.label),

                    link(r.a),
                    link(r.b)
                );

                for(const leg of r.legs){

                    const item=E('details');

                    item.append(
                        E('summary',
                            leg.a.label+' / '+leg.b.label+
                            ' · '+leg.claim_count+' ισχυρισμοί')
                    );

                    for(const claim of leg.evidence)
                        item.append(evidence(claim));

                    card.append(item);
                }

                triangles.append(card);
            }

            output.append(triangles);

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.triangle_total;

            output.append(
                prev,next,
                E('p',
                    'SHA-256 ανάλυσης: '+d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.nodes=String(m.nodes);

            box.dataset.triangles=String(
                m.seed_triangles
            );

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(token===ticket)
                output.replaceChildren(E('p',e.message));
        }
    }

    function invalidate(){

        ticket++;

        loaded=false;
        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(
            E('p','Εκτέλεσε νέα στατιστική ανάλυση.')
        );
    }

    for(const field of [
        when,radius,layer,review
    ]){

        field.addEventListener('input',invalidate);

        field.addEventListener('change',invalidate);
    }

    const controls=E('div',null,'aq33-controls');

    controls.append(
        when,radius,layer,review,

        B(
            'Στατιστική ανακάλυψη',
            ()=>{
                offset=0;
                return run();
            },
            'a45d-run a40-primary'
        )
    );

    box.append(
        E('summary',
            'Στατιστική δομή και κοινότητες'),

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

/* ATLAS 4.5D STATISTICAL DISCOVERY */

.a45d{
    margin:15px 0;
    padding:16px;
    background:#fffefa;
    color:#1d302d;
    border:1px solid #d6ded5;
    border-radius:9px;
    overflow-wrap:anywhere;
}

.a45d summary{
    cursor:pointer;
    font-weight:600;
}

.a45d-section{
    padding:13px;
    margin:12px 0;
    border:1px solid #d6ded5;
    border-radius:7px;
}

.a45d-community,.a45d-triangle,.a45d-source{
    margin:10px 0;
    padding:12px;
    border-left:3px solid #185a4c;
    background:#f4f4ee;
}

.a45d-community button{
    margin:4px;
}

.a45d-triangle details{
    padding:9px;
    margin:8px 0;
    border:1px solid #d6ded5;
}

.a45d-bars{
    display:flex;
    align-items:flex-end;
    height:120px;
    gap:3px;
    border-bottom:1px solid #52645d;
    margin:15px 0;
    padding:8px 0 0;
}

.a45d-bars span{
    flex:1;
    min-width:1px;
    background:#185a4c;
}

.a45d button:focus-visible{
    outline:2px solid #ab763b;
    outline-offset:3px;
}
'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas45c_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlas45c_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='4.5C'

    assert baseline['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas45c_permanent',path
    )

    q45c=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q45c)

    q45b,q45,modules,_=q45c.load_qa()

    print('PERMANENT 4.5C QA: VERIFIED')

    return q45c,q45b,q45,modules,baseline


def real_qa(k,data):

    p=dict(
        mode='statistical_discovery',
        id=NIBID,
        radius='2'
    )

    d=k.read(data,p)

    assert k.read(data,p)==d

    assert d['metrics']['seed_degree']==38

    assert d['metrics']['nodes']<=200

    assert d['metrics']['nodes']==sum(
        len(g)
        for g in d['partition']['groups']
    )

    assert len(
        d['null_model']['samples']
    )==32

    assert not d[
        'statistical_significance_certified'
    ]

    assert not d[
        'historical_communities_verified'
    ]

    assert not d[
        'synthetic_networks_are_historical'
    ]

    later=k.read(data,{
        **p,'offset':'25'
    })

    assert later['fingerprint']==d['fingerprint']

    r1=k.read(data,{
        **p,'radius':'1'
    })

    assert (
        r1['metrics']['nodes']==39
        and r1['metrics']['seed_degree']==38
    )

    y64=k.read(data,{
        **p,'when':'1964'
    })

    assert y64['metrics']['seed_degree']==11

    accepted=k.read(data,{
        **p,'review':'accepted'
    })

    assert accepted['metrics']['nodes']==1

    assert accepted['metrics']['edges']==0

    assert not accepted['null_model']['samples']

    peer=k.read(data,{
        **p,'id':PEER
    })

    assert peer['metrics']['nodes']>1

    with closing(
        sqlite3.connect(
            (data/k.DBNAME).resolve().as_uri()+'?mode=ro',
            uri=True
        )
    ) as c:

        for triangle in d['triangles']:

            assert len(triangle['legs'])==3

            for leg in triangle['legs']:

                assert leg['claim_count']==len(
                    leg['claim_ids']
                )

                for cid in leg['claim_ids']:

                    row=c.execute(
                        'SELECT subject,object FROM claim WHERE id=?',
                        (cid,)
                    ).fetchone()

                    assert row is not None

                    assert set(row)=={
                        leg['a']['id'],
                        leg['b']['id']
                    }

    for r in d['source_sensitivity']:

        assert r['seed_degree']<=d[
            'metrics'
        ]['seed_degree']

        assert r['seed_triangles']<=d[
            'metrics'
        ]['seed_triangles']

    print('REAL GRAPH AND MOTIF PROVENANCE: PASS')

    print('DEGREE-PRESERVING SYNTHETIC MODELS: PASS')

    print('REPRODUCIBILITY AND PAGINATION: PASS')

    print('SOURCE REMOVAL SENSITIVITY: PASS')

    print('ACCEPTED ONLY EMPTY MODEL: PASS')

    for label,result in (
        ('NIBID RADIUS 2',d),
        ('NIBID RADIUS 1',r1),
        ('NIBID 1964',y64),
        ('SECOND ENTITY',peer)
    ):

        print(
            'REAL STATISTICAL DISCOVERY '+label+':',
            json.dumps({
                'metrics':result['metrics'],
                'null_model':result['null_model'],
                'community_stability':result[
                    'partition'
                ]['jaccard'],
                'source_sensitivity':result[
                    'source_sensitivity'
                ],
                'fingerprint':result['fingerprint']
            },ensure_ascii=False)
        )

    return d,r1,y64,peer


def prepare_browser(chain):

    q45c,q45b,q45,modules,baseline=chain

    q44b,q44,q43,q42,q,m=modules

    q45c.prepare_browser(
        q45b,q45,modules
    )

    previous=q.qa_namespace['run_browser']

    def run45d(c):

        previous(c)

        print('=== ATLAS 4.5D BROWSER QA ===')

        c.ev(
            "(async()=>{await AG30.open("+
            json.dumps(NIBID)+
            ");return true})()"
        )

        q.wait(
            c,
            "document.querySelector('.a45d')"
            "?.dataset.entityId==="+
            json.dumps(NIBID),
            'STATISTICAL EXACT PROFILE'
        )

        q.click(c,'.a45d > summary')

        d=q.get({
            'mode':'statistical_discovery',
            'id':NIBID,
            'radius':'2'
        })

        q.wait(
            c,
            "document.querySelector('.a45d')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.a45d')"
            ".dataset.fingerprint==="+
            json.dumps(d['fingerprint']),
            'REAL STATISTICAL RESULTS'
        )

        assert c.ev(
            "Number(document.querySelector("
            "'.a45d').dataset.nodes)"
        )==d['metrics']['nodes']

        assert c.ev(
            "document.querySelectorAll("
            "'.a45d-bars span').length"
        )==len(d['null_model']['samples'])

        assert c.ev(
            "document.querySelectorAll("
            "'.a45d-community').length"
        )==len(d['groups'])

        assert c.ev(
            "document.querySelectorAll("
            "'.a45d-source').length"
        )==len(d['source_sensitivity'])

        assert c.ev(
            "document.querySelectorAll("
            "'.a45d-triangle').length"
        )==len(d['triangles'])

        if d['triangles']:

            assert c.ev(
                "document.querySelector("
                "'.a45d-triangle .a45-evidence')"
                ".dataset.claimId"
            )==d['triangles'][0][
                'legs'
            ][0]['evidence'][0]['id']

        print('REAL COMMUNITY AND SOURCE DISPLAY: PASS')

        c.ev("""
            (()=>{
                const e=document.querySelector(
                    '.a45d-radius'
                );
                e.value='1';
                e.dispatchEvent(new Event('input'));
                return true;
            })()
        """)

        assert c.ev(
            "document.querySelector('.a45d')"
            ".dataset.ready"
        )=='false'

        q.click(c,'.a45d-run')

        result=q.get({
            'mode':'statistical_discovery',
            'id':NIBID,
            'radius':'1'
        })

        q.wait(
            c,
            "document.querySelector('.a45d')"
            "?.dataset.fingerprint==="+
            json.dumps(result['fingerprint']),
            'STATISTICAL SCOPE RECOMPUTATION'
        )

        assert c.ev(
            "Number(document.querySelector("
            "'.a45d').dataset.nodes)"
        )==39

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('ATLAS 4.5D BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run45d


def verify_only():

    import atlas_knowledge as k

    chain=load_qa()

    q45c,q45b,q45,modules,baseline=chain

    q44b,q44,q43,q42,q,m=modules

    manifest=json.loads(
        (ROOT/'qa'/'atlas45d_manifest.json')
        .read_text(encoding='utf-8')
    )

    for name,digest in manifest[
        'source_hashes'
    ].items():

        assert sha(
            (ROOT/name).read_bytes()
        )==digest

    for name,digest in manifest[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest

    k.d45d_test()

    d,r1,y64,peer=real_qa(
        k,ROOT/'data'
    )

    assert q.get({
        'mode':'statistical_discovery',
        'id':NIBID,
        'radius':'2'
    })==d

    prepare_browser(chain)

    q.browser_qa()

    print('STANDALONE ATLAS 4.5D QA: PASS')


def main():

    print('=== ATLAS 4.5D STATISTICAL DISCOVERY ===')

    chain=load_qa()

    q45c,q45b,q45,modules,baseline=chain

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

        ontology=dict(
            mode='ontology_projection',
            id=NIBID
        ),

        evidence_stats=dict(
            mode='evidence_stats'
        ),

        evidence_index=dict(
            mode='evidence_index',
            id=NIBID
        ),

        evidence_text_stats=dict(
            mode='evidence_text_stats'
        ),

        evidence_search=dict(
            mode='evidence_text_search',
            q='RESTRICTED'
        ),

        discovery=dict(
            mode='discovery',
            id=NIBID
        ),

        discovery_compare=dict(
            mode='discovery',
            id=NIBID,a='1964',b='1974'
        ),

        temporal_discovery=dict(
            mode='temporal_discovery',
            id=NIBID
        ),

        temporal_1964=dict(
            mode='temporal_discovery',
            id=NIBID,when='1964'
        ),

        temporal_1974=dict(
            mode='temporal_discovery',
            id=NIBID,when='1974'
        ),

        economic_discovery=dict(
            mode='economic_discovery',
            id=NIBID
        ),

        economic_1964=dict(
            mode='economic_discovery',
            id=NIBID,when='1964'
        ),

        economic_peer=dict(
            mode='economic_discovery',
            id=PEER
        )
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['economic_discovery']==baseline[
        'real_economic_discovery'
    ]

    assert before['economic_1964']==baseline[
        'real_economic_1964'
    ]

    assert before['economic_peer']==baseline[
        'real_peer_portfolio'
    ]

    assert before['economic_discovery'][
        'totals'
    ]['recurring']==15

    print('CERTIFIED 4.5C BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas45d_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(
        compile(
            knowledge,
            'atlas45d_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.d45d_test()

    d,r1,y64,peer=real_qa(k,data)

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
        'AG45C.mount(panel,n);',
        'AG45C.mount(panel,n);\n'
        '    AG45D.mount(panel,n);'
    )

    html=q43.once(
        originals['web/index.html'].decode('utf-8-sig'),
        'Research workstation / Economic Discovery 4.5C',
        'Research workstation / Statistical Discovery 4.5D'
    )

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={
        'atlas_knowledge.py':knowledge.encode('utf-8'),
        'web/app.js':js.encode('utf-8'),
        'web/index.html':html.encode('utf-8'),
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

    print('VERIFIED SOURCE BACKUP:',backup)

    candidate=backup/'candidate45d.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlas45d_standalone.py'

    manifest_path=ROOT/'qa'/'atlas45d_manifest.json'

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

            print('WRITE PASS:',name,len(blob),sha(blob))

        process=q.start_server(
            server['ExecutablePath']
        )

        q.ready(process)

        for name,route in routes.items():

            assert q.fetch(route)==new[name]

        for p,result in (

            (dict(
                mode='statistical_discovery',
                id=NIBID,radius='2'
            ),d),

            (dict(
                mode='statistical_discovery',
                id=NIBID,radius='1'
            ),r1),

            (dict(
                mode='statistical_discovery',
                id=NIBID,radius='2',when='1964'
            ),y64),

            (dict(
                mode='statistical_discovery',
                id=PEER,radius='2'
            ),peer)
        ):

            assert q.get(p)==result

        print('LIVE/OFFLINE STATISTICAL DISCOVERY: PASS')

        regression()

        prepare_browser(chain)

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

            version='4.5D',

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline[
                'database_hashes'
            ],

            statistical_radius2=d,

            statistical_radius1=r1,

            statistical_1964=y64,

            statistical_peer=peer,

            historical_verification=False,

            synthetic_networks_are_historical=False,

            statistical_significance_certified=False,

            historical_communities_verified=False,

            certified_spatial_anchors=0,

            ux_contract='ATLAS_UI_UX_UNIFIED_DESIGN_TB150',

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

        print('PERMANENT 4.5D QA:',permanent)

        print('PERMANENT STATISTICAL MANIFEST: PASS')

    except BaseException:

        protected()

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(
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
                tests['economic_discovery']
            )==before['economic_discovery']

            assert q.get(
                tests['integrated']
            )==before['integrated']

            print('CERTIFIED ATLAS 4.5C RESTORED: PASS')

        raise

    print('ATLAS 4.5D: CERTIFIED')

    print('REAL STATISTICAL METRICS:',json.dumps(d['metrics']))

    print('TRIANGULAR MOTIF DISCOVERY: ENABLED')

    print('DEGREE-PRESERVING RANDOMIZATION: ENABLED')

    print('SYNTHETIC BASELINE: 32 SAMPLES WHEN ELIGIBLE')

    print('COMMUNITY STABILITY: ENABLED')

    print('SOURCE REMOVAL SENSITIVITY: ENABLED')

    print('EXACT CLAIM PROVENANCE: ENABLED')

    print('STATISTICAL SIGNIFICANCE CERTIFICATION: DISABLED')

    print('SYNTHETIC GRAPH DATABASE WRITES: 0')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('PROTECTED DATABASE WRITES: 0')

    print('TB150 UX CONTRACT: PRESERVED')

    print('FULL TB150 UX IMPLEMENTATION: PENDING')

    print('PERMANENT INDEPENDENT QA: ENABLED')

    print('DOWNLOADS: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()