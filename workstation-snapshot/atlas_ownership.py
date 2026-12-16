
import json, re, sqlite3, unicodedata
from collections import defaultdict, Counter, deque
from decimal import Decimal, InvalidOperation
from pathlib import Path
from contextlib import closing

RULES={}

def norm(s):
    s=unicodedata.normalize('NFD',str(s or ''))

    s=''.join(
        c for c in s
        if not unicodedata.category(c).startswith('M')
    )

    return ' '.join(
        re.findall(r'[^\W_]+',s.casefold())
    )

for kind,forward,backward in [

    (
        'ownership',
        (
            'owns','owned','owner_of',
            'is_owner_of','ownership_of',
            'κατέχει','ιδιοκτήτης του',
            'ιδιοκτήτης της'
        ),
        (
            'owned_by','is_owned_by',
            'has_owner','ανήκει στον',
            'ανήκει στην'
        )
    ),

    (
        'equity',
        (
            'shareholder_of','shareholder_in',
            'shareholding_in','holds_shares_in',
            'holds_stake_in','equity_stake_in',
            'stake_in','majority_shareholder_of',
            'minority_shareholder_of',
            'owns_shares_in','μέτοχος της',
            'μέτοχος του',
            'μετοχική συμμετοχή σε'
        ),
        (
            'has_shareholder',
            'majority_owned_by',
            'minority_owned_by'
        )
    ),

    (
        'beneficial',
        ('beneficial_owner_of',),
        ('has_beneficial_owner',)
    ),

    (
        'corporate',
        ('parent_company_of','has_subsidiary'),
        (
            'subsidiary_of','is_subsidiary_of',
            'has_parent_company'
        )
    )

]:

    for direction,terms in (
        (1,forward),(-1,backward)
    ):

        for p in terms:
            RULES[norm(p)]=(kind,direction)


def percent(raw):

    if (
        str(raw.get('unit','')).strip()!='%'
        and norm(raw.get('unit')) not in {
            'percent','percentage',
            'ποσοστο','percent ownership'
        }
    ):
        return None

    vals=[]

    for field in ('value','amount'):

        v=raw.get(field)

        if v is None or v=='':
            continue

        if isinstance(v,bool):
            return None

        try:
            d=Decimal(str(v))
        except (InvalidOperation,ValueError):
            return None

        if not d.is_finite() or not 0<=d<=100:
            return None

        vals.append(d)

    if not vals or any(x!=vals[0] for x in vals):
        return None

    return format(vals[0],'f')


def classify(row,raw):

    if (
        row['record_kind']!='relation'
        or row['polarity']!=1
        or not row['object']
        or row['subject']==row['object']
        or raw.get('graph_eligible') is False
    ):
        return None

    rule=RULES.get(norm(row['predicate']))

    if not rule:
        return None

    for field in (
        'action','predicate','evidence_status'
    ):

        text=norm(raw.get(field))

        if (
            text in RULES
            and RULES[text]!=rule
        ):
            return None

        if re.search(
            r'\b(not|denied|proposed|requested|rejected|alleged|possible|suspected)\b'
            r'|δεν |πιθαν|φερομεν|προτεινομ',
            text
        ):
            return None

    return rule


def year(v):

    m=re.fullmatch(
        r'(\d{4})(?:-\d{2}(?:-\d{2})?)?',
        str(v or '').strip()
    )

    return (
        int(m[1])
        if m and 1<=int(m[1])<=9999
        else None
    )


def period(raw):

    start=year(
        raw.get('date') or raw.get('year')
    )

    end=year(
        raw.get('end') or raw.get('end_year')
    )

    return start,end


def at_year(raw,y):

    if y is None:
        return True

    a,b=period(raw)

    if a is None:
        return False

    if b is not None and b<a:
        return False

    return a<=y<=b if b is not None else a==y


def latest(rc):

    return dict(rc.execute("""
        SELECT r.claim_id,r.decision
        FROM claim_review r
        JOIN (
            SELECT claim_id,max(seq) AS seq
            FROM claim_review
            GROUP BY claim_id
        ) s ON r.seq=s.seq
    """))


def info(c,eid):

    r=c.execute("""
        SELECT e.id,e.kind,e.label,o.namespace
        FROM entity e
        JOIN entity_origin o ON o.entity_id=e.id
        WHERE e.id=?
    """,(eid,)).fetchone()

    return dict(r) if r else None


