from pathlib import Path
from datetime import datetime
from contextlib import closing
import hashlib,json,sys,types,sqlite3
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"18a13f6e4bd6342e44938ecad3e100654ca31786916ef977dd3435cfdae09622",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"c9cecb798088a3835dd84518ef0e71b2757876a5e4d587c6aaf6529e773d50b6",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"06bbd5f2c67e262531f9f6fbbf6a8c7af148e01cf0e29f41ce42f51ae9e89ab3"
}

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXTENSION=r"""

# ATLAS TB150 UX-02 TYPED PROFILES

from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
import json,sqlite3

_readux01_profiles=read

UX02_BANKS={
 'src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d',
 'src:1c82da1f308bd69c8ff8ab8277a2e792d599327db22af5712bfddc9f116b6b04',
 'adapter:32261c98ab663a447a8d8e1c01e3a8cfcf205f09d3fbc35dd423316ac81f5b38'
}

UX02_METRICS={
 'assets':(
     'total assets',
     'assets total',
     'balance sheet total assets',
     'συνολο ενεργητικου'
 ),
 'equity':(
     'total equity',
     'equity capital',
     'total own funds',
     'total shareholders equity',
     'ιδια κεφαλαια'
 ),
 'disbursements':(
     'annual disbursements',
     'annual loan disbursements',
     'ετησιες εκταμιευσεις'
 ),
 'capital':(
     'nominal capital',
     'nominal share capital',
     'ονομαστικο κεφαλαιο'
 )
}


def ux02_preset(n):

    if n['kind']=='person':
        return 'person'

    if n['kind']=='government':
        return 'public'

    if n['id'] in UX02_BANKS:
        return 'bank'

    return 'generic'


def ux02_scope(rows,year):

    scoped=[
        r for r in rows
        if dossier_at(r,year)
    ]

    result={}

    for key in DOSSIER_CATEGORIES:

        whole=[
            r for r in rows
            if r['category']==key
        ]

        subset=[
            r for r in scoped
            if r['category']==key
        ]

        accepted=sum(
            r['decision']=='accepted'
            and r['polarity']==1
            for r in subset
        )

        state=(
            'unknown' if not whole
            else 'out_of_scope' if not subset
            else 'available' if accepted==len(subset)
            else 'partial'
        )

        result[key]=dict(
            total=len(subset),
            all_time=len(whole),
            accepted=accepted,
            state=state
        )

    return scoped,result


def ux02_readouts(rows,raws,eid):

    groups=defaultdict(list)

    for r in rows:

        if (
            r['subject']!=eid
            or r['record_kind']!='financial_observation'
            or r['polarity']!=1
            or r['decision']=='rejected'
        ):
            continue

        raw=raws[r['id']]

        label=raw.get('metric') or r['predicate']

        metric=next((
            k for k,aliases in UX02_METRICS.items()
            if norm(label) in aliases
        ),None)

        if metric is None:
            continue

        period=t36_period(raw,False)

        if (
            period['kind']!='point'
            or period['start'][0]!=period['start'][1]
        ):
            continue

        day=T36Date.fromordinal(
            period['start'][0]
        ).isoformat()

        fields=[
            k for k in ('value','amount')
            if raw.get(k) is not None
        ]

        scope={
            k:raw.get(k)
            for k in CUBE_SCOPE
        }

        number=(
            econ_number(raw[fields[0]])
            if len(fields)==1
            else None
        )

        blocked=(
            r['decision']=='contested'
            or not r['url']
            or not r['locator']
            or raw.get('source_status') in (
                'missing','suppressed',
                'not_reported','not_available'
            )
            or raw.get('graph_eligible') is False
        )

        groups[metric].append(dict(

            id=r['id'],

            day=day,

            metric=str(label),

            value=econ_text(number),

            field=fields[0]
                if len(fields)==1 else None,

            scope=scope,

            object=r['object'],

            blocked=blocked,

            decision=r['decision'],

            locator=r['locator'],

            url=r['url']
        ))

    out=[]

    for key in UX02_METRICS:

        if not groups[key]:
            continue

        day=max(
            r['day'] for r in groups[key]
        )

        latest=sorted(
            (
                r for r in groups[key]
                if r['day']==day
            ),
            key=lambda r:r['id']
        )

        scopes={
            cube_key([
                r['scope'],
                r['field'],
                r['object']
            ])
            for r in latest
        }

        values={
            r['value']
            for r in latest
        }

        state='partial'

        if (
            len(scopes)==1
            and len(values-{None})>1
        ):
            state='conflicting'

        usable=(
            len(scopes)==1
            and len(values)==1
            and None not in values
            and not any(
                r['blocked'] for r in latest
            )
        )

        out.append(dict(

            key=key,

            day=day,

            state=state,

            value=latest[0]['value']
                if usable else None,

            record=latest[0],

            claim_count=len(latest),

            reason='' if usable else
                'ambiguous_scope_or_value_or_review'
        ))

    return out


def ux02_query(c,e,t,decisions,p):

    c.row_factory=sqlite3.Row

    d=dossier_query(c,decisions,p)

    pages=d45_pages(e,t)

    d['rows']=[
        dict(
            r,pages=pages.get(r['id'],[])
        )
        for r in d['rows']
    ]

    eid=d['node']['id']

    year=(
        network_year(p.get('year'))
        if p.get('year') else None
    )

    rows,modules=ux02_scope(
        dossier_rows(c,decisions,eid),
        year
    )

    raws={
        r['id']:json.loads(r['raw'])
        for r in c.execute(
            DOSSIER_SQL,(eid,eid)
        )
        if r['record_kind']=='financial_observation'
    }

    readouts=ux02_readouts(
        rows,raws,eid
    )

    for x in readouts:

        cid=x['record']['id']

        r=next(
            r for r in rows
            if r['id']==cid
        )

        subset=sorted(
            (
                v for v in rows
                if v['category']==r['category']
            ),
            key=lambda r:(
                r['start'] is None,
                -(r['start'] or 0),
                r['predicate'],
                r['id']
            )
        )

        offset=25*(
            next(
                i for i,v in enumerate(subset)
                if v['id']==cid
            )//25
        )

        x.update(
            category=r['category'],
            offset=offset
        )

    d['profile']=dict(

        preset=ux02_preset(d['node']),

        preset_is_assertion=False,

        year=p.get('year',''),

        modules=modules,

        readouts=readouts,

        scoped_claims=len(rows),

        scoped_page_claims=sum(
            bool(pages.get(r['id']))
            for r in rows
        ),

        scoped_peers=len({
            r['peer'] for r in rows
            if r['peer']
        }),

        scoped_urls=len({
            r['url'] for r in rows
            if r['url']
        })
    )

    return d


def read(data,p):

    if p.get('mode')!='ux02_context':
        return _readux01_profiles(data,p)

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

        return ux02_query(
            c,e,t,ownership.latest(rc),p
        )

"""

