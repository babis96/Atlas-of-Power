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

JS='\n\n/* ATLAS 6.0F SOCIAL AND INSTITUTIONAL LABORATORY */\n\nfunction h65Solve(t,shock){\n\n    const {\n        classes,rows,cohort,mapping_version,unit\n    }=t;\n\n    const label=v=>\n        typeof v===\'string\'\n        &&v.trim()\n        &&v===v.trim()\n        &&v.length<=120;\n\n    const n=classes?.length;\n\n    const index=v=>\n        Number.isInteger(v)&&v>=0&&v<n;\n\n    if(\n        !Array.isArray(classes)\n        ||n<2||n>8\n        ||!classes.every(label)\n        ||new Set(classes).size!==n\n        ||![cohort,mapping_version,unit].every(label)\n        ||!Array.isArray(rows)\n        ||rows.length<1||rows.length>500\n        ||!Array.isArray(shock)\n        ||shock.length!==2\n        ||!shock.every(v=>v===-1||index(v))\n    )throw Error(\'Invalid cohort definition\');\n\n    if(\n        rows.some(r=>\n            !r\n            ||!label(r.id)\n            ||!(r.origin===null||index(r.origin))\n            ||!(r.destination===null||index(r.destination))\n        )\n        ||new Set(rows.map(r=>r.id)).size!==rows.length\n    )throw Error(\'Invalid or duplicate cohort record\');\n\n    const keys=[\'up\',\'down\',\'same\',\'mobile\'];\n\n    const all=classes.map((_,i)=>i);\n\n    function calc(scenario){\n\n        const matrix=classes.map(\n            ()=>classes.map(()=>0)\n        );\n\n        const counts=Object.fromEntries(\n            keys.map(k=>[k,0])\n        );\n\n        const bounds=Object.fromEntries(\n            keys.map(k=>[\n                k,{\n                    min:0,\n                    max:0,\n                    denominator:rows.length\n                }\n            ])\n        );\n\n        let complete=0;\n        let missing_origin=0;\n        let missing_destination=0;\n        let imputed_cells=0;\n\n        for(const row of rows){\n\n            let a=row.origin,b=row.destination;\n\n            if(scenario&&a===null&&shock[0]>=0){\n                a=shock[0];\n                imputed_cells++;\n            }\n\n            if(scenario&&b===null&&shock[1]>=0){\n                b=shock[1];\n                imputed_cells++;\n            }\n\n            if(a===null)missing_origin++;\n\n            if(b===null)missing_destination++;\n\n            const type=(i,j)=>\n                j>i?\'up\':j<i?\'down\':\'same\';\n\n            if(a!==null&&b!==null){\n\n                complete++;\n\n                matrix[a][b]++;\n\n                const k=type(a,b);\n\n                counts[k]++;\n\n                if(k!==\'same\')counts.mobile++;\n            }\n\n            const possible=new Set();\n\n            for(const i of a===null?all:[a])\n                for(const j of b===null?all:[b])\n                    possible.add(type(i,j));\n\n            for(const k of keys){\n\n                const yes=[...possible].map(\n                    v=>k===\'mobile\'?v!==\'same\':v===k\n                );\n\n                bounds[k].min+=Number(\n                    yes.every(Boolean)\n                );\n\n                bounds[k].max+=Number(\n                    yes.some(Boolean)\n                );\n            }\n        }\n\n        return {\n            total:rows.length,\n            complete,\n            missing_origin,\n            missing_destination,\n            missing_either:rows.length-complete,\n            imputed_cells,\n            matrix,\n            counts,\n            bounds\n        };\n    }\n\n    return {\n        baseline:calc(false),\n        scenario:calc(true)\n    };\n}\n\n\nasync function h65Experiment(scope,table,shock){\n\n    if(\n        scope.world!==\'synthetic\'\n        ||scope.method!==\'6.0F\'\n        ||scope.context?.world!==\'historical\'\n    )throw Error(\'Synthetic scope required\');\n\n    const input={scope,table};\n\n    const run={\n\n        method:\'6.0F-cohort-mobility-v1\',\n\n        world:\'synthetic\',\n\n        input,\n\n        input_sha256:await h50Hash(input),\n\n        parameters:{shock,seed:null},\n\n        result:h65Solve(table,shock),\n\n        assumptions:[\n\n            \'One equally weighted distinct pair per record; class order is researcher-defined, lowest to highest.\',\n\n            \'Null is unknown, not a class. Bounds are marginal over all allowed completions of this fixed cohort.\',\n\n            \'Scenario assigns only missing origin/destination cells to selected classes; no historical imputation or population inference.\'\n        ],\n\n        historical_verification:false,\n\n        automatic_claim_creation:false\n    };\n\n    return {\n        ...run,\n        fingerprint:await h50Hash(run)\n    };\n}\n\n\nasync function h65Verify(run){\n\n    if(\n        run.world!==\'synthetic\'\n        ||run.method!==\'6.0F-cohort-mobility-v1\'\n        ||h54Json(\n            await h65Experiment(\n                run.input.scope,\n                run.input.table,\n                run.parameters.shock\n            )\n        )!==h54Json(run)\n    )throw Error(\'Experiment integrity mismatch\');\n\n    return run;\n}\n\n\n/* REUSE_CERTIFIED_ARCHIVE */\n\nconst h65Cache=new Map();\n\nfunction h65Panel(host,d,s){\n\n    const base=h50Scope(s);\n\n    const scope={\n        world:\'synthetic\',\n        method:\'6.0F\',\n        context:base\n    };\n\n    const key=h54Json(scope);\n\n    const box=E(\'details\',null,\'h65-panel\');\n\n    box.append(\n        E(\'summary\',\'Εργαστήριο κοινωνικής κινητικότητας\'),\n        E(\'strong\',\'ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Κοινωνική κινητικότητα\'),\n        E(\'p\',\n            \'Τα διαγενεακά ζεύγη εισάγονται \'+\n            \'από τον ερευνητή. Δεν αποτελούν \'+\n            \'ιστορικά δεδομένα της επιλεγμένης οντότητας.\')\n    );\n\n    host.append(box);\n\n    if(base.world!==\'historical\')return;\n\n    const example={"classes": ["Κατώτερη", "Μεσαία", "Ανώτερη"], "cohort": "Συνθετικό παράδειγμα έξι ζευγών", "mapping_version": "demo-v1", "unit": "parent-child pair", "rows": [{"id": "0", "origin": 0, "destination": 1}, {"id": "1", "origin": 2, "destination": 0}, {"id": "2", "origin": 1, "destination": 1}, {"id": "3", "origin": null, "destination": 2}, {"id": "4", "origin": 0, "destination": null}, {"id": "5", "origin": null, "destination": null}]};\n\n    if(!h65Cache.has(key)){\n\n        if(h65Cache.size>=6)\n            h65Cache.delete(\n                h65Cache.keys().next().value\n            );\n\n        h65Cache.set(key,{\n            table:JSON.stringify(example,null,2),\n            shock:\'[0,1]\',\n            run:null\n        });\n    }\n\n    const model=h65Cache.get(key);\n\n    const table=E(\'textarea\');\n\n    table.className=\'h65-table\';\n\n    table.value=model.table;\n\n    table.maxLength=100000;\n\n    table.setAttribute(\n        \'aria-label\',\'Συνθετικά διαγενεακά ζεύγη\'\n    );\n\n    const shock=E(\'input\');\n\n    shock.className=\'h65-shock\';\n\n    shock.value=model.shock;\n\n    shock.maxLength=200;\n\n    shock.setAttribute(\n        \'aria-label\',\'Υποθετική συμπλήρωση άγνωστης τάξης\'\n    );\n\n    const output=E(\'div\',null,\'h65-output\');\n\n    const history=E(\'div\',null,\'h65-history\');\n\n    const message=E(\'p\',null,\'h65-message\');\n\n    message.setAttribute(\'role\',\'status\');\n\n    let serial=0;\n\n    function guard(token){\n\n        if(\n            token!==serial\n            ||!box.isConnected\n            ||!dialog.open\n            ||h54Json(h50Scope(S.get()))!==h54Json(base)\n        )throw Error(\'Experiment context changed\');\n    }\n\n    function invalidate(){\n\n        serial++;\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        model.run=null;\n\n        output.replaceChildren();\n\n        delete box.dataset.fingerprint;\n\n        delete box.dataset.archived;\n\n        box.dataset.ready=\'false\';\n    }\n\n    table.addEventListener(\'input\',invalidate);\n\n    shock.addEventListener(\'input\',invalidate);\n\n\n\n\n\n    function show(run){\n\n        const t=run.input.table;\n\n        const r=run.result;\n\n        table.value=JSON.stringify(t,null,2);\n\n        shock.value=JSON.stringify(\n            run.parameters.shock\n        );\n\n        model.table=table.value;\n\n        model.shock=shock.value;\n\n        output.replaceChildren();\n\n        box.dataset.ready=\'true\';\n\n        box.dataset.fingerprint=run.fingerprint;\n\n        box.dataset.inputHash=run.input_sha256;\n\n        box.dataset.result=JSON.stringify(r);\n\n        box.dataset.world=\'synthetic\';\n\n        delete box.dataset.archived;\n\n        output.append(\n            E(\'h4\',t.cohort),\n            E(\'small\',\n                \'Μονάδα: \'+t.unit+\n                \' · Ταξινόμηση: \'+t.mapping_version),\n            E(\'p\',\n                \'Οι τάξεις είναι διατεταγμένες \'+\n                \'από τη χαμηλότερη προς την υψηλότερη.\')\n        );\n\n        const labels={\n            up:\'Ανοδική κινητικότητα\',\n            down:\'Καθοδική κινητικότητα\',\n            same:\'Διατήρηση τάξης\',\n            mobile:\'Συνολική κινητικότητα\'\n        };\n\n        const pct=(a,b)=>\n            b?((100*a/b).toFixed(2)+\'%\'):\'Άγνωστο\';\n\n        for(const [label,data] of [\n            [\'Αρχικό δείγμα\',r.baseline],\n            [\'Συνθετικό σενάριο\',r.scenario]\n        ]){\n\n            const section=E(\'section\');\n\n            section.append(\n                E(\'h4\',label),\n                E(\'p\',\n                    \'Πλήρη ζεύγη: \'+data.complete+\n                    \' / \'+data.total),\n                E(\'p\',\n                    \'Άγνωστη αρχική τάξη: \'+\n                    data.missing_origin+\n                    \' · Άγνωστη επόμενη τάξη: \'+\n                    data.missing_destination),\n                E(\'p\',\n                    \'Υποθετικά συμπληρωμένα πεδία: \'+\n                    data.imputed_cells)\n            );\n\n            const scroll=E(\'div\',null,\'h65-scroll\');\n\n            const grid=E(\'table\');\n\n            const head=E(\'thead\');\n\n            const header=E(\'tr\');\n\n            for(const name of [\n                \'Αρχική / Επόμενη\',...t.classes\n            ]){\n\n                const th=E(\'th\',name);\n\n                th.scope=\'col\';\n\n                header.append(th);\n            }\n\n            head.append(header);\n\n            grid.append(head);\n\n            const body=E(\'tbody\');\n\n            data.matrix.forEach((row,i)=>{\n\n                const tr=E(\'tr\');\n\n                const th=E(\'th\',t.classes[i]);\n\n                th.scope=\'row\';\n\n                tr.append(th);\n\n                for(const v of row)\n                    tr.append(E(\'td\',String(v)));\n\n                body.append(tr);\n            });\n\n            grid.append(body);\n\n            scroll.append(grid);\n\n            section.append(scroll);\n\n            for(const [k,name] of Object.entries(labels)){\n\n                const b=data.bounds[k];\n\n                section.append(\n                    E(\'h4\',name),\n                    E(\'p\',\n                        \'Μεταξύ πλήρων ζευγών: \'+\n                        data.counts[k]+\' / \'+data.complete+\n                        \' (\'+pct(\n                            data.counts[k],\n                            data.complete\n                        )+\')\'),\n                    E(\'p\',\n                        \'Εφικτό εύρος στο συγκεκριμένο δείγμα: \'+\n                        b.min+\'–\'+b.max+\n                        \' / \'+b.denominator+\n                        \' (\'+pct(b.min,b.denominator)+\n                        \'–\'+pct(b.max,b.denominator)+\')\')\n                );\n            }\n\n            output.append(section);\n        }\n\n        output.append(\n\n            E(\'small\',\n                \'Τα όρια κάθε δείκτη υπολογίζονται χωριστά. \'+\n                \'Δεν είναι διαστήματα εμπιστοσύνης ούτε \'+\n                \'εκτιμήσεις κοινωνικής κινητικότητας του πληθυσμού.\'),\n\n            E(\'small\',\n                \'Η συνθετική συμπλήρωση αφορά μόνο άγνωστα \'+\n                \'πεδία, χωρίς αλλαγή των αρχικών παρατηρήσεων.\'),\n\n            E(\'small\',\n                \'Οι κοινωνικές τάξεις ορίζονται από τον ερευνητή. \'+\n                \'Δεν εξάγονται αυτόματα από επώνυμα ή επαγγέλματα.\'),\n\n            E(\'small\',\'Input SHA-256: \'+run.input_sha256),\n\n            E(\'small\',\'Experiment SHA-256: \'+run.fingerprint),\n\n            B(\n                \'Αρχειοθέτηση πειράματος\',\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error(\'Stale experiment\');\n\n                    const token=serial;\n\n                    guard(token);\n\n                    const saved=await h65Save(run);\n\n                    guard(token);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=saved.created\n                        ?\'Το πείραμα αποθηκεύτηκε.\'\n                        :\'Υπάρχει ήδη το ίδιο πείραμα.\';\n\n                    await refreshHistory();\n                },\n                \'h65-save\'\n            ),\n\n            B(\n                \'Εξαγωγή αναπαραγώγιμου πειράματος\',\n                async()=>{\n\n                    if(model.run!==run)\n                        throw Error(\'Stale experiment\');\n\n                    await h65Verify(run);\n\n                    h60Download(run);\n                },\n                \'h65-export\'\n            )\n        );\n    }\n\n\n    async function run(){\n\n        invalidate();\n\n        const token=serial;\n\n        try{\n\n            const result=await h65Experiment(\n                scope,\n                JSON.parse(table.value),\n                JSON.parse(shock.value)\n            );\n\n            guard(token);\n\n            model.run=result;\n\n            show(result);\n\n            message.textContent=\n                \'Ο υπολογισμός ολοκληρώθηκε.\';\n\n        }catch(e){\n\n            if(token===serial&&box.isConnected)\n                message.textContent=String(e.message||e);\n        }\n    }\n\n    async function refreshHistory(){\n\n        const token=serial;\n\n        const rows=await h60Catalog(scope);\n\n        guard(token);\n\n        history.replaceChildren();\n\n        const select=E(\'select\');\n\n        select.className=\'h65-history-select\';\n\n        select.setAttribute(\n            \'aria-label\',\'Συνθετικά πειράματα κινητικότητας\'\n        );\n\n        for(const r of rows){\n\n            const o=E(\n                \'option\',\n                r.saved_at+\' · \'+r.fingerprint.slice(0,12)\n            );\n\n            o.value=r.fingerprint;\n\n            select.append(o);\n        }\n\n        history.append(\n            E(\'p\',\'Αποθηκευμένα πειράματα: \'+rows.length),\n            select,\n            B(\n                \'Επαναφορά πειράματος\',\n                async()=>{\n\n                    const r=rows.find(\n                        v=>v.fingerprint===select.value\n                    );\n\n                    if(\n                        !r\n                        ||r.world!==\'synthetic\'\n                        ||r.scopeKey!==key\n                        ||r.fingerprint!==r.run.fingerprint\n                    )throw Error(\'Archive identity mismatch\');\n\n                    const token=++serial;\n\n                    const restored=await h65Verify(r.run);\n\n                    guard(token);\n\n                    model.run=restored;\n\n                    show(restored);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=\n                        \'Το πείραμα επαληθεύτηκε.\';\n                },\n                \'h65-load\'\n            )\n        );\n    }\n\n    box.append(\n        E(\'h4\',\'Ορισμός κοινωνικής ομάδας και ταξινόμησης\'),\n        E(\'p\',\n            \'origin: αρχική κοινωνική τάξη, \'+\n            \'destination: επόμενη κοινωνική τάξη, \'+\n            \'null: άγνωστη τάξη.\'),\n        E(\'small\',\n            \'Υποστηρίζονται 2–8 διατεταγμένες τάξεις και \'+\n            \'έως 500 αυτοτελή ζεύγη.\'),\n        table,\n        E(\'h4\',\'Σενάριο [origin, destination]: -1 = διατήρηση αγνώστου\'),\n        shock,\n        B(\n            \'Υπολογισμός κοινωνικής κινητικότητας\',\n            run,\n            \'h65-run\'\n        ),\n        B(\n            \'Επαναφορά αρχικού παραδείγματος\',\n            ()=>{\n                table.value=JSON.stringify(example,null,2);\n                shock.value=\'[0,1]\';\n                invalidate();\n            }\n        ),\n        B(\n            \'Ιστορικό πειραμάτων κινητικότητας\',\n            refreshHistory,\n            \'h65-history-button\'\n        ),\n        message,output,history\n    );\n\n    if(model.run)show(model.run);\n}\n\n\n\n\n/* Historical institutional inventory; no inferred authority. */\n\nfunction h65Institution(host,d,s){\n\n    const base=h50Scope(s);\n\n    const key=h54Json(base);\n\n    const box=E(\'details\',null,\'h65-institution\');\n\n    box.append(\n\n        E(\'summary\',\'Εργαστήριο θεσμικής ιστορίας\'),\n\n        E(\'p\',\n            \'Καταγεγραμμένοι ρόλοι, οικογενειακές \'+\n            \'και θεσμικές σχέσεις με αυτοτελή τεκμηρίωση.\')\n    );\n\n    host.append(box);\n\n    const layers=[\'roles\',\'family\',\'institutions\'];\n\n    if(\n        base.world!==\'historical\'\n        ||(base.category&&!layers.includes(base.category))\n    ){\n\n        box.append(E(\n            \'p\',\n            \'Επίλεξε όλες τις θεματικές, ρόλους, \'+\n            \'οικογένεια ή θεσμικές σχέσεις.\'\n        ));\n\n        return;\n    }\n\n    const selected=base.category\n        ?[base.category]\n        :layers;\n\n    const message=E(\'p\',null,\'h65i-message\');\n\n    message.setAttribute(\'role\',\'status\');\n\n    const output=E(\'div\',null,\'h65i-output\');\n\n    let serial=0;\n\n    function guard(token){\n\n        if(\n            token!==serial\n            ||!box.isConnected\n            ||!dialog.open\n            ||h54Json(h50Scope(S.get()))!==key\n        )throw Error(\'Institutional context changed\');\n    }\n\n    async function capture(){\n\n        const token=++serial;\n\n        box.dataset.ready=\'false\';\n\n        delete box.dataset.fingerprint;\n\n        output.replaceChildren();\n\n        message.textContent=\n            \'Ανάκτηση ιστορικών καταχωρίσεων…\';\n\n        try{\n\n            const groups=[];\n\n            const ids=new Set();\n\n            for(const category of selected){\n\n                const z=await h55Pages(\n                    req,\n                    {\n                        mode:\'ux02_context\',\n                        id:base.id,\n                        year:base.year,\n                        category\n                    },\n                    500,\n                    ()=>guard(token)\n                );\n\n                guard(token);\n\n                if(z.first.node.id!==base.id)\n                    throw Error(\'Entity mismatch\');\n\n                for(const r of z.rows){\n\n                    if(\n                        !r.id\n                        ||ids.has(r.id)\n                        ||r.category!==category\n                        ||(\n                            r.subject!==base.id\n                            &&r.object!==base.id\n                        )\n                    )throw Error(\n                        \'Invalid institutional claim\'\n                    );\n\n                    ids.add(r.id);\n                }\n\n                groups.push({\n                    category,\n                    total:z.first.total,\n                    rows:z.rows\n                });\n            }\n\n            const payload={\n\n                method:\'6.0F-institutional-inventory-v1\',\n\n                world:\'historical\',\n\n                scope:base,\n\n                groups,\n\n                total:ids.size,\n\n                historical_verification:false,\n\n                automatic_claim_creation:false,\n\n                automatic_authority_inference:false,\n\n                limitations:[\n                    \'Stored claims, not independently verified appointments or authority.\',\n                    \'No missing date or tenure inferred.\',\n                    \'No inference of kinship or succession from names or co-occurrence.\',\n                    \'Separate API reads; not a transactional database snapshot.\'\n                ]\n            };\n\n            const result={\n                ...payload,\n                fingerprint:await h50Hash(payload)\n            };\n\n            guard(token);\n\n            const names={\n                roles:\'Ρόλοι και αξιώματα\',\n                family:\'Οικογενειακές σχέσεις\',\n                institutions:\'Θεσμικές σχέσεις\'\n            };\n\n            for(const group of groups){\n\n                const section=E(\'details\');\n\n                section.append(\n                    E(\'summary\',\n                        names[group.category]+\n                        \' · \'+group.total)\n                );\n\n                if(!group.total){\n\n                    section.append(E(\n                        \'p\',\n                        \'Δεν υπάρχουν καταχωρίσεις στο εύρος. \'+\n                        \'Αυτό δεν αποδεικνύει ιστορική απουσία.\'\n                    ));\n                }\n\n                for(const r of group.rows){\n\n                    const article=E(\n                        \'article\',null,\'h65i-record\'\n                    );\n\n                    article.dataset.claimId=r.id;\n\n                    article.append(\n\n                        E(\'strong\',claimText(r)),\n\n                        E(\'p\',\n                            r.predicate+\' · \'+r.decision),\n\n                        E(\'p\',\n                            \'Αναφερόμενη ημερομηνία: \'+\n                            (r.date||\'Άγνωστη\')),\n\n                        E(\'p\',\n                            \'Αναφερόμενη λήξη: \'+\n                            (r.end_date||\'Άγνωστη\')),\n\n                        E(\'small\',\n                            \'Κατάσταση: \'+(r.status||\'Άγνωστη\')),\n\n                        E(\'small\',\n                            \'Πηγή: \'+(r.locator||\'Άγνωστη θέση\')),\n\n                        E(\'small\',r.id)\n                    );\n\n                    if(r.url)\n                        article.append(urlLink(r.url));\n\n                    if(r.pk!=null)\n                        article.append(B(\n                            \'Αρχική καταχώριση\',\n                            ()=>detail(r.pk)\n                        ));\n\n                    for(const p of r.pages||[])\n                        article.append(pageButton(p));\n\n                    section.append(article);\n                }\n\n                output.append(section);\n            }\n\n            output.append(\n\n                E(\'small\',\n                    \'Οι ρόλοι δεν αποδεικνύουν αυτομάτως \'+\n                    \'άσκηση εξουσίας ή πραγματικό έλεγχο.\'),\n\n                E(\'small\',\n                    \'Δεν συμπληρώνονται αυτόματα θητείες, \'+\n                    \'συγγένειες ή θεσμικές αρμοδιότητες.\'),\n\n                E(\'small\',\'SHA-256: \'+result.fingerprint),\n\n                B(\n                    \'Εξαγωγή ιστορικού θεσμικού φακέλου\',\n                    async()=>{\n\n                        guard(token);\n\n                        if(\n                            await h50Hash(payload)\n                            !==result.fingerprint\n                        )throw Error(\'Integrity mismatch\');\n\n                        h50Download(result);\n                    },\n                    \'h65i-export\'\n                )\n            );\n\n            box.dataset.claimSets=JSON.stringify(\n                Object.fromEntries(\n                    groups.map(g=>[\n                        g.category,\n                        g.rows.map(r=>r.id).sort()\n                    ])\n                )\n            );\n\n            box.dataset.fingerprint=result.fingerprint;\n\n            box.dataset.ready=\'true\';\n\n            message.textContent=\n                \'Ιστορικές καταχωρίσεις: \'+ids.size;\n\n        }catch(e){\n\n            if(token===serial&&box.isConnected)\n                message.textContent=String(e.message||e);\n        }\n    }\n\n    box.append(\n        B(\n            \'Ανάκτηση ιστορικού θεσμικού φακέλου\',\n            capture,\n            \'h65i-run\'\n        ),\n        message,\n        output\n    );\n}\n\n'

