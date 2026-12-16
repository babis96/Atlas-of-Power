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

JS="\n\n/* ATLAS UI RECONSTRUCTION TB-088 */\n\nconst ui88Labels={\n\n    biography:'Βιογραφία',\n\n    roles:'Διοίκηση και αξιώματα',\n\n    family:'Οικογένεια',\n\n    ownership:'Ιδιοκτησία και συμμετοχές',\n\n    finance:'Οικονομικά στοιχεία',\n\n    institutions:'Θεσμικές σχέσεις',\n\n    other:'Λοιπές καταχωρίσεις'\n};\n\nconst ui88Templates={\n\n    person:{\n        label:'Φυσικό πρόσωπο',\n        order:[\n            'biography','roles','family',\n            'ownership','institutions',\n            'finance','other'\n        ]\n    },\n\n    bank:{\n        label:'Τραπεζικό προφίλ',\n        order:[\n            'finance','ownership','roles',\n            'institutions','biography',\n            'family','other'\n        ]\n    },\n\n    industrial:{\n        label:'Βιομηχανικό προφίλ',\n        order:[\n            'finance','ownership','roles',\n            'institutions','other',\n            'biography','family'\n        ]\n    },\n\n    public:{\n        label:'Θεσμικό προφίλ',\n        order:[\n            'institutions','roles','finance',\n            'ownership','biography',\n            'family','other'\n        ]\n    },\n\n    family:{\n        label:'Οικογενειακό προφίλ',\n        order:[\n            'family','biography','ownership',\n            'roles','finance',\n            'institutions','other'\n        ]\n    },\n\n    group:{\n        label:'Εταιρικός όμιλος',\n        order:[\n            'ownership','finance','roles',\n            'institutions','other',\n            'biography','family'\n        ]\n    },\n\n    generic:{\n        label:'Ιστορική οντότητα',\n        order:[\n            'roles','ownership','finance',\n            'institutions','biography',\n            'family','other'\n        ]\n    }\n};\n\nconst ui88States={\n\n    available:'Διαθέσιμα στοιχεία',\n\n    partial:'Μερική τεκμηρίωση',\n\n    unknown:'Δεν έχει καταγραφεί',\n\n    out_of_scope:'Εκτός ενεργού περιόδου',\n\n    conflicting:'Αντικρουόμενα στοιχεία'\n};\n\nconst ui88Reviews={\n\n    accepted:'Αποδεκτή καταχώριση',\n\n    unreviewed:'Προς επαλήθευση',\n\n    contested:'Αμφισβητούμενη',\n\n    rejected:'Απορριφθείσα'\n};\n\nconst ui88Metrics={\n\n    assets:'Σύνολο ενεργητικού',\n\n    equity:'Ίδια κεφάλαια',\n\n    deposits:'Καταθέσεις',\n\n    loans:'Δάνεια',\n\n    capital:'Κεφάλαιο',\n\n    disbursements:'Εκταμιεύσεις',\n\n    liabilities:'Υποχρεώσεις',\n\n    revenue:'Έσοδα'\n};\n\n\nfunction ui88Compat(){\n\n    try{\n\n        return ui87Compat()\n\n            ||sessionStorage.getItem(\n                'atlas.ui88.compat'\n            )==='1';\n\n    }catch{\n\n        return ui87Compat();\n    }\n}\n\n\nfunction ui88Model(d,s){\n\n    if(\n        !d.node\n        ||d.node.id!==s.entity\n        ||!d.profile\n        ||!Array.isArray(d.rows)\n    )return null;\n\n    const p=d.profile;\n\n    const preset=Object.hasOwn(\n        ui88Templates,p.preset\n    )?p.preset:'generic';\n\n    const template=ui88Templates[preset];\n\n    const modules=template.order.map(k=>{\n\n        const m=p.modules?.[k];\n\n        return {\n\n            key:k,\n\n            label:ui88Labels[k],\n\n            total:Number.isInteger(m?.total)\n                ?m.total:null,\n\n            state:m?.state||'unknown'\n        };\n    });\n\n    const readouts=Array.isArray(p.readouts)\n        ?p.readouts.slice(0,4)\n        :[];\n\n    return {\n\n        preset,\n\n        template,\n\n        modules,\n\n        readouts,\n\n        total:d.total,\n\n        rows:d.rows\n    };\n}\n\n\nasync function ui88OpenClaim(s,category,offset,id){\n\n    const before=h54Json(S.get());\n\n    if(\n        typeof id!=='string'\n        ||!id\n        ||!Number.isInteger(offset)\n        ||offset<0\n    )throw Error('Invalid historical claim location');\n\n    const response=await req({\n\n        mode:'ux02_context',\n\n        id:s.entity,\n\n        year:s.year,\n\n        category,\n\n        offset\n    });\n\n    if(\n        before!==h54Json(S.get())\n        ||!dialog.open\n    )return;\n\n    if(\n        response.node?.id!==s.entity\n        ||!response.rows?.some(r=>r.id===id)\n    )throw Error(\n        'Η καταχώριση δεν βρίσκεται πλέον στην ίδια θέση.'\n    );\n\n    S.restoreClaim({\n\n        page:'entity',\n\n        entity:s.entity,\n\n        facet:category,\n\n        offset\n\n    },id);\n\n    return render();\n}\n\n\nfunction ui88Profile(d,s){\n\n    const model=ui88Model(d,s);\n\n    if(!model)return;\n\n    const host=body;\n\n    const old=[...host.childNodes];\n\n    const page=E('section',null,'ui88-profile');\n\n    page.dataset.entityId=d.node.id;\n    page.dataset.preset=model.preset;\n    page.dataset.total=String(model.total);\n    page.dataset.year=s.year||'';\n    page.dataset.facet=s.facet||'';\n\n    const hero=E('header',null,'ui88-profile-hero');\n\n    const type=model.template.label;\n\n    hero.append(\n\n        E(\n            'p',\n            'ΙΣΤΟΡΙΚΟΣ ΑΤΛΑΝΤΑΣ / '+type,\n            'ui88-eyebrow'\n        ),\n\n        E('h1',d.node.label),\n\n        E(\n            'p',\n            s.year\n                ?'Ιστορική προβολή · '+s.year\n                :'Όλες οι καταγεγραμμένες περίοδοι',\n            'ui88-period'\n        )\n    );\n\n    if(d.node.kind==='unresolved_name'){\n\n        hero.append(E(\n\n            'small',\n\n            'Η ακριβής ταυτότητα της οντότητας παραμένει προς επαλήθευση.',\n\n            'ui88-warning'\n        ));\n    }\n\n    if(model.preset!=='person'){\n\n        hero.append(E(\n            'small',\n            'Ο τύπος παρουσίασης δεν αποτελεί αυτοτελή ιστορική ή νομική ταξινόμηση.'\n        ));\n    }\n\n    const actions=E('div',null,'ui88-actions');\n\n    actions.append(\n\n        B(\n            'Εξερεύνηση σχέσεων',\n            ()=>{\n                S.mode('canvas');\n                return render();\n            },\n            'ui88-go-canvas'\n        ),\n\n        B(\n            'Γραφείο έρευνας',\n            ()=>{\n                S.mode('desk');\n                return render();\n            },\n            'ui88-go-desk'\n        ),\n\n        B(\n            'Τεκμήρια',\n            ()=>{\n                const toggle=dialog.querySelector(\n                    '.ui87-evidence-toggle'\n                );\n\n                if(\n                    dialog.dataset.ui87Evidence!=='open'\n                    &&toggle\n                )toggle.click();\n\n                dialog.querySelector(\n                    '.ux01-inspector'\n                )?.scrollIntoView({\n                    block:'nearest'\n                });\n            },\n            'ui88-go-evidence'\n        )\n    );\n\n    hero.append(actions);\n\n    page.append(hero);\n\n    if(\n        model.readouts.length\n        &&['','finance'].includes(s.facet)\n    ){\n\n        const overview=E(\n            'section',null,'ui88-metrics'\n        );\n\n        overview.append(\n\n            E('h2','Οικονομική εικόνα'),\n\n            E(\n                'p',\n                'Αυτοτελή καταγεγραμμένα μεγέθη. Δεν αποτελούν απαραίτητα κοινό ισολογισμό.',\n                'ui88-muted'\n            )\n        );\n\n        const grid=E('div',null,'ui88-metric-grid');\n\n        for(const m of model.readouts){\n\n            const record=m.record;\n\n            const card=E(\n                'article',null,'ui88-metric'\n            );\n\n            card.dataset.metric=m.key||'';\n            card.dataset.claimId=record?.id||'';\n\n            const valid=\n\n                m.value!==null\n\n                &&m.value!==undefined\n\n                &&record\n\n                &&!record.blocked\n\n                &&m.state!=='conflicting'\n\n                &&m.state!=='unknown';\n\n            card.append(\n\n                E(\n                    'h3',\n                    ui88Metrics[m.key]||m.key||'Μέτρηση'\n                ),\n\n                E(\n                    'strong',\n                    valid?String(m.value):'Μη διαθέσιμο',\n                    'ui88-value'\n                ),\n\n                E(\n                    'p',\n                    record?.scope?.unit\n                        ||'Μονάδα μη προσδιορισμένη'\n                ),\n\n                E(\n                    'small',\n                    m.day||'Άγνωστη ημερομηνία'\n                ),\n\n                E(\n                    'small',\n                    ui88States[m.state]||'Μη αξιολογημένο'\n                ),\n\n                E(\n                    'small',\n                    ui88Reviews[record?.decision]\n                        ||'Κατάσταση άγνωστη'\n                )\n            );\n\n            if(!valid){\n\n                card.append(E(\n\n                    'small',\n\n                    'Δεν παρουσιάζεται μη ασφαλής αριθμητική τιμή.'\n                ));\n            }\n\n            if(\n                record?.id\n                &&Number.isInteger(m.offset)\n                &&typeof m.category==='string'\n            ){\n\n                const b=B(\n\n                    'Δες την καταχώριση',\n\n                    ()=>ui88OpenClaim(\n                        s,m.category,m.offset,record.id\n                    ),\n\n                    'ui88-metric-source'\n                );\n\n                b.dataset.claimId=record.id;\n\n                card.append(b);\n            }\n\n            grid.append(card);\n        }\n\n        overview.append(grid);\n\n        page.append(overview);\n    }\n\n    const topics=E(\n        'section',null,'ui88-topics'\n    );\n\n    topics.append(\n\n        E('h2','Θεματικές ενότητες'),\n\n        E(\n            'p',\n            'Οι αριθμοί μετρούν καταχωρίσεις και όχι ανεξάρτητες αποδείξεις.',\n            'ui88-muted'\n        )\n    );\n\n    const grid=E('div',null,'ui88-topic-grid');\n\n    function topic(k,label,total,state){\n\n        const b=B(\n\n            '',\n\n            ()=>move({\n                facet:k,\n                offset:0\n            }),\n\n            'ui88-topic'\n        );\n\n        b.dataset.facet=k;\n\n        b.setAttribute(\n\n            'aria-pressed',\n\n            String((s.facet||'')===k)\n        );\n\n        b.append(\n\n            E('span',label),\n\n            E(\n                'strong',\n                total===null?'—':String(total)\n            ),\n\n            E(\n                'small',\n                ui88States[state]||state\n            )\n        );\n\n        return b;\n    }\n\n    grid.append(topic(\n\n        '',\n\n        'Όλες οι καταχωρίσεις',\n\n        Number.isInteger(d.claim_total)\n            ?d.claim_total\n            :null,\n\n        'Συνολική επισκόπηση'\n    ));\n\n    for(const m of model.modules){\n\n        grid.append(topic(\n\n            m.key,\n\n            m.label,\n\n            m.total,\n\n            m.state\n        ));\n    }\n\n    topics.append(grid);\n\n    page.append(topics);\n\n    const records=E(\n        'section',null,'ui88-records'\n    );\n\n    records.append(\n\n        E(\n            'h2',\n            s.facet\n                ?ui88Labels[s.facet]||'Καταχωρίσεις'\n                :'Ιστορικές καταχωρίσεις'\n        ),\n\n        E(\n            'p',\n            model.total+' καταχωρίσεις στο ενεργό εύρος',\n            'ui88-muted'\n        )\n    );\n\n    if(!model.rows.length){\n\n        records.append(E(\n\n            'p',\n\n            'Δεν έχουν καταγραφεί στοιχεία σε αυτό το εύρος. Αυτό δεν αποδεικνύει ιστορική απουσία.',\n\n            'ui88-empty'\n        ));\n    }\n\n    const rows=model.rows;\n\n    for(const r of rows){\n\n        const article=E(\n            'article',null,'ui88-record'\n        );\n\n        article.dataset.claimId=r.id;\n\n        if(s.selected===r.id)\n            article.dataset.selected='true';\n\n        const metadata=E(\n            'div',null,'ui88-record-meta'\n        );\n\n        metadata.append(\n\n            E(\n                'span',\n                r.date||'Άγνωστη ημερομηνία'\n            ),\n\n            E(\n                'span',\n                ui88Labels[r.category]||r.category\n            ),\n\n            E(\n                'span',\n                ui88Reviews[r.decision]\n                    ||r.decision\n                    ||'Μη αξιολογημένο'\n            )\n        );\n\n        const text=String(\n\n            r.summary\n\n            ||r.literal\n\n            ||claimText(r)\n\n            ||''\n        );\n\n        const title=E(\n\n            'h3',\n\n            r.peer_label||claimText(r)\n        );\n\n        article.append(\n\n            metadata,\n\n            title,\n\n            E(\n                'p',\n                text.length>550\n                    ?text.slice(0,550)+'…'\n                    :text\n            )\n        );\n\n        if(r.amount!=null||r.value!=null){\n\n            article.append(E(\n\n                'p',\n\n                'Αναφερόμενο ποσό / τιμή: '+\n\n                (\n                    r.amount!=null\n                        ?String(r.amount)\n                        :String(r.value)\n                )+\n\n                ' '+(r.unit||'')\n            ));\n        }\n\n        article.append(\n\n            E(\n                'small',\n                r.locator||'Θέση πηγής μη καταγεγραμμένη'\n            ),\n\n            B(\n\n                'Επιθεώρηση τεκμηρίου',\n\n                ()=>ui88OpenClaim(\n                    s,\n                    s.facet||'',\n                    Number(s.offset||0),\n                    r.id\n                ),\n\n                'ui88-record-source'\n            )\n        );\n\n        records.append(article);\n    }\n\n    const pager=E('div',null,'ui88-pager');\n\n    const offset=Number(s.offset||0);\n\n    const prev=B(\n\n        'Προηγούμενη σελίδα',\n\n        ()=>move({\n            offset:Math.max(0,offset-25)\n        })\n    );\n\n    prev.disabled=offset===0;\n\n    const next=B(\n\n        'Επόμενη σελίδα',\n\n        ()=>move({offset:offset+25})\n    );\n\n    next.disabled=offset+25>=model.total;\n\n    pager.append(\n\n        prev,\n\n        E(\n            'span',\n            rows.length\n                ?`${offset+1}–${offset+rows.length} / ${model.total}`\n                :'0 καταχωρίσεις'\n        ),\n\n        next\n    );\n\n    records.append(pager);\n\n    page.append(records);\n\n    // Keep every original live control and renderer.\n    // No cloned controls, rewritten data or second state.\n\n    const advanced=E(\n        'details',null,'ui88-advanced'\n    );\n\n    advanced.append(E(\n\n        'summary',\n\n        'Αναλυτικές προβολές και πλήρης φάκελος'\n    ));\n\n    const original=E(\n        'div',null,'ui88-original-profile'\n    );\n\n    original.append(...old);\n\n    advanced.append(original);\n\n    page.append(advanced);\n\n    host.append(page);\n}\n\n\nfunction ui88Canvas(d,s){\n\n    if(!d.node||d.node.id!==s.entity)return;\n\n    const levels=[\n\n        'Επισκόπηση',\n\n        'Δίκτυο σχέσεων',\n\n        'Πίνακας σχέσεων',\n\n        'Χρονολόγιο',\n\n        'Ιστορικό σύστημα',\n\n        'Δομικές κοινότητες'\n    ];\n\n    const intro=E(\n        'section',null,'ui88-canvas-intro'\n    );\n\n    intro.append(\n\n        E(\n            'p',\n            'ΕΞΕΡΕΥΝΗΣΗ / '+(levels[s.level]||'Επισκόπηση'),\n            'ui88-eyebrow'\n        ),\n\n        E('h1',d.node.label),\n\n        E(\n            'p',\n            s.year||'Όλες οι περίοδοι'\n        ),\n\n        E(\n            'small',\n            'Δομική και χρονική εξερεύνηση πραγματικών καταχωρίσεων. Δεν αποτελεί γεωγραφικό χάρτη.'\n        )\n    );\n\n    body.prepend(intro);\n}\n\n\nfunction entity(d,s){\n\n    const result=ui88OriginalEntity(d,s);\n\n    if(\n        !ui88Compat()\n        &&s.world==='historical'\n        &&s.page==='entity'\n    ){\n\n        if(s.mode==='profile')\n            ui88Profile(d,s);\n\n        if(s.mode==='canvas')\n            ui88Canvas(d,s);\n    }\n\n    return result;\n}\n\n"



