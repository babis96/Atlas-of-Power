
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


# ATLAS FINANCIAL AND INSTITUTIONAL INTELLIGENCE 3.0.5

DBNAME='atlas_knowledge_305.sqlite'

ADAPTER_COLLECTIONS=(
    'master:ekt_relations',
    'master:dfih_greek_financial_links',
    'master:dfih_issuer_2391_balance_sheets',
    'master:eie'
)

ADAPTER_SCHEMA='''
CREATE TABLE adapter_name(
    entity_id TEXT NOT NULL REFERENCES entity(id),
    name_key TEXT NOT NULL,
    PRIMARY KEY(entity_id,name_key)
);

CREATE INDEX adapter_name_lookup
ON adapter_name(name_key);
'''

def adapter_entity(c,spec):

    ns,external,kind,label=spec

    eid='adapter:'+digest(ns,str(external))

    c.execute(
        'INSERT OR IGNORE INTO entity VALUES(?,?,?)',
        (eid,kind,label)
    )

    actual=c.execute(
        'SELECT kind FROM entity WHERE id=?',(eid,)
    ).fetchone()[0]

    if actual!=kind:
        raise ValueError('Adapter entity kind collision')

    c.execute(
        'INSERT OR IGNORE INTO entity_origin VALUES(?,?,?,?)',
        (
            eid,'adapter:'+ns,
            str(external),norm(label)
        )
    )

    c.execute(
        'INSERT OR IGNORE INTO alias VALUES(?,?,?)',
        (eid,label,'und')
    )

    c.execute(
        'INSERT OR IGNORE INTO adapter_name VALUES(?,?)',
        (eid,norm(label))
    )

    return eid


def adapter(row):

    try:
        p=json.loads(row['payload'])
    except (ValueError,TypeError):
        return None

    if not isinstance(p,dict):
        return None

    label=row['label']
    detail=row['detail']
    sid=row['source_id']
    url=row['source']
    status=row['status']
    col=row['collection']

    raw=dict(p)

    raw.update(
        date=None,
        source_status=status,
        source_label=label,
        source_detail=detail
    )

    def node(ns,id,kind,label):
        return (ns,id,kind,label.strip())

    def pair():
        parts=label.split(' — ')

        return (
            parts if len(parts)==2
            and all(x.strip() for x in parts)
            else None
        )

    if col=='master:ekt_relations':

        pat=r'https?://semantics\.gr/authorities/organizations/(\d+)'

        urls=re.findall(
            pat,str(p.get('keywords',''))
        )

        source=re.fullmatch(pat,url)

        predicates={
            'hasCorporateParentAuthority':
                'institutional_parent_authority',
            'hasCorporateSubsidiaryAuthority':
                'institutional_subunit_authority'
        }

        rel=re.findall(
            r'https?://www\.loc\.gov/mads/rdf/v1#(\w+)',
            str(p.get('keywords',''))
        )

        parts=pair()

        if (
            status!='source_record'
            or not parts
            or not source
            or len(urls)!=2
            or source[1]!=urls[0]
            or len(rel)!=1
            or rel[0] not in predicates
        ):
            return None

        raw['limit']=(
            'Authority catalogue relation; '
            'not equity or dated control.'
        )

        return (
            node('ekt',urls[0],'organization',parts[0]),
            predicates[rel[0]],
            node('ekt',urls[1],'organization',parts[1]),
            'relation',
            raw
        )

    if col=='master:dfih_greek_financial_links':

        m=re.fullmatch(
            r'dfih_greek_financial_links:(\d+):(persons|securities):(\d+)',
            sid
        )

        parts=pair()

        if (
            not m or not parts
            or url!=f'https://dfih.fr/issuers/{m[1]}/{m[2]}'
        ):
            return None

        if (
            f'https://dfih.fr/{m[2]}/{m[3]}'
            not in str(p.get('keywords','')).split()
        ):
            return None

        if (
            m[2]=='persons'
            and status=='person_catalogue_role'
        ):

            kind='person'
            pred='catalogued_role_at'

            raw['role_as_reported']=detail.split(
                ' · ',1
            )[0]

            raw['limit']=(
                'Catalogue role; not ownership; '
                'no inferred tenure.'
            )

        elif (
            m[2]=='securities'
            and status=='listed_security'
        ):

            kind='security'
            pred='catalogued_security_of'

            raw['limit']=(
                'Catalogue listing; no holder, price, '
                'guarantee or transaction inferred.'
            )

        else:
            return None

        return (
            node(
                'dfih:'+m[2],m[3],
                kind,parts[0]
            ),
            pred,
            node(
                'dfih:issuer',m[1],
                'organization',parts[1]
            ),
            'relation',
            raw
        )

    if col=='master:dfih_issuer_2391_balance_sheets':

        m=re.fullmatch(
            r'dfih_issuer_2391_balance_sheets:DFIH:2391:(\d{4}-\d{2}-\d{2}):(assets|liabilities):(\d+):\1',
            sid
        )

        parts=pair()

        if (
            not m or not parts
            or url!=f'https://dfih.fr/issuers/2391/balance-sheets?date={m[1]}'
            or row['year']!=int(m[1][:4])
        ):
            return None

        metric=re.fullmatch(
            r'(.+) \('+m[2]+r', '+
            m[1][:4]+r'\) · '+m[1],
            parts[1]
        )

        if not metric:
            return None

        raw.update(
            date=m[1],
            metric=metric[1],
            accounting_side=m[2],
            line_id=m[3],
            value=None,
            unit='',
            limit=(
                'Original unit and accounting line; '
                'not a transfer; no aggregation.'
            )
        )

        if status=='reported_value':

            v=re.fullmatch(
                r'([+-]?\d+(?:\.\d+)?) (.+) · reported_value',
                detail
            )

            if not v:
                return None

            raw.update(
                value=v[1],
                unit=v[2]
            )

        return (
            node(
                'dfih:issuer','2391',
                'organization',parts[0]
            ),
            'balance_sheet_line',
            None,
            'financial_observation',
            raw
        )

    if col=='master:eie':

        if (
            sid!='eie:'+url
            or not url.startswith(
                'https://greek-parliament-members.anavathmis.eu/'
            )
            or detail!='Βιογραφικός κατάλογος ΕΙΕ'
            or not label.strip()
        ):
            return None

        raw['limit']=(
            'Biographical catalogue entry; '
            'no additional office or term inferred.'
        )

        return (
            node('eie',url,'person',label),
            'biographical_catalogue_entry',
            None,
            'catalogue_statement',
            raw
        )

    return None


def import_adapter(c,row):

    result=adapter(row)

    if result is None:
        return None

    a,p,b,kind,raw=result

    subject=adapter_entity(c,a)

    object_=(
        adapter_entity(c,b)
        if b is not None else None
    )

    raw['_extraction']={
        'method':'collection_adapter_305',
        'source_pk':row['pk'],
        'source_collection':row['collection'],
        'review_status':'unreviewed'
    }

    raw['_atlas_record']={
        'source_id':row['source_id'],
        'label':row['label'],
        'year':row['year'],
        'end_year':row['end_year'],
        'status':row['status']
    }

    ok=put(
        c,
        dataset='adapter_305',
        collection=row['collection'],
        record_id=row['source_id'],
        raw=raw,
        subject=subject,
        predicate=p,
        object_=object_,
        literal=packed(raw) if b is None else None,
        pk=row['pk'],
        url=row['source'],
        locator='Atlas record pk='+str(row['pk']),
        record_kind=kind
    )

    return p if ok else False


_query303=query


def query(c,p):

    mode=p.get('mode','stats')

    if mode not in ('adapter_name','search'):
        return _query303(c,p)

    c.row_factory=sqlite3.Row

    q=norm(p.get('q',''))

    offset=max(0,int(p.get('offset',0)))

    if mode=='search':

        kind=p.get('kind','')

        base='''
            FROM entity e
            JOIN entity_origin o ON o.entity_id=e.id
            WHERE (
                ?='' OR instr(o.name_key,?)>0
                OR EXISTS(
                    SELECT 1 FROM adapter_name a
                    WHERE a.entity_id=e.id
                    AND instr(a.name_key,?)>0
                )
            )
            AND (?='' OR e.kind=?)
        '''

        args=(q,q,q,kind,kind)

        total=c.execute(
            'SELECT count(*)'+base,args
        ).fetchone()[0]

        rows=c.execute(
            'SELECT e.*,o.namespace,o.external_id'+base+
            '\n ORDER BY\n CASE\n    WHEN o.name_key=? THEN 0\n    WHEN EXISTS(\n        SELECT 1 FROM adapter_name a\n        WHERE a.entity_id=e.id AND a.name_key=?\n    ) THEN 1\n    WHEN instr(o.name_key,?)=1 THEN 2\n    WHEN EXISTS(\n        SELECT 1 FROM adapter_name a\n        WHERE a.entity_id=e.id\n        AND instr(a.name_key,?)=1\n    ) THEN 3\n    ELSE 4\n END,\n o.name_key,e.id\n LIMIT 60 OFFSET ?\n',
            args+(q,q,q,q,offset,)
        )

        return {
            'total':total,
            'rows':[dict(r) for r in rows]
        }

    if not q:
        return {
            'total':0,'rows':[],
            'counts':{}
        }

    ids={
        r[0] for r in c.execute(
            '''
            SELECT entity_id FROM entity_origin
            WHERE name_key=?
            UNION
            SELECT entity_id FROM adapter_name
            WHERE name_key=?
            ''',
            (q,q)
        )
    }

    if not ids:
        return {
            'total':0,'rows':[],
            'counts':{}
        }

    base='''
        FROM claim c
        JOIN import_record i ON i.claim_id=c.id

        WHERE (
            i.dataset='adapter_305'
            OR i.record_kind='financial_observation'
        )

        AND (
            c.subject IN (
                SELECT entity_id FROM entity_origin
                WHERE name_key=?
                UNION
                SELECT entity_id FROM adapter_name
                WHERE name_key=?
            )

            OR (
                i.record_kind='relation'
                AND c.object IN (
                    SELECT entity_id FROM entity_origin
                    WHERE name_key=?
                    UNION
                    SELECT entity_id FROM adapter_name
                    WHERE name_key=?
                )
            )
        )
    '''

    args=(q,q,q,q)

    counts=dict(c.execute(
        '''
        SELECT i.record_kind,count(*)
        '''+base+
        ' GROUP BY i.record_kind',
        args
    ).fetchall())

    kind=p.get('filter','')

    if kind:

        if kind not in (
            'relation',
            'financial_observation',
            'catalogue_statement'
        ):
            raise ValueError('Invalid adapter filter')

        base+=' AND i.record_kind=?'
        args+=(kind,)

    total=c.execute(
        'SELECT count(*)'+base,args
    ).fetchone()[0]

    rows=c.execute(
        '''
        SELECT c.*,i.dataset,i.collection,i.pk,
               i.raw,i.url,i.record_kind,i.locator
        '''+base+
        ' ORDER BY i.pk,c.id LIMIT 20 OFFSET ?',
        args+(offset,)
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
        'rows':result,
        'counts':counts
    }


# ATLAS DATA RECOVERY 3.0.6.1

_old_adapter=adapter
DBNAME='atlas_knowledge_3061.sqlite'

def adapter(row):

    result=_old_adapter(row)

    if result is not None:
        return result

    col=row['collection']

    try:
        p=json.loads(row['payload'])
    except (ValueError,TypeError):
        return None

    if not isinstance(p,dict):
        return None

    label=row['label']
    detail=row['detail']
    sid=row['source_id']
    url=row['source']
    status=row['status']

    raw=dict(p)

    raw.update(
        date=None,
        source_status=status,
        source_label=label,
        source_detail=detail,
        recovery_adapter='3.0.6.1'
    )

    if col=='master:dfih_issuer_2391_balance_sheets':

        m=re.fullmatch(
            r'dfih_issuer_2391_balance_sheets:DFIH:2391:(\d{4}-\d{2}-\d{2}):(assets|liabilities):(\d+):\1',
            sid
        )

        if not m or status!='reported_value':
            return None

        date,side,line=m.groups()

        parts=label.split(' — ',1)

        if (
            len(parts)!=2
            or not parts[0].strip()
            or row['year']!=int(date[:4])
            or url!=f'https://dfih.fr/issuers/2391/balance-sheets?date={date}'
        ):
            return None

        metric=re.fullmatch(
            r'(.+) \('+side+r', '+
            date[:4]+r'\) · '+re.escape(date),
            parts[1]
        )

        v=re.fullmatch(
            r'([+-]?\d+(?:\.\d+)?) (.+) · reported_value',
            detail
        )

        if not metric or not v:
            return None

        raw.update(
            date=date,
            metric=metric[1],
            accounting_side=side,
            line_id=line,
            value=v[1],
            unit=v[2],
            limit=(
                'Original accounting line and unit; '
                'not a transfer; no aggregation.'
            )
        )

        return (
            (
                'dfih:issuer','2391',
                'organization',parts[0].strip()
            ),
            'balance_sheet_line',
            None,
            'financial_observation',
            raw
        )

    if col=='master:ekt_relations':

        pat=r'https?://semantics\.gr/authorities/organizations/(\d+)'

        keywords=str(p.get('keywords',''))

        ids=re.findall(pat,keywords)
        source=re.fullmatch(pat,url)
        parts=label.split(' — ')

        mapping={
            'http://www.loc.gov/mads/rdf/v1#hasEarlierEstablishedForm':
                'institutional_earlier_form',

            'http://www.loc.gov/mads/rdf/v1#hasLaterEstablishedForm':
                'institutional_later_form',

            'https://www.semantics.gr/authorities/schemanamespaces/ekt#hadCorporateParentAuthority':
                'institutional_former_parent',

            'https://www.semantics.gr/authorities/schemanamespaces/ekt#hadCorporateSubsidiaryAuthority':
                'institutional_former_subunit',

            'https://www.semantics.gr/authorities/schemanamespaces/ekt#productOfSplit':
                'institutional_product_of_split'
        }

        predicates=[
            u for u in keywords.split()
            if u in mapping
        ]

        if (
            status!='source_record'
            or len(parts)!=2
            or not all(x.strip() for x in parts)
            or not source
            or len(ids)!=2
            or source[1]!=ids[0]
            or len(predicates)!=1
        ):
            return None

        raw.update(
            authority_predicate=predicates[0],
            limit=(
                'Source authority relation; '
                'no legal identity merger, dates '
                'or equity inferred.'
            )
        )

        return (
            (
                'ekt',ids[0],
                'organization',parts[0].strip()
            ),
            mapping[predicates[0]],
            (
                'ekt',ids[1],
                'organization',parts[1].strip()
            ),
            'relation',
            raw
        )

    return None


# ATLAS FINAL AUTHORITY RECOVERY 3.0.6.2

DBNAME='atlas_knowledge_3062.sqlite'

_adapter3061=adapter

def adapter(row):

    old=_adapter3061(row)

    if old is not None:
        return old

    if row['collection']!='master:ekt_relations':
        return None

    if row['status']!='source_record':
        return None

    try:
        raw=json.loads(row['payload'])
    except (ValueError,TypeError):
        return None

    if not isinstance(raw,dict):
        return None

    pat=r'https?://semantics\.gr/authorities/organizations/(\d+)'

    keywords=str(raw.get('keywords',''))

    ids=re.findall(pat,keywords)
    source=re.fullmatch(pat,row['source'])
    parts=row['label'].split(' — ')

    prefix='https://www.semantics.gr/authorities/schemanamespaces/ekt#'

    mapping={
        prefix+'splitInto':
            'institutional_split_into',
        prefix+'absordedBy':
            'institutional_absorbed_by',
        prefix+'absorbedBy':
            'institutional_absorbed_by',
        prefix+'componentΟfΜerger':
            'institutional_component_of_merger',
        prefix+'componentOfMerger':
            'institutional_component_of_merger'
    }

    predicates=[
        x for x in keywords.split()
        if x in mapping
    ]

    if (
        len(ids)!=2
        or not source
        or source[1]!=ids[0]
        or len(parts)!=2
        or not all(x.strip() for x in parts)
        or len(predicates)!=1
    ):
        return None

    raw.update(
        date=None,
        source_status=row['status'],
        source_label=row['label'],
        source_detail=row['detail'],
        authority_predicate=predicates[0],
        recovery_adapter='3.0.6.2',
        limit=(
            'Authority catalogue relationship. '
            'No inferred legal identity, ownership '
            'or effective date.'
        )
    )

    return (
        ('ekt',ids[0],'organization',parts[0].strip()),
        mapping[predicates[0]],
        ('ekt',ids[1],'organization',parts[1].strip()),
        'relation',
        raw
    )


# ATLAS NETWORK COMPARISON 3.0.7

import re
from collections import defaultdict
from contextlib import closing

_read3062=read

def network_year(value):

    m=re.fullmatch(
        r'(\d{4})(?:-\d{2}(?:-\d{2})?)?',
        str(value or '').strip()
    )

    if not m:
        return None

    y=int(m[1])

    return y if 1<=y<=9999 else None


def network_period(raw):

    start=network_year(
        raw.get('date') or
        raw.get('start') or
        raw.get('year')
    )

    end=network_year(
        raw.get('end') or
        raw.get('end_year')
    )

    return start,end


def network_at(raw,y):

    if y is None:
        return True

    a,b=network_period(raw)

    if a is None:
        return False

    if b is not None:

        if b<a:
            return False

        return a<=y<=b

    return a==y


def network_compare(c,decisions,p):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    eid=p.get('id','')
    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    a=network_year(p.get('a'))
    b=network_year(p.get('b'))

    if p.get('a') and a is None:
        raise ValueError('Invalid first year')

    if p.get('b') and b is None:
        raise ValueError('Invalid second year')

    if b is not None and a is None:
        raise ValueError('First year required for comparison')

    category=p.get('category','all')

    if category not in ('all','ownership'):
        raise ValueError('Invalid network category')

    offset=max(0,int(p.get('offset',0)))
    limit=30

    groups_a=defaultdict(list)
    groups_b=defaultdict(list)

    inspected=0
    excluded=0
    undated=0

    rows=c.execute("""
        SELECT c.*,i.dataset,i.collection,i.pk,
               i.raw,i.url,i.record_kind,i.locator
        FROM claim c
        JOIN import_record i ON i.claim_id=c.id
        WHERE c.subject=? OR c.object=?
        ORDER BY c.id
    """,(eid,eid))

    for row in rows:

        inspected+=1

        raw=json.loads(row['raw'])

        state=decisions.get(
            row['id'],'unreviewed'
        )

        if (
            row['record_kind']!='relation'
            or row['polarity']!=1
            or not row['object']
            or row['subject']==row['object']
            or raw.get('graph_eligible') is False
            or state in ('rejected','contested')
        ):

            excluded+=1
            continue

        if (
            p.get('accepted')=='1'
            and state!='accepted'
        ):

            excluded+=1
            continue

        if (
            category=='ownership'
            and not ownership.classify(row,raw)
        ):

            excluded+=1
            continue

        if network_period(raw)[0] is None:
            undated+=1

        peer=(
            row['object']
            if row['subject']==eid
            else row['subject']
        )

        item={
            'id':row['id'],
            'predicate':row['predicate'],
            'direction':(
                'out'
                if row['subject']==eid
                else 'in'
            ),
            'decision':state,
            'date':raw.get('date') or raw.get('start'),
            'end':raw.get('end'),
            'percent':(
                ownership.percent(raw)
                if ownership.classify(row,raw)
                else None
            ),
            'summary':raw.get('summary'),
            'limit':raw.get('limit'),
            'pk':row['pk'],
            'url':row['url'],
            'locator':row['locator'],
            'collection':row['collection']
        }

        if network_at(raw,a):
            groups_a[peer].append(item)

        if b is not None and network_at(raw,b):
            groups_b[peer].append(item)

    ids_a=set(groups_a)
    ids_b=set(groups_b)

    peers=[]

    for peer in ids_a|ids_b:

        n=info(c,peer)

        if not n:
            continue

        left=groups_a.get(peer,[])
        right=groups_b.get(peer,[])

        peers.append({
            'node':n,
            'count_a':len(left),
            'count_b':len(right),
            'claims_a':left[:5],
            'claims_b':right[:5],
            'predicates_a':sorted({
                r['predicate'] for r in left
            }),
            'predicates_b':sorted({
                r['predicate'] for r in right
            })
        })

    peers.sort(key=lambda r:(
        -(bool(r['count_a']) and bool(r['count_b'])),
        -(r['count_a']+r['count_b']),
        r['node']['label'].casefold(),
        r['node']['id']
    ))

    return {
        'node':seed,
        'a':a,
        'b':b,
        'inspected':inspected,
        'excluded':excluded,
        'undated':undated,
        'peers_a':len(ids_a),
        'peers_b':len(ids_b),
        'common':len(ids_a&ids_b),
        'only_a':len(ids_a-ids_b),
        'only_b':len(ids_b-ids_a),
        'claims_a':sum(map(len,groups_a.values())),
        'claims_b':sum(map(len,groups_b.values())),
        'total':len(peers),
        'rows':peers[offset:offset+limit]
    }


