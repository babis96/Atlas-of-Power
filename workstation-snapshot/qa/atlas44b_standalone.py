from pathlib import Path
from datetime import datetime
from contextlib import closing
from collections import Counter,defaultdict
from urllib.parse import urlsplit
import os,sys,re,json,sqlite3,hashlib
import shutil,subprocess,importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"88f7c07b54b242a59677c7ef9de9723405357f3c842ceb95ca7608eda7d6981d",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"c143029e24b8f7d6224a492e3de0f4feba7fa35707b33373498f3873d45fd6ce",
    "web/index.html":"0902b25627877f391702fd84e77923e8c526e1ff6497e602e77944c4448f33c9",
    "web/style.css":"18235448d640b487507c63a30fc50537b75497f6e42eef18ae9a53df0ce76628"
}

NIBID=(
    "src:18c309cb39f8d52776aa061b7fea6cd2f"
    "610d63b93b784b0a25e7903a928022d"
)

OLD_EVIDENCE="atlas_evidence_42.sqlite"
OLD_TEXT="atlas_evidence_text_44.sqlite"

NEW_EVIDENCE="atlas_evidence_44b.sqlite"
NEW_TEXT="atlas_evidence_text_44b.sqlite"

MAX_ATTEMPTS=8
MAX_PDF_PAGES=120
MAX_TOTAL_PAGES=300
MAX_IMAGE_BYTES=150*1024*1024

EXTENSION=r"""

# ATLAS 4.4B PRIMARY SOURCE EXPANSION

E42_DB='atlas_evidence_44b.sqlite'
E44_DB='atlas_evidence_text_44b.sqlite'

_e44a_stats=e44_stats

def e44_stats(c):

    result=_e44a_stats(c)

    result['method']='4.4B'

    return result

"""

CSS=r'''

/* ATLAS 4.4B ARCHIVE COVERAGE */

.a44b-coverage{
    background:#edf5f2;
    border:1px solid #d2e3dc;
    border-radius:8px;
    padding:14px;
    margin:12px 0;
    line-height:1.6;
}

.a44b-document{
    display:flex;
    flex-wrap:wrap;
    align-items:center;
    gap:10px;
    margin:8px 0;
    padding:9px;
    border-bottom:1px solid #dce5eb;
    overflow-wrap:anywhere;
}
'''

