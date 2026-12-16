from pathlib import Path
from datetime import datetime
from contextlib import closing
import os,sys,json,sqlite3,hashlib
import subprocess,shutil,importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"a204615e43cc784fbe415332d24e95f555eeb252d242932c3a858e2c0fb92a5f",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"52fed5f90e5e1b37c16893c528711c1c1b648a41a1dd3e1be0de00bcf0256524",
    "web/index.html":"dd8a70690ab3e361956c8dc4b75bb18f9b6421aa775de42296942ff133ee206b",
    "web/style.css":"96d836da0cd42bfb17ea29daa5186da05487f7e2c448b918fec9f789572feb79"
}

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

PEER="src:1c82da1f308bd69c8ff8ab8277a2e792d599327db22af5712bfddc9f116b6b04"

EXTENSION=r"""

# ATLAS 4.5F INTEGRATED DISCOVERY

from contextlib import closing
from pathlib import Path
import json,sqlite3

_read45e_integrated_discovery=read


def d45f_pack(definition, engines):

    s=engines['structure']['a']
    t=engines['temporal']
    e=engines['economy']['totals']
    g=engines['statistics']['metrics']
    r=engines['evidence']['summary']

    checks={

        'same_entity':all(
            x['seed']['id']==definition['id']
            for x in engines.values()
        ),

        'degree_agreement':
            g['seed_degree']==min(s['direct_total'],199),

        'temporal_path_partition':
            sum(t['summary'].values())==t['path_total'],

        'temporal_pair_partition':
            sum(t['pair_counts'].values())==t['examined'],

        'economic_scope':
            e['equity_claims_adjacent']<=e['eligible_interest_claims'],

        'evidence_partition':
            r['linked']+r['unlinked']==r['examined'],

        'evidence_bound':
            r['examined']<=r['matches']<=r['indexed_pages']
    }

    if (
        not definition['when']
        and not s['truncated']
        and not t['structural_truncated']
    ):

        checks['structural_temporal_paths']=(
            t['path_total']>=s['candidate_total']
        )

    scope={

        'structure':['id','when','layer','review'],

        'temporal':['id','when','layer','review'],

        'economy':['id','when','review'],

        'statistics':['id','when','layer','review','radius'],

        'evidence':['id','q','other']
    }

    limitations=[

        'Evidence search is not date-, layer- or review-filtered.',

        'Economic discovery is not layer-filtered.',

        'Temporal discovery classifies all-time structural paths against the window.',

        'Results contain the first result page per engine, not all evidence rows.',

        'Counts are not independent confirmations or historical truth.'
    ]

    manifest=dict(

        method='4.5F',

        definition=definition,

        scope=scope,

        engine_fingerprints={
            k:v['fingerprint']
            for k,v in engines.items()
        },

        checks=checks,

        limitations=limitations,

        result_payload_sha256=cube_digest(engines),

        historical_verification=False,

        identity_merges=False,

        automatic_claim_creation=False
    )

    return dict(

        manifest=manifest,

        consistent=all(checks.values()),

        fingerprint=cube_digest(manifest),

        engines=engines
    )


def d45f_test():

    from copy import deepcopy

    definition=dict(
        id='a',
        when='',
        layer='',
        review='',
        radius='2',
        q='A',
        other=''
    )

    engines={
        k:dict(seed={'id':'a'},fingerprint=k)
        for k in (
            'structure','temporal','economy',
            'statistics','evidence'
        )
    }

    engines['structure']['a']=dict(
        direct_total=3,
        candidate_total=2,
        truncated=False
    )

    engines['temporal'].update(

        summary={'common':2},

        path_total=2,

        pair_counts={'common':4},

        examined=4,

        structural_truncated=False
    )

    engines['economy']['totals']=dict(
        equity_claims_adjacent=3,
        eligible_interest_claims=4
    )

    engines['statistics']['metrics']=dict(
        seed_degree=3
    )

    engines['evidence']['summary']=dict(
        linked=2,
        unlinked=1,
        examined=3,
        matches=3,
        indexed_pages=8
    )

    a=d45f_pack(definition,engines)

    assert a['consistent']

    assert a==d45f_pack(
        definition,
        dict(reversed(list(engines.items())))
    )

    b=deepcopy(engines)

    b['statistics']['metrics']['seed_degree']=2

    assert not d45f_pack(definition,b)['consistent']

    assert not d45f_pack(
        definition,b
    )['manifest']['checks']['degree_agreement']

    b=deepcopy(engines)

    b['evidence']['summary']['linked']=1

    assert not d45f_pack(definition,b)['consistent']

    b=deepcopy(engines)

    b['economy']['seed']['id']='b'

    assert not d45f_pack(definition,b)['consistent']

    b=deepcopy(engines)

    b['temporal']['path_total']=1

    assert not d45f_pack(definition,b)['consistent']

    b=deepcopy(engines)

    b['evidence']['note']='different'

    assert a['fingerprint']!=d45f_pack(
        definition,b
    )['fingerprint']

    assert 'structural_temporal_paths' not in d45f_pack(
        dict(definition,when='1964'),
        engines
    )['manifest']['checks']

    assert a['manifest']['scope']['evidence']==[
        'id','q','other'
    ]

    print('INTEGRATED DISCOVERY CORE: 10/10 PASS')


def d45f_query(c,e,t,decisions,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    when=p.get('when','').strip()

    layer=p.get('layer','')

    review=p.get('review','')

    radius=p.get('radius','2')

    q=p.get('q','').strip() or seed['label'][:120]

    other=p.get('other','').strip()

    if when and t36_bounds(when) is None:
        raise ValueError('Invalid historical date')

    if layer and layer not in T36_LAYERS:
        raise ValueError('Unknown layer')

    if review not in ('','accepted'):
        raise ValueError('Unknown review filter')

    if radius not in ('1','2'):
        raise ValueError('Unknown radius')

    definition=dict(
        id=eid,
        when=when,
        layer=layer,
        review=review,
        radius=radius,
        q=q,
        other=other
    )

    common=dict(
        id=eid,
        layer=layer,
        review=review
    )

    # Reuse the certified engines without introducing
    # a competing ontology or duplicated historical data.

    engines={

        'structure':d45_query(
            c,e,t,decisions,
            dict(common,a=when,minimum='1')
        ),

        'temporal':d45b_query(
            c,e,t,decisions,
            dict(common,when=when)
        ),

        'economy':d45c_query(
            c,e,t,decisions,
            dict(id=eid,when=when,review=review)
        ),

        'statistics':d45d_query(
            c,e,t,decisions,
            dict(common,when=when,radius=radius)
        ),

        'evidence':d45e_query(
            c,e,t,
            dict(id=eid,q=q,other=other)
        )
    }

    return d45f_pack(definition,engines)


def read(data,p):

    if p.get('mode')!='integrated_discovery':

        return _read45e_integrated_discovery(data,p)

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

            # Establish a read snapshot for each database.

            db.execute(
                'SELECT count(*) FROM sqlite_master'
            ).fetchone()

        decisions=ownership.latest(rc)

        return d45f_query(
            c,e,t,decisions,p
        )

"""

