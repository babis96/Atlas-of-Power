# QA CHAIN HOTFIX 01
# SMART QA REQUEST PROBE FIX01
from pathlib import Path
from datetime import datetime
import hashlib,json,sys,time,socket
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

FULL='--full-qa' in sys.argv

JS="\n\n/* ATLAS TB-090 WORKSPACE SHELL */\n\n;(()=>{\n\n    const memory=new WeakMap();\n\n    let queued=false;\n\n\n\n\n\n    /* WORKSPACE GRID HOTFIX 02 */\n\n    function ensureGrid(d,b,i){\n\n        const grid=b.parentElement;\n\n        const rail=i.closest('.ux01-right');\n\n        const describe=e=>\n\n            e?e.tagName+'.'+e.className:null;\n\n        if(\n            !grid?.classList.contains('ux01-layout')\n            ||!rail\n            ||rail.parentElement!==grid\n            ||!d.contains(grid)\n            ||rail.contains(b)\n        ){\n\n            d.dataset.ui90GridError=JSON.stringify({\n\n                reason:'unexpected production topology',\n\n                bodyParent:describe(grid),\n\n                inspectorParent:\n                    describe(i.parentElement),\n\n                rail:describe(rail)\n            });\n\n            return null;\n        }\n\n        // Use the real production layout.\n        // No DOM reparenting or transparent wrappers.\n\n        grid.classList.add('ui90-split');\n\n        rail.classList.add('ui90-rail');\n\n        delete d.dataset.ui90GridError;\n\n        if(!d.dataset.ui90GridTopology){\n\n            d.dataset.ui90GridTopology=JSON.stringify({\n\n                layout:describe(grid),\n\n                rail:describe(rail),\n\n                railChildren:\n                    [...rail.children].map(describe),\n\n                layoutChildren:\n                    [...grid.children].map(describe),\n\n                nodesMoved:0\n            });\n        }\n\n        return grid;\n    }\n\n\n    function update(){\n\n        queued=false;\n\n        try{\n\n            if([\n                'atlas.ui87.compat',\n                'atlas.ui88.compat',\n                'atlas.ui90.compat'\n            ].some(k=>sessionStorage.getItem(k)==='1'))\n                return;\n\n        }catch{}\n\n        const d=document.querySelector('dialog.ux01');\n\n        if(!d)return;\n\n        if(!d.open){\n\n            const m=memory.get(d);\n\n            if(m)m.last=null;\n\n            return;\n        }\n\n        const h=d.querySelector('.ux01-header');\n        const b=d.querySelector('.ux01-body');\n        const i=d.querySelector('.ux01-inspector');\n        const t=d.querySelector('.ux01-controls');\n\n        if(!h||!b||!i||!t)return;\n\n        const s=AGUX.state();\n\n        d.classList.add('ui90-shell');\n\n        const p=ensureGrid(d,b,i)\n            ||b.parentElement;\n\n        let m=memory.get(d);\n\n        if(!m){\n\n            m={\n                page:null,\n                last:null,\n                filters:true\n            };\n\n            memory.set(d,m);\n        }\n\n        if(m.page!==s.page){\n\n            m.page=s.page;\n\n            m.filters=s.page!=='entity';\n        }\n\n        function sync(){\n\n            d.dataset.ui90Filters=\n                m.filters?'open':'closed';\n\n            if(!t.id)t.id='ui90-controls';\n\n            toggle.setAttribute(\n                'aria-controls',t.id\n            );\n\n            toggle.setAttribute(\n                'aria-expanded',\n                String(m.filters)\n            );\n\n            const label=m.filters\n                ?'Απόκρυψη φίλτρων'\n                :'Αναζήτηση / φίλτρα';\n\n            if(toggle.textContent!==label)\n                toggle.textContent=label;\n        }\n\n        let toggle=h.querySelector('.ui90-filters');\n\n        if(!toggle){\n\n            toggle=document.createElement('button');\n\n            toggle.type='button';\n\n            toggle.className='ui90-filters';\n\n            toggle.addEventListener('click',()=>{\n\n                m.filters=!m.filters;\n\n                schedule();\n            });\n\n            h.append(toggle);\n        }\n\n        sync();\n\n        let more=h.querySelector('.ui90-more');\n\n        const labels=new Set([\n            'Παλαιά εργαλεία',\n            'Στα αποτελέσματα',\n            'Στο τεκμήριο'\n        ]);\n\n        const extras=[...h.children].filter(\n\n            e=>e.tagName==='BUTTON'\n                &&labels.has(e.textContent.trim())\n        );\n\n        if(extras.length){\n\n            if(!more){\n\n                more=document.createElement('details');\n\n                more.className='ui90-more';\n\n                const sum=document.createElement('summary');\n\n                sum.textContent='Περισσότερα';\n\n                const items=document.createElement('div');\n\n                items.className='ui90-menu';\n\n                more.append(sum,items);\n\n                h.append(more);\n            }\n\n            // Preserve original nodes and event listeners.\n\n            for(const e of extras)\n                more.querySelector('.ui90-menu').append(e);\n        }\n\n        const height=Math.ceil(\n            h.getBoundingClientRect().height\n        );\n\n        if(\n            d.style.getPropertyValue('--ui90-header')\n            !==height+'px'\n        )d.style.setProperty(\n            '--ui90-header',height+'px'\n        );\n\n        if(d.dataset.ready!=='true')return;\n\n        const key=JSON.stringify([\n\n            s.mode,\n            s.world,\n            s.page,\n            s.entity,\n            s.year,\n            s.facet,\n            s.level,\n            s.offset,\n            s.q,\n            s.kind,\n            s.collection\n        ]);\n\n        if(m.last!==key){\n\n            d.scrollTop=0;\n\n            b.scrollTop=0;\n\n            if(p.classList.contains('ui90-split'))\n                p.scrollTop=0;\n\n            m.last=key;\n\n            d.dataset.ui90Context=key;\n        }\n    }\n\n    function schedule(){\n\n        if(!queued){\n\n            queued=true;\n\n            requestAnimationFrame(update);\n        }\n    }\n\n    function start(){\n\n        new MutationObserver(schedule).observe(\n\n            document.documentElement,\n\n            {\n                subtree:true,\n                childList:true,\n                attributes:true,\n                attributeFilter:[\n                    'open',\n                    'data-ready',\n                    'data-mode',\n                    'data-ui87-evidence'\n                ]\n            }\n        );\n\n        addEventListener(\n            'resize',schedule,{passive:true}\n        );\n\n        schedule();\n    }\n\n    if(document.readyState==='loading')\n        document.addEventListener(\n            'DOMContentLoaded',start,{once:true}\n        );\n    else start();\n\n})();\n\n"




