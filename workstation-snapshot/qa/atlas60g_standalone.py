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

JS='\n\n/* ATLAS 6.0G CAUSAL DESIGN LABORATORY */\n\nfunction h66Solve(t,shock){\n\n    const {\n        metric,unit,treated_group,\n        comparison_group,cohort,\n        treatment_year,assumptions,rows\n    }=t;\n\n    const label=v=>\n        typeof v===\'string\'\n        &&v.trim()\n        &&v.length<=200;\n\n    const keys=[\n        \'parallel_trends\',\n        \'no_anticipation\',\n        \'no_spillover\',\n        \'stable_composition\',\n        \'no_concurrent_shocks\'\n    ];\n\n    const integer=(v,lo,hi)=>\n        Number.isSafeInteger(v)\n        &&v>=lo&&v<=hi;\n\n    if(\n        ![\n            metric,unit,treated_group,\n            comparison_group,cohort\n        ].every(label)\n        ||treated_group.trim()===comparison_group.trim()\n        ||!integer(treatment_year,1800,2100)\n        ||!assumptions\n        ||!keys.every(k=>label(assumptions[k]))\n        ||!Array.isArray(rows)\n        ||rows.length<3||rows.length>100\n        ||!Array.isArray(shock)\n        ||shock.length!==2\n        ||!integer(shock[0],-1e9,1e9)\n        ||!integer(shock[1],0,1e9)\n    )throw Error(\'Invalid experiment definition\');\n\n    for(let i=0;i<rows.length;i++){\n\n        const r=rows[i];\n\n        if(\n            !r\n            ||!integer(r.year,1800,2100)\n            ||(i&&r.year<=rows[i-1].year)\n            ||!integer(r.treated,-1e9,1e9)\n            ||!integer(r.comparison,-1e9,1e9)\n        )throw Error(\n            \'Missing, invalid or unordered observation; no imputation\'\n        );\n    }\n\n    const pre=rows.filter(\n        r=>r.year<treatment_year\n    );\n\n    const post=rows.filter(\n        r=>r.year>=treatment_year\n    );\n\n    if(pre.length<2||!post.length)\n        throw Error(\n            \'At least two pre-periods and one post-period required\'\n        );\n\n    const gap=r=>r.treated-r.comparison;\n\n    const ref=pre.at(-1),g0=gap(ref);\n\n    const [drift,width]=shock;\n\n    function fraction(a,b=1){\n\n        a=BigInt(a);\n        b=BigInt(b);\n\n        let x=a<0n?-a:a,y=b;\n\n        while(y)[x,y]=[y,x%y];\n\n        a/=x;\n        b/=x;\n\n        return b===1n\n            ?String(a)\n            :a+\'/\'+b;\n    }\n\n    const diagnostic=pre.map((r,i)=>({\n\n        year:r.year,\n\n        gap:gap(r),\n\n        placebo_from_first:gap(r)-gap(pre[0]),\n\n        annual_gap_change:i\n            ?fraction(\n                gap(r)-gap(pre[i-1]),\n                r.year-pre[i-1].year\n            )\n            :null\n    }));\n\n    const contrasts=post.map(r=>{\n\n        const years=r.year-ref.year;\n\n        const counterfactual=\n            r.comparison+g0+drift*years;\n\n        const contrast=\n            r.treated-counterfactual;\n\n        return {\n\n            year:r.year,\n\n            years_since_reference:years,\n\n            treated:r.treated,\n\n            comparison:r.comparison,\n\n            counterfactual,\n\n            contrast,\n\n            lower:contrast-width*years,\n\n            upper:contrast+width*years\n        };\n    });\n\n    const avg=k=>fraction(\n        contrasts.reduce(\n            (s,r)=>s+BigInt(r[k]),0n\n        ),\n        contrasts.length\n    );\n\n    return {\n\n        reference:{\n            year:ref.year,\n            gap:g0\n        },\n\n        coverage:{\n            pre:pre.length,\n            post:post.length,\n            missing:0,\n            calendar_gaps:\n                rows.at(-1).year-rows[0].year\n                +1-rows.length\n        },\n\n        pretrend:diagnostic,\n\n        contrasts,\n\n        mean:{\n            contrast:avg(\'contrast\'),\n            lower:avg(\'lower\'),\n            upper:avg(\'upper\')\n        },\n\n        identification:\'not_established\',\n\n        inference:\'none\'\n    };\n}\n\n\nasync function h66Experiment(scope,table,shock){\n\n    if(\n        scope.world!==\'synthetic\'\n        ||scope.method!==\'6.0G\'\n        ||scope.context?.world!==\'historical\'\n    )throw Error(\'Synthetic scope required\');\n\n    const input={scope,table};\n\n    const run={\n\n        method:\'6.0G-comparative-design-v1\',\n\n        world:\'synthetic\',\n\n        input,\n\n        input_sha256:await h50Hash(input),\n\n        parameters:{\n            shock,\n            seed:null\n        },\n\n        result:h66Solve(table,shock),\n\n        estimand:\n            \'Equal-weight mean of post-period descriptive contrasts relative to a conditional comparison trajectory\',\n\n        assumptions:[\n\n            \'Two aggregate groups with researcher-declared common outcome, units and cohort definition.\',\n\n            \'Last observed pre-period is the reference.\',\n\n            \'Counterfactual equals comparison outcome plus reference gap plus assumed annual differential trend.\',\n\n            \'Sensitivity range varies the assumed differential trend, not sampling uncertainty.\',\n\n            \'Pre-period gap changes are descriptive diagnostics and cannot establish parallel trends.\',\n\n            \'No historical identification, statistical inference or causal verdict.\'\n        ],\n\n        historical_verification:false,\n\n        automatic_claim_creation:false\n    };\n\n    return {\n        ...run,\n        fingerprint:await h50Hash(run)\n    };\n}\n\n\nasync function h66Verify(run){\n\n    if(\n        run.world!==\'synthetic\'\n        ||run.method!==\'6.0G-comparative-design-v1\'\n        ||h54Json(\n            await h66Experiment(\n                run.input.scope,\n                run.input.table,\n                run.parameters.shock\n            )\n        )!==h54Json(run)\n    )throw Error(\'Experiment integrity mismatch\');\n\n    return run;\n}\n\n\n/* REUSE_CERTIFIED_ARCHIVE */\n\nconst h66Cache=new Map();\n\nfunction h66Panel(host,d,s){\n\n    const base=h50Scope(s);\n\n    const scope={\n        world:\'synthetic\',\n        method:\'6.0G\',\n        context:base\n    };\n\n    const key=h54Json(scope);\n\n    const box=E(\'details\',null,\'h66-panel\');\n\n    box.append(\n        E(\'summary\',\'Εργαστήριο συγκριτικής και αιτιώδους ανάλυσης\'),\n        E(\'strong\',\'ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Comparative Design\'),\n        E(\'p\',\n            \'Οι συγκριτικές χρονοσειρές εισάγονται \'+\n            \'από τον ερευνητή. Δεν αποτελούν \'+\n            \'ιστορικά δεδομένα της επιλεγμένης οντότητας.\')\n    );\n\n    host.append(box);\n\n    if(base.world!==\'historical\')return;\n\n    const example={"metric": "production index", "unit": "index points", "treated_group": "Συνθετική ομάδα Α", "comparison_group": "Συνθετική ομάδα Β", "cohort": "demo-v1", "treatment_year": 1962, "assumptions": {"parallel_trends": "not established", "no_anticipation": "not established", "no_spillover": "not established", "stable_composition": "not established", "no_concurrent_shocks": "not established"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]};\n\n    if(!h66Cache.has(key)){\n\n        if(h66Cache.size>=6)\n            h66Cache.delete(\n                h66Cache.keys().next().value\n            );\n\n        h66Cache.set(key,{\n            table:JSON.stringify(example,null,2),\n            shock:\'[0,2]\',\n            run:null\n        });\n    }\n\n    const model=h66Cache.get(key);\n\n    const table=E(\'textarea\');\n\n    table.className=\'h66-table\';\n\n    table.value=model.table;\n\n    table.maxLength=20000;\n\n    table.setAttribute(\n        \'aria-label\',\'Συνθετικές συγκριτικές χρονοσειρές\'\n    );\n\n    const shock=E(\'input\');\n\n    shock.className=\'h66-shock\';\n\n    shock.value=model.shock;\n\n    shock.maxLength=200;\n\n    shock.setAttribute(\n        \'aria-label\',\'Διαφορική τάση και εύρος ευαισθησίας\'\n    );\n\n    const output=E(\'div\',null,\'h66-output\');\n\n    const history=E(\'div\',null,\'h66-history\');\n\n    const message=E(\'p\',null,\'h66-message\');\n\n    message.setAttribute(\'role\',\'status\');\n\n    let serial=0;\n\n    function guard(token){\n\n        if(\n            token!==serial\n            ||!box.isConnected\n            ||!dialog.open\n            ||h54Json(h50Scope(S.get()))!==h54Json(base)\n        )throw Error(\'Experiment context changed\');\n    }\n\n    function invalidate(){\n\n        serial++;\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        model.run=null;\n\n        output.replaceChildren();\n\n        delete box.dataset.fingerprint;\n\n        delete box.dataset.archived;\n\n        box.dataset.ready=\'false\';\n    }\n\n    table.addEventListener(\'input\',invalidate);\n\n    shock.addEventListener(\'input\',invalidate);\n\n\n\n\n\n    function show(run){\n\n        const t=run.input.table;\n\n        const r=run.result;\n\n        table.value=JSON.stringify(t,null,2);\n\n        shock.value=JSON.stringify(\n            run.parameters.shock\n        );\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        output.replaceChildren();\n\n        box.dataset.ready=\'true\';\n\n        box.dataset.fingerprint=run.fingerprint;\n\n        box.dataset.inputHash=run.input_sha256;\n\n        box.dataset.result=JSON.stringify(r);\n\n        box.dataset.world=\'synthetic\';\n\n        delete box.dataset.archived;\n\n        function grid(headers,rows){\n\n            const scroll=E(\'div\',null,\'h66-scroll\');\n\n            const table=E(\'table\');\n\n            const head=E(\'thead\');\n\n            const header=E(\'tr\');\n\n            for(const label of headers){\n\n                const th=E(\'th\',label);\n\n                th.scope=\'col\';\n\n                header.append(th);\n            }\n\n            head.append(header);\n\n            table.append(head);\n\n            const body=E(\'tbody\');\n\n            for(const row of rows){\n\n                const tr=E(\'tr\');\n\n                for(const v of row){\n\n                    tr.append(E(\n                        \'td\',\n                        v===null?\'—\':String(v)\n                    ));\n                }\n\n                body.append(tr);\n            }\n\n            table.append(body);\n\n            scroll.append(table);\n\n            return scroll;\n        }\n\n        output.append(\n\n            E(\'strong\',\n                \'Η ΑΙΤΙΩΔΗΣ ΤΑΥΤΟΠΟΙΗΣΗ ΔΕΝ ΕΧΕΙ ΤΕΚΜΗΡΙΩΘΕΙ\'),\n\n            E(\'p\',\n                t.treated_group+\' / \'+t.comparison_group),\n\n            E(\'p\',\n                t.metric+\' · \'+t.unit+\' · \'+t.cohort),\n\n            E(\'p\',\n                \'Έναρξη παρέμβασης: \'+t.treatment_year),\n\n            E(\'p\',\n                \'Έτος αναφοράς: \'+r.reference.year),\n\n            E(\'p\',\n                \'Πριν: \'+r.coverage.pre+\n                \' · Μετά: \'+r.coverage.post+\n                \' · Χρονικά κενά: \'+r.coverage.calendar_gaps),\n\n            E(\'h4\',\n                \'Μέση περιγραφική διαφορά\'),\n\n            E(\'p\',\n                r.mean.contrast+\' \'+t.unit),\n\n            E(\'p\',\n                \'Υπό συνθήκες εύρος ευαισθησίας: \'+\n                r.mean.lower+\' έως \'+r.mean.upper),\n\n            E(\'small\',\n                \'Το εύρος δεν είναι διάστημα εμπιστοσύνης. \'+\n                \'Προκύπτει από υποθετικές μεταβολές \'+\n                \'της διαφορικής τάσης.\'),\n\n            E(\'h4\',\n                \'Διαγνωστικός έλεγχος πριν την παρέμβαση\'),\n\n            grid(\n                [\n                    \'Έτος\',\n                    \'Διαφορά ομάδων\',\n                    \'Μεταβολή από πρώτο έτος\',\n                    \'Ετήσια μεταβολή διαφοράς\'\n                ],\n                r.pretrend.map(v=>[\n                    v.year,\n                    v.gap,\n                    v.placebo_from_first,\n                    v.annual_gap_change\n                ])\n            ),\n\n            E(\'h4\',\n                \'Παρατηρήσεις και υποθετική τροχιά\'),\n\n            grid(\n                [\n                    \'Έτος\',\n                    \'Ομάδα Α\',\n                    \'Ομάδα Β\',\n                    \'Υποθετική Α χωρίς παρέμβαση\',\n                    \'Διαφορά\',\n                    \'Κάτω όριο\',\n                    \'Άνω όριο\'\n                ],\n                r.contrasts.map(v=>[\n                    v.year,\n                    v.treated,\n                    v.comparison,\n                    v.counterfactual,\n                    v.contrast,\n                    v.lower,\n                    v.upper\n                ])\n            )\n        );\n\n        const assumptions=E(\'details\');\n\n        assumptions.append(E(\n            \'summary\',\n            \'Υποθέσεις ερευνητικού σχεδιασμού\'\n        ));\n\n        const labels={\n\n            parallel_trends:\n                \'Παράλληλες τάσεις\',\n\n            no_anticipation:\n                \'Απουσία προληπτικής αντίδρασης\',\n\n            no_spillover:\n                \'Απουσία επιδράσεων στη συγκριτική ομάδα\',\n\n            stable_composition:\n                \'Σταθερή σύνθεση ομάδων\',\n\n            no_concurrent_shocks:\n                \'Απουσία ταυτόχρονων διαφοροποιημένων μεταβολών\'\n        };\n\n        for(const [k,label] of Object.entries(labels)){\n\n            assumptions.append(\n                E(\'h4\',label),\n                E(\'p\',t.assumptions[k])\n            );\n        }\n\n        output.append(\n\n            assumptions,\n\n            E(\'small\',\n                \'Οι δηλωμένες υποθέσεις δεν πιστοποιούνται αυτόματα.\'),\n\n            E(\'small\',\n                \'Παρόμοιες προγενέστερες τάσεις δεν αποδεικνύουν \'+\n                \'αιτιώδη ταυτοποίηση.\'),\n\n            E(\'small\',\n                \'Δεν γίνεται παρεμβολή, συμπλήρωση ελλιπών \'+\n                \'παρατηρήσεων ή αυτόματη παραγωγή ιστορικής θεωρίας.\'),\n\n            E(\'small\',\n                \'Οι μεταγενέστερες παρατηρήσεις έχουν ίσο βάρος. \'+\n                \'Δεν χρησιμοποιούνται πληθυσμιακά βάρη.\'),\n\n            E(\'small\',\n                \'Input SHA-256: \'+run.input_sha256),\n\n            E(\'small\',\n                \'Experiment SHA-256: \'+run.fingerprint),\n\n            B(\n                \'Αρχειοθέτηση πειράματος\',\n\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error(\'Stale experiment\');\n\n                    const token=serial;\n\n                    guard(token);\n\n                    const saved=await h66Save(run);\n\n                    guard(token);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=saved.created\n                        ?\'Το πείραμα αποθηκεύτηκε.\'\n                        :\'Υπάρχει ήδη το ίδιο πείραμα.\';\n\n                    await refreshHistory();\n                },\n\n                \'h66-save\'\n            ),\n\n            B(\n                \'Εξαγωγή αναπαραγώγιμου πειράματος\',\n\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error(\'Stale experiment\');\n\n                    await h66Verify(run);\n\n                    h60Download(run);\n                },\n\n                \'h66-export\'\n            )\n        );\n    }\n\n\n    async function run(){\n\n        invalidate();\n\n        const token=serial;\n\n        try{\n\n            const result=await h66Experiment(\n                scope,\n                JSON.parse(table.value),\n                JSON.parse(shock.value)\n            );\n\n            guard(token);\n\n            model.run=result;\n\n            show(result);\n\n            message.textContent=\n                \'Ο υπολογισμός ολοκληρώθηκε.\';\n\n        }catch(e){\n\n            if(token===serial&&box.isConnected)\n                message.textContent=String(e.message||e);\n        }\n    }\n\n    async function refreshHistory(){\n\n        const token=serial;\n\n        const rows=await h60Catalog(scope);\n\n        guard(token);\n\n        history.replaceChildren();\n\n        const select=E(\'select\');\n\n        select.className=\'h66-history-select\';\n\n        select.setAttribute(\n            \'aria-label\',\'Συνθετικά συγκριτικά πειράματα\'\n        );\n\n        for(const r of rows){\n\n            const o=E(\n                \'option\',\n                r.saved_at+\' · \'+r.fingerprint.slice(0,12)\n            );\n\n            o.value=r.fingerprint;\n\n            select.append(o);\n        }\n\n        history.append(\n            E(\'p\',\'Αποθηκευμένα πειράματα: \'+rows.length),\n            select,\n            B(\n                \'Επαναφορά πειράματος\',\n                async()=>{\n\n                    const r=rows.find(\n                        v=>v.fingerprint===select.value\n                    );\n\n                    if(\n                        !r\n                        ||r.world!==\'synthetic\'\n                        ||r.scopeKey!==key\n                        ||r.fingerprint!==r.run.fingerprint\n                    )throw Error(\'Archive identity mismatch\');\n\n                    const token=++serial;\n\n                    const restored=await h66Verify(r.run);\n\n                    guard(token);\n\n                    model.run=restored;\n\n                    show(restored);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=\n                        \'Το πείραμα επαληθεύτηκε.\';\n                },\n                \'h66-load\'\n            )\n        );\n    }\n\n    box.append(\n        E(\'h4\',\'Ομάδες σύγκρισης και υποθέσεις\'),\n        E(\'p\',\n            \'treated: ομάδα παρέμβασης, \'+\n            \'comparison: ομάδα σύγκρισης, \'+\n            \'treatment_year: πρώτο έτος παρέμβασης.\'),\n        E(\'small\',\n            \'Υποστηρίζονται 3–100 πλήρεις χρονολογημένες \'+\n            \'παρατηρήσεις σε κοινό ορισμό και μονάδα.\'),\n        table,\n        E(\'h4\',\'Παράμετροι [ετήσια διαφορική τάση, εύρος απόκλισης]\'),\n        shock,\n        B(\n            \'Εκτέλεση συγκριτικού πειράματος\',\n            run,\n            \'h66-run\'\n        ),\n        B(\n            \'Επαναφορά αρχικού παραδείγματος\',\n            ()=>{\n                table.value=JSON.stringify(example,null,2);\n                shock.value=\'[0,2]\';\n                invalidate();\n            }\n        ),\n        B(\n            \'Ιστορικό συγκριτικών πειραμάτων\',\n            refreshHistory,\n            \'h66-history-button\'\n        ),\n        message,output,history\n    );\n\n    if(model.run)show(model.run);\n}\n\n'