JS=r'''

/* ATLAS 4.5F INTEGRATED DISCOVERY */

const AG45F=(()=>{

 const E=(tag,text=null,cls='')=>{
    const el=document.createElement(tag);
    if(text!==null)el.textContent=String(text);
    if(cls)el.className=cls;
    return el;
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

 function section(title){
    const s=E('details',null,'a45f-section');
    s.append(E('summary',title));
    return s;
 }

 function link(n){
    return B(
        n.label,
        ()=>AG30.open(n.id)
    );
 }

 function save(d){

    const blob=new Blob(
        [JSON.stringify(d,null,2)],
        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download=
        'atlas-discovery-'+
        d.fingerprint.slice(0,12)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
 }

 function mount(host,n){

    const box=E('details',null,'a45f');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45f-when';

    when.placeholder='Έτος, μήνας ή ημερομηνία';

    when.setAttribute('aria-label','Χρονικό φίλτρο');

    const q=E('input');

    q.value=n.label.slice(0,120);

    q.maxLength=120;

    q.placeholder='Φράση αναζήτησης στα τεκμήρια';

    q.setAttribute('aria-label','Πρώτη φράση');

    const other=E('input');

    other.maxLength=120;

    other.placeholder='Δεύτερη φράση';

    other.setAttribute('aria-label','Δεύτερη φράση');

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

    const radius=select([
        ['2','Δίκτυο δύο βημάτων'],
        ['1','Άμεσο περιβάλλον']
    ]);

    const output=E('div',null,'a45f-output');

    let ticket=0,current=null;

    const exportButton=B(

        'Εξαγωγή ενιαίας ανάλυσης JSON',

        ()=>{
            if(current)save(current);
        },

        'a45f-export'
    );

    exportButton.disabled=true;

    function evidence(host,r){

        const row=E('article',null,'a45-evidence');

        row.dataset.claimId=r.id;

        row.append(

            E('strong',
                r.subject_label+' → '+r.object_label),

            E('p',r.predicate+' · '+r.decision),

            E('small',r.locator||'Χωρίς εντοπιστή')
        );

        if(r.pk!=null)
            row.append(
                B('Αρχική εγγραφή',()=>detail(r.pk))
            );

        if(/^https?:\/\//i.test(r.url||''))
            row.append(urlLink(r.url));

        for(const p of r.pages||[]){

            row.append(B(
                'Υποψήφια σελίδα '+p.page,

                ()=>AG44.open(p.sha256,p.page)
            ));
        }

        host.append(row);
    }

    function invalidate(){

        ticket++;

        current=null;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        exportButton.disabled=true;

        output.replaceChildren(E(
            'p',
            'Οι παράμετροι άλλαξαν. Εκτέλεσε νέα ανάλυση.'
        ));
    }

    async function run(){

        const token=++ticket;

        current=null;

        box.dataset.ready='false';

        exportButton.disabled=true;

        output.replaceChildren(
            E('p','Ενοποίηση των πέντε μηχανών…')
        );

        try{

            const d=await api(

                'knowledge?'+new URLSearchParams({

                    mode:'integrated_discovery',

                    id:n.id,

                    when:when.value.trim(),

                    layer:layer.value,

                    review:review.value,

                    radius:radius.value,

                    q:q.value.trim(),

                    other:other.value.trim()
                })
            );

            if(token!==ticket||!box.isConnected)return;

            const m=d.manifest;

            const s=d.engines.structure.a;

            const t=d.engines.temporal;

            const ec=d.engines.economy;

            const g=d.engines.statistics;

            const r=d.engines.evidence;

            output.replaceChildren(

                E('h3',
                    n.label+' · Ερευνητική σύνθεση'),

                E('p',

                    d.consistent

                    ?'Οι εσωτερικοί έλεγχοι συμφωνίας πέρασαν.'

                    :'Εντοπίστηκε ασυμφωνία μεταξύ μηχανών.',

                    d.consistent?'a45f-ok':'a42-warning'),

                E('p',

                    'Η συμφωνία των υπολογισμών δεν αποτελεί '+
                    'πιστοποίηση ιστορικής αλήθειας.',

                    'a40-muted')
            );

            const metrics=E('div',null,'a45c-metrics');

            for(const [label,value] of [

                ['Άμεσες συνδέσεις',s.direct_total],

                ['Υποψήφιες έμμεσες οντότητες',
                    s.candidate_total],

                ['Χρονικά συμβατές διαδρομές',
                    t.summary.common_date_in_model||0],

                ['Σελίδες χωρίς καταχωρισμένη παραπομπή',
                    r.summary.unlinked]
            ]){

                const card=E('article');

                card.append(
                    E('strong',value),
                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(metrics);

            const structure=section('1 · Δομική ανακάλυψη');

            structure.append(E(
                'p',

                s.candidate_total+
                ' υποψήφιοι · '+
                s.multiplex_total+
                ' πολυεπίπεδες συνδέσεις'
            ));

            if(s.truncated)
                structure.append(E(
                    'p','Περιορισμένο υπολογιστικό εύρος.'
                ));

            for(const x of s.candidates.slice(0,5)){

                const card=E('article');

                card.append(

                    link(x.target),

                    E('p',x.shared+' ενδιάμεσοι')
                );

                if(x.paths.length){

                    const path=x.paths[0];

                    card.append(link(path.middle));

                    for(const claim of [
                        ...path.left,...path.right
                    ]){

                        evidence(card,claim);
                    }
                }

                structure.append(card);
            }

            const temporal=section('2 · Χρονική συμβατότητα');

            for(const [key,label] of [

                ['common_date_in_model','Κοινή ημερομηνία'],

                ['possible_common_date','Πιθανή κοινή ημερομηνία'],

                ['unknown_time_or_range','Ανεπαρκή στοιχεία'],

                ['disjoint_in_model','Χρονικά ασύμβατες'],

                ['not_examined','Δεν εξετάστηκαν']
            ]){

                temporal.append(E(
                    'p',

                    label+': '+(t.summary[key]||0)
                ));
            }

            temporal.append(E(
                'p',

                t.examined+' εξετασμένα ζεύγη · '+
                t.limited_paths+' ελλιπείς διαδρομές'
            ));

            for(const x of t.rows.slice(0,3)){

                const card=E('article');

                card.append(

                    link(x.target),

                    E('p','Μέσω '+x.middle.label),

                    E('small',x.status)
                );

                for(const hit of x.examples.slice(0,1)){

                    evidence(card,hit.left);

                    evidence(card,hit.right);
                }

                temporal.append(card);
            }

            const economy=section('3 · Οικονομικά πρότυπα');

            economy.append(

                E('p',
                    'Μετοχικά στιγμιότυπα: '+ec.totals.snapshots),

                E('p',
                    'Επαναλαμβανόμενοι μέτοχοι: '+
                    ec.totals.recurring),

                E('p',
                    'Χρηματοδοτικοί ισχυρισμοί: '+
                    ec.totals.financing_claims),

                E('small',
                    'Δεν εφαρμόζεται το φίλτρο επιπέδου.')
            );

            for(const x of ec.recurring.slice(0,5)){

                const card=E('article');

                card.append(
                    link(x.owner),
                    E('p',x.days.join(' · '))
                );

                economy.append(card);
            }

            const statistics=section(
                '4 · Στατιστική και εξάρτηση από πηγές'
            );

            statistics.append(

                E('p',
                    g.metrics.nodes+' οντότητες · '+
                    g.metrics.edges+' συνδέσεις'),

                E('p',
                    g.metrics.communities+
                    ' υποψήφιες κοινότητες'),

                E('p',
                    g.metrics.seed_triangles+
                    ' τριγωνικές δομές'),

                E('small',
                    'Δεν πιστοποιείται στατιστική σημαντικότητα.')
            );

            for(const x of g.source_sensitivity){

                const card=E('article');

                if(/^https?:\/\//i.test(x.url||''))
                    card.append(urlLink(x.url));

                card.append(
                    E('p',

                        'Βαθμός οντότητας μετά την αφαίρεση: '+

                        g.metrics.seed_degree+' → '+x.seed_degree)
                );

                statistics.append(card);
            }

            const sources=section('5 · Πρωτογενή τεκμήρια');

            sources.append(

                E('p',

                    r.summary.matches+' αποτελέσματα σε '+

                    r.summary.indexed_pages+' σελίδες.'),

                E('p',

                    r.summary.unlinked+

                    ' χωρίς καταχωρισμένη παραπομπή της οντότητας.'),

                E('small',

                    'Η αναζήτηση κειμένου δεν περιορίζεται από '+
                    'το έτος, το επίπεδο ή την αξιολόγηση ισχυρισμών.')
            );

            for(const x of r.rows.slice(0,5)){

                const card=E('article',null,'a45f-source');

                card.append(

                    E('blockquote',x.snippet),

                    E('small',
                        'Φυσική σελίδα '+x.page+
                        ' · '+x.sha256.slice(0,12)),

                    B(

                        'Άνοιγμα πρωτογενούς σελίδας',

                        ()=>AG44.open(x.sha256,x.page)
                    )
                );

                sources.append(card);
            }

            output.append(
                structure,temporal,economy,statistics,sources
            );

            const checks=section('Έλεγχοι συμφωνίας και provenance');

            for(const [name,ok] of Object.entries(m.checks)){

                const item=E(
                    'p',
                    name+': '+(ok?'PASS':'FAIL'),
                    'a45f-check'
                );

                item.dataset.passed=String(ok);

                checks.append(item);
            }

            checks.append(

                E('p','Εύρος παραμέτρων ανά μηχανή'),

                E('pre',JSON.stringify(m.scope,null,2)),

                E('p',

                    'Η εξαγωγή περιλαμβάνει την πρώτη σελίδα '+

                    'αποτελεσμάτων κάθε μηχανής και τα πλήρη '+

                    'αποτυπώματα της ανάλυσης.'),

                E('pre',
                    JSON.stringify(m.engine_fingerprints,null,2))
            );

            output.append(
                checks,
                E('small','SHA-256 ανάλυσης: '+d.fingerprint)
            );

            current=d;

            exportButton.disabled=false;

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.consistent=String(d.consistent);

            box.dataset.ready='true';

        }catch(e){

            if(token===ticket){

                output.replaceChildren(E('p',e.message));
            }
        }
    }

    for(const field of [
        when,q,other,layer,review,radius
    ]){

        field.addEventListener('input',invalidate);

        field.addEventListener('change',invalidate);
    }

    const controls=E('div',null,'aq33-controls');

    controls.append(
        when,layer,review,radius,q,other
    );

    box.append(

        E('summary','Ενιαία ιστορική ανακάλυψη'),

        E('p',

            'Μία ερευνητική εκτέλεση, πέντε επιστημονικές '+
            'μηχανές και κοινό manifest.',

            'a40-muted'),

        controls,

        B(
            'Εκτέλεση ενιαίας ανακάλυψης',
            run,
            'a45f-run a40-primary'
        ),

        exportButton,

        output
    );

    host.append(box);
 }

 return {mount};

})();
'''