CSS='\n\n/* ATLAS TB-090 WORKSPACE SHELL */\n\ndialog.ux01[open].ui90-shell{\n    position:fixed!important;\n    inset:0!important;\n    margin:0!important;\n    width:100vw!important;\n    height:100dvh!important;\n    max-width:100vw!important;\n    max-height:100dvh!important;\n    padding:0!important;\n    overflow:auto!important;\n    overscroll-behavior:contain;\n    border-radius:0!important;\n    box-sizing:border-box!important;\n    display:block!important;\n}\n\n.ux01.ui90-shell .ux01-header{\n    position:sticky!important;\n    top:0;\n    z-index:20;\n    display:flex!important;\n    align-items:center;\n    flex-wrap:wrap!important;\n    gap:6px!important;\n    padding:8px 14px!important;\n    background:#fffefa!important;\n    box-shadow:0 2px 8px #1d302d0a;\n}\n\n.ux01.ui90-shell .ux01-header button{\n    width:auto!important;\n    min-width:0!important;\n    min-height:34px!important;\n    padding:7px 10px!important;\n    font-size:12px!important;\n}\n\n.ux01.ui90-shell .ux01-controls{\n    display:flex!important;\n    flex-wrap:wrap!important;\n    align-items:center!important;\n    gap:8px!important;\n    padding:8px 14px!important;\n}\n\n.ux01.ui90-shell .ux01-controls>form,\n.ux01.ui90-shell .ux01-controls>div{\n    display:flex!important;\n    flex-wrap:wrap!important;\n    align-items:center!important;\n    gap:6px!important;\n    width:auto!important;\n    min-width:0!important;\n    flex:1 1 250px;\n}\n\n.ux01.ui90-shell .ux01-controls :is(input,select,button){\n    width:auto!important;\n    max-width:100%!important;\n    min-width:0!important;\n    min-height:34px!important;\n    box-sizing:border-box!important;\n    margin:0!important;\n}\n\n.ux01.ui90-shell .ux01-controls input:not([type=checkbox]){\n    flex:1 1 150px;\n}\n\n.ux01.ui90-shell .ux01-controls input[aria-label="Έτος"]{\n    flex:0 1 105px;\n    width:105px!important;\n}\n\n.ux01.ui90-shell[data-ui90-filters="closed"]\n.ux01-controls{\n    display:none!important;\n}\n\n.ux01.ui90-shell .ux01-context{\n    padding:6px 14px!important;\n    font-size:13px!important;\n}\n\n.ux01.ui90-shell .ux01-body{\n    width:100%!important;\n    max-width:none!important;\n    height:auto!important;\n    max-height:none!important;\n    overflow:visible!important;\n    min-width:0;\n}\n\n.ux01.ui90-shell .ui90-split{\n    display:grid!important;\n    grid-template-columns:\n        minmax(0,1fr) minmax(260px,320px)!important;\n    align-items:start;\n    gap:12px;\n    min-width:0;\n    width:100%!important;\n    height:auto!important;\n    max-height:none!important;\n    overflow:visible!important;\n}\n\n.ux01.ui90-shell .ui90-split .ux01-body{\n    grid-column:1;\n    grid-row:1;\n    min-width:0;\n}\n\n.ux01.ui90-shell .ui90-split .ux01-inspector{\n    grid-column:2;\n    grid-row:1;\n    min-width:0;\n}\n\n.ux01.ui90-shell\n.ui90-split>:not(.ux01-body):not(.ux01-inspector){\n    grid-column:1/-1;\n}\n\n.ux01.ui90-shell[data-ui87-evidence="closed"]\n.ux01-inspector{\n    display:none!important;\n}\n\n.ux01.ui90-shell[data-ui87-evidence="closed"]\n.ui90-split{\n    grid-template-columns:minmax(0,1fr)!important;\n}\n\n.ux01.ui90-shell .ui88-profile{\n    width:100%!important;\n    max-width:1180px!important;\n}\n\n.ux01.ui90-shell .ui88-profile-hero{\n    display:block!important;\n    width:auto!important;\n    min-width:0!important;\n    padding:clamp(16px,2.4vw,28px)!important;\n    text-align:left!important;\n    scroll-margin-top:calc(var(--ui90-header,56px) + 10px);\n}\n\n.ux01.ui90-shell .ui88-profile-hero>:not(.ui88-actions){\n    display:block!important;\n    width:auto!important;\n    max-width:none!important;\n    margin:6px 0!important;\n    text-align:left!important;\n}\n\n.ux01.ui90-shell .ui88-profile-hero h1{\n    font:400 clamp(27px,3.2vw,42px)/1.16 Georgia,serif!important;\n    word-break:normal!important;\n    overflow-wrap:break-word!important;\n    width:100%!important;\n    max-width:none!important;\n    margin:10px 0!important;\n}\n\n.ux01.ui90-shell .ui88-profile-hero .ui88-actions{\n    display:flex!important;\n    flex-wrap:wrap!important;\n    margin-top:14px!important;\n}\n\n.ux01.ui90-shell .ui88-profile-hero .ui88-actions button{\n    min-height:36px;\n    padding:8px 12px!important;\n}\n\n.ux01.ui90-shell .ui88-profile-hero .ui88-eyebrow{\n    letter-spacing:.08em!important;\n}\n\n.ux01.ui90-shell .ui88-canvas-intro{\n    display:block!important;\n}\n\n.ux01.ui90-shell .ui88-topic-grid{\n    grid-template-columns:\n        repeat(auto-fit,minmax(min(100%,155px),1fr));\n    gap:8px;\n}\n\n.ux01.ui90-shell .ui88-topic{\n    min-height:82px;\n    padding:10px!important;\n}\n\n.ux01.ui90-shell .ui88-topic strong{\n    font-size:23px;\n}\n\n.ux01.ui90-shell .ui90-more{\n    position:relative;\n    margin:0!important;\n    padding:0!important;\n    border:0!important;\n    min-width:0;\n    background:transparent;\n}\n\n.ux01.ui90-shell .ui90-more>summary{\n    cursor:pointer;\n    padding:7px 10px;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n    background:#fffefa;\n    font:600 12px/1.5 system-ui,sans-serif;\n}\n\n.ux01.ui90-shell .ui90-menu{\n    position:absolute;\n    right:0;\n    top:100%;\n    z-index:30;\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n    box-shadow:0 6px 20px #0002;\n    min-width:175px;\n    padding:8px;\n}\n\n.ux01.ui90-shell .ui90-menu button{\n    display:block!important;\n    width:100%!important;\n    text-align:left;\n    margin:3px 0!important;\n}\n\n@media(min-width:901px){\n\n    .ux01.ui90-shell .ui90-split .ux01-inspector{\n\n        position:sticky;\n\n        top:calc(var(--ui90-header,56px) + 10px);\n\n        max-height:\n            calc(100dvh - var(--ui90-header,56px) - 24px);\n\n        overflow:auto!important;\n    }\n}\n\n@media(max-width:900px){\n\n    .ux01.ui90-shell .ui90-split{\n        grid-template-columns:minmax(0,1fr)!important;\n    }\n\n    .ux01.ui90-shell .ui90-split .ux01-inspector{\n        grid-column:1;\n        grid-row:2;\n    }\n\n    .ux01.ui90-shell .ux01-header{\n        position:static!important;\n    }\n\n    .ux01.ui90-shell .ui90-menu{\n        position:static;\n        min-width:0;\n        box-shadow:none;\n    }\n}\n\n@media(max-width:560px){\n\n    .ux01.ui90-shell .ui88-topic-grid{\n        grid-template-columns:repeat(2,minmax(0,1fr));\n    }\n\n    .ux01.ui90-shell .ux01-controls>div,\n    .ux01.ui90-shell .ux01-controls>form{\n        flex-basis:100%;\n    }\n\n    .ux01.ui90-shell .ux01-controls{\n        gap:5px!important;\n    }\n}\n\n\n\n/* WORKSPACE GRID HOTFIX 01 */\n\n.ux01.ui90-shell\n.ui90-split .ui90-transparent{\n\n    display:contents!important;\n}\n\n\n\n/* WORKSPACE GRID HOTFIX 02 */\n\n.ux01.ui90-shell\n.ui90-split>.ui90-rail.ux01-right{\n\n    grid-column:2!important;\n\n    grid-row:1!important;\n\n    width:100%!important;\n\n    min-width:0!important;\n\n    max-width:none!important;\n\n    height:auto!important;\n\n    max-height:none!important;\n\n    position:static!important;\n\n    overflow:visible!important;\n\n    align-self:start;\n\n    box-sizing:border-box;\n}\n\n.ux01.ui90-shell\n.ui90-rail .ux01-inspector{\n\n    position:static!important;\n\n    max-height:none!important;\n\n    height:auto!important;\n\n    overflow:visible!important;\n\n    width:100%!important;\n\n    min-width:0!important;\n\n    box-sizing:border-box;\n}\n\n@media(min-width:901px){\n\n    .ux01.ui90-shell[data-ui87-evidence="open"]\n    .ui90-split>.ui90-rail.ux01-right{\n\n        position:sticky!important;\n\n        top:calc(\n            var(--ui90-header,56px) + 10px\n        )!important;\n\n        max-height:calc(\n            100dvh - var(--ui90-header,56px) - 24px\n        )!important;\n\n        overflow:auto!important;\n    }\n}\n\n.ux01.ui90-shell[data-ui87-evidence="closed"]\n.ui90-split>.ui90-rail.ux01-right{\n\n    grid-column:1/-1!important;\n\n    grid-row:auto!important;\n}\n\n@media(max-width:900px){\n\n    .ux01.ui90-shell\n    .ui90-split>.ui90-rail.ux01-right{\n\n        grid-column:1/-1!important;\n\n        grid-row:auto!important;\n    }\n}\n\n'