CSS='\n\n/* ATLAS 6.0G */\n\n.h66-panel{\n    padding:20px;\n    margin:24px 0;\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-left:5px solid #ab763b;\n    border-radius:8px;\n    overflow-wrap:anywhere;\n}\n\n.h66-panel>summary{\n    font:26px Georgia,serif;\n    color:#185a4c;\n    padding:12px 0;\n    cursor:pointer;\n}\n\n.h66-panel>strong{\n    display:block;\n    padding:12px;\n    background:#fff3dc;\n}\n\n.h66-table{\n    width:100%;\n    box-sizing:border-box;\n    min-height:300px;\n    font:13px monospace;\n}\n\n.h66-shock{\n    display:block;\n    width:100%;\n    box-sizing:border-box;\n    margin:12px 0;\n}\n\n.h66-scroll{\n    overflow:auto;\n    max-width:100%;\n}\n\n.h66-scroll table{\n    border-collapse:collapse;\n    width:100%;\n}\n\n.h66-scroll td,.h66-scroll th{\n    border-bottom:1px solid #d6ded5;\n    padding:12px;\n    text-align:left;\n}\n\n.h66-scroll th{\n    background:#f4f4ee;\n}\n\n.h66-panel small{\n    display:block;\n    margin:10px 0;\n    line-height:1.6;\n}\n\n.h66-panel button{\n    margin:6px 3px;\n    max-width:100%;\n    white-space:normal;\n}\n\n.h66-panel pre{\n    white-space:pre-wrap;\n    overflow-wrap:anywhere;\n}\n\n.h66-panel :focus-visible{\n    outline:3px solid #185a4c;\n    outline-offset:3px;\n}\n\n\n\n.h66-output section{\n    padding:14px;\n    margin:14px 0;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n}\n\n.h66-scroll td{\n    white-space:nowrap;\n}\n\n\n\n.h66-output>strong{\n    display:block;\n    padding:14px;\n    background:#fff3dc;\n    border:1px solid #d3b27e;\n    margin:10px 0;\n}\n\n.h66-output details{\n    padding:12px;\n    margin:14px 0;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n}\n\n'