CSS='\n\n/* ATLAS 6.0F */\n\n.h65-panel{\n    padding:20px;\n    margin:24px 0;\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-left:5px solid #ab763b;\n    border-radius:8px;\n    overflow-wrap:anywhere;\n}\n\n.h65-panel>summary{\n    font:26px Georgia,serif;\n    color:#185a4c;\n    padding:12px 0;\n    cursor:pointer;\n}\n\n.h65-panel>strong{\n    display:block;\n    padding:12px;\n    background:#fff3dc;\n}\n\n.h65-table{\n    width:100%;\n    box-sizing:border-box;\n    min-height:300px;\n    font:13px monospace;\n}\n\n.h65-shock{\n    display:block;\n    width:100%;\n    box-sizing:border-box;\n    margin:12px 0;\n}\n\n.h65-scroll{\n    overflow:auto;\n    max-width:100%;\n}\n\n.h65-scroll table{\n    border-collapse:collapse;\n    width:100%;\n}\n\n.h65-scroll td,.h65-scroll th{\n    border-bottom:1px solid #d6ded5;\n    padding:12px;\n    text-align:left;\n}\n\n.h65-scroll th{\n    background:#f4f4ee;\n}\n\n.h65-panel small{\n    display:block;\n    margin:10px 0;\n    line-height:1.6;\n}\n\n.h65-panel button{\n    margin:6px 3px;\n    max-width:100%;\n    white-space:normal;\n}\n\n.h65-panel pre{\n    white-space:pre-wrap;\n    overflow-wrap:anywhere;\n}\n\n.h65-panel :focus-visible{\n    outline:3px solid #185a4c;\n    outline-offset:3px;\n}\n\n\n\n.h65-output section{\n    padding:14px;\n    margin:14px 0;\n    border:1px solid #d6ded5;\n    border-radius:6px;\n}\n\n.h65-scroll td{\n    white-space:nowrap;\n}\n\n\n\n.h65-institution{\n    padding:20px;\n    margin:24px 0;\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-left:5px solid #185a4c;\n    border-radius:8px;\n    overflow-wrap:anywhere;\n}\n\n.h65-institution>summary{\n    font:26px Georgia,serif;\n    color:#185a4c;\n    cursor:pointer;\n}\n\n.h65i-output details{\n    padding:12px;\n    margin:12px 0;\n    border:1px solid #d6ded5;\n}\n\n.h65i-record{\n    padding:12px;\n    border-bottom:1px solid #d6ded5;\n}\n\n.h65i-record small{\n    display:block;\n    line-height:1.6;\n    margin:6px 0;\n}\n\n.h65-institution button{\n    max-width:100%;\n    white-space:normal;\n    margin:5px;\n}\n\n.h65-institution :focus-visible{\n    outline:3px solid #185a4c;\n    outline-offset:3px;\n}\n\n'