JS=r'''

 const ux02Lens=new Map();

 const ux02Names={

    person:'Φυσικό πρόσωπο',

    bank:'Τράπεζα / πιστωτικός οργανισμός',

    industrial:'Βιομηχανική επιχείρηση',

    public:'Δημόσιος θεσμός',

    family:'Επιχειρηματική οικογένεια',

    group:'Εταιρικός όμιλος',

    generic:'Γενικό ιστορικό προφίλ'
 };

 const ux02Templates={

    person:[
        ['Βιογραφικές καταγραφές','biography'],
        ['Αξιώματα και ιδιότητες','roles'],
        ['Οικογένεια και συγγένεια','family'],
        ['Εταιρικές συμμετοχές','ownership'],
        ['Οικονομικές καταγραφές','finance'],
        ['Θεσμικές σχέσεις','institutions']
    ],

    bank:[
        ['Οικονομικές καταγραφές','finance'],
        ['Μετοχικές σχέσεις','ownership'],
        ['Διοίκηση και ιδιότητες','roles'],
        ['Θεσμικές μεταβολές','institutions'],
        ['Καταστήματα και γεωγραφία',null]
    ],

    industrial:[
        ['Παραγωγή και δυναμικότητα',null],
        ['Εγκαταστάσεις και εργασία',null],
        ['Οικονομικές καταγραφές','finance'],
        ['Ιδιοκτησία','ownership'],
        ['Διοίκηση','roles'],
        ['Θεσμικές σχέσεις','institutions']
    ],

    public:[
        ['Θεσμικές καταγραφές','institutions'],
        ['Νομική βάση και αρμοδιότητες',null],
        ['Διοίκηση και διορισμοί','roles'],
        ['Οικονομικές καταγραφές','finance']
    ],

    family:[
        ['Καταγραφές συγγένειας','family'],
        ['Βιογραφικές καταγραφές','biography'],
        ['Ιδιοκτησία και συμμετοχές','ownership'],
        ['Οικονομικές καταγραφές','finance'],
        ['Γενεές και διαδοχή',null]
    ],

    group:[
        ['Εταιρικές και ιδιοκτησιακές σχέσεις','ownership'],
        ['Θεσμικές μεταβολές','institutions'],
        ['Διοίκηση','roles'],
        ['Οικονομικές καταγραφές','finance'],
        ['Ενοποιημένα μεγέθη και έλεγχος',null]
    ],

    generic:Object.entries(cats).map(
        ([k,v])=>[v,k]
    )
 };

 function ux02Profile(d,s){

    const p=d.profile;

    const key=s.world+'|'+s.entity;

    const lens=ux02Lens.get(key)||p.preset;

    const box=E(
        'section',null,'ux02-profile'
    );

    box.dataset.preset=lens;

    box.append(
        E('h3',ux02Names[lens])
    );

    const pick=options(

        Object.entries(ux02Names),

        'Πρότυπο παρουσίασης'
    );

    pick.className='ux02-lens';

    pick.value=lens;

    pick.onchange=()=>{

        ux02Lens.set(key,pick.value);

        render();
    };

    box.append(

        pick,

        E('small',

            'Πρότυπο παρουσίασης, όχι ιστορική ταξινόμηση. '+
            'Κάλυψη για '+
            (s.year||'όλο το χρονικό εύρος')+'.')
    );

    const metrics=E(
        'div',null,'ux02-metrics'
    );

    const add=(label,value,note)=>{

        const a=E('article');

        a.append(

            E('small',label),

            E('strong',value),

            E('small',note)
        );

        metrics.append(a);

        return a;
    };

    const names={

        assets:'Ενεργητικό',

        equity:'Ίδια κεφάλαια',

        disbursements:'Ετήσιες εκταμιεύσεις',

        capital:'Ονομαστικό κεφάλαιο'
    };

    if(lens==='bank'){

        for(const x of p.readouts){

            const r=x.record;

            const card=add(

                names[x.key],

                x.value===null
                    ?'Μη υπολογίσιμο'
                    :x.value,

                r.day+' · '+
                (r.scope.unit||'Άγνωστη μονάδα')+' · '+
                (r.scope.currency||'Άγνωστο νόμισμα')
            );

            card.dataset.metric=x.key;

            card.dataset.state=x.state;

            card.append(
                E('small',

                    'Αρχικός όρος: '+
                    r.metric+' · '+r.decision)
            );

            if(x.value===null){

                card.append(E(

                    'small',

                    'Ασυμφωνία, αβεβαιότητα ή διαφορετική περίμετρος.'
                ));
            }

            card.append(B(

                'Καταχωρισμένο τεκμήριο',

                ()=>{

                    S.scope({
                        facet:x.category,
                        offset:x.offset
                    });

                    S.claim(r.id);

                    return render();
                },

                'ux02-readout'
            ));
        }

        if(!p.readouts.length){

            box.append(E(

                'p',

                'Δεν βρέθηκε ασφαλής αντιστοίχιση των '+
                'τεσσάρων βασικών τραπεζικών μεγεθών. '+
                'Δες τις αρχικές οικονομικές καταγραφές.'
            ));
        }
    }

    if(!metrics.children.length){

        add(
            'Καταχωρισμένοι ισχυρισμοί',
            p.scoped_claims,
            'Στο χρονικό εύρος'
        );

        add(
            'Καταχωρισμένες άλλες οντότητες',
            p.scoped_peers,
            'Όχι πιστοποιημένο δίκτυο'
        );

        add(
            'Παραπομπές με αναλυμένη σελίδα',
            p.scoped_page_claims,
            'Όχι πιστοποιημένα χωρία'
        );
    }

    box.append(metrics);

    const sections=E(
        'div',null,'ux02-modules'
    );

    const states={

        available:
            'Διαθέσιμο (αποδεκτές καταχωρίσεις)',

        partial:
            'Μερική / μη αξιολογημένη κάλυψη',

        unknown:
            'Άγνωστη κάλυψη',

        out_of_scope:
            'Εκτός χρονικού εύρους',

        conflicting:
            'Αντικρουόμενες τιμές'
    };

    for(const [label,cat] of ux02Templates[lens]){

        const m=cat?p.modules[cat]:null;

        const card=E(
            'article',null,'ux02-module'
        );

        card.dataset.state=m?.state||'unknown';

        if(cat)card.dataset.category=cat;

        card.append(

            E('strong',label),

            E('small',states[card.dataset.state]),

            E('p',

                m

                ?m.total+
                    ' καταχωρίσεις στο εύρος / '+
                    m.all_time+' συνολικά'

                :'Δεν υπάρχει ειδικός, ελεγμένος πίνακας '+
                 'για αυτή την ενότητα.')
        );

        if(cat){

            const b=B(

                'Καταχωρίσεις',

                ()=>move({
                    facet:cat,
                    offset:0
                }),

                'ux02-facet'
            );

            b.setAttribute(

                'aria-pressed',

                String(s.facet===cat)
            );

            card.append(b);
        }

        sections.append(card);
    }

    box.append(

        sections,

        B(

            'Όλες οι καταχωρίσεις',

            ()=>move({
                facet:'',
                offset:0
            }),

            'ux02-all'
        )
    );

    body.append(

        box,

        E('h3',
            cats[s.facet]||'Ιστορικές καταχωρίσεις')
    );
 }

'''

