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

JS='\n\n/* ATLAS 6.0E MACROECONOMIC LABORATORY */\n\nfunction h64Solve(t,shock){\n\n    const {\n        metric,currency,unit,perimeter,\n        vintage,deflator_definition,rows\n    }=t;\n\n    if(\n        ![\'GDP\',\'wages\',\'production_value\'].includes(metric)\n        ||![\'GRD\',\'EUR\',\'USD\'].includes(currency)\n        ||![\n            unit,perimeter,vintage,deflator_definition\n        ].every(v=>\n            typeof v===\'string\'\n            &&v.trim()\n            &&v.length<=120\n        )\n        ||!Array.isArray(rows)\n        ||rows.length<2||rows.length>100\n        ||!Array.isArray(shock)\n        ||shock.length!==2\n        ||!shock.every(v=>\n            Number.isSafeInteger(v)\n            &&v>=-9999&&v<=10000\n        )\n    )throw Error(\'Invalid macro definition\');\n\n    const positive=v=>\n        v===null\n        ||(\n            Number.isSafeInteger(v)\n            &&v>=1&&v<=1e9\n        );\n\n    for(let i=0;i<rows.length;i++){\n\n        const r=rows[i];\n\n        if(\n            !r\n            ||!Number.isInteger(r.year)\n            ||r.year<1800||r.year>2100\n            ||(i&&r.year<=rows[i-1].year)\n            ||!positive(r.nominal)\n            ||!positive(r.deflator)\n        )throw Error(\n            \'Invalid observation or chronology\'\n        );\n    }\n\n    function F(a,b=1n){\n\n        a=BigInt(a);\n        b=BigInt(b);\n\n        if(!b)throw Error(\'Zero denominator\');\n\n        if(b<0n){a=-a;b=-b;}\n\n        let x=a<0n?-a:a,y=b;\n\n        while(y)[x,y]=[y,x%y];\n\n        return [a/x,b/x];\n    }\n\n    const mul=(a,b)=>F(\n        a[0]*b[0],a[1]*b[1]\n    );\n\n    const div=(a,b)=>F(\n        a[0]*b[1],a[1]*b[0]\n    );\n\n    const sub=(a,b)=>F(\n        a[0]*b[1]-b[0]*a[1],a[1]*b[1]\n    );\n\n    const str=a=>\n        a===null?null:\n        a[1]===1n?String(a[0]):\n        a[0]+\'/\'+a[1];\n\n    const growth=(a,b)=>\n        a&&b\n        ?mul(sub(div(a,b),F(1)),F(100))\n        :null;\n\n    function calc(scenario){\n\n        let previous=null,py=null,first=null;\n\n        const series=rows.map((r,i)=>{\n\n            let n=r.nominal===null\n                ?null:F(r.nominal);\n\n            let p=r.deflator===null\n                ?null:F(r.deflator);\n\n            if(scenario&&i===rows.length-1){\n\n                if(n)n=mul(\n                    n,F(10000+shock[0],10000)\n                );\n\n                if(p)p=mul(\n                    p,F(10000+shock[1],10000)\n                );\n            }\n\n            const real=n&&p\n                ?div(mul(n,F(100)),p)\n                :null;\n\n            if(i===0)first=real;\n\n            const out={\n\n                year:r.year,\n\n                nominal:str(n),\n\n                deflator:str(p),\n\n                real:str(real),\n\n                real_index:str(\n                    real&&first\n                    ?mul(div(real,first),F(100))\n                    :null\n                ),\n\n                yoy_real_pct:str(\n                    py===r.year-1\n                    ?growth(real,previous)\n                    :null\n                )\n            };\n\n            previous=real;\n\n            py=r.year;\n\n            return out;\n        });\n\n        const years=\n            rows.at(-1).year-rows[0].year;\n\n        let cagr_bps=null;\n\n        if(first&&previous){\n\n            const [a,b]=div(previous,first);\n\n            const k=BigInt(years);\n\n            const scale=10000n;\n\n            const le=v=>\n                v**k*b<=a*scale**k;\n\n            let lo=0n,hi=scale;\n\n            while(le(hi))hi*=2n;\n\n            while(hi-lo>1n){\n\n                const mid=(lo+hi)/2n;\n\n                if(le(mid))lo=mid;\n                else hi=mid;\n            }\n\n            if(\n                (2n*lo+1n)**k*b\n                <=a*(2n*scale)**k\n            )lo++;\n\n            cagr_bps=String(lo-scale);\n        }\n\n        return {\n\n            series,\n\n            years,\n\n            period_real_growth_pct:str(\n                growth(previous,first)\n            ),\n\n            cagr_bps,\n\n            missing_real:series.filter(\n                r=>r.real===null\n            ).length,\n\n            missing_calendar_years:\n                years+1-series.length\n        };\n    }\n\n    return {\n        baseline:calc(false),\n        scenario:calc(true)\n    };\n}\n\n\nasync function h64Experiment(scope,table,shock){\n\n    if(\n        scope.world!==\'synthetic\'\n        ||scope.method!==\'6.0E\'\n        ||scope.context?.world!==\'historical\'\n    )throw Error(\'Synthetic scope required\');\n\n    const input={scope,table};\n\n    const run={\n\n        method:\'6.0E-macro-deflation-v1\',\n\n        world:\'synthetic\',\n\n        input,\n\n        input_sha256:await h50Hash(input),\n\n        parameters:{\n            shock,\n            seed:null\n        },\n\n        result:h64Solve(table,shock),\n\n        assumptions:[\n\n            \'All observations have a common declared metric, currency, unit, perimeter, vintage and price-index definition.\',\n\n            \'Deflator is a price index with a base value of 100.\',\n\n            \'The two shocks change only the final observation: nominal amount and deflator in basis points.\',\n\n            \'Missing observations are preserved. No interpolation or cross-currency conversion.\',\n\n            \'CAGR is rounded to the nearest basis point, with ties toward positive infinity.\',\n\n            \'Inputs are researcher-entered synthetic data, not verified historical observations.\'\n        ],\n\n        historical_verification:false,\n\n        automatic_claim_creation:false\n    };\n\n    return {\n\n        ...run,\n\n        fingerprint:await h50Hash(run)\n    };\n}\n\n\nasync function h64Verify(run){\n\n    if(\n        run.world!==\'synthetic\'\n        ||run.method!==\'6.0E-macro-deflation-v1\'\n        ||h54Json(\n            await h64Experiment(\n                run.input.scope,\n                run.input.table,\n                run.parameters.shock\n            )\n        )!==h54Json(run)\n    )throw Error(\'Experiment integrity mismatch\');\n\n    return run;\n}\n\n\n/* REUSE_CERTIFIED_ARCHIVE */\n\nconst h64Cache=new Map();\n\nfunction h64Panel(host,d,s){\n\n    const base=h50Scope(s);\n\n    const scope={\n        world:\'synthetic\',\n        method:\'6.0E\',\n        context:base\n    };\n\n    const key=h54Json(scope);\n\n    const box=E(\'details\',null,\'h64-panel\');\n\n    box.append(\n        E(\'summary\',\'Μακροοικονομικό εργαστήριο\'),\n        E(\'strong\',\'ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Μακροοικονομία\'),\n        E(\'p\',\n            \'Οι μακροοικονομικές χρονοσειρές εισάγονται \'+\n            \'από τον ερευνητή. Δεν αποτελούν \'+\n            \'ιστορικά δεδομένα της επιλεγμένης οντότητας.\')\n    );\n\n    host.append(box);\n\n    if(base.world!==\'historical\')return;\n\n    const example={"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic economy", "vintage": "demo-v1", "deflator_definition": "synthetic index, base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]};\n\n    if(!h64Cache.has(key)){\n\n        if(h64Cache.size>=6)\n            h64Cache.delete(\n                h64Cache.keys().next().value\n            );\n\n        h64Cache.set(key,{\n            table:JSON.stringify(example,null,2),\n            shock:\'[10,0]\',\n            run:null\n        });\n    }\n\n    const model=h64Cache.get(key);\n\n    const table=E(\'textarea\');\n\n    table.className=\'h64-table\';\n\n    table.value=model.table;\n\n    table.maxLength=20000;\n\n    table.setAttribute(\n        \'aria-label\',\'Συνθετική μακροοικονομική χρονοσειρά\'\n    );\n\n    const shock=E(\'input\');\n\n    shock.className=\'h64-shock\';\n\n    shock.value=model.shock;\n\n    shock.maxLength=200;\n\n    shock.setAttribute(\n        \'aria-label\',\'Μεταβολή ονομαστικού μεγέθους και τιμών\'\n    );\n\n    const output=E(\'div\',null,\'h64-output\');\n\n    const history=E(\'div\',null,\'h64-history\');\n\n    const message=E(\'p\',null,\'h64-message\');\n\n    message.setAttribute(\'role\',\'status\');\n\n    let serial=0;\n\n    function guard(token){\n\n        if(\n            token!==serial\n            ||!box.isConnected\n            ||!dialog.open\n            ||h54Json(h50Scope(S.get()))!==h54Json(base)\n        )throw Error(\'Experiment context changed\');\n    }\n\n    function invalidate(){\n\n        serial++;\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        model.run=null;\n\n        output.replaceChildren();\n\n        delete box.dataset.fingerprint;\n\n        delete box.dataset.archived;\n\n        box.dataset.ready=\'false\';\n    }\n\n    table.addEventListener(\'input\',invalidate);\n\n    shock.addEventListener(\'input\',invalidate);\n\n\n\n    function show(run){\n\n        const t=run.input.table;\n\n        const r=run.result;\n\n        table.value=JSON.stringify(t,null,2);\n\n        shock.value=JSON.stringify(\n            run.parameters.shock\n        );\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        output.replaceChildren();\n\n        box.dataset.ready=\'true\';\n\n        box.dataset.fingerprint=run.fingerprint;\n\n        box.dataset.inputHash=run.input_sha256;\n\n        box.dataset.result=JSON.stringify(r);\n\n        box.dataset.world=\'synthetic\';\n\n        delete box.dataset.archived;\n\n        const fmt=v=>{\n\n            if(v===null)return \'Άγνωστο\';\n\n            const [n,d=\'1\']=String(v).split(\'/\');\n\n            const x=Number(n)/Number(d);\n\n            return Number.isFinite(x)\n                ?x.toLocaleString(\'el-GR\',{\n                    maximumFractionDigits:4\n                })\n                :String(v);\n        };\n\n        output.append(\n\n            E(\'h4\',\'Αποτελέσματα μακροοικονομικής ανάλυσης\'),\n\n            E(\'p\',\n                t.metric+\' · \'+t.currency+\' · \'+t.unit),\n\n            E(\'p\',\n                t.perimeter+\' · \'+t.vintage),\n\n            E(\'small\',t.deflator_definition),\n\n            E(\'small\',\n                \'Πραγματικό μέγεθος = ονομαστικό × 100 / δείκτη τιμών.\')\n        );\n\n        for(const [label,data] of [\n\n            [\'Αρχικό συνθετικό σενάριο\',r.baseline],\n\n            [\'Τροποποιημένο συνθετικό σενάριο\',r.scenario]\n        ]){\n\n            const section=E(\'section\');\n\n            section.append(\n\n                E(\'h4\',label),\n\n                E(\'p\',\n                    \'Συνολική πραγματική μεταβολή: \'+\n                    fmt(data.period_real_growth_pct)+\n                    (data.period_real_growth_pct===null?\'\':\'%\')),\n\n                E(\'p\',\n                    \'CAGR: \'+\n                    (\n                        data.cagr_bps===null\n                        ?\'Άγνωστο\'\n                        :fmt(data.cagr_bps+\'/100\')+\'%\'\n                    )),\n\n                E(\'p\',\n                    \'Ελλιπείς παρατηρήσεις: \'+\n                    data.missing_real+\n                    \' · Μη καταγεγραμμένα ημερολογιακά έτη: \'+\n                    data.missing_calendar_years)\n            );\n\n            const scroll=E(\'div\',null,\'h64-scroll\');\n\n            const grid=E(\'table\');\n\n            const head=E(\'thead\');\n\n            const header=E(\'tr\');\n\n            for(const name of [\n\n                \'Έτος\',\n\n                \'Ονομαστικό\',\n\n                \'Δείκτης τιμών\',\n\n                \'Πραγματικό\',\n\n                \'Δείκτης πραγματικού\',\n\n                \'Ετήσια μεταβολή %\'\n            ]){\n\n                const th=E(\'th\',name);\n\n                th.scope=\'col\';\n\n                header.append(th);\n            }\n\n            head.append(header);\n\n            grid.append(head);\n\n            const body=E(\'tbody\');\n\n            for(const row of data.series){\n\n                const tr=E(\'tr\');\n\n                for(const field of [\n\n                    \'year\',\n\n                    \'nominal\',\n\n                    \'deflator\',\n\n                    \'real\',\n\n                    \'real_index\',\n\n                    \'yoy_real_pct\'\n                ]){\n\n                    const td=E(\'td\',fmt(row[field]));\n\n                    td.title=String(\n                        row[field]??\'missing\'\n                    );\n\n                    tr.append(td);\n                }\n\n                body.append(tr);\n            }\n\n            grid.append(body);\n\n            scroll.append(grid);\n\n            section.append(scroll);\n\n            output.append(section);\n        }\n\n        output.append(\n\n            E(\'small\',\n                \'Οι ετήσιες μεταβολές δεν γεφυρώνουν χρονικά κενά.\'),\n\n            E(\'small\',\n                \'Ο CAGR χρησιμοποιεί τα δύο ακραία έτη και την πραγματική χρονική διάρκειά τους.\'),\n\n            E(\'small\',\n                \'Δεν γίνεται παρεμβολή, μετατροπή νομισμάτων, εκτίμηση PPP ή αιτιώδης εξαγωγή συμπερασμάτων.\'),\n\n            E(\'small\',\n                \'Οι αλλαγές αφορούν μόνο την τελευταία παρατήρηση. 100 bps = 1%.\'),\n\n            E(\'small\',\n                \'Τα αποτελέσματα είναι συνθετικά, όχι επιβεβαιωμένα ιστορικά στοιχεία.\'),\n\n            E(\'small\',\'Input SHA-256: \'+run.input_sha256),\n\n            E(\'small\',\'Experiment SHA-256: \'+run.fingerprint),\n\n            B(\n\n                \'Αρχειοθέτηση πειράματος\',\n\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error(\'Stale experiment\');\n\n                    const token=serial;\n\n                    guard(token);\n\n                    const saved=await h64Save(run);\n\n                    guard(token);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=saved.created\n                        ?\'Το πείραμα αποθηκεύτηκε.\'\n                        :\'Υπάρχει ήδη το ίδιο πείραμα.\';\n\n                    await refreshHistory();\n                },\n\n                \'h64-save\'\n            ),\n\n            B(\n\n                \'Εξαγωγή αναπαραγώγιμου πειράματος\',\n\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error(\'Stale experiment\');\n\n                    await h64Verify(run);\n\n                    h60Download(run);\n                },\n\n                \'h64-export\'\n            )\n        );\n    }\n\n\n    async function run(){\n\n        invalidate();\n\n        const token=serial;\n\n        try{\n\n            const result=await h64Experiment(\n                scope,\n                JSON.parse(table.value),\n                JSON.parse(shock.value)\n            );\n\n            guard(token);\n\n            model.run=result;\n\n            show(result);\n\n            message.textContent=\n                \'Ο υπολογισμός ολοκληρώθηκε.\';\n\n        }catch(e){\n\n            if(token===serial&&box.isConnected)\n                message.textContent=String(e.message||e);\n        }\n    }\n\n    async function refreshHistory(){\n\n        const token=serial;\n\n        const rows=await h60Catalog(scope);\n\n        guard(token);\n\n        history.replaceChildren();\n\n        const select=E(\'select\');\n\n        select.className=\'h64-history-select\';\n\n        select.setAttribute(\n            \'aria-label\',\'Συνθετικά μακροοικονομικά πειράματα\'\n        );\n\n        for(const r of rows){\n\n            const o=E(\n                \'option\',\n                r.saved_at+\' · \'+r.fingerprint.slice(0,12)\n            );\n\n            o.value=r.fingerprint;\n\n            select.append(o);\n        }\n\n        history.append(\n            E(\'p\',\'Αποθηκευμένα πειράματα: \'+rows.length),\n            select,\n            B(\n                \'Επαναφορά πειράματος\',\n                async()=>{\n\n                    const r=rows.find(\n                        v=>v.fingerprint===select.value\n                    );\n\n                    if(\n                        !r\n                        ||r.world!==\'synthetic\'\n                        ||r.scopeKey!==key\n                        ||r.fingerprint!==r.run.fingerprint\n                    )throw Error(\'Archive identity mismatch\');\n\n                    const token=++serial;\n\n                    const restored=await h64Verify(r.run);\n\n                    guard(token);\n\n                    model.run=restored;\n\n                    show(restored);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=\n                        \'Το πείραμα επαληθεύτηκε.\';\n                },\n                \'h64-load\'\n            )\n        );\n    }\n\n    box.append(\n        E(\'h4\',\'Ονομαστική χρονοσειρά και δείκτης τιμών\'),\n        E(\'p\',\n            \'nominal: ονομαστικό μέγεθος, \'+\n            \'deflator: δείκτης τιμών με βάση 100, \'+\n            \'null: άγνωστη παρατήρηση.\'),\n        E(\'small\',\n            \'Υποστηρίζονται 2–100 χρονολογημένες \'+\n            \'παρατηρήσεις σε κοινό ορισμό και μονάδα.\'),\n        table,\n        E(\'h4\',\'Σενάριο τελευταίου έτους [ονομαστικό bps, τιμές bps]\'),\n        shock,\n        B(\n            \'Εκτέλεση μακροοικονομικού πειράματος\',\n            run,\n            \'h64-run\'\n        ),\n        B(\n            \'Επαναφορά αρχικού παραδείγματος\',\n            ()=>{\n                table.value=JSON.stringify(example,null,2);\n                shock.value=\'[10,0]\';\n                invalidate();\n            }\n        ),\n        B(\n            \'Ιστορικό μακροοικονομικών πειραμάτων\',\n            refreshHistory,\n            \'h64-history-button\'\n        ),\n        message,output,history\n    );\n\n    if(model.run)show(model.run);\n}\n\n'

