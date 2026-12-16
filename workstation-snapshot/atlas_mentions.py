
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


# ATLAS 1.3: derived, read-only population name discovery.
# No identity merge, claim creation or network access.
import hashlib as _pop_hashlib
import time as _pop_time
from contextlib import closing as _pop_closing
POP_DB='atlas_population_130.sqlite'
POP_METHOD='atlas-population-130-v1'
POP_SCHEMA="""
CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE candidate(id TEXT PRIMARY KEY,name_key TEXT UNIQUE NOT NULL,label TEXT NOT NULL,priority INTEGER NOT NULL,
 kind_hint TEXT NOT NULL DEFAULT 'unresolved',hits INTEGER NOT NULL DEFAULT 0,units INTEGER NOT NULL DEFAULT 0,
 known_count INTEGER NOT NULL DEFAULT 0,structured INTEGER NOT NULL DEFAULT 0);
CREATE TABLE known(name_key TEXT NOT NULL,entity_id TEXT NOT NULL,label TEXT NOT NULL,kind TEXT NOT NULL,matched_label TEXT NOT NULL,
 PRIMARY KEY(name_key,entity_id,matched_label)) WITHOUT ROWID;
CREATE TABLE evidence(id TEXT PRIMARY KEY,candidate_id TEXT NOT NULL REFERENCES candidate(id),channel TEXT NOT NULL,
 kind_hint TEXT NOT NULL,observed TEXT NOT NULL,field TEXT NOT NULL,unit TEXT NOT NULL,collection TEXT NOT NULL,
 pk INTEGER,source_id TEXT,source_url TEXT,label TEXT,year INTEGER,sha256 TEXT,page INTEGER,body_hash TEXT,
 start_char INTEGER,end_char INTEGER,record_hash TEXT,excerpt TEXT NOT NULL);
"""
# Strong contextual triggers, not a general NER model. Exact observed text is retained.
_POP_CAP=r"[A-ZΑ-ΩΆΈΉΊΌΎΏΪΫ][a-zà-öø-ÿά-ώα-ωϊϋΐΰ]+(?:[-’'][A-ZΑ-ΩΆΈΉΊΌΎΏΪΫa-zà-öø-ÿά-ώα-ω][a-zà-öø-ÿά-ώα-ωϊϋΐΰ]+)*"
_POP_INITIAL=r"[A-ZΑ-ΩΆΈΉΊΌΎΏ]\."
_POP_TERM=rf"(?:{_POP_CAP}|{_POP_INITIAL})"
_POP_PERSON=re.compile(rf"(?<!\w)(?:Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.|Sir|Ambassador|Minister|President|κ\.|κα\.|κ\.κ\.|Κύριος|Υπουργός|Πρόεδρος|Δρ\.)[ \t]+(?P<name>{_POP_TERM}(?:[ \t]+{_POP_TERM}){{1,4}})")
_POP_ORG_PREFIX=re.compile(rf"(?<!\w)(?P<name>(?:Bank|University|Chamber|Τράπεζα|Τράπεζαι|Εταιρεία|Οργανισμός|Ναυπηγεία|Επιμελητήριο)(?:[ \t]+(?:of|the|and|de|du|des|της|του|των|και|{_POP_CAP})){{1,5}})")
_POP_ORG_SUFFIX=re.compile(rf"(?<!\w)(?P<name>{_POP_CAP}(?:[ \t]+{_POP_CAP}){{0,3}}[ \t]+(?:Bank|Company|Corporation|Trust|Limited|Ltd\.?|Inc\.?|S\.A\.|Α\.Ε\.|ΕΠΕ|Τράπεζα|Εταιρεία))(?!\w)")
_POP_MARKERS=re.compile(r"\b(?:Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.|Sir|Ambassador|Minister|President|κ\.|κα\.|Κύριος|Υπουργός|Πρόεδρος|Δρ\.|Bank|University|Chamber|Company|Corporation|Trust|Limited|Ltd\.|Inc\.|S\.A\.|Α\.Ε\.|Τράπεζα|Τράπεζαι|Εταιρεία|Οργανισμός|Ναυπηγεία|Επιμελητήριο)")
_POP_FIELDS=dict(FIELDS,founder='unresolved',founders='unresolved',director='unresolved',directors='unresolved',
 chairman='unresolved',shareholder='unresolved',shareholders='unresolved',owner='unresolved',owners='unresolved',
 creator='unresolved',creators='unresolved',contributor='unresolved',contributors='unresolved',
 banker='person',shipowner='person',full_name='unresolved',personal_name='person',corporate_name='organization',
 business_name='organization',institution_name='organization',enterprise='organization')