TEST='\n\nconst assert=require(\'node:assert/strict\');\n\nconst crypto=require(\'node:crypto\').webcrypto;\n\n(async()=>{\n\n    const t={"metric": "production index", "unit": "index points", "treated_group": "\\u03a3\\u03c5\\u03bd\\u03b8\\u03b5\\u03c4\\u03b9\\u03ba\\u03ae \\u03bf\\u03bc\\u03ac\\u03b4\\u03b1 \\u0391", "comparison_group": "\\u03a3\\u03c5\\u03bd\\u03b8\\u03b5\\u03c4\\u03b9\\u03ba\\u03ae \\u03bf\\u03bc\\u03ac\\u03b4\\u03b1 \\u0392", "cohort": "demo-v1", "treatment_year": 1962, "assumptions": {"parallel_trends": "not established", "no_anticipation": "not established", "no_spillover": "not established", "stable_composition": "not established", "no_concurrent_shocks": "not established"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]};\n\n    const r=h66Solve(t,[0,2]);\n\n    assert.deepEqual(\n        r.reference,\n        {year:1961,gap:22}\n    );\n\n    assert.equal(\n        r.pretrend[1].annual_gap_change,\n        \'2\'\n    );\n\n    assert.deepEqual(\n        r.mean,\n        {\n            contrast:\'41/2\',\n            lower:\'33/2\',\n            upper:\'49/2\'\n        }\n    );\n\n    assert.deepEqual(\n        h66Solve(t,[2,1]).mean,\n        {\n            contrast:\'33/2\',\n            lower:\'29/2\',\n            upper:\'37/2\'\n        }\n    );\n\n    assert.equal(r.coverage.calendar_gaps,1);\n\n    assert.equal(\n        r.identification,\n        \'not_established\'\n    );\n\n    assert.throws(\n        ()=>h66Solve(\n            {...t,treatment_year:1961},\n            [0,2]\n        )\n    );\n\n    assert.throws(\n        ()=>h66Solve(\n            {...t,treatment_year:1965},\n            [0,2]\n        )\n    );\n\n    assert.throws(\n        ()=>h66Solve(t,[0,-1])\n    );\n\n    assert.throws(\n        ()=>h66Solve(\n            {\n                ...t,\n                rows:[\n                    ...t.rows.slice(0,3),\n                    {...t.rows[3],treated:null}\n                ]\n            },\n            [0,2]\n        )\n    );\n\n    assert.throws(\n        ()=>h66Solve(\n            {\n                ...t,\n                rows:[\n                    t.rows[1],\n                    t.rows[0],\n                    ...t.rows.slice(2)\n                ]\n            },\n            [0,2]\n        )\n    );\n\n    assert.throws(\n        ()=>h66Solve(\n            {...t,assumptions:{}},\n            [0,2]\n        )\n    );\n\n    const scope={\n\n        world:\'synthetic\',\n\n        method:\'6.0G\',\n\n        context:{\n            world:\'historical\',\n            id:\'a\'\n        }\n    };\n\n    const a=await h66Experiment(scope,t,[0,2]);\n\n    assert.deepEqual(await h66Verify(a),a);\n\n    await assert.rejects(\n        h66Verify({...a,result:{}})\n    );\n\n    await assert.rejects(\n        h66Experiment(\n            {...scope,world:\'historical\'},\n            t,[0,2]\n        )\n    );\n\n    assert.equal(\n        (await h66Experiment(\n            scope,t,[2,1]\n        )).input_sha256,\n        a.input_sha256\n    );\n\n    console.log(\'CAUSAL DESIGN CORE: 16/16 PASS\');\n\n})().catch(e=>{\n\n    console.error(e);\n\n    process.exitCode=1;\n});\n\n'

