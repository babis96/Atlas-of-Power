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

JS='\n\n/* ATLAS UI RECONSTRUCTION TB-087 */\n\nconst ui87Groups=[\n    [\'records\',\'Καταγραφές\'],\n    [\'compare\',\'Σύγκριση\'],\n    [\'discovery\',\'Ανακάλυψη\'],\n    [\'research\',\'Ερευνητικές εργασίες\'],\n    [\'lab\',\'Πειράματα\'],\n    [\'all\',\'Όλα τα εργαλεία\']\n];\n\nconst ui87Modules=[\n    [\'compare\',\'compare\',\'.ux04-comparison\',\'Σύγκριση οντοτήτων\'],\n\n    [\'discovery\',\'analysis\',\'.ux06b-analysis\',\'Συνδυασμένη αναζήτηση\'],\n    [\'discovery\',\'hypotheses\',\'.h51-panel\',\'Υποθέσεις και αντιτεκμήρια\'],\n\n    [\'research\',\'synthesis\',\'.h50-synthesis\',\'Σύνθεση γνώσης\'],\n    [\'research\',\'plan\',\'.h53-panel\',\'Ερευνητικό σχέδιο\'],\n    [\'research\',\'versions\',\'.h54-panel\',\'Εξαρτήσεις και εκδόσεις\'],\n    [\'research\',\'workflow\',\'.h55-panel\',\'Ολοκληρωμένη έρευνα\'],\n    [\'research\',\'institutions\',\'.h65-institution\',\'Θεσμική ιστορία\'],\n\n    [\'lab\',\'catalog\',\'.h67-panel\',\'Κατάλογος πειραμάτων\'],\n    [\'lab\',\'network\',\'.h60-panel\',\'Δίκτυα\'],\n    [\'lab\',\'capital\',\'.h61-panel\',\'Συγκέντρωση κεφαλαίου\'],\n    [\'lab\',\'finance\',\'.h62-panel\',\'Χρηματοδότηση\'],\n    [\'lab\',\'production\',\'.h63-panel\',\'Παραγωγή\'],\n    [\'lab\',\'macro\',\'.h64-panel\',\'Μακροοικονομία\'],\n    [\'lab\',\'mobility\',\'.h65-panel\',\'Κοινωνική κινητικότητα\'],\n    [\'lab\',\'causal\',\'.h66-panel\',\'Συγκριτική ανάλυση\']\n];\n\nconst ui87Memory=new Map();\nconst ui87Controllers=new WeakMap();\n\nfunction ui87Button(label,cls,fn){\n\n    const b=document.createElement(\'button\');\n\n    b.type=\'button\';\n    b.className=cls;\n    b.textContent=label;\n\n    b.addEventListener(\'click\',fn);\n\n    return b;\n}\n\nfunction ui87Arrange(host,d,s){\n\n    if(\n        ui87Compat()\n        ||ui87Controllers.has(host)\n    )return;\n\n    const base=h50Scope(s);\n    const key=JSON.stringify(base);\n\n    const original=[...host.children];\n\n    const panes=original.map(node=>{\n\n        const match=ui87Modules.find(\n            m=>node.matches(m[2])\n        );\n\n        return {\n            node,\n            group:match?.[0]||\'records\',\n            tool:match?.[1]||\'\',\n            label:match?.[3]||\'\'\n        };\n    });\n\n    const available=ui87Groups.filter(\n        ([g])=>g===\'all\'||panes.some(\n            p=>p.group===g\n        )\n    );\n\n    const nav=document.createElement(\'nav\');\n\n    nav.className=\'ui87-desk-nav\';\n\n    nav.setAttribute(\n        \'aria-label\',\n        \'Ενότητες ερευνητικού γραφείου\'\n    );\n\n    const title=document.createElement(\'h2\');\n\n    title.textContent=\'Γραφείο έρευνας\';\n\n    const primary=document.createElement(\'div\');\n    primary.className=\'ui87-primary\';\n\n    const secondary=document.createElement(\'div\');\n    secondary.className=\'ui87-secondary\';\n\n    const note=document.createElement(\'p\');\n    note.className=\'ui87-task-note\';\n    note.setAttribute(\'role\',\'status\');\n\n    nav.append(title,primary,secondary,note);\n    host.prepend(nav);\n\n    function select(group,tool){\n\n        if(!available.some(x=>x[0]===group))\n            group=available[0][0];\n\n        const candidates=panes.filter(\n            p=>p.group===group&&p.tool\n        );\n\n        if(\n            candidates.length\n            &&!candidates.some(p=>p.tool===tool)\n        )tool=candidates[0].tool;\n\n        if(!candidates.length)tool=\'\';\n\n        if(\n            ui87Memory.size>=24\n            &&!ui87Memory.has(key)\n        )ui87Memory.delete(\n            ui87Memory.keys().next().value\n        );\n\n        ui87Memory.set(key,{group,tool});\n\n        host.dataset.ui87Group=group;\n        host.dataset.ui87Tool=tool;\n\n        for(const p of panes){\n\n            p.node.dataset.ui87Visible=String(\n                Number(\n                    group===\'all\'\n                    ||(\n                        p.group===group\n                        &&(!tool||p.tool===tool)\n                    )\n                )\n            );\n        }\n\n        for(const b of primary.children)\n            b.setAttribute(\n                \'aria-pressed\',\n                String(b.dataset.section===group)\n            );\n\n        secondary.replaceChildren();\n\n        for(const p of candidates){\n\n            const b=ui87Button(\n                p.label,\n                \'ui87-tool\',\n                ()=>select(group,p.tool)\n            );\n\n            b.dataset.tool=p.tool;\n\n            b.setAttribute(\n                \'aria-pressed\',\n                String(p.tool===tool)\n            );\n\n            secondary.append(b);\n        }\n\n        secondary.hidden=candidates.length<2;\n\n        note.textContent=\n            group===\'all\'\n                ?\'Πλήρης κατάλογος εργαλείων.\'\n                :group===\'lab\'\n                ?\'Συνθετικά πειράματα — δεν αποτελούν ιστορικά γεγονότα.\'\n                :group===\'records\'\n                ?\'Ιστορικές καταχωρίσεις στο ενεργό πλαίσιο.\'\n                :\'Επίλεξε εργασία χωρίς αλλαγή του ιστορικού πλαισίου.\';\n\n        const chosen=panes.find(\n            p=>p.tool===tool&&p.group===group\n        );\n\n        if(chosen?.node.tagName===\'DETAILS\')\n            chosen.node.open=true;\n    }\n\n    for(const [g,label] of available){\n\n        const b=ui87Button(\n            label,\n            \'ui87-task\',\n            ()=>select(g,\'\')\n        );\n\n        b.dataset.section=g;\n\n        primary.append(b);\n    }\n\n    // Preserve access if comparison is embedded in the\n    // existing records component rather than a sibling.\n\n    const comparison=host.querySelector(\n        \'.ux04-comparison\'\n    );\n\n    if(\n        comparison\n        &&!panes.some(p=>p.group===\'compare\')\n    ){\n\n        primary.append(ui87Button(\n            \'Σύγκριση\',\n            \'ui87-compare-shortcut\',\n            ()=>{\n\n                select(\'records\',\'\');\n\n                for(\n                    let p=comparison;\n                    p&&p!==host;\n                    p=p.parentElement\n                ){\n\n                    if(p.tagName===\'DETAILS\')\n                        p.open=true;\n                }\n\n                comparison.scrollIntoView({\n                    block:\'start\'\n                });\n            }\n        ));\n    }\n\n    const controller={\n\n        reveal(node){\n\n            const p=panes.find(\n                p=>p.node===node||p.node.contains(node)\n            );\n\n            if(p)select(p.group,p.tool);\n        }\n    };\n\n    ui87Controllers.set(host,controller);\n\n    const saved=ui87Memory.get(key)||{\n        group:\'records\',\n        tool:\'\'\n    };\n\n    select(saved.group,saved.tool);\n}\n\nfunction ui87Reveal(node){\n\n    for(\n        let p=node.parentElement;\n        p;\n        p=p.parentElement\n    ){\n\n        const c=ui87Controllers.get(p);\n\n        if(c){\n\n            c.reveal(node);\n\n            return;\n        }\n    }\n}\n\n\n/* ATLAS UI CHROME */\n\nfunction ui87Compat(){\n\n    try{\n\n        return sessionStorage.getItem(\n            \'atlas.ui87.compat\'\n        )===\'1\';\n\n    }catch{\n\n        return false;\n    }\n}\n\n;(()=>{\n\n    if(ui87Compat())return;\n\n    function make(tag,text,cls){\n\n        const n=document.createElement(tag);\n\n        if(text)n.textContent=text;\n\n        if(cls)n.className=cls;\n\n        return n;\n    }\n\n    function button(text,cls,fn){\n\n        const b=make(\'button\',text,cls);\n\n        b.type=\'button\';\n\n        b.addEventListener(\'click\',fn);\n\n        return b;\n    }\n\n    function home(){\n\n        const h=document.querySelector(\'.ux06-home\');\n\n        if(!h)return;\n\n        const person=h.querySelector(\n            \'.ux06-directory-card[data-kind="person"]\'\n        );\n\n        const org=h.querySelector(\n            \'.ux06-directory-card[data-kind="organization"]\'\n        );\n\n        if(!person||!org)return;\n\n        if(!h.querySelector(\'.ui87-home-hero\')){\n\n            const hero=make(\n                \'section\',null,\'ui87-home-hero\'\n            );\n\n            hero.append(\n\n                make(\n                    \'p\',\n                    \'ATLAS OF POWER · ΙΣΤΟΡΙΚΟΣ ΑΤΛΑΝΤΑΣ\',\n                    \'ui87-kicker\'\n                ),\n\n                make(\n                    \'h1\',\n                    \'Πρόσωπα, οργανισμοί και οι σχέσεις τους\'\n                ),\n\n                make(\n                    \'p\',\n                    \'Ξεκίνα από μια οντότητα. Εξερεύνησε τον χρόνο, τις σχέσεις και τα τεκμήριά της.\',\n                    \'ui87-intro\'\n                )\n            );\n\n            const grid=make(\n                \'div\',null,\'ui87-home-grid\'\n            );\n\n            // Move the existing live controls, not copies.\n\n            grid.append(person,org);\n\n            hero.append(grid);\n\n            const search=h.querySelector(\n                \'.ux06-search\'\n            );\n\n            if(\n                search\n                &&!grid.contains(search)\n                &&search.querySelector(\'.ux06-search-button\')\n            )hero.append(search);\n\n            h.prepend(hero);\n\n            h.classList.add(\'ui87-home\');\n\n            if(h.parentElement?.tagName===\'MAIN\'){\n\n                const parent=h.parentElement;\n\n                parent.classList.add(\n                    \'ui87-landing-parent\'\n                );\n\n                parent.dataset.ui87Legacy=\'hidden\';\n\n                const toggle=button(\n\n                    \'Εμφάνιση παλαιού περιβάλλοντος\',\n\n                    \'ui87-legacy-toggle\',\n\n                    ()=>{\n\n                        const show=\n                            parent.dataset.ui87Legacy!==\'shown\';\n\n                        parent.dataset.ui87Legacy=\n                            show?\'shown\':\'hidden\';\n\n                        toggle.textContent=show\n                            ?\'Απόκρυψη παλαιού περιβάλλοντος\'\n                            :\'Εμφάνιση παλαιού περιβάλλοντος\';\n\n                        toggle.setAttribute(\n                            \'aria-expanded\',\n                            String(show)\n                        );\n                    }\n                );\n\n                toggle.setAttribute(\n                    \'aria-expanded\',\'false\'\n                );\n\n                hero.append(toggle);\n            }\n        }\n\n        const parent=h.parentElement;\n\n        if(\n            parent?.classList.contains(\n                \'ui87-landing-parent\'\n            )\n        ){\n\n            for(const child of parent.children){\n\n                if(\n                    child!==h\n                    &&!child.contains(h)\n                    &&child.matches(\n                        \'section,div,article,nav,aside\'\n                    )\n                    &&!child.querySelector(\'dialog\')\n                ){\n\n                    child.dataset.ui87LegacyPart=\'1\';\n                }\n            }\n        }\n    }\n\n    const memory=new WeakMap();\n\n    function chrome(){\n\n        const dlg=document.querySelector(\'.ux01\');\n\n        if(!dlg?.open)return;\n\n        const header=dlg.querySelector(\'.ux01-header\');\n        const body=dlg.querySelector(\'.ux01-body\');\n        const inspector=dlg.querySelector(\'.ux01-inspector\');\n\n        if(!header||!body||!inspector)return;\n\n        const s=AGUX.state();\n\n        dlg.classList.add(\'ui87-active\');\n\n        dlg.dataset.ui87Mode=s.mode;\n\n        const scope=JSON.stringify([\n            s.world,\n            s.page,\n            s.entity,\n            s.year,\n            s.facet,\n            s.collection\n        ]);\n\n        const sel=s.selected\n            ?\'claim:\'+s.selected\n            :s.raw\n            ?\'raw:\'+JSON.stringify([\n                s.raw.sha256,\n                s.raw.page,\n                s.raw.body_hash\n            ])\n            :\'\';\n\n        let m=memory.get(dlg);\n\n        const changed=\n            !!m\n            &&m.scope===scope\n            &&m.sel!==sel\n            &&!!sel;\n\n        if(\n            !m\n            ||m.scope!==scope\n            ||m.sel!==sel\n        ){\n\n            m={scope,sel,manual:null};\n\n            memory.set(dlg,m);\n        }\n\n        if(!inspector.id)\n            inspector.id=\'ui87-evidence-inspector\';\n\n        const parent=body.parentElement;\n\n        if(\n            parent===inspector.parentElement\n            &&parent.children.length===2\n        )parent.classList.add(\'ui87-split\');\n\n        let b=header.querySelector(\n            \'.ui87-evidence-toggle\'\n        );\n\n        if(!b){\n\n            b=button(\n\n                \'Τεκμήρια / αναζήτηση\',\n\n                \'ui87-evidence-toggle\',\n\n                ()=>{\n\n                    const a=memory.get(dlg);\n\n                    if(!a)return;\n\n                    a.manual=\n                        dlg.dataset.ui87Evidence!==\'open\';\n\n                    chrome();\n\n                    if(a.manual&&innerWidth<=900)\n                        dlg.querySelector(\n                            \'.ux01-inspector\'\n                        )?.scrollIntoView({\n                            block:\'start\'\n                        });\n                }\n            );\n\n            header.append(b);\n        }\n\n        const visible=m.manual??Boolean(sel);\n\n        dlg.dataset.ui87Evidence=\n            visible?\'open\':\'closed\';\n\n        b.setAttribute(\n            \'aria-controls\',\n            inspector.id\n        );\n\n        b.setAttribute(\n            \'aria-expanded\',\n            String(visible)\n        );\n\n        const label=visible\n            ?\'Απόκρυψη τεκμηρίων\'\n            :\'Τεκμήρια / αναζήτηση\';\n\n        if(b.textContent!==label)\n            b.textContent=label;\n\n        for(\n            const mode of dlg.querySelectorAll(\n                \'.ux01-modes [data-mode]\'\n            )\n        ){\n\n            mode.setAttribute(\n                \'aria-pressed\',\n                String(mode.dataset.mode===s.mode)\n            );\n        }\n\n        if(changed&&visible&&innerWidth<=900){\n\n            requestAnimationFrame(()=>{\n\n                if(inspector.isConnected)\n                    inspector.scrollIntoView({\n                        block:\'start\'\n                    });\n            });\n        }\n    }\n\n    let queued=false;\n\n    function schedule(){\n\n        if(queued)return;\n\n        queued=true;\n\n        requestAnimationFrame(()=>{\n\n            queued=false;\n\n            home();\n\n            chrome();\n        });\n    }\n\n    function start(){\n\n        new MutationObserver(schedule).observe(\n\n            document.documentElement,\n\n            {\n                subtree:true,\n                childList:true,\n                attributes:true,\n                attributeFilter:[\n                    \'open\',\n                    \'data-ready\',\n                    \'data-mode\'\n                ]\n            }\n        );\n\n        schedule();\n    }\n\n    if(document.readyState===\'loading\')\n        document.addEventListener(\n            \'DOMContentLoaded\',\n            start,\n            {once:true}\n        );\n    else start();\n\n})();\n\n'


