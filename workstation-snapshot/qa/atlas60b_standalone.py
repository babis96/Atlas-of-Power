# SMART QA HOTFIX 02
from pathlib import Path
from datetime import datetime
from fractions import Fraction
import hashlib,json,sys
import importlib.util,subprocess,shutil,socket

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

JS='\n\n/* ATLAS 6.0B CAPITAL CONCENTRATION LABORATORY */\n\nconst h61Path=__SNAPSHOT_PATH__;\n\n\n\nfunction h61List(scope,response,path){\n\n    if(\n        scope.world!==\'historical\'\n        ||scope.method!==\'6.0B\'\n        ||![\'\',\'accepted\'].includes(scope.review)\n        ||response.seed?.id!==scope.id\n        ||!Number.isSafeInteger(\n            response.totals?.snapshots\n        )\n        ||response.totals.snapshots<0\n        ||response.totals.snapshots>25\n        ||JSON.stringify(path)!==\'["snapshots"]\'\n    )throw Error(\'Invalid capital scope\');\n\n    const raw=response.snapshots;\n\n    if(\n        !Array.isArray(raw)\n        ||raw.length!==response.totals.snapshots\n    )throw Error(\'Incomplete snapshot set\');\n\n    const flagged=v=>\n        Array.isArray(v)\n        ?v.length>0\n        :v&&typeof v===\'object\'\n            ?Object.keys(v).length>0\n            :!!v&&v!==\'false\'&&v!==\'0\'&&v!==\'none\';\n\n    const rows=raw.map(r=>({\n\n        ...r,\n\n        date:r.day,\n\n        conflicting:[\n            \'conflict\',\n            \'conflicting\',\n            \'conflicts\',\n            \'over_100\',\n            \'invalid\',\n            \'invalid_shares\',\n            \'blocked\'\n        ].some(k=>flagged(r[k]))\n    }));\n\n    if(rows.some(r=>\n        typeof r.date!==\'string\'\n        ||!/^\\d{4}-\\d{2}-\\d{2}$/.test(r.date)\n        ||(\n            scope.year\n            &&!r.date.startsWith(scope.year+\'-\')\n        )\n    ))throw Error(\'Incompatible snapshot date\');\n\n    return rows;\n}\n\nfunction h61Numbers(row){\n\n    const t=row.subtotal_bps;\n\n    const m=/^(\\d+)(?:\\/(\\d+)|\\.(\\d+))?$/\n        .exec(String(row.reported_square_sum));\n\n    if(\n        !Number.isSafeInteger(t)\n        ||t<0||t>10000||!m\n        ||row.conflict===true\n        ||row.conflicting===true\n    )throw Error(\'Unusable source subtotal\');\n\n    const d=m[3]\n        ?10n**BigInt(m[3].length)\n        :BigInt(m[2]||1);\n\n    const n=(\n        m[3]\n        ?BigInt(m[1]+m[3])\n        :BigInt(m[1])\n    )*10000n;\n\n    if(d===0n||n%d!==0n)\n        throw Error(\'Invalid squared-share precision\');\n\n    const s=Number(n/d);\n\n    if(\n        !Number.isSafeInteger(s)\n        ||s<t||s>t*t\n    )throw Error(\'Invalid squared-share sum\');\n\n    return {t,s,r:10000-t};\n}\n\n\nasync function h61Experiment(\n    scope,response,path,index,k\n){\n\n    const rows=h61List(scope,response,path);\n\n    if(\n        !Number.isInteger(index)\n        ||index<0||index>=rows.length\n    )throw Error(\'Invalid snapshot selection\');\n\n    const row=rows[index];\n\n    const {t,s,r}=h61Numbers(row);\n\n    const max=Math.min(r,100);\n\n    if(\n        !Number.isInteger(k)\n        ||(r===0?k!==0:k<1||k>max)\n    )throw Error(\'Invalid synthetic owner count\');\n\n    function split(n){\n\n        if(!n)return {\n            unknown_owners:0,\n            allocation_bps:[],\n            hhi_numerator:s\n        };\n\n        const q=Math.floor(r/n);\n\n        const rem=r%n;\n\n        return {\n            unknown_owners:n,\n            allocation_bps:Array.from(\n                {length:n},\n                (_,i)=>q+(i<rem?1:0)\n            ),\n            hhi_numerator:\n                s+(n-rem)*q*q+rem*(q+1)*(q+1)\n        };\n    }\n\n    const input={scope,response,path,index};\n\n    const payload={\n\n        method:\'6.0B-residual-concentration-v1\',\n\n        world:\'synthetic\',\n\n        input,\n\n        input_sha256:await h50Hash(input),\n\n        parameters:{\n            unknown_owners:k,\n            seed:null\n        },\n\n        units:\n            \'HHI points (numerator / 10000); shares in basis points\',\n\n        estimand:\n            \'conditional concentration of one source-scoped reported equity distribution\',\n\n        reported:{\n            subtotal_bps:t,\n            square_sum_bps2:s,\n            residual_bps:r,\n            complete_certified:false\n        },\n\n        conditional_bounds:{\n            continuous_infimum_numerator:s,\n            integer_bps_min_numerator:s+r,\n            max_numerator:s+r*r\n        },\n\n        selected:split(k),\n\n        sweep:r\n            ?Array.from(\n                {length:max},(_,i)=>split(i+1)\n            )\n            :[split(0)],\n\n        assumptions:[\n\n            \'Reported shares are distinct, non-overlapping holdings in one fixed equity denominator.\',\n\n            \'Residual allocated only to new distinct owners; no change to recorded shares.\',\n\n            \'Shares in scenario are integer basis points; equal split up to rounding.\'\n        ],\n\n        limitations:[\n\n            \'Bounds conditional on distinct holders and fixed denominator, not unconditional historical estimates.\',\n\n            \'A 100% subtotal is not independent proof of completeness or owner identity.\',\n\n            \'Source scopes never merged. No voting, ultimate ownership, legal control or causality inferred.\'\n        ],\n\n        historical_verification:false,\n\n        automatic_claim_creation:false\n    };\n\n    return {\n        ...payload,\n        fingerprint:await h50Hash(payload)\n    };\n}\n\nasync function h61Verify(run){\n\n    if(\n        run.method!==\'6.0B-residual-concentration-v1\'\n        ||run.world!==\'synthetic\'\n    )throw Error(\'Wrong experiment type\');\n\n    const rebuilt=await h61Experiment(\n        run.input.scope,\n        run.input.response,\n        run.input.path,\n        run.input.index,\n        run.parameters.unknown_owners\n    );\n\n    if(h54Json(rebuilt)!==h54Json(run))\n        throw Error(\'Capital archive integrity mismatch\');\n\n    return rebuilt;\n}\n\n\n/* Separate scope inside the existing synthetic archive. */\n\nasync function h61Save(run){\n\n    await h61Verify(run);\n\n    const db=await h60Open();\n\n    const scopeKey=h54Json(run.input.scope);\n\n    const record={\n        fingerprint:run.fingerprint,\n        world:\'synthetic\',\n        scopeKey,\n        saved_at:new Date().toISOString(),\n        run\n    };\n\n    const result=await new Promise((resolve,reject)=>{\n\n        const tx=db.transaction(\'runs\',\'readwrite\');\n\n        const store=tx.objectStore(\'runs\');\n\n        let saved=null,problem=null;\n\n        const get=store.get(record.fingerprint);\n\n        get.onsuccess=()=>{\n\n            if(get.result){\n\n                saved={\n                    created:false,\n                    record:get.result\n                };\n\n                return;\n            }\n\n            const count=store.index(\'scopeKey\')\n                .count(scopeKey);\n\n            count.onsuccess=()=>{\n\n                if(count.result>=20){\n\n                    problem=Error(\n                        \'Capital archive limit reached\'\n                    );\n\n                    tx.abort();\n\n                    return;\n                }\n\n                store.add(record);\n\n                saved={created:true,record};\n            };\n        };\n\n        tx.oncomplete=()=>resolve(saved);\n\n        tx.onerror=()=>reject(problem||tx.error);\n\n        tx.onabort=()=>reject(\n            problem||tx.error||Error(\'Archive aborted\')\n        );\n    });\n\n    if(\n        result.record.scopeKey!==scopeKey\n        ||result.record.world!==\'synthetic\'\n        ||result.record.fingerprint!==run.fingerprint\n    )throw Error(\'Capital archive identity mismatch\');\n\n    await h61Verify(result.record.run);\n\n    return result;\n}\n\n\nconst h61Cache=new Map();\n\nfunction h61Panel(host,d,s){\n\n    const base=h50Scope(s);\n\n    const key=h54Json(base);\n\n    const box=E(\'details\',null,\'h61-panel\');\n\n    box.append(\n        E(\'summary\',\'Εργαστήριο συγκέντρωσης κεφαλαίου\'),\n\n        E(\'p\',\n            \'Ανάλυση μετοχικών κατανομών ανά \'+\n            \'ημερομηνία και αυτοτελές τεκμήριο.\'),\n\n        E(\'strong\',\n            \'ΣΥΝΘΕΤΙΚΑ ΣΕΝΑΡΙΑ — όχι ιστορικές συναλλαγές\')\n    );\n\n    host.append(box);\n\n    if(\n        base.world!==\'historical\'\n        ||![\'\',\'ownership\'].includes(base.category)\n    ){\n\n        box.append(E(\n            \'p\',\n            \'Επίλεξε όλες τις θεματικές ή ιδιοκτησία.\'\n        ));\n\n        return;\n    }\n\n    if(!h61Cache.has(key)){\n\n        if(h61Cache.size>=6)\n            h61Cache.delete(\n                h61Cache.keys().next().value\n            );\n\n        h61Cache.set(key,{\n            review:\'\',\n            frozen:null,\n            run:null\n        });\n    }\n\n    const model=h61Cache.get(key);\n\n    const review=options([\n        [\'\',\'Όλες οι επιλέξιμες συμμετοχές\'],\n        [\'accepted\',\'Μόνο αποδεκτές συμμετοχές\']\n    ],\'Εύρος ιστορικών συμμετοχών\');\n\n    review.className=\'h61-review\';\n\n    review.value=model.review;\n\n    const message=E(\'p\',null,\'h61-message\');\n\n    message.setAttribute(\'role\',\'status\');\n\n    const output=E(\'div\',null,\'h61-output\');\n\n    const history=E(\'div\',null,\'h61-history\');\n\n    let serial=0;\n\n    function scope(){\n\n        return {\n            world:\'historical\',\n            method:\'6.0B\',\n            id:base.id,\n            year:base.year,\n            review:review.value\n        };\n    }\n\n    function guard(token){\n\n        if(\n            token!==serial\n            ||!dialog.open\n            ||!box.isConnected\n            ||h54Json(h50Scope(S.get()))!==key\n        )throw Error(\'Capital context changed\');\n    }\n\n    function clear(){\n\n        serial++;\n\n        model.review=review.value;\n\n        model.frozen=null;\n\n        model.run=null;\n\n        output.replaceChildren();\n\n        history.replaceChildren();\n\n        delete box.dataset.fingerprint;\n\n        delete box.dataset.archived;\n\n        box.dataset.ready=\'false\';\n    }\n\n    review.addEventListener(\'change\',clear);\n\n    function number(n){\n\n        return (n/10000).toFixed(4);\n    }\n\n    function show(run){\n\n        output.replaceChildren();\n\n        const rows=h61List(\n            run.input.scope,\n            run.input.response,\n            run.input.path\n        );\n\n        const r=run.reported;\n\n        const bounds=run.conditional_bounds;\n\n        box.dataset.ready=\'true\';\n\n        box.dataset.fingerprint=run.fingerprint;\n\n        box.dataset.inputHash=run.input_sha256;\n\n        box.dataset.index=String(run.input.index);\n\n        box.dataset.world=\'synthetic\';\n\n        box.dataset.reported=JSON.stringify(r);\n\n        box.dataset.bounds=JSON.stringify(bounds);\n\n        box.dataset.selected=JSON.stringify(run.selected);\n\n        box.dataset.sweep=JSON.stringify(run.sweep);\n\n        delete box.dataset.archived;\n\n        const select=E(\'select\');\n\n        select.className=\'h61-snapshot\';\n\n        select.setAttribute(\n            \'aria-label\',\'Αυτοτελές ιστορικό στιγμιότυπο\'\n        );\n\n        for(let i=0;i<rows.length;i++){\n\n            const row=rows[i];\n\n            const option=E(\n                \'option\',\n                row.date+\' · \'+row.subtotal_bps/100+\n                \'% · τεκμήριο \'+(i+1)\n            );\n\n            option.value=String(i);\n\n            try{\n\n                h61Numbers(row);\n\n            }catch(e){\n\n                option.disabled=true;\n\n                option.textContent+=\' · Μη αξιοποιήσιμο\';\n            }\n\n            select.append(option);\n        }\n\n        select.value=String(run.input.index);\n\n        async function change(index,k){\n\n            const token=++serial;\n\n            box.dataset.ready=\'false\';\n\n            delete box.dataset.archived;\n\n            try{\n\n                const next=await h61Experiment(\n                    run.input.scope,\n                    run.input.response,\n                    run.input.path,\n                    index,k\n                );\n\n                guard(token);\n\n                model.run=next;\n\n                show(next);\n\n                message.textContent=\n                    \'Νέο σενάριο στο παγωμένο στιγμιότυπο.\';\n\n            }catch(e){\n\n                if(token===serial&&box.isConnected){\n\n                    model.run=null;\n\n                    delete box.dataset.fingerprint;\n\n                    message.textContent=\n                        String(e.message||e);\n                }\n            }\n        }\n\n        select.addEventListener(\'change\',()=>{\n\n            const index=Number(select.value);\n\n            const v=h61Numbers(rows[index]);\n\n            return change(index,v.r?1:0);\n        });\n\n        const owners=E(\'select\');\n\n        owners.className=\'h61-owners\';\n\n        owners.setAttribute(\n            \'aria-label\',\'Υποθετικός αριθμός νέων μετόχων\'\n        );\n\n        for(const v of run.sweep){\n\n            const option=E(\n                \'option\',\n                String(v.unknown_owners)\n            );\n\n            option.value=String(v.unknown_owners);\n\n            owners.append(option);\n        }\n\n        owners.value=String(\n            run.parameters.unknown_owners\n        );\n\n        owners.addEventListener(\'change\',()=>change(\n            run.input.index,\n            Number(owners.value)\n        ));\n\n        const metrics=E(\'div\',null,\'h61-metrics\');\n\n        for(const [label,value] of [\n\n            [\'Καταγεγραμμένο κεφάλαιο\',\n                (r.subtotal_bps/100).toFixed(2)+\'%\'],\n\n            [\'Υπόλοιπο εκτός στιγμιοτύπου\',\n                (r.residual_bps/100).toFixed(2)+\'%\'],\n\n            [\'Καταγεγραμμένο άθροισμα τετραγώνων\',\n                number(r.square_sum_bps2)],\n\n            [\'HHI συνθετικού σεναρίου\',\n                number(run.selected.hhi_numerator)]\n\n        ]){\n\n            const card=E(\'article\');\n\n            card.append(\n                E(\'strong\',value),\n                E(\'span\',label)\n            );\n\n            metrics.append(card);\n        }\n\n        output.append(\n\n            E(\'h4\',\'Ιστορική μετοχική κατανομή\'),\n\n            select,\n\n            metrics,\n\n            E(\'p\',\n                \'Το 100% των καταγεγραμμένων συμμετοχών \'+\n                \'δεν αποδεικνύει ανεξάρτητα πληρότητα.\'),\n\n            E(\'h4\',\'Υποθετική κατανομή υπολοίπου\'),\n\n            E(\'p\',\n                \'Αριθμός νέων διακριτών μετόχων:\'),\n\n            owners,\n\n            E(\'p\',\n                \'Κάτω όριο με ακρίβεια 1 bps: \'+\n                number(bounds.integer_bps_min_numerator)),\n\n            E(\'p\',\n                \'Άνω όριο με όλο το υπόλοιπο \'+\n                \'σε έναν νέο μέτοχο: \'+\n                number(bounds.max_numerator)),\n\n            E(\'p\',\n                \'Τα όρια ισχύουν μόνο εφόσον οι \'+\n                \'άγνωστοι μέτοχοι είναι διαφορετικοί από \'+\n                \'τους καταγεγραμμένους και ο παρονομαστής \'+\n                \'παραμένει σταθερός.\')\n        );\n\n        const sensitivity=E(\'details\');\n\n        sensitivity.append(E(\n            \'summary\',\'Πλήρης ανάλυση ευαισθησίας\'\n        ));\n\n        const scroll=E(\'div\',null,\'h61-scroll\');\n\n        const table=E(\'table\',null,\'h61-table\');\n\n        const header=E(\'thead\');\n\n        const line=E(\'tr\');\n\n        for(const label of [\n            \'Νέοι μέτοχοι\',\n            \'HHI\',\n            \'Κατανομή υπολοίπου (bps)\'\n        ]){\n\n            const th=E(\'th\',label);\n\n            th.scope=\'col\';\n\n            line.append(th);\n        }\n\n        header.append(line);\n\n        table.append(header);\n\n        const body=E(\'tbody\');\n\n        for(const row of run.sweep){\n\n            const tr=E(\'tr\');\n\n            tr.append(\n                E(\'td\',String(row.unknown_owners)),\n                E(\'td\',number(row.hhi_numerator)),\n                E(\'td\',row.allocation_bps.join(\', \'))\n            );\n\n            body.append(tr);\n        }\n\n        table.append(body);\n\n        scroll.append(table);\n\n        sensitivity.append(scroll);\n\n        output.append(sensitivity);\n\n        const provenance=E(\'details\');\n\n        provenance.append(\n\n            E(\'summary\',\n                \'Ακριβές αρχικό ιστορικό στιγμιότυπο\'),\n\n            E(\'pre\',\n                JSON.stringify(\n                    rows[run.input.index],null,2\n                ))\n        );\n\n        output.append(\n            provenance,\n\n            E(\'small\',\n                \'Ημερομηνίες, πηγές και τάξεις κεφαλαίου \'+\n                \'δεν συγχωνεύονται μεταξύ στιγμιοτύπων.\'),\n\n            E(\'small\',\n                \'Δεν εξάγονται συμπεράσματα για ψήφους, \'+\n                \'τελικό δικαιούχο, πραγματικό έλεγχο \'+\n                \'ή αιτιώδεις σχέσεις.\'),\n\n            E(\'small\',\n                \'Input SHA-256: \'+run.input_sha256),\n\n            E(\'small\',\n                \'Experiment SHA-256: \'+run.fingerprint),\n\n            B(\n                \'Αρχειοθέτηση συνθετικού πειράματος\',\n\n                async()=>{\n\n                    if(\n                        model.run!==run\n                        ||box.dataset.ready!==\'true\'\n                    )throw Error(\'Stale capital experiment\');\n\n                    const token=serial;\n\n                    guard(token);\n\n                    const saved=await h61Save(run);\n\n                    guard(token);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=saved.created\n                        ?\'Το πείραμα αποθηκεύτηκε.\'\n                        :\'Υπάρχει ήδη το ίδιο πείραμα.\';\n\n                    await refreshHistory();\n                },\n\n                \'h61-save\'\n            ),\n\n            B(\n                \'Εξαγωγή πλήρους πειράματος\',\n\n                async()=>{\n\n                    if(\n                        model.run!==run\n                        ||box.dataset.ready!==\'true\'\n                    )throw Error(\'Stale capital experiment\');\n\n                    await h61Verify(run);\n\n                    h60Download(run);\n                },\n\n                \'h61-export\'\n            )\n        );\n    }\n\n    async function refreshHistory(){\n\n        const token=serial;\n\n        const currentScope=scope();\n\n        const rows=await h60Catalog(currentScope);\n\n        guard(token);\n\n        history.replaceChildren();\n\n        const select=E(\'select\');\n\n        select.className=\'h61-history-select\';\n\n        select.setAttribute(\n            \'aria-label\',\'Αποθηκευμένα πειράματα κεφαλαίου\'\n        );\n\n        for(const row of rows){\n\n            const option=E(\n                \'option\',\n                row.saved_at+\' · \'+\n                row.fingerprint.slice(0,12)\n            );\n\n            option.value=row.fingerprint;\n\n            select.append(option);\n        }\n\n        history.append(\n\n            E(\'p\',\n                \'Αποθηκευμένα πειράματα: \'+rows.length),\n\n            select,\n\n            B(\n                \'Άνοιγμα αποθηκευμένου πειράματος\',\n\n                async()=>{\n\n                    const row=rows.find(\n                        r=>r.fingerprint===select.value\n                    );\n\n                    if(\n                        !row\n                        ||row.world!==\'synthetic\'\n                        ||row.scopeKey!==h54Json(scope())\n                        ||row.fingerprint!==row.run.fingerprint\n                    )throw Error(\'Archive scope mismatch\');\n\n                    const token=++serial;\n\n                    const run=await h61Verify(row.run);\n\n                    guard(token);\n\n                    model.frozen=run.input.response;\n\n                    model.run=run;\n\n                    show(run);\n\n                    box.dataset.archived=\'true\';\n\n                    message.textContent=\n                        \'Το πείραμα επαναφέρθηκε \'+\n                        \'και επαληθεύτηκε.\';\n                },\n\n                \'h61-load\'\n            )\n        );\n    }\n\n    async function capture(){\n\n        clear();\n\n        const token=serial;\n\n        const currentScope=scope();\n\n        message.textContent=\n            \'Ανάκτηση μετοχικών στιγμιοτύπων…\';\n\n        try{\n\n            const args={\n                mode:\'economic_discovery\',\n                id:base.id,\n                when:base.year,\n                review:currentScope.review,\n                offset:0\n            };\n\n            const first=await req(args);\n\n            guard(token);\n\n            const rows=h61List(\n                currentScope,first,h61Path\n            );\n\n            const second=await req(args);\n\n            guard(token);\n\n            if(h54Json(first)!==h54Json(second))\n                throw Error(\'Historical capital input changed\');\n\n            const index=rows.findIndex(r=>{\n\n                try{\n\n                    h61Numbers(r);\n\n                    return true;\n\n                }catch(e){\n\n                    return false;\n                }\n            });\n\n            if(index<0){\n\n                message.textContent=\n                    \'Δεν υπάρχουν αξιοποιήσιμες \'+\n                    \'μετοχικές κατανομές στο εύρος. \'+\n                    \'Δεν συμπεραίνεται ιστορική απουσία.\';\n\n                return;\n            }\n\n            const v=h61Numbers(rows[index]);\n\n            const run=await h61Experiment(\n                currentScope,\n                clone(first),\n                h61Path,\n                index,\n                v.r?1:0\n            );\n\n            guard(token);\n\n            model.frozen=first;\n\n            model.run=run;\n\n            show(run);\n\n            message.textContent=\n                \'Η ανάλυση συγκέντρωσης ολοκληρώθηκε.\';\n\n        }catch(e){\n\n            if(token===serial&&box.isConnected){\n\n                message.textContent=\n                    String(e.message||e);\n            }\n        }\n    }\n\n    box.append(\n\n        review,\n\n        B(\n            \'Ανάλυση συγκέντρωσης κεφαλαίου\',\n            capture,\n            \'h61-run\'\n        ),\n\n        B(\n            \'Ιστορικό πειραμάτων κεφαλαίου\',\n            refreshHistory,\n            \'h61-history-button\'\n        ),\n\n        message,history,output\n    );\n\n    if(model.run)show(model.run);\n}\n\n'

