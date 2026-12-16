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

JS="\n\n/* ATLAS 6.0D INPUT OUTPUT LABORATORY */\n\nfunction h63Solve(table,shock){\n\n    const {sectors,Z,x,y,other}=table;\n\n    const n=sectors?.length;\n\n    const integer=(v,lo=0)=>\n        Number.isSafeInteger(v)&&v>=lo&&v<=1e9;\n\n    const vector=(v,lo=0)=>\n        Array.isArray(v)\n        &&v.length===n\n        &&v.every(t=>integer(t,lo));\n\n    if(\n        !Array.isArray(sectors)\n        ||n<2||n>6\n        ||sectors.some(s=>\n            typeof s!=='string'\n            ||!s.trim()\n            ||s!==s.trim()\n            ||s.length>60\n        )\n        ||new Set(sectors).size!==n\n        ||!vector(x,1)\n        ||!vector(y)\n        ||!vector(other,1)\n        ||!vector(shock,-1e9)\n        ||!Array.isArray(Z)\n        ||Z.length!==n\n        ||!Z.every(r=>vector(r))\n    )throw Error('Invalid synthetic table');\n\n    for(let i=0;i<n;i++){\n\n        if(\n            Z[i].reduce((a,b)=>a+b,0)+y[i]!==x[i]\n            ||Z.reduce((a,r)=>a+r[i],0)+other[i]!==x[i]\n        )throw Error(\n            'Unbalanced row or column '+sectors[i]\n        );\n\n        if(y[i]+shock[i]<0)\n            throw Error('Negative final demand');\n    }\n\n    const gcd=(a,b)=>{\n        a=a<0n?-a:a;\n        b=b<0n?-b:b;\n        while(b)[a,b]=[b,a%b];\n        return a;\n    };\n\n    function F(a,b=1n){\n        a=BigInt(a);\n        b=BigInt(b);\n        if(!b)throw Error('Zero denominator');\n        if(b<0n){a=-a;b=-b;}\n        const g=gcd(a,b);\n        return [a/g,b/g];\n    }\n\n    const add=(a,b)=>F(\n        a[0]*b[1]+b[0]*a[1],a[1]*b[1]\n    );\n\n    const sub=(a,b)=>F(\n        a[0]*b[1]-b[0]*a[1],a[1]*b[1]\n    );\n\n    const mul=(a,b)=>F(\n        a[0]*b[0],a[1]*b[1]\n    );\n\n    const div=(a,b)=>F(\n        a[0]*b[1],a[1]*b[0]\n    );\n\n    const str=a=>\n        a[1]===1n\n        ?String(a[0])\n        :a[0]+'/'+a[1];\n\n    const A=Z.map(\n        r=>r.map((v,j)=>F(v,x[j]))\n    );\n\n    const B=A.map(\n        (r,i)=>r.map(\n            (v,j)=>sub(F(i===j?1:0),v)\n        )\n    );\n\n    const M=B.map(\n        (r,i)=>[...r,F(y[i]+shock[i])]\n    );\n\n    for(let j=0;j<n;j++){\n\n        const pivot=M.findIndex(\n            (r,i)=>i>=j&&r[j][0]!==0n\n        );\n\n        if(pivot<0)\n            throw Error('Singular system');\n\n        [M[j],M[pivot]]=[M[pivot],M[j]];\n\n        const v=M[j][j];\n\n        M[j]=M[j].map(t=>div(t,v));\n\n        for(let i=0;i<n;i++){\n\n            if(i===j)continue;\n\n            const f=M[i][j];\n\n            M[i]=M[i].map(\n                (t,k)=>sub(t,mul(f,M[j][k]))\n            );\n        }\n    }\n\n    const out=M.map(r=>r[n]);\n\n    for(let i=0;i<n;i++){\n\n        const check=B[i].reduce(\n            (sum,v,j)=>add(sum,mul(v,out[j])),\n            F(0)\n        );\n\n        if(\n            str(check)!==String(y[i]+shock[i])\n            ||out[i][0]<0n\n        )throw Error('Solution validation failed');\n    }\n\n    const delta=out.map(\n        (v,i)=>sub(v,F(x[i]))\n    );\n\n    return {\n        coefficients:A.map(r=>r.map(str)),\n        final_demand:y.map((v,i)=>v+shock[i]),\n        output:out.map(str),\n        delta:delta.map(str),\n        total_delta:str(delta.reduce(add,F(0))),\n        balance_verified:true\n    };\n}\n\nasync function h63Experiment(scope,table,shock){\n\n    if(\n        scope.world!=='synthetic'\n        ||scope.method!=='6.0D'\n        ||scope.context?.world!=='historical'\n    )throw Error('Synthetic scope required');\n\n    const input={scope,table};\n\n    const run={\n        method:'6.0D-leontief-v1',\n        world:'synthetic',\n        input,\n        input_sha256:await h50Hash(input),\n        parameters:{shock,seed:null},\n        result:h63Solve(table,shock),\n        assumptions:[\n            'Synthetic domestic intermediate transactions; all entries use one common unspecified monetary unit.',\n            'Fixed technical coefficients; strictly positive other-input residual per column ensures column sums below one.',\n            'No capacity constraints, price changes, import feedback, substitution or causal inference.'\n        ],\n        historical_verification:false,\n        automatic_claim_creation:false\n    };\n\n    return {\n        ...run,\n        fingerprint:await h50Hash(run)\n    };\n}\n\nasync function h63Verify(run){\n\n    if(\n        run.method!=='6.0D-leontief-v1'\n        ||run.world!=='synthetic'\n        ||h54Json(\n            await h63Experiment(\n                run.input.scope,\n                run.input.table,\n                run.parameters.shock\n            )\n        )!==h54Json(run)\n    )throw Error('Experiment integrity mismatch');\n\n    return run;\n}\n\n/* REUSE_CERTIFIED_ARCHIVE */\n\nconst h63Cache=new Map();\n\nfunction h63Panel(host,d,s){\n\n    const base=h50Scope(s);\n\n    const scope={\n        world:'synthetic',\n        method:'6.0D',\n        context:base\n    };\n\n    const key=h54Json(scope);\n\n    const box=E('details',null,'h63-panel');\n\n    box.append(\n        E('summary','Εργαστήριο παραγωγικών συστημάτων'),\n        E('strong','ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Leontief'),\n        E('p',\n            'Οι πίνακες εισροών-εκροών εισάγονται '+\n            'από τον ερευνητή. Δεν αποτελούν '+\n            'ιστορικά δεδομένα της επιλεγμένης οντότητας.')\n    );\n\n    host.append(box);\n\n    if(base.world!=='historical')return;\n\n    const example={\n        sectors:['Βιομηχανία','Υπηρεσίες'],\n        Z:[[20,10],[30,20]],\n        x:[100,100],\n        y:[70,50],\n        other:[50,70]\n    };\n\n    if(!h63Cache.has(key)){\n\n        if(h63Cache.size>=6)\n            h63Cache.delete(\n                h63Cache.keys().next().value\n            );\n\n        h63Cache.set(key,{\n            table:JSON.stringify(example,null,2),\n            shock:'[10,0]',\n            run:null\n        });\n    }\n\n    const model=h63Cache.get(key);\n\n    const table=E('textarea');\n\n    table.className='h63-table';\n\n    table.value=model.table;\n\n    table.maxLength=20000;\n\n    table.setAttribute(\n        'aria-label','Συνθετικός πίνακας εισροών εκροών'\n    );\n\n    const shock=E('input');\n\n    shock.className='h63-shock';\n\n    shock.value=model.shock;\n\n    shock.maxLength=200;\n\n    shock.setAttribute(\n        'aria-label','Μεταβολή τελικής ζήτησης'\n    );\n\n    const output=E('div',null,'h63-output');\n\n    const history=E('div',null,'h63-history');\n\n    const message=E('p',null,'h63-message');\n\n    message.setAttribute('role','status');\n\n    let serial=0;\n\n    function guard(token){\n\n        if(\n            token!==serial\n            ||!box.isConnected\n            ||!dialog.open\n            ||h54Json(h50Scope(S.get()))!==h54Json(base)\n        )throw Error('Experiment context changed');\n    }\n\n    function invalidate(){\n\n        serial++;\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        model.run=null;\n\n        output.replaceChildren();\n\n        delete box.dataset.fingerprint;\n\n        delete box.dataset.archived;\n\n        box.dataset.ready='false';\n    }\n\n    table.addEventListener('input',invalidate);\n\n    shock.addEventListener('input',invalidate);\n\n    function show(run){\n\n        const t=run.input.table;\n\n        const r=run.result;\n\n        table.value=JSON.stringify(t,null,2);\n\n        shock.value=JSON.stringify(run.parameters.shock);\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        output.replaceChildren();\n\n        box.dataset.ready='true';\n\n        box.dataset.fingerprint=run.fingerprint;\n\n        box.dataset.inputHash=run.input_sha256;\n\n        box.dataset.result=JSON.stringify(r);\n\n        box.dataset.world='synthetic';\n\n        delete box.dataset.archived;\n\n        output.append(\n            E('h4','Αποτελέσματα παραγωγικού σεναρίου'),\n            E('p','Συνολική μεταβολή ακαθάριστης παραγωγής: '+\n                r.total_delta),\n            E('small',\n                'Ακριβείς ρητοί αριθμοί σε κοινή '+\n                'υποθετική νομισματική μονάδα. '+\n                'Δεν πρόκειται για μεταβολή ΑΕΠ.')\n        );\n\n        const scroll=E('div',null,'h63-scroll');\n\n        const grid=E('table');\n\n        const head=E('thead');\n\n        const header=E('tr');\n\n        for(const v of [\n            'Κλάδος',\n            'Αρχική παραγωγή',\n            'Νέα τελική ζήτηση',\n            'Νέα παραγωγή',\n            'Μεταβολή'\n        ]){\n\n            const th=E('th',v);\n\n            th.scope='col';\n\n            header.append(th);\n        }\n\n        head.append(header);\n\n        grid.append(head);\n\n        const body=E('tbody');\n\n        t.sectors.forEach((name,i)=>{\n\n            const tr=E('tr');\n\n            for(const v of [\n                name,\n                t.x[i],\n                r.final_demand[i],\n                r.output[i],\n                r.delta[i]\n            ])tr.append(E('td',String(v)));\n\n            body.append(tr);\n        });\n\n        grid.append(body);\n\n        scroll.append(grid);\n\n        output.append(scroll);\n\n        const coefficients=E('details');\n\n        coefficients.append(\n            E('summary','Τεχνικοί συντελεστές A'),\n            E('pre',JSON.stringify(\n                r.coefficients,null,2\n            ))\n        );\n\n        output.append(\n            coefficients,\n            E('p','Έλεγχος ισοζυγίων: επιτυχής'),\n            E('small',\n                'Σταθεροί τεχνικοί συντελεστές. '+\n                'Δεν μοντελοποιούνται τιμές, '+\n                'περιορισμοί παραγωγής ή υποκατάσταση.'),\n            E('small',\n                'Το other είναι συνθετικό υπόλοιπο '+\n                'λοιπών εισροών, όχι μετρημένη προστιθέμενη αξία.'),\n            E('small','Input SHA-256: '+run.input_sha256),\n            E('small','Experiment SHA-256: '+run.fingerprint),\n            B(\n                'Αρχειοθέτηση πειράματος',\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error('Stale experiment');\n\n                    const token=serial;\n\n                    guard(token);\n\n                    const saved=await h63Save(run);\n\n                    guard(token);\n\n                    box.dataset.archived='true';\n\n                    message.textContent=saved.created\n                        ?'Το πείραμα αποθηκεύτηκε.'\n                        :'Υπάρχει ήδη το ίδιο πείραμα.';\n\n                    await refreshHistory();\n                },\n                'h63-save'\n            ),\n            B(\n                'Εξαγωγή αναπαραγώγιμου πειράματος',\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error('Stale experiment');\n\n                    await h63Verify(run);\n\n                    h60Download(run);\n                },\n                'h63-export'\n            )\n        );\n    }\n\n    async function run(){\n\n        invalidate();\n\n        const token=serial;\n\n        try{\n\n            const result=await h63Experiment(\n                scope,\n                JSON.parse(table.value),\n                JSON.parse(shock.value)\n            );\n\n            guard(token);\n\n            model.run=result;\n\n            show(result);\n\n            message.textContent=\n                'Ο υπολογισμός ολοκληρώθηκε.';\n\n        }catch(e){\n\n            if(token===serial&&box.isConnected)\n                message.textContent=String(e.message||e);\n        }\n    }\n\n    async function refreshHistory(){\n\n        const token=serial;\n\n        const rows=await h60Catalog(scope);\n\n        guard(token);\n\n        history.replaceChildren();\n\n        const select=E('select');\n\n        select.className='h63-history-select';\n\n        select.setAttribute(\n            'aria-label','Συνθετικά παραγωγικά πειράματα'\n        );\n\n        for(const r of rows){\n\n            const o=E(\n                'option',\n                r.saved_at+' · '+r.fingerprint.slice(0,12)\n            );\n\n            o.value=r.fingerprint;\n\n            select.append(o);\n        }\n\n        history.append(\n            E('p','Αποθηκευμένα πειράματα: '+rows.length),\n            select,\n            B(\n                'Επαναφορά πειράματος',\n                async()=>{\n\n                    const r=rows.find(\n                        v=>v.fingerprint===select.value\n                    );\n\n                    if(\n                        !r\n                        ||r.world!=='synthetic'\n                        ||r.scopeKey!==key\n                        ||r.fingerprint!==r.run.fingerprint\n                    )throw Error('Archive identity mismatch');\n\n                    const token=++serial;\n\n                    const restored=await h63Verify(r.run);\n\n                    guard(token);\n\n                    model.run=restored;\n\n                    show(restored);\n\n                    box.dataset.archived='true';\n\n                    message.textContent=\n                        'Το πείραμα επαληθεύτηκε.';\n                },\n                'h63-load'\n            )\n        );\n    }\n\n    box.append(\n        E('h4','Πίνακας παραγωγικών συναλλαγών'),\n        E('p',\n            'Z: ενδιάμεσες συναλλαγές, '+\n            'x: συνολική παραγωγή, '+\n            'y: τελική ζήτηση, other: λοιπές εισροές.'),\n        E('small',\n            'Υποστηρίζονται 2–6 κλάδοι και ακέραιες '+\n            'τιμές στην ίδια νομισματική μονάδα.'),\n        table,\n        E('h4','Μεταβολή τελικής ζήτησης ανά κλάδο'),\n        shock,\n        B(\n            'Εκτέλεση μοντέλου Leontief',\n            run,\n            'h63-run'\n        ),\n        B(\n            'Επαναφορά αρχικού παραδείγματος',\n            ()=>{\n                table.value=JSON.stringify(example,null,2);\n                shock.value='[10,0]';\n                invalidate();\n            }\n        ),\n        B(\n            'Ιστορικό παραγωγικών πειραμάτων',\n            refreshHistory,\n            'h63-history-button'\n        ),\n        message,output,history\n    );\n\n    if(model.run)show(model.run);\n}\n\n"