CSS='\n\n/* ATLAS 6.0E */\n\n.h64-panel{\n    padding:20px;\n    margin:24px 0;\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-left:5px solid #ab763b;\n    border-radius:8px;\n    overflow-wrap:anywhere;\n}\n\n.h64-panel>summary{\n    font:26px Georgia,serif;\n    color:#185a4c;\n    padding:12px 0;\n    cursor:pointer;\n}\n\n.h64-panel>strong{\n    display:block;\n    padding:12px;\n    background:#fff3dc;\n}\n\n.h64-table{\n    width:100%;\n    box-sizing:border-box;\n    min-height:300px;\n    font:13px monospace;\n}\n\n.h64-shock{\n    display:block;\n    width:100%;\n    box-sizing:border-box;\n    margin:12px 0;\n}\n\n.h64-scroll{\n    overflow:auto;\n    max-width:100%;\n}\n\n.h64-scroll table{\n    border-collapse:collapse;\n    width:100%;\n}\n\n.h64-scroll td,.h64-scroll th{\n    border-bottom:1px solid #d6ded5;\n    padding:12px;\n    text-align:left;\n}\n\n.h64-scroll th{\n    background:#f4f4ee;\n}\n\n.h64-panel small{\n    display:block;\n    margin:10px 0;\n    line-height:1.6;\n}\n\n.h64-panel button{\n    margin:6px 3px;\n    max-width:100%;\n    white-space:normal;\n}\n\n.h64-panel pre{\n    white-space:pre-wrap;\n    overflow-wrap:anywhere;\n}\n\n.h64-panel :focus-visible{\n    outline:3px solid #185a4c;\n    outline-offset:3px;\n}\n\n\n\n.h64-output section{\n    padding:14px;\n    margin:14px 0;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n}\n\n.h64-scroll td{\n    white-space:nowrap;\n}\n\n'

