
import sqlite3, json, hashlib, unicodedata, re
from pathlib import Path
from datetime import datetime, timezone

DBNAME='atlas_knowledge_30.sqlite'

SCHEMA = '''
PRAGMA foreign_keys=ON;

CREATE TABLE entity(
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    label TEXT NOT NULL
);

CREATE TABLE alias(
    entity_id TEXT REFERENCES entity(id),
    label TEXT NOT NULL,
    lang TEXT NOT NULL,
    PRIMARY KEY(entity_id,label,lang)
);

CREATE TABLE source(
    id TEXT PRIMARY KEY,
    origin TEXT NOT NULL,
    label TEXT NOT NULL
);

CREATE TABLE claim(
    id TEXT PRIMARY KEY,
    subject TEXT NOT NULL REFERENCES entity(id),
    predicate TEXT NOT NULL,
    object TEXT REFERENCES entity(id),
    literal TEXT,
    polarity INTEGER NOT NULL CHECK(polarity IN(-1,1)),
    CHECK((object IS NULL) != (literal IS NULL))
);

CREATE TABLE evidence(
    claim_id TEXT REFERENCES claim(id),
    source_id TEXT REFERENCES source(id),
    locator TEXT NOT NULL CHECK(length(locator)>0),
    PRIMARY KEY(claim_id,source_id,locator)
);

CREATE TABLE assessment(
    claim_id TEXT REFERENCES claim(id),
    recorded TEXT NOT NULL,
    status TEXT NOT NULL CHECK(
        status IN('accepted','contested','rejected','unreviewed')
    ),
    PRIMARY KEY(claim_id,recorded)
);

CREATE TABLE relation(
    id TEXT PRIMARY KEY,
    claim_id TEXT NOT NULL REFERENCES claim(id),
    start_min INTEGER,
    start_max INTEGER,
    end_min INTEGER,
    end_max INTEGER,
    CHECK(start_min<=start_max),
    CHECK(end_min<=end_max),
    CHECK(start_min<end_max),
    CHECK(start_max<end_min)
);

CREATE TABLE event(
    id TEXT PRIMARY KEY REFERENCES entity(id),
    kind TEXT NOT NULL,
    year INTEGER,
    claim_id TEXT NOT NULL REFERENCES claim(id)
);

CREATE TABLE participant(
    event_id TEXT REFERENCES event(id),
    entity_id TEXT REFERENCES entity(id),
    role TEXT NOT NULL,
    claim_id TEXT NOT NULL REFERENCES claim(id),
    PRIMARY KEY(event_id,entity_id,role)
);

CREATE TABLE concept(
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL
);

CREATE TABLE broader(
    child TEXT REFERENCES concept(id),
    parent TEXT REFERENCES concept(id),
    PRIMARY KEY(child,parent),
    CHECK(child<>parent)
);

CREATE TABLE classification(
    entity_id TEXT REFERENCES entity(id),
    concept_id TEXT REFERENCES concept(id),
    claim_id TEXT NOT NULL REFERENCES claim(id),
    PRIMARY KEY(entity_id,concept_id)
);

CREATE TABLE interest(
    id TEXT PRIMARY KEY REFERENCES relation(id),
    kind TEXT NOT NULL CHECK(
        kind IN('equity','vote','control','benefit')
    ),
    basis TEXT NOT NULL,
    bps INTEGER CHECK(bps BETWEEN 0 AND 10000)
);

CREATE TABLE money(
    event_id TEXT REFERENCES event(id),
    measure TEXT NOT NULL,
    amount_minor INTEGER NOT NULL CHECK(amount_minor>=0),
    currency TEXT NOT NULL,
    basis TEXT NOT NULL,
    claim_id TEXT NOT NULL REFERENCES claim(id),
    PRIMARY KEY(event_id,measure,currency,basis)
);

CREATE TABLE observation(
    id TEXT PRIMARY KEY,
    entity_id TEXT REFERENCES entity(id),
    metric TEXT NOT NULL,
    year INTEGER NOT NULL,
    value_minor INTEGER,
    currency TEXT NOT NULL,
    perimeter TEXT NOT NULL,
    accounting_basis TEXT NOT NULL,
    status TEXT NOT NULL CHECK(
        status IN('observed','missing','suppressed')
    ),
    claim_id TEXT NOT NULL REFERENCES claim(id),
    CHECK((status='observed')=(value_minor IS NOT NULL)),
    UNIQUE(
        entity_id,metric,year,currency,
        perimeter,accounting_basis
    )
);

CREATE TABLE search_log(
    id TEXT PRIMARY KEY,
    scope TEXT NOT NULL,
    result TEXT NOT NULL CHECK(
        result IN('found','not_found','inaccessible')
    )
);

CREATE TABLE entity_origin(
    entity_id TEXT PRIMARY KEY REFERENCES entity(id),
    namespace TEXT NOT NULL,
    external_id TEXT,
    name_key TEXT NOT NULL
);

CREATE TABLE import_record(
    claim_id TEXT PRIMARY KEY REFERENCES claim(id),
    dataset TEXT NOT NULL,
    collection TEXT NOT NULL,
    pk INTEGER,
    record_id TEXT NOT NULL,
    raw TEXT NOT NULL,
    url TEXT,
    record_kind TEXT NOT NULL,
    locator TEXT NOT NULL
);

CREATE TABLE build_meta(
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX claim_subject ON claim(subject);
CREATE INDEX claim_object ON claim(object);
CREATE INDEX entity_name ON entity_origin(name_key);
CREATE INDEX imported_pk ON import_record(pk);
'''