CSS=r'''

/* ATLAS 6.0B */

.h61-panel{
    padding:20px;
    margin:24px 0;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-left:5px solid #ab763b;
    border-radius:8px;
    overflow-wrap:anywhere;
}

.h61-panel>summary{
    font:26px Georgia,serif;
    color:#185a4c;
    padding:12px 0;
    cursor:pointer;
}

.h61-metrics{
    display:grid;
    grid-template-columns:
        repeat(auto-fit,minmax(min(100%,140px),1fr));
    gap:10px;
    margin:18px 0;
}

.h61-metrics article{
    background:#f4f4ee;
    border:1px solid #d6ded5;
    padding:14px;
    border-radius:6px;
}

.h61-metrics strong{
    display:block;
    font:32px Georgia,serif;
    color:#185a4c;
}

.h61-metrics span{
    color:#52645d;
    font-size:14px;
}

.h61-output details{
    padding:12px;
    margin:12px 0;
    border:1px solid #d6ded5;
    border-radius:5px;
}

.h61-output summary{
    cursor:pointer;
}

.h61-scroll{
    overflow:auto;
    max-width:100%;
}

.h61-table{
    width:100%;
    border-collapse:collapse;
}

.h61-table th,.h61-table td{
    padding:10px;
    text-align:left;
    border-bottom:1px solid #d6ded5;
}

.h61-table th{
    background:#f4f4ee;
}

.h61-panel pre{
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    max-height:450px;
    overflow:auto;
}

.h61-panel select,.h61-panel button{
    max-width:100%;
    margin:6px 3px;
    white-space:normal;
}

.h61-panel small{
    display:block;
    margin:8px 0;
    line-height:1.6;
}

.h61-panel :focus-visible{
    outline:3px solid #185a4c;
    outline-offset:3px;
}

'''