CSS='\n\n/* ATLAS UI RECONSTRUCTION TB-088 */\n\n.ui88-profile{\n    max-width:1100px;\n    margin:0 auto;\n    min-width:0;\n    color:#1d302d;\n    line-height:1.55;\n}\n\n.ui88-profile-hero,\n.ui88-canvas-intro{\n    padding:clamp(20px,4vw,36px);\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-radius:8px;\n    margin:0 0 24px;\n}\n\n.ui88-profile h1,\n.ui88-canvas-intro h1{\n    color:#1d302d;\n    font:400 clamp(30px,5vw,52px)/1.12 Georgia,serif;\n    margin:12px 0;\n    overflow-wrap:anywhere;\n}\n\n.ui88-eyebrow{\n    color:#185a4c;\n    font-size:11px;\n    letter-spacing:.12em;\n    font-weight:700;\n}\n\n.ui88-period{\n    font-size:16px;\n    color:#52645d;\n}\n\n.ui88-profile small,\n.ui88-canvas-intro small{\n    display:block;\n    color:#52645d;\n    line-height:1.55;\n    margin:6px 0;\n    overflow-wrap:anywhere;\n}\n\n.ui88-warning{\n    background:#fff3dc;\n    padding:10px 12px;\n    border-left:3px solid #ab763b;\n}\n\n.ui88-actions{\n    display:flex;\n    flex-wrap:wrap;\n    gap:8px;\n    margin-top:22px;\n}\n\n.ui88-actions button,\n.ui88-record-source,\n.ui88-metric-source,\n.ui88-pager button{\n    background:#fffefa!important;\n    color:#185a4c!important;\n    border:1px solid #aebfb4!important;\n    border-radius:5px!important;\n    padding:10px 14px!important;\n    min-height:40px;\n    white-space:normal;\n    font:600 14px/1.35 system-ui,sans-serif;\n}\n\n.ui88-go-canvas{\n    background:#185a4c!important;\n    color:white!important;\n}\n\n.ui88-profile>section{\n    margin:26px 0;\n}\n\n.ui88-profile h2{\n    margin:0 0 8px!important;\n    font:400 28px/1.2 Georgia,serif!important;\n}\n\n.ui88-muted{\n    color:#52645d;\n    font-size:14px;\n}\n\n.ui88-metric-grid,\n.ui88-topic-grid{\n    display:grid;\n    grid-template-columns:\n        repeat(auto-fit,minmax(min(100%,190px),1fr));\n    gap:12px;\n    margin:16px 0;\n}\n\n.ui88-metric{\n    min-width:0;\n    background:#fffefa;\n    padding:18px;\n    border:1px solid #d6ded5;\n    border-radius:7px;\n}\n\n.ui88-metric h3{\n    font:600 15px/1.35 system-ui,sans-serif!important;\n    margin:0 0 14px;\n}\n\n.ui88-value{\n    display:block;\n    font:400 30px/1.2 Georgia,serif;\n    color:#185a4c;\n    overflow-wrap:anywhere;\n}\n\n.ui88-metric p{\n    font-size:14px;\n    margin:6px 0;\n}\n\n.ui88-topic{\n    display:flex!important;\n    flex-direction:column;\n    align-items:flex-start!important;\n    justify-content:flex-start!important;\n    gap:6px;\n    text-align:left!important;\n    background:#fffefa!important;\n    color:#1d302d!important;\n    border:1px solid #d6ded5!important;\n    border-radius:6px!important;\n    padding:15px!important;\n    white-space:normal;\n    min-height:110px;\n    min-width:0;\n    font-size:14px!important;\n}\n\n.ui88-topic strong{\n    font:400 27px/1.2 Georgia,serif;\n    color:#185a4c;\n}\n\n.ui88-topic[aria-pressed="true"]{\n    border:2px solid #185a4c!important;\n    background:#e9f0e9!important;\n}\n\n.ui88-records{\n    background:#fffefa;\n    padding:clamp(14px,3vw,26px);\n    border:1px solid #d6ded5;\n    border-radius:7px;\n    min-width:0;\n}\n\n.ui88-record{\n    border-bottom:1px solid #d6ded5;\n    padding:20px 4px;\n    min-width:0;\n    overflow-wrap:anywhere;\n}\n\n.ui88-record[data-selected="true"]{\n    border-left:3px solid #ab763b;\n    padding-left:14px;\n    background:#f7f3e8;\n}\n\n.ui88-record h3{\n    font:400 21px/1.35 Georgia,serif!important;\n    margin:10px 0!important;\n}\n\n.ui88-record p{\n    font-size:14px;\n    margin:10px 0;\n    line-height:1.6;\n}\n\n.ui88-record-meta{\n    display:flex;\n    flex-wrap:wrap;\n    gap:6px 12px;\n    color:#52645d;\n    font-size:12px;\n}\n\n.ui88-record-source{\n    margin-top:12px;\n}\n\n.ui88-empty{\n    padding:18px;\n    background:#f4f4ee;\n    border:1px solid #d6ded5;\n}\n\n.ui88-pager{\n    display:flex;\n    flex-wrap:wrap;\n    align-items:center;\n    justify-content:space-between;\n    gap:10px;\n    margin:20px 0 0;\n}\n\n.ui88-pager button:disabled{\n    opacity:.45;\n    cursor:default;\n}\n\n.ui88-advanced{\n    margin:25px 0;\n    border:1px solid #d6ded5;\n    background:#fffefa;\n    padding:16px;\n    border-radius:7px;\n    min-width:0;\n}\n\n.ui88-advanced>summary{\n    font-weight:600;\n    color:#185a4c;\n    cursor:pointer;\n}\n\n.ui88-original-profile{\n    margin-top:20px;\n    min-width:0;\n    overflow-x:auto;\n}\n\n.ui88-profile :focus-visible{\n    outline:3px solid #185a4c!important;\n    outline-offset:3px;\n}\n\n.ui88-canvas-intro{\n    margin-bottom:18px;\n}\n\n.ui87-active .ux03-scroll{\n    background:#fffefa;\n    border:1px solid #d6ded5;\n    border-radius:7px;\n    overflow:auto;\n    max-width:100%;\n}\n\n@media(max-width:600px){\n\n    .ui88-topic-grid{\n        grid-template-columns:\n            repeat(2,minmax(0,1fr));\n    }\n\n    .ui88-metric-grid{\n        grid-template-columns:minmax(0,1fr);\n    }\n\n    .ui88-profile-hero{\n        padding:18px;\n    }\n\n    .ui88-actions button{\n        flex:1 1 125px;\n        min-width:0;\n    }\n\n    .ui88-record{\n        padding-top:16px;\n        padding-bottom:16px;\n    }\n}\n\n'