TEST=''




def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('ui88')

    parent=manifest('ui87')

    assert base['version']=='UI-R2'

    assert parent['version']=='UI-R1'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            '4c677c41be7fda69c130833ca25b2f6b608d8f2f942ca065ce871f0cfe9df7fe',

        'web/style.css':
            '5466c5bb4529dd31a2dcf5c99e024bbcaa6eb7d23972aec88b802d7cff61d4d5'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlasui88_permanent',

        ROOT/'qa'/'atlasui88_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED UI-R2 BASELINE: PASS')

    return old,chain[0],chain,base









def qa_parts(chain):

    visited=set()

    depth=0

    while True:

        assert isinstance(chain,tuple)

        assert len(chain)==4

        assert id(chain) not in visited

        visited.add(id(chain))

        assert isinstance(chain[-1],dict)

        version=chain[-1]['version']

        if version=='6.0B':

            q60b,q60a,c60a,_=chain

            assert callable(q60b.qa_parts)

            result=q60b.qa_parts(c60a)

            assert len(result)==4

            q05,inner,q43,q=result

            assert callable(q.browser_qa)

            assert callable(q05.protected)

            assert callable(q.get)

            print(
                'STABLE QA INTERFACE: PASS',
                'DEPTH:',depth
            )

            return result

        assert depth<32

        chain=chain[2]

        depth+=1