CSS='\n\n/* ATLAS 6.0D */\n\n.h63-panel{\n    padding:20px;\n    margin:24px 0;\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-left:5px solid #ab763b;\n    border-radius:8px;\n    overflow-wrap:anywhere;\n}\n\n.h63-panel>summary{\n    font:26px Georgia,serif;\n    color:#185a4c;\n    padding:12px 0;\n    cursor:pointer;\n}\n\n.h63-panel>strong{\n    display:block;\n    padding:12px;\n    background:#fff3dc;\n}\n\n.h63-table{\n    width:100%;\n    box-sizing:border-box;\n    min-height:300px;\n    font:13px monospace;\n}\n\n.h63-shock{\n    display:block;\n    width:100%;\n    box-sizing:border-box;\n    margin:12px 0;\n}\n\n.h63-scroll{\n    overflow:auto;\n    max-width:100%;\n}\n\n.h63-scroll table{\n    border-collapse:collapse;\n    width:100%;\n}\n\n.h63-scroll td,.h63-scroll th{\n    border-bottom:1px solid #d6ded5;\n    padding:12px;\n    text-align:left;\n}\n\n.h63-scroll th{\n    background:#f4f4ee;\n}\n\n.h63-panel small{\n    display:block;\n    margin:10px 0;\n    line-height:1.6;\n}\n\n.h63-panel button{\n    margin:6px 3px;\n    max-width:100%;\n    white-space:normal;\n}\n\n.h63-panel pre{\n    white-space:pre-wrap;\n    overflow-wrap:anywhere;\n}\n\n.h63-panel :focus-visible{\n    outline:3px solid #185a4c;\n    outline-offset:3px;\n}\n\n'

