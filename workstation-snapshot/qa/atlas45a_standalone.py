from pathlib import Path
from datetime import datetime
from contextlib import closing
import os,sys,re,json,sqlite3,hashlib
import subprocess,shutil,importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"64d4a58ab6448de677acd014874c2e210c571bb244530776982ef3b6624f26dc",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"759b697cfdde338f099f5acc122b3a11f6e0d5b263797e9ef87e2b68316fc45b",
    "web/index.html":"73edd717b2715ff4813c65d066eb242c774fb8c3bfccbe3e5bb0be5f880be50d",
    "web/style.css":"7cc11a550f1c8502b610cf68af82d2b9d69a92b8965338f43de9c51a10badd73"
}

NIBID=(
    "src:18c309cb39f8d52776aa061b7fea6cd2f"
    "610d63b93b784b0a25e7903a928022d"
)

EXTENSION=r"""

# ATLAS 4.5A STRUCTURAL DISCOVERY ENGINE

from collections import defaultdict, Counter
from contextlib import closing
from pathlib import Path
import sqlite3,json

_read44b_discovery=read

D45_BRIDGES=80
D45_PEERS=200

def d45_scan(edges,seed,minimum=1):

    adj=defaultdict(dict)

    for (a,b),rows in sorted(edges.items()):

        adj[a][b]=rows
        adj[b][a]=rows

    direct=adj[seed]

    bridges=sorted(
        direct,
        key=lambda x:(len(adj[x]),x)
    )

    selected=bridges[:D45_BRIDGES]

    found=defaultdict(list)
    truncated=[]

    for middle in selected:

        targets=sorted(
            x for x in adj[middle]
            if x!=seed and x not in direct
        )

        if len(targets)>D45_PEERS:
            truncated.append(middle)

        for target in targets[:D45_PEERS]:
            found[target].append(middle)

    def evidence(rows):

        return sorted(
            rows,
            key=lambda x:(
                not bool(x['pages']),
                x['id']
            )
        )

    candidates=[]

    for target,mids in sorted(
        found.items(),
        key=lambda x:(-len(x[1]),x[0])
    ):

        if len(mids)<minimum:
            continue

        paths=[]

        for m in sorted(mids):

            a=evidence(direct[m])
            b=evidence(adj[m][target])

            paths.append(dict(
                middle=m,
                left_count=len(a),
                right_count=len(b),
                left=a[:2],
                right=b[:2],
                left_ids=[x['id'] for x in a],
                right_ids=[x['id'] for x in b]
            ))

        candidates.append(dict(
            target=target,
            shared=len(mids),
            paths=paths
        ))

    multiplex=[]

    for peer,rows in sorted(direct.items()):

        groups=defaultdict(list)

        for r in rows:
            groups[r['layer']].append(r)

        if len(groups)>1:

            multiplex.append(dict(
                peer=peer,
                layers=sorted(groups),
                evidence=[
                    evidence(groups[g])[0]
                    for g in sorted(groups)
                ]
            ))

    multiplex.sort(
        key=lambda x:(
            -len(x['layers']),
            x['peer']
        )
    )

    return dict(
        direct=sorted(direct),
        candidates=candidates,
        multiplex=multiplex,
        bridge_total=len(bridges),
        bridge_examined=len(selected),
        truncated_bridges=truncated,
        truncated=(
            len(bridges)>len(selected)
            or bool(truncated)
        )
    )


def d45_test():

    def r(i,layer='ownership',pages=None):

        return dict(
            id=i,
            layer=layer,
            pages=pages or []
        )

    e={
        ('a','b'):[r('1'),r('2','finance')],
        ('a','c'):[r('3')],
        ('b','d'):[r('4')],
        ('c','d'):[r('5')],
        ('a','e'):[r('6')],
        ('b','e'):[r('7')]
    }

    d=d45_scan(e,'a',2)

    assert d['direct']==['b','c','e']

    assert (
        len(d['candidates'])==1
        and d['candidates'][0]['target']=='d'
    )

    assert d['candidates'][0]['shared']==2

    assert d['multiplex'][0]['layers']==[
        'finance','ownership'
    ]

    assert (
        d['candidates'][0]['paths'][0]['left_count']==2
    )

    assert d45_scan(
        dict(reversed(list(e.items()))),
        'a',2
    )==d

    assert d45_scan(
        e,'a',3
    )['candidates']==[]

    assert not d45_scan(
        e,'missing'
    )['direct']

    big={
        ('a',f'b{i:03}'):[r(str(i))]
        for i in range(81)
    }

    assert d45_scan(big,'a')['truncated']

    big={
        ('a','b'):[r('a')],
        **{
            ('b',f'x{i:03}'):[r(str(i))]
            for i in range(201)
        }
    }

    assert d45_scan(
        big,'a'
    )['truncated_bridges']==['b']

    assert len(
        d45_scan(big,'a')['candidates']
    )==200

    print('DISCOVERY CORE: 11/11 PASS')


def d45_pages(e,t):

    pages=dict(
        t.execute(
            'SELECT sha256,pages FROM pdf'
        )
    )

    result=defaultdict(list)

    for cid,sha,page in e.execute('''
        SELECT a.claim_id,v.sha256,a.physical_page
        FROM anchor a
        JOIN version v ON v.document_id=a.document_id
        WHERE a.state='pdf_page_candidate'
        ORDER BY a.claim_id,v.sha256
    '''):

        if page is not None and 1<=page<=pages.get(sha,0):

            result[cid].append(dict(
                sha256=sha,
                page=page,
                certified=False
            ))

    return result


def d45_edges(c,decisions,pages,window,layer,review):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    edges=defaultdict(list)

    sql=DOSSIER_SQL.replace(
        'WHERE c.subject=? OR c.object=?',
        'WHERE c.id IN (SELECT claim_id FROM relation)'
    )

    assert sql!=DOSSIER_SQL

    for r in c.execute(sql):

        raw=json.loads(r['raw'])

        decision=decisions.get(
            r['id'],'unreviewed'
        )

        if (
            r['polarity']!=1
            or not r['object']
            or r['subject']==r['object']
            or raw.get('graph_eligible') is False
            or decision in ('rejected','contested')
            or (
                review=='accepted'
                and decision!='accepted'
            )
        ):
            continue

        category=dossier_category(
            r,ownership,raw
        )

        if category not in T36_LAYERS:
            category='other'

        if layer and category!=layer:
            continue

        period=t36_period(
            raw,t36_role(r,raw)
        )

        temporal=t36_match(period,window)

        if not temporal:
            continue

        item=dict(
            id=r['id'],
            pk=r['pk'],
            subject=r['subject'],
            object=r['object'],
            subject_label=r['subject_label'],
            object_label=r['object_label'],
            predicate=r['predicate'],
            layer=category,
            decision=decision,
            period=period,
            temporal_kind=temporal,
            url=r['url'],
            locator=r['locator'],
            collection=r['collection'],
            dataset=r['dataset'],
            pages=pages.get(r['id'],[]),
            reported_status=(
                raw.get('evidence_status')
                or raw.get('status')
                or ''
            )
        )

        key=tuple(sorted((
            r['subject'],r['object']
        )))

        edges[key].append(item)

    return edges


def d45_snapshot(c,edges,eid,minimum,offset):

    raw=d45_scan(edges,eid,minimum)

    direct_claims=[
        r
        for pair,rows in edges.items()
        if eid in pair
        for r in rows
    ]

    coverage=dict(
        claims=len(direct_claims),
        with_indexed_page=sum(
            bool(r['pages'])
            for r in direct_claims
        ),
        unreviewed=sum(
            r['decision']=='unreviewed'
            for r in direct_claims
        ),
        temporal=dict(Counter(
            r['temporal_kind']
            for r in direct_claims
        ))
    )

    candidates=[]

    for row in raw['candidates'][offset:offset+25]:

        paths=[]

        for path in row['paths'][:8]:

            item=dict(path)

            item['middle']=info(
                c,path['middle']
            )

            paths.append(item)

        candidates.append(dict(
            target=info(c,row['target']),
            shared=row['shared'],
            paths=paths
        ))

    multiplex=[]

    for row in raw['multiplex'][:25]:

        multiplex.append(dict(
            peer=info(c,row['peer']),
            layers=row['layers'],
            evidence=row['evidence']
        ))

    result=dict(
        direct_total=len(raw['direct']),
        candidate_total=len(raw['candidates']),
        multiplex_total=len(raw['multiplex']),
        bridge_total=raw['bridge_total'],
        bridge_examined=raw['bridge_examined'],
        truncated=raw['truncated'],
        truncated_bridges=len(
            raw['truncated_bridges']
        ),
        scope_edges=len(edges),
        coverage=coverage,
        candidates=candidates,
        multiplex=multiplex,
        fingerprint=cube_digest(raw)
    )

    return result,raw


def d45_compare(a,b):

    a=set(a)
    b=set(b)

    return dict(
        common=len(a&b),
        only_a=len(a-b),
        only_b=len(b-a),
        union=len(a|b)
    )


def d45_query(c,e,t,decisions,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    a=p.get('a','').strip()
    b=p.get('b','').strip()
    layer=p.get('layer','')
    review=p.get('review','')
    minimum=int(p.get('minimum','1'))

    offset=max(
        0,int(p.get('offset','0'))
    )

    if b and not a:
        raise ValueError('Period A is required')

    if layer and layer not in T36_LAYERS:
        raise ValueError('Unknown layer')

    if review not in ('','accepted'):
        raise ValueError('Unknown review filter')

    if minimum not in (1,2,3):
        raise ValueError('Invalid bridge minimum')

    wa=t36_bounds(a) if a else None
    wb=t36_bounds(b) if b else None

    if (a and wa is None) or (b and wb is None):

        raise ValueError(
            'Use YYYY, YYYY-MM or YYYY-MM-DD'
        )

    pages=d45_pages(e,t)

    sa,ra=d45_snapshot(
        c,
        d45_edges(
            c,decisions,pages,wa,layer,review
        ),
        eid,minimum,offset
    )

    sb=None
    comparison=None

    if b:

        sb,rb=d45_snapshot(
            c,
            d45_edges(
                c,decisions,pages,wb,layer,review
            ),
            eid,minimum,offset
        )

        comparison=dict(
            direct=d45_compare(
                ra['direct'],rb['direct']
            ),
            candidates=d45_compare(
                [
                    x['target']
                    for x in ra['candidates']
                ],
                [
                    x['target']
                    for x in rb['candidates']
                ]
            ),
            bounded=(
                ra['truncated']
                or rb['truncated']
            )
        )

    definition=dict(
        id=eid,
        a=a,
        b=b,
        layer=layer,
        review=review,
        minimum=minimum
    )

    fingerprint=cube_digest(dict(
        method='4.5A',
        definition=definition,
        a=sa['fingerprint'],
        b=sb['fingerprint'] if sb else None,
        comparison=comparison
    ))

    return dict(
        method='4.5A',
        seed=seed,
        definition=definition,
        a=sa,
        b=sb,
        comparison=comparison,
        offset=offset,
        fingerprint=fingerprint,
        limits=dict(
            bridges=D45_BRIDGES,
            targets_per_bridge=D45_PEERS,
            paths_displayed_per_candidate=8,
            claims_displayed_per_leg=2
        ),
        inferred_relationships=False,
        historical_verification=False,
        simultaneous_paths_verified=False,
        source_independence_verified=False,
        identity_merges=False
    )


def read(data,p):

    if p.get('mode')!='discovery':

        return _read44b_discovery(data,p)

    import atlas_ownership as ownership

    data=Path(data)

    with closing(
        ownership.readonly(data/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                data/'atlas_review_304.sqlite'
            )
        ) as rc:

            with closing(
                ownership.readonly(data/E42_DB)
            ) as e:

                with closing(
                    ownership.readonly(data/E44_DB)
                ) as t:

                    return d45_query(
                        c,e,t,
                        ownership.latest(rc),
                        p
                    )

"""