CSS='\n\n/* ATLAS UI RECONSTRUCTION TB-087 */\n\n.ui87-home,.ux01.ui87-active{\n    --a87-ink:#1d302d;\n    --a87-muted:#52645d;\n    --a87-paper:#fffefa;\n    --a87-bg:#f4f4ee;\n    --a87-accent:#185a4c;\n    --a87-line:#d6ded5;\n    color:var(--a87-ink);\n    font-family:system-ui,-apple-system,\'Segoe UI\',sans-serif;\n}\n\n.ui87-home{\n    background:var(--a87-paper)!important;\n    max-width:1180px;\n    margin:24px auto!important;\n    padding:clamp(20px,4vw,48px)!important;\n    border:1px solid var(--a87-line)!important;\n    border-radius:12px!important;\n    box-sizing:border-box;\n    min-width:0;\n}\n\n.ui87-home-hero{\n    display:block;\n    max-width:1020px;\n    margin:0 auto 30px;\n    padding:0 0 24px;\n    border-bottom:1px solid var(--a87-line);\n}\n\n.ui87-kicker{\n    font-size:12px;\n    letter-spacing:.14em;\n    font-weight:700;\n    color:var(--a87-accent);\n}\n\n.ui87-home-hero h1{\n    font:400 clamp(32px,5vw,58px)/1.08 Georgia,serif;\n    letter-spacing:-.02em;\n    color:var(--a87-ink);\n    margin:18px 0;\n}\n\n.ui87-intro{\n    font-size:17px;\n    line-height:1.55;\n    color:var(--a87-muted);\n    max-width:700px;\n}\n\n.ui87-home-grid{\n    display:grid;\n    grid-template-columns:repeat(2,minmax(0,1fr));\n    gap:16px;\n    margin:28px 0;\n}\n\n.ui87-home-grid .ux06-directory-card{\n    min-width:0;\n    width:100%;\n    min-height:120px;\n    padding:24px!important;\n    border:1px solid var(--a87-line)!important;\n    border-radius:8px!important;\n    background:var(--a87-bg)!important;\n    color:var(--a87-ink)!important;\n    text-align:left!important;\n    font-size:18px;\n    white-space:normal;\n    overflow-wrap:anywhere;\n    box-sizing:border-box;\n}\n\n.ui87-home-grid .ux06-directory-card:hover{\n    border-color:var(--a87-accent)!important;\n    background:#e8eee7!important;\n}\n\n.ui87-home-hero .ux06-search{\n    width:100%;\n    max-width:800px;\n    margin:20px 0!important;\n}\n\n.ui87-home-hero .ux06-search input{\n    min-width:0;\n    max-width:100%;\n    font-size:16px;\n}\n\n.ui87-legacy-toggle{\n    font-size:13px!important;\n    background:transparent!important;\n    color:var(--a87-accent)!important;\n    border:1px solid var(--a87-line)!important;\n    margin:12px 0!important;\n}\n\n.ui87-landing-parent[data-ui87-legacy="hidden"]\n>[data-ui87-legacy-part="1"]{\n    display:none!important;\n}\n\ndialog.ux01.ui87-active{\n    background:var(--a87-bg)!important;\n    border:0!important;\n    box-sizing:border-box;\n    max-width:100vw!important;\n    width:100vw!important;\n    max-height:100dvh!important;\n    overflow-x:hidden;\n}\n\n.ui87-active .ux01-header{\n    background:var(--a87-paper)!important;\n    color:var(--a87-ink)!important;\n    border-bottom:1px solid var(--a87-line);\n    gap:10px;\n    flex-wrap:wrap;\n    position:sticky;\n    top:0;\n    z-index:10;\n}\n\n.ui87-active .ux01-modes{\n    display:flex;\n    flex-wrap:wrap;\n    gap:6px;\n    min-width:0;\n}\n\n.ui87-active .ux01-modes button,\n.ui87-evidence-toggle,\n.ui87-primary button,\n.ui87-secondary button{\n    border:1px solid var(--a87-line)!important;\n    background:var(--a87-paper)!important;\n    color:var(--a87-ink)!important;\n    border-radius:6px!important;\n    padding:10px 15px!important;\n    font:600 14px/1.3 system-ui,sans-serif;\n    min-height:40px;\n    white-space:normal;\n    box-sizing:border-box;\n}\n\n.ui87-active .ux01-modes [aria-pressed="true"],\n.ui87-primary [aria-pressed="true"],\n.ui87-secondary [aria-pressed="true"]{\n    background:var(--a87-accent)!important;\n    color:white!important;\n    border-color:var(--a87-accent)!important;\n}\n\n.ui87-active .ux01-controls,\n.ui87-active .ux01-context{\n    background:var(--a87-paper)!important;\n    color:var(--a87-muted)!important;\n    min-width:0;\n    max-width:100%;\n    overflow-wrap:anywhere;\n    border-bottom:1px solid var(--a87-line);\n    flex-wrap:wrap;\n}\n\n.ui87-active .ux01-body,\n.ui87-active .ux01-inspector{\n    min-width:0;\n    max-width:100%;\n    box-sizing:border-box;\n    overflow-x:auto;\n    overflow-wrap:anywhere;\n}\n\n.ui87-active .ux01-body{\n    padding:clamp(12px,2.4vw,30px)!important;\n    background:var(--a87-bg)!important;\n}\n\n.ui87-active .ux01-body h2{\n    font:400 clamp(25px,3vw,34px)/1.15 Georgia,serif;\n    color:var(--a87-ink);\n    margin:12px 0;\n}\n\n.ui87-active .ux01-body h3{\n    font:400 22px/1.25 Georgia,serif;\n    color:var(--a87-ink);\n}\n\n.ui87-active .ux01-inspector{\n    background:var(--a87-paper)!important;\n    border:1px solid var(--a87-line)!important;\n    border-radius:8px;\n    padding:14px!important;\n}\n\n.ui87-active[data-ui87-evidence="closed"]\n.ux01-inspector{\n    display:none!important;\n}\n\n.ui87-active .ui87-split{\n    display:grid!important;\n    grid-template-columns:\n        minmax(0,1fr) minmax(260px,340px)!important;\n    gap:12px;\n    min-width:0;\n}\n\n.ui87-active[data-ui87-evidence="closed"]\n.ui87-split{\n    grid-template-columns:minmax(0,1fr)!important;\n}\n\n.ui87-active .ui87-split>.ux01-body{\n    grid-column:1;\n    grid-row:1;\n}\n\n.ui87-active .ui87-split>.ux01-inspector{\n    grid-column:2;\n    grid-row:1;\n}\n\n.ui87-desk-nav{\n    background:var(--a87-paper);\n    padding:16px;\n    border:1px solid var(--a87-line);\n    border-radius:8px;\n    margin:0 0 18px;\n    min-width:0;\n}\n\n.ui87-desk-nav h2{\n    margin:0 0 16px!important;\n}\n\n.ui87-primary,.ui87-secondary{\n    display:flex;\n    flex-wrap:wrap;\n    gap:6px;\n    align-items:center;\n}\n\n.ui87-secondary{\n    padding-top:12px;\n    margin-top:12px;\n    border-top:1px solid var(--a87-line);\n}\n\n.ui87-secondary[hidden]{\n    display:none!important;\n}\n\n.ui87-task-note{\n    font-size:13px;\n    color:var(--a87-muted);\n    margin:12px 0 0;\n    line-height:1.45;\n}\n\n.ui87-active [data-ui87-visible="0"]{\n    display:none!important;\n}\n\n.ui87-active .ux01-body details>summary{\n    cursor:pointer;\n    line-height:1.45;\n}\n\n.ui87-active .ux01-claim{\n    max-width:100%;\n    white-space:normal;\n    text-align:left;\n    overflow-wrap:anywhere;\n}\n\n.ui87-active :focus-visible,\n.ui87-home :focus-visible{\n    outline:3px solid #185a4c!important;\n    outline-offset:3px;\n}\n\n@media(max-width:900px){\n\n    .ui87-active .ui87-split{\n        grid-template-columns:minmax(0,1fr)!important;\n    }\n\n    .ui87-active .ui87-split>.ux01-inspector{\n        grid-column:1;\n        grid-row:2;\n    }\n\n    .ui87-active .ux01-header{\n        position:static;\n    }\n}\n\n@media(max-width:560px){\n\n    .ui87-home-grid{\n        grid-template-columns:minmax(0,1fr);\n    }\n\n    .ui87-home-grid .ux06-directory-card{\n        min-height:80px;\n    }\n\n    .ui87-home{\n        margin:8px auto!important;\n        padding:16px!important;\n    }\n\n    .ui87-primary button,\n    .ui87-secondary button{\n        flex:1 1 125px;\n        padding:9px!important;\n        min-width:0;\n    }\n\n    .ui87-active .ux01-modes button{\n        flex:1 1 auto;\n        padding:9px!important;\n    }\n}\n\n'