SELECT="""
    SELECT c.id,c.subject,c.object,c.predicate,
           c.polarity,i.record_kind,i.pk,i.raw,
           i.url,i.locator,i.collection
    FROM claim c
    JOIN import_record i ON i.claim_id=c.id
"""


def explore(
    c,decisions,eid,
    depth=1,category='',
    accepted=False,y=None,cap=60
):

    c.row_factory=sqlite3.Row

    seed=info(c,eid)

    if not seed:
        return {
            'node':None,
            'incoming':[],
            'outgoing':[],
            'truncated':False,
            'direct':{
                'incoming':0,'outgoing':0
            }
        }

    depth=max(1,min(3,int(depth)))

    clipped=False
    cached={}

    def adjacent(node,side):

        ck=(node,side)

        if ck in cached:
            return cached[ck]

        groups=defaultdict(list)

        rows=c.execute(
            SELECT+
            ' WHERE c.subject=? OR c.object=?'
            ' ORDER BY c.id',
            (node,node)
        )

        for row in rows:

            raw=json.loads(row['raw'])

            rule=classify(row,raw)

            if not rule:
                continue

            kind,direction=rule

            if category and kind!=category:
                continue

            state=decisions.get(
                row['id'],'unreviewed'
            )

            if state in {'rejected','contested'}:
                continue

            if accepted and state!='accepted':
                continue

            if not at_year(raw,y):
                continue

            owner,asset=(
                (row['subject'],row['object'])
                if direction==1 else
                (row['object'],row['subject'])
            )

            if side=='outgoing' and owner==node:
                peer=asset

            elif side=='incoming' and asset==node:
                peer=owner

            else:
                continue

            groups[peer].append({

                'id':row['id'],
                'predicate':row['predicate'],
                'kind':kind,
                'decision':state,

                'percent':(
                    percent(raw)
                    if kind in {
                        'ownership','equity','beneficial'
                    }
                    else None
                ),

                'date':(
                    raw.get('date') or raw.get('year')
                ),

                'end':(
                    raw.get('end') or raw.get('end_year')
                ),

                'pk':row['pk'],
                'url':row['url'],
                'locator':row['locator'],
                'collection':row['collection'],
                'limit':raw.get('limit'),
                'amount':raw.get('amount'),
                'unit':raw.get('unit'),
                'share_class':raw.get('share_class'),
                'summary':raw.get('summary'),
                'evidence_status':raw.get('evidence_status'),
                'identity_status':raw.get('identity_status')
            })

        items=[]

        for peer,claims in groups.items():

            n=info(c,peer)

            if n:

                items.append({
                    'node':n,
                    'claims':claims[:8],
                    'claim_count':len(claims),
                    'kinds':sorted({
                        r['kind'] for r in claims
                    })
                })

        items.sort(
            key=lambda t:(
                t['node']['label'].casefold(),
                t['node']['id']
            )
        )

        cached[ck]=items

        return items

    def walk(side):

        nonlocal clipped

        paths=[]

        queue=deque([
            (eid,{eid},[])
        ])

        while queue:

            node,visited,steps=queue.popleft()

            if len(steps)>=depth:
                continue

            for edge in adjacent(node,side):

                peer=edge['node']['id']

                if peer in visited:
                    continue

                if len(paths)>=cap:

                    clipped=True
                    return paths

                path=steps+[edge]

                paths.append(path)

                if len(path)<depth:

                    queue.append((
                        peer,
                        visited|{peer},
                        path
                    ))

        return paths

    direct={
        s:len(adjacent(eid,s))
        for s in ('incoming','outgoing')
    }

    incoming=walk('incoming')
    outgoing=walk('outgoing')

    return {
        'node':seed,
        'incoming':incoming,
        'outgoing':outgoing,
        'truncated':clipped,
        'direct':direct
    }


def readonly(path):

    c=sqlite3.connect(
        Path(path).resolve().as_uri()+'?mode=ro',
        uri=True,timeout=15
    )

    c.row_factory=sqlite3.Row
    c.execute('PRAGMA query_only=ON')

    return c