TEST='\n\nconst assert=require(\'node:assert/strict\');\n\nconst crypto=require(\'node:crypto\').webcrypto;\n\n(async()=>{\n\n    const t={"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic economy", "vintage": "demo-v1", "deflator_definition": "synthetic index, base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]};\n\n    const r=h64Solve(t,[0,0]);\n\n    assert.equal(r.baseline.series[1].real,\'1100\');\n\n    assert.equal(\n        r.baseline.series[1].yoy_real_pct,\'10\'\n    );\n\n    assert.equal(\n        r.baseline.series[2].yoy_real_pct,null\n    );\n\n    assert.equal(r.baseline.series[2].real,\'1220\');\n\n    assert.equal(\n        r.baseline.missing_calendar_years,1\n    );\n\n    assert.equal(\n        r.baseline.period_real_growth_pct,\'22\'\n    );\n\n    assert.equal(r.baseline.cagr_bps,\'685\');\n\n    assert.deepEqual(r.baseline,r.scenario);\n\n    assert.equal(\n        h64Solve(t,[1000,0])\n        .scenario.series[2].real,\n        \'1342\'\n    );\n\n    assert.equal(\n        h64Solve(t,[0,1000])\n        .scenario.series[2].real,\n        \'12200/11\'\n    );\n\n    assert.equal(\n\n        h64Solve({\n\n            ...t,\n\n            rows:[\n                t.rows[0],\n\n                {...t.rows[1],nominal:null},\n\n                t.rows[2]\n            ]\n\n        },[0,0]).baseline.missing_real,\n\n        1\n    );\n\n    assert.throws(\n        ()=>h64Solve(t,[-10000,0])\n    );\n\n    assert.throws(\n        ()=>h64Solve(\n            {...t,rows:[t.rows[1],t.rows[0]]},\n            [0,0]\n        )\n    );\n\n    assert.throws(\n        ()=>h64Solve(\n            {\n                ...t,\n                rows:[\n                    t.rows[0],\n                    {...t.rows[1],deflator:0}\n                ]\n            },\n            [0,0]\n        )\n    );\n\n    const scope={\n\n        world:\'synthetic\',\n\n        method:\'6.0E\',\n\n        context:{\n            world:\'historical\',\n            id:\'a\'\n        }\n    };\n\n    const a=await h64Experiment(scope,t,[0,0]);\n\n    assert.deepEqual(await h64Verify(a),a);\n\n    await assert.rejects(\n\n        h64Verify({...a,result:{}})\n    );\n\n    assert.equal(\n\n        (await h64Experiment(\n            scope,t,[10,20]\n        )).input_sha256,\n\n        a.input_sha256\n    );\n\n    console.log(\'MACROECONOMIC CORE: PASS\');\n\n})().catch(e=>{\n\n    console.error(e);\n\n    process.exitCode=1;\n});\n\n'

