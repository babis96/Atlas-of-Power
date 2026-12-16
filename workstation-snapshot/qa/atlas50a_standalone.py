from pathlib import Path
from datetime import datetime
import hashlib,json,sys
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXPECTED={
    "atlas_knowledge.py":"66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"8ffbec25cfafbf0a56d0882b9481ef28e75e887b67f490cf3627c1ad6569c31c",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"adee6c3fabe323ba6e25834aa3c7bed2698f5bd44c31f9c9922a956f813208be"
}

JS=r'''

/* ATLAS 5.0A KNOWLEDGE SYNTHESIS */

function h50Canonical(v){

    if(Array.isArray(v))
        return v.map(h50Canonical);

    if(v&&typeof v==='object')
        return Object.fromEntries(

            Object.keys(v).sort().map(
                k=>[k,h50Canonical(v[k])]
            )
        );

    return v;
}

async function h50Hash(v){

    const bytes=await crypto.subtle.digest(

        'SHA-256',

        new TextEncoder().encode(

            JSON.stringify(h50Canonical(v))
        )
    );

    return Array.from(

        new Uint8Array(bytes),

        b=>b.toString(16).padStart(2,'0')

    ).join('');
}

async function h50Build(scope,model,rows){

    const refs=model.bins.flatMap(

        g=>g.claims.map(
            r=>({...r,category:g.category})
        )
    );

    const map=new Map(rows.map(
        r=>[r.id,r]
    ));

    if(

        refs.length!==model.claim_total

        ||new Set(
            refs.map(r=>r.id)
        ).size!==refs.length

        ||map.size!==rows.length

        ||rows.length!==refs.length

    )throw Error('Incomplete or duplicate scope');

    const sections=[];

    for(const g of model.bins){

        const records=g.claims.map(ref=>{

            const r=map.get(ref.id);

            if(

                !r

                ||r.category!==g.category

                ||r.predicate!==ref.predicate

                ||r.date!==ref.date

                ||r.decision!==ref.decision

            )throw Error('Claim scope mismatch');

            return {

                ...r,

                offset:ref.offset
            };
        });

        const content={

            category:g.category,

            query_scope:scope,

            records,

            counts:{

                total:records.length,

                negative:records.filter(
                    r=>r.polarity===-1
                ).length,

                unreviewed:records.filter(
                    r=>r.decision==='unreviewed'
                ).length,

                missing_locator:records.filter(
                    r=>!r.locator
                ).length,

                indexed_page:records.filter(
                    r=>r.pages?.length
                ).length
            }
        };

        sections.push({

            ...content,

            fingerprint:await h50Hash(content)
        });
    }

    const content={

        method:'5.0A',

        scope,

        sections,

        source_scope_fingerprint:model.fingerprint,

        claim_total:rows.length,

        historical_verification:false,

        automatic_claim_creation:false,

        limitations:[

            'Recorded assertions, not a verified historical narrative.',

            'Indexed page references do not establish support.',

            'Cross-request snapshot is not transactional.',

            'Unrecorded claims are unknown, not absent.'
        ]
    };

    return {

        ...content,

        fingerprint:await h50Hash(content)
    };
}

const h50Cache=new Map();

function h50Scope(s){

    return {

        world:s.world,

        id:s.entity,

        year:s.year,

        category:s.facet
    };
}

function h50Download(v){

    const blob=new Blob(

        [JSON.stringify(v,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download=

        'atlas-synthesis-'+

        v.fingerprint.slice(0,16)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
}

function h50Panel(host,d,s){

    const scope=h50Scope(s);

    const key=JSON.stringify(scope);

    const box=E('details',null,'h50-synthesis');

    box.append(

        E('summary','Ιστορική σύνθεση'),

        E('p',

            'Δομημένος ιστορικός φάκελος · '+

            d.node.label
        ),

        E('small',

            'Οι καταχωρίσεις παρουσιάζονται με τις '+

            'πηγές τους. Δεν μετατρέπονται αυτόματα '+

            'σε επαληθευμένα ιστορικά γεγονότα.')
    );

    host.append(box);

    const message=E('p',null,'h50-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h50-output');

    let serial=0;

    function show(result,comparison){

        output.replaceChildren();

        box.dataset.fingerprint=result.fingerprint;

        box.dataset.claimTotal=String(
            result.claim_total
        );

        box.dataset.ready='true';

        output.append(

            E('h4','Δομημένη ιστορική σύνθεση'),

            E('p',

                result.claim_total+

                ' καταχωρίσεις · '+

                result.sections.length+

                ' θεματικές ενότητες'
            ),

            E('small',

                'Χρονικό εύρος: '+

                (scope.year||'Όλο')+

                ' · '+

                (cats[scope.category]||'Όλες οι θεματικές')
            )
        );

        if(comparison){

            const change=E('p',

                'Επανέλεγχος: '+

                comparison.unchanged+

                ' αμετάβλητες, '+

                comparison.changed+

                ' νέες ή τροποποιημένες και '+

                comparison.removed+

                ' αφαιρεθείσες ενότητες.',

                'h50-impact'
            );

            change.dataset.changed=String(
                comparison.changed
            );

            change.dataset.unchanged=String(
                comparison.unchanged
            );

            change.dataset.removed=String(
                comparison.removed
            );

            output.append(change);
        }

        for(const section of result.sections){

            const part=E(

                'details',

                null,

                'h50-section'
            );

            part.dataset.category=section.category;

            part.dataset.fingerprint=
                section.fingerprint;

            const c=section.counts;

            part.append(

                E('summary',

                    (cats[section.category]||

                    section.category)+

                    ' · '+c.total
                ),

                E('p',

                    'Μη αξιολογημένες: '+

                    c.unreviewed+

                    ' · Αρνητικές: '+c.negative+

                    ' · Χωρίς locator: '+

                    c.missing_locator
                ),

                E('p',

                    'Με ευρετηριασμένη σελίδα: '+

                    c.indexed_page
                )
            );

            for(const r of section.records){

                const article=E(

                    'article',

                    null,

                    'h50-record'
                );

                article.dataset.claimId=r.id;

                article.append(

                    E('strong',claimText(r)),

                    E('p',r.predicate),

                    E('small',describe(r)),

                    E('p',r.summary||r.literal||''),

                    E('small',

                        r.locator||

                        'Άγνωστος εντοπιστής'
                    )
                );

                if(r.polarity===-1){

                    article.append(E(

                        'strong',

                        'Αρνητικός ισχυρισμός'
                    ));
                }

                const b=B(

                    'Επιθεώρηση ακριβούς ισχυρισμού',

                    async()=>{

                        if(

                            JSON.stringify(
                                h50Scope(S.get())
                            )!==key

                        )throw Error(
                            'Το ερευνητικό εύρος άλλαξε.'
                        );

                        const check=await req({

                            mode:'ux02_context',

                            id:scope.id,

                            year:scope.year,

                            category:scope.category,

                            offset:r.offset
                        });

                        if(

                            !dialog.open

                            ||!box.isConnected

                            ||JSON.stringify(
                                h50Scope(S.get())
                            )!==key

                        )return;

                        if(!check.rows.some(
                            x=>x.id===r.id
                        ))throw Error(
                            'Η εγγραφή έχει μετακινηθεί.'
                        );

                        S.restoreClaim({

                            page:'entity',

                            entity:scope.id,

                            year:scope.year,

                            facet:scope.category,

                            offset:r.offset

                        },r.id);

                        return render();
                    },

                    'h50-claim'
                );

                b.dataset.claimId=r.id;

                article.append(b);

                if(r.url)
                    article.append(urlLink(r.url));

                for(const p of r.pages||[])
                    article.append(pageButton(p));

                part.append(article);
            }

            output.append(part);
        }

        const gaps=E(
            'section',null,'h50-gaps'
        );

        gaps.append(E('h4','Όρια τεκμηρίωσης'));

        if(!result.claim_total){

            gaps.append(E(

                'p',

                'Δεν βρέθηκαν καταχωρίσεις. '+

                'Δεν τεκμηριώνεται ιστορική απουσία.'
            ));
        }

        for(const text of [

            'Η ιστορική ακρίβεια δεν έχει πιστοποιηθεί.',

            'Οι πολλαπλές αναφορές δεν θεωρούνται ανεξάρτητες αποδείξεις.',

            'Η σύνθεση δεν αποτελεί αιτιώδη ιστορική ερμηνεία.',

            'Οι πολλαπλές ανακτήσεις δεν αποτελούν ενιαία συναλλαγή βάσης.',

            'Δεν έχει γίνει ακόμη αυτόματη ανίχνευση αντιφάσεων.'

        ])gaps.append(E('p',text));

        output.append(

            gaps,

            E('small',

                'SHA-256: '+result.fingerprint
            ),

            B(

                'Εξαγωγή ιστορικού φακέλου',

                ()=>h50Download(result),

                'h50-export'
            )
        );

        message.textContent=
            'Η σύνθεση ολοκληρώθηκε.';
    }

    async function run(){

        const token=++serial;

        const live=()=>

            dialog.open

            &&box.isConnected

            &&serial===token

            &&JSON.stringify(
                h50Scope(S.get())
            )===key;

        const previous=h50Cache.get(key);

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        message.textContent=
            'Σύνθεση ιστορικών καταχωρίσεων…';

        try{

            const p={

                mode:'ux04_context',

                id:scope.id,

                year:scope.year,

                category:scope.category,

                offset:0
            };

            const initial=await req(p);

            if(!live())return;

            if(initial.total>500){

                throw Error(

                    'Το εύρος περιέχει '+

                    initial.total+

                    ' καταχωρίσεις. '+

                    'Επίλεξε έτος ή θεματική '+

                    'για πλήρη σύνθεση έως 500 εγγραφών.'
                );
            }

            const rows=[];

            for(

                let offset=0;

                offset<initial.total;

                offset+=25

            ){

                const page=await req({

                    ...p,

                    mode:'ux02_context',

                    offset
                });

                if(!live())return;

                if(

                    page.total!==initial.total

                    ||page.node.id!==scope.id

                )throw Error(
                    'Το εύρος μεταβλήθηκε.'
                );

                rows.push(...page.rows);

                message.textContent=

                    rows.length+

                    ' / '+initial.total+

                    ' καταχωρίσεις';
            }

            const final=await req(p);

            if(!live())return;

            if(

                final.desk.fingerprint!==

                initial.desk.fingerprint

            )throw Error(

                'Η πηγή της σύνθεσης άλλαξε. '+

                'Επανεκτέλεσε την έρευνα.'
            );

            const result=await h50Build(

                scope,

                initial.desk,

                rows
            );

            if(!live())return;

            let comparison=null;

            if(previous){

                const old=new Map(

                    previous.sections.map(

                        x=>[
                            x.category,
                            x.fingerprint
                        ]
                    )
                );

                comparison={

                    unchanged:0,

                    changed:0,

                    removed:0
                };

                for(const part of result.sections){

                    if(

                        old.get(part.category)===

                        part.fingerprint

                    )comparison.unchanged++;

                    else comparison.changed++;

                    old.delete(part.category);
                }

                comparison.removed=old.size;
            }

            if(!h50Cache.has(key)&&h50Cache.size>=6){

                h50Cache.delete(

                    h50Cache.keys().next().value
                );
            }

            h50Cache.set(key,result);

            show(result,comparison);

        }catch(e){

            if(live()){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        B(

            'Δημιουργία / επανέλεγχος σύνθεσης',

            run,

            'h50-run'
        ),

        message,

        output
    );

    if(h50Cache.has(key)){

        show(h50Cache.get(key),null);
    }
}

'''