TEST="\n\nconst assert=require('node:assert/strict');\n\nconst crypto=require('node:crypto').webcrypto;\n\n(async()=>{\n\n    const t={\n        sectors:['A','B'],\n        Z:[[20,10],[30,20]],\n        x:[100,100],\n        y:[70,50],\n        other:[50,70]\n    };\n\n    const r=h63Solve(t,[10,0]);\n\n    assert.deepEqual(r.output,['6900/61','6400/61']);\n    assert.deepEqual(r.delta,['800/61','300/61']);\n    assert.equal(r.total_delta,'1100/61');\n\n    assert.deepEqual(\n        h63Solve(t,[0,0]).output,['100','100']\n    );\n\n    assert.deepEqual(\n        h63Solve(t,[-70,-50]).output,['0','0']\n    );\n\n    assert.throws(\n        ()=>h63Solve({...t,y:[71,50]},[0,0])\n    );\n\n    assert.throws(\n        ()=>h63Solve({...t,other:[49,70]},[0,0])\n    );\n\n    assert.throws(()=>h63Solve(t,[-71,0]));\n\n    assert.throws(\n        ()=>h63Solve({...t,other:[0,70]},[0,0])\n    );\n\n    assert.throws(\n        ()=>h63Solve({...t,sectors:['A','A']},[0,0])\n    );\n\n    assert.throws(()=>h63Solve(t,[0.5,0]));\n\n    const scope={\n        world:'synthetic',\n        method:'6.0D',\n        context:{world:'historical',id:'a'}\n    };\n\n    const a=await h63Experiment(scope,t,[10,0]);\n\n    assert.deepEqual(await h63Verify(a),a);\n\n    await assert.rejects(h63Verify({...a,result:{}}));\n\n    await assert.rejects(\n        h63Experiment(\n            {...scope,world:'historical'},t,[10,0]\n        )\n    );\n\n    assert.equal(\n        (await h63Experiment(scope,t,[0,0])).input_sha256,\n        a.input_sha256\n    );\n\n    console.log('INPUT OUTPUT CORE: 15/15 PASS');\n\n})().catch(e=>{\n    console.error(e);\n    process.exitCode=1;\n});\n\n"