JS=r'''

/* ATLAS 4.5A DISCOVERY */

const AG45=(()=>{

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
        n.label+' · '+n.kind,
        ()=>AG30.open(n.id)
    );
 }

 function mount(host,n){

    const box=E('details',null,'a45');

    box.dataset.entityId=n.id;

    const a=E('input'),b=E('input');

    a.placeholder='Περίοδος Α (π.χ. 1964)';
    b.placeholder='Περίοδος Β (προαιρετική)';

    a.className='a45-a';
    b.className='a45-b';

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

    const minimum=select([
        ['1','≥1 ενδιάμεσος'],
        ['2','≥2 ενδιάμεσοι'],
        ['3','≥3 ενδιάμεσοι']
    ]);

    const output=E('div',null,'a45-output');

    let ticket=0,loaded=false,offset=0;

    function evidence(r){

        const card=E('div',null,'a45-evidence');

        card.dataset.claimId=r.id;

        card.append(
            E('strong',
                r.subject_label+' → '+r.object_label),

            E('p',
                r.predicate+' · '+r.layer+' · '+r.decision),

            E('small',
                r.locator||'Χωρίς εντοπιστή')
        );

        if(r.pk!=null)
            card.append(
                B('Αρχική εγγραφή',()=>detail(r.pk))
            );

        if(/^https?:\/\//i.test(r.url||''))
            card.append(urlLink(r.url));

        for(const p of r.pages){

            card.append(
                B(
                    'Υποψήφια σελίδα '+p.page,

                    ()=>AG44.open(p.sha256,p.page),

                    'a45-page'
                )
            );
        }

        return card;
    }

    function render(s,title){

        const block=E('section',null,'a45-period');

        block.append(

            E('h4',title),

            E('p',
                `${s.direct_total} άμεσοι γείτονες · `+
                `${s.candidate_total} υποψήφιοι δύο βημάτων · `+
                `${s.multiplex_total} πολυεπίπεδες συνδέσεις`),

            E('p',
                `${s.bridge_examined}/${s.bridge_total} `+
                'ενδιάμεσοι εξετάστηκαν. '+
                (
                    s.truncated
                    ?'Η εξερεύνηση είναι περιορισμένη.'
                    :'Δεν ενεργοποιήθηκε το όριο ενδιάμεσων.'
                ),

                'a40-muted'),

            E('p',
                s.coverage.with_indexed_page+
                '/'+s.coverage.claims+
                ' άμεσοι ισχυρισμοί με αναλυμένη σελίδα.')
        );

        for(const x of s.candidates){

            const card=E(
                'details',null,'a45-candidate'
            );

            card.append(

                E('summary',
                    x.target.label+' · '+x.shared+' ενδιάμεσοι'),

                link(x.target),

                E('p',
                    'Καταχωρισμένες διαδρομές, όχι άμεση '+
                    'σχέση ή απόδειξη επιρροής.')
            );

            for(const p of x.paths){

                const path=E(
                    'details',null,'a45-path'
                );

                path.append(

                    E('summary',
                        p.middle.label+' · '+
                        p.left_count+' / '+p.right_count+
                        ' ισχυρισμοί'),

                    link(p.middle),

                    E('h4','Πρώτο σκέλος')
                );

                for(const r of p.left)
                    path.append(evidence(r));

                path.append(E('h4','Δεύτερο σκέλος'));

                for(const r of p.right)
                    path.append(evidence(r));

                card.append(path);
            }

            if(x.shared>x.paths.length)

                card.append(E(
                    'p',
                    'Εμφανίζονται οι πρώτες '+
                    x.paths.length+' διαδρομές.'
                ));

            block.append(card);
        }

        const m=E('details');

        m.append(E(
            'summary',
            'Πολυεπίπεδες άμεσες συνδέσεις ('+
            s.multiplex_total+')'
        ));

        for(const x of s.multiplex){

            const card=E('details');

            card.append(
                E('summary',
                    x.peer.label+' · '+x.layers.join(', ')),

                link(x.peer)
            );

            for(const r of x.evidence)
                card.append(evidence(r));

            m.append(card);
        }

        block.append(m);

        return block;
    }

    async function run(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(E('p','Ανάλυση…'));

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'discovery',
                    id:n.id,
                    a:a.value.trim(),
                    b:b.value.trim(),
                    layer:layer.value,
                    review:review.value,
                    minimum:minimum.value,
                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',
                    'Οι διαδρομές χρησιμοποιούν καταχωρισμένους '+
                    'ισχυρισμούς, όχι αποδεδειγμένη ταυτότητα, '+
                    'χρονική συνύπαρξη ή αιτιότητα.',

                    'a42-warning'),

                render(
                    d.a,
                    d.definition.a||'Όλο το διαθέσιμο χρονικό εύρος'
                )
            );

            if(d.b){

                output.append(

                    render(d.b,d.definition.b),

                    E('p',
                        'Σύγκριση άμεσων γειτόνων: '+
                        JSON.stringify(d.comparison.direct)),

                    E('p',
                        'Σύγκριση υποψηφίων στο εξετασμένο εύρος: '+
                        JSON.stringify(d.comparison.candidates))
                );
            }

            output.append(E(
                'small',
                'SHA-256 ανάλυσης: '+d.fingerprint
            ));

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=Math.max(
                d.a.candidate_total,
                d.b?.candidate_total||0
            );

            output.append(prev,next);

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.total=String(d.a.candidate_total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(t===ticket)
                output.replaceChildren(E('p',e.message));
        }
    }

    function invalidate(){

        ++ticket;
        loaded=false;
        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(E(
            'p',
            'Οι παράμετροι άλλαξαν. Εκτέλεσε νέα ανάλυση.'
        ));
    }

    for(const field of [a,b,layer,review,minimum])
        field.addEventListener('input',invalidate);

    const controls=E('div',null,'aq33-controls');

    controls.append(

        a,b,layer,review,minimum,

        B(
            'Ανακάλυψη υποψηφίων',

            ()=>{
                offset=0;
                return run();
            },

            'a45-run a40-primary'
        )
    );

    box.append(

        E('summary','Ανακάλυψη ιστορικών προτύπων'),

        E('p',
            'Ενδιάμεσοι, πολλαπλά επίπεδα και μεταβολές ανά περίοδο. '+
            'Δεν αποθηκεύονται ως νέα γεγονότα.',

            'a40-muted'),

        controls,output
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

/* ATLAS 4.5A DISCOVERY */

.a45{
    margin:15px 0;
    padding:15px;
    background:#f8fafb;
    border:1px solid #dce5eb;
    border-radius:10px;
    overflow-wrap:anywhere;
}

.a45 summary{
    cursor:pointer;
    font-weight:600;
}

.a45-period{
    margin:15px 0;
}

.a45-candidate{
    padding:13px;
    background:#fff;
    border:1px solid #dce5eb;
    border-radius:8px;
    margin:9px 0;
}

.a45-path{
    background:#f4f8fa;
    border-left:3px solid #7396a5;
    padding:12px;
    margin:10px 0;
}

.a45-evidence{
    border:1px solid #dce5eb;
    background:#fff;
    border-radius:6px;
    padding:11px;
    margin:8px 0;
}

.a45-evidence small{
    display:block;
    margin:7px 0;
}

.a45-evidence button{
    margin:4px;
}

.a45-output>small{
    display:block;
    margin:12px 0;
}
'''