def text(x):
    return x.strip() if isinstance(x,str) else ''

def packed(x):
    return json.dumps(
        x,ensure_ascii=False,
        sort_keys=True,separators=(',',':')
    )

def digest(*x):
    return hashlib.sha256(
        packed(x).encode('utf-8')
    ).hexdigest()

def norm(x):
    s=''.join(
        c for c in unicodedata.normalize('NFD',text(x))
        if not unicodedata.category(c).startswith('M')
    )
    return ' '.join(
        re.findall(r'[^\W_]+',s.casefold(),re.UNICODE)
    )

def create(c):
    c.executescript(SCHEMA)

def register_id(n):
    return 'reg:'+digest(
        text(n.get('kind')) or 'unknown',
        str(n['id']),text(n['label'])
    )

def entity(c,ns,n):

    if isinstance(n,dict):
        label=text(n.get('label')) or text(n.get('name'))
        external=n.get('id')
        kind=text(n.get('kind'))
    else:
        label=text(n)
        external=None
        kind=''

    if not label:
        return None

    if ns=='register':
        if external is None or not kind or not text(n.get('label')):
            return None
        eid=register_id(n)
    else:
        if external is None or not kind:
            kind='unresolved_name'
            external=None

        eid='src:'+digest(
            ns,kind,str(external),label
        )

    c.execute(
        'INSERT OR IGNORE INTO entity VALUES(?,?,?)',
        (eid,kind,label)
    )

    c.execute(
        'INSERT OR IGNORE INTO entity_origin VALUES(?,?,?,?)',
        (
            eid,ns,
            None if external is None else str(external),
            norm(label)
        )
    )

    c.execute(
        'INSERT OR IGNORE INTO alias VALUES(?,?,?)',
        (eid,label,'und')
    )

    return eid

def put(
    c,*,dataset,collection,record_id,raw,
    subject,predicate,object_=None,literal=None,
    pk=None,url='',locator='',
    record_kind='relation',polarity=1
):

    if (
        not subject or not predicate or
        (object_ is None)==(literal is None)
    ):
        return False

    cid='claim:'+digest(
        dataset,collection,record_id,
        raw,subject,predicate,
        object_,literal,polarity
    )

    if c.execute(
        'SELECT 1 FROM claim WHERE id=?',(cid,)
    ).fetchone():
        return False

    loc=text(locator) or (
        'Atlas record pk='+str(pk)
        if pk is not None else
        'Atlas import '+str(record_id)
    )

    url=text(url)

    sid='source:'+digest(
        url or [dataset,collection,record_id]
    )

    c.execute(
        'INSERT OR IGNORE INTO source VALUES(?,?,?)',
        (
            sid,'unverified',
            url or 'Local Atlas import '+str(record_id)
        )
    )

    c.execute(
        'INSERT INTO claim VALUES(?,?,?,?,?,?)',
        (cid,subject,predicate,object_,literal,polarity)
    )

    c.execute(
        'INSERT INTO evidence VALUES(?,?,?)',
        (cid,sid,loc)
    )

    c.execute(
        'INSERT INTO assessment VALUES(?,?,?)',
        (
            cid,
            datetime.now(timezone.utc).isoformat(),
            'unreviewed'
        )
    )

    c.execute(
        'INSERT INTO import_record VALUES(?,?,?,?,?,?,?,?,?)',
        (
            cid,dataset,collection,pk,str(record_id),
            packed(raw),url,record_kind,loc
        )
    )

    return True