TEST='\n\nconst assert=require(\'node:assert/strict\');\n\nconst crypto=require(\'node:crypto\').webcrypto;\n\n(async()=>{\n\n    const t={"classes": ["\\u039a\\u03b1\\u03c4\\u03ce\\u03c4\\u03b5\\u03c1\\u03b7", "\\u039c\\u03b5\\u03c3\\u03b1\\u03af\\u03b1", "\\u0391\\u03bd\\u03ce\\u03c4\\u03b5\\u03c1\\u03b7"], "cohort": "\\u03a3\\u03c5\\u03bd\\u03b8\\u03b5\\u03c4\\u03b9\\u03ba\\u03cc \\u03c0\\u03b1\\u03c1\\u03ac\\u03b4\\u03b5\\u03b9\\u03b3\\u03bc\\u03b1 \\u03ad\\u03be\\u03b9 \\u03b6\\u03b5\\u03c5\\u03b3\\u03ce\\u03bd", "mapping_version": "demo-v1", "unit": "parent-child pair", "rows": [{"id": "0", "origin": 0, "destination": 1}, {"id": "1", "origin": 2, "destination": 0}, {"id": "2", "origin": 1, "destination": 1}, {"id": "3", "origin": null, "destination": 2}, {"id": "4", "origin": 0, "destination": null}, {"id": "5", "origin": null, "destination": null}]};\n\n    const r=h65Solve(t,[0,1]);\n\n    assert.equal(r.baseline.complete,3);\n\n    assert.deepEqual(\n        r.baseline.matrix,\n        [[0,1,0],[0,1,0],[1,0,0]]\n    );\n\n    assert.deepEqual(\n        r.baseline.counts,\n        {up:1,down:1,same:1,mobile:2}\n    );\n\n    assert.deepEqual(\n        r.baseline.bounds.up,\n        {min:1,max:4,denominator:6}\n    );\n\n    assert.deepEqual(\n        r.baseline.bounds.down,\n        {min:1,max:2,denominator:6}\n    );\n\n    assert.deepEqual(\n        r.baseline.bounds.mobile,\n        {min:2,max:5,denominator:6}\n    );\n\n    assert.deepEqual(\n        r.scenario.counts,\n        {up:4,down:1,same:1,mobile:5}\n    );\n\n    assert.equal(r.scenario.imputed_cells,4);\n\n    assert.deepEqual(\n        h65Solve(t,[-1,-1]).baseline,\n        h65Solve(t,[-1,-1]).scenario\n    );\n\n    assert.throws(\n        ()=>h65Solve(\n            {...t,rows:[t.rows[0],t.rows[0]]},\n            [0,1]\n        )\n    );\n\n    assert.throws(()=>h65Solve(t,[3,0]));\n\n    assert.throws(\n        ()=>h65Solve(\n            {\n                ...t,\n                rows:[{\n                    id:\'x\',origin:4,destination:0\n                }]\n            },\n            [0,1]\n        )\n    );\n\n    const scope={\n        world:\'synthetic\',\n        method:\'6.0F\',\n        context:{world:\'historical\',id:\'a\'}\n    };\n\n    const a=await h65Experiment(scope,t,[0,1]);\n\n    assert.deepEqual(await h65Verify(a),a);\n\n    await assert.rejects(\n        h65Verify({...a,result:{}})\n    );\n\n    assert.equal(\n        (await h65Experiment(\n            scope,t,[2,0]\n        )).input_sha256,\n        a.input_sha256\n    );\n\n    await assert.rejects(\n        h65Experiment(\n            {...scope,world:\'historical\'},\n            t,[0,1]\n        )\n    );\n\n    console.log(\'SOCIAL MOBILITY CORE: 16/16 PASS\');\n\n})().catch(e=>{\n\n    console.error(e);\n\n    process.exitCode=1;\n});\n\n'