TEST=''



def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(name):

    return json.loads(
        (ROOT/'qa'/f'atlas{name}_manifest.json')
        .read_text(encoding='utf-8-sig')
    )


def load_qa():

    base=manifest('ui87')

    parent=manifest('60h')

    assert base['version']=='UI-R1'

    assert parent['version']=='6.0H'

    assert base['design_contract_sha256']==CONTRACT_SHA

    trusted=dict(parent['source_hashes'])

    trusted.update({

        'web/app.js':
            '0ebacd78999d09ce8c694b56f6535027cef20ec77a117dfad6839b5d693eab4f',

        'web/style.css':
            'ff07a0c0225159a9876f1a8f15df31dab96d980fce776d964db347c7a72fc8f1'
    })

    assert base['source_hashes']==trusted

    assert base['database_hashes']==parent['database_hashes']

    spec=importlib.util.spec_from_file_location(

        'atlasui87_permanent',

        ROOT/'qa'/'atlasui87_standalone.py'
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    chain=old.load_qa()

    assert chain[-1]==parent

    print('CERTIFIED UI-R1 BASELINE: PASS')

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

    assert 'ATLAS UI RECONSTRUCTION TB-088' not in source

    a=source.index('const AGUX=(()=>{')

    b=source.index('const AG40=(()=>{',a)

    section=source[a:b]

    anchor=' function entity(d,s){'

    assert section.count(anchor)==1

    section=section.replace(

        anchor,

        JS+'\n function ui88OriginalEntity(d,s){',

        1
    )

    result=source[:a]+section+source[b:]

    assert result.count(
        'ATLAS UI RECONSTRUCTION TB-088'
    )==1

    assert result.count(
        'function ui88OriginalEntity(d,s)'
    )==1

    return result









def core_qa(source,backup,node):

    test=backup/'ui88_core.js'

    test.write_text(JS,encoding='utf-8')

    subprocess.run(
        [node,'--check',str(test)],
        check=True
    )

    candidate=patch_js(source)

    for marker in (

        'function ui88Profile(',

        'function ui88Canvas(',

        'function ui88OriginalEntity(',

        'function ui88OpenClaim(',

        'function ui87Arrange('
    ):

        assert candidate.count(marker)==1

    # Compare every original function byte-for-byte
    # after removing only the newly inserted layer.

    restored=candidate.replace(

        JS+'\n function ui88OriginalEntity(d,s){',

        ' function entity(d,s){',

        1
    )

    assert restored==source

    print('ALL ORIGINAL FRONTEND CODE PRESERVED: PASS')

    print('UI-R2 STRUCTURAL PREFLIGHT: PASS')









def prepare_browser(old,previous,chain,base):

    q05,inner,q43,q=qa_parts(chain)

    old.prepare_browser(*chain)

    prior=q.qa_namespace['run_browser']

    def runui88(c):

        if FULL:

            c.ev(
                "sessionStorage.setItem("
                "'atlas.ui88.compat','1');true"
            )

            c.call(
                'Page.navigate',
                {'url':q.BASE+'?ui88compat=1'}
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
                "'atlas.ui88.compat');true"
            )

            c.call(
                'Page.navigate',
                {'url':q.BASE+'?ui88=1'}
            )

        started=time.perf_counter()

        print('=== TB-088 HISTORICAL PROFILE QA ===')

        PERSON=(
            'adapter:00073fbce960a9a7c727257eeb272c'
            '56408d66bddb7d325107986e33244ea84a'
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
                        'ui88_'+name+'_'
                        +datetime.now().strftime(
                            '%Y%m%d_%H%M%S_%f'
                        )
                        +'.png'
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

        def open_profile(id,preset):

            c.ev(

                "(async()=>{await AGUX.open({id:"

                +json.dumps(id)+

                "});return true})()"
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().entity==="

                +json.dumps(id),

                'REAL HISTORICAL ENTITY'
            )

            if c.ev('AGUX.state().mode')!='profile':

                q.click(
                    c,
                    '.ux01-modes [data-mode=profile]'
                )

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&document.querySelector('.ui88-profile')"

                "?.dataset.entityId==="

                +json.dumps(id)+

                "&&document.querySelector('.ui88-profile')"

                "?.dataset.preset==="

                +json.dumps(preset),

                'TYPED PROFILE '+preset
            )

        def check_profile():

            state=c.ev('AGUX.state()')

            data=q.get(dict(

                mode='ux02_context',

                id=state['entity'],

                year=state['year'],

                category=state['facet'],

                offset=str(state['offset'])
            ))

            actual=c.ev("""

                (()=>{

                    const p=document.querySelector(
                        '.ui88-profile'
                    );

                    return {

                        total:Number(p.dataset.total),

                        preset:p.dataset.preset,

                        ids:[
                            ...p.querySelectorAll(
                                '.ui88-record'
                            )
                        ].map(r=>r.dataset.claimId),

                        metrics:[
                            ...p.querySelectorAll(
                                '.ui88-metric'
                            )
                        ].map(r=>({

                            key:r.dataset.metric,

                            claim:r.dataset.claimId,

                            value:r.querySelector(
                                '.ui88-value'
                            ).textContent
                        }))
                    };
                })()

            """)

            assert actual['total']==data['total']

            assert actual['preset']==data['profile']['preset']

            assert actual['ids']==[
                r['id'] for r in data['rows']
            ]

            assert len(actual['metrics'])<=4

            readouts={
                r['key']:r
                for r in data['profile']['readouts']
            }

            for m in actual['metrics']:

                r=readouts[m['key']]

                record=r.get('record')

                assert m['claim']==(
                    record['id'] if record else ''
                )

                valid=(
                    r.get('value') is not None
                    and record
                    and not record.get('blocked')
                    and r['state'] not in (
                        'unknown','conflicting'
                    )
                )

                expected=(
                    str(r['value'])
                    if valid
                    else 'Μη διαθέσιμο'
                )

                assert m['value']==expected

            print(
                'EXACT PROFILE API CONTENT: PASS',
                actual['total'],'records'
            )

            return state,data

        open_profile(NIBID,'bank')

        state,data=check_profile()

        assert c.ev(

            "document.querySelector('.ui88-advanced')"

            "?.open===false"
        )

        print('PROGRESSIVE PROFILE DISCLOSURE: PASS')

        screenshot('bank')

        # Open the exact economic record using its
        # source-scoped readout, not a fuzzy match.

        metric=c.ev("""

            (()=>{

                const b=document.querySelector(
                    '.ui88-metric-source'
                );

                return b?.dataset.claimId||null;
            })()

        """)

        assert metric

        q.click(c,'.ui88-metric-source')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().selected==="

            +json.dumps(metric)+

            "&&document.querySelector('.ux01')"

            "?.dataset.ui87Evidence==='open'",

            'ECONOMIC READOUT TO EXACT EVIDENCE'
        )

        assert metric in c.ev(

            "document.querySelector("

            "'.ux01-inspector').innerText"
        )

        selected=c.ev('AGUX.state()')

        screenshot('economic_evidence')

        q.click(c,'.ui88-go-canvas')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='canvas'"

            "&&!!document.querySelector("

            "'.ui88-canvas-intro')",

            'PROFILE TO HISTORICAL CANVAS'
        )

        assert c.ev('AGUX.state()')==dict(
            selected,mode='canvas'
        )

        screenshot('canvas')

        q.click(c,'.ux01-modes [data-mode=desk]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='desk'"

            "&&!!document.querySelector('.ui87-desk-nav')",

            'SAME EVIDENCE IN RESEARCH DESK'
        )

        assert c.ev('AGUX.state()')==dict(
            selected,mode='desk'
        )

        q.click(c,'.ux01-modes [data-mode=profile]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.ui88-profile')"

            "&&AGUX.state().mode==='profile'",

            'RETURN TO HISTORICAL PROFILE'
        )

        assert c.ev('AGUX.state()')==selected

        # Thematic navigation uses the existing store.

        q.click(

            c,

            '.ui88-topic[data-facet=ownership]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().facet==='ownership'"

            "&&document.querySelector('.ui88-profile')"

            "?.dataset.facet==='ownership'",

            'OWNERSHIP PROFILE SECTION'
        )

        state,data=check_profile()

        assert state['selected'] is None

        screenshot('ownership')

        if data['total']>25:

            q.click(c,'.ui88-pager button:last-child')

            q.wait(

                c,

                "document.querySelector('.ux01')"

                "?.dataset.ready==='true'"

                "&&AGUX.state().offset===25",

                'PROFILE PAGINATION'
            )

            check_profile()

        q.click(c,'.ux01-close')

        open_profile(PERSON,'person')

        # Reset inherited thematic filter if necessary.

        q.click(c,'.ui88-topic[data-facet=""]')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().facet===''",

            'PERSON OVERVIEW'
        )

        state,data=check_profile()

        assert data['node']['kind']=='person'

        assert c.ev(

            "document.querySelector("

            "'.ui88-topic-grid .ui88-topic:nth-child(2)'"

            ").dataset.facet"

        )=='biography'

        print('PERSON-SPECIFIC THEMATIC ORDER: PASS')

        screenshot('person')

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

                'UI-R2 VIEWPORT '+str(width)
            )

            assert c.ev("""

                (()=>{

                    const p=document.querySelector(
                        '.ui88-profile'
                    );

                    return p.getBoundingClientRect().width
                        <=innerWidth+1;
                })()

            """),width

            print('PROFILE WIDTH:',width,'PASS')

            if width==360:

                screenshot('mobile_person')

        c.call(
            'Emulation.clearDeviceMetricsOverride'
        )

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses
            if x['status']>=400

        ],c.responses

        print('EXACT SHARED CONTEXT: PASS')

        print('REAL BANK AND PERSON PROFILES: PASS')

        print(

            'NEW PROFILE QA SECONDS:',

            round(time.perf_counter()-started,2)
        )

        print('TB-088 HISTORICAL PROFILE QA: PASS')

        q.click(c,'.ux01-close')

    q.qa_namespace['run_browser']=runui88