def import_register(c,r):

    a=entity(c,'register',r.get('subject'))
    b=entity(c,'register',r.get('object'))

    p=text(r.get('predicate')) or text(r.get('action'))

    if not a or not b or not p:
        return 'unsupported'

    ok=put(
        c,
        dataset='register',
        collection='register',
        record_id=r.get('pk'),
        raw=r,
        subject=a,
        predicate=p,
        object_=b,
        pk=r.get('pk'),
        url=r.get('source'),
        locator=text(r.get('locator')) or text(r.get('ref')),
        polarity=-1 if r.get('polarity')==-1 else 1
    )

    return 'imported' if ok else 'duplicate'

def import_structured(c,row):

    try:
        raw=json.loads(row['payload'])
    except (ValueError,TypeError):
        return 'invalid_json'

    if not isinstance(raw,dict):
        return 'unsupported_shape'

    d=raw
    k=text(row['kind']).lower()

    if k not in ('relation','financial_observation'):
        k=text(d.get('kind')).lower()

    if k not in ('relation','financial_observation'):
        return 'unsupported_kind'

    if not d.get('subject') and isinstance(d.get(k),dict):
        d=d[k]

    ns='collection:'+row['collection']

    a=entity(c,ns,d.get('subject'))

    p=text(d.get('predicate')) or text(d.get('action'))

    b=None
    literal=None

    if k=='relation':
        b=entity(c,ns,d.get('object'))
    else:
        p=(
            p or text(d.get('metric')) or
            text(d.get('measure')) or
            'financial_observation'
        )

        literal=packed(d)

    if not a or not p or (k=='relation' and not b):
        return 'unsupported_fields'

    data=dict(d)

    data['_atlas_record']={
        'kind':row['kind'],
        'label':row['label'],
        'year':row['year'],
        'end_year':row['end_year'],
        'status':row['status'],
        'source_id':row['source_id']
    }

    ok=put(
        c,
        dataset='structured',
        collection=row['collection'],
        record_id=row['source_id'],
        raw=data,
        subject=a,predicate=p,
        object_=b,literal=literal,
        pk=row['pk'],url=row['source'],
        locator=(
            text(d.get('locator')) or
            text(d.get('archive_ref'))
        ),
        record_kind=k,
        polarity=-1 if d.get('polarity')==-1 else 1
    )

    return 'imported' if ok else 'duplicate'

def info(c,eid):

    r=c.execute(
        '''
        SELECT e.*,o.namespace,o.external_id
        FROM entity e
        JOIN entity_origin o ON o.entity_id=e.id
        WHERE e.id=?
        ''',
        (eid,)
    ).fetchone()

    return dict(r) if r else None