def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas44_standalone.py'

    manifest=json.loads(
        (ROOT/'qa'/'atlas44_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert manifest['version']=='4.4A'
    assert manifest['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas44_permanent_qa',path
    )

    q44=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q44)

    q43,q42,q,_=q44.load_qa()

    print('PERMANENT ATLAS 4.4A QA: VERIFIED')

    return q44,q43,q42,q,manifest


def candidates(c):

    rows=c.execute('''
        SELECT d.id,d.url,count(a.claim_id),
            sum(CASE
                WHEN a.physical_page IS NOT NULL
                THEN 1 ELSE 0 END)

        FROM document d

        JOIN anchor a
            ON a.document_id=d.id

        WHERE d.kind='pdf'

        AND NOT EXISTS(
            SELECT 1 FROM version v
            WHERE v.document_id=d.id
        )

        AND NOT EXISTS(
            SELECT 1 FROM attempt t
            WHERE t.document_id=d.id
        )

        GROUP BY d.id,d.url

        ORDER BY 4 DESC,3 DESC,d.url
    ''')

    result=[]

    for did,url,total,pages in rows:

        try:

            u=urlsplit(url)

            if not (

                u.scheme=='https'

                and u.hostname==
                    'documents1.worldbank.org'

                and u.port in (None,443)

                and not u.username
                and not u.password

                and not u.query
                and not u.fragment

                and u.path.startswith(
                    '/curated/en/'
                )

                and u.path.lower().endswith(
                    '.pdf'
                )
            ):

                continue

        except ValueError:

            continue

        result.append(
            (did,url,total,pages)
        )

    return result


def coverage(e,t):

    pages=dict(
        t.execute(
            'SELECT sha256,pages FROM pdf'
        )
    )

    linked=defaultdict(set)

    for cid,page,digest,state in e.execute('''

        SELECT a.claim_id,a.physical_page,
            v.sha256,a.state

        FROM anchor a

        JOIN version v
            ON v.document_id=a.document_id

    '''):

        assert digest in pages

        if state=='conflicting_page_references':

            status='conflicting'

        elif page is None:

            status='unknown_page'

        elif 1<=page<=pages[digest]:

            status='page_exists'

        else:

            status='page_out_of_range'

        linked[cid].add(status)

    counts=Counter(

        next(iter(s))
        if len(s)==1

        else 'version_disagreement'

        for s in linked.values()
    )

    return dict(counts),len(linked)


def check_pages(e,did,n):

    return e.execute('''

        SELECT count(*)
        FROM anchor

        WHERE document_id=?

        AND physical_page IS NOT NULL

        AND (
            physical_page<1
            OR physical_page>?
        )

    ''',(did,n)).fetchone()[0]


def synthetic_qa():

    with closing(
        sqlite3.connect(':memory:')
    ) as e:

        with closing(
            sqlite3.connect(':memory:')
        ) as t:

            e.executescript('''

                CREATE TABLE document(
                    id,url,kind
                );

                CREATE TABLE anchor(
                    claim_id,document_id,
                    physical_page,state
                );

                CREATE TABLE version(
                    document_id,sha256
                );

                CREATE TABLE attempt(
                    document_id
                );

            ''')

            t.execute(
                'CREATE TABLE pdf(sha256,pages)'
            )

            host=(
                'https://documents1.worldbank.org'
                '/curated/en/'
            )

            e.executemany(
                'INSERT INTO document VALUES(?,?,?)',
                [
                    ('a',host+'a.pdf','pdf'),
                    ('b',host+'b.pdf','pdf'),
                    ('c','https://example.org/c.pdf','pdf'),
                    ('d',host+'d.pdf?x=1','pdf'),
                    ('e',host+'e.pdf','pdf'),
                    ('f',host+'f.pdf','pdf')
                ]
            )

            e.executemany(
                'INSERT INTO anchor VALUES(?,?,?,?)',
                [
                    ('a1','a',2,'pdf_page_candidate'),
                    ('a2','a',3,'pdf_page_candidate'),
                    ('b1','b',None,'unverified_remote_reference'),
                    ('c1','c',1,'pdf_page_candidate'),
                    ('d1','d',1,'pdf_page_candidate'),
                    ('e1','e',1,'pdf_page_candidate'),
                    ('f1','f',5,'pdf_page_candidate')
                ]
            )

            e.execute(
                'INSERT INTO version VALUES(?,?)',
                ('e','hash')
            )

            e.execute(
                'INSERT INTO attempt VALUES(?)',
                ('f',)
            )

            t.execute(
                'INSERT INTO pdf VALUES(?,?)',
                ('hash',2)
            )

            assert [
                r[0] for r in candidates(e)
            ]==['a','b']

            assert check_pages(e,'a',2)==1

            assert check_pages(e,'a',3)==0

            assert coverage(e,t)==(
                {'page_exists':1},1
            )

            e.execute(
                'INSERT INTO version VALUES(?,?)',
                ('a','hash')
            )

            e.execute(
                'INSERT INTO version VALUES(?,?)',
                ('b','hash')
            )

            assert coverage(e,t)==(
                {
                    'page_exists':2,
                    'page_out_of_range':1,
                    'unknown_page':1
                },4
            )

            t.execute(
                'INSERT INTO pdf VALUES(?,?)',
                ('other',3)
            )

            e.execute(
                'INSERT INTO version VALUES(?,?)',
                ('a','other')
            )

            assert coverage(e,t)==(
                {
                    'page_exists':2,
                    'version_disagreement':1,
                    'unknown_page':1
                },4
            )

    print('ACQUISITION AND COVERAGE CORE: 6/6 PASS')


def read_managed(path,digest,size):

    managed=(
        ROOT/'data'/'evidence42'/'objects'
    ).resolve()

    file=(ROOT/path).resolve()

    assert file.parent==managed

    assert file.name==digest+'.pdf'

    assert 0<size<=30*1024*1024

    blob=file.read_bytes()

    assert len(blob)==size

    assert sha(blob)==digest

    return blob


def current_pages(t):

    return t.execute(
        'SELECT coalesce(sum(pages),0) FROM pdf'
    ).fetchone()[0]


def current_image_bytes(t):

    return t.execute(
        'SELECT coalesce(sum(length(png)),0) FROM pdf_page'
    ).fetchone()[0]


def preserve_original_content(old_e,old_t,e,t):

    for table in (
        'document','anchor','local_file'
    ):

        a=old_e.execute(
            'SELECT * FROM '+table+' ORDER BY 1'
        ).fetchall()

        b=e.execute(
            'SELECT * FROM '+table+' ORDER BY 1'
        ).fetchall()

        assert a==b,table

    for row in old_e.execute('''

        SELECT document_id,sha256,bytes,
            path,final_url,retrieved

        FROM version

    '''):

        other=e.execute('''

            SELECT document_id,sha256,bytes,
                path,final_url,retrieved

            FROM version

            WHERE document_id=?
            AND sha256=?

        ''',row[:2]).fetchone()

        assert other==row

    for digest, in old_t.execute(
        'SELECT sha256 FROM pdf'
    ):

        assert old_t.execute('''
            SELECT *
            FROM pdf
            WHERE sha256=?
        ''',(digest,)).fetchone()==t.execute('''
            SELECT *
            FROM pdf
            WHERE sha256=?
        ''',(digest,)).fetchone()

        a=old_t.execute('''
            SELECT *
            FROM pdf_page
            WHERE sha256=?
            ORDER BY page
        ''',(digest,))

        b=t.execute('''
            SELECT *
            FROM pdf_page
            WHERE sha256=?
            ORDER BY page
        ''',(digest,))

        from itertools import zip_longest

        for x,y in zip_longest(a,b):

            assert x is not None
            assert y is not None
            assert x==y

    print(
        'ALL ORIGINAL REFERENCES AND INDEXED PAGES: PRESERVED'
    )


def meta_set(c,key,value):

    c.execute('''

        INSERT OR REPLACE INTO meta(key,value)
        VALUES(?,?)

    ''',(
        key,
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True
        )
    ))