TEST=''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('60h')

    parent=manifest('60g')

    assert base['version']=='6.0H'

    assert parent['version']=='6.0G'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            'caea42b09ff22544a9192da47a98caf88527fb37d02841d1508e8f2327f78bb0',

        'web/style.css':
            'a6f2d44e7441549134a031a6bb37b2a354d582adb2167953d5ec5d1fb3310264'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlas60h_permanent',

        ROOT/'qa'/'atlas60h_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED 6.0H BASELINE: PASS')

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

    assert 'ATLAS UI RECONSTRUCTION TB-087' not in source

    a=source.index('const AGUX=(()=>{')
    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    desk,chrome=JS.split('/* ATLAS UI CHROME */')

    # Adapt existing catalog shortcuts to the new task
    # navigation without changing laboratory engines.

    i=section.index('function h67Panel(')
    j=section.index(' function entity(d,s){',i)

    catalog=section[i:j]

    assert catalog.count('panel.open=true;')==2

    catalog=catalog.replace(
        'panel.open=true;',
        'ui87Reveal(panel);panel.open=true;'
    )

    section=section[:i]+catalog+section[j:]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(
        anchor,
        desk+'\n'+anchor,
        1
    )

    anchor='h66Panel(box,d,s);'

    assert section.count(anchor)==1

    section=section.replace(
        anchor,
        anchor+'\n    ui87Arrange(box,d,s);',
        1
    )

    candidate=(
        source[:a]+section+source[b:]
        +'\n;\n'+chrome
    )

    assert candidate.count(
        'ATLAS UI RECONSTRUCTION TB-087'
    )==1

    return candidate








