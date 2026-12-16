
import sqlite3, json, re, unicodedata
from pathlib import Path
from collections import defaultdict

DBNAME='atlas_mentions_302.sqlite'

SCHEMA='''
PRAGMA foreign_keys=ON;

CREATE TABLE known_entity(
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    kind TEXT NOT NULL,
    namespace TEXT NOT NULL,
    name_key TEXT NOT NULL
);

CREATE INDEX known_name
ON known_entity(name_key);

CREATE TABLE mention_name(
    name_key TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    documents INTEGER NOT NULL DEFAULT 0,
    explicit_hits INTEGER NOT NULL DEFAULT 0,
    text_hits INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE document_ref(
    pk INTEGER PRIMARY KEY,
    collection TEXT NOT NULL,
    kind TEXT NOT NULL,
    label TEXT NOT NULL,
    year INTEGER,
    source TEXT NOT NULL
);

CREATE TABLE mention_hit(
    name_key TEXT NOT NULL REFERENCES mention_name(name_key),
    pk INTEGER NOT NULL REFERENCES document_ref(pk),
    channel TEXT NOT NULL CHECK(
        channel IN('explicit','text')
    ),
    field TEXT NOT NULL,
    kind_hint TEXT NOT NULL,
    excerpt TEXT NOT NULL,
    PRIMARY KEY(name_key,pk,channel,field,kind_hint)
) WITHOUT ROWID;

CREATE INDEX mention_pk
ON mention_hit(pk);

CREATE TABLE office_record(
    pk INTEGER PRIMARY KEY REFERENCES document_ref(pk),
    person TEXT NOT NULL,
    government TEXT NOT NULL,
    office TEXT NOT NULL,
    date TEXT NOT NULL,
    end TEXT NOT NULL,
    raw TEXT NOT NULL
);

CREATE TABLE office_name(
    name_key TEXT NOT NULL REFERENCES mention_name(name_key),
    pk INTEGER NOT NULL REFERENCES office_record(pk),
    role TEXT NOT NULL,
    PRIMARY KEY(name_key,pk,role)
);

CREATE TABLE build_meta(
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
'''

FIELDS={
    'person':'person',
    'persons':'person',
    'person_name':'person',
    'people':'person',
    'organization':'organization',
    'organizations':'organization',
    'organization_name':'organization',
    'organisation':'organization',
    'company':'organization',
    'company_name':'organization',
    'bank':'organization',
    'institution':'organization',
    'government':'government',
    'government_name':'government'
}

TYPED={
    'person','organization','government'
}

def text(x):
    return x.strip() if isinstance(x,str) else ''

def norm(x):
    s=''.join(
        c for c in unicodedata.normalize('NFD',text(x))
        if not unicodedata.category(c).startswith('M')
    )

    return ' '.join(
        re.findall(r'[^\W_]+',s.casefold(),re.UNICODE)
    )

def packed(x):
    return json.dumps(
        x,ensure_ascii=False,
        sort_keys=True,separators=(',',':')
    )

def valid_name(s):
    if not isinstance(s,str):
        return False

    s=s.strip()

    if not 2<=len(s)<=180:
        return False

    if '\n' in s or '\r' in s:
        return False

    if '://' in s or '@' in s:
        return False

    if sum(c.isalpha() for c in s)<2:
        return False

    if len(norm(s).split())>15:
        return False

    if norm(s) in {
        'unknown','none','null','not known',
        'n a','na','αγνωστο','αγνωστη',
        'unspecified','not applicable'
    }:
        return False

    return True

def names(value):
    if isinstance(value,list):
        items=value[:20]
    else:
        items=[value]

    result=[]

    for item in items:
        if isinstance(item,dict):
            item=(
                text(item.get('label')) or
                text(item.get('name'))
            )

        if valid_name(item):
            result.append(item.strip())

    return result

def explicit_fields(d):
    result=[]

    if not isinstance(d,dict):
        return result

    for field,kind in FIELDS.items():
        for label in names(d.get(field)):
            result.append((
                norm(label),label,'explicit',
                field,kind,label
            ))

    for field in ('subject','object'):
        n=d.get(field)

        if isinstance(n,dict):
            kind=text(n.get('kind'))

            if kind in TYPED:
                for label in names(n):
                    result.append((
                        norm(label),label,'explicit',
                        field,kind,label
                    ))

    return result

def dictionary(rows):
    index=defaultdict(dict)

    for r in rows:
        label=r['label']
        kind=r['kind']

        if kind not in TYPED:
            continue

        key=norm(label)
        tokens=tuple(key.split())

        # Single-token text matches are too ambiguous.
        # Explicit structured fields may contain them.

        if not 2<=len(tokens)<=8:
            continue

        if sum(c.isalpha() for c in key)<6:
            continue

        index[tokens[0]][tokens]=label

    return {
        first:sorted(
            items.items(),
            key=lambda item:-len(item[0])
        )
        for first,items in index.items()
    }