def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas44b_standalone.py'

    manifest=json.loads(
        (ROOT/'qa'/'atlas44b_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert manifest['version']=='4.4B'
    assert manifest['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas44b_permanent_qa',path
    )

    q44b=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q44b)

    q44,q43,q42,q,_=q44b.load_qa()

    print('PERMANENT 4.4B QA: VERIFIED')

    return q44b,q44,q43,q42,q,manifest


def prepare_browser(modules):

    q44b,q44,q43,q42,q,m=modules

    q44b.prepare_browser(
        q44,q43,q42,q,
        m['stats'],m['promoted']
    )

    previous=q.qa_namespace['run_browser']

    def run45(c):

        previous(c)

        print('=== ATLAS 4.5A DISCOVERY BROWSER QA ===')

        c.ev(
            "(async()=>{await AG30.open("+
            json.dumps(NIBID)+");return true})()"
        )

        q.wait(
            c,
            "document.querySelector('.a45')"
            "?.dataset.entityId==="+json.dumps(NIBID),
            'EXACT DISCOVERY PROFILE'
        )

        q.click(c,'.a45 > summary')

        d=q.get({
            'mode':'discovery',
            'id':NIBID
        })

        q.wait(
            c,
            "document.querySelector('.a45')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.a45')"
            ".dataset.fingerprint==="+
            json.dumps(d['fingerprint']),
            'REAL DISCOVERY RESULTS'
        )

        assert d['a']['candidate_total']>0

        assert c.ev(
            "Number(document.querySelector("
            "'.a45').dataset.total)"
        )==d['a']['candidate_total']

        assert c.ev(
            "document.querySelectorAll("
            "'.a45-candidate').length"
        )==len(d['a']['candidates'])

        q.click(
            c,'.a45-candidate > summary'
        )

        q.click(
            c,'.a45-candidate .a45-path > summary'
        )

        assert c.ev(
            "document.querySelector("
            "'.a45-evidence').dataset.claimId"
        )==d['a']['candidates'][0]['paths'][0]['left'][0]['id']

        print('EXACT DISCOVERY PATH EVIDENCE: PASS')

        c.ev(
            "(()=>{const a=document.querySelector('.a45-a');"
            "const b=document.querySelector('.a45-b');"
            "a.value='1964';b.value='1974';"
            "a.dispatchEvent(new Event('input'));"
            "b.dispatchEvent(new Event('input'));"
            "return true})()"
        )

        assert c.ev(
            "document.querySelector('.a45').dataset.ready"
        )=='false'

        print('DISCOVERY STALE RESULT INVALIDATION: PASS')

        q.click(c,'.a45-run')

        d=q.get({
            'mode':'discovery',
            'id':NIBID,
            'a':'1964',
            'b':'1974'
        })

        q.wait(
            c,
            "document.querySelector('.a45')"
            "?.dataset.fingerprint==="+
            json.dumps(d['fingerprint']),
            'TEMPORAL DISCOVERY COMPARISON'
        )

        assert c.ev(
            "document.querySelectorAll('.a45-period').length"
        )==2

        assert not d['inferred_relationships']

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('ATLAS 4.5A BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run45


def real_qa(k,data):

    p=dict(
        mode='discovery',
        id=NIBID
    )

    d=k.read(data,p)

    assert d['a']['direct_total']==38
    assert d['a']['candidate_total']>0
    assert d['a']['multiplex_total']>0

    assert k.read(data,p)==d

    later=k.read(data,{
        **p,'offset':'25'
    })

    assert later['fingerprint']==d['fingerprint']

    assert not (
        {
            x['target']['id']
            for x in d['a']['candidates']
        }
        &
        {
            x['target']['id']
            for x in later['a']['candidates']
        }
    )

    accepted=k.read(data,{
        **p,'review':'accepted'
    })

    assert accepted['a']['direct_total']==0
    assert accepted['a']['candidate_total']==0

    compare=k.read(data,{
        **p,'a':'1964','b':'1974'
    })

    assert compare['a']['direct_total']==11

    assert compare['comparison'] is not None

    assert compare['b'] is not None

    assert compare['fingerprint']!=d['fingerprint']

    with closing(
        sqlite3.connect(
            (data/k.DBNAME).resolve().as_uri()+'?mode=ro',
            uri=True
        )
    ) as c:

        for row in d['a']['candidates']:

            target=row['target']['id']

            assert target!=NIBID

            assert row['shared']>=len(row['paths'])

            for path in row['paths']:

                mid=path['middle']['id']

                assert mid not in (NIBID,target)

                for side,expected in (
                    ('left',{NIBID,mid}),
                    ('right',{mid,target})
                ):

                    assert path[side]

                    for evidence in path[side]:

                        claim=c.execute(
                            'SELECT subject,object FROM claim WHERE id=?',
                            (evidence['id'],)
                        ).fetchone()

                        assert claim is not None
                        assert set(claim)==expected

    print('REAL PATH ENDPOINT CONSISTENCY: PASS')
    print('REAL DISCOVERY REPRODUCIBILITY: PASS')
    print('DISCOVERY PAGINATION: PASS')
    print('ACCEPTED-ONLY FILTER: PASS')
    print('TEMPORAL DISCOVERY: PASS')

    print(
        'REAL NIBID DISCOVERY:',
        json.dumps({
            x:y
            for x,y in d['a'].items()
            if x not in ('candidates','multiplex')
        })
    )

    print(
        'REAL DISCOVERY COMPARISON:',
        json.dumps(compare['comparison'])
    )

    print(
        'TOP DISCOVERY CANDIDATES:',
        json.dumps([
            {
                'id':x['target']['id'],
                'label':x['target']['label'],
                'shared':x['shared']
            }
            for x in d['a']['candidates'][:10]
        ],ensure_ascii=False)
    )

    return d,compare


def verify_only():

    import atlas_knowledge as k

    modules=load_qa()

    q44b,q44,q43,q42,q,m=modules

    current=json.loads(
        (ROOT/'qa'/'atlas45a_manifest.json')
        .read_text(encoding='utf-8')
    )

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest

    for name,digest in m['database_hashes'].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest

    k.d45_test()

    d,compare=real_qa(k,ROOT/'data')

    assert q.get({
        'mode':'discovery','id':NIBID
    })==d

    prepare_browser(modules)

    q.browser_qa()

    print('STANDALONE ATLAS 4.5A QA: PASS')


def main():

    print('=== ATLAS 4.5A STRUCTURAL DISCOVERY ===')

    modules=load_qa()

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

        for name,digest in m['database_hashes'].items():

            assert q43.file_sha(data/name)==digest,name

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
        }
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['stats']['entities']==8402

    assert sum(
        before['stats']['claims'].values()
    )==16287

    assert before['stats']['canonical']['relation']==14528

    assert before['evidence_text_stats']==m['stats']

    assert m['stats']['page_count']==277
    assert m['stats']['words']==85955

    print('CERTIFIED 4.4B BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlas45a_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlas45a_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.d45_test()

    offline,comparison=real_qa(k,data)

    js=originals['web/app.js'].decode('utf-8-sig')

    js=q43.once(
        js,
        'const AG40=(()=>{',
        JS+'\nconst AG40=(()=>{'
    )

    js=q43.once(
        js,
        'AG42.mount(panel,n);',
        'AG42.mount(panel,n);\n'
        '    AG45.mount(panel,n);'
    )

    html=q43.once(
        originals['web/index.html'].decode('utf-8-sig'),
        'Research workstation / Source Expansion 4.4B',
        'Research workstation / Discovery Engine 4.5A'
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

        path.parent.mkdir(parents=True,exist_ok=True)

        path.write_bytes(blob)

        assert path.read_bytes()==blob

    print('VERIFIED SOURCE BACKUP:',backup)

    candidate=backup/'candidate45a.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlas45a_standalone.py'

    manifest_path=ROOT/'qa'/'atlas45a_manifest.json'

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

        assert q.get({
            'mode':'discovery',
            'id':NIBID
        })==offline

        assert q.get({
            'mode':'discovery',
            'id':NIBID,
            'a':'1964',
            'b':'1974'
        })==comparison

        print('LIVE/OFFLINE DISCOVERY MATCH: PASS')

        regression()

        prepare_browser(modules)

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
            version='4.5A',

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=m['database_hashes'],

            real_discovery=offline,

            real_temporal_comparison=comparison,

            historical_verification=False,

            inferred_relationships=False,

            simultaneous_paths_verified=False,

            certified_spatial_anchors=0,

            discovery_scope='bounded structural candidates',

            original_qa_recovered=False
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

        print('PERMANENT 4.5A QA:',permanent)

        print('PERMANENT DISCOVERY MANIFEST: PASS')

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
                tests['integrated']
            )==before['integrated']

            assert q.get(
                tests['evidence_text_stats']
            )==before['evidence_text_stats']

            print('CERTIFIED ATLAS 4.4B RESTORED: PASS')

        raise

    print('ATLAS 4.5A: CERTIFIED')

    print('STRUCTURAL DISCOVERY ENGINE: ENABLED')

    print('TWO-HOP CANDIDATE DISCOVERY: ENABLED')

    print('MULTI-BRIDGE DISCOVERY: ENABLED')

    print('MULTIPLEX DISCOVERY: ENABLED')

    print('PERIOD COMPARISON: ENABLED')

    print('EXACT CLAIM PATH PROVENANCE: ENABLED')

    print('INDEXED SOURCE PAGE LINKS: ENABLED')

    print('BOUNDED SEARCH LIMIT REPORTING: ENABLED')

    print('AUTOMATIC RELATIONSHIP INFERENCE: DISABLED')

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