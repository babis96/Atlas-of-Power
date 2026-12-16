from pathlib import Path
from datetime import datetime
import hashlib,json,sys,re
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

PEER="src:1c82da1f308bd69c8ff8ab8277a2e792d599327db22af5712bfddc9f116b6b04"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXPECTED={
    "atlas_knowledge.py":"66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"cb85ff4795a829ca46a946a6b7ec83127b136ea15060b09cfe03366b1e5235dd",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"79dc1fcbc2c3152b748f87a78ac56c854f7f6531e6e741492b46e720788d4246"
}

JS=r'''

/* ATLAS TB150 UX-06A UNIFIED EXPERIENCE */

const ux06Key='atlas.workspace.context.v06';

const ux06Auto='atlas.workspace.autostart.v06';

let ux06HomeMessage=null;

let ux06ResumeButton=null;

function ux06Validate(s){

    const keys=[
        'mode','world','year','page','entity',
        'collection','facet','level','q','kind',
        'selected','raw','offset'
    ];

    const str=(v,n=2000)=>
        typeof v==='string'&&v.length<=n;

    if(
        !s||typeof s!=='object'||Array.isArray(s)
        ||Object.keys(s).length!==keys.length
        ||keys.some(k=>!Object.hasOwn(s,k))
    )throw Error('Invalid saved context');

    if(
        s.world!=='historical'
        ||!['profile','canvas','desk'].includes(s.mode)
        ||!['directory','entity','folder'].includes(s.page)
        ||!str(s.year,4)
        ||(s.year&&!/^\d{4}$/.test(s.year))
        ||!['collection','facet','q','kind'].every(
            k=>str(s[k])
        )
        ||!Number.isInteger(s.level)
        ||s.level<0||s.level>5
        ||!Number.isInteger(s.offset)
        ||s.offset<0||s.offset>1000000
        ||!(s.entity===null||str(s.entity,300))
        ||!(s.selected===null||str(s.selected,300))
    )throw Error('Invalid saved scope');

    if(s.page==='entity'&&!s.entity)
        throw Error('Missing entity');

    if(
        s.selected!==null
        &&(!s.selected||s.page!=='entity'||s.raw!==null)
    )throw Error('Invalid claim selection');

    if(s.raw!==null){

        if(
            !s.raw||typeof s.raw!=='object'
            ||Array.isArray(s.raw)
        )throw Error('Invalid raw selection');

        ux05RawKey(s.raw);
    }

    return s;
}

function ux06Save(){

    const s=S.get();

    if(s.world!=='historical')return;

    try{

        ux06Validate(s);

        localStorage.setItem(

            ux06Key,

            JSON.stringify({

                version:1,

                context:s,

                peer:ux04Peers.get(s.world)||null,

                saved_at:new Date().toISOString()
            })
        );

        if(ux06ResumeButton)
            ux06ResumeButton.disabled=false;

    }catch(e){

        if(status){

            status.textContent+=

                ' Η κατάσταση δεν αποθηκεύτηκε: '+

                String(e.message||e);
        }
    }
}

function ux06Load(){

    const value=localStorage.getItem(ux06Key);

    if(!value)return null;

    const x=JSON.parse(value);

    if(x.version!==1)
        throw Error('Unsupported saved workspace');

    ux06Validate(x.context);

    if(

        x.peer!==null

        &&(
            typeof x.peer!=='string'

            ||!x.peer

            ||x.peer.length>300
        )

    )throw Error('Invalid comparison peer');

    return x;
}

async function ux06Resume(){

    const saved=ux06Load();

    if(!saved)return open();

    const s=clone(saved.context);

    const previous=JSON.stringify(S.get());

    const previousTicket=ticket;

    if(s.page==='entity'){

        const d=await req({

            mode:'ux02_context',

            id:s.entity,

            year:s.year,

            category:s.facet,

            offset:s.offset
        });

        if(d.node.id!==s.entity)
            throw Error('Η οντότητα δεν αντιστοιχεί πλέον.');

        if(

            s.selected

            &&!d.rows.some(r=>r.id===s.selected)

        ){

            throw Error(

                'Ο αποθηκευμένος ισχυρισμός δεν βρίσκεται '+

                'πλέον στο αρχικό εύρος. '+

                'Η αποθηκευμένη κατάσταση δεν διαγράφηκε.'
            );
        }
    }

    if(s.raw){

        const r=s.raw;

        const page=await req({

            mode:'evidence_page',

            sha256:r.sha256,

            page:r.page
        });

        if(

            page.sha256!==r.sha256

            ||page.page!==r.page

            ||page.body_hash!==r.body_hash

        ){

            throw Error(

                'Το αποθηκευμένο τεκμήριο '+

                'δεν έχει την ίδια έκδοση.'
            );
        }
    }

    if(

        previousTicket!==ticket

        ||previous!==JSON.stringify(S.get())

    ){

        throw Error(

            'Η επαναφορά ακυρώθηκε επειδή '+

            'άλλαξε η ενεργή έρευνα.'
        );
    }

    if(S.get().world!=='historical')
        throw Error('World mismatch');

    S.resume(s);

    if(saved.peer)
        ux04Peers.set(s.world,saved.peer);
    else
        ux04Peers.delete(s.world);

    return open();
}

async function render(){

    const pending=renderCore();

    const current=ticket;

    await pending;

    if(

        current===ticket

        &&dialog?.open

        &&dialog.dataset.ready==='true'

    ){

        ux06Save();
    }
}

function ux06Home(host){

    if(document.querySelector('.ux06-home'))
        return;

    const home=E('section',null,'ux06-home');

    home.setAttribute(
        'aria-label','Atlas · Αρχική σελίδα'
    );

    const eyebrow=E(
        'p','ATLAS OF POWER','ux06-eyebrow'
    );

    const title=E(
        'h1','Ιστορικός άτλαντας'
    );

    const text=E(

        'p',

        'Εξερεύνησε πρόσωπα, οργανισμούς, '+

        'θεσμούς και τις μεταξύ τους ιστορικές σχέσεις.'
    );

    ux06HomeMessage=E(
        'p',null,'ux06-home-message'
    );

    ux06HomeMessage.setAttribute('role','status');

    function launch(fn){

        ux06HomeMessage.textContent='';

        return Promise.resolve()

            .then(fn)

            .catch(e=>{

                ux06HomeMessage.textContent=
                    String(e.message||e);
            });
    }

    const actions=E(
        'div',null,'ux06-actions'
    );

    ux06ResumeButton=B(

        'Συνέχεια τελευταίας έρευνας',

        ()=>launch(ux06Resume),

        'ux06-resume'
    );

    ux06ResumeButton.disabled=true;

    const start=B(

        'Άνοιγμα Atlas',

        ()=>launch(()=>open()),

        'ux06-start'
    );

    actions.append(
        start,
        ux06ResumeButton,

        B(

            'Ερευνητικός φάκελος',

            ()=>launch(()=>{

                S.scope({
                    page:'folder',
                    offset:0
                });

                return open();
            }),

            'ux06-folder'
        )
    );

    const search=E(
        'div',null,'ux06-search'
    );

    const input=E('input');

    input.placeholder='Αναζήτηση ονόματος ή οργανισμού';

    input.setAttribute(
        'aria-label','Αναζήτηση ιστορικής οντότητας'
    );

    function directory(kind='',q=''){

        return launch(()=>{

            S.scope({

                page:'directory',

                entity:null,

                kind,

                q,

                offset:0,

                facet:''
            });

            return open();
        });
    }

    const searchButton=B(

        'Αναζήτηση',

        ()=>directory('',input.value.trim()),

        'ux06-search-button'
    );

    input.addEventListener('keydown',e=>{

        if(e.key==='Enter'){

            e.preventDefault();

            searchButton.click();
        }
    });

    search.append(input,searchButton);

    const grid=E(
        'div',null,'ux06-directory'
    );

    for(const [kind,label,description] of [

        [
            'person',

            'Φυσικά πρόσωπα',

            'Βιογραφίες, συγγένεια, ιδιότητες και συμμετοχές.'
        ],

        [
            'organization',

            'Οργανισμοί',

            'Τράπεζες, επιχειρήσεις και συλλογικοί φορείς.'
        ],

        [
            'government',

            'Δημόσιοι θεσμοί',

            'Κρατικοί οργανισμοί και δημόσιες σχέσεις.'
        ],

        [
            'unresolved_name',

            'Ταυτότητες προς διερεύνηση',

            'Αναφορές χωρίς πιστοποιημένη ταυτοποίηση.'
        ]

    ]){

        const b=B(

            '',

            ()=>directory(kind),

            'ux06-directory-card'
        );

        b.dataset.kind=kind;

        b.append(

            E('strong',label),

            E('span',description)
        );

        grid.append(b);
    }

    const autoLabel=E(
        'label',null,'ux06-auto-label'
    );

    const auto=E('input');

    auto.type='checkbox';

    auto.className='ux06-auto';

    autoLabel.append(

        auto,

        E('span',
            'Αυτόματο άνοιγμα του Atlas στην εκκίνηση')
    );

    let startAutomatically=false;

    try{

        ux06ResumeButton.disabled=
            !localStorage.getItem(ux06Key);

        auto.checked=
            localStorage.getItem(ux06Auto)==='1';

        startAutomatically=auto.checked;

    }catch(e){

        ux06HomeMessage.textContent=

            'Η μόνιμη κατάσταση του browser '+

            'δεν είναι διαθέσιμη.';
    }

    auto.onchange=()=>{

        try{

            localStorage.setItem(

                ux06Auto,

                auto.checked?'1':'0'
            );

        }catch(e){

            auto.checked=false;

            ux06HomeMessage.textContent=

                'Δεν ήταν δυνατή η αποθήκευση '+

                'της προτίμησης εκκίνησης.';
        }
    };

    home.append(

        eyebrow,title,text,

        search,

        grid,

        actions,

        autoLabel,

        ux06HomeMessage
    );

    host.insertAdjacentElement('afterend',home);

    if(startAutomatically){

        setTimeout(

            ()=>launch(ux06Resume),

            0
        );
    }
}

'''