def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('60f')

    parent=manifest('60e')

    assert base['version']=='6.0F'

    assert parent['version']=='6.0E'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            '15dbdce2b7f1b9939ffab9b700f1cbb6c1ddf15e4e0e423009858b2f731e3e51',

        'web/style.css':
            '381517c9a52df166f268e7bf0a6dbea249f5087d2644895d2da1778ede54fb98'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlas60f_permanent',

        ROOT/'qa'/'atlas60f_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED 6.0F BASELINE: PASS')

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







def independent(table,shock):

    from fractions import Fraction as F

    rows=table['rows']

    drift,width=shock

    pre=[
        r for r in rows
        if r['year']<table['treatment_year']
    ]

    post=[
        r for r in rows
        if r['year']>=table['treatment_year']
    ]

    ref=pre[-1]

    def gap(r):

        return r['treated']-r['comparison']

    trend=[]

    for i,r in enumerate(pre):

        trend.append(dict(

            year=r['year'],

            gap=gap(r),

            placebo_from_first=gap(r)-gap(pre[0]),

            annual_gap_change=str(F(
                gap(r)-gap(pre[i-1]),
                r['year']-pre[i-1]['year']
            )) if i else None
        ))

    contrasts=[]

    for r in post:

        d=r['year']-ref['year']

        def contrast(slope):

            return (
                (r['treated']-ref['treated'])
                -(r['comparison']-ref['comparison'])
                -slope*d
            )

        c=contrast(drift)

        contrasts.append(dict(

            year=r['year'],

            years_since_reference=d,

            treated=r['treated'],

            comparison=r['comparison'],

            counterfactual=r['treated']-c,

            contrast=c,

            lower=contrast(drift+width),

            upper=contrast(drift-width)
        ))

    return dict(

        reference=dict(

            year=ref['year'],

            gap=gap(ref)
        ),

        coverage=dict(

            pre=len(pre),

            post=len(post),

            missing=0,

            calendar_gaps=
                rows[-1]['year']-rows[0]['year']
                +1-len(rows)
        ),

        pretrend=trend,

        contrasts=contrasts,

        mean={
            k:str(F(
                sum(r[k] for r in contrasts),
                len(contrasts)
            ))
            for k in ('contrast','lower','upper')
        },

        identification='not_established',

        inference='none'
    )