TEST="\n\nconst assert=require('node:assert/strict');\n\nconst crypto=require('node:crypto').webcrypto;\n\n(async()=>{\n\n    const s={\n        world:'historical',\n        method:'6.0B',\n        id:'a',\n        year:'1965',\n        review:''\n    };\n\n    const g={\n        seed:{id:'a'},\n        totals:{snapshots:1},\n        snapshots:[{\n            day:'1965-06-30',\n            subtotal_bps:9670,\n            reported_square_sum:'64607/20'\n        }]\n    };\n\n    const x=await h61Experiment(\n        s,g,['snapshots'],0,4\n    );\n\n    assert.equal(x.reported.square_sum_bps2,32303500);\n\n    assert.equal(x.reported.residual_bps,330);\n\n    assert.deepEqual(\n        x.selected.allocation_bps,[83,83,82,82]\n    );\n\n    assert.equal(x.selected.hhi_numerator,32330726);\n\n    assert.equal(\n        x.conditional_bounds.max_numerator,32412400\n    );\n\n    assert.equal(\n        x.conditional_bounds.integer_bps_min_numerator,\n        32303830\n    );\n\n    assert.equal(x.sweep.length,100);\n\n    assert.equal(x.world,'synthetic');\n\n    assert.deepEqual(\n        x,await h61Experiment(s,g,['snapshots'],0,4)\n    );\n\n    assert.notEqual(\n        x.fingerprint,\n        (await h61Experiment(\n            s,g,['snapshots'],0,5\n        )).fingerprint\n    );\n\n    await assert.rejects(\n        h61Experiment(s,g,['snapshots'],0,0)\n    );\n\n    await assert.rejects(\n        h61Experiment(\n            {...s,year:'1964'},g,['snapshots'],0,4\n        )\n    );\n\n    await assert.rejects(\n        h61Experiment(\n            {...s},\n            {...g,totals:{snapshots:2}},\n            ['snapshots'],0,4\n        )\n    );\n\n    assert.throws(()=>h61Numbers({\n        subtotal_bps:10001,\n        reported_square_sum:'1'\n    }));\n\n    assert.throws(()=>h61Numbers({\n        subtotal_bps:10,\n        reported_square_sum:'1/3'\n    }));\n\n    const y=await h61Experiment(\n        s,\n        {\n            ...g,\n            snapshots:[{\n                day:'1965-06-30',\n                subtotal_bps:10000,\n                reported_square_sum:'16352/5'\n            }]\n        },\n        ['snapshots'],0,0\n    );\n\n    assert.equal(y.selected.hhi_numerator,32704000);\n\n    await h61Verify(x);\n\n    await assert.rejects(\n        h61Verify({\n            ...x,\n            selected:{\n                ...x.selected,\n                hhi_numerator:0\n            }\n        })\n    );\n\n    \n    await assert.rejects(\n        h61Experiment(\n            s,\n            {\n                ...g,\n                snapshots:[{\n                    ...g.snapshots[0],\n                    conflicts:['duplicate']\n                }]\n            },\n            ['snapshots'],0,4\n        )\n    );\n\n    assert.equal(\n        h61Numbers({\n            subtotal_bps:10000,\n            reported_square_sum:'10000'\n        }).s,\n        100000000\n    );\n\n    console.log('CAPITAL CORE: 20/20 PASS');\n\n\n})().catch(e=>{\n\n    console.error(e);\n\n    process.exitCode=1;\n});\n\n"

