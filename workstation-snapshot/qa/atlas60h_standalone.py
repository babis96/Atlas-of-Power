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

if __name__=='__main__' and '--full-qa' not in sys.argv:

    sys.argv.append('--full-qa')

FULL='--full-qa' in sys.argv

JS="\n\n/* ATLAS 6.0H INTEGRATED HISTORICAL LABORATORY */\n\nconst h67Kinds=[\n\n    [\n        '6.0A-node-removal-v1',\n        'Δίκτυα',\n        '.h60-panel',\n        h60Verify\n    ],\n\n    [\n        '6.0B-residual-concentration-v1',\n        'Κεφάλαιο',\n        '.h61-panel',\n        h61Verify\n    ],\n\n    [\n        '6.0C-equal-principal-v1',\n        'Χρηματοδότηση',\n        '.h62-panel',\n        h62Verify\n    ],\n\n    [\n        '6.0D-leontief-v1',\n        'Παραγωγή',\n        '.h63-panel',\n        h63Verify\n    ],\n\n    [\n        '6.0E-macro-deflation-v1',\n        'Μακροοικονομία',\n        '.h64-panel',\n        h64Verify\n    ],\n\n    [\n        '6.0F-cohort-mobility-v1',\n        'Κινητικότητα',\n        '.h65-panel',\n        h65Verify\n    ],\n\n    [\n        '6.0G-comparative-design-v1',\n        'Συγκριτική ανάλυση',\n        '.h66-panel',\n        h66Verify\n    ]\n];\n\n\nfunction h67Scopes(b){\n\n    if(\n        b.world!=='historical'\n        ||typeof b.id!=='string'\n        ||!b.id\n    )throw Error('Historical context required');\n\n    const out=[];\n\n    const add=(i,scope)=>out.push({\n\n        method:h67Kinds[i][0],\n\n        scope\n    });\n\n    for(const review of ['','accepted']){\n\n        if([\n            '',\n            'family',\n            'ownership',\n            'roles',\n            'finance',\n            'institutions',\n            'other'\n        ].includes(b.category))\n\n            add(0,{...b,review});\n\n        if(['','ownership'].includes(b.category))\n\n            add(1,{\n\n                world:'historical',\n\n                method:'6.0B',\n\n                id:b.id,\n\n                year:b.year,\n\n                review\n            });\n    }\n\n    if(['','finance'].includes(b.category))\n\n        add(2,{\n\n            world:'historical',\n\n            method:'6.0C',\n\n            id:b.id,\n\n            year:b.year,\n\n            category:'finance'\n        });\n\n    for(let i=3;i<7;i++)\n\n        add(i,{\n\n            world:'synthetic',\n\n            method:'6.0'+String.fromCharCode(65+i),\n\n            context:b\n        });\n\n    return out;\n}\n\n\nasync function h67Build(b,entries){\n\n    const scopes=h67Scopes(b);\n\n    const seen=new Set(),runs=[];\n\n    if(\n        !Array.isArray(entries)\n        ||entries.length!==scopes.length\n    )throw Error('Incomplete archive catalog');\n\n    for(let i=0;i<scopes.length;i++){\n\n        const {method,scope}=scopes[i];\n\n        const key=h54Json(scope);\n\n        const {rows}=entries[i];\n\n        if(\n            entries[i].scopeKey!==key\n            ||!Array.isArray(rows)\n            ||rows.length>20\n        )throw Error('Archive scope mismatch');\n\n        const verify=h67Kinds.find(\n            k=>k[0]===method\n        )[3];\n\n        for(const row of rows){\n\n            if(\n                row.world!=='synthetic'\n                ||row.scopeKey!==key\n                ||row.run?.method!==method\n                ||row.fingerprint!==row.run.fingerprint\n                ||!/^[a-f0-9]{64}$/.test(\n                    row.fingerprint\n                )\n                ||seen.has(row.fingerprint)\n                ||h54Json(row.run.input.scope)!==key\n            )throw Error('Archive identity mismatch');\n\n            await verify(row.run);\n\n            seen.add(row.fingerprint);\n\n            runs.push({\n\n                method,\n\n                fingerprint:row.fingerprint,\n\n                run:row.run\n            });\n        }\n    }\n\n    runs.sort((a,b)=>\n\n        a.fingerprint<b.fingerprint?-1:\n\n        a.fingerprint>b.fingerprint?1:0\n    );\n\n    const payload={\n\n        method:'6.0H-catalog-v1',\n\n        world:'synthetic',\n\n        context:b,\n\n        runs,\n\n        counts:Object.fromEntries(\n\n            h67Kinds.map(k=>[\n\n                k[0],\n\n                runs.filter(\n                    r=>r.method===k[0]\n                ).length\n            ])\n        ),\n\n        historical_verification:false,\n\n        automatic_claim_creation:false,\n\n        limitations:[\n\n            'Only saved experiments matching the selected context; not a historical evidence export.',\n\n            'Independent reads, not a transactional catalog snapshot.',\n\n            'No aggregation or comparison of incompatible estimands.'\n        ]\n    };\n\n    return {\n\n        ...payload,\n\n        fingerprint:await h50Hash(payload)\n    };\n}\n\n\n\n\nfunction h67Panel(host,d,s){\n\n    const base=h50Scope(s);\n\n    const key=h54Json(base);\n\n    const box=E('details',null,'h67-panel');\n\n    box.open=true;\n\n    box.append(\n\n        E('summary','Ενιαίο ιστορικό εργαστήριο'),\n\n        E('p',\n\n            'Ερευνητικό πλαίσιο: '+\n\n            (d.node?.label||base.id)+\n\n            ' · '+(base.year||'Όλες οι περίοδοι')),\n\n        E('small',\n\n            'Τα ιστορικά δεδομένα και τα συνθετικά '+\n\n            'πειράματα διατηρούνται χωριστά.')\n    );\n\n    host.append(box);\n\n    if(base.world!=='historical')return;\n\n    const navigation=E('div',null,'h67-navigation');\n\n    for(const [method,label,selector] of h67Kinds){\n\n        const button=B(\n\n            label,\n\n            ()=>{\n\n                const panel=host.querySelector(\n                    selector\n                );\n\n                if(!panel)\n                    throw Error('Laboratory unavailable');\n\n                panel.open=true;\n\n                panel.scrollIntoView({\n\n                    block:'start',\n\n                    behavior:'auto'\n                });\n\n                panel.querySelector('summary')?.focus({\n                    preventScroll:true\n                });\n            },\n\n            'h67-navigation-button'\n        );\n\n        button.dataset.method=method;\n\n        navigation.append(button);\n    }\n\n    navigation.append(B(\n\n        'Θεσμική ιστορία',\n\n        ()=>{\n\n            const panel=host.querySelector(\n                '.h65-institution'\n            );\n\n            if(!panel)\n                throw Error('Institutional module unavailable');\n\n            panel.open=true;\n\n            panel.scrollIntoView({block:'start'});\n\n            panel.querySelector('summary')?.focus({\n                preventScroll:true\n            });\n        }\n    ));\n\n    const message=E('p',null,'h67-message');\n\n    message.setAttribute('role','status');\n\n    const output=E('div',null,'h67-output');\n\n    let serial=0;\n\n    function guard(token){\n\n        if(\n\n            token!==serial\n\n            ||!box.isConnected\n\n            ||!dialog.open\n\n            ||h54Json(h50Scope(S.get()))!==key\n\n        )throw Error('Laboratory context changed');\n    }\n\n    async function capture(){\n\n        const token=++serial;\n\n        output.replaceChildren();\n\n        box.dataset.ready='false';\n\n        delete box.dataset.fingerprint;\n\n        delete box.dataset.counts;\n\n        delete box.dataset.runIds;\n\n        message.textContent=\n\n            'Επαλήθευση αποθηκευμένων πειραμάτων…';\n\n        try{\n\n            const scopes=h67Scopes(base);\n\n            const entries=[];\n\n            for(const item of scopes){\n\n                const rows=await h60Catalog(\n                    item.scope\n                );\n\n                guard(token);\n\n                entries.push({\n\n                    scopeKey:h54Json(item.scope),\n\n                    rows\n                });\n            }\n\n            const result=await h67Build(\n                base,entries\n            );\n\n            guard(token);\n\n            const cards=E('div',null,'h67-cards');\n\n            for(const [method,label] of h67Kinds){\n\n                const card=E('article');\n\n                card.dataset.method=method;\n\n                card.dataset.count=String(\n                    result.counts[method]\n                );\n\n                card.append(\n\n                    E('strong',\n\n                        String(result.counts[method])),\n\n                    E('span',label)\n                );\n\n                cards.append(card);\n            }\n\n            output.append(\n\n                E('h4','Επαληθευμένα συνθετικά πειράματα'),\n\n                cards,\n\n                E('p',\n\n                    'Σύνολο: '+result.runs.length)\n            );\n\n            if(!result.runs.length){\n\n                output.append(E(\n\n                    'p',\n\n                    'Δεν υπάρχουν αποθηκευμένα πειράματα '+\n\n                    'στο συγκεκριμένο ερευνητικό πλαίσιο.'\n                ));\n            }\n\n            for(const item of result.runs){\n\n                const row=E('details',null,'h67-run');\n\n                row.dataset.fingerprint=item.fingerprint;\n\n                row.dataset.method=item.method;\n\n                const label=h67Kinds.find(\n\n                    k=>k[0]===item.method\n\n                )[1];\n\n                row.append(\n\n                    E('summary',\n\n                        label+' · '+\n\n                        item.fingerprint.slice(0,12)),\n\n                    E('p','Συνθετικό πείραμα'),\n\n                    E('small',\n\n                        'Μέθοδος: '+item.method),\n\n                    E('small',\n\n                        'Input SHA-256: '+\n\n                        item.run.input_sha256),\n\n                    E('small',\n\n                        'Experiment SHA-256: '+\n\n                        item.fingerprint),\n\n                    E('pre',\n\n                        JSON.stringify(\n\n                            item.run.parameters,\n\n                            null,2\n                        ))\n                );\n\n                row.append(B(\n\n                    'Εξαγωγή συγκεκριμένου πειράματος',\n\n                    async()=>{\n\n                        guard(token);\n\n                        await h67Kinds.find(\n\n                            k=>k[0]===item.method\n\n                        )[3](item.run);\n\n                        guard(token);\n\n                        h60Download(item.run);\n                    }\n                ));\n\n                output.append(row);\n            }\n\n            output.append(\n\n                E('small',\n\n                    'Ο κατάλογος αφορά το επιλεγμένο '+\n\n                    'πρόσωπο ή οργανισμό, έτος και θεματική. '+\n\n                    'Δεν αποτελεί κατάλογο όλων των '+\n\n                    'πειραμάτων της εφαρμογής.'),\n\n                E('small',\n\n                    'Τα πειράματα διατηρούν τις αυτοτελείς '+\n\n                    'υποθέσεις και μονάδες τους. '+\n\n                    'Δεν υπολογίζεται ενιαία βαθμολογία ισχύος.'),\n\n                E('small',\n\n                    'Δεν δημιουργούνται νέοι ιστορικοί '+\n\n                    'ισχυρισμοί από συνθετικά αποτελέσματα.'),\n\n                E('small',\n\n                    'Catalog SHA-256: '+result.fingerprint),\n\n                B(\n\n                    'Εξαγωγή ενιαίου αναπαραγώγιμου φακέλου',\n\n                    async()=>{\n\n                        guard(token);\n\n                        const check=await h67Build(\n\n                            base,entries\n                        );\n\n                        guard(token);\n\n                        if(\n\n                            check.fingerprint\n\n                            !==result.fingerprint\n\n                        )throw Error('Catalog integrity mismatch');\n\n                        h60Download(result);\n                    },\n\n                    'h67-export'\n                )\n            );\n\n            box.dataset.fingerprint=result.fingerprint;\n\n            box.dataset.counts=JSON.stringify(\n\n                result.counts\n            );\n\n            box.dataset.runIds=JSON.stringify(\n\n                result.runs.map(r=>r.fingerprint)\n            );\n\n            box.dataset.ready='true';\n\n            message.textContent=\n\n                'Επαληθεύτηκαν '+result.runs.length+\n\n                ' αποθηκευμένα πειράματα.';\n\n        }catch(e){\n\n            if(token===serial&&box.isConnected){\n\n                output.replaceChildren();\n\n                message.textContent=String(e.message||e);\n            }\n        }\n    }\n\n    box.append(\n\n        navigation,\n\n        B(\n\n            'Ανάκτηση και επαλήθευση όλων των πειραμάτων',\n\n            capture,\n\n            'h67-refresh'\n        ),\n\n        message,\n\n        output\n    );\n}\n\n"

