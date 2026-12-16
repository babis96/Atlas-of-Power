
import sqlite3, json, re, unicodedata
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
from itertools import combinations

DBNAME='atlas_review_304.sqlite'

SCHEMA='''
PRAGMA foreign_keys=ON;

CREATE TABLE entity_ref(
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    kind TEXT NOT NULL,
    namespace TEXT NOT NULL
);

CREATE TABLE claim_ref(
    id TEXT PRIMARY KEY
);

CREATE TABLE identity_candidate(
    a TEXT NOT NULL REFERENCES entity_ref(id),
    b TEXT NOT NULL REFERENCES entity_ref(id),
    reason TEXT NOT NULL,
    CHECK(a<b),
    PRIMARY KEY(a,b)
);

CREATE INDEX candidate_b
ON identity_candidate(b);

CREATE TABLE identity_review(
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    a TEXT NOT NULL,
    b TEXT NOT NULL,
    decision TEXT NOT NULL CHECK(
        decision IN(
            'same_identity',
            'different_identity',
            'uncertain'
        )
    ),
    rationale TEXT NOT NULL CHECK(
        length(trim(rationale))>0
    ),
    recorded TEXT NOT NULL,
    FOREIGN KEY(a,b)
        REFERENCES identity_candidate(a,b)
);

CREATE TABLE claim_review(
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claim_ref(id),
    decision TEXT NOT NULL CHECK(
        decision IN(
            'accepted',
            'contested',
            'rejected',
            'unreviewed'
        )
    ),
    rationale TEXT NOT NULL CHECK(
        length(trim(rationale))>0
    ),
    recorded TEXT NOT NULL
);

CREATE INDEX claim_review_id
ON claim_review(claim_id,seq);

CREATE INDEX identity_review_pair
ON identity_review(a,b,seq);

CREATE TABLE build_meta(
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
'''

def norm(s):
    s=unicodedata.normalize('NFD',str(s or ''))

    s=''.join(
        c for c in s
        if not unicodedata.category(c).startswith('M')
    )

    return ' '.join(
        re.findall(
            r'[^\W_]+',
            s.casefold(),
            re.UNICODE
        )
    )

GREEK=dict(zip(
    'αβγδεζηθικλμνξοπρστυφχψω',
    [
        'a','v','g','d','e','z','i','th',
        'i','k','l','m','n','x','o','p',
        'r','s','t','y','f','ch','ps','o'
    ]
))

def latin(s):
    s=norm(s)

    for a,b in (
        ('ου','u'),
        ('αι','e'),
        ('ει','i'),
        ('οι','i')
    ):
        s=s.replace(a,b)

    return ''.join(GREEK.get(c,c) for c in s)

def compact(s):
    return re.sub(r'([a-z])\1+',r'\1',latin(s))

def script(s):
    return bool(re.search(
        r'[\u0370-\u03ff\u1f00-\u1fff]',s
    ))

def compatible(a,b):
    if a==b:
        return True

    if 'unresolved_name' in (a,b):
        return True

    return False

def candidates(rows):

    buckets=defaultdict(list)

    for r in rows:

        label=r['label']
        n=norm(label)

        if len(n)<3:
            continue

        buckets[('exact',n)].append(r)

        words=n.split()

        if len(words)>=2:

            buckets[
                ('reordered',' '.join(sorted(words)))
            ].append(r)

            buckets[
                ('cross_script',compact(n))
            ].append(r)

    pairs={}
    skipped=0

    reasons={
        'exact':'same_normalized_name',
        'reordered':'same_words_reordered',
        'cross_script':'possible_transliteration'
    }

    priority={
        'same_normalized_name':3,
        'same_words_reordered':2,
        'possible_transliteration':1
    }

    for (method,value),items in buckets.items():

        if len(items)>100:
            skipped+=1
            continue

        for a,b in combinations(items,2):

            if a['id']==b['id']:
                continue

            if not compatible(a['kind'],b['kind']):
                continue

            if method=='cross_script':
                if script(a['label'])==script(b['label']):
                    continue

            key=tuple(sorted((a['id'],b['id'])))
            reason=reasons[method]

            if (
                key not in pairs or
                priority[reason]>priority[pairs[key]]
            ):
                pairs[key]=reason

    return pairs,skipped

def connect(path,write=False):

    path=Path(path).resolve()

    if not path.is_file():
        raise ValueError('Review database missing')

    c=sqlite3.connect(
        path.as_uri()+('?mode=rw' if write else '?mode=ro'),
        uri=True,timeout=15
    )

    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')

    return c