def verify_only():

    old,previous,chain,base=load_qa()

    q05,inner,q43,q=qa_parts(chain)

    current=manifest('ui88')

    for name,digest in current['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest,name

    q05.protected(q43,current)

    prepare_browser(old,previous,chain,base)

    q.browser_qa()

    print('STANDALONE UI-R2 QA: PASS')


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

    candidate=backup/'candidateui88.js'

    candidate.write_bytes(new['web/app.js'])

    subprocess.run([node,'--check',str(candidate)],check=True)

    candidate.unlink()

    stage=time.perf_counter()

    core_qa(source,backup,node)

    print('CORE QA SECONDS:',round(time.perf_counter()-stage,2))

    permanent=ROOT/'qa'/'atlasui88_standalone.py'

    manifest_path=ROOT/'qa'/'atlasui88_manifest.json'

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

            version='UI-R2',

            previous_version='UI-R1',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in originals
            },

            database_hashes=base['database_hashes'],

            qa_profile='full' if FULL else 'targeted',

            regression_modules=sorted(tests),

            full_cumulative_browser_regression=FULL,

            smart_qa_policy_version=9,

            entity_first_landing_preserved=True,

            seven_profile_presentation_templates=True,

            real_bank_and_person_profile_qa=True,

            historical_metric_readouts=True,

            max_four_economic_readouts=True,

            blocked_numeric_values_suppressed=True,

            thematic_navigation=True,

            exact_claim_navigation=True,

            shared_evidence_inspector=True,

            paginated_historical_records=True,

            existing_frontend_functions_preserved=True,

            progressive_advanced_profile=True,

            contextual_canvas_header=True,

            responsive_width_checks=True,

            human_usability_validation=False,

            visual_screenshot_review=False,

            complete_geographic_canvas=False,

            full_wcag_audit=False,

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

        print('CERTIFIED UI-R1 RESTORED: PASS')

        raise















    print('ATLAS UI-R2: CERTIFIED')

    print('HISTORICAL PROFILE REDESIGN: ENABLED')

    print('SEVEN PRESENTATION TEMPLATES: ENABLED')

    print('REAL BANK AND PERSON PROFILES: PASS')

    print('ECONOMIC READOUTS: ENABLED')

    print('EXACT EVIDENCE NAVIGATION: PASS')

    print('THEMATIC PROFILE NAVIGATION: ENABLED')

    print('ORIGINAL ANALYTICAL FUNCTIONS: PRESERVED')

    print('CONTEXTUAL HISTORICAL CANVAS: ENABLED')

    print('VISUAL SCREENSHOT REVIEW: PENDING')

    print('HUMAN USABILITY REVIEW: PENDING')

    print('SMART QA V9: ENABLED')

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