CSS=r'''

/* ATLAS TB150 UX-06A */

.ux06-home{
    box-sizing:border-box;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:12px;
    color:#1d302d;
    padding:clamp(18px,4vw,48px);
    margin:16px 0 24px;
    font-family:system-ui,sans-serif;
    min-width:0;
    overflow-wrap:anywhere;
}

.ux06-home *{
    box-sizing:border-box;
    min-width:0;
}

.ux06-home h1{
    font-family:Georgia,serif;
    font-size:clamp(32px,5vw,58px);
    line-height:1.13;
    font-weight:normal;
    margin:14px 0;
    color:#1d302d;
}

.ux06-eyebrow{
    font-size:12px;
    font-weight:650;
    letter-spacing:.14em;
    color:#185a4c;
}

.ux06-home>p{
    max-width:76ch;
    line-height:1.6;
}

.ux06-search{
    display:flex;
    flex-wrap:wrap;
    gap:8px;
    margin:24px 0;
}

.ux06-search input{
    flex:1 1 230px;
    max-width:100%;
}

.ux06-home button,.ux06-home input{
    font:inherit;
    color:#1d302d;
    padding:12px 14px;
    background:#fffefa;
    border:1px solid #52645d;
    border-radius:6px;
}

.ux06-home button{
    cursor:pointer;
    white-space:normal;
    min-height:44px;
}

.ux06-home button:disabled{
    cursor:default;
    opacity:.55;
}

.ux06-home .ux06-start{
    color:white;
    background:#185a4c;
    border-color:#185a4c;
}

.ux06-directory{
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(min(100%,210px),1fr));
    gap:12px;
}

.ux06-directory-card{
    display:flex;
    flex-direction:column;
    align-items:flex-start;
    gap:10px;
    text-align:left;
    min-height:130px!important;
}

.ux06-directory-card strong{
    font:23px Georgia,serif;
    color:#185a4c;
}

.ux06-directory-card span{
    font-size:14px;
    line-height:1.6;
    color:#52645d;
}

.ux06-directory-card:hover{
    background:#edf5f2;
}

.ux06-actions{
    display:flex;
    flex-wrap:wrap;
    gap:10px;
    margin:22px 0;
}

.ux06-auto-label{
    display:flex;
    align-items:center;
    gap:10px;
    line-height:1.5;
    font-size:14px;
}

.ux06-auto{
    flex:none;
    width:19px;
    height:19px;
    accent-color:#185a4c;
}

.ux06-home :focus-visible,
.ux01 :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

.ux01 .ux01-body,
.ux01 .ux01-inspector{
    scroll-margin-top:115px;
}

.ux01 .ux01-body:focus,
.ux01 .ux01-inspector:focus{
    outline:2px solid #185a4c;
    outline-offset:2px;
}

.ux01 .ux01-header{
    gap:8px;
}

.ux01 .ux01-modes{
    background:#e9ede7;
    border-radius:8px;
    padding:5px;
}

.ux01 .ux01-context{
    font-size:13px;
    line-height:1.5;
}

.ux01 .ux01-body>h2{
    font-size:clamp(26px,3vw,42px);
    font-weight:normal;
    line-height:1.2;
}

.ux01 .ux01-inspector{
    border-top:3px solid #185a4c;
}

.ux01 .ux01-raw{
    border-top:3px solid #ab763b;
}

.ux01 .ux01-scroll,
.ux01 .ux03-scroll{
    min-width:0;
    max-width:100%;
}

.ux01 .ux04-panel{
    min-width:0;
}

.ux01 button,
.ux01 input,
.ux01 select{
    min-height:44px;
}

@media(max-width:600px){

    .ux06-home{
        padding:16px;
    }

    .ux06-directory{
        grid-template-columns:minmax(0,1fr);
    }

    .ux06-directory-card{
        min-height:96px!important;
    }

    .ux06-actions>*{
        flex:1 1 140px;
    }

    .ux01 .ux01-modes{
        flex:1 1 100%;
        display:grid;
        grid-template-columns:repeat(3,minmax(0,1fr));
    }

    .ux01 .ux01-modes button{
        padding:8px 4px;
        font-size:13px;
    }

    .ux01 .ux01-body,
    .ux01 .ux01-inspector{
        scroll-margin-top:12px;
    }

    .ux01 .ux01-header>strong{
        flex-basis:100%;
    }
}

@media(prefers-reduced-motion:reduce){

    .ux06-home *,
    .ux01 *{
        scroll-behavior:auto!important;
        animation:none!important;
        transition:none!important;
    }
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def once(s,a,b):

    assert s.count(a)==1,(a,s.count(a))

    return s.replace(a,b,1)


def load_qa():

    path=ROOT/'qa'/'atlasux05_standalone.py'

    baseline=json.loads(

        (ROOT/'qa'/'atlasux05_manifest.json')
        .read_text(encoding='utf-8-sig')
    )

    assert baseline['version']=='TB150-UX05'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(

        'atlasux05_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    print('PERMANENT UX-05 QA: VERIFIED')

    return old,chain,baseline


def patch_js(source):

    start=source.index('const AGUX=(()=>{')

    end=source.index('const AG40=(()=>{',start)

    section=source[start:end]

    assert 'restoreClaim:(p,id)' in section

    section=once(

        section,

        'restoreClaim:(p,id)=>{',

        '''resume:p=>update(ux06Validate(p),true),

        restoreClaim:(p,id)=>{'''
    )

    section=once(

        section,

        'async function render(){',

        JS+'\nasync function renderCore(){'
    )

    section=once(

        section,

        'document.body.append(dialog);',

        '''
        body.tabIndex=-1;

        inspector.tabIndex=-1;

        header.append(

            B(

                'Στα αποτελέσματα',

                ()=>{

                    body.focus({preventScroll:true});

                    body.scrollIntoView({
                        block:'start'
                    });
                },

                'ux06-jump-body'
            ),

            B(

                'Στο τεκμήριο',

                ()=>{

                    inspector.focus({
                        preventScroll:true
                    });

                    inspector.scrollIntoView({
                        block:'start'
                    });
                },

                'ux06-jump-inspector'
            )
        );

        document.body.append(dialog);
        '''
    )

    section=once(

        section,

        'entry(host,null);',

        '''entry(host,null);

    if(host)ux06Home(host);'''
    )

    return source[:start]+section+source[end:]


def prepare_browser(old,chain):

    q04,q03b,previous_chain,q43,q,b03b,b04=chain

    old.prepare_browser(

        q04,q03b,previous_chain,q
    )

    previous=q.qa_namespace['run_browser']

    def runux06(c):

        previous(c)

        print('=== TB150 UX-06A BROWSER QA ===')

        q.wait(

            c,

            "!!document.querySelector('.ux06-home')",

            'UNIFIED ATLAS HOME'
        )

        assert c.ev(

            "document.querySelectorAll("

            "'.ux06-directory-card').length"

        )==4

        q.click(

            c,

            '.ux06-directory-card[data-kind=person]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().kind==='person'"

            "&&AGUX.state().page==='directory'",

            'SEPARATE PERSON DIRECTORY'
        )

        assert c.ev(

            "document.querySelector('.ux01-body')"

            ".querySelectorAll('.ux01-entity').length>0"
        )

        q.click(c,'.ux01-close')

        q.click(

            c,

            '.ux06-directory-card[data-kind=organization]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().kind==='organization'",

            'SEPARATE ORGANIZATION DIRECTORY'
        )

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

            'REAL HISTORICAL PROFILE'
        )

        q.click(c,'.ux01-modes [data-mode=profile]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='profile'",

            'PROFILE READY'
        )

        q.click(c,'.ux01-claim')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!AGUX.state().selected",

            'REAL CLAIM SELECTED'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='desk'",

            'RESEARCH DESK CONTEXT'
        )

        c.ev("""

            (()=>{

                document.querySelector(

                    '.ux04-peer-query'

                ).value='Banque Lambert';

                return true;
            })()

        """)

        q.click(c,'.ux04-peer-search')

        selector='.ux04-peer[data-entity-id="'+PEER+'"]'

        q.wait(

            c,

            "!!document.querySelector("+

            json.dumps(selector)+")",

            'SECOND ENTITY FOR PERSISTENT COMPARISON'
        )

        q.click(c,selector)

        q.wait(

            c,

            "document.querySelector('.ux04-comparison')"

            "?.dataset.ready==='true'",

            'COMPARISON READY'
        )

        state=c.ev('AGUX.state()')

        fingerprint=c.ev(

            "document.querySelector('.ux04-comparison')"

            ".dataset.fingerprint"
        )

        assert c.ev("""

            (()=>{

                const saved=JSON.parse(

                    localStorage.getItem(
                        'atlas.workspace.context.v06'
                    )
                );

                return JSON.stringify(saved.context)

                    ===JSON.stringify(AGUX.state());

            })()

        """)

        print('PERSISTED EXACT CONTEXT: PASS')

        # UX06A FOCUS HOTFIX 01
        # Button callbacks run in a Promise microtask.
        # Wait for the actual focus transfer.

        for button,target_element in (

            ('.ux06-jump-inspector','.ux01-inspector'),

            ('.ux06-jump-body','.ux01-body')
        ):

            assert c.ev(

                "document.querySelector("+

                json.dumps(target_element)+

                ").tabIndex===-1"
            )

            q.click(c,button)

            q.wait(

                c,

                "document.querySelector('.ux01')?.open"

                "&&document.activeElement==="

                "document.querySelector("+

                json.dumps(target_element)+")",

                'ACTUAL FOCUS TRANSFER '+target_element
            )

            assert c.ev(

                "document.querySelector('.ux01')"

                ".contains(document.activeElement)"
            )

            assert c.ev('AGUX.state()')==state

            print(

                'ACTUAL FOCUS TRANSFER:',

                target_element,

                'PASS'
            )

        print('DIRECT FOCUS NAVIGATION: PASS')

        for width in (360,390,768,1440):

            c.call(

                'Emulation.setDeviceMetricsOverride',

                dict(

                    width=width,

                    height=900,

                    deviceScaleFactor=1,

                    mobile=False
                )
            )

            q.wait(

                c,

                'innerWidth==='+str(width),

                'VIEWPORT '+str(width)
            )

            layout=c.ev("""

                (()=>{

                    const d=document.querySelector('.ux01');

                    return {

                        viewport:innerWidth,

                        width:d.getBoundingClientRect().width,

                        scroll:d.scrollWidth,

                        client:d.clientWidth
                    };

                })()

            """)

            assert layout['width']<=width+1,layout

            assert layout['scroll']<=layout['client']+2,layout

            assert c.ev('AGUX.state()')==state

            print('RESPONSIVE VIEWPORT:',width,'PASS')

        c.call(
            'Emulation.clearDeviceMetricsOverride',{}
        )

        q.click(c,'.ux01-close')

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?ux06resume=1'}
        )

        q.wait(

            c,

            "document.readyState==='complete'"

            "&&!!document.querySelector('.ux06-resume')"

            "&&!document.querySelector('.ux06-resume').disabled",

            'PERSISTENT RESUME CONTROL'
        )

        q.click(c,'.ux06-resume')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&document.querySelector('.ux04-comparison')"

            "?.dataset.fingerprint==="

            +json.dumps(fingerprint),

            'FULL WORKSPACE RESUME'
        )

        assert c.ev('AGUX.state()')==state

        assert state['selected'] in c.ev(

            "document.querySelector('.ux01-inspector')"

            ".innerText"
        )

        print('EXACT STATE AFTER RELOAD: PASS')

        print('EXACT COMPARISON AFTER RELOAD: PASS')

        print('EXACT INSPECTOR AFTER RELOAD: PASS')

        q.click(c,'.ux01-close')

        c.ev("""

            (()=>{

                const a=document.querySelector('.ux06-auto');

                a.checked=true;

                a.dispatchEvent(new Event('change'));

                return true;
            })()

        """)

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?ux06auto=1'}
        )

        q.wait(

            c,

            "document.querySelector('.ux01')?.open"

            "&&document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&document.querySelector('.ux04-comparison')"

            "?.dataset.fingerprint==="

            +json.dumps(fingerprint),

            'OPT-IN AUTOMATIC WORKSPACE START'
        )

        assert c.ev('AGUX.state()')==state

        print('AUTOMATIC START WITH EXACT CONTEXT: PASS')

        q.click(c,'.ux01-close')

        c.ev("""

            (()=>{

                const a=document.querySelector('.ux06-auto');

                a.checked=false;

                a.dispatchEvent(new Event('change'));

                return true;
            })()

        """)

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print('TB150 UX-06A BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux06


def verify_only():

    old,chain,baseline=load_qa()

    _,_,_,q43,q,_,_=chain

    manifest=json.loads(

        (ROOT/'qa'/'atlasux06a_manifest.json')

        .read_text(encoding='utf-8-sig')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    old.protected(q43,manifest)

    prepare_browser(old,chain)

    q.browser_qa()

    print('STANDALONE UX-06A QA: PASS')


def main():

    print('=== ATLAS TB150 UX-06A UNIFIED EXPERIENCE ===')

    old,chain,baseline=load_qa()

    q04,q03b,previous_chain,q43,q,b03b,b04=chain

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    old.protected(q43,baseline)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    tests=old.regression_tests(

        previous_chain,b03b,b04
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    print('CERTIFIED UX-05 BASELINE: PASS')

    new={

        'web/app.js':patch_js(

            originals['web/app.js'].decode('utf-8-sig')

        ).encode('utf-8'),

        'web/style.css':(

            originals['web/style.css'].decode('utf-8-sig')

            +CSS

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

    candidate=backup/'candidateux06a.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(

        [node,'--check',str(candidate)],

        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux06a_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux06a_manifest.json'

    assert not permanent.exists()

    assert not manifest_path.exists()

    written=[]

    qa_written=[]

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        old.protected(q43,baseline)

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

        prepare_browser(old,chain)

        q.browser_qa()

        regression()

        old.protected(q43,baseline)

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

            version='TB150-UX06A',

            engine_baseline='4.5F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            entity_first_home=True,

            distinct_person_organization_entries=True,

            persistent_workspace_context=True,

            persistent_comparison_context=True,

            claim_scope_revalidated=True,

            raw_version_revalidation_implemented=True,

            raw_version_resume_browser_test=False,

            navigation_history_after_reload=False,

            opt_in_automatic_start=True,

            legacy_workspace_preserved=True,

            responsive_test_widths=[360,390,768,1440],

            focus_navigation_tested=True,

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

        print('PERMANENT UX-06A QA:',permanent)

        print('UNIFIED UX MANIFEST: PASS')

    except BaseException:

        old.protected(q43,baseline)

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

        print('CERTIFIED UX-05 RESTORED: PASS')

        raise

    print('TB150 UX-06A: CERTIFIED')

    print('ENTITY-FIRST ATLAS HOME: ENABLED')
    print('PERSON / ORGANIZATION SEPARATION: ENABLED')
    print('PERSISTENT WORKSPACE CONTEXT: ENABLED')
    print('PERSISTENT COMPARISON CONTEXT: ENABLED')
    print('EXACT CLAIM RESTORATION: ENABLED')
    print('OPT-IN AUTOMATIC START: ENABLED')
    print('DIRECT INSPECTOR FOCUS: ENABLED')
    print('RESPONSIVE VIEWPORT QA: PASS')
    print('TRANSACTIONAL FOLDER: PRESERVED')
    print('LEGACY SCIENTIFIC ENGINES: PRESERVED')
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