CSS=r'''

/* ATLAS TB150 UX-02 */

.ux02-profile{
    margin:16px 0 24px;
    padding-bottom:16px;
    border-bottom:1px solid #d6ded5;
}

.ux02-profile h3{
    font-size:clamp(20px,2.4vw,27px);
    margin:8px 0;
}

.ux02-metrics,.ux02-modules{
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(min(100%,180px),1fr));
    gap:10px;
    margin:12px 0;
}

.ux02-metrics article,.ux02-module{
    margin:0;
    padding:13px;
    border:1px solid #d6ded5;
    border-radius:6px;
    background:#fffefa;
    display:flex;
    flex-direction:column;
    align-items:flex-start;
    gap:6px;
}

.ux02-metrics strong{
    font:clamp(22px,2.3vw,30px) Georgia,serif;
    color:#185a4c;
}

.ux02-module p,.ux02-module small,.ux02-metrics small{
    margin:0;
}

.ux02-module[data-state=unknown],
.ux02-module[data-state=out_of_scope]{
    background:#f4f4ee;
}

.ux02-module[data-state=partial],
.ux02-metrics article[data-state=partial]{
    border-left:3px solid #ab763b;
}

.ux02-metrics article[data-state=conflicting]{
    border-left:3px solid #a25440;
}

.ux02-profile button{
    max-width:100%;
    margin-top:auto;
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlasux01_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlasux01_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='TB150-UX01'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(
        'atlasux01_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    modules=old.load_qa()

    print('PERMANENT UX-01 QA: VERIFIED')

    return old,modules,baseline


def core_qa(k):

    def row(i='a',**p):

        return dict(dict(

            id=i,

            category='finance',

            start=1974,

            end=None,

            subject='s',

            object=None,

            record_kind='financial_observation',

            polarity=1,

            decision='unreviewed',

            url='doc',

            locator='p1',

            predicate='financial_observation'

        ),**p)

    def raw(**p):

        return dict(dict(

            metric='total assets',

            date='1974-12-31',

            value=0,

            unit='GRD million',

            currency='GRD'

        ),**p)

    a=row()
    b=row('b')

    assert k.ux02_readouts(
        [a],{'a':raw()},'s'
    )[0]['value']=='0'

    assert not k.ux02_readouts(
        [row(subject='other')],
        {'a':raw()},'s'
    )

    assert not k.ux02_readouts(
        [a],{'a':raw(date='1974')},'s'
    )

    assert k.ux02_readouts(
        [a,b],
        {'a':raw(),'b':raw(value=2)},
        's'
    )[0]['state']=='conflicting'

    assert k.ux02_readouts(
        [a,b],
        {'a':raw(),'b':raw(currency='USD')},
        's'
    )[0]['value'] is None

    assert k.ux02_readouts(
        [row(decision='contested')],
        {'a':raw()},'s'
    )[0]['value'] is None

    assert k.ux02_readouts(
        [a],{'a':raw(amount=3)},'s'
    )[0]['value'] is None

    assert k.ux02_scope(
        [a],1964
    )[1]['finance']['state']=='out_of_scope'

    assert k.ux02_scope(
        [a],1974
    )[1]['family']['state']=='unknown'

    assert k.ux02_preset({
        'id':'x','kind':'person'
    })=='person'

    assert k.ux02_preset({
        'id':'x','kind':'organization'
    })=='generic'

    print('TYPED PROFILE CORE: 11/11 PASS')


def real_qa(k,data):

    with closing(sqlite3.connect(
        (data/k.DBNAME).resolve().as_uri()+'?mode=ro',
        uri=True
    )) as c:

        person=c.execute('''
            SELECT e.id

            FROM entity e

            WHERE e.kind='person'

            AND EXISTS(
                SELECT 1 FROM claim c
                WHERE c.subject=e.id
                OR c.object=e.id
            )

            ORDER BY e.id

            LIMIT 1
        ''').fetchone()[0]

    results=[]

    for eid,year,category in (

        (NIBID,'',''),

        (NIBID,'1974',''),

        (NIBID,'1964','ownership'),

        (person,'','')
    ):

        params=dict(
            id=eid,year=year,
            category=category
        )

        old=k.read(
            data,dict(params,mode='ux01_context')
        )

        new=k.read(
            data,dict(params,mode='ux02_context')
        )

        assert {
            a:b for a,b in new.items()
            if a!='profile'
        }==old

        p=new['profile']

        assert not p['preset_is_assertion']

        assert p['preset']==(
            'person' if eid==person else 'bank'
        )

        assert sum(
            r['total']
            for r in p['modules'].values()
        )==p['scoped_claims']

        assert p['scoped_page_claims']<=p['scoped_claims']

        assert len(p['readouts'])<=4

        for x in p['readouts']:

            section=k.read(data,dict(

                mode='ux02_context',

                id=eid,

                year=year,

                category=x['category'],

                offset=str(x['offset'])
            ))

            assert x['record']['id'] in {
                r['id'] for r in section['rows']
            }

        print(

            'REAL PROFILE:',

            json.dumps({

                'entity':new['node'],

                'year':year,

                'preset':p['preset'],

                'claims':p['scoped_claims'],

                'modules':p['modules'],

                'readouts':p['readouts']

            },ensure_ascii=False)
        )

        results.append((params,new))

    assert results[0][1]['total']==197

    assert results[2][1]['total']==11

    print('EXACT LEGACY DOSSIER AGREEMENT: PASS')
    print('FULL-SCOPE COVERAGE COUNTS: PASS')
    print('METRIC TO CLAIM NAVIGATION: PASS')
    print('REAL PERSON AND BANK PROFILES: PASS')

    return person,results


def prepare_browser(old,modules,person):

    _,_,_,_,q43,q,_=modules

    old.prepare_browser(modules)

    previous=q.qa_namespace['run_browser']

    def runux02(c):

        previous(c)

        print('=== TB150 UX-02 BROWSER QA ===')

        c.ev(
            "(async()=>{await AGUX.open({id:"+
            json.dumps(NIBID)+
            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.ux02-profile')"
            "?.dataset.preset==='bank'",

            'REAL BANK PROFILE'
        )

        state=c.ev('AGUX.state()')

        for lens in (
            'industrial','public',
            'family','group','generic',
            'person','bank'
        ):

            c.ev(

                "(()=>{const e=document.querySelector("
                "'.ux02-lens');e.value="+
                json.dumps(lens)+
                ";e.dispatchEvent(new Event('change'));"
                "return true})()"
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&document.querySelector('.ux02-profile')"
                "?.dataset.preset==="+json.dumps(lens),

                'PROFILE LENS '+lens
            )

            assert c.ev('AGUX.state()')==state

        print('SEVEN LENSES / SAME SHARED CONTEXT: PASS')

        assert c.ev(

            "document.querySelectorAll("
            "'.ux02-metrics article').length<=4"
        )

        q.click(
            c,
            '.ux02-module[data-category=ownership] .ux02-facet'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().facet==='ownership'",

            'OWNERSHIP PROFILE SECTION'
        )

        d=q.get(dict(
            mode='ux02_context',
            id=NIBID,
            year=state['year'],
            category='ownership'
        ))

        assert c.ev(
            "document.querySelectorAll("
            "'.ux01-claim').length"
        )==len(d['rows'])

        if d['profile']['readouts']:

            first=d['profile']['readouts'][0]

            q.click(c,'.ux02-readout')

            q.wait(

                c,

                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().selected==="+
                json.dumps(first['record']['id']),

                'EXACT ECONOMIC READOUT INSPECTOR'
            )

            assert first['record']['id'] in c.ev(
                "document.querySelector("
                "'.ux01-inspector').innerText"
            )

            print('REAL METRIC INSPECTOR: PASS')

        else:

            print(
                'NO EXACT METRIC MATCH IN THIS SCOPE: '
                'NOT FABRICATED'
            )

        c.ev(
            "(async()=>{await AGUX.open({id:"+
            json.dumps(person)+
            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.ux02-profile')"
            "?.dataset.preset==='person'"
            "&&AGUX.state().entity==="+
            json.dumps(person),

            'REAL NATURAL PERSON PROFILE'
        )

        assert c.ev(

            "!!document.querySelector("
            "'.ux02-module[data-category=family]')"
        )

        assert c.ev(

            "!!document.querySelector("
            "'.ux02-module[data-category=biography]')"
        )

        assert c.ev(
            'AGUX.state().selected'
        ) is None

        print('PERSON-SPECIFIC PROFILE: PASS')

        q.click(c,'.ux01-close')

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('TB150 UX-02 BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux02


def protected(q43,baseline):

    for name,digest in baseline[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest,name


def verify_only():

    import atlas_knowledge as k

    old,modules,baseline=load_qa()

    _,_,_,_,q43,q,_=modules

    manifest=json.loads(

        (ROOT/'qa'/'atlasux02_manifest.json')
        .read_text(encoding='utf-8')
    )

    for name,digest in manifest[
        'source_hashes'
    ].items():

        assert sha(
            (ROOT/name).read_bytes()
        )==digest

    protected(q43,baseline)

    core_qa(k)

    person,results=real_qa(
        k,ROOT/'data'
    )

    for p,result in results:

        assert q.get(dict(
            p,mode='ux02_context'
        ))==result

    prepare_browser(old,modules,person)

    q.browser_qa()

    print('STANDALONE UX-02 QA: PASS')


def main():

    print('=== ATLAS TB150 UX-02 ===')

    old,modules,baseline=load_qa()

    _,q45e,_,_,q43,q,baseline45f=modules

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
        q45e,q,baseline45f
    )

    tests.update(

        ux01_all=dict(
            mode='ux01_context',
            id=NIBID
        ),

        ux01_1964=dict(
            mode='ux01_context',
            id=NIBID,
            year='1964',
            category='ownership'
        ),

        ux01_1974=dict(
            mode='ux01_context',
            id=NIBID,
            year='1974',
            category='finance'
        )
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['ux01_all']['total']==197

    assert before['ux01_1964']['total']==11

    assert before['ux01_1974']['total']==29

    print('CERTIFIED UX-01 BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlasux02_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlasux02_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    core_qa(k)

    person,results=real_qa(
        k,ROOT/'data'
    )

    js=originals['web/app.js'].decode(
        'utf-8-sig'
    )

    start=js.index(
        'const AGUX=(()=>{'
    )

    end=js.index(
        'const AG40=(()=>{',
        start
    )

    section=js[start:end]

    section=q43.once(

        section,

        ' function entity(d,s){',

        JS+'\n function entity(d,s){'
    )

    # Replace the previous generic metrics only.
    # Preserve the shared claim renderer and inspector.

    a=section.index(
        "if(s.mode==='profile'){"
    )

    a+=len(
        "if(s.mode==='profile'){"
    )

    b=section.index(
        'for(const r of d.rows){',
        a
    )

    assert 'ux01-metrics' in section[a:b]

    section=(

        section[:a]+

        '\n        ux02Profile(d,s);\n        '+

        section[b:]
    )

    section=q43.once(

        section,

        "mode:'ux01_context',",

        "mode:'ux02_context',"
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

    candidate=backup/'candidateux02.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux02_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux02_manifest.json'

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

            assert q.get(
                dict(p,mode='ux02_context')
            )==result

        print('LIVE/OFFLINE TYPED PROFILES: PASS')

        regression()

        prepare_browser(
            old,modules,person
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

            version='TB150-UX02',

            engine_baseline='4.5F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },

            database_hashes=baseline[
                'database_hashes'
            ],

            profile_presets=7,

            profile_presets_are_assertions=False,

            real_person_test=person,

            real_profile_tests=[
                {
                    'parameters':p,

                    'node':d['node'],

                    'profile':d['profile']
                }
                for p,d in results
            ],

            shared_context_preserved=True,

            unknown_values_are_zero=False,

            metric_aggregation=False,

            historical_verification=False,

            synthetic_data_connected=False,

            full_profile_visualizations=False,

            semantic_canvas_full=False,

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

        print('PERMANENT UX-02 QA:',permanent)

        print('TYPED PROFILES MANIFEST: PASS')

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
                tests['ux01_all']
            )==before['ux01_all']

            assert q.get(
                tests['integrated_all_time']
            )==before['integrated_all_time']

            print('CERTIFIED UX-01 RESTORED: PASS')

        raise

    print('TB150 UX-02: CERTIFIED')

    print('SEVEN PROFILE PRESENTATION PRESETS: ENABLED')
    print('PERSON / ORGANIZATION DIFFERENTIATION: ENABLED')
    print('PROFILE-SPECIFIC THEMATIC NAVIGATION: ENABLED')
    print('REAL DATE-SCOPED COVERAGE: ENABLED')
    print('MISSING / PARTIAL / OUT-OF-SCOPE STATES: ENABLED')

    print(
        'REAL NIBID ECONOMIC READOUTS:',
        len(results[0][1]['profile']['readouts'])
    )

    print(
        'REAL NIBID 1974 ECONOMIC READOUTS:',
        len(results[1][1]['profile']['readouts'])
    )

    print('EXACT METRIC CLAIM NAVIGATION: ENABLED')
    print('UNSUPPORTED HISTORICAL VALUES: NOT FABRICATED')
    print('AUTOMATIC ENTITY RECLASSIFICATION: DISABLED')
    print('FINANCIAL AGGREGATION: DISABLED')
    print('SHARED SELECTION AND RAW EVIDENCE: PRESERVED')
    print('PROTECTED DATABASE WRITES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()