def query(c,p):

    c.row_factory=sqlite3.Row

    mode=p.get('mode','stats')

    if mode=='stats':

        return {
            'entities':c.execute(
                'SELECT count(*) FROM entity_ref'
            ).fetchone()[0],

            'claims':c.execute(
                'SELECT count(*) FROM claim_ref'
            ).fetchone()[0],

            'candidates':c.execute(
                'SELECT count(*) FROM identity_candidate'
            ).fetchone()[0],

            'identity_reviews':c.execute(
                'SELECT count(*) FROM identity_review'
            ).fetchone()[0],

            'claim_reviews':c.execute(
                'SELECT count(*) FROM claim_review'
            ).fetchone()[0],

            'reasons':dict(c.execute(
                '''
                SELECT reason,count(*)
                FROM identity_candidate
                GROUP BY reason
                '''
            ).fetchall())
        }

    if mode=='candidates':

        eid=str(p.get('id',''))
        offset=max(0,int(p.get('offset',0)))

        total=c.execute(
            '''
            SELECT count(*)
            FROM identity_candidate
            WHERE a=? OR b=?
            ''',
            (eid,eid)
        ).fetchone()[0]

        rows=c.execute(
            '''
            SELECT x.a,x.b,x.reason,
                   e.id,e.label,e.kind,e.namespace,
                   (
                       SELECT decision
                       FROM identity_review r
                       WHERE r.a=x.a AND r.b=x.b
                       ORDER BY seq DESC LIMIT 1
                   ) AS decision
            FROM identity_candidate x
            JOIN entity_ref e
                ON e.id=CASE
                    WHEN x.a=? THEN x.b ELSE x.a
                END
            WHERE x.a=? OR x.b=?
            ORDER BY
                CASE x.reason
                    WHEN 'same_normalized_name' THEN 0
                    WHEN 'same_words_reordered' THEN 1
                    ELSE 2
                END,
                e.label,e.id
            LIMIT 30 OFFSET ?
            ''',
            (eid,eid,eid,offset)
        )

        return {
            'total':total,
            'rows':[dict(r) for r in rows]
        }

    if mode=='claim':

        cid=str(p.get('id',''))

        if not c.execute(
            'SELECT 1 FROM claim_ref WHERE id=?',(cid,)
        ).fetchone():
            raise ValueError('Unknown claim')

        rows=c.execute(
            '''
            SELECT *
            FROM claim_review
            WHERE claim_id=?
            ORDER BY seq DESC
            ''',
            (cid,)
        )

        return {'history':[dict(r) for r in rows]}

    if mode=='identity':

        a,b=sorted((
            str(p.get('a','')),
            str(p.get('b',''))
        ))

        if not c.execute(
            '''
            SELECT 1 FROM identity_candidate
            WHERE a=? AND b=?
            ''',
            (a,b)
        ).fetchone():
            raise ValueError('Unknown candidate pair')

        rows=c.execute(
            '''
            SELECT *
            FROM identity_review
            WHERE a=? AND b=?
            ORDER BY seq DESC
            ''',
            (a,b)
        )

        return {'history':[dict(r) for r in rows]}

    raise ValueError('Unknown review mode')

def save(c,p):

    if not isinstance(p,dict):
        raise ValueError('Invalid review')

    mode=p.get('mode')
    decision=p.get('decision')
    rationale=str(p.get('rationale') or '').strip()

    if not 5<=len(rationale)<=12000:
        raise ValueError(
            'A rationale of 5–12000 characters is required'
        )

    now=datetime.now(timezone.utc).isoformat()

    with c:

        if mode=='claim':

            if decision not in (
                'accepted','contested',
                'rejected','unreviewed'
            ):
                raise ValueError('Invalid claim decision')

            c.execute(
                '''
                INSERT INTO claim_review(
                    claim_id,decision,rationale,recorded
                ) VALUES(?,?,?,?)
                ''',
                (
                    p.get('id'),decision,rationale,now
                )
            )

        elif mode=='identity':

            if decision not in (
                'same_identity',
                'different_identity',
                'uncertain'
            ):
                raise ValueError('Invalid identity decision')

            a,b=sorted((
                str(p.get('a','')),
                str(p.get('b',''))
            ))

            c.execute(
                '''
                INSERT INTO identity_review(
                    a,b,decision,rationale,recorded
                ) VALUES(?,?,?,?,?)
                ''',
                (a,b,decision,rationale,now)
            )

        else:
            raise ValueError('Invalid review mode')

    return query(c,p)

def read(data,p):

    c=connect(Path(data)/DBNAME)

    try:
        return query(c,p)
    finally:
        c.close()

def write(data,p):

    c=connect(Path(data)/DBNAME,True)

    try:
        return save(c,p)
    finally:
        c.close()