def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('60d')

    parent=manifest('60c')

    assert base['version']=='6.0D'

    assert parent['version']=='6.0C'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            'f1f09dfbad4534c64146e7102207a732d548c19edcb45f520b59d1e68e2a2bb4',

        'web/style.css':
            'e9a1239bbf70feedcfd19d8c9f89faa748f874167ad629e97c9dcc7b17df3de6'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlas60d_permanent',

        ROOT/'qa'/'atlas60d_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED 6.0D BASELINE: PASS')

    return old,chain[0],chain,base



def qa_parts(chain):

    q60c,q60b,c60c,_=chain

    return q60b.qa_parts(c60c[2])




def independent(table,shock):

    from fractions import Fraction as F

    from decimal import (
        Decimal as D,
        localcontext,
        ROUND_FLOOR
    )

    rows=table['rows']

    def txt(v):

        return None if v is None else str(v)

    def growth(a,b):

        if a is None or b is None:

            return None

        return (a/b-1)*100

    def calculate(scenario):

        series=[]

        first=None
        previous=None
        previous_year=None

        for i,row in enumerate(rows):

            n=(
                None if row['nominal'] is None
                else F(row['nominal'])
            )

            p=(
                None if row['deflator'] is None
                else F(row['deflator'])
            )

            if scenario and i==len(rows)-1:

                if n is not None:

                    n*=F(10000+shock[0],10000)

                if p is not None:

                    p*=F(10000+shock[1],10000)

            real=(
                n*100/p
                if n is not None and p is not None
                else None
            )

            if i==0:

                first=real

            year=row['year']

            index=(
                real/first*100
                if real is not None and first is not None
                else None
            )

            yoy=(
                growth(real,previous)
                if previous_year==year-1
                else None
            )

            series.append(dict(

                year=year,

                nominal=txt(n),

                deflator=txt(p),

                real=txt(real),

                real_index=txt(index),

                yoy_real_pct=txt(yoy)
            ))

            previous=real

            previous_year=year

        years=rows[-1]['year']-rows[0]['year']

        cagr=None

        if first is not None and previous is not None:

            ratio=previous/first

            with localcontext() as ctx:

                ctx.prec=80

                value=(
                    D(ratio.numerator)/D(ratio.denominator)
                )**(D(1)/D(years))

                rounded=(
                    value*10000+D('0.5')
                ).to_integral_value(
                    rounding=ROUND_FLOOR
                )

                cagr=str(int(rounded)-10000)

        return dict(

            series=series,

            years=years,

            period_real_growth_pct=txt(
                growth(previous,first)
            ),

            cagr_bps=cagr,

            missing_real=sum(
                r['real'] is None for r in series
            ),

            missing_calendar_years=
                years+1-len(series)
        )

    return dict(

        baseline=calculate(False),

        scenario=calculate(True)
    )