def read(data,p):

    import atlas_knowledge as k

    eid=p.get('id') or k.register_id({
        'id':p.get('node',''),
        'kind':p.get('kind',''),
        'label':p.get('label','')
    })

    y=year(p.get('year'))

    if p.get('year') and y is None:
        raise ValueError('Invalid year')

    category=p.get('category','')

    if category not in {
        '',
        'ownership',
        'equity',
        'beneficial',
        'corporate'
    }:
        raise ValueError('Invalid category')

    with closing(
        readonly(Path(data)/k.DBNAME)
    ) as c:

        with closing(
            readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return explore(
                c,
                latest(rc),
                eid,
                int(p.get('depth',1)),
                category,
                p.get('accepted')=='1',
                y
            )


# ATLAS REAL OWNERSHIP CALIBRATION 3.0.6.2

_original_classify=classify
_original_percent=percent
_original_read=read

REPORTED_RULES={
    'reported_shareholding':(
        'equity','observed_shareholding'
    ),
    'reported_equity_holding':(
        'equity','reported_equity_observation'
    ),
    'reported_subsidiary':(
        'corporate','reported_equity_observation'
    )
}

def classify(row,raw):

    rule=REPORTED_RULES.get(row['predicate'])

    if rule is None:
        return _original_classify(row,raw)

    category,evidence=rule

    if (
        row['record_kind']!='relation'
        or row['collection']!='pilot'
        or row['polarity']!=1
        or not row['object']
        or row['subject']==row['object']
        or raw.get('graph_eligible') is False
        or raw.get('evidence_status')!=evidence
        or raw.get('predicate')!=row['predicate']
        or not row['url']
        or not row['locator']
    ):
        return None

    if raw.get('graph_endpoints') not in {
        'curated_institutional_labels',
        'scoped_person_to_institution'
    }:
        return None

    if raw.get('aggregation_scope') not in (
        None,''
    ):
        return None

    if any(
        raw.get(k) is not None
        for k in (
            'company_count','sector','portfolio_id'
        )
    ):
        return None

    for field in ('subject','object'):

        label=raw.get(field)

        if not isinstance(label,str) or not label.strip():
            return None

        if re.search(
            r'\b(aggregate|sector|unnamed|unspecified|unknown|subtotal)\b'
            r'|κλαδικο συνολο|ανωνυμοι|μη κατονομαζ',
            norm(label)
        ):
            return None

    return category,1


def explicit_decimal(value):

    if value is None or value=='' or isinstance(value,bool):
        return None

    try:
        d=Decimal(str(value).strip().rstrip('%'))
    except (InvalidOperation,ValueError):
        return None

    if not d.is_finite() or not 0<=d<=100:
        return None

    return d


def percent(raw):

    if raw.get('predicate') not in REPORTED_RULES:
        return _original_percent(raw)

    if 'share_percent' not in raw:
        return _original_percent(raw)

    value=explicit_decimal(
        raw.get('share_percent')
    )

    if value is None:
        return None

    original=_original_percent(raw)

    if original is not None:
        if Decimal(original)!=value:
            return None

    return format(value,'f')


def read(data,p):

    result=_original_read(data,p)

    result['alternatives']=[]

    node=result.get('node')

    if not node:
        return result

    import atlas_knowledge as k

    with closing(
        readonly(Path(data)/k.DBNAME)
    ) as c:

        with closing(
            readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            decisions=latest(rc)

            candidates=rc.execute("""
                SELECT
                    e.id,e.label,e.kind,e.namespace,
                    x.reason,
                    (
                        SELECT decision
                        FROM identity_review r
                        WHERE r.a=x.a AND r.b=x.b
                        ORDER BY seq DESC
                        LIMIT 1
                    ) AS decision
                FROM identity_candidate x
                JOIN entity_ref e
                    ON e.id=CASE
                        WHEN x.a=? THEN x.b ELSE x.a
                    END
                WHERE x.a=? OR x.b=?
                ORDER BY x.reason,e.label
                LIMIT 40
            """,(
                node['id'],node['id'],node['id']
            )).fetchall()

            for candidate in candidates:

                if candidate['decision']=='different_identity':
                    continue

                d=explore(
                    c,decisions,candidate['id'],
                    depth=1,
                    category=p.get('category',''),
                    accepted=p.get('accepted')=='1',
                    y=year(p.get('year')),
                    cap=1
                )

                if not sum(d['direct'].values()):
                    continue

                result['alternatives'].append({
                    'node':dict(candidate),
                    'direct':d['direct']
                })

    return result