def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('60e')

    parent=manifest('60d')

    assert base['version']=='6.0E'

    assert parent['version']=='6.0D'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            '4997ee5cec8f5e171168ae2674c1a9fa0ae42920c64f88c437eb5581cd44df7f',

        'web/style.css':
            '5461bdc407741252e6add80da311144c72fde255091a1ebd066b54164f8ed6f2'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlas60e_permanent',

        ROOT/'qa'/'atlas60e_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED 6.0E BASELINE: PASS')

    return old,chain[0],chain,base




def qa_parts(chain):

    q60d,q60c,c60d,b60d=chain

    assert b60d['version']=='6.0D'

    q60c_again,q60b,c60c,b60c=c60d

    assert b60c['version']=='6.0C'

    assert c60c[-1]['version']=='6.0B'

    assert callable(q60b.qa_parts)

    result=q60b.qa_parts(c60c[2])

    assert len(result)==4

    q05,inner,q43,q=result

    assert callable(q.browser_qa)

    assert callable(q05.protected)

    print('QA DEPENDENCY RESOLUTION: PASS')

    return result






def independent(table,shock):

    from itertools import product

    n=len(table['classes'])

    total=len(table['rows'])

    keys=('up','down','same','mobile')

    def calc(scenario):

        pairs=[
            (r['origin'],r['destination'])
            for r in table['rows']
        ]

        filled=[
            tuple(
                shock[j]
                if scenario and v is None and shock[j]>=0
                else v
                for j,v in enumerate(pair)
            )
            for pair in pairs
        ]

        known=[
            (a,b)
            for a,b in filled
            if a is not None and b is not None
        ]

        def test(k,a,b):

            return {
                'up':b>a,
                'down':b<a,
                'same':b==a,
                'mobile':b!=a
            }[k]

        possibilities=[
            list(product(
                range(n) if a is None else [a],
                range(n) if b is None else [b]
            ))
            for a,b in filled
        ]

        bounds={}

        for k in keys:

            vals=[
                [
                    int(test(k,a,b))
                    for a,b in opts
                ]
                for opts in possibilities
            ]

            bounds[k]=dict(
                min=sum(map(min,vals)),
                max=sum(map(max,vals)),
                denominator=total
            )

        return dict(

            total=total,

            complete=len(known),

            missing_origin=sum(
                a is None for a,b in filled
            ),

            missing_destination=sum(
                b is None for a,b in filled
            ),

            missing_either=total-len(known),

            imputed_cells=sum(
                v is None and w is not None
                for p,q in zip(pairs,filled)
                for v,w in zip(p,q)
            ),

            matrix=[
                [
                    known.count((i,j))
                    for j in range(n)
                ]
                for i in range(n)
            ],

            counts={
                k:sum(
                    test(k,a,b)
                    for a,b in known
                )
                for k in keys
            },

            bounds=bounds
        )

    return dict(
        baseline=calc(False),
        scenario=calc(True)
    )