def patch_js(source):

    a=source.index('async function h65Save(run){')

    b=source.index('const h65Cache',a)

    archive=source[a:b].replace(

        'h65Save','h66Save'

    ).replace(

        'h65Verify','h66Verify'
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

    anchor='h65Institution(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+'\n    h66Panel(box,d,s);',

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

    test=backup/'test60g.js'

    test.write_text(core+'\n'+TEST,encoding='utf-8')

    subprocess.run([node,str(test)],check=True)

    cases=[]

    for observations in (

        [
            (1960,100,80),
            (1961,110,88),
            (1962,130,95),
            (1964,160,110)
        ],

        [
            (1900,10,20),
            (1902,15,25),
            (1903,20,30)
        ],

        [
            (1950,30,10),
            (1951,10,20),
            (1952,-10,30),
            (1960,-20,40)
        ],

        [
            (1800,-1000000000,1000000000),
            (1801,1000000000,-1000000000),
            (2100,0,0)
        ],

        [
            (1960,100,80),
            (1962,100,80),
            (1963,100,80),
            (1965,100,80)
        ],

        [
            (1960,100,100),
            (1961,100,100),
            (1962,120,110),
            (1963,130,140),
            (1964,170,170)
        ]
    ):

        table=dict(

            metric='index',

            unit='points',

            treated_group='A',

            comparison_group='B',

            cohort='test',

            treatment_year=observations[2][0],

            assumptions={
                k:'unknown'
                for k in (
                    'parallel_trends',
                    'no_anticipation',
                    'no_spillover',
                    'stable_composition',
                    'no_concurrent_shocks'
                )
            },

            rows=[
                dict(
                    year=y,
                    treated=t,
                    comparison=c
                )
                for y,t,c in observations
            ]
        )

        for shock in (

            [0,0],

            [0,2],

            [2,1],

            [-5,10],

            [1000000000,1000000000]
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

        h66Solve(c.table,c.shock),

        c.expected
    );
}