def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    baseline=manifest('60a')

    parent=manifest('50f')

    assert baseline['version']=='6.0A'

    assert parent['version']=='5.0F'

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            '10392b3280bce98245c46a2a6d2a9777b96fd9f458d6860825928cfda1c166ce',

        'web/style.css':
            '223b43a198d55777ae5057b46fa4b8bb9078f64917beb08f8d22a9efe1690614'
    })

    assert baseline['source_hashes']==trusted

    assert baseline['database_hashes']==parent['database_hashes']

    path=ROOT/'qa'/'atlas60a_standalone.py'

    spec=importlib.util.spec_from_file_location(
        'atlas60a_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED 6.0A MANIFEST CHAIN: PASS')

    return old,chain,baseline


def qa_parts(chain):

    return chain[1].qa_parts(chain[3])


def capital_params(year='',review=''):

    return dict(
        mode='economic_discovery',
        id=NIBID,
        when=year,
        review=review,
        offset='0'
    )


def locate_snapshots(response):

    assert response['seed']['id']==NIBID

    rows=response['snapshots']

    assert isinstance(rows,list)

    assert len(rows)==response['totals']['snapshots']

    assert all(
        {
            'day',
            'subtotal_bps',
            'reported_square_sum'
        }<=r.keys()
        for r in rows
    )

    return ['snapshots']