CSS='\n\n/* ATLAS 6.0H */\n\n.h67-panel{\n    padding:20px;\n    margin:24px 0;\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-left:5px solid #185a4c;\n    border-radius:8px;\n    overflow-wrap:anywhere;\n}\n\n.h67-panel>summary{\n    font:28px Georgia,serif;\n    color:#185a4c;\n    cursor:pointer;\n}\n\n.h67-navigation{\n    display:flex;\n    flex-wrap:wrap;\n    gap:8px;\n    margin:16px 0;\n}\n\n.h67-navigation button{\n    flex:1 1 160px;\n    min-width:0;\n    white-space:normal;\n    padding:12px;\n}\n\n.h67-cards{\n    display:grid;\n    grid-template-columns:\n        repeat(auto-fit,minmax(min(100%,130px),1fr));\n    gap:10px;\n    margin:16px 0;\n}\n\n.h67-cards article{\n    background:#f4f4ee;\n    padding:14px;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n}\n\n.h67-cards strong{\n    display:block;\n    font:32px Georgia,serif;\n    color:#185a4c;\n}\n\n.h67-cards span{\n    font-size:14px;\n    color:#52645d;\n}\n\n.h67-run{\n    padding:12px;\n    margin:8px 0;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n}\n\n.h67-panel small{\n    display:block;\n    line-height:1.6;\n    margin:8px 0;\n}\n\n.h67-panel pre{\n    white-space:pre-wrap;\n    overflow-wrap:anywhere;\n}\n\n.h67-panel button{\n    max-width:100%;\n    white-space:normal;\n    margin:5px;\n}\n\n.h67-panel :focus-visible{\n    outline:3px solid #185a4c;\n    outline-offset:3px;\n}\n\n'