def query(c,p):

    c.row_factory=sqlite3.Row

    mode=p.get('mode','stats')
    offset=max(0,int(p.get('offset',0)))
    limit=60

    if mode=='stats':

        return {
            'meta':{
                r[0]:json.loads(r[1])
                for r in c.execute('SELECT * FROM build_meta')
            },
            'entities':c.execute(
                'SELECT count(*) FROM entity'
            ).fetchone()[0],
            'claims':dict(c.execute(
                '''
                SELECT dataset,count(*)
                FROM import_record GROUP BY dataset
                '''
            ).fetchall()),
            'canonical':{
                t:c.execute(
                    'SELECT count(*) FROM '+t
                ).fetchone()[0]
                for t in (
                    'relation','event',
                    'interest','money','observation'
                )
            }
        }

    if mode=='search':

        q=norm(p.get('q',''))
        kind=p.get('kind','')

        base='''
            FROM entity e
            JOIN entity_origin o ON o.entity_id=e.id
            WHERE (?='' OR instr(o.name_key,?)>0)
            AND (?='' OR e.kind=?)
        '''

        args=(q,q,kind,kind)

        n=c.execute(
            'SELECT count(*)'+base,args
        ).fetchone()[0]

        rows=c.execute(
            'SELECT e.*,o.namespace,o.external_id'+base+
            ' ORDER BY o.name_key,e.id LIMIT ? OFFSET ?',
            args+(limit,offset)
        )

        return {
            'total':n,
            'rows':[dict(r) for r in rows]
        }

    if mode!='profile':
        raise ValueError('Unknown knowledge mode')

    eid=p.get('id','')

    if not eid:

        eid=register_id({
            'id':p.get('node',''),
            'kind':p.get('kind',''),
            'label':p.get('label','')
        })

    n=info(c,eid)

    if not n:
        return {
            'node':None,
            'total':0,
            'rows':[],
            'candidates':[]
        }

    base='''
        FROM claim c
        JOIN import_record i ON i.claim_id=c.id
        WHERE (c.subject=? OR c.object=?)
    '''

    total=c.execute(
        'SELECT count(*)'+base,(eid,eid)
    ).fetchone()[0]

    rawrows=c.execute(
        '''
        SELECT c.*,i.dataset,i.collection,i.pk,
        i.raw,i.url,i.record_kind,i.locator
        '''+base+
        ' ORDER BY c.id LIMIT ? OFFSET ?',
        (eid,eid,limit,offset)
    ).fetchall()

    rows=[]

    for r in rawrows:

        d=dict(r)

        d['subject']=info(c,d['subject'])

        d['object']=(
            info(c,d['object'])
            if d['object'] else None
        )

        d['raw']=json.loads(d['raw'])

        rows.append(d)

    cand=c.execute(
        '''
        SELECT e.*,o.namespace,o.external_id
        FROM entity e
        JOIN entity_origin o ON o.entity_id=e.id
        WHERE o.name_key=? AND e.id<>?
        AND o.name_key<>''
        ORDER BY o.namespace,e.id
        LIMIT 40
        ''',
        (norm(n['label']),eid)
    ).fetchall()

    return {
        'node':n,
        'total':total,
        'rows':rows,
        'candidates':[dict(r) for r in cand]
    }

def read(data,p):

    path=Path(data)/DBNAME

    if not path.is_file():
        raise ValueError('Knowledge snapshot not installed')

    c=sqlite3.connect(
        path.resolve().as_uri()+'?mode=ro',
        uri=True,timeout=10
    )

    try:
        return query(c,p)
    finally:
        c.close()


# ATLAS RELATIONSHIP EXTRACTION 3.0.3

DBNAME='atlas_knowledge_303.sqlite'

def extract_endpoint(x):

    if isinstance(x,dict):
        label=text(x.get('label')) or text(x.get('name'))
    else:
        label=text(x)

    if not 2<=len(label)<=180:
        return None

    if len(label.split())>15:
        return None

    if any(v in label for v in ('\n','\r','://','@')):
        return None

    if sum(c.isalpha() for c in label)<2:
        return None

    if norm(label) in {
        'unknown','none','null','not known',
        'n a','αγνωστο','αγνωστη'
    }:
        return None

    if isinstance(x,dict):
        return {
            'label':label,
            'kind':text(x.get('kind')),
            'id':x.get('id')
        }

    return label


def extract_structured(d,kind,collection):

    if not isinstance(d,dict):
        return None

    nested=d.get('relation')

    explicit=(
        kind=='relation' or
        d.get('kind')=='relation' or
        isinstance(nested,dict)
    )

    graph_collection=collection in {
        'master:ekt_relations',
        'master:dfih_greek_financial_links'
    }

    if not explicit and not graph_collection:
        return None

    if isinstance(nested,dict):
        d=nested

    fields=[
        ('subject','predicate','object'),
        ('subject','action','object'),
        ('source_name','relation_type','target_name'),
        ('from','predicate','to'),
        ('source','predicate','target'),
        ('source','relation_type','target')
    ]

    for a,p,b in fields:

        x=extract_endpoint(d.get(a))
        y=extract_endpoint(d.get(b))
        verb=text(d.get(p))

        if (
            x and y and verb and
            len(verb)<=100 and
            '://' not in verb and
            '\n' not in verb
        ):
            return x,verb,y,d,','.join((a,p,b))

    return None