def rows_at(response,path):

    assert path==['snapshots']

    rows=response['snapshots']

    assert len(rows)==response['totals']['snapshots']

    return [
        dict(r,date=r['day'])
        for r in rows
    ]



def independent(row,k):

    t=row['subtotal_bps']

    assert isinstance(t,int)

    assert 0<=t<=10000

    s=Fraction(str(row['reported_square_sum']))*10000

    assert s.denominator==1

    s=int(s)

    assert t<=s<=t*t

    r=10000-t

    if r:

        assert 1<=k<=min(r,100)

        q,rem=divmod(r,k)

        shares=[q+int(i<rem) for i in range(k)]

    else:

        assert k==0

        shares=[]

    assert sum(shares)==r

    return dict(
        unknown_owners=k,
        allocation_bps=shares,
        hhi_numerator=s+sum(v*v for v in shares)
    )


def preflight(q):

    response=q.get(capital_params())

    assert response['totals']['snapshots']==6

    path=locate_snapshots(response)

    rows=rows_at(response,path)

    observed=sorted(
        (
            r['date'],
            r['subtotal_bps'],
            Fraction(str(r['reported_square_sum']))
        )
        for r in rows
    )

    expected=sorted([

        ('1964-12-31',10000,Fraction('3270.4')),

        ('1965-06-30',9670,Fraction('3230.35')),

        ('1965-06-30',330,Fraction('6.89')),

        ('1966-06-30',9020,Fraction('3171.68')),

        ('1966-06-30',980,Fraction('53.9')),

        ('1974-12-31',10000,Fraction('3254.16'))
    ])

    assert observed==expected,observed

    for year in ('1964','1965','1966','1974'):

        filtered=q.get(capital_params(year))

        found=rows_at(filtered,path)

        assert all(
            r['date'].startswith(year+'-')
            for r in found
        )

    accepted=q.get(capital_params(review='accepted'))

    assert rows_at(accepted,path)==[]

    print('ACTUAL CAPITAL SNAPSHOT API:',json.dumps(path))

    print('SIX HISTORICAL SOURCE SCOPES: PASS')

    print('YEAR AND REVIEW SCOPE PREFLIGHT: PASS')

    return path