TEST="\n\n(async()=>{\n\n    const b={\n        world:'historical',\n        id:'a',\n        year:'',\n        category:''\n    };\n\n    const scopes=h67Scopes(b);\n\n    assert.equal(scopes.length,9);\n\n    assert.equal(\n        h67Scopes({\n            ...b,\n            category:'biography'\n        }).length,4\n    );\n\n    assert.throws(\n        ()=>h67Scopes({...b,world:'synthetic'})\n    );\n\n    const entries=scopes.map(({scope,method},i)=>{\n\n        const fingerprint=(i+1)\n\n            .toString(16)\n\n            .padStart(64,'0');\n\n        const scopeKey=h54Json(scope);\n\n        return {\n\n            scopeKey,\n\n            rows:[{\n\n                world:'synthetic',\n\n                scopeKey,\n\n                fingerprint,\n\n                run:{\n\n                    method,\n\n                    fingerprint,\n\n                    input:{scope}\n                }\n            }]\n        };\n    });\n\n    const x=await h67Build(b,entries);\n\n    assert.equal(x.runs.length,9);\n\n    assert.equal(\n        Object.keys(x.counts).length,7\n    );\n\n    assert.deepEqual(\n        x,await h67Build(b,entries)\n    );\n\n    const bad=structuredClone(entries);\n\n    bad[0].rows[0].run.invalid=true;\n\n    await assert.rejects(h67Build(b,bad));\n\n    const wrong=structuredClone(entries);\n\n    wrong[0].rows[0].scopeKey='bad';\n\n    await assert.rejects(h67Build(b,wrong));\n\n    await assert.rejects(\n        h67Build(b,entries.slice(1))\n    );\n\n    console.log('INTEGRATED CATALOG CORE: 9/9 PASS');\n\n})().catch(e=>{\n\n    console.error(e);\n\n    process.exitCode=1;\n});\n\n"