def patch_js(source):

    a=source.index('async function h63Save(run){')

    b=source.index('const h63Cache',a)

    archive=source[a:b].replace(

        'h63Save','h64Save'

    ).replace(

        'h63Verify','h64Verify'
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

    anchor='h63Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+'\n    h64Panel(box,d,s);',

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

    test=backup/'test60e.js'

    test.write_text(core+'\n'+TEST,encoding='utf-8')

    subprocess.run([node,str(test)],check=True)

    tables=[]

    for observations in (

        [(1960,1000,100),(1961,1210,110),(1963,1464,120)],

        [(1900,2000,100),(1901,1800,120),(1902,1700,130)],

        [(1950,1000,100),(1951,None,110),(1955,1500,125)],

        [(1960,1000,None),(1961,1100,110),(1962,1200,120)],

        [(1970,1000,100),(1971,1000,100)],

        [(1800,1,1000),(2100,1000000000,1)]
    ):

        tables.append(dict(

            metric='GDP',

            currency='GRD',

            unit='million',

            perimeter='synthetic',

            vintage='test-v1',

            deflator_definition='base=100',

            rows=[

                dict(year=y,nominal=n,deflator=p)

                for y,n,p in observations
            ]
        ))

    cases=[]

    for table in tables:

        for shock in (

            [0,0],

            [1000,0],

            [0,1000],

            [-2000,1500],

            [10000,-9999]
        ):

            cases.append(dict(

                table=table,

                shock=shock,

                expected=independent(table,shock)
            ))

    script=core+"""

const assert=require('node:assert/strict');

const cases="""+json.dumps(cases)+""";

for(const c of cases){

    assert.deepEqual(

        h64Solve(c.table,c.shock),

        c.expected
    );
}

console.log(

    'INDEPENDENT MACROECONOMIC SCENARIOS:',

    cases.length+'/'+cases.length,'PASS'
);

"""

    test2=backup/'independent60e.js'

    test2.write_text(script,encoding='utf-8')

    subprocess.run([node,str(test2)],check=True)




def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def run60e(c):

        if FULL:
            prior(c)

        started=time.perf_counter()

        print('=== ATLAS 6.0E TARGETED BROWSER QA ===')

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
            'MACROECONOMIC ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h64-panel')",
            'MACROECONOMIC WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        c.ev(
            "document.querySelector('.h64-panel').open=true;true"
        )

        table=c.ev(
            "JSON.parse(document.querySelector('.h64-table').value)"
        )



        requests=len(c.responses)

        assert c.ev("""
            (()=>{

                const k='__atlas60eRequestProbe';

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

                    const e=document.querySelector('.h64-panel');

                    return {
                        fingerprint:e.dataset.fingerprint,
                        inputHash:e.dataset.inputHash,
                        world:e.dataset.world,
                        result:JSON.parse(e.dataset.result)
                    };
                })()
            """)

        q.click(c,'.h64-run')

        q.wait(
            c,
            "document.querySelector('.h64-panel')"
            "?.dataset.ready==='true'",
            'MACROECONOMIC EXPERIMENT'
        )

        first=summary()

        assert first['world']=='synthetic'

        assert first['result']==independent(table,[10,0])

        assert c.ev('AGUX.state()')==state

        print('INDEPENDENT MACROECONOMIC SOLUTION: PASS')

        c.ev("""
            (()=>{

                const e=document.querySelector('.h64-shock');

                e.value='[20,-5]';

                e.dispatchEvent(new Event('input'));

                return true;
            })()
        """)

        assert not c.ev(
            "!!document.querySelector('.h64-export')"
        )

        q.click(c,'.h64-run')

        q.wait(
            c,
            "document.querySelector('.h64-panel')"
            "?.dataset.ready==='true'",
            'MACROECONOMIC SHOCK RECOMPUTATION'
        )

        final=summary()

        assert final['inputHash']==first['inputHash']

        assert final['fingerprint']!=first['fingerprint']

        assert final['result']==independent(table,[20,-5])



        probe=c.ev("""
            (()=>{

                const k='__atlas60eRequestProbe';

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

        q.click(c,'.h64-save')

        q.wait(
            c,
            "document.querySelector('.h64-panel')"
            "?.dataset.archived==='true'",
            'MACROECONOMIC ARCHIVE'
        )

        q.click(c,'.h64-save')

        q.wait(
            c,
            "document.querySelector('.h64-message')"
            "?.innerText.includes('Υπάρχει ήδη')",
            'MACROECONOMIC DEDUPLICATION'
        )

        for mode in ('profile','canvas','desk'):

            q.click(c,'.ux01-modes [data-mode='+mode+']')

            q.wait(
                c,
                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+json.dumps(mode),
                'MACROECONOMIC CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(state,mode=mode)

        assert summary()==final

        q.click(c,'.ux01-close')

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?macroeconomic60e=1'}
        )

        q.wait(
            c,
            "document.readyState==='complete'"
            "&&!!document.querySelector('.ux06-resume')"
            "&&!document.querySelector('.ux06-resume').disabled",
            'MACROECONOMIC RESUME'
        )

        q.click(c,'.ux06-resume')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h64-panel')",
            'MACROECONOMIC AFTER RELOAD'
        )

        c.ev(
            "document.querySelector('.h64-panel').open=true;true"
        )

        q.click(c,'.h64-history-button')

        q.wait(
            c,
            "document.querySelectorAll("
            "'.h64-history-select option').length===1",
            'PERSISTENT MACROECONOMIC CATALOG'
        )

        q.click(c,'.h64-load')

        q.wait(
            c,
            "document.querySelector('.h64-panel')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.h64-panel')"
            ".dataset.archived==='true'",
            'REVALIDATED MACROECONOMIC EXPERIMENT'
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

        print('ATLAS 6.0E BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60e




def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('60e')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE 6.0E QA: PASS')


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

    candidate=backup/'candidate60e.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlas60e_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60e_manifest.json'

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

            version='6.0E',

            previous_version='6.0D',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in originals
            },

            database_hashes=base['database_hashes'],

            qa_profile='full' if FULL else 'targeted',

            regression_modules=sorted(tests),

            full_cumulative_browser_regression=FULL,

            smart_qa_policy_version=4,

            synthetic_macroeconomic_series=True,

            exact_rational_deflation=True,

            nominal_real_separation=True,

            common_series_metadata_required=True,

            exact_growth_and_index_calculations=True,

            cagr_basis_point_rounding=True,

            missing_observation_preservation=True,

            calendar_gap_detection=True,

            nominal_and_price_shocks=True,

            independent_python_decimal_validation=True,

            independent_scenario_count=30,

            request_initiation_probe=True,

            persistent_synthetic_archive=True,

            archive_reproduction_after_reload=True,

            historical_macro_dataset=False,

            historical_metadata_independently_verified=False,

            cross_currency_conversion=False,

            ppp_model=False,

            automatic_missing_value_imputation=False,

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

        print('CERTIFIED 6.0D RESTORED: PASS')

        raise





    print('ATLAS 6.0E: CERTIFIED')

    print('CERTIFICATION PROFILE:', 'FULL' if FULL else 'TARGETED')

    print('MACROECONOMIC LABORATORY: ENABLED')

    print('NOMINAL REAL SEPARATION: ENABLED')

    print('EXACT RATIONAL DEFLATION: ENABLED')

    print('GROWTH AND BASE INDEX ANALYSIS: ENABLED')

    print('CAGR: ENABLED')

    print('MISSING OBSERVATION HANDLING: ENABLED')

    print('PARAMETRIC NOMINAL AND PRICE SHOCKS: ENABLED')

    print('INDEPENDENT MACROECONOMIC VALIDATION: PASS')

    print('SYNTHETIC EXPERIMENT ARCHIVES: ENABLED')

    print('HISTORICAL MACRO DATASET: NOT INTEGRATED')

    print('SMART QA V4: ENABLED')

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