def patch_js(source,path):

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    js=JS.replace(
        '__SNAPSHOT_PATH__',
        json.dumps(path)
    )

    section=section.replace(
        anchor,js+'\n'+anchor,1
    )

    anchor='h60Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(
        anchor,
        anchor+'\n    h61Panel(box,d,s);',
        1
    )

    return source[:a]+section+source[b:]


def prepare_browser(old,chain,path):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain[:4])

    previous=(
        q.qa_namespace['run_browser']
        if '--full-qa' in sys.argv
        else lambda c:None
    )

    print(
        'BROWSER QA PROFILE:',
        'FULL' if '--full-qa' in sys.argv else 'TARGETED'
    )

    def run60b(c):

        previous(c)

        print('=== ATLAS 6.0B BROWSER QA ===')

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
            'CAPITAL HISTORICAL ENTITY'
        )

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h61-panel')",
            'CAPITAL LABORATORY WORKSPACE'
        )

        state=c.ev('AGUX.state()')

        assert state['year']==''

        assert state['facet'] in ('','ownership')

        response=q.get(capital_params())

        rows=rows_at(response,path)

        index=next(
            i for i,r in enumerate(rows)
            if r['date']=='1965-06-30'
            and r['subtotal_bps']==9670
        )

        c.ev(
            "document.querySelector('.h61-panel')"
            ".open=true;true"
        )

        q.click(c,'.h61-run')

        try:

            q.wait(
                c,
                "document.querySelector('.h61-panel')"
                "?.dataset.ready==='true'",
                'REAL CAPITAL ANALYSIS',
                timeout=120
            )

        except AssertionError:

            print('CAPITAL STATUS:',c.ev(
                "document.querySelector('.h61-message')"
                "?.innerText"
            ))

            raise

        def summary():

            return c.ev("""
                (()=>{

                    const e=document.querySelector(
                        '.h61-panel'
                    );

                    return {
                        fingerprint:e.dataset.fingerprint,
                        inputHash:e.dataset.inputHash,
                        index:Number(e.dataset.index),
                        world:e.dataset.world,
                        reported:JSON.parse(
                            e.dataset.reported
                        ),
                        bounds:JSON.parse(
                            e.dataset.bounds
                        ),
                        selected:JSON.parse(
                            e.dataset.selected
                        ),
                        sweep:JSON.parse(
                            e.dataset.sweep
                        )
                    };
                })()
            """)

        first=summary()

        assert first['world']=='synthetic'

        assert c.ev(
            "document.querySelectorAll("
            "'.h61-snapshot option').length"
        )==6

        # No additional historical calls during
        # scenario changes or snapshot selection.

        requests=len(c.responses)

        c.ev(
            "(()=>{const e=document.querySelector("
            "'.h61-snapshot');"
            "e.value="+json.dumps(str(index))+";"
            "e.dispatchEvent(new Event('change'));"
            "return true})()"
        )

        q.wait(
            c,
            "document.querySelector('.h61-panel')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.h61-panel')"
            ".dataset.index==="+json.dumps(str(index)),
            'REAL PARTIAL CAPITAL DISTRIBUTION'
        )

        partial=summary()

        assert partial['reported']==dict(
            subtotal_bps=9670,
            square_sum_bps2=32303500,
            residual_bps=330,
            complete_certified=False
        )

        assert partial['bounds']==dict(
            continuous_infimum_numerator=32303500,
            integer_bps_min_numerator=32303830,
            max_numerator=32412400
        )

        expected=[
            independent(rows[index],k)
            for k in range(1,101)
        ]

        assert partial['sweep']==expected

        print('INDEPENDENT FRACTION ARITHMETIC: PASS')

        print('ALL 100 RESIDUAL SCENARIOS: PASS')

        print('NO NORMALIZATION OF MISSING CAPITAL: PASS')

        c.ev("""
            (()=>{

                const e=document.querySelector(
                    '.h61-owners'
                );

                e.value='4';

                e.dispatchEvent(new Event('change'));

                return true;
            })()
        """)

        q.wait(
            c,
            "document.querySelector('.h61-panel')"
            "?.dataset.ready==='true'"
            "&&JSON.parse(document.querySelector("
            "'.h61-panel').dataset.selected)"
            ".unknown_owners===4",
            'PARAMETRIC CAPITAL EXPERIMENT'
        )

        final=summary()

        assert final['selected']==expected[3]

        assert final['inputHash']==partial['inputHash']

        assert final['fingerprint']!=partial['fingerprint']

        assert len(c.responses)==requests

        assert c.ev('AGUX.state()')==state

        print('CAPITAL PARAMETER CHANGE API CALLS: 0')

        print('REAL REPORTED HHI COMPONENT: 3230.35')

        print('REAL CONDITIONAL FOUR-OWNER HHI: 3233.0726')

        print('REAL CONDITIONAL UPPER HHI: 3241.24')

        q.click(c,'.h61-save')

        q.wait(
            c,
            "document.querySelector('.h61-panel')"
            "?.dataset.archived==='true'",
            'CAPITAL EXPERIMENT ARCHIVE'
        )

        q.click(c,'.h61-save')

        q.wait(
            c,
            "document.querySelector('.h61-message')"
            "?.innerText.includes('Υπάρχει ήδη')",
            'CAPITAL ARCHIVE DEDUPLICATION'
        )

        for mode in ('profile','canvas','desk'):

            q.click(
                c,'.ux01-modes [data-mode='+mode+']'
            )

            q.wait(
                c,
                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+json.dumps(mode),
                'CAPITAL CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(
                state,mode=mode
            )

        assert summary()==final

        print('CAPITAL CROSS-MODE RETENTION: PASS')

        q.click(c,'.ux01-close')

        c.call(
            'Page.navigate',
            {'url':q.BASE+'?atlas60blab=1'}
        )

        q.wait(
            c,
            "document.readyState==='complete'"
            "&&!!document.querySelector('.ux06-resume')"
            "&&!document.querySelector('.ux06-resume').disabled",
            'CAPITAL RESUME CONTROL'
        )

        q.click(c,'.ux06-resume')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!!document.querySelector('.h61-panel')",
            'CAPITAL WORKSPACE AFTER RELOAD'
        )

        c.ev(
            "document.querySelector('.h61-panel')"
            ".open=true;true"
        )

        q.click(c,'.h61-history-button')

        q.wait(
            c,
            "document.querySelectorAll("
            "'.h61-history-select option').length===1",
            'ISOLATED CAPITAL ARCHIVE'
        )

        q.click(c,'.h61-load')

        q.wait(
            c,
            "document.querySelector('.h61-panel')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.h61-panel')"
            ".dataset.archived==='true'",
            'REVALIDATED CAPITAL EXPERIMENT'
        )

        assert summary()==final

        assert c.ev('AGUX.state()')==state

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('EXACT CAPITAL EXPERIMENT RESTORE: PASS')

        print('SYNTHETIC ARCHIVE ISOLATION: PASS')

        print('CAPITAL EXPERIMENT SHA256:',final['fingerprint'])

        q.click(c,'.ux01-close')

        print('ATLAS 6.0B BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run60b


def verify_only():

    old,chain,baseline=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('60b')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    path=preflight(q)

    assert path==current['snapshot_api_path']

    prepare_browser(old,chain,path)

    q.browser_qa()

    print('STANDALONE 6.0B QA: PASS')


def main():

    print('=== ATLAS 6.0B CAPITAL CONCENTRATION LABORATORY ===')

    old,chain,baseline=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    originals={}

    for name,digest in baseline['source_hashes'].items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    q05.protected(q43,baseline)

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

    path=preflight(q)

    tests=q05.regression_tests(
        inner[2],inner[5],inner[6]
    )

    if '--full-qa' not in sys.argv:

        affected={

            'stats',

            'quantitative',

            'capital',

            'economic_discovery',

            'economic_1964',

            'economic_peer',

            'ux02_0',

            'ux03b_0',

            'ux04_0'
        }

        assert affected<=set(tests),(
            'Missing regression definitions',
            affected-set(tests)
        )

        tests={
            name:p for name,p in tests.items()
            if name in affected
        }

    print('SELECTED REGRESSION TESTS:',len(tests))

    print('REGRESSION MODULES:',', '.join(tests))

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    source=originals['web/app.js'].decode('utf-8-sig')

    new={
        'web/app.js':
            patch_js(source,path).encode('utf-8'),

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

        file=backup/name

        file.parent.mkdir(parents=True,exist_ok=True)

        file.write_bytes(blob)

        assert file.read_bytes()==blob

    print('VERIFIED BACKUP:',backup)

    node=shutil.which('node')

    assert node

    candidate=backup/'candidate60b.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run(
        [node,'--check',str(candidate)],check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    a=source.index('function h50Canonical(v){')

    b=source.index('async function h50Build(',a)

    core=(
        source[a:b]
        +"const h54Json=x=>JSON.stringify(h50Canonical(x));\n"
        +JS[
            JS.index('function h61List'):
            JS.index('/* Separate scope')
        ]
    )

    test_path=backup/'test60b.js'

    test_path.write_text(
        core+'\n'+TEST,encoding='utf-8'
    )

    subprocess.run([node,str(test_path)],check=True)


    actual_response=q.get(capital_params())

    actual_rows=rows_at(actual_response,path)

    scenarios=[]

    for i,row in enumerate(actual_rows):

        residual=10000-row['subtotal_bps']

        counts=(
            range(1,min(residual,100)+1)
            if residual else [0]
        )

        scenarios.append({

            'index':i,

            'expected':[
                independent(row,k)
                for k in counts
            ]
        })

    script=r"""

const assert=require('node:assert/strict');

const crypto=require('node:crypto').webcrypto;

(async()=>{

    const response=__RESPONSE__;

    const tests=__TESTS__;

    const path=['snapshots'];

    const scope={

        world:'historical',

        method:'6.0B',

        id:response.seed.id,

        year:'',

        review:''
    };

    let total=0;

    for(const t of tests){

        const run=await h61Experiment(

            scope,response,path,t.index,

            t.expected[0].unknown_owners
        );

        assert.deepEqual(run.sweep,t.expected);

        await h61Verify(run);

        total+=run.sweep.length;
    }

    console.log(
        'ACTUAL JS/PYTHON SCENARIOS:',
        total+'/'+total,'PASS'
    );

})().catch(e=>{

    console.error(e);

    process.exitCode=1;
});

"""

    script=script.replace(
        '__RESPONSE__',
        json.dumps(actual_response,ensure_ascii=False)
    ).replace(
        '__TESTS__',
        json.dumps(scenarios)
    )

    actual_path=backup/'capital_actual_qa.js'

    actual_path.write_text(
        core+'\n'+script,encoding='utf-8'
    )

    subprocess.run(
        [node,str(actual_path)],check=True
    )

    print('ACTUAL CAPITAL SNAPSHOTS: VALIDATED')



    permanent=ROOT/'qa'/'atlas60b_standalone.py'

    manifest_path=ROOT/'qa'/'atlas60b_manifest.json'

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

        prepare_browser(old,chain,path)

        q.browser_qa()

        regression()

        q05.protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==new.get(
                name,blob
            )

        q.atomic_write(
            permanent,Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(
            version='6.0B',

            qa_profile=(
                'full' if '--full-qa' in sys.argv
                else 'targeted'
            ),

            full_cumulative_browser_regression=(
                '--full-qa' in sys.argv
            ),

            regression_modules=sorted(tests),

            smart_qa_policy_version=1,

            actual_snapshot_sweep_preflight=True,
            previous_version='6.0A',
            design_contract_sha256=CONTRACT_SHA,
            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in originals
            },
            database_hashes=baseline['database_hashes'],
            snapshot_api_path=path,
            capital_concentration_lab=True,
            source_scoped_equity_snapshots=True,
            exact_basis_point_arithmetic=True,
            partial_square_sum_preservation=True,
            conditional_residual_bounds=True,
            equal_residual_allocation=True,
            residual_scenario_sweep=True,
            independent_fraction_validation=True,
            synthetic_archive_isolation=True,
            archive_deduplication=True,
            archive_reproduction_after_reload=True,
            frozen_source_snapshot=True,
            parameter_changes_without_history_api_calls=True,
            unconditional_hhi_bounds=False,
            complete_ownership_certification=False,
            ultimate_ownership_model=False,
            voting_control_model=False,
            crossholding_solver=False,
            source_bytes_embedded=False,
            max_synthetic_owners=100,
            max_snapshots_per_scope=25,
            max_archives_per_scope=20,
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

        print('PERMANENT 6.0B QA:',permanent)

        print('CAPITAL LABORATORY MANIFEST: PASS')

    except BaseException:

        q05.protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(
                'Concurrent modification'
            )

        for name in reversed(written):

            q.atomic_write(ROOT/name,originals[name])

        for file in qa_written:

            file.unlink()

        for name,route in routes.items():

            assert q.fetch(route)==originals[name]

        print('CERTIFIED 6.0A RESTORED: PASS')

        raise

    print('ATLAS 6.0B: CERTIFIED')

    print(
        'CERTIFICATION PROFILE:',
        'FULL' if '--full-qa' in sys.argv
        else 'TARGETED'
    )

    print('SMART QA: ENABLED')

    print('FULL CUMULATIVE QA: AVAILABLE ON DEMAND')

    print('CAPITAL CONCENTRATION LABORATORY: ENABLED')
    print('SOURCE-SCOPED HHI ANALYSIS: ENABLED')
    print('CONDITIONAL MISSING CAPITAL BOUNDS: ENABLED')
    print('EXACT BASIS POINT ARITHMETIC: ENABLED')
    print('PARAMETRIC RESIDUAL ALLOCATION: ENABLED')
    print('INDEPENDENT FRACTION VALIDATION: PASS')
    print('SYNTHETIC CAPITAL ARCHIVES: ENABLED')
    print('REPRODUCIBLE CAPITAL EXPORT: ENABLED')
    print('ULTIMATE OWNERSHIP INFERENCE: DISABLED')
    print('AUTOMATIC CONTROL INFERENCE: DISABLED')
    print('HISTORICAL VERIFICATION: DISABLED')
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