def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('60g')

    parent=manifest('60f')

    assert base['version']=='6.0G'

    assert parent['version']=='6.0F'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            'ab42269e84481cb1cbc91ac98e29b07b14af6363918ddd77c3689cbd200bc693',

        'web/style.css':
            '12e1ac0abaebb7db027f86cb6a3232b9b37d67e52646bc577c348ec71d9ba31c'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlas60g_permanent',

        ROOT/'qa'/'atlas60g_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED 6.0G BASELINE: PASS')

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

    # Place the unified entry before the individual labs.

    anchor='h60Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        'h67Panel(box,d,s);\n    '+anchor,

        1
    )

    return source[:a]+section+source[b:]







def core_qa(source,backup,node):

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    scaffold=r"""

const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

const h54Json=x=>JSON.stringify(h50Canonical(x));

const verifier=async r=>{

    if(r.invalid)throw Error('Invalid experiment');

    return r;
};

const h60Verify=verifier;

const h61Verify=verifier;

const h62Verify=verifier;

const h63Verify=verifier;

const h64Verify=verifier;

const h65Verify=verifier;

const h66Verify=verifier;

"""

    script=(

        source[a:b]

        +'\n'+scaffold

        +JS[:JS.index('function h67Panel(')]

        +'\n'+TEST
    )

    test=backup/'test60h.js'

    test.write_text(script,encoding='utf-8')

    subprocess.run([node,str(test)],check=True)