def patch_js(source):

    a=source.index('async function h64Save(run){')

    b=source.index('const h64Cache',a)

    archive=source[a:b].replace(

        'h64Save','h65Save'

    ).replace(

        'h64Verify','h65Verify'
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

    anchor='h64Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        anchor+
        '\n    h65Panel(box,d,s);'+
        '\n    h65Institution(box,d,s);',

        1
    )

    return source[:a]+section+source[b:]





def core_qa(source,backup,node):

    from itertools import product

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    core=(

        source[a:b]

        +"const h54Json=x=>JSON.stringify(h50Canonical(x));\n"

        +JS[:JS.index('/* REUSE_CERTIFIED_ARCHIVE */')]
    )

    test=backup/'test60f.js'

    test.write_text(core+'\n'+TEST,encoding='utf-8')

    subprocess.run([node,str(test)],check=True)

    cases=[]

    for n in (2,3,5,8):

        for pairs in (

            list(product(range(n),repeat=2)),

            list(product(
                [None,*range(n)],repeat=2
            )),

            [(None,None)]
        ):

            table=dict(

                classes=[str(i) for i in range(n)],

                cohort='test',

                mapping_version='v1',

                unit='pair',

                rows=[
                    dict(id=str(i),origin=a,destination=b)
                    for i,(a,b) in enumerate(pairs)
                ]
            )

            for shock in (

                [-1,-1],

                [0,n-1],

                [n-1,0],

                [0,-1]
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

        h65Solve(c.table,c.shock),

        c.expected
    );
}

