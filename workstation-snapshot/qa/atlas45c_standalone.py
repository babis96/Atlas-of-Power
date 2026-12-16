from pathlib import Path
from datetime import datetime
from contextlib import closing
import os,sys,json,sqlite3,hashlib
import subprocess,shutil,importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"b0d75fddafc0b85318940f3b753a59907b875cb1d9ae9f0f55ea2f7d31773294",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"8722a7e60b8f6967269d45c796e8b54171796d9bddb67129bc4681e29edbbf64",
    "web/index.html":"3ede4af4234149aadeff9b28c1e6a6e902aeec8e634a5d44931023dae5837c95",
    "web/style.css":"50bf96f0aaa046b49efe205311fd1d85d0a606dcf3462fefe8c643c08a5018fd"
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

# ATLAS 4.5C ECONOMIC DISCOVERY

from collections import defaultdict, Counter
from fractions import Fraction
from contextlib import closing
from pathlib import Path
import json,sqlite3

_read45b_economic_discovery=read


def d45c_patterns(rows, seed):

    groups=defaultdict(list)

    for r in rows:

        if r['asset']==seed:

            groups[(
                r['day'],
                r['basis'],
                r['scope'],
                r['url'],
                r['locator']
            )].append(r)

    snapshots=[]

    for key,rs in sorted(groups.items()):

        by=defaultdict(list)

        for r in rs:
            by[r['owner']].append(r)

        conflicts=sorted(
            a for a,v in by.items()
            if len({r['bps'] for r in v})!=1
        )

        values={
            a:v[0]['bps']
            for a,v in by.items()
            if a not in conflicts
        }

        total=sum(values.values())

        valid=not conflicts and total<=10000

        snapshots.append(dict(

            day=key[0],

            basis=key[1],

            scope=key[2],

            url=key[3],

            locator=key[4],

            owners=len(by),

            conflicts=conflicts,

            subtotal_bps=total if valid else None,

            reported_square_sum=str(
                Fraction(
                    sum(v*v for v in values.values()),
                    10000
                )
            ) if valid else None,

            complete=False,

            claims=sorted(
                rs,key=lambda r:r['id']
            )
        ))

    owners=defaultdict(list)

    for r in rows:

        if r['asset']==seed:

            owners[r['owner']].append(r)

    recurring=[]
    common=[]

    by_owner=defaultdict(list)

    for r in rows:

        by_owner[r['owner']].append(r)

    for owner,rs in sorted(owners.items()):

        days=sorted({
            r['day'] for r in rs
        })

        if len(days)>1:

            recurring.append(dict(

                owner=owner,

                days=days,

                claims=sorted(
                    rs,key=lambda r:r['id']
                )
            ))

        for r in rs:

            for v in by_owner[owner]:

                if (
                    v['asset']!=seed
                    and v['day']==r['day']
                ):

                    common.append(dict(

                        owner=owner,

                        asset=v['asset'],

                        day=r['day'],

                        left=r,

                        right=v
                    ))

    common.sort(
        key=lambda r:(
            r['day'],
            r['owner'],
            r['asset'],
            r['left']['id'],
            r['right']['id']
        )
    )

    return dict(

        snapshots=snapshots,

        recurring=recurring,

        common=common
    )


def d45c_test():

    def row(i,o,a,d,b,loc='p1'):

        return dict(
            id=i,
            owner=o,
            asset=a,
            day=d,
            bps=b,
            basis='class',
            scope='scope',
            url='doc',
            locator=loc
        )

    rows=[
        row('1','a','s','1964-12-31',5500),
        row('2','b','s','1964-12-31',4500),
        row('3','a','s','1974-12-31',5000),
        row('4','a','x','1964-12-31',2500),
        row('5','b','y','1974-12-31',1000),
        row('6','a','s','1964-12-31',5500)
    ]

    d=d45c_patterns(rows,'s')

    assert len(d['snapshots'])==2

    assert d['snapshots'][0][
        'subtotal_bps'
    ]==10000

    assert d['snapshots'][0][
        'reported_square_sum'
    ]=='5050'

    assert d['snapshots'][0]['owners']==2

    assert not d['snapshots'][0]['complete']

    assert len(d['recurring'])==1

    assert {
        x['asset'] for x in d['common']
    }=={'x'}

    assert d==d45c_patterns(
        list(reversed(rows)),'s'
    )

    x=d45c_patterns(
        rows+[
            row('7','a','s','1964-12-31',5400)
        ],
        's'
    )

    assert (
        x['snapshots'][0]['conflicts']==['a']
        and x['snapshots'][0]['subtotal_bps'] is None
    )

    x=d45c_patterns(
        rows+[
            row('7','c','s','1964-12-31',1)
        ],
        's'
    )

    assert x['snapshots'][0]['subtotal_bps'] is None

    x=d45c_patterns(
        rows+[
            row('7','c','s','1964-12-31',500,'p2')
        ],
        's'
    )

    assert len(x['snapshots'])==3

    assert not d45c_patterns(
        [],'s'
    )['snapshots']

    print('ECONOMIC PATTERN CORE: 12/12 PASS')