CSS=r'''

/* ATLAS 4.5F INTEGRATED DISCOVERY */

.a45f{
    padding:18px;
    margin:15px 0;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:9px;
    color:#1d302d;
    overflow-wrap:anywhere;
}

.a45f summary{
    cursor:pointer;
    font-weight:600;
}

.a45f h3{
    font-family:Georgia,serif;
    color:#185a4c;
}

.a45f-section{
    padding:13px;
    margin:12px 0;
    border:1px solid #d6ded5;
    border-radius:7px;
}

.a45f-section>article{
    margin:10px 0;
    padding:12px;
    background:#f4f4ee;
    border-left:3px solid #185a4c;
}

.a45f pre{
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    font-size:12px;
}

.a45f button{
    margin:4px;
    max-width:100%;
    white-space:normal;
}

.a45f button:focus-visible{
    outline:2px solid #ab763b;
    outline-offset:3px;
}

.a45f-ok{
    padding:12px;
    background:#edf5f2;
    border:1px solid #d6ded5;
    color:#185a4c;
}

.a45f-source blockquote{
    white-space:pre-wrap;
    margin:8px;
}

.a45f small{
    display:block;
    margin:7px 0;
}
'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas45e_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlas45e_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='4.5E'

    assert baseline['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas45e_permanent',path
    )

    q45e=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q45e)

    q45d,chain,_=q45e.load_qa()

    print('PERMANENT 4.5E QA: VERIFIED')

    return q45e,q45d,chain,baseline


def qa_modules(chain):

    q45c,q45b,q45,modules,_=chain

    q44b,q44,q43,q42,q,m=modules

    return q43,q


def real_qa(k,data):

    p=dict(
        mode='integrated_discovery',
        id=NIBID,
        q='NIBID',
        radius='2'
    )

    d=k.read(data,p)

    assert d['consistent'],d['manifest']['checks']

    assert d==k.read(data,p)

    engines=d['engines']

    assert engines['structure']['a']['candidate_total']==123

    assert engines['temporal']['path_total']==126

    assert engines['temporal']['examined']==1155

    assert engines['economy']['totals']['recurring']==15

    assert engines['statistics']['metrics']['nodes']==162

    assert engines['evidence']['summary']['matches']==159

    assert engines['evidence']['summary']['unlinked']==150

    assert k.cube_digest(engines)==d['manifest'][
        'result_payload_sha256'
    ]

    assert k.cube_digest(d['manifest'])==d['fingerprint']

    modes={
        'structure':'discovery',
        'temporal':'temporal_discovery',
        'economy':'economic_discovery',
        'statistics':'statistical_discovery',
        'evidence':'primary_evidence_discovery'
    }

    for name,mode in modes.items():

        params=dict(mode=mode,id=NIBID)

        if name=='statistics':
            params['radius']='2'

        if name=='evidence':
            params['q']='NIBID'

        assert engines[name]==k.read(data,params),name

    print('ALL FIVE ENGINE RESULTS MATCH: PASS')

    y64=k.read(data,{
        **p,'when':'1964'
    })

    assert y64['consistent']

    assert y64['engines']['structure']['a']['direct_total']==11

    assert y64['engines']['statistics']['metrics']['seed_degree']==11

    assert y64['engines']['evidence']==engines['evidence']

    assert y64['fingerprint']!=d['fingerprint']

    print('COMMON HISTORICAL FILTER: PASS')

    print('INDEPENDENT TEXT SEARCH SCOPE: PASS')

    accepted=k.read(data,{
        **p,'review':'accepted'
    })

    assert accepted['consistent']

    assert accepted['engines']['structure']['a']['direct_total']==0

    assert accepted['engines']['statistics']['metrics']['nodes']==1

    assert accepted['engines']['evidence']==engines['evidence']

    print('REVIEW SCOPE ISOLATION: PASS')

    peer=k.read(data,{
        **p,
        'id':PEER,
        'q':'Banque Lambert',
        'radius':'1'
    })

    assert peer['consistent']

    assert peer['fingerprint']!=d['fingerprint']

    print('SECOND ENTITY INTEGRATION: PASS')

    assert not d['manifest']['historical_verification']

    assert not d['manifest']['automatic_claim_creation']

    print('INTEGRATED REPRODUCIBILITY: PASS')

    print(
        'REAL INTEGRATED DISCOVERY MANIFEST:',
        json.dumps(d['manifest'],ensure_ascii=False)
    )

    return d,y64,accepted,peer


def prepare_browser(q45e,q45d,chain):

    q43,q=qa_modules(chain)

    q45e.prepare_browser(q45d,chain)

    previous=q.qa_namespace['run_browser']

    def run45f(c):

        previous(c)

        print('=== ATLAS 4.5F BROWSER QA ===')

        c.ev(
            "(async()=>{await AG30.open("+
            json.dumps(NIBID)+
            ");return true})()"
        )

        q.wait(
            c,
            "document.querySelector('.a45f')"
            "?.dataset.entityId==="+
            json.dumps(NIBID),
            'EXACT INTEGRATED PROFILE'
        )

        q.click(c,'.a45f > summary')

        q.click(c,'.a45f-run')

        d=q.get(dict(
            mode='integrated_discovery',
            id=NIBID,
            q='NIBID',
            radius='2'
        ))

        q.wait(
            c,
            "document.querySelector('.a45f')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.a45f')"
            ".dataset.fingerprint==="+
            json.dumps(d['fingerprint']),
            'REAL INTEGRATED DISCOVERY'
        )

        assert c.ev(
            "document.querySelector('.a45f')"
            ".dataset.consistent"
        )=='true'

        assert c.ev(
            "document.querySelectorAll("
            "'.a45f-section').length"
        )==6

        assert c.ev(
            "document.querySelectorAll("
            "'.a45f-check[data-passed=true]').length"
        )==len(d['manifest']['checks'])

        assert not c.ev(
            "document.querySelector('.a45f-export').disabled"
        )

        print('ALL FIVE RESEARCH AREAS: PASS')

        print('REAL CONSISTENCY CHECK DISPLAY: PASS')

        c.ev("""
            (()=>{
                const e=document.querySelector('.a45f-when');

                e.value='1964';

                e.dispatchEvent(new Event('input'));

                return true;
            })()
        """)

        assert c.ev(
            "document.querySelector('.a45f')"
            ".dataset.ready"
        )=='false'

        assert c.ev(
            "document.querySelector('.a45f-export').disabled"
        )

        print('STALE EXPORT INVALIDATION: PASS')

        q.click(c,'.a45f-run')

        y64=q.get(dict(
            mode='integrated_discovery',
            id=NIBID,
            q='NIBID',
            radius='2',
            when='1964'
        ))

        q.wait(
            c,
            "document.querySelector('.a45f')"
            "?.dataset.fingerprint==="+
            json.dumps(y64['fingerprint']),
            'INTEGRATED HISTORICAL RECOMPUTATION'
        )

        assert not c.ev(
            "document.querySelector('.a45f-export').disabled"
        )

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('ATLAS 4.5F BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run45f


def protected(q43,manifest):

    for name,digest in manifest[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest,name


def verify_only():

    import atlas_knowledge as k

    q45e,q45d,chain,baseline=load_qa()

    q43,q=qa_modules(chain)

    manifest=json.loads(
        (ROOT/'qa'/'atlas45f_manifest.json')
        .read_text(encoding='utf-8')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest

    protected(q43,manifest)

    k.d45f_test()

    d,*_=real_qa(k,ROOT/'data')

    assert q.get(dict(
        mode='integrated_discovery',
        id=NIBID,
        q='NIBID',
        radius='2'
    ))==d

    prepare_browser(q45e,q45d,chain)

    q.browser_qa()

    print('STANDALONE ATLAS 4.5F QA: PASS')


def main():

    print('=== ATLAS 4.5F INTEGRATED DISCOVERY ===')

    q45e,q45d,chain,baseline=load_qa()

    q43,q=qa_modules(chain)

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

    protected(q43,baseline)

    tests=q45e.regression_tests(q)

    tests.update(

        evidence_restricted=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='RESTRICTED'
        ),

        evidence_dual=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='RESTRICTED',other='Bank'
        ),

        evidence_nibid=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='NIBID'
        ),

        evidence_national_bank=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='National Bank'
        )
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    for key in (

        'evidence_restricted',

        'evidence_dual',

        'evidence_nibid',

        'evidence_national_bank'
    ):

        assert before[key]==baseline[key]

    print('CERTIFIED 4.5E LIVE BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlas45f_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlas45f_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    k.d45f_test()

    d,y64,accepted,peer=real_qa(k,ROOT/'data')

    js=originals['web/app.js'].decode('utf-8-sig')

    js=q43.once(
        js,
        'const AG40=(()=>{',
        JS+'\nconst AG40=(()=>{'
    )

    js=q43.once(
        js,
        'AG45.mount(panel,n);',
        'AG45F.mount(panel,n);\n'
        '    AG45.mount(panel,n);'
    )

    html=q43.once(
        originals['web/index.html'].decode('utf-8-sig'),
        'Research workstation / Primary Evidence Discovery 4.5E',
        'Research workstation / Integrated Discovery 4.5F'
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

    candidate=backup/'candidate45f.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlas45f_standalone.py'

    manifest_path=ROOT/'qa'/'atlas45f_manifest.json'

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

        process=q.start_server(server['ExecutablePath'])

        q.ready(process)

        for name,route in routes.items():

            assert q.fetch(route)==new[name]

        base=dict(
            mode='integrated_discovery',
            id=NIBID,
            q='NIBID',
            radius='2'
        )

        for params,result in (

            (base,d),

            (dict(base,when='1964'),y64),

            (dict(base,review='accepted'),accepted),

            (dict(
                base,id=PEER,
                q='Banque Lambert',
                radius='1'
            ),peer)
        ):

            assert q.get(params)==result

        print('ALL INTEGRATED LIVE/OFFLINE RESULTS: PASS')

        regression()

        prepare_browser(q45e,q45d,chain)

        q.browser_qa()

        regression()

        protected(q43,baseline)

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

            version='4.5F',

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            integrated_all_time=d,

            integrated_1964=y64,

            integrated_accepted=accepted,

            integrated_peer=peer,

            historical_verification=False,

            inferred_relationships=False,

            automatic_claim_creation=False,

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

        print('PERMANENT 4.5F QA:',permanent)

        print('PERMANENT INTEGRATED MANIFEST: PASS')

    except BaseException:

        protected(q43,baseline)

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
                tests['evidence_nibid']
            )==before['evidence_nibid']

            assert q.get(
                tests['integrated']
            )==before['integrated']

            print('CERTIFIED ATLAS 4.5E RESTORED: PASS')

        raise

    print('ATLAS 4.5F: CERTIFIED')

    print('FIVE DISCOVERY ENGINES: INTEGRATED')

    print('COMMON ENTITY CONTEXT: ENABLED')

    print('COMPATIBLE HISTORICAL FILTERS: ENABLED')

    print('EXPLICIT FILTER SCOPE: ENABLED')

    print(
        'INTEGRATED CONSISTENCY CHECKS:',
        json.dumps(d['manifest']['checks'])
    )

    print('INTEGRATED FINGERPRINT:',d['fingerprint'])

    print('REPRODUCIBLE RESEARCH EXPORT: ENABLED')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('AUTOMATIC CLAIM CREATION: DISABLED')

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