console.log(

    'INDEPENDENT MOBILITY SCENARIOS:',

    cases.length+'/'+cases.length,'PASS'
);

"""

    test2=backup/'independent60f.js'

    test2.write_text(script,encoding='utf-8')

    subprocess.run([node,str(test2)],check=True)





def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def run60f(c):

        if FULL:
            prior(c)

        started=time.perf_counter()

        print('=== ATLAS 6.0F TARGETED BROWSER QA ===')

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
            'SOCIAL MOBILITY ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h65-panel')",
            'SOCIAL MOBILITY WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        c.ev(
            "document.querySelector('.h65-panel').open=true;true"
        )

        table=c.ev(
            "JSON.parse(document.querySelector('.h65-table').value)"
        )



        requests=len(c.responses)

        assert c.ev("""
            (()=>{

                const k='__atlas60fRequestProbe';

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

                    const e=document.querySelector('.h65-panel');

                    return {
                        fingerprint:e.dataset.fingerprint,
                        inputHash:e.dataset.inputHash,
                        world:e.dataset.world,
                        result:JSON.parse(e.dataset.result)
                    };
                })()
            """)

        q.click(c,'.h65-run')

        q.wait(
            c,
            "document.querySelector('.h65-panel')"
            "?.dataset.ready==='true'",
            'SOCIAL MOBILITY EXPERIMENT'
        )

        first=summary()

        assert first['world']=='synthetic'

        assert first['result']==independent(table,[0,1])

        assert c.ev('AGUX.state()')==state

        print('INDEPENDENT SOCIAL MOBILITY SOLUTION: PASS')

        c.ev("""
            (()=>{

                const e=document.querySelector('.h65-shock');

                e.value='[2,0]';

                e.dispatchEvent(new Event('input'));

                return true;
            })()
        """)

        assert not c.ev(
            "!!document.querySelector('.h65-export')"
        )

        q.click(c,'.h65-run')

        q.wait(
            c,
            "document.querySelector('.h65-panel')"
            "?.dataset.ready==='true'",
            'SOCIAL MOBILITY SHOCK RECOMPUTATION'
        )

        final=summary()

        assert final['inputHash']==first['inputHash']

        assert final['fingerprint']!=first['fingerprint']

        assert final['result']==independent(table,[2,0])



        probe=c.ev("""
            (()=>{

                const k='__atlas60fRequestProbe';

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

        q.click(c,'.h65-save')

        q.wait(
            c,
            "document.querySelector('.h65-panel')"
            "?.dataset.archived==='true'",
            'SOCIAL MOBILITY ARCHIVE'
        )

        q.click(c,'.h65-save')

        q.wait(
            c,
            "document.querySelector('.h65-message')"
            "?.innerText.includes('Υπάρχει ήδη')",
            'SOCIAL MOBILITY DEDUPLICATION'
        )

        for mode in ('profile','canvas','desk'):

            q.click(c,'.ux01-modes [data-mode='+mode+']')

            q.wait(
                c,
                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+json.dumps(mode),
                'SOCIAL MOBILITY CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(state,mode=mode)

        assert summary()==final

        q.click(c,'.ux01-close')

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?mobility60f=1'}
        )

        q.wait(
            c,
            "document.readyState==='complete'"
            "&&!!document.querySelector('.ux06-resume')"
            "&&!document.querySelector('.ux06-resume').disabled",
            'SOCIAL MOBILITY RESUME'
        )

        q.click(c,'.ux06-resume')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h65-panel')",
            'SOCIAL MOBILITY AFTER RELOAD'
        )

        c.ev(
            "document.querySelector('.h65-panel').open=true;true"
        )

        q.click(c,'.h65-history-button')

        q.wait(
            c,
            "document.querySelectorAll("
            "'.h65-history-select option').length===1",
            'PERSISTENT SOCIAL MOBILITY CATALOG'
        )

        q.click(c,'.h65-load')

        q.wait(
            c,
            "document.querySelector('.h65-panel')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.h65-panel')"
            ".dataset.archived==='true'",
            'REVALIDATED SOCIAL MOBILITY EXPERIMENT'
        )

        assert summary()==final

        assert c.ev('AGUX.state()')==state



        assert state['facet'] in (
            '','roles','family','institutions'
        )

        categories=(
            [state['facet']]
            if state['facet']
            else ['roles','family','institutions']
        )

        expected={}

        for category in categories:

            params=dict(
                mode='ux02_context',
                id=NIBID,
                year=state['year'],
                category=category,
                offset='0'
            )

            first=q.get(params)

            ids=[]

            for offset in range(0,first['total'],25):

                page=q.get(
                    dict(params,offset=str(offset))
                )

                ids.extend(r['id'] for r in page['rows'])

            assert len(ids)==first['total']

            assert len(ids)==len(set(ids))

            expected[category]=sorted(ids)

        c.ev(
            "document.querySelector('.h65-institution')"
            ".open=true;true"
        )

        q.click(c,'.h65i-run')

        try:

            q.wait(

                c,

                "document.querySelector('.h65-institution')"
                "?.dataset.ready==='true'",

                'REAL HISTORICAL INSTITUTIONAL INVENTORY',

                timeout=60
            )

        except AssertionError:

            print(
                'INSTITUTIONAL STATUS:',
                c.ev(
                    "document.querySelector('.h65i-message')"
                    "?.innerText"
                )
            )

            raise

        actual=c.ev(
            "JSON.parse(document.querySelector("
            "'.h65-institution').dataset.claimSets)"
        )

        assert actual==expected

        assert c.ev('AGUX.state()')==state

        print(
            'REAL INSTITUTIONAL CLAIM COUNTS:',
            json.dumps({
                k:len(v)
                for k,v in actual.items()
            })
        )

        print('EXACT INSTITUTIONAL CLAIM SETS: PASS')

        print('HISTORICAL CONTEXT PRESERVED: PASS')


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

        print('ATLAS 6.0F BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60f





def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('60f')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE 6.0F QA: PASS')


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


    for category in ('roles','family','institutions'):

        tests['institutional_'+category]=dict(

            mode='ux02_context',

            id=NIBID,

            year='',

            category=category,

            offset='0'
        )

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

    candidate=backup/'candidate60f.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlas60f_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60f_manifest.json'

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

            version='6.0F',

            previous_version='6.0E',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in originals
            },

            database_hashes=base['database_hashes'],

            qa_profile='full' if FULL else 'targeted',

            regression_modules=sorted(tests),

            full_cumulative_browser_regression=FULL,

            smart_qa_policy_version=5,

            synthetic_social_mobility=True,

            researcher_defined_class_order=True,

            transition_count_matrix=True,

            complete_pair_denominator=True,

            exact_marginal_missingness_bounds=True,

            explicit_synthetic_missing_cell_scenarios=True,

            independent_scenario_count=48,

            persistent_synthetic_archive=True,

            archive_reproduction_after_reload=True,

            real_institutional_claim_inventory=True,

            family_role_institution_claim_separation=True,

            historical_claim_provenance=True,

            institutional_export=True,

            historical_cohort_dataset=False,

            population_mobility_inference=False,

            automatic_kinship_inference=False,

            automatic_authority_inference=False,

            automatic_tenure_completion=False,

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

        print('CERTIFIED 6.0E RESTORED: PASS')

        raise







    print('ATLAS 6.0F: CERTIFIED')

    print('CERTIFICATION PROFILE:', 'FULL' if FULL else 'TARGETED')

    print('SOCIAL MOBILITY LABORATORY: ENABLED')

    print('TRANSITION COUNT MATRICES: ENABLED')

    print('EXACT MISSINGNESS BOUNDS: ENABLED')

    print('SYNTHETIC CLASS SCENARIOS: ENABLED')

    print('INDEPENDENT MOBILITY VALIDATION: PASS')

    print('REAL INSTITUTIONAL INVENTORY: ENABLED')

    print('FAMILY AND ROLE CLAIM PROVENANCE: PRESERVED')

    print('INSTITUTIONAL EXPORT: ENABLED')

    print('HISTORICAL COHORT DATASET: NOT INTEGRATED')

    print('AUTOMATIC AUTHORITY INFERENCE: DISABLED')

    print('AUTOMATIC KINSHIP INFERENCE: DISABLED')

    print('SMART QA V5: ENABLED')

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