def d45c_scope(raw):

    keys=(
        'share_class',
        'basis',
        'denominator',
        'perimeter',
        'accounting_basis',
        'aggregation_scope',
        'share_type',
        'capital_type',
        'currency',
        'unit'
    )

    return json.dumps(

        {
            k:raw.get(k)
            for k in keys
        },

        sort_keys=True,

        ensure_ascii=False
    )


def d45c_evidence(r,raw,decision,pages):

    return dict(

        id=r['id'],

        pk=r['pk'],

        subject=r['subject'],

        object=r['object'],

        subject_label=r['subject_label'],

        object_label=r['object_label'],

        predicate=r['predicate'],

        decision=decision,

        date=raw.get('date') or raw.get('year'),

        end=raw.get('end') or raw.get('end_year'),

        amount=raw.get('amount'),

        value=raw.get('value'),

        unit=raw.get('unit'),

        currency=raw.get('currency'),

        status=(
            raw.get('evidence_status')
            or raw.get('status')
            or ''
        ),

        url=r['url'],

        locator=r['locator'],

        pages=pages.get(r['id'],[])
    )


def d45c_query(c,e,t,decisions,p):

    import atlas_ownership as ownership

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

    review=p.get('review','')

    if review not in ('','accepted'):

        raise ValueError('Unknown review filter')

    offset=max(0,int(p.get('offset','0')))

    pages=d45_pages(e,t)

    counters=Counter()

    def permitted(cid):

        decision=decisions.get(
            cid,'unreviewed'
        )

        return (

            decision not in (
                'rejected','contested'
            )

            and (
                review!='accepted'
                or decision=='accepted'
            )
        )

    interests={}

    for r in c.execute('''

        SELECT r.claim_id,t.basis,t.bps

        FROM relation r

        JOIN interest t
            ON t.id=r.id

        WHERE t.kind='equity'

    '''):

        interests[r[0]]=(r[1],r[2])

    sql=DOSSIER_SQL.replace(

        'WHERE c.subject=? OR c.object=?',

        'WHERE c.id IN ('
        'SELECT r.claim_id FROM relation r '
        'JOIN interest t ON t.id=r.id '
        "WHERE t.kind='equity')"
    )

    assert sql!=DOSSIER_SQL

    equity=[]

    for r in c.execute(sql):

        cid=r['id']

        raw=json.loads(r['raw'])

        counters['canonical_interest_claims']+=1

        if (
            not permitted(cid)
            or r['polarity']!=1
            or not r['object']
            or r['subject']==r['object']
            or ownership.classify(r,raw)!=('equity',1)
            or not r['url']
            or not r['locator']
            or raw.get('graph_eligible') is False
        ):

            counters['excluded_interest_claims']+=1

            continue

        period=t36_period(raw,False)

        if (
            period['kind']!='point'
            or period['start'][0]!=period['start'][1]
        ):

            counters['no_exact_snapshot_date']+=1

            continue

        day=period['start'][0]

        if window and not window[0]<=day<=window[1]:

            counters['outside_window']+=1

            continue

        basis,bps=interests[cid]

        if not (
            isinstance(basis,str)
            and basis
            and type(bps) is int
            and 0<=bps<=10000
        ):

            counters['invalid_basis_or_percentage']+=1

            continue

        item=d45c_evidence(

            r,raw,

            decisions.get(cid,'unreviewed'),

            pages
        )

        item.update(

            owner=r['subject'],

            asset=r['object'],

            day=T36Date.fromordinal(day).isoformat(),

            bps=bps,

            basis=basis,

            scope=d45c_scope(raw)
        )

        equity.append(item)

    equity.sort(key=lambda r:r['id'])

    # Do not silently turn a zero reported stake into
    # a positive common-owner relationship.

    positive=[
        r for r in equity
        if r['bps']>0
    ]

    raw=d45c_patterns(equity,eid)

    positive_patterns=d45c_patterns(
        positive,eid
    )

    raw['recurring']=positive_patterns['recurring']

    raw['common']=positive_patterns['common']

    holdings=[
        r for r in equity
        if r['owner']==eid
    ]

    finance=defaultdict(list)

    for r in c.execute(
        DOSSIER_SQL,(eid,eid)
    ):

        if (
            r['record_kind']!='relation'
            or r['polarity']!=1
            or not r['object']
            or r['subject']==r['object']
            or not permitted(r['id'])
        ):

            continue

        original=json.loads(r['raw'])

        if original.get('graph_eligible') is False:
            continue

        if dossier_category(
            r,ownership,original
        )!='finance':

            continue

        period=t36_period(
            original,t36_role(r,original)
        )

        if not t36_match(period,window):

            continue

        direction=(
            'outgoing'
            if r['subject']==eid
            else 'incoming'
        )

        peer=(
            r['object']
            if direction=='outgoing'
            else r['subject']
        )

        stage=econ_stage(r)

        item=d45c_evidence(

            r,original,

            decisions.get(r['id'],'unreviewed'),

            pages
        )

        item['stage']=stage
        item['period']=period

        finance[(
            peer,
            direction,
            r['predicate'],
            stage
        )].append(item)

    financial=[]

    for key,rs in sorted(finance.items()):

        financial.append(dict(

            peer=key[0],

            direction=key[1],

            predicate=key[2],

            stage=key[3],

            claim_count=len(rs),

            claims=sorted(
                rs,key=lambda r:r['id']
            )
        ))

    financial.sort(
        key=lambda r:(
            -r['claim_count'],
            r['peer'],
            r['direction'],
            r['predicate'],
            r['stage']
        )
    )

    definition=dict(
        id=eid,
        when=when,
        review=review
    )

    fingerprint=cube_digest(dict(

        method='4.5C',

        definition=definition,

        patterns=raw,

        holdings=holdings,

        finance=financial,

        exclusions=dict(counters)
    ))

    totals=dict(

        snapshots=len(raw['snapshots']),

        recurring=len(raw['recurring']),

        common_claim_pairs=len(raw['common']),

        holdings=len(holdings),

        financing_groups=len(financial),

        financing_claims=sum(
            r['claim_count']
            for r in financial
        ),

        eligible_interest_claims=len(equity),

        equity_claims_adjacent=sum(
            eid in (r['owner'],r['asset'])
            for r in equity
        )
    )

    # Keep full group counts, but bound the
    # displayed evidence in each response.

    def pack(row,field=None):

        item=dict(row)

        if field:

            item[field]=info(
                c,row[field]
            )

        if 'claims' in row:

            item['claim_total']=len(row['claims'])

            item['claims']=row['claims'][:25]

        return item

    return dict(

        method='4.5C',

        seed=seed,

        definition=definition,

        totals=totals,

        coverage=dict(counters),

        snapshots=[
            pack(r)
            for r in raw['snapshots'][offset:offset+20]
        ],

        recurring=[
            pack(r,'owner')
            for r in raw['recurring'][offset:offset+20]
        ],

        common=[
            dict(
                r,
                owner=info(c,r['owner']),
                asset=info(c,r['asset'])
            )
            for r in raw['common'][offset:offset+20]
        ],

        holdings=holdings[offset:offset+20],

        finance=[
            pack(r,'peer')
            for r in financial[offset:offset+20]
        ],

        fingerprint=fingerprint,

        offset=offset,

        historical_verification=False,

        ownership_continuity_inferred=False,

        control_inferred=False,

        concentration_certified_complete=False,

        financial_amounts_aggregated=False,

        source_independence_verified=False,

        identity_merges=False
    )


