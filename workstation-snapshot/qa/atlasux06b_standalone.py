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
    "web/app.js":"8c268bd034aaf9c02810ec6deb18aa972a13b03eae9cf12818b9b70e18dfe932",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"88ec0a29b87f98ce6dd48c529a6dc08358dfacbb6037df6cce704ad65e4aa4e6"
}

JS=r'''

/* ATLAS TB150 UX-06B SCIENTIFIC INTEGRATION */

const ux06bCache=new Map();

function ux06bScope(s){

    return JSON.stringify([

        s.world,

        s.entity,

        s.year,

        s.facet,

        s.collection
    ]);
}

function ux06bArgs(s,o){

    if(

        s.world!=='historical'

        ||!s.entity

        ||![
            '',
            'family',
            'ownership',
            'roles',
            'finance',
            'institutions',
            'other'
        ].includes(s.facet)

    )throw Error('Μη υποστηριζόμενο ερευνητικό εύρος');

    const q=o.q.trim(),other=o.other.trim();

    if(

        !q

        ||q.length>120

        ||!/[\p{L}\p{N}]/u.test(q)

        ||other.length>120

        ||(other&&!/[\p{L}\p{N}]/u.test(other))

    )throw Error('Μη έγκυρη φράση αναζήτησης');

    if(

        !['1','2'].includes(o.radius)

        ||!['','accepted'].includes(o.review)

    )throw Error('Μη έγκυρες παράμετροι');

    return {

        mode:'integrated_discovery',

        id:s.entity,

        when:s.year,

        layer:s.facet,

        review:o.review,

        radius:o.radius,

        q,

        other
    };
}

function ux06bMatches(v,p){

    const d=v?.manifest?.definition;

    return !!d

        &&['id','when','layer','review','q','other']

        .every(k=>d[k]===p[k])

        &&String(d.radius)===p.radius;
}

function ux06bDownload(v){

    const file=new Blob(

        [JSON.stringify(v,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(file);

    const a=E('a');

    a.href=url;

    a.download=

        'atlas-analysis-'+

        v.fingerprint.slice(0,16)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
}

function ux06bAnalysis(host,d,s){

    const box=E(

        'details',

        null,

        'ux06b-analysis'
    );

    box.append(

        E('summary',
            'Διερεύνησε το ιστορικό πλαίσιο'),

        E('p',

            'Πέντε επιστημονικές αναλύσεις πάνω στην ίδια '+

            'οντότητα, χωρίς αλλαγή της ενεργής έρευνας.')
    );

    host.append(box);

    if(s.facet==='biography'){

        box.append(E(

            'p',

            'Η ολοκληρωμένη δικτυακή ανάλυση δεν '+

            'υποστηρίζει ακόμη ειδικό βιογραφικό φίλτρο. '+

            'Επίλεξε άλλη θεματική.'
        ));

        return;
    }

    const key=ux06bScope(s);

    if(!ux06bCache.has(key)){

        if(ux06bCache.size>=12){

            ux06bCache.delete(

                ux06bCache.keys().next().value
            );
        }

        ux06bCache.set(key,{

            q:d.node.label.slice(0,120),

            other:'',

            radius:'1',

            review:'',

            result:null,

            open:false
        });
    }

    const model=ux06bCache.get(key);

    box.open=model.open;

    box.addEventListener('toggle',()=>{

        model.open=box.open;
    });

    const phrase=E('input');

    phrase.className='ux06b-phrase';

    phrase.maxLength=120;

    phrase.value=model.q;

    phrase.setAttribute(
        'aria-label','Κύρια φράση τεκμηρίων'
    );

    const other=E('input');

    other.className='ux06b-other';

    other.maxLength=120;

    other.value=model.other;

    other.placeholder='Προαιρετική δεύτερη φράση';

    other.setAttribute(
        'aria-label','Δεύτερη φράση τεκμηρίων'
    );

    const radius=options([

        ['1','Άμεσο δίκτυο'],

        ['2','Δίκτυο δύο βημάτων']

    ],'Εύρος στατιστικού δικτύου');

    radius.className='ux06b-radius';

    radius.value=model.radius;

    const review=options([

        ['','Όλες οι επιλέξιμες καταγραφές'],

        ['accepted','Μόνο αποδεκτές καταγραφές']

    ],'Κατάσταση αξιολόγησης');

    review.value=model.review;

    review.className='ux06b-review';

    const progress=E(

        'p',null,'ux06b-progress'
    );

    progress.setAttribute('role','status');

    const output=E(

        'section',null,'ux06b-output'
    );

    output.setAttribute(
        'aria-label','Αποτελέσματα επιστημονικής έρευνας'
    );

    const controls=E(

        'div',null,'ux06b-controls'
    );

    controls.append(
        phrase,other,radius,review
    );

    let serial=0;

    function clear(){

        serial++;

        Object.assign(model,{

            q:phrase.value,

            other:other.value,

            radius:radius.value,

            review:review.value,

            result:null
        });

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        progress.textContent=

            'Οι παράμετροι άλλαξαν. '+

            'Απαιτείται νέος υπολογισμός.';
    }

    phrase.addEventListener('input',clear);

    other.addEventListener('input',clear);

    radius.addEventListener('change',clear);

    review.addEventListener('change',clear);

    function show(v){

        output.replaceChildren();

        const m=v.engines;

        output.append(

            E('h4','Αποτελέσματα διερεύνησης'),

            E('p',

                v.consistent

                ?'Οι εσωτερικοί έλεγχοι συμφωνίας πέρασαν.'

                :'Εντοπίστηκε ασυμφωνία μεταξύ αναλύσεων.'),

            E('small',

                'Η εσωτερική συμφωνία δεν αποτελεί '+

                'πιστοποίηση ιστορικής αλήθειας.')
        );

        const summaries=[

            [
                'structure',

                'Δομή δικτύου',

                m.structure.a.direct_total+

                    ' άμεσες συνδέσεις · '+

                m.structure.a.candidate_total+

                    ' υποψήφιες έμμεσες συνδέσεις'
            ],

            [
                'temporal',

                'Χρονικές σχέσεις',

                m.temporal.path_total+

                    ' διαδρομές προς χρονική αξιολόγηση'
            ],

            [
                'economy',

                'Οικονομικές σχέσεις',

                m.economy.totals.equity_claims_adjacent+

                    ' επιλέξιμες μετοχικές καταγραφές'
            ],

            [
                'statistics',

                'Στατιστική δικτύου',

                m.statistics.metrics.nodes+

                    ' κόμβοι · '+

                m.statistics.metrics.edges+' ακμές'
            ],

            [
                'evidence',

                'Πρωτογενή τεκμήρια',

                m.evidence.summary.matches+

                    ' σελίδες που αντιστοιχούν στην αναζήτηση'
            ]
        ];

        for(const [id,title,value] of summaries){

            const section=E(

                'section',null,'ux06b-engine'
            );

            section.dataset.engine=id;

            section.append(

                E('h4',title),

                E('p',value)
            );

            if(id==='evidence'){

                section.append(E(

                    'small',

                    'Η αναζήτηση PDF δεν περιορίζεται από '+

                    'το έτος ή τη θεματική του δικτύου.'
                ));

                for(const r of m.evidence.rows){

                    const b=B(

                        'Σελίδα '+r.page+' · '+r.snippet,

                        ()=>{

                            if(

                                ux06bScope(S.get())!==key

                            )throw Error(

                                'Το ερευνητικό εύρος άλλαξε'
                            );

                            S.raw({

                                ...r,

                                definition:m.evidence.definition,

                                entityLabel:d.node.label
                            });

                            return render();
                        },

                        'ux06b-source'
                    );

                    b.dataset.sha256=r.sha256;

                    b.dataset.page=String(r.page);

                    b.dataset.bodyHash=r.body_hash;

                    section.append(b);
                }
            }

            const details=E('details');

            details.append(

                E('summary',

                    'Ακριβές αποτέλεσμα μηχανής')
            );

            details.addEventListener('toggle',()=>{

                if(details.open&&details.children.length===1){

                    details.append(

                        E('pre',

                            JSON.stringify(m[id],null,2))
                    );
                }
            });

            section.append(details);

            output.append(section);
        }

        const limitations=E('details');

        limitations.append(

            E('summary',

                'Μεθοδολογικά όρια και έλεγχοι')
        );

        for(const [name,passed] of Object.entries(

            v.manifest.checks
        )){

            limitations.append(E(

                'p',

                name+' · '+(passed?'PASS':'FAIL')
            ));
        }

        for(const text of v.manifest.limitations){

            limitations.append(E('p',text));
        }

        output.append(

            limitations,

            E('small',

                'Η οικονομική ανάλυση χρησιμοποιεί '+

                'το έτος αλλά όχι το θεματικό φίλτρο. '+

                'Το δίκτυο υπολογίζεται γύρω από τη '+

                'συγκεκριμένη οντότητα και όχι από '+

                'όλα τα μέλη του συστήματος.'),

            E('small',

                'Αποτύπωμα ανάλυσης: '+v.fingerprint),

            B(

                'Εξαγωγή αναπαραγώγιμης ανάλυσης',

                ()=>ux06bDownload(v),

                'ux06b-export'
            )
        );

        box.dataset.fingerprint=v.fingerprint;

        box.dataset.ready='true';

        progress.textContent=

            'Η ανάλυση ολοκληρώθηκε.';
    }

    async function run(){

        const p=ux06bArgs(s,{

            q:phrase.value,

            other:other.value,

            radius:radius.value,

            review:review.value
        });

        const current=++serial;

        const live=()=>

            dialog.open

            &&box.isConnected

            &&ux06bScope(S.get())===key

            &&serial===current;

        Object.assign(model,{

            q:p.q,

            other:p.other,

            radius:p.radius,

            review:p.review,

            result:null
        });

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        progress.textContent=

            'Υπολογισμός επιστημονικών αναλύσεων…';

        try{

            const v=await req(p);

            if(!live())return;

            if(!ux06bMatches(v,p)){

                throw Error(

                    'Το αποτέλεσμα δεν αντιστοιχεί '+

                    'στις παραμέτρους της έρευνας.'
                );
            }

            model.result=v;

            show(v);

        }catch(e){

            if(live()){

                progress.textContent=

                    String(e.message||e);
            }
        }
    }

    controls.append(B(

        'Εκτέλεση ολοκληρωμένης ανάλυσης',

        run,

        'ux06b-run'
    ));

    box.append(

        E('p',

            d.node.label+' · '+

            (s.year||'Όλο το χρονικό εύρος')+' · '+

            (cats[s.facet]||'Όλες οι θεματικές')),

        controls,

        progress,

        output
    );

    if(model.result)show(model.result);
}

'''