def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def run60h(c):

        if FULL:

            print('=== FULL CUMULATIVE MILESTONE QA ===')

            prior(c)

            print('ALL PRIOR BROWSER MODULES: PASS')

        started=time.perf_counter()

        print('=== ATLAS 6.0H INTEGRATION QA ===')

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

            'INTEGRATED LAB ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h67-panel')",

            'INTEGRATED LAB WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        if FULL:

            assert state['year']==''

            assert state['facet']==''

        methods=[

            '6.0A-node-removal-v1',

            '6.0B-residual-concentration-v1',

            '6.0C-equal-principal-v1',

            '6.0D-leontief-v1',

            '6.0E-macro-deflation-v1',

            '6.0F-cohort-mobility-v1',

            '6.0G-comparative-design-v1'
        ]

        assert c.ev(

            "document.querySelectorAll("

            "'.h67-navigation-button').length"

        )==7

        for selector in (

            '.h60-panel',

            '.h61-panel',

            '.h62-panel',

            '.h63-panel',

            '.h64-panel',

            '.h65-panel',

            '.h66-panel',

            '.h65-institution'
        ):

            assert c.ev(

                "!!document.querySelector("+

                json.dumps(selector)+")"
            ),selector

        print('SEVEN LABORATORIES AND INSTITUTIONAL MODULE: PASS')

        q.click(c,'.h67-refresh')

        try:

            q.wait(

                c,

                "document.querySelector('.h67-panel')"

                "?.dataset.ready==='true'",

                'VERIFIED UNIFIED EXPERIMENT CATALOG',

                timeout=120
            )

        except AssertionError:

            print('CATALOG STATUS:',c.ev(

                "document.querySelector('.h67-message')"

                "?.innerText"
            ))

            raise

        def summary():

            return c.ev("""

                (()=>{

                    const e=document.querySelector(
                        '.h67-panel'
                    );

                    return {

                        fingerprint:e.dataset.fingerprint,

                        counts:JSON.parse(
                            e.dataset.counts
                        ),

                        ids:JSON.parse(
                            e.dataset.runIds
                        ),

                        rows:[

                            ...e.querySelectorAll(
                                '.h67-run'
                            )

                        ].map(r=>({

                            method:r.dataset.method,

                            fingerprint:
                                r.dataset.fingerprint
                        }))
                    };
                })()

            """)

        first=summary()

        assert first['counts']==independent(

            methods,

            first['rows']
        )

        assert first['ids']==sorted(

            r['fingerprint']

            for r in first['rows']
        )

        if FULL:

            assert all(

                first['counts'][method]>=1

                for method in methods
            ),first['counts']

            print('ALL SEVEN REAL EXPERIMENT VERIFIERS: PASS')

        assert c.ev('AGUX.state()')==state

        print(

            'VERIFIED EXPERIMENT COUNTS:',

            json.dumps(first['counts'])
        )

        print(

            'TOTAL VERIFIED EXPERIMENTS:',

            len(first['ids'])
        )

        print('INDEPENDENT CATALOG COUNT CHECK: PASS')

        q.click(c,'.h67-refresh')

        q.wait(

            c,

            "document.querySelector('.h67-panel')"

            "?.dataset.ready==='true'",

            'DETERMINISTIC CATALOG RECOMPUTATION'
        )

        assert summary()==first

        print('REPRODUCIBLE CATALOG FINGERPRINT: PASS')

        # Validate navigation without modifying shared state.

        for i in range(7):

            c.ev(

                "document.querySelectorAll("

                "'.h67-navigation-button')["+

                str(i)+"].click();true"
            )

            q.wait(

                c,

                "document.querySelector('.h"+

                str(60+i)+"-panel')?.open===true",

                'INTEGRATED LAB NAVIGATION '+str(i)
            )

            assert c.ev('AGUX.state()')==state

        print('CONTEXT PRESERVING LAB NAVIGATION: PASS')

        # Verify the exported bundle without writing a QA
        # download into the user's downloads directory.

        c.ev("""

            (()=>{

                const create=URL.createObjectURL;

                const click=HTMLAnchorElement.prototype.click;

                window.__atlas67ExportProbe={

                    create,

                    click,

                    blob:null,

                    filename:null
                };

                URL.createObjectURL=function(blob){

                    window.__atlas67ExportProbe.blob=blob;

                    return Reflect.apply(
                        create,this,arguments
                    );
                };

                HTMLAnchorElement.prototype.click=function(){

                    window.__atlas67ExportProbe.filename=

                        this.download;
                };

                return true;
            })()

        """)

        try:

            q.click(c,'.h67-export')

            q.wait(

                c,

                "!!window.__atlas67ExportProbe?.blob"

                "&&!!window.__atlas67ExportProbe?.filename",

                'UNIFIED REPRODUCIBLE EXPORT',

                timeout=120
            )

            exported=c.ev("""

                (async()=>JSON.parse(

                    await window.__atlas67ExportProbe

                        .blob.text()
                ))()

            """)

            assert exported['fingerprint']==first['fingerprint']

            assert exported['counts']==first['counts']

            assert exported['world']=='synthetic'

            assert exported['historical_verification'] is False

            assert exported['automatic_claim_creation'] is False

            assert [

                r['fingerprint']

                for r in exported['runs']

            ]==first['ids']

        finally:

            c.ev("""

                (()=>{

                    const p=window.__atlas67ExportProbe;

                    if(p){

                        URL.createObjectURL=p.create;

                        HTMLAnchorElement.prototype.click=p.click;

                        delete window.__atlas67ExportProbe;
                    }

                    return true;
                })()

            """)

        print('COMPLETE EXPORT CONTENT VALIDATION: PASS')

        for mode in ('profile','canvas','desk'):

            q.click(

                c,

                '.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().mode==="+json.dumps(mode),

                'INTEGRATED LAB CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(

                state,mode=mode
            )

        q.click(c,'.ux01-close')

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?integrated60h=1'}
        )

        q.wait(

            c,

            "document.readyState==='complete'"

            "&&!!document.querySelector('.ux06-resume')"

            "&&!document.querySelector('.ux06-resume').disabled",

            'INTEGRATED LAB RESUME'
        )

        q.click(c,'.ux06-resume')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.h67-panel')",

            'INTEGRATED LAB AFTER RELOAD'
        )

        q.click(c,'.h67-refresh')

        q.wait(

            c,

            "document.querySelector('.h67-panel')"

            "?.dataset.ready==='true'",

            'PERSISTENT UNIFIED CATALOG',

            timeout=120
        )

        assert summary()==first

        assert c.ev('AGUX.state()')==state

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print('EXACT UNIFIED CATALOG RESTORE: PASS')

        print('HISTORICAL CONTEXT PRESERVED: PASS')

        print('SYNTHETIC AND HISTORICAL ISOLATION: PASS')

        print('INTEGRATED CATALOG SHA256:',first['fingerprint'])

        q.click(c,'.ux01-close')

        print(

            'NEW INTEGRATION QA SECONDS:',

            round(time.perf_counter()-started,2)
        )

        print('ATLAS 6.0H BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60h







def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('60h')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE 6.0H QA: PASS')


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

    affected={'stats','ux04_0'}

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

    candidate=backup/'candidate60h.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlas60h_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60h_manifest.json'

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

            version='6.0H',

            previous_version='6.0G',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in originals
            },

            database_hashes=base['database_hashes'],

            qa_profile='full' if FULL else 'targeted',

            regression_modules=sorted(tests),

            full_cumulative_browser_regression=FULL,

            smart_qa_policy_version=7,

            version_based_qa_resolver=True,

            integrated_laboratory=True,

            seven_experiment_types=True,

            institutional_navigation=True,

            context_preserving_navigation=True,

            context_scoped_archive_catalog=True,

            independent_experiment_revalidation=True,

            deterministic_catalog_fingerprint=True,

            verified_complete_bundle_export=True,

            persistent_catalog_reproduction=True,

            archive_catalog_transactional=False,

            global_cross_context_catalog=False,

            incompatible_metric_aggregation=False,

            composite_power_score=False,

            historical_input_output_dataset=False,

            historical_macro_dataset=False,

            historical_cohort_dataset=False,

            historical_causal_identification=False,

            master_design_fully_complete=False,

            human_ux_validation=False,

            full_wcag_audit=False,

            historical_verification=False,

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

        print('CERTIFIED 6.0G RESTORED: PASS')

        raise











    print('ATLAS 6.0H: CERTIFIED')

    print('CERTIFICATION PROFILE:', 'FULL' if FULL else 'TARGETED')

    print('INTEGRATED HISTORICAL LABORATORY: ENABLED')

    print('SEVEN COMPUTATIONAL LABORATORIES: INTEGRATED')

    print('UNIFIED EXPERIMENT CATALOG: ENABLED')

    print('EXPERIMENT REVALIDATION: ENABLED')

    print('REPRODUCIBLE BUNDLE EXPORT: ENABLED')

    print('HISTORICAL AND SYNTHETIC ISOLATION: PRESERVED')

    print('BASE ARCHITECTURE 6.0 MILESTONE: COMPLETE')

    print('MASTER DESIGN FULL COVERAGE: PENDING')

    print('HISTORICAL DATASET EXPANSION: PENDING')

    print('HUMAN UX VALIDATION: PENDING')

    print('SMART QA V7: ENABLED')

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