def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('60c')

    parent=manifest('60b')

    assert base['version']=='6.0C'

    assert parent['version']=='6.0B'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({
        'web/app.js':
            'a72661e4675e3adc69a86a871297346080d3109023c115d056602a2373887dac',
        'web/style.css':
            'f2b3824bdba285a47bbe2d42014aa78e1603dbb23ddae707742e7d72856789b7'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(
        'atlas60c_permanent',
        ROOT/'qa'/'atlas60c_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED 6.0C BASELINE: PASS')

    return old,chain[0],chain,base


def qa_parts(chain):

    return chain[0].qa_parts(chain[2])



def independent(table,shock):

    from fractions import Fraction as F
    from itertools import permutations

    z,x,y=table['Z'],table['x'],table['y']

    n=len(x)

    a=[
        [F(z[i][j],x[j]) for j in range(n)]
        for i in range(n)
    ]

    b=[
        [F(i==j)-a[i][j] for j in range(n)]
        for i in range(n)
    ]

    def determinant(m):

        total=F(0)

        for p in permutations(range(n)):

            sign=(-1)**sum(
                p[i]>p[j]
                for i in range(n)
                for j in range(i+1,n)
            )

            v=F(sign)

            for i,j in enumerate(p):
                v*=m[i][j]

            total+=v

        return total

    final=[y[i]+shock[i] for i in range(n)]

    det=determinant(b)

    assert det

    out=[]

    for k in range(n):

        m=[
            [
                F(final[i]) if j==k else b[i][j]
                for j in range(n)
            ]
            for i in range(n)
        ]

        out.append(determinant(m)/det)

    delta=[v-x[i] for i,v in enumerate(out)]

    return dict(
        coefficients=[
            [str(v) for v in r] for r in a
        ],
        final_demand=final,
        output=list(map(str,out)),
        delta=list(map(str,delta)),
        total_delta=str(sum(delta)),
        balance_verified=True
    )



def patch_js(source):

    a=source.index('async function h62Save(run){')

    b=source.index('const h62Cache',a)

    archive=source[a:b].replace(
        'h62Save','h63Save'
    ).replace(
        'h62Verify','h63Verify'
    )

    js=JS.replace(
        '/* REUSE_CERTIFIED_ARCHIVE */',
        archive
    )

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(
        anchor,js+'\n'+anchor,1
    )

    anchor='h62Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(
        anchor,
        anchor+'\n    h63Panel(box,d,s);',
        1
    )

    return source[:a]+section+source[b:]



def core_qa(source,backup,node):

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    core=(
        source[a:b]
        +"const h54Json=x=>JSON.stringify(h50Canonical(x));\n"
        +JS[:JS.index('/* REUSE_CERTIFIED_ARCHIVE */')]
    )

    test=backup/'test60d.js'

    test.write_text(core+'\n'+TEST,encoding='utf-8')

    subprocess.run([node,str(test)],check=True)

    cases=[]

    for n in range(2,7):

        x=[100+10*i for i in range(n)]

        z=[
            [1+(i*3+j*2)%7 for j in range(n)]
            for i in range(n)
        ]

        y=[x[i]-sum(z[i]) for i in range(n)]

        other=[
            x[j]-sum(r[j] for r in z)
            for j in range(n)
        ]

        t=dict(
            sectors=[str(i) for i in range(n)],
            Z=z,x=x,y=y,other=other
        )

        for d in (
            [0]*n,
            [10 if i%2==0 else -5 for i in range(n)],
            [-v for v in y]
        ):

            cases.append(dict(
                table=t,
                shock=d,
                expected=independent(t,d)
            ))

    script=core+"""
const assert=require('node:assert/strict');

const cases="""+json.dumps(cases)+""";

for(const c of cases)
    assert.deepEqual(
        h63Solve(c.table,c.shock),
        c.expected
    );

console.log(
    'INDEPENDENT INPUT OUTPUT SCENARIOS:',
    cases.length+'/'+cases.length,'PASS'
);
"""

    test2=backup/'independent60d.js'

    test2.write_text(script,encoding='utf-8')

    subprocess.run([node,str(test2)],check=True)



def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def run60d(c):

        if FULL:
            prior(c)

        started=time.perf_counter()

        print('=== ATLAS 6.0D TARGETED BROWSER QA ===')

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
            'INPUT OUTPUT ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h63-panel')",
            'INPUT OUTPUT WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        c.ev(
            "document.querySelector('.h63-panel').open=true;true"
        )

        table=c.ev(
            "JSON.parse(document.querySelector('.h63-table').value)"
        )



        requests=len(c.responses)

        assert c.ev("""
            (()=>{

                const k='__atlas60dRequestProbe';

                if(window[k])
                    throw Error('QA probe already active');

                const F=window.fetch;

                const P=XMLHttpRequest.prototype;

                const O=P.open;

                const X=P.send;

                const urls=new WeakMap();

                const calls=[];

                const start=performance.now();

                const f=function(input){

                    calls.push({

                        type:'fetch',

                        url:String(input?.url??input)
                    });

                    return Reflect.apply(
                        F,this,arguments
                    );
                };

                const o=function(method,url){

                    urls.set(this,String(url));

                    return Reflect.apply(
                        O,this,arguments
                    );
                };

                const x=function(){

                    calls.push({

                        type:'xhr',

                        url:urls.get(this)||'(unknown)'
                    });

                    return Reflect.apply(
                        X,this,arguments
                    );
                };

                window.fetch=f;

                P.open=o;

                P.send=x;

                if(
                    window.fetch!==f
                    ||P.open!==o
                    ||P.send!==x
                )throw Error('Probe not installed');

                window[k]={

                    F,P,O,X,f,o,x,calls,start
                };

                return true;

            })()
        """)

        def summary():

            return c.ev("""
                (()=>{

                    const e=document.querySelector('.h63-panel');

                    return {
                        fingerprint:e.dataset.fingerprint,
                        inputHash:e.dataset.inputHash,
                        world:e.dataset.world,
                        result:JSON.parse(e.dataset.result)
                    };
                })()
            """)

        q.click(c,'.h63-run')

        q.wait(
            c,
            "document.querySelector('.h63-panel')"
            "?.dataset.ready==='true'",
            'LEONTIEF EXPERIMENT'
        )

        first=summary()

        assert first['world']=='synthetic'

        assert first['result']==independent(table,[10,0])

        assert c.ev('AGUX.state()')==state

        print('INDEPENDENT LEONTIEF SOLUTION: PASS')

        c.ev("""
            (()=>{

                const e=document.querySelector('.h63-shock');

                e.value='[20,-5]';

                e.dispatchEvent(new Event('input'));

                return true;
            })()
        """)

        assert not c.ev(
            "!!document.querySelector('.h63-export')"
        )

        q.click(c,'.h63-run')

        q.wait(
            c,
            "document.querySelector('.h63-panel')"
            "?.dataset.ready==='true'",
            'DEMAND SHOCK RECOMPUTATION'
        )

        final=summary()

        assert final['inputHash']==first['inputHash']

        assert final['fingerprint']!=first['fingerprint']

        assert final['result']==independent(table,[20,-5])



        probe=c.ev("""
            (()=>{

                const k='__atlas60dRequestProbe';

                const p=window[k];

                if(!p)
                    throw Error('Missing QA probe');

                const installed=

                    window.fetch===p.f

                    &&p.P.open===p.o

                    &&p.P.send===p.x;

                window.fetch=p.F;

                p.P.open=p.O;

                p.P.send=p.X;

                delete window[k];

                const apiEntries=performance

                    .getEntriesByType('resource')

                    .filter(e=>{

                        if(
                            e.startTime<p.start
                            ||![
                                'fetch',
                                'xmlhttprequest'
                            ].includes(e.initiatorType)
                        )return false;

                        const u=new URL(
                            e.name,location.href
                        );

                        return u.origin===location.origin

                            &&(
                                u.pathname==='/api'

                                ||u.pathname.startsWith(
                                    '/api/'
                                )
                            );
                    })

                    .map(e=>({

                        url:e.name,

                        start:e.startTime
                    }));

                return {

                    installed,

                    calls:p.calls,

                    apiEntries
                };

            })()
        """)

        print(
            'RESPONSE COUNTER DELTA (DIAGNOSTIC):',
            len(c.responses)-requests
        )

        print(
            'NEW REQUEST INITIATIONS:',
            json.dumps(probe['calls'])
        )

        print(
            'NEW API RESOURCE ENTRIES:',
            json.dumps(probe['apiEntries'])
        )

        assert probe['installed'],(
            'Request probe integrity failure'
        )

        assert probe['calls']==[],(
            'Unexpected new network requests',
            probe['calls']
        )

        assert probe['apiEntries']==[],(
            'Unexpected new API resource requests',
            probe['apiEntries']
        )

        print('REQUEST INITIATION PROBE: PASS')

        print('PARAMETER CHANGE API CALLS: 0')

        print('STALE EXPORT INVALIDATION: PASS')

        q.click(c,'.h63-save')

        q.wait(
            c,
            "document.querySelector('.h63-panel')"
            "?.dataset.archived==='true'",
            'INPUT OUTPUT ARCHIVE'
        )

        q.click(c,'.h63-save')

        q.wait(
            c,
            "document.querySelector('.h63-message')"
            "?.innerText.includes('Υπάρχει ήδη')",
            'INPUT OUTPUT DEDUPLICATION'
        )

        for mode in ('profile','canvas','desk'):

            q.click(c,'.ux01-modes [data-mode='+mode+']')

            q.wait(
                c,
                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+json.dumps(mode),
                'INPUT OUTPUT CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(state,mode=mode)

        assert summary()==final

        q.click(c,'.ux01-close')

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?inputoutput60d=1'}
        )

        q.wait(
            c,
            "document.readyState==='complete'"
            "&&!!document.querySelector('.ux06-resume')"
            "&&!document.querySelector('.ux06-resume').disabled",
            'INPUT OUTPUT RESUME'
        )

        q.click(c,'.ux06-resume')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h63-panel')",
            'INPUT OUTPUT AFTER RELOAD'
        )

        c.ev(
            "document.querySelector('.h63-panel').open=true;true"
        )

        q.click(c,'.h63-history-button')

        q.wait(
            c,
            "document.querySelectorAll("
            "'.h63-history-select option').length===1",
            'PERSISTENT INPUT OUTPUT CATALOG'
        )

        q.click(c,'.h63-load')

        q.wait(
            c,
            "document.querySelector('.h63-panel')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.h63-panel')"
            ".dataset.archived==='true'",
            'REVALIDATED INPUT OUTPUT EXPERIMENT'
        )

        assert summary()==final

        assert c.ev('AGUX.state()')==state

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses if x['status']>=400
        ],c.responses

        print('EXACT EXPERIMENT RESTORE: PASS')

        print('SYNTHETIC WORLD ISOLATION: PASS')

        print('EXPERIMENT SHA256:',final['fingerprint'])

        q.click(c,'.ux01-close')

        print(
            'NEW BROWSER QA SECONDS:',
            round(time.perf_counter()-started,2)
        )

        print('ATLAS 6.0D BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60d



def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('60d')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE 6.0D QA: PASS')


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

    affected={'stats','ux04_0','ux03b_0'}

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

    candidate=backup/'candidate60d.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlas60d_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60d_manifest.json'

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
            version='6.0D',
            previous_version='6.0C',
            design_contract_sha256=CONTRACT_SHA,
            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in originals
            },
            database_hashes=base['database_hashes'],
            qa_profile='full' if FULL else 'targeted',
            regression_modules=sorted(tests),
            full_cumulative_browser_regression=FULL,
            smart_qa_policy_version=3,
            synthetic_input_output_model=True,
            exact_rational_leontief_solver=True,
            row_column_balance_validation=True,
            productive_matrix_sufficient_condition=True,
            independent_cramer_validation=True,
            independent_scenario_count=15,
            editable_synthetic_tables=True,
            demand_shock_experiments=True,
            persistent_synthetic_archive=True,
            archive_reproduction_after_reload=True,
            historical_input_output_dataset=False,
            import_and_tax_decomposition=False,
            capacity_constraints=False,
            price_model=False,
            gdp_estimation=False,
            causal_identification=False,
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

        print('CERTIFIED 6.0C RESTORED: PASS')

        raise



    print('ATLAS 6.0D: CERTIFIED')
    print('CERTIFICATION PROFILE:', 'FULL' if FULL else 'TARGETED')
    print('EXACT INPUT OUTPUT SOLVER: ENABLED')
    print('PRODUCTION BALANCE VALIDATION: ENABLED')
    print('PARAMETRIC DEMAND SHOCKS: ENABLED')
    print('INDEPENDENT CRAMER VALIDATION: PASS')
    print('SYNTHETIC EXPERIMENT ARCHIVES: ENABLED')
    print('HISTORICAL INPUT OUTPUT DATASETS: NOT INTEGRATED')
    print('SMART QA V3: ENABLED')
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