_POP_KEY_PATTERN=re.compile(r'"(?:'+'|'.join(map(re.escape,sorted(set(_POP_FIELDS)|{'subject','object','kind','entity','entities','participants'})))+r')"\s*:')
_POP_GENERIC={'mr','mrs','ms','dr','sir','president','minister','ambassador','bank','company','corporation','organization','person','unknown','unresolved','other','government','state','the government','united states','united kingdom','κ','κυριος','υπουργος','προεδρος','τραπεζα','εταιρεια','οργανισμος','δημοσιο','ελλαδα','αγνωστο','none','null'}
_POP_TYPES={'person','organization','government','unresolved'}
_POP_CAP_HITS=120
def _pop_digest(*x):
    return _pop_hashlib.sha256(packed(x).encode('utf-8')).hexdigest()
def _pop_sha(value):
    return _pop_hashlib.sha256(value.encode('utf-8')).hexdigest()
def _pop_ro(path):
    if not Path(path).is_file():raise RuntimeError('Missing source index: '+str(path))
    c=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=20)
    c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON');return c
def _pop_label(v):
    if not valid_name(v):return None
    v=v.strip();k=norm(v)
    if not k or k in _POP_GENERIC or len(k)<3 or len(k.split())>12:return None
    if sum(c.isdigit() for c in v)>3:return None
    return v
def _pop_values(v,path,kind):
    if isinstance(v,str):
        n=_pop_label(v)
        if n:yield n,path,kind
    elif isinstance(v,dict):
        typ=v.get('kind') or v.get('type')
        if not isinstance(typ,str) or typ not in TYPED:typ=kind
        for key in ('label','name','full_name'):
            if isinstance(v.get(key),str):
                n=_pop_label(v[key])
                if n:yield n,path+'/'+key,typ
                break
    elif isinstance(v,list):
        for i,item in enumerate(v):
            if isinstance(item,(str,dict)):yield from _pop_values(item,path+'/'+str(i),kind)
def _pop_structured(obj,rowkind,label):
    if rowkind in TYPED:
        n=_pop_label(label)
        if n:yield n,'@record/label',rowkind
    def walk(node,prefix,depth):
        if not isinstance(node,dict):return
        for key in _POP_FIELDS:
            if key in node:yield from _pop_values(node[key],prefix+'/'+key,_POP_FIELDS[key])
        for key in ('subject','object','entity','entities','participants'):
            val=node.get(key)
            for i,x in enumerate(val if isinstance(val,list) else [val]):
                if not isinstance(x,dict) or not isinstance(x.get('kind'),str) or x['kind'] not in TYPED:continue
                yield from _pop_values(x,prefix+'/'+key+('/'+str(i) if isinstance(val,list) else ''),x['kind'])
        if isinstance(node.get('kind'),str) and node['kind'] in TYPED:
            for key in ('label','name','full_name'):
                if isinstance(node.get(key),str):
                    yield from _pop_values(node[key],prefix+'/'+key,node['kind']);break
        if depth<2:
            for key in ('metadata','record','data','payload','attributes','fields'):
                val=node.get(key)
                if isinstance(val,dict):yield from walk(val,prefix+'/'+key,depth+1)
                elif isinstance(val,list):
                    for i,x in enumerate(val):
                        if isinstance(x,dict):yield from walk(x,prefix+'/'+key+'/'+str(i),depth+1)
    yield from walk(obj,'',0)
def _pop_text(body):
    if not body or not _POP_MARKERS.search(body):return [],False
    hits={};capped=False
    for pattern,kind in [(_POP_PERSON,'person'),(_POP_ORG_PREFIX,'organization'),(_POP_ORG_SUFFIX,'organization')]:
        for m in pattern.finditer(body):
            start,end=m.span('name');obs=m.group('name')
            if not _pop_label(obs):continue
            k=norm(obs)
            # Do not silently classify a one-token surname or entirely generic phrase.
            if kind=='person' and len([t for t in k.split() if len(t)>1])<2:continue
            hits[(start,end,kind)]=(obs,start,end,kind)
            if len(hits)>=_POP_CAP_HITS:
                capped=True;break
        if capped:break
    return sorted(hits.values(),key=lambda x:(x[1],x[2],x[3])),capped
def _pop_excerpt(body,a,b):
    return body[max(0,a-100):min(len(body),b+100)]