def read(data,p):

    if p.get('mode')!='network_compare':
        return _read3062(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return network_compare(
                c,ownership.latest(rc),p
            )


# ATLAS ENTITY DIRECTORY 3.0.8

_query307_directory=query

def query(c,p):

    if p.get('mode')!='directory_summary':
        return _query307_directory(c,p)

    counts=dict(c.execute("""
        SELECT kind,count(*)
        FROM entity
        GROUP BY kind
        ORDER BY kind
    """).fetchall())

    return {
        'total':sum(counts.values()),
        'counts':counts,
        'identity_merges':False,
        'classification_basis':'recorded_entity_kind'
    }


# ATLAS HISTORICAL CLASSIFICATION 3.0.8.1

from collections import Counter, defaultdict


_query308_taxonomy=query

TAXONOMY_KINDS={
    'person',
    'organization',
    'government',
    'metric_or_group',
    'ambiguous',
    'unclassified'
}

def taxonomy_group(signals):

    kinds={s['kind'] for s in signals}

    if not kinds:
        return 'unclassified'

    if len(kinds)>1:
        return 'ambiguous'

    return next(iter(kinds))


def taxonomy_catalogue(c):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    nodes={
        r['id']:dict(r)
        for r in c.execute("""
            SELECT e.*,o.namespace,o.name_key
            FROM entity e
            JOIN entity_origin o
              ON o.entity_id=e.id
            WHERE e.kind='unresolved_name'
        """)
    }

    signals=defaultdict(list)
    seen=set()

    def add(eid,kind,reason,pk=None,
            claim_id=None,target=None):

        if eid not in nodes:
            return

        key=(
            eid,kind,reason,pk,
            claim_id,target
        )

        if key in seen:
            return

        seen.add(key)

        signals[eid].append({
            'kind':kind,
            'reason':reason,
            'pk':pk,
            'claim_id':claim_id,
            'target':target
        })

    # Same-name records are hints, not identity proof.
    for r in c.execute("""
        SELECT a.id AS source_id,
               b.id AS target_id,b.kind
        FROM entity a
        JOIN entity_origin ao ON ao.entity_id=a.id
        JOIN entity_origin bo
          ON bo.name_key=ao.name_key
        JOIN entity b ON b.id=bo.entity_id
        WHERE a.kind='unresolved_name'
          AND b.kind IN (
              'person','organization','government'
          )
          AND a.id<>b.id
          AND length(ao.name_key)>2
    """):

        add(
            r['source_id'],
            r['kind'],
            'same_name_typed_record',
            target=r['target_id']
        )

    rows=c.execute("""
        SELECT c.id,c.subject,c.object,
               c.predicate,c.polarity,
               i.raw,i.pk,i.collection,
               i.record_kind,i.url,i.locator
        FROM claim c
        JOIN import_record i ON i.claim_id=c.id
        WHERE c.subject IN (
            SELECT id FROM entity
            WHERE kind='unresolved_name'
        )
        OR c.object IN (
            SELECT id FROM entity
            WHERE kind='unresolved_name'
        )
    """)

    for r in rows:

        raw=json.loads(r['raw'])

        if r['polarity']!=1:
            continue

        a,b=r['subject'],r['object']

        def signal(eid,kind,reason):

            add(
                eid,kind,reason,
                pk=r['pk'],
                claim_id=r['id']
            )

        if r['predicate'] in (
            'recorded_office_in','recorded_office'
        ):

            if (
                a in nodes
                and isinstance(raw.get('person'),str)
                and norm(raw['person'])==
                    nodes[a]['name_key']
            ):

                signal(
                    a,'person',
                    'explicit_person_field'
                )

            if (
                b in nodes
                and isinstance(raw.get('government'),str)
                and norm(raw['government'])==
                    nodes[b]['name_key']
            ):

                signal(
                    b,'government',
                    'explicit_government_field'
                )

        if (
            raw.get('graph_endpoints')==
                'scoped_person_to_institution'
            and raw.get('identity_status')==
                'source_scoped_person'
            and a in nodes
            and isinstance(raw.get('subject'),str)
            and norm(raw['subject'])==
                nodes[a]['name_key']
        ):

            signal(
                a,'person',
                'source_scoped_person'
            )

        rule=ownership.classify(r,raw)

        if (
            rule is not None
            and r['predicate'] in (
                'reported_shareholding',
                'reported_equity_holding',
                'reported_subsidiary'
            )
            and raw.get('graph_endpoints')==
                'curated_institutional_labels'
        ):

            for eid in (a,b):

                signal(
                    eid,'organization',
                    'reported_institutional_equity_endpoint'
                )

        if (
            r['predicate']=='reported_sector_equity_aggregate'
            and raw.get('evidence_status')==
                'observed_sector_aggregate'
        ):

            signal(
                b,'metric_or_group',
                'explicit_sector_aggregate'
            )

    # Conservative label-based signals for further review.
    for eid,n in nodes.items():

        label=norm(n['label'])

        if (
            'portfolio sector' in label
            or label.endswith(' aggregate')
        ):

            add(
                eid,'metric_or_group',
                'aggregate_label_hint'
            )

    results=[]

    for eid,n in nodes.items():

        evidence=signals[eid]

        results.append({
            'node':n,
            'category':taxonomy_group(evidence),
            'signal_count':len(evidence),
            'signals':evidence[:12]
        })

    results.sort(key=lambda r:(
        -r['signal_count'],
        r['node']['name_key'],
        r['node']['id']
    ))

    return results


def query(c,p):

    if p.get('mode')!='taxonomy':
        return _query308_taxonomy(c,p)

    category=p.get('category','')

    if category and category not in TAXONOMY_KINDS:

        raise ValueError('Invalid taxonomy category')

    offset=max(0,int(p.get('offset',0)))
    q=norm(p.get('q',''))

    rows=taxonomy_catalogue(c)

    counts=dict(Counter(
        r['category'] for r in rows
    ))

    matched=[
        r for r in rows
        if (
            not category
            or r['category']==category
        )
        and (
            not q
            or q in r['node']['name_key']
        )
    ]

    if q:

        matched.sort(key=lambda r:(
            r['node']['name_key']!=q,
            -r['signal_count'],
            r['node']['name_key'],
            r['node']['id']
        ))

    return {
        'unresolved_total':len(rows),
        'counts':counts,
        'total':len(matched),
        'rows':matched[offset:offset+30],
        'classification_status':'candidate_only',
        'entity_types_changed':False
    }


# ATLAS RESEARCH INTELLIGENCE 3.0.9

from collections import Counter, defaultdict
from contextlib import closing
from datetime import date as audit_day
from decimal import Decimal
from pathlib import Path
import json
import sqlite3

_read3082_audit=read

AUDIT_CODES=(
    'polarity_disagreement',
    'share_percent_disagreement',
    'contested',
    'no_url',
    'local_locator_only',
    'no_date',
    'unknown_identity',
    'missing_share_percent',
    'missing_amount_unit',
    'unreviewed'
)

def audit_date(value):

    if not isinstance(value,str) or len(value)!=10:
        return None

    try:
        return audit_day.fromisoformat(value).isoformat()
    except ValueError:
        return None


def audit_items(rows,decisions,ownership):

    issues=[]
    groups=defaultdict(list)
    shares=defaultdict(list)
    reviewed=Counter()

    def add(code,items,note=''):

        issues.append({
            'code':code,
            'claims':items,
            'note':note
        })

    for r in rows:

        raw=json.loads(r['raw'])

        decision=decisions.get(
            r['id'],'unreviewed'
        )

        reviewed[decision]+=1

        item={
            k:r[k] for k in (
                'id','predicate','polarity',
                'pk','url','locator','collection',
                'subject_label','object_label'
            )
        }

        item.update(
            decision=decision,
            date=raw.get('date') or
                raw.get('start') or raw.get('year'),
            end=raw.get('end') or raw.get('end_year'),
            summary=raw.get('summary'),
            limit=raw.get('limit'),
            share_percent=raw.get('share_percent'),
            amount=raw.get('amount'),
            unit=raw.get('unit'),
            share_class=raw.get('share_class')
        )

        if decision=='rejected':
            continue

        if decision=='contested':
            add('contested',[item])

        if decision=='unreviewed':
            add('unreviewed',[item])

        if not r['url']:
            add('no_url',[item])

        if (
            not r['locator']
            or str(r['locator']).startswith(
                'Atlas record pk='
            )
        ):
            add('local_locator_only',[item])

        if network_period(raw)[0] is None:
            add('no_date',[item])

        if 'unresolved_name' in (
            r['subject_kind'],r['object_kind']
        ):
            add('unknown_identity',[item])

        eligible=ownership.classify(r,raw)

        if (
            eligible
            and r['predicate'] in (
                'reported_shareholding',
                'reported_equity_holding'
            )
            and ownership.percent(raw) is None
        ):
            add('missing_share_percent',[item])

        if (
            isinstance(raw.get('amount'),(int,float))
            and not isinstance(raw['amount'],bool)
            and not raw.get('unit')
        ):
            add('missing_amount_unit',[item])

        if (
            decision=='contested'
            or r['record_kind']!='relation'
            or raw.get('graph_eligible') is False
        ):
            continue

        day=audit_date(raw.get('date'))
        end=raw.get('end') or raw.get('end_year')

        if (
            not day
            or (end and not audit_date(end))
            or not r['object']
        ):
            continue

        scope=json.dumps({
            k:raw.get(k) for k in (
                'share_class','basis',
                'aggregation_scope','role',
                'office','scenario','unit'
            )
        },sort_keys=True,ensure_ascii=False)

        key=(
            r['subject'],r['predicate'],
            r['object'],day,end,scope
        )

        groups[key].append(item)

        share_class=raw.get('share_class')

        pct=ownership.percent(raw) if eligible else None

        if (
            eligible
            and r['predicate']=='reported_shareholding'
            and isinstance(share_class,str)
            and share_class.strip()
            and pct is not None
        ):

            skey=(
                r['subject'],r['object'],
                day,end,share_class,
                json.dumps(
                    raw.get('basis'),
                    sort_keys=True
                ),
                json.dumps(
                    raw.get('aggregation_scope'),
                    sort_keys=True
                )
            )

            shares[skey].append(
                (Decimal(pct),item)
            )

    for items in groups.values():

        if {r['polarity'] for r in items}=={-1,1}:

            add(
                'polarity_disagreement',
                items,
                'Same stored endpoints, predicate, date '
                'and selected qualifiers. Context review required.'
            )

    for items in shares.values():

        if len({v for v,r in items})>1:

            add(
                'share_percent_disagreement',
                [r for v,r in items],
                'Same stored shareholder, issuer, date '
                'and share class. Check basis and rounding.'
            )

    issues.sort(key=lambda i:(
        AUDIT_CODES.index(i['code']),
        str(i['claims'][0]['id'])
    ))

    return issues,dict(reviewed)


def research_audit(c,decisions,p):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    eid=p.get('id','')
    category=p.get('category','')

    if category and category not in AUDIT_CODES:

        raise ValueError('Invalid audit category')

    offset=max(0,int(p.get('offset',0)))

    node=info(c,eid) if eid else None

    if eid and not node:

        raise ValueError('Unknown entity')

    query="""
        SELECT c.id,c.subject,c.object,
               c.predicate,c.polarity,
               i.pk,i.raw,i.url,i.locator,
               i.collection,i.record_kind,
               es.label AS subject_label,
               eo.label AS object_label,
               es.kind AS subject_kind,
               eo.kind AS object_kind
        FROM claim c
        JOIN import_record i ON i.claim_id=c.id
        JOIN entity es ON es.id=c.subject
        LEFT JOIN entity eo ON eo.id=c.object
    """

    args=()

    if eid:

        query+=" WHERE c.subject=? OR c.object=?"
        args=(eid,eid)

    query+=" ORDER BY c.id"

    rows=list(c.execute(query,args))

    issues,reviewed=audit_items(
        rows,decisions,ownership
    )

    counts={
        code:0 for code in AUDIT_CODES
    }

    for issue in issues:
        counts[issue['code']]+=1

    matched=[
        issue for issue in issues
        if not category or issue['code']==category
    ]

    page=[]

    for issue in matched[offset:offset+25]:

        page.append({
            **issue,
            'claim_count':len(issue['claims']),
            'claims':issue['claims'][:12]
        })

    return {
        'node':node,
        'claim_total':len(rows),
        'issue_total':len(issues),
        'counts':counts,
        'reviewed':reviewed,
        'total':len(matched),
        'rows':page,
        'candidate_only':True,
        'automatic_decisions':False,
        'identity_merges':False
    }


def read(data,p):

    if p.get('mode')!='research_audit':

        return _read3082_audit(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return research_audit(
                c,ownership.latest(rc),p
            )


# ATLAS 3.2 DOSSIER

from collections import Counter as DossierCounter
from collections import defaultdict as DossierGroups
from contextlib import closing as dossier_closing
from pathlib import Path as DossierPath
import json as dossier_json
import sqlite3 as dossier_sqlite

_read309_dossier=read

DOSSIER_GROUPS={
 'family': 'father_of mother_of parent_of child_of son_of daughter_of sibling_of brother_of sister_of spouse_of married_to wife_of husband_of cousin_of relative_of family_of has_parent has_child has_spouse συγγενής_του πατέρας_του μητέρα_του σύζυγος_του',
 'ownership': 'reported_shareholding reported_equity_holding reported_subsidiary owns owned owner_of owned_by shareholder_of shareholder_in has_shareholder parent_company_of subsidiary_of beneficial_owner_of holds_shares_in holds_stake_in equity_stake_in',
 'roles': 'recorded_office_in recorded_office reported_board_appointment_control catalogued_role_at reported_affiliation member_of board_member_of director_of chairman_of president_of governor_of ceo_of manager_of employed_by worked_for appointed_by appointed_to founder_of founded founded_by served_as',
 'finance': 'reported_financing_operation reported_signed_loan signed_loan authorized_as_of disbursed_as_of long_term_debt_balance reported_conditional_credit lends_to loan_to borrows_from financed_by financed guaranteed_by guarantee_of reported_fund_units reported_sector_equity_aggregate',
 'institutions': 'institutional_parent_authority institutional_subunit_authority institutional_earlier_authority institutional_later_authority institutional_former_parent_authority institutional_former_subunit_authority institutional_product_of_split institutional_component_of_merger institutional_product_of_merger institutional_split_into institutional_absorbed_by catalogued_security_of'
}

DOSSIER_RULES={
    norm(p):k
    for k,ps in DOSSIER_GROUPS.items()
    for p in ps.split()
}

DOSSIER_CATEGORIES=(
    'family','ownership','roles','finance',
    'institutions','biography','other'
)

def dossier_category(r,ownership,raw):

    if r['record_kind']=='financial_observation':
        return 'finance'

    if ownership.classify(r,raw):
        return 'ownership'

    if r['predicate']=='biographical_catalogue_entry':
        return 'biography'

    return DOSSIER_RULES.get(
        norm(r['predicate']),'other'
    )

DOSSIER_SQL="""
 SELECT c.id,c.subject,c.object,c.literal,c.predicate,c.polarity,
 i.pk,i.raw,i.url,i.locator,i.collection,i.dataset,i.record_kind,
 a.label AS subject_label,a.kind AS subject_kind,
 b.label AS object_label,b.kind AS object_kind
 FROM claim c JOIN import_record i ON i.claim_id=c.id
 JOIN entity a ON a.id=c.subject
 LEFT JOIN entity b ON b.id=c.object
 WHERE c.subject=? OR c.object=? ORDER BY c.id
"""

def dossier_rows(c,decisions,eid):

    import atlas_ownership as ownership

    c.row_factory=dossier_sqlite.Row
    rows=[]

    for r in c.execute(DOSSIER_SQL,(eid,eid)):

        raw=dossier_json.loads(r['raw'])
        start,end=network_period(raw)

        peer=(
            r['object'] if r['subject']==eid
            else r['subject']
        )

        if peer==eid:
            peer=None

        category=dossier_category(r,ownership,raw)

        direction=(
            'self' if r['subject']==r['object']==eid
            else ('out' if r['subject']==eid else 'in')
        )

        decision=decisions.get(r['id'],'unreviewed')

        period=raw.get('date') or raw.get('start') or raw.get('year')

        value=raw.get('value')
        amount=raw.get('amount')

        summary=(
            raw.get('summary') or raw.get('note')
            or raw.get('detail') or raw.get('description')
        )

        rows.append(dict(
            id=r['id'],
            pk=r['pk'],
            predicate=r['predicate'],
            category=category,
            subject=r['subject'],
            object=r['object'],
            subject_label=r['subject_label'],
            object_label=r['object_label'],
            peer=peer,
            peer_label=(
                (r['object_label'] if direction=='out'
                else r['subject_label']) if peer else None
            ),
            direction=direction,
            decision=decision,
            polarity=r['polarity'],
            start=start,
            end=end,
            date=period,
            end_date=raw.get('end') or raw.get('end_year'),
            record_kind=r['record_kind'],
            dataset=r['dataset'],
            collection=r['collection'],
            url=r['url'],
            locator=r['locator'],
            value=value,
            amount=amount,
            unit=raw.get('unit'),
            share_percent=raw.get('share_percent'),
            summary=str(summary)[:1200] if summary is not None else '',
            status=raw.get('evidence_status') or raw.get('status') or '',
            literal=(
                str(r['literal'])[:800]
                if r['literal'] is not None
                and not summary
                and value is None
                and amount is None else None
            ),
            graph_eligible=bool(
                peer
                and r['record_kind']=='relation'
                and r['polarity']==1
                and raw.get('graph_eligible') is not False
                and decision not in ('rejected','contested')
            )
        ))

    return rows

def dossier_at(r,y):

    if y is None:
        return True

    if r['start'] is None:
        return False

    if r['end'] is None:
        return r['start']==y

    return r['start']<=y<=r['end']

def dossier_query(c,decisions,p):

    c.row_factory=dossier_sqlite.Row

    eid=p.get('id','')
    node=info(c,eid)

    if not node:
        raise ValueError('Unknown entity')

    rows=dossier_rows(c,decisions,eid)

    category=p.get('category','')
    review=p.get('review','')
    q=norm(p.get('q',''))

    if category and category not in DOSSIER_CATEGORIES:
        raise ValueError('Unknown category')

    if review not in (
        '','accepted','contested','rejected','unreviewed'
    ):
        raise ValueError('Unknown review state')

    y=network_year(p.get('year')) if p.get('year') else None

    if p.get('year') and y is None:
        raise ValueError('Invalid year')

    counts={k:0 for k in DOSSIER_CATEGORIES}
    peers=set()
    urls=set()
    dated=0

    for r in rows:

        counts[r['category']]+=1

        if r['peer']:
            peers.add(r['peer'])

        if r['url']:
            urls.add(r['url'])

        if r['start'] is not None:
            dated+=1

    matched=[
        r for r in rows
        if (not category or r['category']==category)
        and (not review or r['decision']==review)
        and dossier_at(r,y)
        and (
            not q or q in norm(
                ' '.join(
                    str(r[k] or '')
                    for k in (
                        'subject_label','object_label',
                        'predicate','summary'
                    )
                )
            )
        )
    ]

    matched.sort(key=lambda r:(
        r['start'] is None,
        -(r['start'] or 0),
        r['predicate'],
        r['id']
    ))

    offset=max(0,int(p.get('offset',0)))

    return dict(
        node=node,
        claim_total=len(rows),
        counts=counts,
        peer_count=len(peers),
        url_count=len(urls),
        dated=dated,
        reviewed=dict(
            DossierCounter(r['decision'] for r in rows)
        ),
        total=len(matched),
        rows=matched[offset:offset+25],
        offset=offset
    )

def dossier_compare(c,decisions,p):

    c.row_factory=dossier_sqlite.Row

    a,b=p.get('id',''),p.get('other','')

    na,nb=info(c,a),info(c,b)

    if not na or not nb or a==b:
        raise ValueError('Select two distinct stored entities')

    x=dossier_rows(c,decisions,a)
    y=dossier_rows(c,decisions,b)

    year=network_year(p.get('year')) if p.get('year') else None

    if p.get('year') and year is None:
        raise ValueError('Invalid year')

    def adjacent(rows,exclude):

        out=DossierGroups(list)

        for r in rows:

            if (
                r['graph_eligible']
                and r['peer']!=exclude
                and dossier_at(r,year)
            ):
                out[r['peer']].append(r)

        return out

    ga,gb=adjacent(x,b),adjacent(y,a)

    both=set(ga)&set(gb)

    common=[]

    for eid in both:

        common.append(dict(
            node=info(c,eid),
            count_a=len(ga[eid]),
            count_b=len(gb[eid]),
            a=ga[eid][:3],
            b=gb[eid][:3]
        ))

    common.sort(key=lambda r:(
        -(r['count_a']+r['count_b']),
        r['node']['label'].casefold(),
        r['node']['id']
    ))

    direct=[
        r for r in x
        if r['peer']==b and dossier_at(r,year)
    ]

    offset=max(0,int(p.get('offset',0)))

    return dict(
        a=na,b=nb,year=year,
        peers_a=len(ga),
        peers_b=len(gb),
        common_total=len(common),
        only_a=len(set(ga)-both),
        only_b=len(set(gb)-both),
        direct_total=len(direct),
        direct=direct[:10],
        rows=common[offset:offset+20],
        offset=offset,
        identity_merges=False
    )

def read(data,p):

    mode=p.get('mode')

    if mode not in ('dossier','dossier_compare'):
        return _read309_dossier(data,p)

    import atlas_ownership as ownership

    with dossier_closing(
        ownership.readonly(DossierPath(data)/DBNAME)
    ) as c:

        with dossier_closing(
            ownership.readonly(
                DossierPath(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            decisions=ownership.latest(rc)

            fn=(
                dossier_query if mode=='dossier'
                else dossier_compare
            )

            return fn(c,decisions,p)


# ATLAS QUANTITATIVE FOUNDATIONS 3.3

from fractions import Fraction as EconFraction
from decimal import Decimal as EconDecimal
from decimal import InvalidOperation as EconInvalid
from decimal import localcontext as econ_context
from collections import Counter as EconCounter
from collections import defaultdict as EconGroups
from contextlib import closing as econ_closing
from pathlib import Path as EconPath
import json as econ_json
import sqlite3 as econ_sqlite
import hashlib as econ_hash

_read32_economic=read

ECON_METHOD_VERSION='3.3.0'

ECON_STAGES={
    'signed_loan':'signed',
    'reported_signed_loan':'signed',
    'authorized_as_of':'authorized',
    'disbursed_as_of':'disbursed',
    'loan_request':'request',
    'requested_loan':'request',
    'loan_proposal':'proposal',
    'proposed_loan':'proposal',
    'approved_loan':'approved',
    'loan_approval':'approved',
    'long_term_debt_balance':'debt_stock',
    'reported_conditional_credit':'conditional',
    'reported_financing_operation':'unspecified_operation'
}

def econ_number(v):

    if (
        isinstance(v,bool)
        or not isinstance(v,(str,int,float,EconDecimal))
    ):
        return None

    try:

        d=EconDecimal(str(v))

        if (
            not d.is_finite()
            or abs(d.adjusted())>100
            or len(d.as_tuple().digits)>100
        ):
            return None

        return EconFraction(d)

    except (ValueError,EconInvalid,OverflowError):

        return None


def econ_text(v):

    if v is None:
        return None

    with econ_context() as ctx:

        ctx.prec=300

        s=format(
            EconDecimal(v.numerator)/
            EconDecimal(v.denominator),'f'
        )

    return s.rstrip('0').rstrip('.') if '.' in s else s


def econ_snapshot(items,share_class):

    groups={}

    for r in items:

        groups.setdefault(
            r['owner_id'],[]
        ).append(r)

    conflicts=[]
    missing=[]
    shares=[]
    invalid=[]

    for eid,rs in groups.items():

        values=set()

        for r in rs:

            v=econ_number(r['percent'])

            if v is None:

                values.add(None)

            elif not 0<=v<=100:

                invalid.append(eid)
                values.add(None)

            else:

                values.add(v)

        if None in values:
            missing.append(eid)

        known=values-{None}

        if len(known)>1:
            conflicts.append(eid)

        if len(known)==1:
            shares.append(next(iter(known)))

    total=sum(shares,EconFraction(0))

    blocked=bool(
        conflicts or missing or invalid
        or not share_class or total>100
    )

    return {
        'owners':len(groups),
        'claim_count':len(items),
        'conflicts':conflicts,
        'missing':missing,
        'invalid':invalid,
        'subtotal':None if blocked else econ_text(total),
        'difference_to_100':(
            None if blocked else econ_text(100-total)
        ),
        'partial_square_sum':(
            None if blocked else econ_text(
                sum((v*v for v in shares),EconFraction(0))
            )
        ),
        'over_100':total>100,
        'certified_complete':False,
        'identity_resolution':'stored_ids_only'
    }


def econ_dimensions(raw):

    return {
        k:raw.get(k)
        for k in (
            'share_class',
            'basis',
            'denominator',
            'aggregation_scope',
            'accounting_basis',
            'accounting_side',
            'perimeter',
            'price_basis',
            'scenario',
            'metric',
            'line_id'
        )
    }


def econ_stage(row):

    if row['record_kind']=='financial_observation':

        if row['predicate']=='balance_sheet_line':
            return 'balance_sheet_stock'

        return 'financial_observation'

    return ECON_STAGES.get(
        row['predicate'],'unclassified'
    )


def econ_evidence(r,raw,decision):

    return {
        'id':r['id'],
        'pk':r['pk'],
        'predicate':r['predicate'],
        'subject':r['subject'],
        'object':r['object'],
        'subject_label':r['subject_label'],
        'object_label':r['object_label'],
        'date':raw.get('date') or raw.get('year'),
        'end':raw.get('end') or raw.get('end_year'),
        'url':r['url'],
        'locator':r['locator'],
        'collection':r['collection'],
        'decision':decision,
        'polarity':r['polarity'],
        'evidence_status':raw.get('evidence_status'),
        'amount':raw.get('amount'),
        'value':raw.get('value'),
        'unit':raw.get('unit'),
        'dimensions':econ_dimensions(raw),
        'limit':raw.get('limit'),
        'summary':raw.get('summary')
    }


def econ_snapshot_key(r,raw):

    day=audit_date(raw.get('date'))

    if not day:
        return None

    if raw.get('end') or raw.get('end_year'):
        return None

    if not r['url'] or not r['locator']:
        return None

    return econ_json.dumps(
        [
            r['collection'],
            r['object'],
            r['url'],
            r['locator'],
            day,
            econ_dimensions(raw)
        ],
        sort_keys=True,
        ensure_ascii=False
    )


def economic_base(c,decisions,p):

    import atlas_ownership as ownership

    c.row_factory=econ_sqlite.Row

    eid=p.get('id','')
    node=info(c,eid)

    if not node:
        raise ValueError('Unknown entity')

    selected_year=(
        network_year(p.get('year'))
        if p.get('year') else None
    )

    if p.get('year') and selected_year is None:
        raise ValueError('Invalid year')

    stage=p.get('stage','')

    valid_stages=set(ECON_STAGES.values())|{
        'balance_sheet_stock',
        'financial_observation',
        'unclassified'
    }

    if stage and stage not in valid_stages:
        raise ValueError('Unknown stage')

    offset=max(0,int(p.get('offset',0)))
    snapshot_offset=max(
        0,int(p.get('snapshot_offset',0))
    )

    ledger=[]
    snapshots=EconGroups(list)
    exclusions=EconCounter()
    coverage=EconCounter()

    for r in c.execute(DOSSIER_SQL,(eid,eid)):

        raw=econ_json.loads(r['raw'])

        decision=decisions.get(
            r['id'],'unreviewed'
        )

        start,end=network_period(raw)

        if (
            selected_year is not None
            and not dossier_at(
                {'start':start,'end':end},
                selected_year
            )
        ):
            continue

        rule=ownership.classify(r,raw)

        category=dossier_category(
            r,ownership,raw
        )

        financial=(
            category in ('finance','ownership')
            or r['predicate'] in ECON_STAGES
            or r['record_kind']=='financial_observation'
        )

        if financial:

            item=econ_evidence(r,raw,decision)

            item['stage']=econ_stage(r)

            item['category']=category

            item['amount_numeric']=(
                econ_number(raw.get('amount')) is not None
            )

            item['value_numeric']=(
                econ_number(raw.get('value')) is not None
            )

            if r['predicate'] in (
                'reported_shareholding',
                'reported_equity_holding'
            ):

                item['share_percent']=raw.get('share_percent')

            else:

                item['share_percent']=None

            ledger.append(item)

            coverage['financial_claims']+=1

            numeric=(
                item['amount_numeric']
                or item['value_numeric']
            )

            if numeric:

                coverage['numeric_claims']+=1

                if not raw.get('unit'):

                    coverage['numeric_without_unit']+=1

                if not (
                    raw.get('basis')
                    or raw.get('accounting_basis')
                ):

                    coverage['numeric_without_basis']+=1

                if not (
                    raw.get('perimeter')
                    or raw.get('aggregation_scope')
                ):

                    coverage['numeric_without_perimeter']+=1

        # Only incoming observed shareholding snapshots.
        # Contractual subscriptions, votes, control,
        # subsidiary labels and sector aggregates are excluded.

        if (
            r['predicate']!='reported_shareholding'
            or r['object']!=eid
        ):
            continue

        if decision in ('rejected','contested'):

            exclusions['review_excluded']+=1
            continue

        if (
            not rule
            or rule[0]!='equity'
            or rule[1]!=1
            or raw.get('evidence_status')!='observed_shareholding'
        ):

            exclusions['not_eligible_observed_equity']+=1
            continue

        key=econ_snapshot_key(r,raw)

        if key is None:

            exclusions['incomplete_snapshot_scope']+=1
            continue

        item=econ_evidence(r,raw,decision)

        item['owner_id']=r['subject']
        item['owner_label']=r['subject_label']

        item['percent']=ownership.percent(raw)

        snapshots[key].append(item)

    groups=[]

    for key,items in snapshots.items():

        scope=econ_json.loads(key)

        share_class=scope[5].get('share_class')

        if not isinstance(share_class,str):
            share_class=None

        if share_class:
            share_class=share_class.strip() or None

        summary=econ_snapshot(items,share_class)

        groups.append({
            'id':econ_hash.sha256(
                key.encode('utf-8')
            ).hexdigest(),
            'collection':scope[0],
            'issuer':scope[1],
            'url':scope[2],
            'locator':scope[3],
            'date':scope[4],
            'dimensions':scope[5],
            'calculation':summary,
            'rows':sorted(
                items,
                key=lambda r:(
                    r['owner_label'].casefold(),
                    r['owner_id'],
                    r['id']
                )
            )
        })

    groups.sort(
        key=lambda r:(r['date'],r['id']),
        reverse=True
    )

    ledger.sort(
        key=lambda r:(
            str(r['date'] or ''),
            r['id']
        ),
        reverse=True
    )

    stage_counts=EconCounter(
        r['stage'] for r in ledger
    )

    filtered=[
        r for r in ledger
        if not stage or stage==r['stage']
    ]

    return {
        'node':node,
        'method_version':ECON_METHOD_VERSION,
        'year':selected_year,
        'snapshot_total':len(groups),
        'snapshots':groups[
            snapshot_offset:snapshot_offset+8
        ],
        'exclusions':dict(exclusions),
        'coverage':dict(coverage),
        'stage_counts':dict(stage_counts),
        'ledger_total':len(filtered),
        'ledger':filtered[offset:offset+25],
        'monetary_aggregation':False,
        'control_inference':False,
        'identity_merges':False
    }


def read(data,p):

    if p.get('mode')!='economic_base':

        return _read32_economic(data,p)

    import atlas_ownership as ownership

    with econ_closing(
        ownership.readonly(EconPath(data)/DBNAME)
    ) as c:

        with econ_closing(
            ownership.readonly(
                EconPath(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return economic_base(
                c,ownership.latest(rc),p
            )


# ATLAS CAPITAL NETWORK MATHEMATICS 3.4

from fractions import Fraction
from collections import defaultdict, Counter
from contextlib import closing
from pathlib import Path
import json
import sqlite3
import re

_read33_capital=read

CAPITAL_CLASSES={
    'paid_in_share_capital',
    'common_voting',
    'ordinary',
    'common',
    'equity'
}

def capital_products(edges,seed,direction,depth,cap=300):

    adj=defaultdict(list)

    for e in edges:

        a,b=e['a'],e['b']

        adj[a if direction=='out' else b].append(
            (b if direction=='out' else a,e)
        )

    for es in adj.values():

        es.sort(key=lambda t:(
            t[0],t[1]['a'],t[1]['b']
        ))

    paths=[]
    cycles=[]
    truncated=False

    def walk(nodes,chain,value):

        nonlocal truncated

        if len(chain)>=depth:
            return

        for peer,e in adj[nodes[-1]]:

            if len(paths)+len(cycles)>=cap:

                truncated=True
                return

            if peer in nodes:

                cycles.append({
                    'nodes':nodes+[peer],
                    'edges':chain+[e]
                })

                continue

            v=value*Fraction(e['percent'])/100

            paths.append({
                'nodes':nodes+[peer],
                'edges':chain+[e],
                'percent':str(v*100)
            })

            walk(nodes+[peer],chain+[e],v)

            if truncated:
                return

    walk([seed],[],Fraction(1))

    return paths,cycles,truncated


def capital_edges(c,decisions,day,share_class):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    sql=DOSSIER_SQL.replace(
        'WHERE c.subject=? OR c.object=?',
        """WHERE c.predicate IN (
            'reported_shareholding',
            'reported_equity_holding'
        )"""
    )

    groups=defaultdict(list)
    exclusions=Counter()

    for r in c.execute(sql):

        raw=json.loads(r['raw'])

        if audit_date(raw.get('date'))!=day:

            continue

        if raw.get('share_class')!=share_class:

            exclusions['different_or_unknown_class']+=1
            continue

        if raw.get('end') or raw.get('end_year'):

            exclusions['not_point_observation']+=1
            continue

        state=decisions.get(r['id'],'unreviewed')

        if state in ('rejected','contested'):

            exclusions['review_excluded']+=1
            continue

        rule=ownership.classify(r,raw)

        if (
            not rule or rule[0]!='equity'
            or rule[1]!=1
            or not r['object']
            or r['subject']==r['object']
            or r['polarity']!=1
            or not r['url']
            or not r['locator']
            or raw.get('evidence_status') not in (
                'observed_shareholding',
                'reported_equity_observation'
            )
        ):

            exclusions['ineligible']+=1
            continue

        pct=econ_number(ownership.percent(raw))

        evidence=econ_evidence(r,raw,state)

        evidence['percent']=(
            econ_text(pct) if pct is not None else None
        )

        groups[(r['subject'],r['object'])].append(
            (pct,evidence)
        )

    edges=[]

    for (a,b),items in groups.items():

        values={v for v,r in items}

        dimensions={
            json.dumps(
                r['dimensions'],
                sort_keys=True,
                ensure_ascii=False
            )
            for v,r in items
        }

        if (
            None in values
            or len(values)!=1
            or len(dimensions)!=1
        ):

            exclusions['ambiguous_edge']+=1
            continue

        v=next(iter(values))

        if not 0<=v<=100:

            exclusions['invalid_percent']+=1
            continue

        edges.append({
            'a':a,
            'b':b,
            'percent':econ_text(v),
            'evidence':[r for pct,r in items]
        })

    return edges,dict(exclusions)


def capital_continuations(c,decisions,eid):

    first=economic_base(c,decisions,{'id':eid})

    snapshots=list(first['snapshots'])

    for offset in range(8,first['snapshot_total'],8):

        snapshots.extend(
            economic_base(c,decisions,{
                'id':eid,
                'snapshot_offset':str(offset)
            })['snapshots']
        )

    groups=defaultdict(list)

    for s in snapshots:

        m=re.fullmatch(
            r'(.*(?:PDF page|page|σελίδα)\s+)(\d+)',
            str(s['locator']).strip(),
            re.I
        )

        cls=s['dimensions'].get('share_class')

        if (
            not m
            or not isinstance(cls,str)
            or not cls.strip()
        ):
            continue

        prefix=' '.join(
            m.group(1).split()
        ).casefold()

        key=(
            s['collection'],
            s['issuer'],
            s['date'],
            prefix,
            cls
        )

        groups[key].append(
            (int(m.group(2)),s)
        )

    candidates=[]

    for key,items in groups.items():

        pages=defaultdict(list)

        for page,s in items:

            pages[page].append(s)

        runs=[]

        for page in sorted(pages):

            if not runs or page!=runs[-1][-1]+1:

                runs.append([])

            runs[-1].append(page)

        for run in runs:

            if len(run)<2:
                continue

            parts=[
                s
                for page in run
                for s in pages[page]
            ]

            urls={s['url'] for s in parts}

            same_url=(
                len(urls)==1
                and all(urls)
            )

            same_dims=len({
                json.dumps(
                    s['dimensions'],
                    sort_keys=True,
                    ensure_ascii=False
                )
                for s in parts
            })==1

            multiple=any(
                len(pages[page])!=1
                for page in run
            )

            rows=[]
            owners=set()
            duplicate=False

            for s in parts:

                current={
                    r['owner_id']
                    for r in s['rows']
                }

                duplicate=(
                    duplicate
                    or bool(owners & current)
                )

                owners.update(current)

                rows.extend(s['rows'])

            blockers=[]

            if not same_url:
                blockers.append(
                    'different_source_urls'
                )

            if not same_dims:
                blockers.append(
                    'different_dimensions'
                )

            if multiple:
                blockers.append(
                    'multiple_snapshots_per_page'
                )

            if duplicate:
                blockers.append(
                    'overlapping_owner_ids'
                )

            calculation=(
                None if blockers
                else econ_snapshot(rows,key[4])
            )

            candidates.append({
                'date':key[2],
                'url':(
                    next(iter(urls))
                    if same_url else None
                ),
                'pages':run,
                'snapshots':[
                    s['id'] for s in parts
                ],
                'locators':[
                    s['locator'] for s in parts
                ],
                'share_class':key[4],
                'overlapping_owner_ids':duplicate,
                'calculation':calculation,
                'claims':rows,
                'status':'candidate_only',
                'source_table_verified':False,
                'scope_blockers':blockers,
                'scope_parts':[
                    {
                        'locator':s['locator'],
                        'url':s['url'],
                        'dimensions':s['dimensions']
                    }
                    for s in parts
                ]
            })

    candidates.sort(
        key=lambda r:(r['date'],r['pages']),
        reverse=True
    )

    return candidates


def capital_query(c,decisions,p):

    eid=p.get('id','')
    node=info(c,eid)

    if not node:

        raise ValueError('Unknown entity')

    day=audit_date(p.get('date'))

    if not day:

        raise ValueError('Exact date YYYY-MM-DD required')

    share_class=p.get(
        'share_class','paid_in_share_capital'
    )

    if share_class not in CAPITAL_CLASSES:

        raise ValueError('Unknown share class')

    direction=p.get('direction','in')

    if direction not in ('in','out'):

        raise ValueError('Invalid direction')

    depth=max(1,min(4,int(p.get('depth',3))))

    offset=max(0,int(p.get('offset',0)))

    edges,exclusions=capital_edges(
        c,decisions,day,share_class
    )

    paths,cycles,truncated=capital_products(
        edges,eid,direction,depth
    )

    paths.sort(key=lambda r:(
        len(r['edges']),r['nodes']
    ))

    def decorate(r):

        return {
            **r,
            'entities':[info(c,x) for x in r['nodes']]
        }

    output=[]

    for r in paths[offset:offset+25]:

        item=decorate(r)

        item['exact_fraction']=r['percent']

        item['percent']=econ_text(
            Fraction(r['percent'])
        )

        output.append(item)

    endpoints=Counter(
        r['nodes'][-1] for r in paths
    )

    return {
        'node':node,
        'date':day,
        'share_class':share_class,
        'direction':direction,
        'depth':depth,
        'path_total':len(paths),
        'direct_total':sum(
            len(r['edges'])==1 for r in paths
        ),
        'indirect_total':sum(
            len(r['edges'])>1 for r in paths
        ),
        'multi_path_endpoints':sum(
            n>1 for n in endpoints.values()
        ),
        'cycle_hits':len(cycles),
        'cycles':[decorate(r) for r in cycles[:10]],
        'truncated':truncated,
        'depth_limited':True,
        'exclusions':exclusions,
        'rows':output,
        'aggregation':False,
        'control_inference':False,
        'candidate_paths':True,
        'identity_merges':False
    }


def read(data,p):

    if p.get('mode') not in (
        'capital_paths','capital_continuations'
    ):

        return _read33_capital(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            decisions=ownership.latest(rc)

            if p.get('mode')=='capital_continuations':

                eid=p.get('id','')

                if not info(c,eid):

                    raise ValueError('Unknown entity')

                rows=capital_continuations(
                    c,decisions,eid
                )

                offset=max(0,int(p.get('offset',0)))

                return {
                    'total':len(rows),
                    'rows':rows[offset:offset+10],
                    'candidate_only':True
                }

            return capital_query(c,decisions,p)


# ATLAS 3.5 FINANCIAL CUBE

from collections import defaultdict as CubeGroups, Counter as CubeCounter
from contextlib import closing as cube_closing
from pathlib import Path as CubePath
from urllib.parse import urlsplit, urldefrag
import hashlib as cube_hash
import json as cube_json
import re as cube_re
import sqlite3 as cube_sqlite

_read34_cube=read
_cont34_cube=capital_continuations

CUBE_VERSION='3.5.0'

CUBE_SCOPE=(
    'unit','currency','accounting_basis','basis','perimeter',
    'aggregation_scope','price_basis','accounting_side',
    'line_id','metric','denominator','scenario',
    'share_class','measure','period_start','period_end',
    'instrument_id','contract_id'
)

def cube_key(x):

    return cube_json.dumps(
        x,ensure_ascii=False,sort_keys=True,
        separators=(',',':')
    )

def cube_digest(x):

    return cube_hash.sha256(
        cube_key(x).encode('utf-8')
    ).hexdigest()

def cube_present(x):

    return isinstance(x,str) and bool(x.strip())

def cube_pdf_document(url,locator):

    if not isinstance(url,str):
        return None

    try:
        u=urlsplit(url)
    except ValueError:
        return None

    m=cube_re.search(
        r'(?:PDF page|page|σελίδα)\s+(\d+)\s*$',
        str(locator),
        cube_re.I
    )

    if (
        u.scheme not in ('http','https')
        or not u.netloc
        or not u.path.lower().endswith('.pdf')
        or not m
        or u.fragment!='page='+m.group(1)
    ):
        return None

    return urldefrag(url)[0]

def capital_continuations(c,decisions,eid):

    rows=_cont34_cube(c,decisions,eid)

    for r in rows:

        if r['scope_blockers']!=['different_source_urls']:
            continue

        docs={
            cube_pdf_document(s['url'],s['locator'])
            for s in r['scope_parts']
        }

        if len(docs)!=1 or None in docs:
            continue

        r['document_url']=next(iter(docs))
        r['scope_blockers']=[]

        r['calculation']=econ_snapshot(
            r['claims'],r['share_class']
        )

        r['same_pdf_page_fragments']=True

    return rows

def cube_series(key,items,assume=False):

    scope=key['scope']

    groups=CubeGroups(list)

    missing=[
        k for k in (
            'unit','currency','price_basis',
            'accounting_basis','perimeter'
        )
        if not cube_present(scope[k])
    ]

    if (
        key['stage'] in (
            'financial_observation','balance_sheet_stock'
        )
        and not cube_present(scope['metric'])
    ):
        missing.append('metric')

    if (
        key['stage']=='balance_sheet_stock'
        and not cube_present(scope['line_id'])
    ):
        missing.append('line_id')

    for r in items:
        groups[r['day']].append(r)

    points=[]
    undated=[]

    for day,rs in groups.items():

        if day is None:
            undated.extend(rs)
            continue

        vs={
            econ_number(r['number'])
            for r in rs
        }

        blocked=any(r['blocked'] for r in rs)

        status=(
            'blocked' if blocked
            else 'conflict' if len(vs-{None})>1
            else 'missing' if None in vs
            else 'reported'
        )

        value=(
            econ_text(next(iter(vs)))
            if status=='reported'
            else None
        )

        points.append(dict(
            date=day,status=status,
            value=value,evidence=rs
        ))

    points.sort(key=lambda r:r['date'])

    changes=[]

    eligible=(
        key['stage'] in (
            'balance_sheet_stock','debt_stock'
        )
        and not {'metric','line_id'}.intersection(missing)
    )

    for a,b in zip(points,points[1:]):

        if (
            not eligible
            or a['value'] is None
            or b['value'] is None
        ):
            continue

        if not cube_present(scope['unit']):
            continue

        if missing and not assume:
            continue

        x=econ_number(a['value'])
        y=econ_number(b['value'])

        rel=(y-x)*100/x if x>0 else None

        changes.append(dict(
            start=a['date'],
            end=b['date'],
            delta=econ_text(y-x),
            percent_exact=(
                str(rel) if rel is not None else None
            ),
            conditional=bool(missing),
            claims=[
                r['id']
                for p in (a,b)
                for r in p['evidence']
            ]
        ))

    return dict(
        id=cube_digest(key),
        key=key,
        missing_dimensions=missing,
        point_count=len(points),
        undated_count=len(undated),
        points=points,
        undated=undated,
        changes=changes,
        comparable_stock=eligible and not missing
    )

def cube_query(c,decisions,p):

    c.row_factory=cube_sqlite.Row

    eid=p.get('id','')
    node=info(c,eid)

    if not node:
        raise ValueError('Unknown entity')

    assume=p.get('assume','0')=='1'
    requested=p.get('series','')

    groups=CubeGroups(list)
    counts=CubeCounter()
    stages=CubeCounter()

    for r in c.execute(DOSSIER_SQL,(eid,eid)):

        raw=cube_json.loads(r['raw'])
        stage=econ_stage(r)

        if stage=='unclassified':
            continue

        stages[stage]+=1

        if stage not in (
            'balance_sheet_stock',
            'debt_stock',
            'financial_observation'
        ):
            continue

        decision=decisions.get(
            r['id'],'unreviewed'
        )

        if decision=='rejected':

            counts['rejected']+=1
            continue

        counts['observation_claims']+=1

        fields=[
            k for k in ('value','amount')
            if raw.get(k) is not None
        ]

        if not fields:

            fields=[
                'value'
                if r['record_kind']=='financial_observation'
                else 'amount'
            ]

        for field in fields:

            scope={
                k:raw.get(k)
                for k in CUBE_SCOPE
            }

            key=dict(
                dataset=r['dataset'],
                collection=r['collection'],
                subject=r['subject'],
                object=r['object'],
                predicate=r['predicate'],
                stage=stage,
                field=field,
                scope=scope
            )

            if (
                stage in (
                    'financial_observation',
                    'balance_sheet_stock'
                )
                and not cube_present(scope['metric'])
            ):

                key['unspecified_metric_claim']=r['id']

            item=econ_evidence(r,raw,decision)

            day=audit_date(raw.get('date'))

            if raw.get('end') or raw.get('end_year'):
                day=None

            number=econ_number(raw.get(field))

            status=raw.get('source_status')

            blocked=(
                decision=='contested'
                or r['polarity']!=1
                or not r['url']
                or not r['locator']
                or raw.get('graph_eligible') is False
                or status in (
                    'missing','suppressed',
                    'not_reported','not_available'
                )
            )

            item.update(
                day=day,
                number=econ_text(number),
                blocked=bool(blocked),
                field=field
            )

            groups[cube_key(key)].append(item)

            counts['measure_records']+=1

    series=[
        cube_series(
            cube_json.loads(k),v,assume
        )
        for k,v in groups.items()
    ]

    series.sort(
        key=lambda s:(-s['point_count'],s['id'])
    )

    manifest=cube_digest(dict(
        method=CUBE_VERSION,
        entity=eid,
        assume=assume,
        series=series
    ))

    catalog=[
        {
            k:s[k]
            for k in (
                'id','key','missing_dimensions',
                'point_count','undated_count',
                'comparable_stock'
            )
        }
        for s in series
    ]

    offset=max(0,int(p.get('offset',0)))

    result=dict(
        node=node,
        method=CUBE_VERSION,
        fingerprint=manifest,
        assume=assume,
        counts=dict(counts),
        stage_counts=dict(stages),
        series_total=len(series),
        catalog=catalog[offset:offset+25],
        aggregation=False
    )

    if requested:

        s=next(
            (x for x in series if x['id']==requested),
            None
        )

        if s is None:
            raise ValueError('Unknown series')

        po=max(0,int(p.get('point_offset',0)))

        visible=s['points'][po:po+25]

        result['series']={
            **s,
            'points':visible,
            'changes':[
                x for x in s['changes']
                if x['end'] in {
                    r['date'] for r in visible
                }
            ],
            'undated':s['undated'][:25]
        }

    return result

def read(data,p):

    if p.get('mode')!='financial_cube':

        return _read34_cube(data,p)

    import atlas_ownership as ownership

    with cube_closing(
        ownership.readonly(CubePath(data)/DBNAME)
    ) as c:

        with cube_closing(
            ownership.readonly(
                CubePath(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return cube_query(
                c,ownership.latest(rc),p
            )


# ATLAS 3.6 TEMPORAL MULTIPLEX

from datetime import date as T36Date
from calendar import monthrange as t36_monthrange
from collections import defaultdict as T36Groups
from collections import Counter as T36Counter
from contextlib import closing as t36_closing
from pathlib import Path as T36Path
from itertools import combinations as t36_pairs
import sqlite3 as t36_sqlite
import json as t36_json
import re as t36_re

_read35_temporal=read

T36_LAYERS=(
    'family','ownership','roles',
    'finance','institutions','other'
)

T36_TENURE={
    norm(x) for x in (
        'recorded_office_in',
        'member_of',
        'board_member_of',
        'director_of',
        'chairman_of',
        'president_of',
        'governor_of',
        'ceo_of',
        'manager_of',
        'employed_by',
        'worked_for',
        'served_as'
    )
}

def t36_bounds(v):

    if (
        isinstance(v,bool)
        or not isinstance(v,(str,int))
    ):
        return None

    m=t36_re.fullmatch(
        r'(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?',
        str(v).strip()
    )

    if not m:
        return None

    try:

        y=int(m[1])
        mo=int(m[2]) if m[2] else None
        d=int(m[3]) if m[3] else None

        if d is not None:

            a=b=T36Date(y,mo,d)

        elif mo is not None:

            a=T36Date(y,mo,1)

            b=T36Date(
                y,mo,t36_monthrange(y,mo)[1]
            )

        else:

            a=T36Date(y,1,1)
            b=T36Date(y,12,31)

        return [a.toordinal(),b.toordinal()]

    except (ValueError,OverflowError):

        return None


def t36_field(raw,keys):

    values=[
        raw[k] for k in keys
        if k in raw
        and raw[k] is not None
        and raw[k]!=''
    ]

    if not values:

        return None,False

    bounds=[t36_bounds(v) for v in values]

    if any(b is None for b in bounds):

        return None,True

    lo=max(b[0] for b in bounds)
    hi=min(b[1] for b in bounds)

    return (
        ([lo,hi],False)
        if lo<=hi
        else (None,True)
    )


def t36_period(raw,tenure):

    s,bad1=t36_field(
        raw,('date','start','year')
    )

    e,bad2=t36_field(
        raw,('end','end_year')
    )

    if bad1 or bad2:

        return {'kind':'invalid'}

    if not s:

        return {'kind':'undated'}

    if not e:

        return {'kind':'point','start':s}

    if s[0]>=e[1]:

        return {'kind':'invalid'}

    if not tenure:

        return {
            'kind':'reported_range',
            'start':s,'end':e
        }

    return {
        'kind':'tenure',
        'start':s,'end':e
    }


def t36_overlap(a,b,window=None):

    if (
        a['kind']!='tenure'
        or b['kind']!='tenure'
    ):
        return None

    lo=max(a['start'][0],b['start'][0])
    hi=min(a['end'][1],b['end'][1])

    dlo=max(a['start'][1],b['start'][1])
    dhi=min(a['end'][0],b['end'][0])

    if window:

        lo=max(lo,window[0])
        hi=min(hi,window[1]+1)

        dlo=max(dlo,window[0])
        dhi=min(dhi,window[1]+1)

    if lo>=hi:

        return None

    iso=lambda n:T36Date.fromordinal(n).isoformat()

    return {
        'possible_start':iso(lo),
        'possible_end_exclusive':iso(hi),
        'possible_days':hi-lo,
        'minimum_days':max(0,dhi-dlo),

        'status':(
            'overlap_in_model'
            if dlo<dhi
            else 'possible_only'
        ),

        'minimum_start':(
            iso(dlo) if dlo<dhi else None
        ),

        'minimum_end_exclusive':(
            iso(dhi) if dlo<dhi else None
        )
    }


def t36_match(period,window):

    k=period['kind']

    if k in ('invalid','undated'):

        return k if window is None else None

    if k=='point':

        a,b=period['start']

        return (
            'point'
            if window is None
            or max(a,window[0])<=min(b,window[1])
            else None
        )

    if k=='reported_range':

        return (
            k
            if window is None
            or max(
                period['start'][0],window[0]
            )<min(
                period['end'][1],window[1]+1
            )
            else None
        )

    return (
        'tenure'
        if t36_overlap(period,period,window)
        else None
    )


def t36_role(r,raw):

    if norm(r['predicate']) not in T36_TENURE:

        return False

    if (
        r['subject_kind']!='person'
        or r['object_kind'] not in (
            'organization','government'
        )
    ):

        return False

    for k in (
        'status','evidence_status',
        'action','_extraction'
    ):

        v=raw.get(k)

        if (
            isinstance(v,str)
            and set(norm(v).split()) & {
                'proposed','requested','conditional',
                'alleged','possible','uncertain',
                'planned','nominee','nominated',
                'candidate','not','denied'
            }
        ):

            return False

    return True


def t36_query(c,decisions,p):

    import atlas_ownership as ownership

    c.row_factory=t36_sqlite.Row

    eid=p.get('id','')
    node=info(c,eid)

    if not node:

        raise ValueError('Unknown entity')

    when=p.get('when','')

    window=t36_bounds(when) if when else None

    if when and window is None:

        raise ValueError(
            'Use YYYY, YYYY-MM or YYYY-MM-DD'
        )

    layer=p.get('layer','')
    review=p.get('review','')

    if layer and layer not in T36_LAYERS:

        raise ValueError('Unknown layer')

    if review not in ('','accepted'):

        raise ValueError('Unknown review filter')

    offset=max(0,int(p.get('offset',0)))

    overlap_offset=max(
        0,int(p.get('overlap_offset',0))
    )

    sql=DOSSIER_SQL.replace(
        'WHERE c.subject=? OR c.object=?',
        "WHERE i.record_kind='relation' "
        "AND c.object IS NOT NULL"
    )

    assert sql!=DOSSIER_SQL

    rows=[]

    roles=T36Groups(list)

    direct=T36Counter()
    all_direct=T36Counter()

    peers=T36Groups(set)
    docs=T36Groups(set)
    peer_layers=T36Groups(set)

    coverage=T36Counter()

    orgs=set()

    for r in c.execute(sql):

        raw=t36_json.loads(r['raw'])

        state=decisions.get(
            r['id'],'unreviewed'
        )

        adjacent=eid in (
            r['subject'],r['object']
        )

        if adjacent:

            coverage['direct_relation_claims']+=1

        if (
            r['polarity']!=1
            or r['subject']==r['object']
            or raw.get('graph_eligible') is False
            or state in ('rejected','contested')
            or (
                review=='accepted'
                and state!='accepted'
            )
        ):

            if adjacent:

                coverage['excluded']+=1

            continue

        role=t36_role(r,raw)

        period=t36_period(raw,role)

        if (
            adjacent
            and norm(r['predicate']) in T36_TENURE
        ):

            coverage['role_predicate_claims']+=1

            if not role:

                coverage[
                    'role_type_or_status_excluded'
                ]+=1

            elif period['kind']!='tenure':

                coverage[
                    'role_without_usable_interval'
                ]+=1

            elif not r['url'] or not r['locator']:

                coverage[
                    'role_without_source'
                ]+=1

            else:

                coverage['role_with_interval']+=1

        if (
            role
            and period['kind']=='tenure'
            and r['url']
            and r['locator']
        ):

            item=econ_evidence(r,raw,state)

            item['period']=period

            roles[r['object']].append(item)

            if eid==r['subject']:

                orgs.add(r['object'])

        if not adjacent:

            continue

        cat=dossier_category(
            r,ownership,raw
        )

        if cat not in T36_LAYERS:

            cat='other'

        all_direct[cat]+=1

        status=t36_match(period,window)

        if not status:

            coverage[
                'outside_or_unknown_time'
            ]+=1

            continue

        peer=(
            r['object']
            if r['subject']==eid
            else r['subject']
        )

        direct[cat]+=1

        peers[cat].add(peer)

        peer_layers[peer].add(cat)

        if r['url']:

            docs[cat].add(r['url'])

        coverage[status]+=1

        if layer and layer!=cat:

            continue

        item=econ_evidence(r,raw,state)

        item.update(
            layer=cat,
            period=period,
            temporal_kind=status,
            peer=peer,

            peer_label=(
                r['object_label']
                if r['subject']==eid
                else r['subject_label']
            )
        )

        rows.append(item)

    if eid in roles:

        orgs.add(eid)

    overlaps=[]
    examined=0
    truncated=False

    for org in sorted(orgs):

        rs=roles[org]

        if org==eid:

            pairs=t36_pairs(rs,2)

        else:

            pairs=(
                (a,b)
                for a in rs
                if a['subject']==eid
                for b in rs
                if b['subject']!=eid
            )

        for a,b in pairs:

            if (
                examined>=50000
                or len(overlaps)>=1000
            ):

                truncated=True

                break

            examined+=1

            if a['subject']==b['subject']:

                continue

            hit=t36_overlap(
                a['period'],b['period'],window
            )

            if hit:

                overlaps.append(dict(
                    organization=info(c,org),
                    a=a,b=b,**hit
                ))

        if truncated:

            break

    overlaps.sort(
        key=lambda r:(
            r['possible_start'],
            r['a']['id'],
            r['b']['id']
        )
    )

    rows.sort(
        key=lambda r:(r['layer'],r['id'])
    )

    result=dict(

        node=node,
        when=when,
        review=review,
        layer=layer,

        coverage=dict(coverage),

        layers=[
            dict(
                layer=k,
                total=direct[k],
                all_time=all_direct[k],
                peers=len(peers[k]),
                urls=len(docs[k])
            )
            for k in T36_LAYERS
        ],

        peer_total=len(peer_layers),

        multiplex_peers=sum(
            len(v)>1
            for v in peer_layers.values()
        ),

        total=len(rows),

        overlap_total=len(overlaps),

        overlap_examined=examined,

        overlap_truncated=truncated,

        identity_merges=False,

        model=(
            'half-open bounds; '
            'no inferred continuation; '
            'claim pairs, not verified relationships'
        )
    )

    result['fingerprint']=cube_digest(dict(
        result=result,
        rows=rows,
        overlaps=overlaps
    ))

    result.update(

        rows=rows[offset:offset+25],

        overlaps=overlaps[
            overlap_offset:overlap_offset+20
        ]
    )

    return result


def read(data,p):

    if p.get('mode')!='temporal_layers':

        return _read35_temporal(data,p)

    import atlas_ownership as ownership

    with t36_closing(
        ownership.readonly(
            T36Path(data)/DBNAME
        )
    ) as c:

        with t36_closing(
            ownership.readonly(
                T36Path(data)/
                'atlas_review_304.sqlite'
            )
        ) as rc:

            return t36_query(
                c,ownership.latest(rc),p
            )


# ATLAS 3.7 NETWORK MATHEMATICS

from collections import deque, Counter, defaultdict
from fractions import Fraction
from contextlib import closing
from pathlib import Path
import json
import sqlite3

_read36_network_math=read

N37_VERSION='3.7.0'
N37_CAP=200

def n37_components(adj, removed=None):

    seen=set() if removed is None else {removed}

    groups=[]

    for u in sorted(adj):

        if u in seen:
            continue

        seen.add(u)
        q=deque([u])
        part=[]

        while q:

            v=q.popleft()
            part.append(v)

            for w in sorted(adj[v]):

                if w not in seen:

                    seen.add(w)
                    q.append(w)

        groups.append(sorted(part))

    return groups


def n37_metrics(adj):

    n=len(adj)

    between={v:Fraction(0) for v in adj}

    harmonic={}

    for s in sorted(adj):

        order=[]
        q=deque([s])

        dist={s:0}
        sigma={s:1}
        pred={v:[] for v in adj}

        while q:

            v=q.popleft()
            order.append(v)

            for w in sorted(adj[v]):

                if w not in dist:

                    dist[w]=dist[v]+1
                    sigma[w]=0
                    q.append(w)

                if dist[w]==dist[v]+1:

                    sigma[w]+=sigma[v]
                    pred[w].append(v)

        harmonic[s]=sum(
            (
                Fraction(1,d)
                for d in dist.values()
                if d
            ),
            Fraction(0)
        )/max(1,n-1)

        dep={v:Fraction(0) for v in order}

        for w in reversed(order):

            for v in pred[w]:

                dep[v]+=Fraction(
                    sigma[v],sigma[w]
                )*(1+dep[w])

            if w!=s:

                between[w]+=dep[w]

    comps=n37_components(adj)

    comp_size={
        v:len(c)
        for c in comps
        for v in c
    }

    choose2=lambda x:x*(x-1)//2

    base_pairs=sum(
        choose2(len(c))
        for c in comps
    )

    metrics={}

    for v in sorted(adj):

        k=len(adj[v])

        links=sum(
            len(adj[w]&adj[v])
            for w in adj[v]
        )//2

        after=n37_components(adj,v)

        lost=(
            base_pairs
            -(comp_size[v]-1)
            -sum(
                choose2(len(c))
                for c in after
            )
        )

        metrics[v]=dict(
            degree=k,

            harmonic=round(
                float(harmonic[v]),8
            ),

            betweenness=(
                round(
                    float(
                        between[v]/
                        ((n-1)*(n-2))
                    ),8
                )
                if n>2 else 0
            ),

            clustering=(
                round(links/choose2(k),8)
                if k>1 else 0
            ),

            articulation=(
                len(after)>len(comps)
            ),

            lost_pairs=lost,

            components_after=len(after),

            largest_after=max(
                map(len,after),default=0
            )
        )

    return metrics,comps


def n37_communities(adj):

    labels={v:v for v in adj}

    converged=False

    for step in range(20):

        changed=False

        for v in sorted(adj):

            votes=Counter(
                labels[w] for w in adj[v]
            )

            if not votes:
                continue

            best=min(
                votes,
                key=lambda k:(-votes[k],k)
            )

            if votes[best]>votes[labels[v]]:

                labels[v]=best
                changed=True

        if not changed:

            converged=True
            break

    groups={}

    for v,label in labels.items():

        groups.setdefault(label,[]).append(v)

    return sorted(
        (
            sorted(g)
            for g in groups.values()
        ),
        key=lambda g:(-len(g),g)
    ),converged


def n37_scope(adj,seed,radius,cap=200):

    seen={seed}

    order=[seed]

    frontier=[seed]

    for _ in range(radius):

        nxt=sorted(
            {
                w
                for v in frontier
                for w in adj.get(v,set())
            }-seen
        )

        seen.update(nxt)
        order.extend(nxt)

        frontier=nxt

    keep=set(order[:cap])

    sub={
        v:adj.get(v,set())&keep
        for v in sorted(keep)
    }

    return sub,len(order),len(order)>cap


def n37_query(c,decisions,p):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    radius=int(p.get('radius','1'))

    if radius not in (1,2):

        raise ValueError(
            'Radius must be 1 or 2'
        )

    when=p.get('when','')

    window=t36_bounds(when) if when else None

    if when and window is None:

        raise ValueError(
            'Use YYYY, YYYY-MM or YYYY-MM-DD'
        )

    layer=p.get('layer','')

    if layer and layer not in T36_LAYERS:

        raise ValueError('Unknown layer')

    review=p.get('review','')

    if review not in ('','accepted'):

        raise ValueError('Unknown review filter')

    sort=p.get('sort','betweenness')

    if sort not in (
        'degree','betweenness','harmonic',
        'clustering','lost_pairs'
    ):

        raise ValueError('Unknown sorting metric')

    offset=max(0,int(p.get('offset',0)))

    inspect_offset=max(
        0,int(p.get('inspect_offset',0))
    )

    sql=DOSSIER_SQL.replace(
        'WHERE c.subject=? OR c.object=?',
        "WHERE i.record_kind='relation' "
        "AND c.object IS NOT NULL"
    )

    assert sql!=DOSSIER_SQL

    adjacency=defaultdict(set)

    pairs=defaultdict(list)

    coverage=Counter()

    for r in c.execute(sql):

        coverage['scanned']+=1

        raw=json.loads(r['raw'])

        state=decisions.get(
            r['id'],'unreviewed'
        )

        a,b=r['subject'],r['object']

        if (
            r['polarity']!=1
            or a==b
            or raw.get('graph_eligible') is False
            or state in ('rejected','contested')
            or (
                review=='accepted'
                and state!='accepted'
            )
        ):

            coverage['excluded']+=1

            continue

        category=dossier_category(
            r,ownership,raw
        )

        if category not in T36_LAYERS:

            category='other'

        if layer and category!=layer:

            coverage['outside_layer']+=1

            continue

        period=t36_period(
            raw,t36_role(r,raw)
        )

        status=t36_match(
            period,window
        )

        if not status:

            coverage['outside_time']+=1

            continue

        pair=tuple(sorted((a,b)))

        adjacency[a].add(b)
        adjacency[b].add(a)

        item=econ_evidence(r,raw,state)

        item.update(
            layer=category,
            period=period,
            temporal_kind=status
        )

        pairs[pair].append(item)

    adj,reachable,truncated=n37_scope(
        adjacency,eid,radius,N37_CAP
    )

    selected=set(adj)

    selected_pairs={

        pair:sorted(
            rs,key=lambda r:r['id']
        )

        for pair,rs in sorted(pairs.items())

        if pair[0] in selected
        and pair[1] in selected
    }

    boundary_edges=sum(
        len(adjacency.get(v,set())-selected)
        for v in selected
    )

    metrics,components=n37_metrics(adj)

    communities,converged=n37_communities(adj)

    group_of={
        v:i+1
        for i,g in enumerate(communities)
        for v in g
    }

    nodes={v:info(c,v) for v in selected}

    rows=[]

    for v in sorted(selected):

        rows.append(dict(
            node=nodes[v],
            community=group_of[v],
            **metrics[v]
        ))

    rows.sort(
        key=lambda r:(
            -r[sort],
            -r['degree'],
            r['node']['id']
        )
    )

    total_edges=len(selected_pairs)

    claim_total=sum(
        len(rs)
        for rs in selected_pairs.values()
    )

    temporal_coverage=Counter(
        r['temporal_kind']
        for rs in selected_pairs.values()
        for r in rs
    )

    evidence_coverage=Counter()

    for rs in selected_pairs.values():

        for r in rs:

            evidence_coverage[
                'with_url_and_locator'
                if r['url'] and r['locator']
                else 'without_url_or_locator'
            ]+=1

            evidence_coverage[
                r['decision']
            ]+=1

    n=len(adj)

    fingerprint=cube_digest(dict(
        method=N37_VERSION,
        seed=eid,
        radius=radius,
        when=when,
        layer=layer,
        review=review,
        cap=N37_CAP,
        nodes=[
            nodes[v]
            for v in sorted(nodes)
        ],
        reachable=reachable,
        boundary_edges=boundary_edges,
        edges=[
            {
                'a':pair[0],
                'b':pair[1],
                'claims':rs
            }
            for pair,rs in selected_pairs.items()
        ]
    ))

    inspect=p.get('inspect') or eid

    if inspect not in selected:

        raise ValueError(
            'Inspected entity is outside graph'
        )

    neighbors=[]

    for v in sorted(adj[inspect]):

        rs=selected_pairs[
            tuple(sorted((inspect,v)))
        ]

        neighbors.append(dict(
            node=nodes[v],
            claim_total=len(rs),
            layers=sorted({
                r['layer'] for r in rs
            }),
            evidence=rs[:5]
        ))

    return dict(

        method=N37_VERSION,

        node=seed,

        radius=radius,

        when=when,

        layer=layer,

        review=review,

        fingerprint=fingerprint,

        graph=dict(
            nodes=n,
            edges=total_edges,
            claim_total=claim_total,
            reachable=reachable,
            truncated=truncated,
            cap=N37_CAP,
            boundary_edges=boundary_edges,

            density=(
                round(
                    2*total_edges/(n*(n-1)),8
                )
                if n>1 else 0
            ),

            components=len(components),

            largest_component=max(
                map(len,components),default=0
            ),

            communities=len(communities),

            community_converged=converged,

            articulation_points=sum(
                r['articulation']
                for r in metrics.values()
            )
        ),

        seed_metrics=metrics[eid],

        coverage=dict(coverage),

        temporal_coverage=dict(
            temporal_coverage
        ),

        evidence_coverage=dict(
            evidence_coverage
        ),

        community_sizes=[
            len(g) for g in communities
        ],

        rows=rows[offset:offset+25],

        total=len(rows),

        inspect=dict(
            node=nodes[inspect],
            metrics=metrics[inspect],
            total=len(neighbors),

            rows=neighbors[
                inspect_offset:inspect_offset+25
            ]
        ),

        model=dict(
            directed=False,
            weighted=False,
            observed_claim_projection=True,
            inferred_edges=False,
            identity_merges=False,
            community_method=(
                'deterministic local label propagation'
            ),
            global_centrality=False,
            causal_interpretation=False
        )
    )


def read(data,p):

    if p.get('mode')!='network_math':

        return _read36_network_math(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return n37_query(
                c,ownership.latest(rc),p
            )


# ATLAS 3.8 HISTORICAL SYSTEMS

from collections import defaultdict, Counter
from contextlib import closing
from pathlib import Path
import json, sqlite3

_read37_system=read
S38_CAP=50

def s38_snapshot(members, rows):

    inside=set(members)
    adj={v:set() for v in members}

    pairs=set()
    boundary=set()
    outside=set()

    layers=Counter()
    claims=0
    quality=Counter()

    for (a,b,layer),items in rows.items():

        claims+=len(items)
        layers[layer]+=1

        if a in inside and b in inside:

            pairs.add((a,b))
            adj[a].add(b)
            adj[b].add(a)

        else:

            boundary.add((a,b))
            outside.add(b if a in inside else a)

        for r in items:

            quality[r['temporal_kind']]+=1
            quality[r['decision']]+=1

            quality[
                'with_source'
                if r['url'] and r['locator']
                else 'missing_source'
            ]+=1

    comps=n37_components(adj)
    n=len(members)

    return dict(

        members=n,
        internal_pairs=len(pairs),
        boundary_pairs=len(boundary),
        outside_nodes=len(outside),
        layer_edges=len(rows),
        claims=claims,

        internal_density=(
            round(2*len(pairs)/(n*(n-1)),8)
            if n>1 else 0
        ),

        components=len(comps),
        isolates=sum(not x for x in adj.values()),
        largest=max(map(len,comps),default=0),

        layers={
            k:layers[k] for k in T36_LAYERS
        },

        coverage=dict(quality)
    )


def s38_compare(a,b,compared):

    ka,kb=set(a),set(b)

    return dict(

        common=len(ka&kb),
        only_a=len(ka-kb),
        only_b=len(kb-ka),
        union=len(ka|kb)

    ) if compared else None


def s38_candidates(c,p):

    q=norm(p.get('q',''))

    if len(q)<2:

        return {'rows':[]}

    c.row_factory=sqlite3.Row

    rs=c.execute("""
        SELECT e.id
        FROM entity e
        JOIN entity_origin o
        ON o.entity_id=e.id
        WHERE instr(o.name_key,?)>0
        ORDER BY
            CASE WHEN o.name_key=? THEN 0 ELSE 1 END,
            e.label,e.id
        LIMIT 40
    """,(q,q))

    return {
        'rows':[info(c,r['id']) for r in rs]
    }


def s38_query(c,decisions,p):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    seed=p.get('id','')

    members=sorted(set(

        [seed]+[
            x for x in
            p.get('members','').split('|')
            if x
        ]
    ))

    if len(members)>S38_CAP:

        raise ValueError(
            'Maximum 50 distinct members'
        )

    nodes={
        v:info(c,v) for v in members
    }

    if not all(nodes.values()):

        raise ValueError(
            'Unknown stored member ID'
        )

    a,b=p.get('a',''),p.get('b','')

    wa=t36_bounds(a) if a else None
    wb=t36_bounds(b) if b else None

    if (
        (a and wa is None)
        or (b and wb is None)
        or (b and not a)
    ):

        raise ValueError(
            'Use YYYY, YYYY-MM or YYYY-MM-DD; comparison requires A'
        )

    layer=p.get('layer','')
    review=p.get('review','')
    scope=p.get('scope','')

    if layer and layer not in T36_LAYERS:

        raise ValueError('Unknown layer')

    if (
        review not in ('','accepted')
        or scope not in ('','internal','boundary')
    ):

        raise ValueError('Unknown filter')

    offset=max(0,int(p.get('offset',0)))

    marks=','.join('?' for _ in members)

    sql=DOSSIER_SQL.replace(
        'WHERE c.subject=? OR c.object=?',

        "WHERE i.record_kind='relation' "
        "AND c.object IS NOT NULL "
        f"AND (c.subject IN ({marks}) "
        f"OR c.object IN ({marks}))"
    )

    assert sql!=DOSSIER_SQL

    aa=defaultdict(list)
    bb=defaultdict(list)
    excluded=Counter()

    for r in c.execute(sql,members+members):

        raw=json.loads(r['raw'])

        state=decisions.get(
            r['id'],'unreviewed'
        )

        excluded['examined']+=1

        if (
            r['polarity']!=1
            or r['subject']==r['object']
            or raw.get('graph_eligible') is False
            or state in ('rejected','contested')
            or (
                review=='accepted'
                and state!='accepted'
            )
        ):

            excluded['excluded']+=1
            continue

        cat=dossier_category(
            r,ownership,raw
        )

        if cat not in T36_LAYERS:

            cat='other'

        if layer and cat!=layer:

            excluded['outside_layer']+=1
            continue

        period=t36_period(
            raw,t36_role(r,raw)
        )

        kind_a=t36_match(period,wa)

        kind_b=(
            t36_match(period,wb)
            if b else None
        )

        if not kind_a and not kind_b:

            excluded['outside_time']+=1
            continue

        key=(
            *sorted((r['subject'],r['object'])),
            cat
        )

        item=econ_evidence(r,raw,state)
        item['period']=period

        if kind_a:

            aa[key].append(dict(
                item,temporal_kind=kind_a
            ))

        if kind_b:

            bb[key].append(dict(
                item,temporal_kind=kind_b
            ))

    inside=set(members)
    keys=set(aa)|set(bb)

    def edge_scope(k):

        return (
            'internal'
            if k[0] in inside and k[1] in inside
            else 'boundary'
        )

    ordered=sorted(
        keys,
        key=lambda k:(
            edge_scope(k)!='internal',k
        )
    )

    sha=cube_digest(dict(

        method='3.8.0',
        members=members,
        a=a,b=b,
        layer=layer,
        review=review,

        nodes=[
            nodes[v] for v in members
        ],

        edges=[
            {
                'key':k,
                'a':aa.get(k,[]),
                'b':bb.get(k,[])
            }
            for k in ordered
        ]
    ))

    selected=[
        k for k in ordered
        if not scope or edge_scope(k)==scope
    ]

    result=[]

    for k in selected[offset:offset+25]:

        x,y,l=k

        ar=aa.get(k,[])
        br=bb.get(k,[])

        result.append(dict(

            a=nodes.get(x) or info(c,x),
            b=nodes.get(y) or info(c,y),

            layer=l,
            scope=edge_scope(k),

            count_a=len(ar),
            count_b=len(br),

            evidence_a=ar[:5],
            evidence_b=br[:5]
        ))

    return dict(

        method='3.8.0',

        seed=nodes[seed],

        members=[
            nodes[v] for v in members
        ],

        a=a,b=b,
        layer=layer,
        review=review,
        scope=scope,

        snapshot_a=s38_snapshot(
            members,aa
        ),

        snapshot_b=(
            s38_snapshot(members,bb)
            if b else None
        ),

        comparison=s38_compare(
            aa,bb,bool(b)
        ),

        internal_comparison=s38_compare(
            {
                k for k in aa
                if edge_scope(k)=='internal'
            },
            {
                k for k in bb
                if edge_scope(k)=='internal'
            },
            bool(b)
        ),

        coverage=dict(excluded),

        total=len(selected),
        rows=result,
        fingerprint=sha,

        identity_merges=False,
        membership_inferred=False
    )


def read(data,p):

    if p.get('mode') not in (
        'historical_system',
        'system_candidates'
    ):

        return _read37_system(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        if p.get('mode')=='system_candidates':

            return s38_candidates(c,p)

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return s38_query(
                c,ownership.latest(rc),p
            )


# ATLAS 3.9 INTEGRATED RESEARCH ENGINE

from collections import Counter
from contextlib import closing
from pathlib import Path
import sqlite3

_read38_integrated=read

R39_VERSION='3.9.0'


def r39_checks(t,g,s,layer,single,radius):

    peers=(
        next(
            x['peers']
            for x in t['layers']
            if x['layer']==layer
        )
        if layer else t['peer_total']
    )

    checks={
        'seed_degree':
            g['seed_metrics']['degree']
            ==min(peers,N37_CAP-1)
    }

    if radius==1:

        checks['one_hop_nodes']=(
            g['graph']['nodes']
            ==min(peers+1,N37_CAP)
        )

    if single:

        checks['system_claims']=(
            s['claims']==t['total']
        )

        checks['system_boundary']=(
            s['boundary_pairs']==peers
        )

    return checks


def r39_inventory(c,decisions):

    c.row_factory=sqlite3.Row

    claims=c.execute(
        'SELECT count(*) FROM claim'
    ).fetchone()[0]

    entities=c.execute(
        'SELECT count(*) FROM entity'
    ).fetchone()[0]

    rows=[]

    for r in c.execute("""

        SELECT
            dataset,
            record_kind,
            count(*) AS total,

            sum(
                CASE
                WHEN url IS NOT NULL AND url<>''
                AND locator IS NOT NULL
                AND locator<>''
                THEN 1 ELSE 0 END
            ) AS with_locator

        FROM import_record

        GROUP BY dataset,record_kind

        ORDER BY dataset,record_kind

    """):

        rows.append(dict(r))

    reviews=Counter(
        decisions.get(r[0],'unreviewed')
        for r in c.execute(
            'SELECT id FROM claim'
        )
    )

    canonical={}

    for table in (
        'relation',
        'event',
        'interest',
        'money',
        'observation'
    ):

        canonical[table]=c.execute(
            'SELECT count(*) FROM '+table
        ).fetchone()[0]

    return dict(

        entities=entities,

        claims=claims,

        imported_records=sum(
            r['total'] for r in rows
        ),

        source_locators=sum(
            r['with_locator'] for r in rows
        ),

        review_states=dict(reviews),

        datasets=rows,

        canonical_tables=canonical,

        scope='knowledge_sidecar_only',

        source_locator_verified=False,

        complete_primary_source_coverage=False
    )


def r39_query(c,decisions,p):

    eid=p.get('id','')

    if not info(c,eid):

        raise ValueError('Unknown entity')

    radius=int(p.get('radius','1'))

    if radius not in (1,2):

        raise ValueError('Radius must be 1 or 2')

    system=s38_query(c,decisions,{

        'id':eid,

        'members':p.get('members',''),

        'a':p.get('a',''),

        'b':p.get('b',''),

        'layer':p.get('layer',''),

        'review':p.get('review','')
    })

    member_ids=sorted(
        r['id'] for r in system['members']
    )

    definition=dict(

        mode='research_bundle',

        id=eid,

        members='|'.join(member_ids),

        a=system['a'],

        b=system['b'],

        layer=system['layer'],

        review=system['review'],

        radius=str(radius)
    )

    periods=[

        ('a',system['a'],system['snapshot_a'])
    ]

    if system['b']:

        periods.append((

            'b',

            system['b'],

            system['snapshot_b']
        ))

    results={}

    warnings=[]

    for label,when,snapshot in periods:

        params=dict(

            id=eid,

            when=when,

            layer=system['layer'],

            review=system['review']
        )

        t=t36_query(
            c,decisions,params
        )

        g=n37_query(
            c,decisions,{
                **params,
                'radius':str(radius)
            }
        )

        checks=r39_checks(

            t,g,snapshot,

            system['layer'],

            len(member_ids)==1,

            radius
        )

        results[label]=dict(

            when=when,

            system=snapshot,

            temporal=dict(

                total=t['total'],

                peer_total_all_layers=t['peer_total'],

                multiplex_peers=t['multiplex_peers'],

                layers=t['layers'],

                overlap_total=t['overlap_total'],

                overlap_truncated=t['overlap_truncated'],

                coverage=t['coverage'],

                fingerprint=t['fingerprint']
            ),

            network=dict(

                graph=g['graph'],

                seed_metrics=g['seed_metrics'],

                temporal_coverage=g['temporal_coverage'],

                evidence_coverage=g['evidence_coverage'],

                model=g['model'],

                fingerprint=g['fingerprint']
            ),

            consistency=checks
        )

        for check,passed in checks.items():

            if not passed:

                warnings.append(
                    label+':engine_mismatch:'+check
                )

        if g['graph']['truncated']:

            warnings.append(
                label+':network_node_cap'
            )

        if g['graph']['boundary_edges']:

            warnings.append(
                label+':network_boundary'
            )

        if t['overlap_truncated']:

            warnings.append(
                label+':tenure_search_cap'
            )

        if snapshot['coverage'].get('unreviewed',0):

            warnings.append(
                label+':unreviewed_claims'
            )

        if snapshot['coverage'].get('missing_source',0):

            warnings.append(
                label+':missing_source_locator'
            )

        if not when:

            warnings.append(
                label+':all_periods_projection'
            )

    financial=cube_query(
        c,decisions,{
            'id':eid,
            'assume':'0'
        }
    )

    inventory=r39_inventory(
        c,decisions
    )

    if inventory['claims']!=inventory['imported_records']:

        warnings.append(
            'claim_import_record_count_difference'
        )

    if not any(
        inventory['canonical_tables'].values()
    ):

        warnings.append(
            'canonical_ontology_projection_empty'
        )

    manifest=dict(

        method=R39_VERSION,

        definition=definition,

        seed=system['seed'],

        members=system['members'],

        periods=results,

        comparison=system['comparison'],

        internal_comparison=system['internal_comparison'],

        system_fingerprint=system['fingerprint'],

        financial=dict(

            scope='seed_all_periods_strict',

            temporal_filters_applied=False,

            system_membership_applied=False,

            shared_review_filter_applied=False,

            conditional=False,

            series_total=financial['series_total'],

            counts=financial['counts'],

            stage_counts=financial['stage_counts'],

            fingerprint=financial['fingerprint']
        ),

        inventory=inventory,

        warnings=sorted(set(warnings)),

        limitations=[

            'System metrics describe explicit fixed members.',

            'Temporal and network metrics describe the seed.',

            'Network metrics describe a bounded undirected graph.',

            'Financial coverage is all-time and seed-only.',

            'The financial engine retains its own review rules.',

            'Inventory describes the knowledge sidecar, not the complete archive.',

            'The export contains summaries and engine fingerprints, not all evidence rows.',

            'Knowledge and review databases have separate read snapshots.',

            'No historical causality or power inference is made.'
        ]
    )

    return dict(

        method=R39_VERSION,

        fingerprint=cube_digest(manifest),

        consistent=all(

            passed

            for period in results.values()

            for passed in period['consistency'].values()
        ),

        manifest=manifest
    )


def read(data,p):

    if p.get('mode')!='research_bundle':

        return _read38_integrated(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            c.execute('PRAGMA query_only=ON')
            rc.execute('PRAGMA query_only=ON')

            c.execute('BEGIN')
            rc.execute('BEGIN')

            c.execute(
                'SELECT count(*) FROM claim'
            ).fetchone()

            decisions=ownership.latest(rc)

            return r39_query(
                c,decisions,p
            )


# ATLAS 4.1 CANONICAL ONTOLOGY PROJECTION

from contextlib import closing
from collections import Counter,defaultdict
from pathlib import Path
import sqlite3,json,re,hashlib

_read40_ontology=read

O41_VERSION='4.1.0'

O41_TABLES=(
    'relation','event','interest','money','observation'
)

O41_SCHEMA='''
CREATE TABLE ontology_projection_41(
    claim_id TEXT PRIMARY KEY REFERENCES claim(id),
    relation_id TEXT REFERENCES relation(id),
    interest_id TEXT REFERENCES interest(id),
    observation_id TEXT REFERENCES observation(id),
    stage TEXT NOT NULL,
    period_json TEXT NOT NULL,
    reasons_json TEXT NOT NULL,
    raw_sha256 TEXT NOT NULL,
    CHECK(length(raw_sha256)=64)
)
'''

def o41_observation(r,raw):

    if (
        r['record_kind']!='financial_observation'
        or r['object'] is not None
    ):
        return None

    if (
        raw.get('period_kind')!='annual'
        or raw.get('unit')!='minor_currency_units'
    ):
        return None

    y=raw.get('year')

    if type(y) is not int or not 1<=y<=9999:
        return None

    if any(
        raw.get(k) is not None
        for k in (
            'date','start','end','end_year',
            'period_start','period_end',
            'line_id','accounting_side',
            'price_basis','scenario','denominator',
            'aggregation_scope','basis'
        )
    ):
        return None

    vals=[
        raw.get(k)
        for k in (
            'metric','currency',
            'perimeter','accounting_basis'
        )
    ]

    if not all(
        isinstance(v,str) and v.strip()
        for v in vals
    ):
        return None

    if not re.fullmatch('[A-Z]{3}',vals[1]):
        return None

    status=raw.get('observation_status')
    value=raw.get('value_minor')

    if status=='observed':

        if (
            type(value) is not int
            or not -(2**63)<=value<2**63
        ):
            return None

    elif status in ('missing','suppressed'):

        if value is not None:
            return None

    else:

        return None

    if (
        raw.get('value') is not None
        or raw.get('amount') is not None
    ):
        return None

    return (
        (
            r['subject'],
            vals[0],y,vals[1],vals[2],vals[3]
        ),
        value,
        status
    )


def o41_interest(r,raw,ownership):

    if (
        r['predicate']!='reported_shareholding'
        or raw.get('evidence_status')!='observed_shareholding'
    ):
        return None

    if ownership.classify(r,raw)!=('equity',1):
        return None

    cls=raw.get('share_class')

    if not isinstance(cls,str) or not cls.strip():
        return None

    pct=econ_number(raw.get('share_percent'))

    if (
        pct is None
        or not 0<=pct<=100
        or (pct*100).denominator!=1
    ):
        return None

    basis=json.dumps({
        'reported_share_class':cls,
        'reported_basis':raw.get('basis'),
        'reported_denominator':raw.get('denominator')
    },sort_keys=True,ensure_ascii=False)

    return basis,int(pct*100)


def o41_year_bounds(period):

    if period['kind']!='tenure':
        return (None,None,None,None)

    years=tuple(
        T36Date.fromordinal(v).year
        for v in period['start']+period['end']
    )

    a,b,c,d=years

    # The original TB-064 schema requires these
    # strict year-bound inequalities.

    if a<=b and c<=d and a<d and b<c:
        return years

    return (None,None,None,None)


def o41_counts(c):

    return {
        t:c.execute(
            'SELECT count(*) FROM '+t
        ).fetchone()[0]
        for t in O41_TABLES
    }


def o41_build(c):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    assert not any(o41_counts(c).values()),(
        'Canonical tables already populated'
    )

    c.execute(O41_SCHEMA)

    c.execute('''
        CREATE INDEX ontology41_stage
        ON ontology_projection_41(stage)
    ''')

    sql=DOSSIER_SQL.replace(
        'WHERE c.subject=? OR c.object=?',
        'WHERE 1=1'
    )

    assert sql!=DOSSIER_SQL

    reasons=Counter()
    observations=defaultdict(list)

    for r in c.execute(sql):

        raw=json.loads(r['raw'])
        cid=r['id']

        rel=None
        intr=None
        obs=None

        notes=[]

        stage=econ_stage(r)

        period=t36_period(
            raw,t36_role(r,raw)
        )

        eligible=(
            r['polarity']==1
            and raw.get('graph_eligible') is not False
        )

        if not eligible:

            notes.append(
                'negative_or_graph_excluded'
            )

        if (
            eligible
            and r['record_kind']=='relation'
            and r['object']
            and r['subject']!=r['object']
        ):

            rel='rel:'+cid

            bounds=o41_year_bounds(period)

            c.execute(
                'INSERT INTO relation VALUES(?,?,?,?,?,?)',
                (rel,cid,*bounds)
            )

            if period['kind']=='tenure' and bounds[0] is None:

                notes.append(
                    'interval_not_representable_in_year_schema'
                )

            if period['kind']=='point':

                notes.append(
                    'point_date_preserved_in_projection'
                )

            if (
                r['subject_kind']=='unresolved_name'
                or r['object_kind']=='unresolved_name'
            ):

                notes.append(
                    'unresolved_identity_preserved'
                )

            result=o41_interest(
                r,raw,ownership
            )

            if result is not None:

                basis,bps=result

                c.execute(
                    'INSERT INTO interest VALUES(?,?,?,?)',
                    (rel,'equity',basis,bps)
                )

                intr=rel

            elif r['predicate']=='reported_shareholding':

                notes.append(
                    'interest_requires_explicit_exact_basis'
                )

        elif r['record_kind']=='relation':

            notes.append(
                'relation_not_projected'
            )

        if (
            eligible
            and r['record_kind']=='financial_observation'
        ):

            candidate=o41_observation(r,raw)

            if candidate:

                key,value,status=candidate

                observations[key].append(
                    (cid,value,status)
                )

                notes.append(
                    'observation_pending_uniqueness_check'
                )

            else:

                notes.append(
                    'observation_scope_or_unit_incomplete'
                )

        if stage in (
            'request','proposal','approved',
            'signed','authorized','disbursed',
            'conditional','unspecified_operation'
        ):

            notes.append(
                'event_candidate_requires_explicit_event_identity'
            )

            if raw.get('amount') is not None:

                notes.append(
                    'money_candidate_original_amount_retained'
                )

        if not notes:

            notes.append('claim_retained')

        c.execute('''
            INSERT INTO ontology_projection_41
            VALUES(?,?,?,?,?,?,?,?)
        ''',(
            cid,rel,intr,obs,stage,

            json.dumps(
                period,sort_keys=True
            ),

            json.dumps(
                notes,ensure_ascii=False
            ),

            hashlib.sha256(
                r['raw'].encode('utf-8')
            ).hexdigest()
        ))

    for key,items in observations.items():

        for cid,value,status in items:

            row=c.execute('''
                SELECT reasons_json
                FROM ontology_projection_41
                WHERE claim_id=?
            ''',(cid,)).fetchone()

            notes=json.loads(row[0])

            notes.remove(
                'observation_pending_uniqueness_check'
            )

            if len(items)!=1:

                notes.append(
                    'observation_duplicate_or_conflicting_key'
                )

                oid=None

            else:

                oid='obs:'+cid

                entity,metric,y,currency,perimeter,basis=key

                c.execute('''
                    INSERT INTO observation
                    VALUES(?,?,?,?,?,?,?,?,?,?)
                ''',(
                    oid,entity,metric,y,value,
                    currency,perimeter,basis,status,cid
                ))

                notes.append(
                    'observation_projected'
                )

            c.execute('''
                UPDATE ontology_projection_41
                SET observation_id=?,reasons_json=?
                WHERE claim_id=?
            ''',(
                oid,json.dumps(notes),cid
            ))

    for row in c.execute(
        'SELECT reasons_json FROM ontology_projection_41'
    ):

        reasons.update(
            json.loads(row[0])
        )

    return dict(
        counts=o41_counts(c),
        reasons=dict(reasons),
        total=c.execute('''
            SELECT count(*)
            FROM ontology_projection_41
        ''').fetchone()[0]
    )


def o41_verify(c):

    assert c.execute(
        'PRAGMA integrity_check'
    ).fetchone()[0]=='ok'

    assert not list(
        c.execute('PRAGMA foreign_key_check')
    )

    total=c.execute(
        'SELECT count(*) FROM claim'
    ).fetchone()[0]

    assert c.execute('''
        SELECT count(*)
        FROM ontology_projection_41
    ''').fetchone()[0]==total

    assert c.execute('''
        SELECT count(*)
        FROM ontology_projection_41 p
        LEFT JOIN import_record i
        ON i.claim_id=p.claim_id
        WHERE i.claim_id IS NULL
    ''').fetchone()[0]==0

    assert c.execute('''
        SELECT count(*)
        FROM ontology_projection_41 p
        JOIN relation r ON r.id=p.relation_id
        WHERE r.claim_id<>p.claim_id
    ''').fetchone()[0]==0

    assert c.execute('''
        SELECT count(*)
        FROM relation r
        LEFT JOIN ontology_projection_41 p
        ON p.relation_id=r.id
        WHERE p.claim_id IS NULL
    ''').fetchone()[0]==0

    assert c.execute('''
        SELECT count(*)
        FROM interest
        WHERE kind<>'equity'
           OR bps IS NULL
           OR bps<0 OR bps>10000
    ''').fetchone()[0]==0

    for raw,digest in c.execute('''
        SELECT i.raw,p.raw_sha256
        FROM ontology_projection_41 p
        JOIN import_record i
        ON i.claim_id=p.claim_id
    '''):

        assert hashlib.sha256(
            raw.encode('utf-8')
        ).hexdigest()==digest

    counts=o41_counts(c)

    assert counts['relation']>0
    assert counts['interest']>0
    assert counts['interest']<=counts['relation']

    return counts


def o41_query(c,decisions,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')
    node=info(c,eid)

    if not node:

        raise ValueError('Unknown entity')

    offset=max(0,int(p.get('offset',0)))

    sql='''
        FROM ontology_projection_41 p
        JOIN claim c ON c.id=p.claim_id
        JOIN import_record i ON i.claim_id=c.id
        JOIN entity a ON a.id=c.subject
        LEFT JOIN entity b ON b.id=c.object
        LEFT JOIN interest t ON t.id=p.interest_id
        WHERE c.subject=? OR c.object=?
    '''

    args=(eid,eid)

    counts=c.execute('''
        SELECT count(*) AS total,
            count(p.relation_id) AS relations,
            count(p.interest_id) AS interests,
            count(p.observation_id) AS observations
    '''+sql,args).fetchone()

    result=[]

    for r in c.execute('''
        SELECT p.*,c.predicate,c.polarity,
            a.label AS subject_label,
            b.label AS object_label,
            i.pk,i.url,i.locator,
            i.collection,i.dataset,
            t.bps,t.basis
    '''+sql+'''
        ORDER BY p.claim_id
        LIMIT 25 OFFSET ?
    ''',args+(offset,)):

        item=dict(r)

        item['decision']=decisions.get(
            r['claim_id'],'unreviewed'
        )

        item['reasons']=json.loads(
            item.pop('reasons_json')
        )

        item['period']=json.loads(
            item.pop('period_json')
        )

        result.append(item)

    return dict(
        method=O41_VERSION,
        node=node,
        counts=dict(counts),
        total=counts['total'],
        rows=result,
        canonical_counts=o41_counts(c),
        projection_only=True,
        historical_verification=False,
        identity_merges=False
    )


def read(data,p):

    if p.get('mode')!='ontology_projection':

        return _read40_ontology(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return o41_query(
                c,ownership.latest(rc),p
            )


# ATLAS 4.2 EVIDENCE ARCHITECTURE

from urllib.parse import urlsplit, urldefrag
from contextlib import closing
from itertools import zip_longest
from pathlib import Path
import sqlite3,hashlib,json,re

_read41_evidence=read

E42_DB='atlas_evidence_42.sqlite'

E42_SCHEMA='''
CREATE TABLE document(
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL
);

CREATE TABLE anchor(
    claim_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES document(id),
    pk INTEGER,
    url TEXT NOT NULL,
    locator TEXT NOT NULL,
    physical_page INTEGER,
    state TEXT NOT NULL,
    CHECK(physical_page IS NULL OR physical_page>0)
);

CREATE INDEX anchor_document ON anchor(document_id);

CREATE TABLE local_file(
    path TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    kind TEXT NOT NULL
);

CREATE TABLE version(
    document_id TEXT NOT NULL REFERENCES document(id),
    sha256 TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    path TEXT NOT NULL,
    final_url TEXT NOT NULL,
    retrieved TEXT NOT NULL,
    validation TEXT NOT NULL,
    page_count INTEGER,
    PRIMARY KEY(document_id,sha256)
);

CREATE TABLE attempt(
    document_id TEXT PRIMARY KEY REFERENCES document(id),
    status TEXT NOT NULL,
    detail TEXT NOT NULL
);

CREATE TABLE meta(
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
'''

def e42_reference(url,locator):

    url=str(url or '')
    locator=str(locator or '')

    try:

        u=urlsplit(url)

        remote=(
            u.scheme in ('http','https')
            and bool(u.netloc)
            and not u.username
            and not u.password
        )

    except ValueError:

        remote=False
        u=None

    pdf=bool(
        remote
        and u.path.lower().endswith('.pdf')
    )

    fragment=(
        re.fullmatch(
            r'page=([1-9][0-9]{0,6})',
            u.fragment
        )
        if pdf else None
    )

    loc=re.findall(
        r'(?i)\bPDF\s+page\s+([1-9][0-9]{0,6})\b',
        locator
    )

    pages=set(map(int,loc))

    if fragment:

        pages.add(int(fragment[1]))

    doc=urldefrag(url)[0] if fragment else url

    page=(
        next(iter(pages))
        if pdf and len(pages)==1
        else None
    )

    state=(
        'conflicting_page_references'
        if pdf and len(pages)>1
        else 'pdf_page_candidate'
        if page
        else 'unverified_remote_reference'
        if remote
        else 'local_or_unknown_reference'
    )

    return (
        doc,
        'pdf' if pdf else
        'remote' if remote else
        'local_or_unknown',
        page,
        state
    )


def e42_id(text):

    return hashlib.sha256(
        text.encode('utf-8')
    ).hexdigest()


def e42_build_refs(c,k):

    c.executescript(E42_SCHEMA)

    for cid,pk,url,locator in k.execute('''
        SELECT claim_id,pk,url,locator
        FROM import_record
        ORDER BY claim_id
    '''):

        url=str(url or '')
        locator=str(locator or '')

        doc,kind,page,state=e42_reference(
            url,locator
        )

        did=e42_id(doc)

        c.execute(
            'INSERT OR IGNORE INTO document VALUES(?,?,?)',
            (did,doc,kind)
        )

        c.execute(
            'INSERT INTO anchor VALUES(?,?,?,?,?,?,?)',
            (
                cid,did,pk,url,locator,
                page,state
            )
        )


def e42_check(c,k):

    assert c.execute(
        'PRAGMA integrity_check'
    ).fetchone()[0]=='ok'

    assert not list(
        c.execute('PRAGMA foreign_key_check')
    )

    rows=c.execute('''
        SELECT claim_id,pk,url,locator
        FROM anchor
        ORDER BY claim_id
    ''')

    expected=k.execute('''
        SELECT claim_id,pk,
            coalesce(url,''),
            coalesce(locator,'')
        FROM import_record
        ORDER BY claim_id
    ''')

    for a,b in zip_longest(rows,expected):

        assert (
            a is not None
            and b is not None
            and tuple(a)==tuple(b)
        )

    for cid,doc,url,locator,page,state,docurl,kind in c.execute('''
        SELECT a.claim_id,a.document_id,
            a.url,a.locator,a.physical_page,a.state,
            d.url,d.kind
        FROM anchor a
        JOIN document d ON d.id=a.document_id
    '''):

        assert e42_reference(
            url,locator
        )==(docurl,kind,page,state)

        assert doc==e42_id(docurl)

    return c.execute(
        'SELECT count(*) FROM anchor'
    ).fetchone()[0]


def e42_stats(c):

    c.row_factory=sqlite3.Row

    counts={}

    for table in (
        'document','anchor','local_file',
        'version','attempt'
    ):

        counts[table]=c.execute(
            'SELECT count(*) FROM '+table
        ).fetchone()[0]

    counts['distinct_local_hashes']=c.execute('''
        SELECT count(DISTINCT sha256)
        FROM local_file
    ''').fetchone()[0]

    counts['distinct_version_hashes']=c.execute('''
        SELECT count(DISTINCT sha256)
        FROM version
    ''').fetchone()[0]

    counts['anchors_with_retrieved_document']=c.execute('''
        SELECT count(*)
        FROM anchor a
        WHERE EXISTS(
            SELECT 1 FROM version v
            WHERE v.document_id=a.document_id
        )
    ''').fetchone()[0]

    counts['certified_spatial_anchors']=0

    return dict(

        method='4.2.0',

        counts=counts,

        states={
            r[0]:r[1]
            for r in c.execute('''
                SELECT state,count(*)
                FROM anchor
                GROUP BY state
                ORDER BY state
            ''')
        },

        document_kinds={
            r[0]:r[1]
            for r in c.execute('''
                SELECT kind,count(*)
                FROM document
                GROUP BY kind
                ORDER BY kind
            ''')
        },

        acquisition=[
            dict(r)
            for r in c.execute('''
                SELECT d.url,a.status,a.detail
                FROM attempt a
                JOIN document d
                ON d.id=a.document_id
                ORDER BY d.url
            ''')
        ],

        metadata={
            r[0]:json.loads(r[1])
            for r in c.execute(
                'SELECT key,value FROM meta ORDER BY key'
            )
        },

        local_file_association_inferred=False,

        historical_verification=False
    )


def e42_versions(c,did,page=None):

    rows=[]

    for r in c.execute('''
        SELECT *
        FROM version
        WHERE document_id=?
        ORDER BY sha256
    ''',(did,)):

        item=dict(r)

        count=item['page_count']

        item['page_exists_in_parsed_version']=(
            1<=page<=count
            if page is not None
            and count is not None
            else None
        )

        item['quote_verified']=False
        item['bbox_verified']=False

        rows.append(item)

    return rows


def e42_query(c,k,p):

    c.row_factory=sqlite3.Row
    k.row_factory=sqlite3.Row

    if p.get('mode')=='evidence_stats':

        return e42_stats(c)

    eid=p.get('id','')
    node=info(k,eid)

    if not node:

        raise ValueError('Unknown entity')

    offset=max(0,int(p.get('offset',0)))

    state=p.get('state','')

    if state not in (
        '',
        'pdf_page_candidate',
        'conflicting_page_references',
        'unverified_remote_reference',
        'local_or_unknown_reference'
    ):

        raise ValueError('Unknown evidence state')

    linked=p.get('linked','0')=='1'

    summary={}
    rows=[]
    total=0

    for r in k.execute(
        DOSSIER_SQL,(eid,eid)
    ):

        anchor=c.execute('''
            SELECT a.*,d.url AS document_url,
                d.kind AS document_kind
            FROM anchor a
            JOIN document d
                ON d.id=a.document_id
            WHERE a.claim_id=?
        ''',(r['id'],)).fetchone()

        if anchor is None:

            raise RuntimeError(
                'Evidence index requires rebuild'
            )

        st=anchor['state']

        summary[st]=summary.get(st,0)+1

        if state and st!=state:
            continue

        versions=e42_versions(
            c,
            anchor['document_id'],
            anchor['physical_page']
        )

        if linked and not versions:
            continue

        total+=1

        if not offset<total<=offset+25:
            continue

        item=dict(anchor)

        item.update(

            predicate=r['predicate'],

            subject_label=r['subject_label'],

            object_label=r['object_label'],

            versions=versions,

            certified=False
        )

        rows.append(item)

    return dict(

        method='4.2.0',

        node=node,

        total=total,

        rows=rows,

        summary=summary,

        state=state,

        linked=linked,

        global_stats=e42_stats(c),

        spatial_anchor_certification=False
    )


def read(data,p):

    if p.get('mode') not in (
        'evidence_stats',
        'evidence_index'
    ):

        return _read41_evidence(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/E42_DB)
    ) as c:

        with closing(
            ownership.readonly(Path(data)/DBNAME)
        ) as k:

            return e42_query(c,k,p)



# ATLAS 4.3 EVIDENCE VIEWER

from pathlib import Path
from contextlib import closing
import base64,hashlib,re,sqlite3

_read42_viewer=read

E43_LIMIT=30*1024*1024

def e43_document(c,data,p):

    cid=p.get('claim_id','')
    digest=p.get('sha256','')

    if (
        not isinstance(cid,str)
        or not 1<=len(cid)<=250
        or not isinstance(digest,str)
        or not re.fullmatch('[a-f0-9]{64}',digest)
    ):

        raise ValueError(
            'Invalid claim or file identifier'
        )

    c.row_factory=sqlite3.Row

    r=c.execute('''

        SELECT
            a.claim_id,
            a.document_id,
            a.url,
            a.locator,
            a.physical_page,
            a.state,

            v.sha256,
            v.bytes,
            v.path,
            v.page_count,
            v.validation,
            v.retrieved,
            v.final_url

        FROM anchor a

        JOIN version v
            ON v.document_id=a.document_id

        WHERE a.claim_id=?
        AND v.sha256=?

    ''',(cid,digest)).fetchone()

    if r is None:

        raise ValueError(
            'No registered version for this claim'
        )

    data=Path(data).resolve()

    managed=(
        data/'evidence42'/'objects'
    ).resolve()

    path=(
        data.parent/r['path']
    ).resolve()

    if (
        path.parent!=managed
        or path.name!=digest+'.pdf'
        or not 0<r['bytes']<=E43_LIMIT
    ):

        raise ValueError(
            'Invalid managed PDF'
        )

    with path.open('rb') as f:

        blob=f.read(E43_LIMIT+1)

    if (
        len(blob)!=r['bytes']
        or hashlib.sha256(blob).hexdigest()!=digest
        or not blob.startswith(b'%PDF-')
        or b'%%EOF' not in blob[-8192:]
    ):

        raise ValueError(
            'Registered file failed byte integrity check'
        )

    result={
        k:r[k]
        for k in r.keys()
        if k!='path'
    }

    result.update(

        content_b64=base64.b64encode(
            blob
        ).decode('ascii'),

        mime='application/pdf',

        byte_verified=True,

        spatial_certified=False
    )

    return result


def read(data,p):

    if p.get('mode')!='evidence_document':

        return _read42_viewer(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(
            Path(data)/E42_DB
        )
    ) as c:

        return e43_document(c,data,p)



# ATLAS 4.4A EVIDENCE INDEXING

from pathlib import Path
from contextlib import closing
import base64,hashlib,json,sqlite3,re,math

_read43_indexing=read

E44_DB='atlas_evidence_text_44.sqlite'

E44_SCHEMA='''
CREATE TABLE pdf(
    sha256 TEXT PRIMARY KEY,
    pages INTEGER NOT NULL,
    parser TEXT NOT NULL
);

CREATE TABLE pdf_page(
    sha256 TEXT NOT NULL REFERENCES pdf(sha256),
    page INTEGER NOT NULL,
    body TEXT NOT NULL,
    body_hash TEXT NOT NULL,
    geometry TEXT NOT NULL,
    png BLOB NOT NULL,
    png_hash TEXT NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    PRIMARY KEY(sha256,page)
);

CREATE VIRTUAL TABLE pdf_fts USING fts5(
    sha256 UNINDEXED,
    page UNINDEXED,
    body,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TABLE meta(
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
'''

def e44_hash(b):

    return hashlib.sha256(b).hexdigest()


def e44_add(c,blob,digest,parser):

    assert e44_hash(blob)==digest

    with parser.open(
        stream=blob,filetype='pdf'
    ) as doc:

        assert doc.is_pdf
        assert not doc.needs_pass
        assert 1<=doc.page_count<=500

        c.execute(
            'INSERT INTO pdf VALUES(?,?,?)',
            (
                digest,
                doc.page_count,
                str(parser.VersionBind)
            )
        )

        for p in doc:

            body=p.get_text(
                'text',sort=False
            )

            words=p.get_text(
                'words',sort=False
            )

            assert len(body)<=500000
            assert len(words)<=30000

            rect=p.rect

            assert 0<rect.width<100000
            assert 0<rect.height<100000

            scale=min(
                1.5,
                1100/max(
                    rect.width,
                    rect.height
                )
            )

            matrix=parser.Matrix(
                scale,scale
            )

            pix=p.get_pixmap(
                matrix=matrix,
                alpha=False,
                annots=False
            )

            png=pix.tobytes('png')

            assert pix.width<=1102
            assert pix.height<=1102
            assert len(png)<=5*1024*1024

            entries=[]

            for w in words:

                box=list(w[:4])

                assert all(
                    math.isfinite(x)
                    for x in box
                )

                transformed=(
                    parser.Rect(box)
                    *p.rotation_matrix
                    *matrix
                )

                normalized=[
                    (transformed.x0-pix.x)/pix.width,
                    (transformed.y0-pix.y)/pix.height,
                    (transformed.x1-pix.x)/pix.width,
                    (transformed.y1-pix.y)/pix.height
                ]

                assert all(
                    math.isfinite(x)
                    for x in normalized
                )

                entries.append([
                    *box,
                    str(w[4]),
                    *map(int,w[5:8]),
                    normalized
                ])

            geometry=json.dumps(
                dict(
                    coordinate_space=
                        'unrotated_mupdf_points',
                    rotation=p.rotation,
                    cropbox=list(p.cropbox),
                    mediabox=list(p.mediabox),
                    rotation_matrix=list(
                        p.rotation_matrix
                    ),
                    render_scale=scale,
                    words=entries
                ),
                ensure_ascii=False,
                allow_nan=False
            )

            c.execute('''
                INSERT INTO pdf_page
                VALUES(?,?,?,?,?,?,?,?,?)
            ''',(
                digest,
                p.number+1,
                body,
                e44_hash(body.encode('utf-8')),
                geometry,
                png,
                e44_hash(png),
                pix.width,
                pix.height
            ))

            c.execute(
                'INSERT INTO pdf_fts VALUES(?,?,?)',
                (
                    digest,
                    p.number+1,
                    body
                )
            )


def e44_search(c,p):

    q=p.get('q','').strip()

    if (
        not 1<=len(q)<=120
        or not any(
            x.isalnum() for x in q
        )
    ):

        raise ValueError(
            'Enter a search phrase'
        )

    term='"'+q.replace('"','""')+'"'

    offset=max(
        0,int(p.get('offset',0))
    )

    total=c.execute('''
        SELECT count(*)
        FROM pdf_fts
        WHERE pdf_fts MATCH ?
    ''',(term,)).fetchone()[0]

    rows=c.execute("""
        SELECT
            sha256,page,
            snippet(
                pdf_fts,2,'[',']',' ... ',24
            ) AS snippet
        FROM pdf_fts
        WHERE pdf_fts MATCH ?
        ORDER BY
            bm25(pdf_fts),sha256,page
        LIMIT 25 OFFSET ?
    """,(term,offset)).fetchall()

    return dict(
        total=total,
        rows=[
            dict(zip(
                ('sha256','page','snippet'),
                r
            ))
            for r in rows
        ],
        query=q,
        certified=False
    )


def e44_page(c,p):

    digest=p.get('sha256','')

    page=int(p.get('page','0'))

    if (
        not re.fullmatch(
            '[a-f0-9]{64}',digest
        )
        or not 1<=page<=500
    ):

        raise ValueError(
            'Invalid page request'
        )

    c.row_factory=sqlite3.Row

    r=c.execute('''
        SELECT *
        FROM pdf_page
        WHERE sha256=? AND page=?
    ''',(digest,page)).fetchone()

    if r is None:

        raise ValueError(
            'Page not indexed'
        )

    d=dict(r)

    png=d.pop('png')

    assert e44_hash(png)==d['png_hash']

    assert e44_hash(
        d['body'].encode('utf-8')
    )==d['body_hash']

    d['png_b64']=base64.b64encode(
        png
    ).decode('ascii')

    d['geometry']=json.loads(
        d['geometry']
    )

    d['page_count']=c.execute(
        'SELECT pages FROM pdf WHERE sha256=?',
        (digest,)
    ).fetchone()[0]

    d['certified']=False

    return d


def e44_stats(c):

    c.row_factory=sqlite3.Row

    result={
        'method':'4.4A',

        'documents':[
            dict(r)
            for r in c.execute(
                'SELECT * FROM pdf ORDER BY sha256'
            )
        ],

        'metadata':{
            r[0]:json.loads(r[1])
            for r in c.execute(
                'SELECT key,value FROM meta'
            )
        },

        'historical_verification':False,

        'certified_spatial_anchors':0
    }

    pages=0
    text_pages=0
    words=0
    characters=0
    image_bytes=0

    for body,geometry,size in c.execute('''
        SELECT body,geometry,length(png)
        FROM pdf_page
    '''):

        pages+=1

        text_pages+=bool(body.strip())

        characters+=len(body)

        image_bytes+=size

        words+=len(
            json.loads(geometry)['words']
        )

    result.update(

        page_count=pages,

        text_pages=text_pages,

        no_text_pages=pages-text_pages,

        words=words,

        characters=characters,

        rendered_image_bytes=image_bytes
    )

    return result


def e44_verify(c):

    assert c.execute(
        'PRAGMA integrity_check'
    ).fetchone()[0]=='ok'

    assert not list(
        c.execute(
            'PRAGMA foreign_key_check'
        )
    )

    for digest,n in c.execute(
        'SELECT sha256,pages FROM pdf'
    ):

        pages=[
            x[0]
            for x in c.execute('''
                SELECT page
                FROM pdf_page
                WHERE sha256=?
                ORDER BY page
            ''',(digest,))
        ]

        assert pages==list(range(1,n+1))

    assert c.execute(
        'SELECT count(*) FROM pdf_page'
    ).fetchone()[0]==c.execute(
        'SELECT count(*) FROM pdf_fts'
    ).fetchone()[0]

    assert c.execute('''
        SELECT count(*)
        FROM pdf_page p
        LEFT JOIN pdf_fts f
            ON p.sha256=f.sha256
            AND p.page=f.page
        WHERE f.sha256 IS NULL
        OR p.body<>f.body
    ''').fetchone()[0]==0

    for body,bhash,geometry,png,phash in c.execute('''
        SELECT
            body,body_hash,geometry,png,png_hash
        FROM pdf_page
    '''):

        assert e44_hash(
            body.encode('utf-8')
        )==bhash

        assert e44_hash(png)==phash

        assert png.startswith(
            b'\x89PNG\r\n\x1a\n'
        )

        assert json.loads(geometry)[
            'coordinate_space'
        ]=='unrotated_mupdf_points'


def read(data,p):

    mode=p.get('mode')

    if mode not in (
        'evidence_text_stats',
        'evidence_text_search',
        'evidence_text_page'
    ):

        return _read43_indexing(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(
            Path(data)/E44_DB
        )
    ) as c:

        if mode=='evidence_text_stats':

            return e44_stats(c)

        if mode=='evidence_text_search':

            return e44_search(c,p)

        return e44_page(c,p)



# ATLAS 4.4B PRIMARY SOURCE EXPANSION

E42_DB='atlas_evidence_44b.sqlite'
E44_DB='atlas_evidence_text_44b.sqlite'

_e44a_stats=e44_stats

def e44_stats(c):

    result=_e44a_stats(c)

    result['method']='4.4B'

    return result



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



# ATLAS 4.5E PRIMARY EVIDENCE DISCOVERY

import sqlite3,json,hashlib
from collections import defaultdict,Counter
from pathlib import Path
from contextlib import closing

_read45d_evidence_discovery=read


def d45e_phrase(value):

    value=str(value or '').strip()

    if (
        not 1<=len(value)<=120
        or not any(ch.isalnum() for ch in value)
    ):

        raise ValueError(
            'Enter a search phrase (1-120 characters)'
        )

    return '"'+value.replace('"','""')+'"'


def d45e_hits(t,q,other=''):

    term=d45e_phrase(q)

    if other:

        term+=' AND '+d45e_phrase(other)

    total=t.execute('''
        SELECT count(*)
        FROM pdf_fts
        WHERE pdf_fts MATCH ?
    ''',(term,)).fetchone()[0]

    rows=t.execute('''
        SELECT
            f.sha256,
            f.page,
            snippet(pdf_fts,2,'[',']',' ... ',32),
            p.body_hash

        FROM pdf_fts f

        JOIN pdf_page p
            ON p.sha256=f.sha256
            AND p.page=f.page

        WHERE pdf_fts MATCH ?

        ORDER BY
            bm25(pdf_fts),
            f.sha256,
            f.page

        LIMIT 5000
    ''',(term,)).fetchall()

    return total,[
        dict(zip(
            ('sha256','page','snippet','body_hash'),
            r
        ))
        for r in rows
    ]


def d45e_refs(c,e,eid):

    adjacent={
        r[0]
        for r in c.execute('''
            SELECT id FROM claim
            WHERE subject=? OR object=?
        ''',(eid,eid))
    }

    refs=defaultdict(set)

    own=defaultdict(set)

    versions=defaultdict(list)

    for digest,doc,url in e.execute('''
        SELECT v.sha256,v.document_id,d.url

        FROM version v

        JOIN document d
            ON d.id=v.document_id

        ORDER BY v.sha256,v.document_id
    '''):

        versions[digest].append(dict(
            document_id=doc,
            url=url
        ))

    for digest,page,cid in e.execute('''
        SELECT
            v.sha256,
            a.physical_page,
            a.claim_id

        FROM anchor a

        JOIN version v
            ON v.document_id=a.document_id

        WHERE a.state='pdf_page_candidate'

        AND a.physical_page IS NOT NULL
    '''):

        key=(digest,page)

        refs[key].add(cid)

        if cid in adjacent:

            own[key].add(cid)

    return refs,own,versions


def d45e_query(c,e,t,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    q=p.get('q',seed['label']).strip()

    other=p.get('other','').strip()

    scope=p.get('scope','all')

    offset=max(0,int(p.get('offset',0)))

    if scope not in (
        'all','linked','unlinked'
    ):

        raise ValueError('Unknown scope')

    total,hits=d45e_hits(t,q,other)

    refs,own,versions=d45e_refs(c,e,eid)

    result=[]

    for hit in hits:

        key=(hit['sha256'],hit['page'])

        row=dict(
            hit,

            versions=versions.get(key[0],[]),

            registered_claim_count=len(refs[key]),

            entity_claim_ids=sorted(own[key]),

            anchor_verified=False
        )

        result.append(row)

    summary=dict(

        matches=total,

        examined=len(result),

        linked=sum(
            bool(r['entity_claim_ids'])
            for r in result
        ),

        unlinked=sum(
            not r['entity_claim_ids']
            for r in result
        ),

        distinct_pdf_hashes=len({
            r['sha256']
            for r in result
        }),

        indexed_pages=t.execute(
            'SELECT count(*) FROM pdf_page'
        ).fetchone()[0],

        text_pages=t.execute(
            "SELECT count(*) FROM pdf_page "
            "WHERE length(trim(body))>0"
        ).fetchone()[0]
    )

    definition=dict(
        id=eid,
        q=q,
        other=other
    )

    digest=cube_digest(dict(

        method='4.5E',

        definition=definition,

        summary=summary,

        rows=result
    ))

    selected=[
        r for r in result

        if scope=='all'

        or bool(r['entity_claim_ids'])==(
            scope=='linked'
        )
    ]

    return dict(

        method='4.5E',

        seed=seed,

        definition=definition,

        scope=scope,

        summary=summary,

        total=len(selected),

        rows=selected[offset:offset+25],

        offset=offset,

        fingerprint=digest,

        truncated=total>len(result),

        historical_verification=False,

        relationship_inferred=False,

        source_independence_verified=False,

        spatial_certification=False
    )


def d45e_test():

    with closing(
        sqlite3.connect(':memory:')
    ) as c, closing(
        sqlite3.connect(':memory:')
    ) as e, closing(
        sqlite3.connect(':memory:')
    ) as t:

        c.executescript('''

            CREATE TABLE claim(id,subject,object);

            INSERT INTO claim VALUES
                ('c1','a','b'),
                ('c2','x','y');

        ''')

        e.executescript('''

            CREATE TABLE document(id,url);

            CREATE TABLE version(sha256,document_id);

            CREATE TABLE anchor(
                claim_id,document_id,physical_page,state
            );

            INSERT INTO document VALUES
                ('d','https://example.org/a.pdf');

            INSERT INTO version VALUES
                ('hash','d');

            INSERT INTO anchor VALUES
                ('c1','d',1,'pdf_page_candidate'),
                ('c2','d',2,'pdf_page_candidate'),
                ('c1','d',3,'conflicting_page_references');

        ''')

        t.executescript('''

            CREATE TABLE pdf_page(
                sha256,page,body,body_hash
            );

            CREATE VIRTUAL TABLE pdf_fts USING fts5(
                sha256 UNINDEXED,
                page UNINDEXED,
                body,
                tokenize='unicode61 remove_diacritics 2'
            );

            INSERT INTO pdf_page VALUES
                ('hash',1,'National Bank Greece','h1'),
                ('hash',2,'National Bank Italy','h2'),
                ('hash',3,'National and Bank','h3'),
                ('hash',4,'','h4');

            INSERT INTO pdf_fts
                SELECT sha256,page,body FROM pdf_page;

        ''')

        assert d45e_hits(
            t,'National Bank'
        )[0]==2

        assert d45e_hits(
            t,'National Bank','Greece'
        )[0]==1

        assert d45e_hits(
            t,'National Bank','missing'
        )[0]==0

        assert d45e_hits(
            t,'National OR Bank'
        )[0]==0

        refs,own,versions=d45e_refs(c,e,'a')

        assert own[('hash',1)]=={'c1'}

        assert (
            not own[('hash',2)]
            and refs[('hash',2)]=={'c2'}
        )

        assert not refs[('hash',3)]

        assert versions['hash'][0][
            'document_id'
        ]=='d'

        try:

            d45e_phrase('!!!')

        except ValueError:

            pass

        else:

            raise AssertionError(
                'Invalid phrase accepted'
            )

    print('EVIDENCE RETRIEVAL CORE: 9/9 PASS')


def read(data,p):

    if p.get('mode')!='primary_evidence_discovery':

        return _read45d_evidence_discovery(data,p)

    import atlas_ownership as ownership

    data=Path(data)

    with closing(
        ownership.readonly(data/DBNAME)
    ) as c, closing(
        ownership.readonly(data/E42_DB)
    ) as e, closing(
        ownership.readonly(data/E44_DB)
    ) as t:

        return d45e_query(c,e,t,p)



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



# ATLAS TB150 UX-01 SHARED CONTEXT

from contextlib import closing
from pathlib import Path

_read45f_ux01=read

def read(data,p):

    if p.get('mode')!='ux01_context':
        return _read45f_ux01(data,p)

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

        result=dossier_query(
            c,ownership.latest(rc),p
        )

        pages=d45_pages(e,t)

        result['rows']=[
            dict(
                row,
                pages=pages.get(row['id'],[])
            )
            for row in result['rows']
        ]

        return result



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



# ATLAS TB150 UX-03A COORDINATED CANVAS

from collections import defaultdict
from contextlib import closing
from pathlib import Path

_readux02_canvas=read


def ux03_pack(rows,canonical,cap=80):

    groups=defaultdict(list)

    for i,r in enumerate(rows):

        if r['graph_eligible'] and r['id'] in canonical:

            groups[r['peer']].append(dict(

                id=r['id'],

                offset=25*(i//25),

                direction=r['direction'],

                category=r['category'],

                predicate=r['predicate'],

                date=r['date'],

                end_date=r['end_date'],

                year=r['start'],

                decision=r['decision'],

                status=r['status']
            ))

    peers=sorted(
        groups,
        key=lambda p:(-len(groups[p]),p)
    )

    selected=peers[:cap]

    return dict(

        peer_total=len(peers),

        claim_total=sum(map(len,groups.values())),

        omitted_peers=len(peers)-len(selected),

        displayed_claims=sum(
            len(groups[p]) for p in selected
        ),

        groups=[
            dict(peer=p,claims=groups[p])
            for p in selected
        ]
    )


def ux03_test():

    def r(i,peer='p',**kw):

        return dict(dict(

            id=i,

            peer=peer,

            graph_eligible=True,

            direction='in',

            category='ownership',

            predicate='reported_shareholding',

            date='1964',

            end_date=None,

            start=1964,

            decision='unreviewed',

            status='reported'

        ),**kw)

    rows=[

        r('a'),

        r('b',direction='out'),

        r('c',peer='q'),

        r('d',graph_eligible=False),

        r('e',peer='z')
    ]

    d=ux03_pack(
        rows,{'a','b','c','d'}
    )

    assert (
        d['claim_total']==3
        and d['peer_total']==2
    )

    assert [
        x['id']
        for x in d['groups'][0]['claims']
    ]==['a','b']

    assert d['groups'][0]['claims'][1][
        'direction'
    ]=='out'

    assert ux03_pack(
        rows,{'a','b','c'},1
    )['omitted_peers']==1

    assert ux03_pack(
        rows,{'a','b','c'},1
    )['displayed_claims']==2

    assert not ux03_pack(
        rows,set()
    )['groups']

    filler=[
        r(str(i),graph_eligible=False)
        for i in range(25)
    ]

    assert ux03_pack(
        filler+[r('a')],{'a'}
    )['groups'][0]['claims'][0]['offset']==25

    print('CANVAS CORE: 7/7 PASS')


def ux03_query(c,e,t,decisions,p):

    d=ux02_query(c,e,t,decisions,p)

    eid=d['node']['id']

    year=(
        network_year(p.get('year'))
        if p.get('year') else None
    )

    category=p.get('category','')

    review=p.get('review','')

    q=norm(p.get('q',''))

    rows=[

        r for r in dossier_rows(c,decisions,eid)

        if dossier_at(r,year)

        and (not category or r['category']==category)

        and (not review or r['decision']==review)

        and (
            not q or q in norm(' '.join(
                str(r[k] or '')
                for k in (
                    'subject_label',
                    'object_label',
                    'predicate',
                    'summary'
                )
            ))
        )
    ]

    rows.sort(
        key=lambda r:(
            r['start'] is None,
            -(r['start'] or 0),
            r['predicate'],
            r['id']
        )
    )

    assert len(rows)==d['total']

    canonical={

        r[0]

        for r in c.execute('''

            SELECT rel.claim_id

            FROM relation rel

            JOIN claim cl
                ON cl.id=rel.claim_id

            WHERE cl.subject=?
                OR cl.object=?

        ''',(eid,eid))
    }

    canvas=ux03_pack(
        rows,canonical
    )

    for group in canvas['groups']:

        group['node']=info(
            c,group['peer']
        )

    canvas.update(

        method='TB150-UX03A',

        definition=dict(
            id=eid,
            year=p.get('year',''),
            category=category,
            review=review,
            q=q
        ),

        excluded_non_graph_records=(
            len(rows)-canvas['claim_total']
        ),

        peer_cap=80,

        historical_verification=False,

        direction_is_record_direction=True,

        ownership_control_inferred=False,

        temporal_continuity_inferred=False,

        geographical_coordinates_inferred=False
    )

    canvas['fingerprint']=cube_digest(canvas)

    d['canvas']=canvas

    return d


def read(data,p):

    if p.get('mode')!='ux03_context':

        return _readux02_canvas(data,p)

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

        return ux03_query(

            c,e,t,

            ownership.latest(rc),

            p
        )



# ATLAS TB150 UX-03B SYSTEM CANVAS

from collections import defaultdict, Counter
from contextlib import closing
from pathlib import Path
import sqlite3

_readux03a_system=read


def ux03b_scope(edges,members,cap=80):

    adj=defaultdict(set)

    for a,b in edges:

        adj[a].add(b)
        adj[b].add(a)

    dist={m:0 for m in members}

    front=set(members)

    omitted=set()

    for depth in (1,2):

        candidates=sorted(
            set().union(
                *(adj[n] for n in front)
            )-dist.keys()
        ) if front else []

        take=candidates[
            :max(0,cap-len(dist))
        ]

        omitted.update(
            candidates[len(take):]
        )

        front=set(take)

        dist.update({
            n:depth for n in take
        })

    inside={
        p:v for p,v in sorted(edges.items())
        if p[0] in dist and p[1] in dist
    }

    boundary=sum(
        (a in dist)!=(b in dist)
        for a,b in edges
    )

    return (
        dist,
        inside,
        boundary,
        len(omitted-dist.keys())
    )


def ux03b_test():

    e={
        ('a','b'):[1],
        ('b','c'):[2],
        ('c','d'):[3],
        ('x','y'):[4]
    }

    d,g,b,o=ux03b_scope(e,['a'])

    assert d=={'a':0,'b':1,'c':2}

    assert len(g)==2 and b==1 and o==0

    d,g,b,o=ux03b_scope(e,['a','x'])

    assert d['x']==0 and d['y']==1 and len(g)==3

    assert ux03b_scope(
        e,['a','x']
    )==ux03b_scope(
        dict(reversed(list(e.items()))),
        ['x','a']
    )

    d,g,b,o=ux03b_scope(e,['a'],2)

    assert d=={'a':0,'b':1} and o==1 and b==1

    assert ux03b_scope(
        {},['a']
    )[0]=={'a':0}

    assert ux03b_scope(
        e,['a','d']
    )[0]['d']==0

    print('SYSTEM SCOPE CORE: 7/7 PASS')


def ux03b_system(c,e,t,decisions,p):

    eid=p.get('id','')

    seed=info(c,eid)

    if not seed:
        raise ValueError('Unknown entity')

    year=p.get('year','')

    layer=p.get('category','')

    review=p.get('review','')

    window=t36_bounds(year) if year else None

    if year and window is None:
        raise ValueError('Invalid date')

    if layer and layer not in (
        *T36_LAYERS,'biography'
    ):

        raise ValueError('Unsupported system layer')

    if review not in ('','accepted'):
        raise ValueError('Invalid review')

    supplied=p.get('members','')

    members=sorted(
        set(supplied.split('|'))
    ) if supplied else [eid]

    if (
        not 1<=len(members)<=12
        or any(not info(c,m) for m in members)
    ):

        raise ValueError('Invalid member set')

    unsupported=layer=='biography'

    all_edges={} if unsupported else d45_edges(

        c,decisions,

        d45_pages(e,t),

        window,layer,review
    )

    dist,inside,boundary,omitted=ux03b_scope(
        all_edges,members
    )

    adj=d45d_adj(
        sorted(dist),inside
    )

    partition=d45d_partition(adj)

    nodes=[
        dict(
            info(c,n),
            distance=dist[n],
            member=n in members
        )
        for n in sorted(dist)
    ]

    pairs=[]

    for (a,b),rows in inside.items():

        claims=[]

        for r in sorted(
            rows,key=lambda x:x['id']
        ):

            v=c.execute(
                'SELECT subject,object FROM claim WHERE id=?',
                (r['id'],)
            ).fetchone()

            if v is None or set(v)!={a,b}:

                raise ValueError(
                    'System endpoint mismatch'
                )

            claims.append(dict(

                id=r['id'],

                subject=v[0],

                object=v[1],

                layer=r['layer'],

                predicate=r['predicate'],

                decision=r['decision'],

                pk=r.get('pk')
            ))

        pairs.append(dict(

            a=a,

            b=b,

            internal=a in members and b in members,

            claims=claims
        ))

    result=dict(

        method='TB150-UX03B',

        members=members,

        year=year,

        layer=layer,

        review=review,

        unsupported_layer=unsupported,

        nodes=nodes,

        edges=pairs,

        communities=partition['groups'],

        community_jaccard=partition['jaccard'],

        community_converged=partition['converged'],

        boundary_edges=boundary,

        omitted_candidates=omitted,

        internal_edges=sum(
            x['internal'] for x in pairs
        ),

        claim_total=sum(
            len(x['claims']) for x in pairs
        ),

        node_cap=80,

        historical_verification=False,

        membership_inferred=False,

        geography_inferred=False
    )

    result['fingerprint']=cube_digest(result)

    return result


def ux03b_locate(c,decisions,p):

    c.row_factory=sqlite3.Row

    cid=p.get('claim','')

    eid=p.get('id','')

    year=p.get('year','')

    cat=p.get('category','')

    row=c.execute(
        'SELECT subject,object FROM claim WHERE id=?',
        (cid,)
    ).fetchone()

    if not row or not row[1]:
        raise ValueError('Unknown relation')

    target=eid if eid in tuple(row) else row[0]

    y=network_year(year) if year else None

    if year and y is None:
        raise ValueError('Invalid year')

    rows=[
        r for r in dossier_rows(
            c,decisions,target
        )
        if dossier_at(r,y)
        and (not cat or r['category']==cat)
    ]

    rows.sort(
        key=lambda r:(
            r['start'] is None,
            -(r['start'] or 0),
            r['predicate'],
            r['id']
        )
    )

    for i,r in enumerate(rows):

        if (
            r['id']==cid
            and r['graph_eligible']
            and r['polarity']==1
            and r['decision'] not in (
                'rejected','contested'
            )
        ):

            return dict(
                found=True,
                entity=target,
                offset=25*(i//25),
                claim=cid
            )

    return dict(found=False,claim=cid)


def read(data,p):

    mode=p.get('mode')

    if mode not in (
        'ux03b_context','ux03b_locate'
    ):

        return _readux03a_system(data,p)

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

        decisions=ownership.latest(rc)

        if mode=='ux03b_locate':

            return ux03b_locate(
                c,decisions,p
            )

        d=ux03_query(
            c,e,t,decisions,p
        )

        d['system']=ux03b_system(
            c,e,t,decisions,p
        )

        return d



# ATLAS TB150 UX-04 RESEARCH DESK

from collections import defaultdict
from contextlib import closing
from pathlib import Path

_readux03b_desk=read


def ux04_bins(rows):

    groups=defaultdict(list)

    for i,r in enumerate(rows):

        groups[r['category']].append(dict(

            id=r['id'],

            offset=25*(i//25),

            predicate=r['predicate'],

            date=r['date'],

            decision=r['decision']
        ))

    return [

        dict(
            category=cat,
            count=len(groups[cat]),
            claims=groups[cat]
        )

        for cat in DOSSIER_CATEGORIES

        if groups[cat]
    ]


def ux04_comparable(a,b):

    reasons=[]

    if not a or not b:

        return dict(
            comparable=False,
            reasons=['missing_observation'],
            delta=None
        )

    x,y=a['record'],b['record']

    sx,sy=x['scope'],y['scope']

    if a['key']!=b['key']:
        reasons.append('different_metric')

    if x['day']!=y['day']:
        reasons.append('different_date')

    if x['metric']!=y['metric']:
        reasons.append('different_original_definition')

    if x['field']!=y['field']:
        reasons.append('different_value_field')

    if x['object'] is not None or y['object'] is not None:
        reasons.append('additional_endpoint_scope')

    if sx!=sy:
        reasons.append('different_dimensions')

    required=(
        'unit',
        'currency',
        'price_basis',
        'accounting_basis',
        'perimeter',
        'metric'
    )

    if any(

        not cube_present(s.get(k))

        for s in (sx,sy)

        for k in required

    ):

        reasons.append('incomplete_dimensions')

    if (
        x['blocked'] or y['blocked']
        or a['state']=='conflicting'
        or b['state']=='conflicting'
    ):

        reasons.append('blocked_or_conflicting')

    v1=econ_number(a['value'])
    v2=econ_number(b['value'])

    if v1 is None or v2 is None:
        reasons.append('missing_numeric_value')

    return dict(

        comparable=not reasons,

        reasons=reasons,

        delta=econ_text(v2-v1)
            if not reasons else None
    )


def ux04_test():

    rows=[dict(
        id=str(i),
        category='finance',
        predicate='observation',
        date='1974',
        decision='unreviewed'
    ) for i in range(26)]

    bins=ux04_bins(rows)

    assert bins[0]['count']==26

    assert bins[0]['claims'][-1]['offset']==25

    assert not ux04_bins([])

    from copy import deepcopy

    a=dict(

        key='assets',

        state='partial',

        value='100',

        record=dict(

            day='1974-12-31',

            metric='total assets',

            field='value',

            object=None,

            blocked=False,

            scope=dict(

                unit='million',

                currency='GRD',

                price_basis='nominal',

                accounting_basis='same_basis',

                perimeter='standalone',

                metric='total assets'
            )
        )
    )

    b=deepcopy(a)
    b['value']='120'

    assert ux04_comparable(a,b)==dict(
        comparable=True,
        reasons=[],
        delta='20'
    )

    b['record']['scope']['currency']='USD'

    assert not ux04_comparable(a,b)['comparable']

    b=deepcopy(a)
    b['record']['day']='1973-12-31'

    assert not ux04_comparable(a,b)['comparable']

    b=deepcopy(a)
    b['record']['scope']['perimeter']=None

    assert 'incomplete_dimensions' in ux04_comparable(
        a,b
    )['reasons']

    b=deepcopy(a)
    b['value']='0'

    assert ux04_comparable(a,b)['delta']=='-100'

    b['value']=None

    assert ux04_comparable(a,b)['delta'] is None

    assert not ux04_comparable(a,None)['comparable']

    b=deepcopy(a)
    b['record']['blocked']=True

    assert not ux04_comparable(a,b)['comparable']

    print('RESEARCH DESK CORE: 11/11 PASS')


def ux04_context(c,e,t,decisions,p):

    d=ux02_query(c,e,t,decisions,p)

    eid=d['node']['id']

    year=(
        network_year(p.get('year'))
        if p.get('year') else None
    )

    cat=p.get('category','')
    review=p.get('review','')
    q=norm(p.get('q',''))

    rows=[

        r for r in dossier_rows(c,decisions,eid)

        if dossier_at(r,year)

        and (not cat or r['category']==cat)

        and (not review or r['decision']==review)

        and (
            not q or q in norm(' '.join(
                str(r[k] or '')
                for k in (
                    'subject_label',
                    'object_label',
                    'predicate',
                    'summary'
                )
            ))
        )
    ]

    rows.sort(key=lambda r:(

        r['start'] is None,

        -(r['start'] or 0),

        r['predicate'],

        r['id']
    ))

    assert len(rows)==d['total']

    offsets={
        r['id']:25*(i//25)
        for i,r in enumerate(rows)
    }

    snapshots=[]

    if cat in ('','ownership') and review in ('','accepted'):

        econ=d45c_query(

            c,e,t,decisions,

            dict(

                id=eid,

                when=p.get('year',''),

                review=review
            )
        )

        for s in econ['snapshots']:

            # Do not draw a partial snapshot whose displayed
            # claims were truncated or excluded by this scope.

            if (
                s['subtotal_bps'] is None
                or s['conflicts']
                or len(s['claims'])!=s['claim_total']
                or any(
                    r['id'] not in offsets
                    for r in s['claims']
                )
            ):

                continue

            owners=defaultdict(list)

            for r in s['claims']:

                owners[r['owner']].append(r)

            values=[]

            for owner,rs in sorted(owners.items()):

                percentages={r['bps'] for r in rs}

                assert len(percentages)==1

                values.append(dict(

                    owner=owner,

                    label=rs[0]['subject_label'],

                    bps=rs[0]['bps'],

                    claims=[

                        dict(
                            id=r['id'],
                            offset=offsets[r['id']],
                            predicate=r['predicate'],
                            date=r['date'],
                            decision=r['decision']
                        )

                        for r in rs
                    ]
                ))

            values.sort(
                key=lambda r:(-r['bps'],r['owner'])
            )

            assert sum(
                x['bps'] for x in values
            )==s['subtotal_bps']

            snapshots.append(dict(

                day=s['day'],

                basis=s['basis'],

                scope=s['scope'],

                url=s['url'],

                locator=s['locator'],

                subtotal_bps=s['subtotal_bps'],

                complete=False,

                owners=values
            ))

    desk=dict(

        method='TB150-UX04',

        definition=dict(
            id=eid,
            year=p.get('year',''),
            category=cat,
            review=review,
            q=q
        ),

        claim_total=len(rows),

        bins=ux04_bins(rows),

        ownership_snapshots=snapshots,

        historical_verification=False,

        ownership_control_inferred=False,

        complete_shareholder_register_certified=False
    )

    desk['fingerprint']=cube_digest(desk)

    d['desk']=desk

    return d


def ux04_compare(c,e,t,decisions,p):

    a=p.get('id','')
    b=p.get('other','')

    if not a or not b or a==b:

        raise ValueError(
            'Select two distinct stored entities'
        )

    year=p.get('year','')

    x=ux02_query(
        c,e,t,decisions,dict(id=a,year=year)
    )

    y=ux02_query(
        c,e,t,decisions,dict(id=b,year=year)
    )

    left={
        r['key']:r
        for r in x['profile']['readouts']
    }

    right={
        r['key']:r
        for r in y['profile']['readouts']
    }

    metrics=[]

    for key in UX02_METRICS:

        u,v=left.get(key),right.get(key)

        metrics.append(dict(

            key=key,

            a=u,

            b=v,

            comparison=ux04_comparable(u,v)
        ))

    result=dict(

        method='TB150-UX04-COMPARE',

        a=x['node'],

        b=y['node'],

        year=year,

        counts_a=x['profile']['modules'],

        counts_b=y['profile']['modules'],

        metrics=metrics,

        comparable_metrics=sum(
            r['comparison']['comparable']
            for r in metrics
        ),

        historical_verification=False,

        missing_as_zero=False,

        currency_conversion=False,

        financial_aggregation=False
    )

    result['fingerprint']=cube_digest(result)

    return result


def read(data,p):

    mode=p.get('mode')

    if mode not in (
        'ux04_context','ux04_compare'
    ):

        return _readux03b_desk(data,p)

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

        decisions=ownership.latest(rc)

        if mode=='ux04_compare':

            return ux04_compare(
                c,e,t,decisions,p
            )

        return ux04_context(
            c,e,t,decisions,p
        )