def expand(k,q42,parser,e,t):

    ranked=candidates(e)

    print(
        'ELIGIBLE SOURCE CANDIDATES:',
        len(ranked)
    )

    print(
        'SELECTED SOURCE PRIORITIES:',
        json.dumps([
            {
                'url':url,
                'claims':total,
                'page_candidates':pages
            }
            for _,url,total,pages
            in ranked[:MAX_ATTEMPTS]
        ])
    )

    old_coverage,old_linked=coverage(e,t)

    promoted=[]
    outcomes=[]

    for did,url,total,pages in ranked[:MAX_ATTEMPTS]:

        if current_pages(t)>=MAX_TOTAL_PAGES:

            break

        if current_image_bytes(t)>=MAX_IMAGE_BYTES:

            break

        print(
            'SOURCE ACQUISITION ATTEMPT:',
            url
        )

        q42.acquire_document(e,url)

        version=e.execute('''

            SELECT sha256,bytes,path
            FROM version
            WHERE document_id=?

        ''',(did,)).fetchone()

        if version is None:

            attempt=e.execute('''

                SELECT status,detail
                FROM attempt
                WHERE document_id=?

            ''',(did,)).fetchone()

            outcomes.append({
                'url':url,
                'status':'not_retrieved',
                'detail':list(attempt)
                    if attempt else []
            })

            continue

        digest,size,path=version

        t.execute('SAVEPOINT new_pdf')

        try:

            blob=read_managed(
                path,digest,size
            )

            with parser.open(
                stream=blob,filetype='pdf'
            ) as doc:

                if not doc.is_pdf or doc.needs_pass:

                    raise ValueError(
                        'Invalid or encrypted PDF'
                    )

                n=doc.page_count

            if not 1<=n<=MAX_PDF_PAGES:

                raise ValueError(
                    'PDF exceeds batch page limit'
                )

            bad=check_pages(e,did,n)

            if bad:

                raise ValueError(
                    str(bad)+
                    ' explicit page references outside PDF'
                )

            existing=t.execute('''

                SELECT pages
                FROM pdf
                WHERE sha256=?

            ''',(digest,)).fetchone()

            if existing is None:

                if (
                    current_pages(t)+n
                    >MAX_TOTAL_PAGES
                ):

                    raise ValueError(
                        'Batch total page limit'
                    )

                k.e44_add(
                    t,blob,digest,parser
                )

            else:

                assert existing[0]==n

            if (
                current_image_bytes(t)
                >MAX_IMAGE_BYTES
            ):

                raise ValueError(
                    'Batch rendered image limit'
                )

        except Exception as exc:

            t.execute(
                'ROLLBACK TO new_pdf'
            )

            t.execute(
                'RELEASE new_pdf'
            )

            e.execute('''

                DELETE FROM version
                WHERE document_id=?
                AND sha256=?

            ''',(did,digest))

            e.execute('''

                UPDATE attempt
                SET status=?,detail=?
                WHERE document_id=?

            ''',(
                'retrieved_not_promoted',
                str(exc)[:1000],
                did
            ))

            outcomes.append({
                'url':url,
                'sha256':digest,
                'status':'retrieved_not_promoted',
                'reason':str(exc)
            })

            print(
                'SOURCE PROMOTION DEFERRED:',
                url,str(exc)
            )

            continue

        t.execute(
            'RELEASE new_pdf'
        )

        e.execute('''

            UPDATE version

            SET page_count=?,
                validation=?

            WHERE document_id=?
            AND sha256=?

        ''',(
            n,
            'pdf_structure_opened_and_indexed',
            did,digest
        ))

        e.execute('''

            UPDATE attempt

            SET status=?,detail=?

            WHERE document_id=?

        ''',(
            'retrieved_and_indexed',
            'SHA256 and page index verified',
            did
        ))

        result={
            'url':url,
            'sha256':digest,
            'pages':n,
            'bytes':size,
            'referencing_claims':total,
            'reused_existing_content':
                existing is not None,
            'status':'indexed'
        }

        promoted.append(result)
        outcomes.append(result)

        print(
            'REAL SOURCE INDEXED:',
            json.dumps(result)
        )

    # Upgrade structural metadata in the new snapshot
    # without changing the original evidence database.

    for digest,n in t.execute(
        'SELECT sha256,pages FROM pdf'
    ).fetchall():

        e.execute('''

            UPDATE version

            SET page_count=?,
                validation=?

            WHERE sha256=?

        ''',(
            n,
            'pdf_structure_opened_and_indexed',
            digest
        ))

    new_coverage,new_linked=coverage(e,t)

    report={

        'eligible_sources':len(ranked),

        'attempts':len(outcomes),

        'promoted':len(promoted),

        'initial_linked_claims':old_linked,

        'linked_claims':new_linked,

        'new_linked_claims':
            new_linked-old_linked,

        'initial_page_coverage':old_coverage,

        'page_coverage':new_coverage,

        'outcomes':outcomes,

        'limits':{
            'attempts':MAX_ATTEMPTS,
            'per_pdf_pages':MAX_PDF_PAGES,
            'total_pages':MAX_TOTAL_PAGES,
            'rendered_bytes':MAX_IMAGE_BYTES
        },

        'historical_verification':False,

        'spatial_certification':False
    }

    assert new_linked>=old_linked

    meta_set(
        e,'batch_44b',report
    )

    meta_set(
        t,'batch_44b',report
    )

    meta_set(
        t,
        'anchor_page_coverage',
        new_coverage
    )

    meta_set(
        t,
        'linked_claims',
        new_linked
    )

    versions=[]

    for row in e.execute('''

        SELECT v.sha256,v.bytes,v.path,
            d.url,v.page_count

        FROM version v

        JOIN document d
            ON d.id=v.document_id

        ORDER BY v.sha256,d.url

    '''):

        versions.append(
            dict(zip(
                (
                    'sha256','bytes','path',
                    'url','page_count'
                ),
                row
            ))
        )

    meta_set(
        t,
        'source_versions',
        versions
    )

    print(
        'REAL ACQUISITION REPORT:',
        json.dumps(
            report,
            ensure_ascii=False
        )
    )

    return report,promoted