def _pop_insert(c,obs,kind,field,channel,unit,collection,*,pk=None,sid=None,url=None,label=None,year=None,digest=None,page=None,body_hash=None,a=None,b=None,record_hash=None,excerpt=''):
    n=_pop_label(obs)
    if n is None:return
    key=norm(n);cid=_pop_digest(key);kind=kind if kind in _POP_TYPES else 'unresolved'
    priority={'structured_record':3,'mention_index':2,'indexed_pdf':1,'record_text':1}[channel]
    c.execute("""INSERT INTO candidate(id,name_key,label,priority) VALUES(?,?,?,?)
      ON CONFLICT(id) DO UPDATE SET label=excluded.label,priority=excluded.priority
      WHERE excluded.priority>candidate.priority""",(cid,key,n,priority))
    eid=_pop_digest(cid,channel,unit,field,kind,a,b)
    c.execute("""INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
      (eid,cid,channel,kind,obs,field,unit,collection,pk,sid,url,label,year,digest,page,body_hash,a,b,record_hash,excerpt))
def _pop_build_known(c,data):
    with _pop_closing(_pop_ro(Path(data)/'atlas_knowledge_3062.sqlite')) as src:
        src.execute('BEGIN')
        c.executemany('INSERT OR IGNORE INTO known VALUES(?,?,?,?,?)',((norm(r['label']),r['id'],r['label'],r['kind'],r['label']) for r in src.execute('SELECT id,label,kind FROM entity') if norm(r['label'])))
        c.executemany('INSERT OR IGNORE INTO known VALUES(?,?,?,?,?)',((norm(r['matched_label']),r['id'],r['label'],r['kind'],r['matched_label']) for r in src.execute('SELECT e.id,e.label,e.kind,a.label matched_label FROM alias a JOIN entity e ON e.id=a.entity_id') if norm(r['matched_label'])))
def _pop_finalize(c):
    c.executescript("""
      CREATE INDEX ev_candidate ON evidence(candidate_id,channel);
      CREATE INDEX ev_collection ON evidence(collection,candidate_id);
      CREATE INDEX ev_channel ON evidence(channel,candidate_id);
      CREATE TEMP TABLE sums AS SELECT candidate_id,count(*) hits,count(DISTINCT unit) units,
      sum(channel='structured_record') structured,
      count(DISTINCT CASE WHEN kind_hint<>'unresolved' THEN kind_hint END) type_count,
      min(CASE WHEN kind_hint<>'unresolved' THEN kind_hint END) hint
      FROM evidence GROUP BY candidate_id;
      CREATE UNIQUE INDEX sum_cid ON sums(candidate_id);
      UPDATE candidate SET hits=(SELECT hits FROM sums WHERE candidate_id=id),
        units=(SELECT units FROM sums WHERE candidate_id=id),
        structured=(SELECT structured FROM sums WHERE candidate_id=id),
        kind_hint=(SELECT CASE WHEN type_count>1 THEN 'mixed' WHEN type_count=1 THEN hint ELSE 'unresolved' END FROM sums WHERE candidate_id=id),
        known_count=(SELECT count(DISTINCT entity_id) FROM known WHERE known.name_key=candidate.name_key);
      DROP TABLE sums;
      CREATE INDEX cand_order ON candidate(known_count,structured DESC,units DESC,name_key);
      CREATE INDEX cand_kind ON candidate(kind_hint,known_count);
    """)
def population_build(data,target):
    """Build fresh staging index; all input SQLite connections opened mode=ro."""
    data=Path(data);target=Path(target)
    if target.exists():raise RuntimeError('Population staging file already exists')
    start=_pop_time.perf_counter()
    meta={'method':POP_METHOD,'records_scanned':0,'records_total':0,'record_text_scanned':0,'structured_records':0,'invalid_payloads':0,'pdf_pages_scanned':0,'pdf_pages_total':0,'pdf_text_pages':0,'pdf_documents':0,'pdf_hash_errors':0,'capped_text_units':0,'mention_hits_scanned':0,'unlinked_mentions':0,'identity_inferred':False,'historical_verification':False}
    with _pop_closing(sqlite3.connect(target)) as dst:
        dst.execute('PRAGMA journal_mode=DELETE');dst.execute('PRAGMA synchronous=NORMAL');dst.execute('PRAGMA foreign_keys=ON');dst.executescript(POP_SCHEMA)
        _pop_build_known(dst,data)
        # Import historical mention-index observations without treating its old dictionary as the current identity registry.
        with _pop_closing(_pop_ro(data/DBNAME)) as mc:
            mc.execute('BEGIN')
            old=[dict(r) for r in mc.execute("""SELECT h.*,m.label name_label,d.collection,d.kind,d.label record_label,d.year,d.source
              FROM mention_hit h JOIN mention_name m ON m.name_key=h.name_key JOIN document_ref d ON d.pk=h.pk""")]
        old_pk={r['pk'] for r in old};linked={}
        with _pop_closing(_pop_ro(data/'atlas.sqlite')) as src:
            src.execute('BEGIN');meta['records_total']=src.execute('SELECT count(*) FROM records').fetchone()[0]
            print('LOCAL RECORDS SNAPSHOT:',meta['records_total'],flush=True)
            for rec in src.execute('SELECT pk,collection,source_id,kind,label,detail,year,source,payload FROM records ORDER BY pk'):
                meta['records_scanned']+=1
                pk,cid,sid,kind,label,body,year,url,payload=tuple(rec)
                if pk in old_pk:linked[pk]=(cid,sid,label,url)
                unit='record:'+packed([cid,sid])
                kwargs=dict(pk=pk,sid=sid,url=url,label=label,year=year)
                obj=None
                if kind in TYPED or _POP_KEY_PATTERN.search(payload or ''):
                    try:obj=json.loads(payload)
                    except (ValueError,TypeError):meta['invalid_payloads']+=1
                    found=list(_pop_structured(obj,kind,label))
                    if found:
                        meta['structured_records']+=1;rh=_pop_sha(payload)
                        for obs,path,hint in found:
                            _pop_insert(dst,obs,hint,path,'structured_record',unit,cid,record_hash=rh,excerpt=obs,**kwargs)
                # Search stored textual detail for explicit name-context markers, not numeric series values.
                if body and _POP_MARKERS.search(body):
                    meta['record_text_scanned']+=1;hits,cap=_pop_text(body)
                    if cap:meta['capped_text_units']+=1
                    if hits:
                        bh=_pop_sha(body)
                        for obs,a,b,hint in hits:
                            _pop_insert(dst,obs,hint,'@record/detail','record_text',unit,cid,record_hash=bh,a=a,b=b,excerpt=_pop_excerpt(body,a,b),**kwargs)
                if meta['records_scanned']%100000==0:
                    dst.commit();print('RECORDS SCANNED:',meta['records_scanned'],'/',meta['records_total'],flush=True)
            assert meta['records_scanned']==meta['records_total']
            for r in old:
                meta['mention_hits_scanned']+=1;link=linked.get(r['pk'])
                good=bool(link and (link[0],link[2],link[3])==(r['collection'],r['record_label'],r['source']))
                if good:unit='record:'+packed([link[0],link[1]])
                else:
                    unit='mention-snapshot:'+packed([r['pk'],r['collection'],r['source']]);meta['unlinked_mentions']+=1
                hint=r['kind_hint'] if r['kind_hint'] in _POP_TYPES else 'unresolved'
                _pop_insert(dst,r['name_label'],hint,r['channel']+':'+r['field'],'mention_index',unit,r['collection'],pk=r['pk'] if good else None,
                            sid=link[1] if good else None,url=r['source'],label=r['record_label'],year=r['year'],excerpt=r['excerpt'])
            dst.commit()
        # 44B is the currently served exact PDF index; use its actual body hashes.
        with _pop_closing(_pop_ro(data/'atlas_evidence_text_44b.sqlite')) as pdf:
            pdf.execute('BEGIN')
            meta['pdf_pages_total']=pdf.execute('SELECT count(*) FROM pdf_page').fetchone()[0]
            meta['pdf_documents']=pdf.execute('SELECT count(DISTINCT sha256) FROM pdf_page').fetchone()[0]
            for digest,page,body,bhash in pdf.execute('SELECT sha256,page,body,body_hash FROM pdf_page ORDER BY sha256,page'):
                meta['pdf_pages_scanned']+=1
                if _pop_sha(body)!=bhash:meta['pdf_hash_errors']+=1;continue
                if body.strip():meta['pdf_text_pages']+=1
                hits,cap=_pop_text(body)
                if cap:meta['capped_text_units']+=1
                for obs,a,b,hint in hits:
                    _pop_insert(dst,obs,hint,'body','indexed_pdf','pdf:'+digest+':'+str(page),'indexed-pdf-44b',digest=digest,page=page,body_hash=bhash,a=a,b=b,excerpt=_pop_excerpt(body,a,b))
            assert meta['pdf_pages_scanned']==meta['pdf_pages_total'] and meta['pdf_hash_errors']==0
        _pop_finalize(dst)
        meta['elapsed_seconds']=round(_pop_time.perf_counter()-start,2)
        dst.executemany('INSERT INTO meta VALUES(?,?)',[(k,packed(v)) for k,v in meta.items()])
        dst.commit()
        if dst.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise RuntimeError('Derived index integrity failed')
        if dst.execute('PRAGMA foreign_key_check').fetchone():raise RuntimeError('Derived index foreign keys failed')
        return population_query(dst,{'mode':'population_stats'})
def population_query(c,p):
    c.row_factory=sqlite3.Row
    mode=p.get('mode')
    if mode=='population_stats':
        meta={r[0]:json.loads(r[1]) for r in c.execute('SELECT key,value FROM meta')}
        summary=dict(c.execute('SELECT count(*) candidates,coalesce(sum(known_count=0),0) unmatched,coalesce(sum(known_count>0),0) matched,coalesce(sum(hits),0) hits FROM candidate').fetchone())
        channels=[dict(r) for r in c.execute('SELECT channel,count(*) hits,count(DISTINCT candidate_id) names,count(DISTINCT unit) units FROM evidence GROUP BY channel ORDER BY channel')]
        kinds=[dict(r) for r in c.execute('SELECT kind_hint,count(*) names,sum(known_count=0) unmatched FROM candidate GROUP BY kind_hint ORDER BY kind_hint')]
        collections=[dict(r) for r in c.execute('SELECT collection,count(DISTINCT candidate_id) names,count(*) hits FROM evidence GROUP BY collection ORDER BY names DESC,collection')]
        return dict(method=POP_METHOD,meta=meta,summary=summary,channels=channels,kinds=kinds,collections=collections)
    offset=max(0,min(10000000,int(p.get('offset',0))))
    if mode=='population_search':
        q=norm(str(p.get('q',''))[:180]);kind=p.get('kind','');match=p.get('match','');channel=p.get('channel','');collection=p.get('collection','')
        if kind not in ('','person','organization','government','unresolved','mixed') or match not in ('','matched','unmatched') or channel not in ('','structured_record','record_text','indexed_pdf','mention_index'):raise ValueError('Invalid discovery filter')
        where=[];args=[]
        if q:where.append('instr(c.name_key,?)>0');args.append(q)
        if kind:where.append('c.kind_hint=?');args.append(kind)
        if match:where.append('c.known_count'+('=0' if match=='unmatched' else '>0'))
        if channel or collection:
            terms=['e.candidate_id=c.id']
            if channel:terms.append('e.channel=?');args.append(channel)
            if collection:terms.append('e.collection=?');args.append(collection)
            where.append('EXISTS(SELECT 1 FROM evidence e WHERE '+' AND '.join(terms)+')')
        base=' FROM candidate c'+(' WHERE '+' AND '.join(where) if where else '')
        total=c.execute('SELECT count(*)'+base,args).fetchone()[0]
        rows=c.execute('SELECT c.*'+base+' ORDER BY (c.structured>0) DESC,c.units DESC,c.name_key LIMIT 60 OFFSET ?',args+[offset]).fetchall()
        return dict(total=total,offset=offset,limit=60,rows=[dict(r) for r in rows])
    if mode=='population_profile':
        cid=p.get('id','')
        if not re.fullmatch('[a-f0-9]{64}',cid):raise ValueError('Invalid candidate ID')
        row=c.execute('SELECT * FROM candidate WHERE id=?',(cid,)).fetchone()
        if row is None:raise ValueError('Unknown candidate')
        known=[dict(r) for r in c.execute('SELECT entity_id,label,kind,matched_label FROM known WHERE name_key=? ORDER BY entity_id,matched_label',(row['name_key'],))]
        channel=p.get('channel','');collection=p.get('collection','')
        if channel not in ('','structured_record','record_text','indexed_pdf','mention_index'):raise ValueError('Invalid evidence channel')
        base=" FROM evidence WHERE candidate_id=? AND (?='' OR channel=?) AND (?='' OR collection=?)"
        args=(cid,channel,channel,collection,collection)
        # A filter limits displayed references, not aggregate candidate totals.
        total=c.execute('SELECT count(*)'+base,args).fetchone()[0]
        rows=c.execute('SELECT *'+base+" ORDER BY CASE channel WHEN 'structured_record' THEN 0 WHEN 'indexed_pdf' THEN 1 WHEN 'record_text' THEN 2 ELSE 3 END,year IS NULL,year,id LIMIT 40 OFFSET ?",args+(offset,)).fetchall()
        return dict(candidate=dict(row),known=known,total=total,offset=offset,limit=40,rows=[dict(r) for r in rows],identity_inferred=False)
    raise ValueError('Unknown population mode')
_pop_previous_read=read
def read(data,p):
    if p.get('mode') not in ('population_stats','population_search','population_profile'):
        return _pop_previous_read(data,p)
    with _pop_closing(_pop_ro(Path(data)/POP_DB)) as c:
        return population_query(c,p)