CSS=r'''

/* ATLAS 5.0A */

.h50-synthesis{
    padding:16px;
    margin:20px 0;
    border:1px solid #d6ded5;
    border-left:4px solid #185a4c;
    background:#fffefa;
    border-radius:7px;
    overflow-wrap:anywhere;
}

.h50-synthesis>summary{
    font:24px Georgia,serif;
    color:#185a4c;
    cursor:pointer;
    padding:8px 0;
}

.h50-section{
    padding:12px;
    margin:10px 0;
    border:1px solid #d6ded5;
    border-radius:5px;
}

.h50-section>summary{
    font:19px Georgia,serif;
    cursor:pointer;
}

.h50-record{
    padding:14px 0;
    border-bottom:1px solid #d6ded5;
}

.h50-record:last-child{
    border-bottom:none;
}

.h50-record button{
    margin:5px 0;
    max-width:100%;
}

.h50-gaps{
    padding:14px;
    margin:12px 0;
    border-left:3px solid #ab763b;
    background:#f4f4ee;
}

.h50-impact{
    background:#edf5f2;
    padding:10px;
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlasux06b_standalone.py'

    baseline=json.loads(

        (ROOT/'qa'/'atlasux06b_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    assert baseline['version']=='TB150-UX06B'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(

        'atlasux06b_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q06a,q05,chain,b06a=old.load_qa()

    print('PERMANENT UX-06B QA: VERIFIED')

    return old,q06a,q05,chain,baseline


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        JS+'\n'+anchor,

        1
    )

    anchor='ux06bAnalysis(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+'\n    h50Panel(box,d,s);',

        1
    )

    return source[:a]+section+source[b:]


def prepare_browser(old,q06a,q05,chain):

    q=chain[4]

    old.prepare_browser(q06a,q05,chain)

    previous=q.qa_namespace['run_browser']

    def run50(c):

        previous(c)

        print('=== ATLAS 5.0A BROWSER QA ===')

        c.ev(

            "(async()=>{await AGUX.open({id:"+

            json.dumps(NIBID)+

            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().entity==="+

            json.dumps(NIBID),

            'REAL SYNTHESIS ENTITY'
        )

        q.click(

            c,'.ux01-modes [data-mode=desk]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h50-synthesis')",

            'REAL SYNTHESIS WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        params=dict(

            mode='ux04_context',

            id=NIBID,

            year=state['year'],

            category=state['facet'],

            offset='0'
        )

        expected=q.get(params)['desk']

        assert expected['claim_total']>0

        c.ev(

            "document.querySelector("

            "'.h50-synthesis').open=true;true"
        )

        q.click(c,'.h50-run')

        q.wait(

            c,

            "document.querySelector('.h50-synthesis')"

            "?.dataset.ready==='true'",

            'REAL HISTORICAL SYNTHESIS',

            timeout=90
        )

        ids=c.ev(

            "Array.from(document.querySelectorAll("

            "'.h50-record')).map(x=>x.dataset.claimId).sort()"
        )

        expected_ids=sorted(

            r['id']

            for group in expected['bins']

            for r in group['claims']
        )

        assert ids==expected_ids

        assert len(set(ids))==len(ids)

        assert c.ev('AGUX.state()')==state

        print('EXACT COMPLETE SCOPED CLAIM SET: PASS')

        print('NO DUPLICATE SYNTHESIS CLAIMS: PASS')

        fingerprint=c.ev(

            "document.querySelector('.h50-synthesis')"

            ".dataset.fingerprint"
        )

        assert len(fingerprint)==64

        q.click(c,'.h50-run')

        q.wait(

            c,

            "!!document.querySelector('.h50-impact')"

            "&&document.querySelector('.h50-synthesis')"

            "?.dataset.ready==='true'",

            'FROZEN SYNTHESIS REPRODUCTION',

            timeout=90
        )

        assert c.ev(

            "document.querySelector('.h50-synthesis')"

            ".dataset.fingerprint"

        )==fingerprint

        assert c.ev(

            "document.querySelector('.h50-impact')"

            ".dataset.changed"

        )=='0'

        assert c.ev(

            "document.querySelector('.h50-impact')"

            ".dataset.removed"

        )=='0'

        print('REPRODUCIBLE SYNTHESIS: PASS')

        print('UNCHANGED SECTION FINGERPRINTS: PASS')

        for mode in ('profile','canvas','desk'):

            q.click(

                c,

                '.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="

                +json.dumps(mode),

                'SYNTHESIS CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(

                state,mode=mode
            )

        assert c.ev(

            "document.querySelector('.h50-synthesis')"

            ".dataset.fingerprint"

        )==fingerprint

        print('CROSS-MODE SYNTHESIS RETENTION: PASS')

        claim=c.ev("""

            (()=>{

                const box=document.querySelector(
                    '.h50-synthesis'
                );

                box.open=true;

                box.querySelector(
                    '.h50-section'
                ).open=true;

                return box.querySelector(
                    '.h50-claim'
                ).dataset.claimId;

            })()

        """)

        q.click(c,'.h50-claim')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().selected==="

            +json.dumps(claim),

            'SYNTHESIS TO EXACT CLAIM'
        )

        assert claim in c.ev(

            "document.querySelector('.ux01-inspector')"

            ".innerText"
        )

        print('SYNTHESIS TO ORIGINAL EVIDENCE: PASS')

        q.click(c,'.ux01-close')

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print(

            'REAL SYNTHESIS CLAIMS:',len(ids)
        )

        print(

            'REAL SYNTHESIS FINGERPRINT:',fingerprint
        )

        print('ATLAS 5.0A BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run50


def verify_only():

    old,q06a,q05,chain,baseline=load_qa()

    q43,q=chain[3:5]

    manifest=json.loads(

        (ROOT/'qa'/'atlas50a_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,q06a,q05,chain)

    q.browser_qa()

    print('STANDALONE 5.0A QA: PASS')


def main():

    print('=== ATLAS 5.0A KNOWLEDGE SYNTHESIS ===')

    old,q06a,q05,chain,baseline=load_qa()

    q43,q=chain[3:5]

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    q05.protected(q43,baseline)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    tests=q05.regression_tests(

        chain[2],chain[5],chain[6]
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    print('CERTIFIED UX-06B BASELINE: PASS')

    new={

        'web/app.js':patch_js(

            originals['web/app.js']
            .decode('utf-8-sig')

        ).encode('utf-8'),

        'web/style.css':(

            originals['web/style.css']
            .decode('utf-8-sig')+CSS

        ).encode('utf-8')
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

    print('VERIFIED BACKUP:',backup)

    candidate=backup/'candidate50a.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(

        [node,'--check',str(candidate)],

        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    core=JS[:JS.index('const h50Cache')]

    test=r"""

const crypto=require('node:crypto').webcrypto;
const assert=require('node:assert/strict');

(async()=>{

    const r={

        id:'a',

        category:'finance',

        predicate:'x',

        date:'1974',

        decision:'unreviewed',

        polarity:-1,

        pages:[],

        locator:''
    };

    const z={

        bins:[{

            category:'finance',

            claims:[{

                id:'a',

                predicate:'x',

                date:'1974',

                decision:'unreviewed',

                offset:0
            }]
        }],

        claim_total:1,

        fingerprint:'demo'
    };

    const a=await h50Build({id:'s'},z,[r]);

    assert.equal(a.sections[0].counts.negative,1);

    assert.equal(a.sections[0].counts.missing_locator,1);

    assert.deepEqual(

        a,await h50Build({id:'s'},z,[r])
    );

    assert.notEqual(

        a.fingerprint,

        (await h50Build(

            {id:'s'},z,[{...r,literal:'changed'}]

        )).fingerprint
    );

    await assert.rejects(

        h50Build({id:'s'},z,[])
    );

    await assert.rejects(

        h50Build({id:'s'},z,[r,r])
    );

    await assert.rejects(

        h50Build({id:'s'},z,[{...r,category:'roles'}])
    );

    console.log('SYNTHESIS CORE: 7/7 PASS');

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

"""

    test_path=backup/'test50a.js'

    test_path.write_text(core+'\n'+test,encoding='utf-8')

    subprocess.run(

        [node,str(test_path)],check=True
    )

    permanent=ROOT/'qa'/'atlas50a_standalone.py'

    manifest_path=ROOT/'qa'/'atlas50a_manifest.json'

    assert not permanent.exists()

    assert not manifest_path.exists()

    written=[]

    qa_written=[]

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        q05.protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        for name,blob in new.items():

            q.atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print('WRITE PASS:',name,len(blob),sha(blob))

        for name,route in routes.items():

            assert q.fetch(route)==new.get(

                name,originals[name]
            )

        assert q.server_identity()==server

        print('STATIC LIVE UPDATE: PASS')

        regression()

        prepare_browser(old,q06a,q05,chain)

        q.browser_qa()

        regression()

        q05.protected(q43,baseline)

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

            version='5.0A',

            previous_version='TB150-UX06B',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            structured_synthesis=True,

            exact_claim_references=True,

            negative_claim_preservation=True,

            section_fingerprints=True,

            repeated_scope_comparison=True,

            max_scope_claims=500,

            transactional_cross_request_snapshot=False,

            full_dependency_graph=False,

            selective_recomputation=False,

            persistent_synthesis_versions=False,

            automated_hypothesis_generation=False,

            independent_counterevidence_review=False,

            historical_verification=False,

            automatic_claim_creation=False,

            full_wcag_audit=False,

            human_ux_validation=False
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

        print('PERMANENT 5.0A QA:',permanent)

        print('KNOWLEDGE SYNTHESIS MANIFEST: PASS')

    except BaseException:

        q05.protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(

                'Concurrent modification'
            )

        for name in reversed(written):

            q.atomic_write(

                ROOT/name,originals[name]
            )

        for path in qa_written:

            path.unlink()

        for name,route in routes.items():

            assert q.fetch(route)==originals[name]

        print('CERTIFIED UX-06B RESTORED: PASS')

        raise

    print('ATLAS 5.0A: CERTIFIED')

    print('STRUCTURED HISTORICAL SYNTHESIS: ENABLED')
    print('EXACT CLAIM PROVENANCE: ENABLED')
    print('NEGATIVE CLAIM PRESERVATION: ENABLED')
    print('SECTION SHA256 FINGERPRINTS: ENABLED')
    print('SCOPE RECHECK: ENABLED')
    print('SECTION CHANGE DETECTION: ENABLED')
    print('REPRODUCIBLE JSON EXPORT: ENABLED')
    print('SHARED EVIDENCE INSPECTOR: ENABLED')
    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')
    print('AUTOMATIC CLAIM CREATION: DISABLED')
    print('PROTECTED DATABASE WRITES: 0')
    print('BACKEND CHANGES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()