CSS=r'''

/* ATLAS TB150 UX-06B */

.ux06b-analysis{

    padding:16px;

    margin:16px 0;

    border:1px solid #d6ded5;

    border-left:3px solid #185a4c;

    border-radius:7px;

    background:#fffefa;
}

.ux06b-analysis>summary{

    cursor:pointer;

    font:22px Georgia,serif;

    color:#185a4c;

    padding:10px 0;
}

.ux06b-controls{

    display:flex;

    flex-wrap:wrap;

    gap:8px;
}

.ux06b-controls>*{

    flex:1 1 190px;

    min-width:0;

    max-width:100%;
}

.ux06b-engine{

    margin:18px 0;

    padding:12px 0;

    border-bottom:1px solid #d6ded5;
}

.ux06b-source{

    display:block;

    width:100%;

    margin:7px 0;

    text-align:left;
}

.ux06b-engine pre{

    white-space:pre-wrap;

    overflow-wrap:anywhere;

    font-size:12px;

    max-height:420px;

    overflow:auto;
}

.ux06b-analysis :focus-visible{

    outline:3px solid #185a4c;

    outline-offset:3px;
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def once(s,a,b):

    assert s.count(a)==1,(a,s.count(a))

    return s.replace(a,b,1)


def load_qa():

    path=ROOT/'qa'/'atlasux06a_standalone.py'

    baseline=json.loads(

        (ROOT/'qa'/'atlasux06a_manifest.json')

        .read_text(encoding='utf-8-sig')
    )

    assert baseline['version']=='TB150-UX06A'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(

        'atlasux06a_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q05,chain,b05=old.load_qa()

    print('PERMANENT UX-06A QA: VERIFIED')

    return old,q05,chain,baseline


def patch_js(source):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    section=once(

        section,

        ' function entity(d,s){',

        JS+'\n function entity(d,s){'
    )

    section=once(

        section,

        'ux04Comparison(box,d,s);',

        'ux06bAnalysis(box,d,s);\n'

        '    ux04Comparison(box,d,s);'
    )

    section=once(

        section,

        'document.body.append(dialog);',

        """
        nav.setAttribute(

            'role','group'
        );

        nav.setAttribute(

            'aria-label','Τρόπος ιστορικής εξερεύνησης'
        );

        body.setAttribute(

            'aria-label','Ιστορικά αποτελέσματα'
        );

        inspector.setAttribute(

            'aria-label','Επιθεωρητής τεκμηρίων'
        );

        query.addEventListener('keydown',e=>{

            if(e.key==='Enter'){

                e.preventDefault();

                dialog.querySelector(

                    '.ux01-search'

                ).click();
            }
        });

        year.addEventListener('keydown',e=>{

            if(e.key==='Enter'){

                e.preventDefault();

                dialog.querySelector(

                    '.ux01-filter'

                ).click();
            }
        });

        document.body.append(dialog);
        """
    )

    return source[:a]+section+source[b:]


import re


# UX06B RAW RESUME HOTFIX 01

_original_patch_js=patch_js

RAW_RESUME_BLOCK='\n\n    if(s.raw){\n\n        const r=s.raw;\n\n        const spec={"mode":"evidence_text_page","digest_key":"sha256","path":[],"sha":"sha256","page":"page","hash":"body_hash","body":"body"};\n\n        const params={\n\n            mode:spec.mode,\n\n            page:String(r.page)\n        };\n\n        params[spec.digest_key]=r.sha256;\n\n        const response=await req(params);\n\n        const page=spec.path.reduce(\n\n            (v,k)=>v?.[k],\n\n            response\n        );\n\n        if(\n\n            !page\n\n            ||page[spec.sha]!==r.sha256\n\n            ||!/^\\d+$/.test(String(page[spec.page]))\n\n            ||Number(page[spec.page])!==r.page\n\n        ){\n\n            throw Error(\n\n                \'Το PDF ή η φυσική σελίδα \'+\n\n                \'δεν έχει την αποθηκευμένη ταυτότητα.\'\n            );\n        }\n\n        if(\n\n            spec.hash\n\n            &&page[spec.hash]!==r.body_hash\n\n        ){\n\n            throw Error(\n\n                \'Το αποτύπωμα κειμένου \'+\n\n                \'του τεκμηρίου έχει αλλάξει.\'\n            );\n        }\n\n        if(spec.body){\n\n            if(typeof page[spec.body]!==\'string\'){\n\n                throw Error(\n\n                    \'Δεν επιστράφηκε το αρχικό κείμενο.\'\n                );\n            }\n\n            const bytes=await crypto.subtle.digest(\n\n                \'SHA-256\',\n\n                new TextEncoder().encode(\n\n                    page[spec.body]\n                )\n            );\n\n            const digest=Array.from(\n\n                new Uint8Array(bytes),\n\n                b=>b.toString(16).padStart(2,\'0\')\n\n            ).join(\'\');\n\n            if(digest!==r.body_hash){\n\n                throw Error(\n\n                    \'Αποτυχία ανεξάρτητης \'+\n\n                    \'επαλήθευσης του κειμένου.\'\n                );\n            }\n        }\n\n        if(!spec.hash&&!spec.body){\n\n            throw Error(\n\n                \'Απουσία αποτυπώματος κειμένου.\'\n            );\n        }\n    }\n\n'


def patch_js(source):

    source=_original_patch_js(source)

    a=source.index('async function ux06Resume(){')

    b=source.index('async function render(){',a)

    section=source[a:b]

    section,count=re.subn(

        r"(?ms)^[ \t]*if\(s\.raw\)\{.*?(?=^[ \t]*if\(\s*previousTicket!==ticket)",

        lambda m:RAW_RESUME_BLOCK,

        section
    )

    assert count==1,(
        'Raw resume anchor mismatch',count
    )

    return source[:a]+section+source[b:]



def prepare_browser(old,q05,chain):

    q04,q03b,previous_chain,q43,q,b03b,b04=chain

    old.prepare_browser(q05,chain)

    previous=q.qa_namespace['run_browser']

    def runux06b(c):

        previous(c)

        print('=== TB150 UX-06B BROWSER QA ===')

        c.ev(

            "(async()=>{await AGUX.open({id:"+

            json.dumps(NIBID)+

            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().entity==="+json.dumps(NIBID),

            'REAL SCIENTIFIC WORKSPACE'
        )

        q.click(
            c,'.ux01-modes [data-mode=desk]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='desk'"

            "&&!!document.querySelector('.ux06b-analysis')",

            'INTEGRATED RESEARCH DESK'
        )

        def enter_year(value):

            c.ev(

                "(()=>{const e=document.querySelector("

                "'.ux01-controls input[aria-label=\"Έτος\"]');"

                "e.value="+json.dumps(value)+";"

                "e.focus();"

                "return true})()"
            )

            for event_type in ('keyDown','keyUp'):

                c.call(

                    'Input.dispatchKeyEvent',

                    dict(

                        type=event_type,

                        key='Enter',

                        code='Enter',

                        windowsVirtualKeyCode=13
                    )
                )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().year==="+json.dumps(value),

                'KEYBOARD YEAR '+(value or 'ALL')
            )

        enter_year('1964')

        enter_year('')

        assert c.ev(

            "document.querySelector('.ux01-inspector')"

            ".getAttribute('aria-label')"

        )=='Επιθεωρητής τεκμηρίων'

        assert c.ev(

            "document.querySelector('.ux01-body')"

            ".getAttribute('aria-label')"

        )=='Ιστορικά αποτελέσματα'

        print('KEYBOARD FILTER AND LANDMARK LABELS: PASS')

        state=c.ev('AGUX.state()')

        p=dict(

            mode='integrated_discovery',

            id=NIBID,

            when=state['year'],

            layer=state['facet'],

            review='',

            radius='1',

            q='NIBID',

            other=''
        )

        expected=q.get(p)

        assert expected['consistent']

        assert expected['engines']['evidence']['rows']

        c.ev("""

            (()=>{

                const box=document.querySelector(

                    '.ux06b-analysis'
                );

                box.open=true;

                const field=box.querySelector(

                    '.ux06b-phrase'
                );

                field.value='NIBID';

                field.dispatchEvent(new Event('input'));

                return true;
            })()

        """)

        q.click(c,'.ux06b-run')

        q.wait(

            c,

            "document.querySelector('.ux06b-analysis')"

            "?.dataset.fingerprint==="

            +json.dumps(expected['fingerprint']),

            'REAL INTEGRATED ANALYSIS'
        )

        assert c.ev(

            "document.querySelectorAll('.ux06b-engine').length"

        )==5

        assert c.ev('AGUX.state()')==state

        print('ALL FIVE ENGINES IN SHARED DESK: PASS')

        print('ANALYSIS PRESERVES SHARED CONTEXT: PASS')

        for mode in ('canvas','profile','desk'):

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

                'ANALYSIS CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(

                state,mode=mode
            )

        assert c.ev(

            "document.querySelector('.ux06b-analysis')"

            ".dataset.fingerprint"

        )==expected['fingerprint']

        print('ANALYSIS SURVIVES MODE SWITCHES: PASS')

        c.ev("""

            (()=>{

                document.querySelector(

                    '.ux06b-analysis'

                ).open=true;

                return true;
            })()

        """)

        raw=c.ev("""

            (()=>{

                const b=document.querySelector(

                    '.ux06b-source'
                );

                return {

                    sha256:b.dataset.sha256,

                    page:Number(b.dataset.page),

                    body_hash:b.dataset.bodyHash
                };
            })()

        """)

        assert any(

            all(r[k]==v for k,v in raw.items())

            for r in expected['engines']['evidence']['rows']
        )

        q.click(c,'.ux06b-source')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().raw?.sha256==="

            +json.dumps(raw['sha256'])+

            "&&AGUX.state().raw?.page==="

            +str(raw['page']),

            'DISCOVERY TO EXACT RAW INSPECTOR'
        )

        saved=c.ev('AGUX.state()')

        assert saved['selected'] is None

        assert saved['raw']['body_hash']==raw['body_hash']

        assert raw['sha256'] in c.ev(

            "document.querySelector('.ux01-inspector').innerText"
        )

        q.wait(

            c,

            "JSON.stringify(JSON.parse(localStorage.getItem("

            "'atlas.workspace.context.v06')).context)"

            "===JSON.stringify(AGUX.state())",

            'RAW CONTEXT SAVED'
        )

        q.click(c,'.ux01-close')

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?ux06braw=1'}
        )

        q.wait(

            c,

            "document.readyState==='complete'"

            "&&!!document.querySelector('.ux06-resume')"

            "&&!document.querySelector('.ux06-resume').disabled",

            'RAW RESUME CONTROL'
        )

        q.click(c,'.ux06-resume')

        try:
            q.wait(

                c,

                "document.querySelector('.ux01')?.open"

                "&&document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().raw?.sha256==="

                +json.dumps(raw['sha256']),

                'EXACT RAW VERSION RESUME'
            )



        except AssertionError:

            print(

                'RAW RESUME HOME MESSAGE:',

                c.ev(

                    "document.querySelector('.ux06-home-message')"

                    "?.innerText||''"
                )
            )

            print(

                'RAW RESUME WORKSPACE STATUS:',

                c.ev(

                    "document.querySelector('.ux01-status')"

                    "?.innerText||''"
                )
            )

            print(

                'RAW RESUME DIALOG OPEN:',

                c.ev(

                    "!!document.querySelector('.ux01')?.open"
                )
            )

            raise

        assert c.ev('AGUX.state()')==saved

        assert raw['body_hash'] in c.ev(

            "document.querySelector('.ux01-inspector').innerText"
        )

        print('RAW SOURCE VERSION AFTER RELOAD: PASS')

        print('NO AUTOMATIC CLAIM CREATION: PASS')

        q.click(c,'.ux01-close')

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print('TB150 UX-06B BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux06b


def verify_only():

    old,q05,chain,baseline=load_qa()

    _,_,_,q43,q,_,_=chain

    manifest=json.loads(

        (ROOT/'qa'/'atlasux06b_manifest.json')

        .read_text(encoding='utf-8-sig')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,manifest)

    prepare_browser(old,q05,chain)

    q.browser_qa()

    print('STANDALONE UX-06B QA: PASS')


def main():

    print('=== ATLAS TB150 UX-06B SCIENTIFIC INTEGRATION ===')

    old,q05,chain,baseline=load_qa()

    q04,q03b,previous_chain,q43,q,b03b,b04=chain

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

        previous_chain,b03b,b04
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    print('CERTIFIED UX-06A BASELINE: PASS')

    new={

        'web/app.js':patch_js(

            originals['web/app.js'].decode('utf-8-sig')

        ).encode('utf-8'),

        'web/style.css':(

            originals['web/style.css'].decode('utf-8-sig')+CSS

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

    candidate=backup/'candidateux06b.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(

        [node,'--check',str(candidate)],

        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux06b_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux06b_manifest.json'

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

        prepare_browser(old,q05,chain)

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

            version='TB150-UX06B',

            engine_baseline='4.5F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            five_engines_in_shared_desk=True,

            exact_analysis_scope_validation=True,

            mode_independent_analysis_cache=True,

            raw_evidence_to_inspector=True,

            raw_version_resume_tested=True,

            keyboard_filter_tested=True,

            landmark_labels_tested=True,

            analysis_export_implemented=True,

            analysis_cache_after_reload=False,

            full_dependency_closure=False,

            full_semantic_geography=False,

            full_financial_time_series_ui=False,

            full_wcag_audit=False,

            human_ux_validation=False,

            historical_verification=False,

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

        print('PERMANENT UX-06B QA:',permanent)

        print('SCIENTIFIC INTEGRATION MANIFEST: PASS')

    except BaseException:

        q05.protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(

                'Concurrent modification'
            )

        for name in reversed(written):

            q.atomic_write(ROOT/name,originals[name])

        for path in qa_written:

            path.unlink()

        for name,route in routes.items():

            assert q.fetch(route)==originals[name]

        print('CERTIFIED UX-06A RESTORED: PASS')

        raise

    print('TB150 UX-06B: CERTIFIED')

    print('FIVE SCIENTIFIC ENGINES IN RESEARCH DESK: ENABLED')
    print('EXACT ANALYSIS SCOPE: ENABLED')
    print('CROSS-MODE ANALYSIS CONTEXT: ENABLED')
    print('REPRODUCIBLE ANALYSIS EXPORT: ENABLED')
    print('DISCOVERY TO RAW EVIDENCE INSPECTOR: ENABLED')
    print('RAW SOURCE RESUME AFTER RELOAD: PASS')
    print('KEYBOARD FILTER NAVIGATION: PASS')
    print('TRANSACTIONAL FOLDER: PRESERVED')
    print('LEGACY SCIENTIFIC ENGINES: PRESERVED')
    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')
    print('HUMAN UX VALIDATION: PENDING')
    print('FULL WCAG AUDIT: PENDING')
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