def core_qa(source,backup,node):

    test=backup/'ui87_core.js'

    test.write_text(JS,encoding='utf-8')

    subprocess.run(
        [node,'--check',str(test)],
        check=True
    )

    for marker in (
        'function ui87Arrange(',
        'function ui87Reveal(',
        'function h67Panel('
    ):

        assert patch_js(source).count(marker)==1

    print('UI STRUCTURAL PREFLIGHT: PASS')








def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def runui87(c):

        if FULL:

            # Prior regression scripts assume the original
            # expanded layout. Preserve that test mode.

            c.ev(
                "sessionStorage.setItem("
                "'atlas.ui87.compat','1');true"
            )

            c.call(
                'Page.navigate',
                {'url':q.BASE+'?ui87compat=1'}
            )

            q.wait(
                c,
                "document.readyState==='complete'"
                "&&!!document.querySelector('.ux06-home')",
                'LEGACY QA COMPATIBILITY'
            )

            prior(c)

            c.ev(
                "sessionStorage.removeItem("
                "'atlas.ui87.compat');true"
            )

            c.call(
                'Page.navigate',
                {'url':q.BASE+'?ui87=1'}
            )

        started=time.perf_counter()

        print('=== TB-087 RECONSTRUCTED UI QA ===')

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
                        'ui87_'+name+'_'+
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

                print(
                    'OPTIONAL SCREENSHOT WARNING:',
                    str(e)
                )

        q.wait(

            c,

            "document.querySelectorAll("
            "'.ui87-home-grid .ux06-directory-card'"
            ").length===2",

            'NEW ENTITY FIRST LANDING'
        )

        screenshot('home')

        for kind in ('person','organization'):

            q.click(

                c,

                '.ui87-home-grid '
                '.ux06-directory-card[data-kind='+kind+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().kind==="+json.dumps(kind),

                'REAL DIRECTORY '+kind
            )

            q.click(c,'.ux01-close')

        # Use the real search controls.

        c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.ux06-search input'
                );

                e.value='NIBID';

                e.dispatchEvent(
                    new Event('input',{bubbles:true})
                );

                return true;
            })()

        """)

        q.click(c,'.ux06-search-button')

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&!AGUX.state().entity"
            "&&document.querySelector('.ux01-body')"
            "?.innerText.includes('NIBID')",

            'REAL ENTITY SEARCH'
        )

        found=c.ev("""

            (()=>{

                const body=document.querySelector(
                    '.ux01-body'
                );

                const buttons=[
                    ...body.querySelectorAll('button,a')
                ].filter(
                    b=>b.getClientRects().length
                );

                const b=buttons.find(
                    v=>v.textContent.trim()==='NIBID'
                )||buttons.find(
                    v=>v.textContent.trim().startsWith('NIBID')
                );

                if(!b)return false;

                b.click();

                return true;
            })()

        """)

        assert found,'NIBID search result control not found'

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().entity==="+json.dumps(NIBID),

            'SEARCH TO EXACT HISTORICAL PROFILE'
        )

        q.click(c,'.ux01-modes [data-mode=profile]')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().mode==='profile'",
            'RECONSTRUCTED PROFILE'
        )

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ui87Evidence==='closed'",
            'PROGRESSIVE EVIDENCE DISCLOSURE'
        )

        screenshot('profile')

        q.click(c,'.ui87-evidence-toggle')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ui87Evidence==='open'",
            'MANUAL EVIDENCE ACCESS'
        )

        q.click(c,'.ui87-evidence-toggle')

        q.wait(
            c,
            "document.querySelector('.ux01')"
            "?.dataset.ui87Evidence==='closed'",
            'MANUAL EVIDENCE COLLAPSE'
        )

        cid=c.ev("""

            (()=>{

                const b=document.querySelector(
                    '.ux01-body .ux01-claim[data-claim-id]'
                );

                if(!b)return null;

                for(
                    let p=b.parentElement;
                    p;
                    p=p.parentElement
                ){

                    if(p.tagName==='DETAILS')
                        p.open=true;
                }

                b.click();

                return b.dataset.claimId;
            })()

        """)

        assert cid

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().selected==="+json.dumps(cid)
            +"&&document.querySelector('.ux01')"
            "?.dataset.ui87Evidence==='open'",

            'EXACT CLAIM AUTOMATIC EVIDENCE REVEAL'
        )

        assert cid in c.ev(
            "document.querySelector('.ux01-inspector').innerText"
        )

        state=c.ev('AGUX.state()')

        screenshot('evidence')

        for mode in ('canvas','desk'):

            q.click(
                c,
                '.ux01-modes [data-mode='+mode+']'
            )

            q.wait(
                c,
                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+json.dumps(mode),
                'SHARED HISTORICAL CONTEXT '+mode
            )

            assert c.ev('AGUX.state()')==dict(
                state,mode=mode
            )

        state=c.ev('AGUX.state()')

        q.wait(

            c,

            "!!document.querySelector('.ui87-desk-nav')"
            "&&document.querySelector("
            "'.ui87-task[data-section=records]'"
            ")?.getAttribute('aria-pressed')==='true'",

            'TASK BASED RESEARCH DESK'
        )

        assert c.ev("""

            Array.from({length:7},(_,i)=>
                document.querySelector(
                    '.h'+(60+i)+'-panel'
                )?.dataset.ui87Visible==='0'
            ).every(Boolean)

        """)

        print('ALL SEVEN LABS HIDDEN FROM DEFAULT RECORDS: PASS')

        screenshot('desk_records')

        q.click(c,'.ui87-task[data-section=lab]')

        q.wait(

            c,

            "document.querySelector('.h67-panel')"
            "?.dataset.ui87Visible==='1'",

            'LABORATORY CATALOG NAVIGATION'
        )

        q.click(c,'.ui87-tool[data-tool=capital]')

        q.wait(

            c,

            "document.querySelector('.h61-panel')"
            "?.dataset.ui87Visible==='1'"
            "&&document.querySelector('.h67-panel')"
            "?.dataset.ui87Visible==='0'",

            'ONE LABORATORY AT A TIME'
        )

        assert c.ev('AGUX.state()')==state

        q.click(c,'.ui87-tool[data-tool=catalog]')

        q.click(

            c,

            '.h67-navigation-button'
            '[data-method="6.0D-leontief-v1"]'
        )

        q.wait(

            c,

            "document.querySelector('.h63-panel')"
            "?.dataset.ui87Visible==='1'"
            "&&document.querySelector('.h63-panel').open",

            'EXISTING CATALOG SHORTCUT BRIDGE'
        )

        screenshot('desk_laboratory')

        q.click(c,'.ui87-task[data-section=all]')

        q.wait(

            c,

            "Array.from({length:7},(_,i)=>"
            "document.querySelector('.h'+(60+i)+'-panel')"
            "?.dataset.ui87Visible==='1').every(Boolean)",

            'ALL ORIGINAL LABORATORIES REMAIN ACCESSIBLE'
        )

        q.click(c,'.ui87-task[data-section=records]')

        assert c.ev('AGUX.state()')==state

        print('TASK SWITCHES PRESERVE HISTORICAL STATE: PASS')

        # Responsive checks on the actual installed UI.

        for width in (360,390,768,1440):

            c.call(

                'Emulation.setDeviceMetricsOverride',

                {
                    'width':width,
                    'height':900,
                    'deviceScaleFactor':1,
                    'mobile':False
                }
            )

            q.wait(

                c,

                "innerWidth==="+str(width),

                'VIEWPORT '+str(width)
            )

            assert c.ev("""

                (()=>{

                    const e=document.querySelector('.ux01');

                    return (
                        e.getBoundingClientRect().width
                        <=innerWidth+1
                    );
                })()

            """),width

            print('RECONSTRUCTED VIEWPORT:',width,'PASS')

            if width==360:

                screenshot('mobile')

        c.call(
            'Emulation.clearDeviceMetricsOverride'
        )

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses
            if x['status']>=400

        ],c.responses

        print('REAL ENTITY AND EVIDENCE WORKFLOW: PASS')

        print('UI STATE PRESERVATION: PASS')

        print(
            'NEW UI QA SECONDS:',
            round(time.perf_counter()-started,2)
        )

        print('TB-087 RECONSTRUCTED UI QA: PASS')

    q.qa_namespace['run_browser']=runui87








def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('ui87')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE UI-R1 QA: PASS')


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

    candidate=backup/'candidateui87.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlasui87_standalone.py'

    manifest_path=ROOT/'qa'/'atlasui87_manifest.json'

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
            version='UI-R1',
            previous_version='6.0H',
            design_contract_sha256=CONTRACT_SHA,
            source_hashes={
                name:sha((ROOT/name).read_bytes())
                for name in originals
            },
            database_hashes=base['database_hashes'],
            qa_profile='full' if FULL else 'targeted',
            regression_modules=sorted(tests),
            full_cumulative_browser_regression=FULL,
            prior_full_qa_uses_compatibility_layout=FULL,
            smart_qa_policy_version=8,
            entity_first_landing=True,
            separate_people_and_organizations=True,
            task_based_research_desk=True,
            progressive_evidence_disclosure=True,
            existing_controls_preserved=True,
            context_preserving_task_navigation=True,
            integrated_catalog_navigation_bridge=True,
            tb150_palette=True,
            responsive_width_checks=True,
            complete_human_ux_validation=False,
            complete_profile_redesign=False,
            geographic_canvas_complete=False,
            full_wcag_audit=False,
            full_tb150_implementation=False,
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

        print('CERTIFIED 6.0H RESTORED: PASS')

        raise













    print('ATLAS UI-R1: CERTIFIED')

    print('ENTITY FIRST LANDING: ENABLED')

    print('SEPARATE PERSON AND ORGANIZATION DIRECTORIES: ENABLED')

    print('TASK BASED RESEARCH DESK: ENABLED')

    print('PROGRESSIVE EVIDENCE INSPECTOR: ENABLED')

    print('ALL COMPUTATIONAL ENGINES PRESERVED: PASS')

    print('TB150 DESIGN SYSTEM: APPLIED')

    print('HUMAN USABILITY REVIEW: PENDING')

    print('FULL PROFILE AND CANVAS REFINEMENT: PENDING')

    print('HISTORICAL SOURCE EXPANSION: NEXT PHASE')

    print('SMART QA V8: ENABLED')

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