TEXT_RULES={
    'was a member of':(
        'member_of','person','organization'
    ),
    'was president of':(
        'president_of','person','organization'
    ),
    'was chairman of':(
        'chairman_of','person','organization'
    ),
    'was a shareholder of':(
        'shareholder_of','person','organization'
    ),
    'was a shareholder in':(
        'shareholder_in','person','organization'
    ),
    'was a subsidiary of':(
        'subsidiary_of','organization','organization'
    ),
    'was the son of':(
        'son_of','person','person'
    ),
    'was the daughter of':(
        'daughter_of','person','person'
    ),
    'was married to':(
        'married_to','person','person'
    ),
    'ήταν μέλος του':(
        'member_of','person','organization'
    ),
    'ήταν μέλος της':(
        'member_of','person','organization'
    ),
    'διετέλεσε πρόεδρος της':(
        'president_of','person','organization'
    ),
    'διετέλεσε πρόεδρος του':(
        'president_of','person','organization'
    )
}

TEXT_RULES={
    norm(k):v for k,v in TEXT_RULES.items()
}


def extract_text(value,known,allowed):

    if not isinstance(value,str):
        return

    # Whole statements only. No relation inferred
    # from simple co-occurrence of names.

    for segment in value[:16000].splitlines():

        segment=segment.strip()

        if not segment or len(segment)>450:
            continue

        sentence=segment.rstrip('.').strip()

        if any(x in sentence for x in (
            '?','!',';','·','"', '«','»',
            '“','”','→','(',')',':','.'
        )):
            continue

        s=norm(sentence)

        for phrase,(predicate,ka,kb) in TEXT_RULES.items():

            sep=' '+phrase+' '

            if s.count(sep)!=1:
                continue

            a,b=s.split(sep)

            if a==b or a not in allowed or b not in allowed:
                continue

            if known.get(a,{}).get('kinds')!={ka}:
                continue

            if known.get(b,{}).get('kinds')!={kb}:
                continue

            yield (
                known[a]['label'],
                predicate,
                known[b]['label'],
                segment
            )


def candidate_put(
    c,row,a,p,b,raw,method,
    literal=None,record_kind='relation'
):

    namespace='candidate:collection:'+row['collection']

    subject=entity(c,namespace,a)

    object_=(
        entity(c,namespace,b)
        if b is not None else None
    )

    if not subject or (
        b is not None and not object_
    ):
        return False

    original=dict(raw)

    original['_extraction']={
        'method':method,
        'review_status':'unreviewed',
        'identity_status':'not_resolved',
        'source_pk':row['pk'],
        'source_collection':row['collection']
    }

    original['_atlas_record']={
        'label':row['label'],
        'year':row['year'],
        'end_year':row['end_year'],
        'status':row['status'],
        'source_id':row['source_id']
    }

    return put(
        c,
        dataset='candidate_303',
        collection=row['collection'],
        record_id=str(row['source_id'])+':'+method,
        raw=original,
        subject=subject,
        predicate=p,
        object_=object_,
        literal=literal,
        pk=row['pk'],
        url=row['source'],
        locator=(
            text(raw.get('locator')) or
            text(raw.get('archive_ref')) or
            'Atlas record pk='+str(row['pk'])
        ),
        record_kind=record_kind,
        polarity=-1 if raw.get('polarity')==-1 else 1
    )


_base_query=query


def query(c,p):

    if p.get('mode')!='candidate_name':
        return _base_query(c,p)

    c.row_factory=sqlite3.Row

    q=norm(p.get('q',''))

    if not q:
        return {'total':0,'rows':[]}

    offset=max(0,int(p.get('offset',0)))

    base='''
        FROM claim c
        JOIN import_record i ON i.claim_id=c.id
        WHERE i.dataset='candidate_303'
        AND (
            c.subject IN (
                SELECT entity_id
                FROM entity_origin
                WHERE name_key=?
            )
            OR c.object IN (
                SELECT entity_id
                FROM entity_origin
                WHERE name_key=?
            )
        )
    '''

    total=c.execute(
        'SELECT count(*)'+base,
        (q,q)
    ).fetchone()[0]

    rows=c.execute(
        '''
        SELECT c.*,i.dataset,i.collection,i.pk,
               i.raw,i.url,i.record_kind,i.locator
        '''+base+
        '''
        ORDER BY i.pk,c.id
        LIMIT 40 OFFSET ?
        ''',
        (q,q,offset)
    ).fetchall()

    result=[]

    for r in rows:

        d=dict(r)

        d['subject']=info(c,d['subject'])

        d['object']=(
            info(c,d['object'])
            if d['object'] else None
        )

        d['raw']=json.loads(d['raw'])

        result.append(d)

    return {
        'total':total,
        'rows':result
    }