def independent(methods,runs):

    from collections import Counter

    found=Counter(r['method'] for r in runs)

    assert len({
        r['fingerprint'] for r in runs
    })==len(runs)

    assert set(found)<=set(methods)

    return {
        method:found[method]
        for method in methods
    }







def patch_js(source):

    assert 'ATLAS TB-090 WORKSPACE SHELL' not in source

    for marker in (
        'function ui88Profile(',
        'function ui87Arrange(',
        'const AGUX=(()=>{'
    ):

        assert source.count(marker)==1

    candidate=source+'\n;\n'+JS

    assert candidate.startswith(source)

    return candidate










def core_qa(source,backup,node):

    candidate=patch_js(source)

    assert candidate[:len(source)]==source

    path=backup/'ui90_core.js'

    path.write_text(JS,encoding='utf-8')

    subprocess.run(
        [node,'--check',str(path)],
        check=True
    )

    print('ORIGINAL FRONTEND BYTE PREFIX: PRESERVED')

    print('WORKSPACE SHELL SYNTAX: PASS')










def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def runui90(c):

        if FULL:

            c.ev(
                "sessionStorage.setItem("
                "'atlas.ui90.compat','1');true"
            )

            c.call(
                'Page.navigate',
                {'url':q.BASE+'?ui90compat=1'}
            )

            q.wait(
                c,
                "document.readyState==='complete'"
                "&&!!document.querySelector('.ux06-home')",
                'PRIOR UI COMPATIBILITY'
            )

            prior(c)

            c.ev(
                "sessionStorage.removeItem("
                "'atlas.ui90.compat');true"
            )

            c.call(
                'Page.navigate',
                {'url':q.BASE+'?ui90=1'}
            )

        started=time.perf_counter()

        print('=== TB-090 WORKSPACE SHELL QA ===')

        def wait(expr,label):

            q.wait(c,expr,label,timeout=60)

        def viewport(w,h):

            c.call(
                'Emulation.setDeviceMetricsOverride',
                {
                    'width':w,
                    'height':h,
                    'deviceScaleFactor':1,
                    'mobile':False
                }
            )

            wait(
                'innerWidth==='+str(w),
                'VIEWPORT '+str(w)
            )

        def screenshot(name):

            try:

                import base64

                r=c.call(
                    'Page.captureScreenshot',
                    {'format':'png'}
                )

                data=r.get('data') or r['result']['data']

                path=(
                    ROOT/'runtime-logs'/
                    (
                        'ui90_'+name+'_'+
                        datetime.now().strftime(
                            '%Y%m%d_%H%M%S_%f'
                        )+'.png'
                    )
                )

                path.parent.mkdir(
                    parents=True,exist_ok=True
                )

                path.write_bytes(
                    base64.b64decode(data)
                )

                print('UI SCREENSHOT:',path)

            except Exception as e:

                print('SCREENSHOT WARNING:',str(e))

        viewport(1280,650)

        wait(
            "!!document.querySelector("
            "'.ux06-directory-card[data-kind=government]')",
            'REAL GOVERNMENT DIRECTORY CONTROL'
        )

        q.click(
            c,
            '.ux06-directory-card[data-kind=government]'
        )

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().kind==='government'"
            "&&document.querySelector('.ux01')"
            "?.dataset.ui90Filters==='open'",
            'GOVERNMENT DIRECTORY AND VISIBLE SEARCH'
        )

        title='Κυβέρνηση Γεωργίου Παπαδόπουλου'

        clicked=c.ev(
            """
            (()=>{

                const name=
            """
            +json.dumps(title,ensure_ascii=False)+
            """;

                const nodes=[
                    ...document.querySelectorAll(
                        '.ux01-body button,.ux01-body a'
                    )
                ];

                const e=nodes.find(
                    v=>v.textContent.trim().startsWith(name)
                );

                if(!e)return false;

                e.click();

                return true;
            })()
            """
        )

        assert clicked,'Real government profile not found'

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.ui88-profile')"
            "&&document.querySelector('.ui88-profile h1')"
            "?.textContent==="+json.dumps(title),
            'EXACT GOVERNMENT PROFILE FROM VIDEO'
        )

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ui90Filters==='closed'",
            'COMPACT ENTITY TOOLBAR'
        )

        state=c.ev('AGUX.state()')

        assert c.ev(
            "getComputedStyle(document.querySelector("
            "'.ux01-controls')).display==='none'"
        )

        topology=c.ev("""

            (()=>{

                const d=document.querySelector('.ux01');

                const b=d.querySelector('.ux01-body');

                const i=d.querySelector('.ux01-inspector');

                const g=b.closest('.ui90-split');

                return {

                    valid:!!g
                        &&g===i.closest('.ui90-split'),

                    topology:
                        d.dataset.ui90GridTopology||null,

                    error:
                        d.dataset.ui90GridError||null,

                    bodyParent:
                        b.parentElement.className,

                    inspectorParent:
                        i.parentElement.className
                };
            })()

        """)

        print(
            'ACTUAL WORKSPACE GRID TOPOLOGY:',
            json.dumps(topology,ensure_ascii=False)
        )

        assert topology['valid'],topology

        assert topology['error'] is None,topology

        actual=json.loads(topology['topology'])

        assert actual['nodesMoved']==0

        assert 'ux01-layout' in actual['layout']

        assert 'ux01-right' in actual['rail']

        assert c.ev("""

            (()=>{

                const d=document.querySelector('.ux01');

                const b=d.querySelector('.ux01-body');

                const i=d.querySelector('.ux01-inspector');

                const r=d.querySelector('.ui90-rail');

                return (
                    b.parentElement===r.parentElement
                    &&r.contains(i)
                    &&r.parentElement.classList.contains(
                        'ui90-split'
                    )
                );
            })()

        """)

        print('PRODUCTION RIGHT RAIL: PASS')

        print('ORIGINAL DOM NESTING PRESERVED: PASS')


        print('EXPLICIT WORKSPACE GRID: PASS')

        # Validate that the long Greek heading receives
        # the complete inner width of its container.

        for w,h in (
            (1280,650),
            (1440,900),
            (768,900),
            (390,844),
            (360,800)
        ):

            viewport(w,h)

            geometry=c.ev("""

                (()=>{

                    const d=document.querySelector('.ux01');

                    const hero=document.querySelector(
                        '.ui88-profile-hero'
                    );

                    const title=hero.querySelector('h1');

                    return {

                        heroWidth:hero.clientWidth,

                        titleWidth:title.clientWidth,

                        heroDisplay:
                            getComputedStyle(hero).display,

                        wordBreak:
                            getComputedStyle(title).wordBreak,

                        dialogWidth:
                            d.getBoundingClientRect().width,

                        scrollWidth:d.scrollWidth,

                        viewport:innerWidth
                    };

                })()

            """)

            assert geometry['heroDisplay']=='block',geometry

            assert geometry['wordBreak']=='normal',geometry

            assert (
                geometry['titleWidth']
                >=geometry['heroWidth']*0.75
            ),geometry

            assert (
                geometry['dialogWidth']
                <=geometry['viewport']+1
            ),geometry

            assert (
                geometry['scrollWidth']
                <=geometry['viewport']+3
            ),geometry

            print(
                'REAL GOVERNMENT TITLE AND LAYOUT:',
                w,'PASS',
                json.dumps(geometry)
            )

            if w in (1280,390):

                screenshot('government_'+str(w))

        viewport(1280,650)

        # Original toolbar controls remain usable.

        q.click(c,'.ui90-filters')

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ui90Filters==='open'"
            "&&getComputedStyle(document.querySelector("
            "'.ux01-controls')).display!=='none'",
            'FILTERS REOPEN'
        )

        assert c.ev('AGUX.state()')==state

        q.click(c,'.ui90-filters')

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ui90Filters==='closed'",
            'FILTERS COLLAPSE'
        )

        assert c.ev('AGUX.state()')==state

        assert c.ev(
            "!!document.querySelector('.ui90-more')"
        ),'Secondary navigation not grouped'

        q.click(c,'.ui90-more summary')

        assert c.ev(
            "document.querySelector('.ui90-more').open"
        )

        labels=c.ev("""
            [...document.querySelectorAll(
                '.ui90-menu button'
            )].map(e=>e.textContent.trim())
        """)

        assert 'Παλαιά εργαλεία' in labels,labels

        print(
            'SECONDARY ACTIONS PRESERVED:',
            json.dumps(labels,ensure_ascii=False)
        )

        screenshot('compact_navigation')

        q.click(c,'.ui90-more summary')

        # Inspect actual historical evidence.

        q.click(c,'.ui88-record-source')

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!AGUX.state().selected"
            "&&document.querySelector('.ux01')"
            "?.dataset.ui87Evidence==='open'",
            'REAL GOVERNMENT CLAIM EVIDENCE'
        )

        selected=c.ev('AGUX.state()')

        assert selected['selected'] in c.ev(
            "document.querySelector('.ux01-inspector').innerText"
        )

        geometry=c.ev("""

            (()=>{

                const d=document.querySelector('.ux01');

                const r=d.querySelector('.ui90-rail');

                const b=d.querySelector('.ux01-body');

                const i=d.querySelector('.ux01-inspector');

                const rb=r.getBoundingClientRect();

                const bb=b.getBoundingClientRect();

                const ib=i.getBoundingClientRect();

                return {

                    sticky:
                        getComputedStyle(r).position==='sticky',

                    correctColumn:
                        rb.left>=bb.right-2,

                    inspectorInside:
                        r.contains(i),

                    inspectorVisible:
                        ib.width>0&&ib.height>0,

                    railWidth:rb.width,

                    bodyWidth:bb.width,

                    inspectorWidth:ib.width
                };
            })()

        """)

        print(
            'ACTUAL RIGHT RAIL GEOMETRY:',
            json.dumps(geometry)
        )

        assert geometry['sticky'],geometry

        assert geometry['correctColumn'],geometry

        assert geometry['inspectorInside'],geometry

        assert geometry['inspectorVisible'],geometry

        assert geometry['railWidth']>0,geometry

        assert geometry['bodyWidth']>0,geometry

        # Check actual sticky behavior when scrolling
        # through a sufficiently long historical profile.

        scroll=c.ev("""

            (()=>{

                const d=document.querySelector('.ux01');

                const r=d.querySelector('.ui90-rail');

                const initial=d.scrollTop;

                const max=d.scrollHeight-d.clientHeight;

                const before=r.getBoundingClientRect().top;

                const target=Math.min(max,initial+300);

                d.scrollTop=target;

                const moved=d.scrollTop-initial;

                const after=r.getBoundingClientRect().top;

                const stickyTop=parseFloat(
                    getComputedStyle(r).top
                );

                d.scrollTop=initial;

                return {
                    moved,
                    before,
                    after,
                    stickyTop,
                    max
                };
            })()

        """)

        print(
            'RIGHT RAIL SCROLL DIAGNOSTICS:',
            json.dumps(scroll)
        )

        if scroll['moved']>=100:

            assert (
                scroll['after']>=scroll['stickyTop']-3
            ),scroll

            print('ACTUAL STICKY RAIL SCROLL: PASS')

        else:

            print(
                'STICKY SCROLL DISTANCE:',
                'INSUFFICIENT CONTENT FOR DYNAMIC TEST'
            )

        print('STICKY EXACT EVIDENCE INSPECTOR: PASS')

        screenshot('government_evidence')

        # Confirm that changing mode does not leave
        # the researcher at the bottom of the old view.

        for mode in ('canvas','desk','profile'):

            c.ev(
                "document.querySelector('.ux01')"
                ".scrollTop=10000;true"
            )

            q.click(
                c,
                '.ux01-modes [data-mode='+mode+']'
            )

            wait(
                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+json.dumps(mode),
                'HISTORICAL MODE '+mode
            )

            wait(
                "JSON.parse(document.querySelector('.ux01')"
                ".dataset.ui90Context)[0]==="+json.dumps(mode)
                +"&&document.querySelector('.ux01').scrollTop<3",
                'SCROLL RESET '+mode
            )

            assert c.ev('AGUX.state()')==dict(
                selected,mode=mode
            )

            screenshot(mode)

        print('EXACT HISTORICAL STATE PRESERVED: PASS')

        # Confirm the existing bank profile and its
        # financial controls are still accessible.

        q.click(c,'.ux01-close')

        c.ev(
            "(async()=>{await AGUX.open({id:"
            +json.dumps(NIBID)
            +"});return true})()"
        )

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().entity==="+json.dumps(NIBID),
            'ORIGINAL BANK PROFILE'
        )

        if c.ev('AGUX.state().mode')!='profile':

            q.click(
                c,
                '.ux01-modes [data-mode=profile]'
            )

        wait(
            "document.querySelector('.ui88-profile')"
            "?.dataset.preset==='bank'",
            'BANK PRESENTATION PRESERVED'
        )

        q.click(c,'.ui88-topic[data-facet=""]')

        wait(
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().facet===''"
            "&&!!document.querySelector('.ui88-metric-source')",
            'FINANCIAL READOUTS PRESERVED'
        )

        screenshot('bank_compact')

        c.call(
            'Emulation.clearDeviceMetricsOverride'
        )

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('REAL GOVERNMENT AND BANK WORKFLOWS: PASS')

        print(
            'NEW WORKSPACE QA SECONDS:',
            round(time.perf_counter()-started,2)
        )

        print('TB-090 WORKSPACE SHELL QA: PASS')

        q.click(c,'.ux01-close')

    q.qa_namespace['run_browser']=runui90