def find_text(value,index,field):
    s=unicodedata.normalize(
        'NFC',text(value)
    )

    matches=list(
        re.finditer(r'[^\W_]+',s,re.UNICODE)
    )

    tokens=[
        norm(m.group())
        for m in matches
    ]

    result=[]
    found=set()

    for i,token in enumerate(tokens):
        for needle,label in index.get(token,()):

            length=len(needle)

            if tuple(tokens[i:i+length])!=needle:
                continue

            key=' '.join(needle)

            if key in found:
                continue

            found.add(key)

            a=matches[i].start()
            b=matches[i+length-1].end()

            excerpt=s[
                max(0,a-100):
                min(len(s),b+100)
            ]

            result.append((
                key,label,'text',
                field,'unresolved',excerpt
            ))

    return result

def office(d,row_kind):
    if not isinstance(d,dict):
        return None

    if (
        row_kind!='relation' and
        d.get('kind')!='relation'
    ):
        return None

    if d.get('subject'):
        return None

    persons=names(d.get('person'))
    governments=names(d.get('government'))

    office_names=names(d.get('office'))

    if len(persons)!=1 or len(office_names)!=1:
        return None

    return {
        'person':persons[0],
        'government':(
            governments[0]
            if len(governments)==1 else ''
        ),
        'office':office_names[0],
        'date':str(d.get('date') or d.get('start') or ''),
        'end':str(d.get('end') or ''),
        'raw':packed(d)
    }

def query(c,p):
    c.row_factory=sqlite3.Row

    mode=p.get('mode','stats')
    offset=max(0,int(p.get('offset',0)))
    limit=40

    if mode=='stats':
        return {
            'meta':{
                r[0]:json.loads(r[1])
                for r in c.execute(
                    'SELECT * FROM build_meta'
                )
            },
            'names':c.execute(
                'SELECT count(*) FROM mention_name'
            ).fetchone()[0],
            'documents':c.execute(
                'SELECT count(*) FROM document_ref'
            ).fetchone()[0],
            'hits':c.execute(
                'SELECT count(*) FROM mention_hit'
            ).fetchone()[0],
            'office_records':c.execute(
                'SELECT count(*) FROM office_record'
            ).fetchone()[0]
        }

    q=norm(p.get('q',''))

    if mode=='search':
        if not q:
            return {'total':0,'rows':[]}

        base='''
            FROM mention_name
            WHERE instr(name_key,?)>0
        '''

        total=c.execute(
            'SELECT count(*)'+base,(q,)
        ).fetchone()[0]

        rows=c.execute(
            'SELECT *'+base+
            '''
            ORDER BY
                (name_key=?) DESC,
                documents DESC,
                name_key
            LIMIT ? OFFSET ?
            ''',
            (q,q,limit,offset)
        )

        return {
            'total':total,
            'rows':[dict(r) for r in rows]
        }

    if mode!='profile':
        raise ValueError('Unknown mention mode')

    if not q:
        raise ValueError('Missing entity name')

    channel=p.get('channel','')

    if channel not in ('','explicit','text'):
        raise ValueError('Invalid channel')

    entity=c.execute(
        'SELECT * FROM mention_name WHERE name_key=?',
        (q,)
    ).fetchone()

    known=c.execute(
        '''
        SELECT id,label,kind,namespace
        FROM known_entity
        WHERE name_key=?
        ORDER BY kind,namespace,id
        LIMIT 40
        ''',
        (q,)
    )

    base='''
        FROM mention_hit h
        JOIN document_ref d ON d.pk=h.pk
        WHERE h.name_key=?
        AND (?='' OR h.channel=?)
    '''

    args=(q,channel,channel)

    total=c.execute(
        'SELECT count(*)'+base,args
    ).fetchone()[0]

    rows=c.execute(
        '''
        SELECT h.channel,h.field,h.kind_hint,h.excerpt,
               d.pk,d.collection,d.kind,d.label,
               d.year,d.source
        '''+base+
        '''
        ORDER BY
            (h.channel='explicit') DESC,
            d.year IS NULL,d.year,
            d.pk,h.field
        LIMIT ? OFFSET ?
        ''',
        args+(limit,offset)
    )

    office_count=c.execute(
        '''
        SELECT count(DISTINCT pk)
        FROM office_name
        WHERE name_key=?
        ''',
        (q,)
    ).fetchone()[0]

    office_rows=c.execute(
        '''
        SELECT DISTINCT o.*
        FROM office_name n
        JOIN office_record o ON o.pk=n.pk
        WHERE n.name_key=?
        ORDER BY o.date,o.pk
        LIMIT 100
        ''',
        (q,)
    )

    return {
        'name':dict(entity) if entity else None,
        'known':[dict(r) for r in known],
        'total':total,
        'rows':[dict(r) for r in rows],
        'office_total':office_count,
        'offices':[dict(r) for r in office_rows]
    }

def read(data,p):
    path=Path(data)/DBNAME

    if not path.is_file():
        raise ValueError('Mention index not installed')

    c=sqlite3.connect(
        path.resolve().as_uri()+'?mode=ro',
        uri=True,timeout=10
    )

    try:
        return query(c,p)
    finally:
        c.close()