def prepare_browser(
    q44,q43,q42,q,stats,promoted
):

    q44.prepare_browser(
        q43,q42,q,stats,'RESTRICTED'
    )

    previous=q.qa_namespace['run_browser']

    def run44b(c):

        previous(c)

        print(
            '=== ATLAS 4.4B EXPANSION BROWSER QA ==='
        )

        batch=stats['metadata']['batch_44b']

        assert c.ev(

            "Number(document.querySelector("
            "'.a44b-coverage')"
            ".dataset.linkedClaims)"

        )==batch['linked_claims']

        print(
            'REAL EXPANDED COVERAGE DISPLAY: PASS'
        )

        first=promoted[0]

        digest=first['sha256']

        c.ev(

            "(async()=>{await AG44.open("+
            json.dumps(digest)+
            ",1);return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.a44-viewer')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.a44-viewer')"
            ".dataset.sha256==="+
            json.dumps(digest),

            'NEW PRIMARY SOURCE PAGE'
        )

        d=q.get({
            'mode':'evidence_text_page',
            'sha256':digest,
            'page':'1'
        })

        assert c.ev(
            "document.querySelector("
            "'.a44-image').width"
        )==d['width']

        assert c.ev(
            "document.querySelector("
            "'.a44-image').height"
        )==d['height']

        assert c.ev(
            "document.querySelector("
            "'.a44-viewer').dataset.imageVerified"
        )=='true'

        assert not d['certified']

        q.click(c,'.a44-close')

        q.wait(
            c,
            "!document.querySelector('.a44-viewer')",
            'NEW SOURCE VIEWER CLOSE'
        )

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('ATLAS 4.4B BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run44b


def verify_only():

    import atlas_knowledge as k

    q44,q43,q42,q,_=load_qa()

    data=ROOT/'data'

    manifest=json.loads(
        (ROOT/'qa'/'atlas44b_manifest.json')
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
            data/name
        )==digest

    with closing(
        q43.readonly(data/NEW_EVIDENCE)
    ) as e:

        with closing(
            q43.readonly(data/NEW_TEXT)
        ) as t:

            k.e44_verify(t)

            q42.verify_versions(e)

            stats=k.e44_stats(t)

            assert stats==q.get({
                'mode':'evidence_text_stats'
            })

            assert coverage(e,t)[1]==stats[
                'metadata'
            ]['linked_claims']

    prepare_browser(
        q44,q43,q42,q,
        stats,manifest['promoted']
    )

    q.browser_qa()

    print('STANDALONE ATLAS 4.4B QA: PASS')


def main():

    print(
        '=== ATLAS 4.4B PRIMARY SOURCE EXPANSION ==='
    )

    import atlas_knowledge as oldk

    q44,q43,q42,q,manifest=load_qa()

    synthetic_qa()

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

    protected={

        data/name:digest

        for name,digest in manifest[
            'protected_databases'
        ].items()
    }

    protected[data/OLD_TEXT]=manifest[
        'index_sha256'
    ]

    def check_protected():

        for path,digest in protected.items():

            assert q43.file_sha(path)==digest,path.name

    check_protected()

    tests=dict(q.TESTS)

    tests['ontology']={
        'mode':'ontology_projection',
        'id':NIBID
    }

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    before_evidence=q.get({
        'mode':'evidence_stats'
    })

    before_text=q.get({
        'mode':'evidence_text_stats'
    })

    assert before_text==manifest['stats']

    assert before_text['page_count']==59

    assert before_text['words']==18974

    assert before_evidence['counts']['anchor']==16287

    assert before_evidence['counts']['version']==2

    assert before_evidence['counts'][
        'anchors_with_retrieved_document'
    ]==125

    print('CERTIFIED 4.4A LIVE BASELINE: PASS')

    parser=q44.parser_module()

    assert parser.VersionBind==manifest['parser']

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas44b_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(
        compile(
            knowledge,
            'atlas44b_candidate.py',
            'exec'
        ),
        k.__dict__
    )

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

    final_e=data/NEW_EVIDENCE
    final_t=data/NEW_TEXT

    assert not final_e.exists()
    assert not final_t.exists()

    candidate_e=data/'atlas44b_evidence_candidate.sqlite'

    candidate_t=data/'atlas44b_text_candidate.sqlite'

    assert not candidate_e.exists()
    assert not candidate_t.exists()

    permanent=ROOT/'qa'/'atlas44b_standalone.py'

    manifest_path=ROOT/'qa'/'atlas44b_manifest.json'

    assert not permanent.exists()
    assert not manifest_path.exists()

    for name in (OLD_EVIDENCE,OLD_TEXT):

        for suffix in (
            '-wal','-shm','-journal'
        ):

            assert not (
                data/(name+suffix)
            ).exists()

    installed=[]
    written=[]
    qa_written=[]

    stopped=False
    process=None

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        shutil.copy2(
            data/OLD_EVIDENCE,candidate_e
        )

        shutil.copy2(
            data/OLD_TEXT,candidate_t
        )

        with closing(
            sqlite3.connect(candidate_e)
        ) as e:

            with closing(
                sqlite3.connect(candidate_t)
            ) as t:

                e.execute(
                    'PRAGMA foreign_keys=ON'
                )

                t.execute(
                    'PRAGMA foreign_keys=ON'
                )

                report,promoted=expand(
                    k,q42,parser,e,t
                )

                (backup/'acquisition44b.json').write_text(

                    json.dumps(
                        report,
                        ensure_ascii=False,
                        indent=2
                    ),

                    encoding='utf-8'
                )

                assert promoted,(
                    'No additional source promoted; '
                    'see acquisition report'
                )

                assert report[
                    'new_linked_claims'
                ]>0

                with closing(
                    q43.readonly(data/OLD_EVIDENCE)
                ) as old_e:

                    with closing(
                        q43.readonly(data/OLD_TEXT)
                    ) as old_t:

                        preserve_original_content(
                            old_e,old_t,e,t
                        )

                with closing(
                    q43.readonly(
                        data/oldk.DBNAME
                    )
                ) as original_knowledge:

                    assert k.e42_check(
                        e,original_knowledge
                    )==16287

                q42.verify_versions(e)

                e.commit()

                meta_set(

                    t,

                    'evidence_index_sha256',

                    q43.file_sha(candidate_e)
                )

                t.execute(
                    "INSERT INTO pdf_fts(pdf_fts) "
                    "VALUES('integrity-check')"
                )

                t.commit()

                k.e44_verify(t)

                stats=k.e44_stats(t)

                evidence_stats=k.e42_stats(e)

                assert stats['page_count']>=59

                assert stats['words']>=18974

                assert evidence_stats[
                    'counts'
                ]['anchor']==16287

                assert evidence_stats[
                    'counts'
                ]['anchors_with_retrieved_document']==(
                    report['linked_claims']
                )

                assert stats[
                    'certified_spatial_anchors'
                ]==0

                print(
                    'EXPANDED EVIDENCE STATISTICS:',
                    json.dumps(
                        evidence_stats,
                        ensure_ascii=False
                    )
                )

                print(
                    'EXPANDED FULLTEXT STATISTICS:',
                    json.dumps(
                        stats,
                        ensure_ascii=False
                    )
                )

        eh=q43.file_sha(candidate_e)
        th=q43.file_sha(candidate_t)

        js=originals['web/app.js'].decode(
            'utf-8-sig'
        )

        start=js.index(
            'const AG44=(()=>{'
        )

        end=js.index(
            'const AG40=(()=>{',
            start
        )

        section=js[start:end]

        section=q43.once(

            section,

            '            for(const r of d.documents){',

            r'''            const batch=d.metadata.batch_44b;

            if(batch){

                const coverage=E(
                    'div',null,'a44b-coverage'
                );

                coverage.dataset.linkedClaims=String(
                    batch.linked_claims
                );

                coverage.append(

                    E('strong',
                        'Επέκταση πρωτογενούς αρχείου'),

                    E('p',
                        batch.linked_claims+
                        ' ισχυρισμοί με τοπικά έγγραφα · +'+
                        batch.new_linked_claims+
                        ' νέες συνδέσεις'),

                    E('p',
                        batch.promoted+
                        ' νέα έγγραφα από '+
                        batch.attempts+
                        ' προσπάθειες ανάκτησης'),

                    E('p',
                        'Κάλυψη δεν σημαίνει πιστοποίηση '+
                        'ιστορικής αλήθειας.',
                        'a40-muted')
                );

                stats.append(coverage);
            }

            for(const r of d.documents){'''
        )

        section=q43.once(

            section,

            '                stats.append(b);',

            r'''                const row=E(
                    'div',null,'a44b-document'
                );

                row.append(b);

                const versions=(
                    d.metadata.source_versions||[]
                ).filter(
                    v=>v.sha256===r.sha256
                );

                for(const v of versions){

                    if(
                        typeof v.url==='string'
                        &&/^https?:\/\//i.test(v.url)
                    ){

                        row.append(
                            urlLink(v.url)
                        );
                    }
                }

                stats.append(row);'''
        )

        js=js[:start]+section+js[end:]

        html=q43.once(

            originals['web/index.html']
            .decode('utf-8-sig'),

            'Research workstation / Evidence Index 4.4A',

            'Research workstation / Source Expansion 4.4B'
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

        check=backup/'candidate44b.js'

        check.write_bytes(new['web/app.js'])

        node=shutil.which('node')

        assert node

        subprocess.run(
            [node,'--check',str(check)],
            check=True
        )

        check.unlink()

        print('COMPLETE JAVASCRIPT SYNTAX: PASS')

        check_protected()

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

        for candidate,final,digest in (

            (candidate_e,final_e,eh),

            (candidate_t,final_t,th)

        ):

            assert not final.exists()

            os.replace(candidate,final)

            installed.append(
                (final,digest)
            )

            assert q43.file_sha(final)==digest

        print('EXPANDED ARCHIVE SNAPSHOTS: INSTALLED')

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

        assert q.get({
            'mode':'evidence_text_stats'
        })==stats

        assert q.get({
            'mode':'evidence_stats'
        })==evidence_stats

        for item in promoted:

            p={
                'mode':'evidence_text_page',
                'sha256':item['sha256'],
                'page':'1'
            }

            assert q.get(p)==k.read(
                data,p
            )

        print(
            'ALL NEW PRIMARY SOURCES LIVE/OFFLINE MATCH: PASS'
        )

        regression()

        prepare_browser(
            q44,q43,q42,q,
            stats,promoted
        )

        q.browser_qa()

        regression()

        check_protected()

        for path,digest in installed:

            assert q43.file_sha(path)==digest

        with closing(
            q43.readonly(final_t)
        ) as t:

            k.e44_verify(t)

        with closing(
            q43.readonly(final_e)
        ) as e:

            q42.verify_versions(e)

            with closing(
                q43.readonly(data/oldk.DBNAME)
            ) as original_knowledge:

                assert k.e42_check(
                    e,original_knowledge
                )==16287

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

        certification={

            'version':'4.4B',

            'source_hashes':{

                name:sha(
                    (ROOT/name).read_bytes()
                )

                for name in EXPECTED
            },

            'database_hashes':{

                path.name:digest

                for path,digest
                in list(protected.items())+
                   installed
            },

            'stats':stats,

            'acquisition':report,

            'promoted':promoted,

            'historical_verification':False,

            'certified_spatial_anchors':0,

            'ocr_performed':False
        }

        q.atomic_write(
            manifest_path,
            json.dumps(
                certification,
                ensure_ascii=False,
                indent=2
            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT 4.4B QA:',permanent)

        print('PERMANENT ACQUISITION MANIFEST: PASS')

    except BaseException:

        check_protected()

        for path,digest in installed:

            assert q43.file_sha(path)==digest,(
                'Concurrent index modification'
            )

        for name in written:

            assert (
                ROOT/name
            ).read_bytes()==new[name],(
                'Concurrent source modification'
            )

        if (
            process is not None
            and process.poll() is None
        ):

            process.terminate()

            process.wait(timeout=20)

        for name in reversed(written):

            q.atomic_write(
                ROOT/name,originals[name]
            )

        for path,digest in installed:

            path.unlink()

        for path in qa_written:

            path.unlink()

        if stopped:

            q.wait_port_free()

            restored=q.start_server(
                server['ExecutablePath']
            )

            q.ready(restored)

            assert q.get({
                'mode':'evidence_text_stats'
            })==before_text

            assert q.get({
                'mode':'evidence_stats'
            })==before_evidence

            print(
                'CERTIFIED ATLAS 4.4A RESTORED: PASS'
            )

        print(
            'RETRIEVED OBJECTS RETAINED; '
            'FAILED SNAPSHOT NOT PROMOTED'
        )

        raise

    finally:

        for path in (
            candidate_e,candidate_t
        ):

            if path.exists():

                path.unlink()

    print('ATLAS 4.4B: CERTIFIED')

    print(
        'NEW SOURCE VERSIONS:',
        len(promoted)
    )

    print(
        'TOTAL UNIQUE INDEXED PDFS:',
        len(stats['documents'])
    )

    print(
        'TOTAL INDEXED PAGES:',
        stats['page_count']
    )

    print(
        'TOTAL EXTRACTED WORDS:',
        stats['words']
    )

    print(
        'PAGES WITHOUT TEXT:',
        stats['no_text_pages']
    )

    print(
        'NEW CLAIM COVERAGE:',
        report['new_linked_claims']
    )

    print(
        'TOTAL CLAIM COVERAGE:',
        report['linked_claims'],
        '/16287'
    )

    print('ORIGINAL DATABASES: PRESERVED')

    print('ALL ORIGINAL INDEXED PAGES: PRESERVED')

    print('CONTENT HASH DEDUPLICATION: ENABLED')

    print('COVERAGE PRIORITIZATION: ENABLED')

    print('CERTIFIED SPATIAL ANCHORS: 0')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('OCR: NOT PERFORMED')

    print('ADDITIONAL LIBRARIES INSTALLED: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()