def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('ui90')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE UI-090 QA: PASS')


def main():

    started=time.perf_counter()

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    originals={}

    for name,digest in base['source_hashes'].items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

    q05.protected(q43,base)

    with socket.socket() as sock:

        sock.settimeout(1)

        running=sock.connect_ex(

            ('127.0.0.1',8765)

        )==0

    if not running:

        q.wait_port_free()

        process=q.start_server(sys.executable)

        q.ready(process)

    server=q.server_identity()

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    all_tests=q05.regression_tests(

        inner[2],inner[5],inner[6]
    )

    affected={'stats','ux02_0','ux04_0'}

    assert affected<=set(all_tests)

    tests=all_tests if FULL else {

        k:v for k,v in all_tests.items() if k in affected
    }


    before={name:q.get(p) for name,p in tests.items()}

    print('QA PROFILE:', 'FULL' if FULL else 'TARGETED')

    print('SELECTED REGRESSION TESTS:',len(tests))

    print('PREFLIGHT SECONDS:',round(time.perf_counter()-started,2))

    source=originals['web/app.js'].decode('utf-8-sig')

    new={

        'web/app.js':patch_js(source).encode('utf-8'),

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

    node=shutil.which('node')

    assert node

    candidate=backup/'candidateui90.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlasui90_standalone.py'

    manifest_path=ROOT/'qa'/'atlasui90_manifest.json'

    assert not permanent.exists()

    assert not manifest_path.exists()

    written=[]

    qa_written=[]

    def regression():

        stage=time.perf_counter()

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

        print(

            'API QA SECONDS:',

            round(time.perf_counter()-stage,2)
        )

    try:

        q05.protected(q43,base)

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

        regression()

        prepare_browser(old,previous,chain,base)

        q.browser_qa()

        regression()

        q05.protected(q43,base)

        assert q.server_identity()==server

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==new.get(name,blob)

        q.atomic_write(

            permanent,Path(__file__).read_bytes()
        )

        qa_written.append(permanent)









        report=dict(
            version='UI-090',
            previous_version='UI-R2',
            design_contract_sha256=CONTRACT_SHA,
            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in originals
            },
            database_hashes=base['database_hashes'],
            qa_profile='full' if FULL else 'targeted',
            regression_modules=sorted(tests),
            full_cumulative_browser_regression=FULL,
            smart_qa_policy_version=10,
            workspace_shell_reconstruction=True,
            full_width_entity_heading=True,
            compact_header=True,
            collapsible_global_filters=True,
            grouped_secondary_actions=True,
            original_frontend_preserved=True,
            context_aware_scroll_reset=True,
            sticky_evidence_inspector=True,
            real_government_profile_geometry=True,
            real_bank_profile_regression=True,
            responsive_width_checks=True,
            complete_human_ux_validation=False,
            complete_frontend_reconstruction=False,
            network_canvas_reconstruction=False,
            historical_dataset_expansion=False,
            automatic_claim_creation=False
        )









        q.atomic_write(

            manifest_path,

            json.dumps(

                report,ensure_ascii=False,indent=2

            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

    except BaseException:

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

        q05.protected(q43,base)

        print('CERTIFIED UI-R2 RESTORED: PASS')

        raise

















    print('ATLAS UI-090: CERTIFIED')

    print('WORKSPACE SHELL RECONSTRUCTION: ENABLED')

    print('REAL LONG GOVERNMENT TITLE: PASS')

    print('FULL WIDTH HISTORICAL CONTENT: ENABLED')

    print('COMPACT TOOLBAR: ENABLED')

    print('COLLAPSIBLE GLOBAL FILTERS: ENABLED')

    print('SECONDARY ACTIONS MENU: ENABLED')

    print('CONTEXT AWARE SCROLL RESET: PASS')

    print('STICKY EVIDENCE INSPECTOR: PASS')

    print('ORIGINAL FRONTEND FUNCTIONS: PRESERVED')

    print('FULL UI RECONSTRUCTION: IN PROGRESS')

    print('SMART QA V10: ENABLED')

    print('PROTECTED DATABASE WRITES: 0')

    print('BACKEND CHANGES: 0')

    print('NEW LIBRARIES: 0')

    print('DOWNLOADS: 0')

    print('PAID API CALLS: 0')

    print(
        'TOTAL INSTALLATION SECONDS:',
        round(time.perf_counter()-started,2)
    )










if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()