console.log(

    'INDEPENDENT CAUSAL DESIGN SCENARIOS:',

    cases.length+'/'+cases.length,'PASS'
);

"""

    test2=backup/'independent60g.js'

    test2.write_text(script,encoding='utf-8')

    subprocess.run([node,str(test2)],check=True)






def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def run60g(c):

        if FULL:
            prior(c)

        started=time.perf_counter()

        print('=== ATLAS 6.0G TARGETED BROWSER QA ===')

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
            'CAUSAL DESIGN ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h66-panel')",
            'CAUSAL DESIGN WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        c.ev(
            "document.querySelector('.h66-panel').open=true;true"
        )

        table=c.ev(
            "JSON.parse(document.querySelector('.h66-table').value)"
        )



        requests=len(c.responses)

        assert c.ev("""
            (()=>{

                const k='__atlas60gRequestProbe';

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

                    const e=document.querySelector('.h66-panel');

                    return {
                        fingerprint:e.dataset.fingerprint,
                        inputHash:e.dataset.inputHash,
                        world:e.dataset.world,
                        result:JSON.parse(e.dataset.result)
                    };
                })()
            """)

        q.click(c,'.h66-run')

        q.wait(
            c,
            "document.querySelector('.h66-panel')"
            "?.dataset.ready==='true'",
            'CAUSAL DESIGN EXPERIMENT'
        )

        first=summary()

        assert first['world']=='synthetic'

        assert (
            first['result']['identification']
            =='not_established'
        )

        assert first['result']['inference']=='none'

        print('NO AUTOMATIC CAUSAL VERDICT: PASS')

        assert first['result']==independent(table,[0,2])

        assert c.ev('AGUX.state()')==state

        print('INDEPENDENT CAUSAL DESIGN SOLUTION: PASS')

        c.ev("""
            (()=>{

                const e=document.querySelector('.h66-shock');

                e.value='[2,1]';

                e.dispatchEvent(new Event('input'));

                return true;
            })()
        """)

        assert not c.ev(
            "!!document.querySelector('.h66-export')"
        )

        q.click(c,'.h66-run')

        q.wait(
            c,
            "document.querySelector('.h66-panel')"
            "?.dataset.ready==='true'",
            'CAUSAL DESIGN SHOCK RECOMPUTATION'
        )

        final=summary()

        assert final['inputHash']==first['inputHash']

        assert final['fingerprint']!=first['fingerprint']

        assert final['result']==independent(table,[2,1])



        probe=c.ev("""
            (()=>{

                const k='__atlas60gRequestProbe';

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

        q.click(c,'.h66-save')

        q.wait(
            c,
            "document.querySelector('.h66-panel')"
            "?.dataset.archived==='true'",
            'CAUSAL DESIGN ARCHIVE'
        )

        q.click(c,'.h66-save')

        q.wait(
            c,
            "document.querySelector('.h66-message')"
            "?.innerText.includes('Υπάρχει ήδη')",
            'CAUSAL DESIGN DEDUPLICATION'
        )

        for mode in ('profile','canvas','desk'):

            q.click(c,'.ux01-modes [data-mode='+mode+']')

            q.wait(
                c,
                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+json.dumps(mode),
                'CAUSAL DESIGN CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(state,mode=mode)

        assert summary()==final

        q.click(c,'.ux01-close')

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?causal60g=1'}
        )

        q.wait(
            c,
            "document.readyState==='complete'"
            "&&!!document.querySelector('.ux06-resume')"
            "&&!document.querySelector('.ux06-resume').disabled",
            'CAUSAL DESIGN RESUME'
        )

        q.click(c,'.ux06-resume')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h66-panel')",
            'CAUSAL DESIGN AFTER RELOAD'
        )

        c.ev(
            "document.querySelector('.h66-panel').open=true;true"
        )

        q.click(c,'.h66-history-button')

        q.wait(
            c,
            "document.querySelectorAll("
            "'.h66-history-select option').length===1",
            'PERSISTENT CAUSAL DESIGN CATALOG'
        )

        q.click(c,'.h66-load')

        q.wait(
            c,
            "document.querySelector('.h66-panel')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.h66-panel')"
            ".dataset.archived==='true'",
            'REVALIDATED CAUSAL DESIGN EXPERIMENT'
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

        print('ATLAS 6.0G BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60g






def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('60g')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE 6.0G QA: PASS')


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

    candidate=backup/'candidate60g.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlas60g_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60g_manifest.json'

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

            version='6.0G',

            previous_version='6.0F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in originals
            },

            database_hashes=base['database_hashes'],

            qa_profile='full' if FULL else 'targeted',

            regression_modules=sorted(tests),

            full_cumulative_browser_regression=FULL,

            smart_qa_policy_version=6,

            version_based_qa_resolver=True,

            synthetic_comparative_design=True,

            two_group_difference_in_differences=True,

            conditional_counterfactual_trajectory=True,

            last_pre_period_reference=True,

            pretrend_descriptive_diagnostics=True,

            differential_trend_sensitivity=True,

            explicit_identification_assumptions=True,

            exact_rational_mean_contrasts=True,

            independent_scenario_count=30,

            no_missing_value_imputation=True,

            persistent_synthetic_archive=True,

            archive_reproduction_after_reload=True,

            historical_causal_dataset=False,

            parallel_trends_verified=False,

            statistical_confidence_intervals=False,

            sampling_uncertainty_model=False,

            synthetic_control_estimator=False,

            causal_identification=False,

            automatic_causal_verdict=False,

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

        print('CERTIFIED 6.0F RESTORED: PASS')

        raise









    print('ATLAS 6.0G: CERTIFIED')

    print('CERTIFICATION PROFILE:', 'FULL' if FULL else 'TARGETED')

    print('COMPARATIVE DESIGN LABORATORY: ENABLED')

    print('DIFFERENCE IN DIFFERENCES: ENABLED')

    print('PRETREND DIAGNOSTICS: ENABLED')

    print('CONDITIONAL COUNTERFACTUALS: ENABLED')

    print('DIFFERENTIAL TREND SENSITIVITY: ENABLED')

    print('INDEPENDENT COMPARATIVE VALIDATION: PASS')

    print('SYNTHETIC EXPERIMENT ARCHIVES: ENABLED')

    print('IDENTIFICATION ASSUMPTIONS: EXPLICIT')

    print('AUTOMATIC CAUSAL VERDICT: DISABLED')

    print('HISTORICAL CAUSAL IDENTIFICATION: NOT ESTABLISHED')

    print('SMART QA V6: ENABLED')

    print('STABLE QA RESOLVER: ENABLED')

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