def read(data,p):

    if p.get('mode')!='economic_discovery':

        return _read45b_economic_discovery(data,p)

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

        return d45c_query(

            c,e,t,

            ownership.latest(rc),

            p
        )

"""

JS=r'''

/* ATLAS 4.5C ECONOMIC DISCOVERY */

const AG45C=(()=>{

 const E=(tag,text=null,cls='')=>{

    const el=document.createElement(tag);

    if(text!==null)
        el.textContent=String(text);

    if(cls)el.className=cls;

    return el;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function link(n){

    return B(
        n.label,
        ()=>AG30.open(n.id)
    );
 }

 function evidence(r){

    const box=E(
        'div',null,'a45-evidence'
    );

    box.dataset.claimId=r.id;

    box.append(

        E('strong',

            r.subject_label+' → '+

            r.object_label),

        E('p',

            r.predicate+' · '+r.decision),

        E('p',

            String(r.date??'Άγνωστη ημερομηνία')+

            (r.end?' — '+r.end:'')),

        E('small',

            r.locator||'Χωρίς εντοπιστή')
    );

    if(r.bps!=null){

        box.append(
            E('p',
                'Αναφερόμενο ποσοστό: '+r.bps/100+'%')
        );
    }

    if(r.amount!=null){

        box.append(
            E('p',

                'Αρχικό ποσό: '+

                String(r.amount)+' '+

                String(r.unit??'Άγνωστη μονάδα'))
        );
    }

    if(r.value!=null){

        box.append(
            E('p',

                'Αρχική τιμή: '+

                String(r.value)+' '+

                String(r.unit??'Άγνωστη μονάδα'))
        );
    }

    if(r.status){

        box.append(
            E('small',
                'Κατάσταση πηγής: '+r.status)
        );
    }

    if(r.pk!=null){

        box.append(
            B('Αρχική εγγραφή',()=>detail(r.pk))
        );
    }

    if(/^https?:\/\//i.test(r.url||'')){

        box.append(urlLink(r.url));
    }

    for(const p of r.pages||[]){

        box.append(
            B(

                'Υποψήφια σελίδα '+p.page,

                ()=>AG44.open(
                    p.sha256,p.page
                )
            )
        );
    }

    return box;
 }

 function claims(host,row){

    for(const r of row.claims||[]){

        host.append(evidence(r));
    }

    if(row.claim_total>row.claims.length){

        host.append(E(
            'small',

            'Εμφανίζονται '+row.claims.length+

            ' από '+row.claim_total+' ισχυρισμούς.'
        ));
    }
 }

 function section(title,count){

    const box=E('details',null,'a45c-section');

    box.append(
        E('summary',title+' ('+count+')')
    );

    if(!count){

        box.append(E(
            'p',

            'Δεν βρέθηκαν εγγραφές στο επιλεγμένο εύρος. '+

            'Αυτό δεν αποδεικνύει ιστορική απουσία.',

            'a40-muted'
        ));
    }

    return box;
 }

 function mount(host,n){

    const box=E('details',null,'a45c');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45c-when';

    when.placeholder=
        'Προαιρετικό έτος, μήνας ή ημερομηνία';

    const review=E('select');

    review.append(

        new Option(
            'Μη απορριφθέντες / μη αμφισβητούμενοι',''),

        new Option('Μόνο αποδεκτοί','accepted')
    );

    review.className='a45c-review';

    const output=E('div',null,'a45c-output');

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Οικονομική ανάλυση…')
        );

        try{

            const d=await api(

                'knowledge?'+new URLSearchParams({

                    mode:'economic_discovery',

                    id:n.id,

                    when:when.value.trim(),

                    review:review.value,

                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',

                    'Αναφερόμενα οικονομικά πρότυπα, όχι '+

                    'πιστοποιημένος εταιρικός έλεγχος. '+

                    'Δεν αθροίζονται διαφορετικές μονάδες '+

                    'ή χρηματοδοτικά στάδια.',

                    'a42-warning')
            );

            const metrics=E(
                'div',null,'a45c-metrics'
            );

            const values=[

                ['Μετοχικά στιγμιότυπα',d.totals.snapshots],

                ['Επαναλαμβανόμενοι μέτοχοι',
                    d.totals.recurring],

                ['Ζεύγη αναφορών κοινού μετόχου',
                    d.totals.common_claim_pairs],

                ['Οικονομικοί ισχυρισμοί',
                    d.totals.financing_claims]
            ];

            for(const [label,value] of values){

                const card=E('article');

                card.append(

                    E('strong',value),

                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(metrics);

            const s=section(
                'Μετοχική σύνθεση ανά πηγή',
                d.totals.snapshots
            );

            for(const r of d.snapshots){

                const card=E(
                    'details',null,'a45c-snapshot'
                );

                card.append(

                    E('summary',

                        r.day+' · '+r.owners+

                        ' καταχωρισμένοι μέτοχοι'),

                    E('p',

                        r.subtotal_bps===null

                        ?'Μη υπολογίσιμο άθροισμα.'

                        :'Αναφερόμενο υποσύνολο: '+

                          r.subtotal_bps/100+'%'),

                    E('p',

                        'Μερικό άθροισμα τετραγώνων ποσοστών: '+

                        (r.reported_square_sum??'Άγνωστο')),

                    E('p',

                        'Η πληρότητα του παρονομαστή '+

                        'δεν έχει πιστοποιηθεί.'),

                    E('small',r.locator),

                    E('pre',r.basis),

                    E('pre',r.scope)
                );

                if(r.conflicts.length){

                    card.append(E(

                        'p',

                        r.conflicts.length+

                        ' αντικρουόμενες εγγραφές μετόχων.',

                        'a42-warning'
                    ));
                }

                claims(card,r);

                s.append(card);
            }

            output.append(s);

            const recurrent=section(

                'Επαναλαμβανόμενες μετοχικές αναφορές',

                d.totals.recurring
            );

            for(const r of d.recurring){

                const card=E(
                    'details',null,'a45c-recurring'
                );

                card.append(

                    E('summary',

                        r.owner.label+' · '+

                        r.days.length+' ημερομηνίες'),

                    link(r.owner),

                    E('p',r.days.join(' · ')),

                    E('small',

                        'Δεν υποτίθεται αδιάλειπτη κατοχή '+

                        'μεταξύ των καταγραφών.')
                );

                claims(card,r);

                recurrent.append(card);
            }

            output.append(recurrent);

            const common=section(

                'Κοινός μέτοχος σε ίδια ημερομηνία',

                d.totals.common_claim_pairs
            );

            for(const r of d.common){

                const card=E('details');

                card.append(

                    E('summary',

                        r.asset.label+' μέσω '+

                        r.owner.label),

                    E('p',r.day),

                    link(r.owner),

                    link(r.asset),

                    E('small',

                        'Δύο αναφορές συμμετοχής. '+

                        'Δεν αποδεικνύουν κοινό έλεγχο.'),

                    evidence(r.left),

                    evidence(r.right)
                );

                common.append(card);
            }

            output.append(common);

            const portfolio=section(

                'Αναφερόμενες συμμετοχές της οντότητας',

                d.totals.holdings
            );

            for(const r of d.holdings){

                portfolio.append(evidence(r));
            }

            output.append(portfolio);

            const f=section(

                'Οικονομικές σχέσεις ανά αντισυμβαλλόμενο',

                d.totals.financing_groups
            );

            for(const r of d.finance){

                const card=E(
                    'details',null,'a45c-finance'
                );

                card.append(

                    E('summary',

                        r.peer.label+' · '+

                        r.claim_count+' ισχυρισμοί'),

                    link(r.peer),

                    E('p',

                        r.predicate+' · '+r.stage),

                    E('small',

                        'Κατεύθυνση καταχώρισης: '+

                        r.direction+
                        '. Όχι συμπέρασμα για ροή χρήματος.')
                );

                claims(card,r);

                f.append(card);
            }

            output.append(f);

            const prev=B('←',()=>{

                offset=Math.max(0,offset-20);

                return run();
            });

            const next=B('→',()=>{

                offset+=20;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+20>=Math.max(

                d.totals.snapshots,

                d.totals.recurring,

                d.totals.common_claim_pairs,

                d.totals.holdings,

                d.totals.financing_groups
            );

            output.append(

                prev,

                next,

                E('p',

                    'SHA-256 ανάλυσης: '+

                    d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.snapshots=String(
                d.totals.snapshots
            );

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

        output.replaceChildren(
            E('p','Εκτέλεσε νέα οικονομική ανάλυση.')
        );
    }

    when.addEventListener('input',invalidate);

    review.addEventListener('change',invalidate);

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        when,

        review,

        B(

            'Ανακάλυψη οικονομικών προτύπων',

            ()=>{

                offset=0;

                return run();
            },

            'a45c-run a40-primary'
        )
    );

    box.append(

        E('summary','Οικονομική ανακάλυψη'),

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

/* ATLAS 4.5C ECONOMIC DISCOVERY */

.a45c{
    margin:15px 0;
    padding:16px;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:9px;
    color:#1d302d;
    overflow-wrap:anywhere;
}

.a45c summary{
    cursor:pointer;
    font-weight:600;
}

.a45c-metrics{
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(140px,1fr));
    gap:10px;
    margin:15px 0;
}

.a45c-metrics article{
    display:grid;
    gap:7px;
    padding:14px;
    border:1px solid #d6ded5;
    background:#f4f4ee;
    border-radius:6px;
}

.a45c-metrics strong{
    font-family:Georgia,serif;
    font-size:26px;
    color:#185a4c;
}

.a45c-section{
    padding:12px;
    margin:10px 0;
    border:1px solid #d6ded5;
    border-radius:6px;
}

.a45c-section>details{
    padding:12px;
    margin:9px 0;
    background:white;
    border-left:3px solid #185a4c;
}

.a45c pre{
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    font-size:12px;
}

.a45c small{
    display:block;
    margin:7px 0;
}
'''

def sha(blob):

    return hashlib.sha256(blob).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas45b_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlas45b_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='4.5B'

    assert baseline['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(

        'atlas45b_permanent_qa',path
    )

    q45b=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q45b)

    q45,modules,_=q45b.load_qa()

    print('PERMANENT 4.5B QA: VERIFIED')

    return q45b,q45,modules,baseline


def real_qa(k,data):

    p=dict(

        mode='economic_discovery',

        id=NIBID
    )

    d=k.read(data,p)

    assert k.read(data,p)==d

    assert d['totals']['snapshots']>0

    assert d['totals']['eligible_interest_claims']>0

    assert d['totals']['eligible_interest_claims']<=54

    assert d['totals']['recurring']>0

    assert not d['control_inferred']

    assert not d['financial_amounts_aggregated']

    assert not d['concentration_certified_complete']

    later=k.read(data,{

        **p,'offset':'20'
    })

    assert later['fingerprint']==d['fingerprint']

    accepted=k.read(data,{

        **p,'review':'accepted'
    })

    assert accepted['totals']['snapshots']==0

    assert accepted['totals']['financing_claims']==0

    y64=k.read(data,{

        **p,'when':'1964'
    })

    assert all(

        r['day'].startswith('1964-')

        for r in y64['snapshots']
    )

    assert y64['totals']['snapshots']>0

    peer=k.read(data,{

        **p,'id':PEER
    })

    assert peer['totals']['holdings']>0

    with closing(
        sqlite3.connect(
            (data/k.DBNAME).resolve().as_uri()+'?mode=ro',
            uri=True
        )
    ) as c:

        for row in d['snapshots']:

            assert not row['complete']

            for r in row['claims']:

                x=c.execute('''

                    SELECT c.subject,c.object,t.bps

                    FROM claim c

                    JOIN relation rel
                        ON rel.claim_id=c.id

                    JOIN interest t
                        ON t.id=rel.id

                    WHERE c.id=?

                ''',(r['id'],)).fetchone()

                assert x==(

                    r['owner'],

                    r['asset'],

                    r['bps']
                )

                assert r['asset']==NIBID

        for group in d['finance']:

            for r in group['claims']:

                row=c.execute('''

                    SELECT subject,object

                    FROM claim WHERE id=?

                ''',(r['id'],)).fetchone()

                assert row is not None

                assert set(row)=={

                    NIBID,group['peer']['id']
                }

    print('REAL ECONOMIC CLAIM PROVENANCE: PASS')

    print('REPRODUCIBILITY AND PAGINATION: PASS')

    print('EXACT DATE FILTER: PASS')

    print('ACCEPTED ONLY FILTER: PASS')

    print('SECOND ENTITY PORTFOLIO: PASS')

    for label,result in (

        ('NIBID',d),

        ('NIBID 1964',y64),

        ('BANQUE LAMBERT',peer)
    ):

        print(

            'REAL ECONOMIC DISCOVERY '+label+':',

            json.dumps({

                'totals':result['totals'],

                'coverage':result['coverage'],

                'fingerprint':result['fingerprint']

            },ensure_ascii=False)
        )

    print(

        'REAL SNAPSHOT SUBTOTALS:',

        json.dumps([{

            'date':r['day'],

            'owners':r['owners'],

            'subtotal_bps':r['subtotal_bps'],

            'reported_square_sum':
                r['reported_square_sum'],

            'complete':r['complete']

        } for r in d['snapshots']])
    )

    print(

        'RECURRING SHAREHOLDER CANDIDATES:',

        json.dumps([{

            'owner':r['owner']['label'],

            'days':r['days']

        } for r in d['recurring']],

        ensure_ascii=False)
    )

    return d,y64,peer


def prepare_browser(q45b,q45,modules):

    q44b,q44,q43,q42,q,m=modules

    q45b.prepare_browser(q45,modules)

    previous=q.qa_namespace['run_browser']

    def run45c(c):

        previous(c)

        print(
            '=== ATLAS 4.5C ECONOMIC BROWSER QA ==='
        )

        c.ev(

            "(async()=>{await AG30.open("+

            json.dumps(NIBID)+

            ");return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.a45c')"

            "?.dataset.entityId==="+

            json.dumps(NIBID),

            'ECONOMIC DISCOVERY EXACT PROFILE'
        )

        q.click(c,'.a45c > summary')

        d=q.get({

            'mode':'economic_discovery',

            'id':NIBID
        })

        q.wait(

            c,

            "document.querySelector('.a45c')"

            "?.dataset.fingerprint==="+

            json.dumps(d['fingerprint']),

            'REAL ECONOMIC DISCOVERY RESULTS'
        )

        assert c.ev(

            "document.querySelectorAll("

            "'.a45c-metrics article').length"

        )==4

        assert c.ev(

            "document.querySelectorAll("

            "'.a45c-snapshot').length"

        )==len(d['snapshots'])

        assert c.ev(

            "document.querySelector("

            "'.a45c-snapshot .a45-evidence')"

            ".dataset.claimId"

        )==d['snapshots'][0]['claims'][0]['id']

        print('EXACT ECONOMIC EVIDENCE DISPLAY: PASS')

        c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.a45c-when'
                );

                e.value='1964';

                e.dispatchEvent(
                    new Event('input')
                );

                return true;
            })()

        """)

        assert c.ev(

            "document.querySelector('.a45c')"

            ".dataset.ready"

        )=='false'

        q.click(c,'.a45c-run')

        result=q.get({

            'mode':'economic_discovery',

            'id':NIBID,

            'when':'1964'
        })

        q.wait(

            c,

            "document.querySelector('.a45c')"

            "?.dataset.fingerprint==="+

            json.dumps(result['fingerprint']),

            'ECONOMIC DATE FILTER'
        )

        assert c.ev(

            "Number(document.querySelector("

            "'.a45c').dataset.snapshots)"

        )==result['totals']['snapshots']

        c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.a45c-review'
                );

                e.value='accepted';

                e.dispatchEvent(
                    new Event('change')
                );

                return true;
            })()

        """)

        q.click(c,'.a45c-run')

        accepted=q.get({

            'mode':'economic_discovery',

            'id':NIBID,

            'when':'1964',

            'review':'accepted'
        })

        q.wait(

            c,

            "document.querySelector('.a45c')"

            "?.dataset.fingerprint==="+

            json.dumps(accepted['fingerprint']),

            'ACCEPTED ONLY ECONOMIC DISPLAY'
        )

        assert accepted['totals']['snapshots']==0

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print('ATLAS 4.5C BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run45c


def verify_only():

    import atlas_knowledge as k

    q45b,q45,modules,baseline=load_qa()

    q44b,q44,q43,q42,q,m=modules

    manifest=json.loads(

        (ROOT/'qa'/'atlas45c_manifest.json')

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

    k.d45c_test()

    d,y64,peer=real_qa(k,ROOT/'data')

    assert q.get({

        'mode':'economic_discovery',

        'id':NIBID

    })==d

    prepare_browser(q45b,q45,modules)

    q.browser_qa()

    print('STANDALONE ATLAS 4.5C QA: PASS')


def main():

    print(
        '=== ATLAS 4.5C ECONOMIC DISCOVERY ENGINE ==='
    )

    q45b,q45,modules,baseline=load_qa()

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
        },

        temporal_discovery={
            'mode':'temporal_discovery',
            'id':NIBID
        },

        temporal_discovery_1964={
            'mode':'temporal_discovery',
            'id':NIBID,
            'when':'1964'
        },

        temporal_discovery_1974={
            'mode':'temporal_discovery',
            'id':NIBID,
            'when':'1974'
        }
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['temporal_discovery']==baseline[
        'temporal_all_time'
    ]

    assert before['temporal_discovery_1964']==baseline[
        'temporal_1964'
    ]

    assert before['temporal_discovery_1974']==baseline[
        'temporal_1974'
    ]

    assert before['temporal_discovery']['path_total']==126

    assert before['temporal_discovery']['examined']==1155

    assert before['stats']['canonical']['interest']==54

    print('CERTIFIED 4.5B LIVE BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas45c_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(

        compile(

            knowledge,

            'atlas45c_candidate.py',

            'exec'
        ),

        k.__dict__
    )

    k.d45c_test()

    offline,y64,peer=real_qa(k,data)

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

        'AG45B.mount(panel,n);',

        'AG45B.mount(panel,n);\n'

        '    AG45C.mount(panel,n);'
    )

    html=q43.once(

        originals['web/index.html']
        .decode('utf-8-sig'),

        'Research workstation / Temporal Discovery 4.5B',

        'Research workstation / Economic Discovery 4.5C'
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

    candidate=backup/'candidate45c.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(

        [node,'--check',str(candidate)],

        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlas45c_standalone.py'

    manifest_path=ROOT/'qa'/'atlas45c_manifest.json'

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

        for p,result in (

            ({

                'mode':'economic_discovery',

                'id':NIBID

            },offline),

            ({

                'mode':'economic_discovery',

                'id':NIBID,

                'when':'1964'

            },y64),

            ({

                'mode':'economic_discovery',

                'id':PEER

            },peer)
        ):

            assert q.get(p)==result

        print('LIVE/OFFLINE ECONOMIC DISCOVERY: PASS')

        regression()

        prepare_browser(q45b,q45,modules)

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

            version='4.5C',

            source_hashes={
                name:sha(
                    (ROOT/name).read_bytes()
                )
                for name in EXPECTED
            },

            database_hashes=baseline[
                'database_hashes'
            ],

            real_economic_discovery=offline,

            real_economic_1964=y64,

            real_peer_portfolio=peer,

            historical_verification=False,

            control_inferred=False,

            ownership_continuity_inferred=False,

            financial_amounts_aggregated=False,

            concentration_certified_complete=False,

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

        print('PERMANENT 4.5C QA:',permanent)

        print('PERMANENT ECONOMIC MANIFEST: PASS')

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

                tests['temporal_discovery']

            )==before['temporal_discovery']

            assert q.get(

                tests['integrated']

            )==before['integrated']

            print('CERTIFIED ATLAS 4.5B RESTORED: PASS')

        raise

    print('ATLAS 4.5C: CERTIFIED')

    print(

        'REAL ECONOMIC PATTERNS:',

        json.dumps(offline['totals'])
    )

    print('SOURCE-SCOPED SHAREHOLDING SNAPSHOTS: ENABLED')

    print('RECURRING SHAREHOLDER DISCOVERY: ENABLED')

    print('SAME-DATE COMMON SHAREHOLDER DISCOVERY: ENABLED')

    print('REPORTED PORTFOLIO DISCOVERY: ENABLED')

    print('FINANCIAL COUNTERPARTY GROUPING: ENABLED')

    print('EXACT BASIS POINT ARITHMETIC: ENABLED')

    print('CONFLICTING SHARE DETECTION: ENABLED')

    print('UNVERIFIED CONCENTRATION COMPLETENESS: PRESERVED')

    print('AUTOMATIC OWNERSHIP CONTINUITY: DISABLED')

    print('AUTOMATIC COMPANY CONTROL INFERENCE: DISABLED')

    print('FINANCIAL AMOUNT AGGREGATION: DISABLED')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('PROTECTED DATABASE WRITES: 0')

    print('TB150 UX CONTRACT REFERENCE: REGISTERED')

    print('FULL TB150 UX IMPLEMENTATION: PENDING')

    print('PERMANENT INDEPENDENT QA: ENABLED')

    print('DOWNLOADS: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()