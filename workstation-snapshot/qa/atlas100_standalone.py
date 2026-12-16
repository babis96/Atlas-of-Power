from pathlib import Path
import json
# Exact original byte sequence, no regex heuristic.
def patch(s, block):
    def one(a,b):
        nonlocal s
        assert s.count(a)==1,(a[:120],s.count(a))
        s=s.replace(a,b,1)
    one(' function build(){\n\n    dialog=E(\'dialog\',null,\'ux01\');',block+'\n function build(){\n\n    dialog=E(\'dialog\',null,\'ux01\');')
    one('    dialog.append(\n        header,bar,controls,status,layout\n    );','    dialog.append(\n        header,bar,controls,status,layout\n    );\n    if(a1Enabled())a1Shell(header,controls,layout,right,raw);')
    # Old skip buttons remain keyboard reachable in compatibility mode only
    one("        header.append(\n\n            B(\n\n                'Στα αποτελέσματα',","        if(!a1Enabled())header.append(\n\n            B(\n\n                'Στα αποτελέσματα',")
    one('    if(host)ux06Home(host);','    if(host)ux06Home(host);\n    if(a1Enabled()){S.scope({page:"home"});open();}')
    one('    if(s.world!==\'historical\')return;\n\n    try{\n\n        ux06Validate(s);','    if(s.world!==\'historical\'||["home","library"].includes(s.page))return;\n\n    try{\n\n        ux06Validate(s);')
    # Override dispatch only for new shell, keep legacy path identical.
    one(' function directory(d){\n\n    body.append(', ' function directory(d){\n    if(a1Enabled())return a1RenderDirectory(d,S.get());\n\n    body.append(')
    one('function entity(d,s){\n\n    const result=ui88OriginalEntity(d,s);','''function entity(d,s){
    if(a1Enabled()){
        a1Remember(d.node);
        if(s.mode==='profile')a1Profile(d,s);
        else if(s.mode==='canvas')a1Canvas(d,s);
        else{
            ui88OriginalEntity(d,s);
            // The first three children are the old title and two metadata rows.
            for(let i=0;i<3;i++)body.firstElementChild?.remove();
            for(const el of body.children)if(el.matches('h3,small'))el.classList.add('a1-desk-heading');
            body.prepend(a1Hero(d,s,'Γραφείο έρευνας'));
        }
        rawQuery.value=d.node.label.slice(0,120);rawQuery.disabled=false;
        return;
    }
    const result=ui88OriginalEntity(d,s);''')
    one("    status.textContent='';\n\n    try{\n\n        if(s.world!=='historical'){","""    status.textContent='';
    if(a1Enabled())a1Update(s);
    try{
        if(a1Enabled()&&s.page==='home'){await a1RenderHome(token);return;}
        if(a1Enabled()&&s.page==='library'){await a1RenderLibrary(s,token);return;}

        if(s.world!=='historical'){""")
    one("        const step=s.page==='directory'?60:25;\n\n        const prev=B(","        const step=s.page==='directory'?60:25;\n        if(a1Enabled()){a1Pager(d,s,step);}else{\n        const prev=B(")
    one("            next\n        );\n\n        if(\n            s.raw&&d.node&&","            next\n        );\n        }\n\n        if(\n            s.raw&&d.node&&")
    one("        dialog.dataset.total=String(d.total);\n\n    }catch(e){","        dialog.dataset.total=String(d.total);\n        if(a1Enabled())a1Update(s);\n\n    }catch(e){")
    one("            status.textContent=\n                'Αποτυχία ανάκτησης';","            status.textContent=\n                'Αποτυχία ανάκτησης';\n            if(a1Enabled())body.append(B('Επανάληψη',render));")
    # Keep old observers for compatibility only; direct renderer doesn't need them.
    one("        if(!dlg?.open)return;\n\n        const header=dlg.querySelector('.ux01-header');","        if(!dlg?.open||dlg.classList.contains('atlas1'))return;\n\n        const header=dlg.querySelector('.ux01-header');")
    one("        const d=document.querySelector('dialog.ux01');\n\n        if(!d)return;","        const d=document.querySelector('dialog.ux01');\n\n        if(!d||d.classList.contains('atlas1'))return;")
    # Prevent UI87 from modifying the underlying old landing when new shell is active,
    # leaving all old workstation navigation operational when closing the shell.
    one("        if(!h)return;\n\n        const person=h.querySelector(","        if(!h||document.querySelector('dialog.atlas1'))return;\n\n        const person=h.querySelector(")
    # Native desk sections: arrange ALL modules after construction, including comparison and hypotheses.
    one("    ui87Arrange(box,d,s);\n    h51Panel(box,d,s);\n    ux04Comparison(box,d,s);","""    if(!a1Enabled())ui87Arrange(box,d,s);
    h51Panel(box,d,s);
    ux04Comparison(box,d,s);
    if(a1Enabled()){ownership.classList.add('a1-ownership');ui87Arrange(box,d,s);}""")
    one("const ui87Groups=[\n    ['records','Καταγραφές'],","const ui87Groups=[\n    ['records','Καταγραφές'],\n    ...(a1Enabled()?[['economy','Οικονομία']]:[]),")
    one("const ui87Modules=[\n    ['compare'","const ui87Modules=[\n    ...(a1Enabled()?[['economy','ownership','.a1-ownership','Μετοχική σύνθεση']]:[]),\n    ['compare'")
    # a1Enable function declarations are hoisted in closure, no TDZ.
    # No extra globals/mocks.
    return s

JS="/* ATLAS 1.0 / unified product shell, real AGUX context. */\nfunction a1Enabled(){\n    try{\n        const p=new URLSearchParams(location.search);\n        return p.get('atlasui')!=='090' &&\n          (!p.has('qa40')||p.has('atlas1')) &&\n          !['atlas.ui87.compat','atlas.ui88.compat','atlas.ui90.compat'].some(k=>sessionStorage.getItem(k)==='1');\n    }catch{return false}\n}\nlet a1Side,a1Rail,a1Evidence,a1RecentBox,a1Filter,a1Last='',a1Selection='',a1ComparePending=false;\nconst a1Kinds={person:'Φυσικά πρόσωπα',organization:'Οργανισμοί',government:'Δημόσιοι θεσμοί',unresolved_name:'Προς ταυτοποίηση'};\nconst a1KindLabel=n=>({person:'Φυσικό πρόσωπο',organization:'Οργανισμός',government:'Δημόσιος θεσμός',unresolved_name:'Ταυτότητα προς επαλήθευση'}[n.kind]||n.kind||'Οντότητα');\nfunction a1Heading(text,sub){\n    const x=E('div',null,'a1-heading');\n    x.append(E('h1',text));if(sub)x.append(E('p',sub));return x;\n}\nfunction a1Directory(k='',q=''){\n    S.mode('profile');return move({page:'directory',entity:null,kind:k,q,facet:'',offset:0});\n}\nfunction a1OpenEntity(n){\n    S.mode('profile');return choose(n);\n}\nfunction a1Home(){a1ComparePending=false;return move({page:'home',entity:null,kind:'',q:'',facet:'',offset:0})}\nfunction a1Library(){return move({page:'library',entity:null,kind:'',q:'',facet:'',offset:0})}\nfunction a1Folder(){return move({page:'folder',offset:0})}\nfunction a1Compare(){\n    const s=S.get();\n    if(!s.entity){\n        a1ComparePending=true;\n        return a1Directory();\n    }\n    a1ComparePending=false;\n    S.scope({page:'entity'});\n    S.mode('desk');\n    ui87Memory.set(JSON.stringify(h50Scope(S.get())),{group:'compare',tool:'compare'});\n    return render();\n}\nfunction a1Recent(){\n    try{\n        const x=JSON.parse(localStorage.getItem('atlas.ui1.recent')||'[]');\n        return Array.isArray(x)?x.filter(n=>typeof n?.id==='string'&&typeof n.label==='string').slice(0,6):[];\n    }catch{return []}\n}\nfunction a1Remember(n){\n    if(!n?.id)return;\n    try{localStorage.setItem('atlas.ui1.recent',JSON.stringify([{id:n.id,label:n.label,kind:n.kind},...a1Recent().filter(x=>x.id!==n.id)].slice(0,6)))}catch{}\n}\nfunction a1Row(n){\n    const b=B('',()=>{const r=a1OpenEntity(n);if(a1ComparePending){a1ComparePending=false;return Promise.resolve(r).then(a1Compare)}return r},'a1-row ux01-entity');\n    b.dataset.entityId=n.id;\n    const icon=E('span',n.kind==='person'?'Π':n.kind==='government'?'Δ':n.kind==='unresolved_name'?'?':'Ο','a1-icon');\n    const text=E('span',null,'a1-rowtext');text.append(E('strong',n.label),E('small',a1KindLabel(n)));\n    b.append(icon,text,E('span','→','a1-arrow'));return b;\n}\nfunction a1Search(placeholder,val,callback){\n    const f=E('form',null,'a1-search'),input=E('input'),submit=E('button','Αναζήτηση','a1-primary');\n    input.type='search';input.placeholder=placeholder;input.value=val||'';input.setAttribute('aria-label',placeholder);submit.type='submit';\n    f.append(input,submit);f.onsubmit=e=>{e.preventDefault();Promise.resolve(callback(input.value.trim())).catch(err=>status.textContent=String(err))};return f;\n}\nfunction a1SetRail(open){\n    if(!a1Rail)return;\n    dialog.dataset.a1Evidence=open?'open':'closed';\n    a1Rail.hidden=!open;\n    a1Evidence.setAttribute('aria-expanded',String(open));\n    a1Evidence.textContent=open?'Κλείσιμο τεκμηρίων':'Τεκμήρια';\n}\nfunction a1ToggleRail(){\n    const open=dialog.dataset.a1Evidence!=='open';a1SetRail(open);\n    if(open&&innerWidth<=900)a1Rail.querySelector('.a1-close-evidence')?.focus();\n}\nfunction a1Shell(header,controls,layout,right,raw){\n    dialog.classList.add('atlas1');\n    dialog.dataset.a1Evidence='closed';\n    const brand=B('',a1Home,'a1-brand');\n    brand.append(E('span','A','a1-mark'),E('span','ATLAS','a1-wordmark'));\n    brand.lastChild.append(E('small','OF POWER'));\n    const tools=E('div',null,'a1-top-tools');\n    const world=E('span','Ιστορικός κόσμος','a1-world');\n    a1Evidence=B('Τεκμήρια',a1ToggleRail,'a1-evidence-button');\n    a1Evidence.setAttribute('aria-controls','a1-rail');a1Evidence.setAttribute('aria-expanded','false');\n    tools.append(world,a1Evidence,B('Φάκελος',a1Folder),B('UI-090',()=>location.assign('/?atlasui=090'),'a1-compat'));\n    header.replaceChildren(brand,nav,tools);header.classList.add('a1-top');\n    a1Side=E('aside',null,'a1-side');\n    const entries=E('nav',null,'a1-index');entries.setAttribute('aria-label','Ευρετήριο');\n    const sideButton=(text,action,key)=>{const b=B(text,action,'a1-side-button');b.dataset.a1Route=key;entries.append(b);return b};\n    entries.append(E('h3','Ευρετήριο'));\n    sideButton('⌂  Αρχική',a1Home,'home');\n    for(const [k,v] of Object.entries(a1Kinds))sideButton(v,()=>a1Directory(k),'dir:'+k);\n    entries.append(E('h3','Έρευνα'));\n    sideButton('Φάκελος',a1Folder,'folder');\n    sideButton('Σύγκριση',a1Compare,'compare');\n    sideButton('Βιβλιοθήκη',a1Library,'library');\n    sideButton('Παλαιά εργαλεία',()=>dialog.close(),'legacy').classList.add('ux01-close');\n    a1RecentBox=E('div',null,'a1-recent');a1Side.append(entries,a1RecentBox);\n    const main=E('div',null,'a1-main');\n    const context=E('div',null,'a1-context');back.textContent='←';back.setAttribute('aria-label','Προηγούμενη κατάσταση');\n    a1Filter=B('Φίλτρα',()=>{controls.hidden=!controls.hidden;a1Filter.setAttribute('aria-expanded',String(!controls.hidden))},'a1-filter-toggle');\n    a1Filter.setAttribute('aria-controls','a1-controls');\n    context.append(back,bar,a1Filter);\n    controls.id='a1-controls';controls.hidden=true;\n    const content=E('div',null,'a1-content');\n    body.classList.add('a1-body');\n    a1Rail=right;right.id='a1-rail';right.classList.add('a1-rail');right.setAttribute('aria-label','Τεκμήρια');right.hidden=true;\n    const close=B('×',()=>{a1SetRail(false);a1Evidence.focus()},'a1-close-evidence');close.setAttribute('aria-label','Κλείσιμο επιθεωρητή');\n    const railTitle=E('div',null,'a1-rail-title');railTitle.append(E('h2','Επιθεωρητής'),close);right.prepend(railTitle);\n    const rawPanel=E('details',null,'a1-raw-panel');rawPanel.append(E('summary','Αναζήτηση πρωτογενών σελίδων'),raw);right.append(rawPanel);\n    content.append(body,right);\n    main.append(context,controls,status,content);\n    const grid=E('div',null,'a1-grid');grid.append(a1Side,main);\n    dialog.replaceChildren(header,grid);\n    dialog.addEventListener('cancel',e=>{e.preventDefault();if(dialog.dataset.a1Evidence==='open'){a1SetRail(false);a1Evidence.focus()}else if(S.depth()){S.back();render()}});\n}\nfunction a1Update(s){\n    if(!a1Enabled())return;\n    dialog.dataset.a1Page=s.page;\n    const sel=s.selected?'c:'+s.selected:s.raw?'r:'+JSON.stringify([s.raw.sha256,s.raw.page,s.raw.body_hash]):'';\n    const contextKey=JSON.stringify([s.page,s.entity,s.year,s.facet,s.kind,s.q,s.offset]);\n    if(sel!==a1Selection||!sel&&contextKey!==a1Last)a1SetRail(Boolean(sel));\n    const key=JSON.stringify([contextKey,s.mode,s.level]);\n    if(dialog.dataset.a1Context!==key)dialog.scrollTop=0;\n    dialog.dataset.a1Context=key;a1Selection=sel;a1Last=contextKey;\n    const filter=dialog.querySelector('#a1-controls');\n    a1Filter.hidden=s.page!=='entity'&&s.page!=='directory';\n    if(a1Filter.hidden)filter.hidden=true;\n    a1Filter.setAttribute('aria-expanded',String(!filter.hidden));\n    filter.dataset.a1Page=s.page;\n    a1Evidence.disabled=s.page!=='entity'&&!(s.page==='folder'&&s.raw);\n    if(a1Evidence.disabled)a1SetRail(false);\n    for(const b of nav.children)b.disabled=s.page!=='entity';\n    const route=s.page==='directory'?'dir:'+s.kind:s.page;\n    for(const b of a1Side.querySelectorAll('[data-a1-route]'))b.setAttribute('aria-current',b.dataset.a1Route===route?'page':'false');\n    a1RecentBox.replaceChildren();\n    const rec=a1Recent();\n    if(rec.length){a1RecentBox.append(E('h3','Πρόσφατα'));for(const n of rec)a1RecentBox.append(B(n.label,()=>a1OpenEntity(n),'a1-side-button'))}\n}\nasync function a1RenderHome(token){\n    const hero=E('section',null,'a1-homehero');\n    hero.append(E('h1','Η ιστορία μέσα από πρόσωπα και οργανισμούς.'),E('p','Ανακάλυψε ποιοι συνδέονται, πότε και με ποια τεκμήρια. Ξεκίνα από μια οντότητα και ακολούθησε τις σχέσεις της στον χρόνο.'),a1Search('Όνομα προσώπου, οργανισμού ή εναλλακτική ονομασία…','',q=>a1Directory('',q)));\n    const cards=E('div',null,'a1-homecards'),results=E('div',null,'a1-home-results'),rec=E('div'),recent=E('div',null,'a1-list');\n    for(const [k,t,desc] of [['person','Φυσικά πρόσωπα','Βιογραφίες, αξιώματα, οικογενειακές και οικονομικές σχέσεις.'],['organization','Οργανισμοί','Επιχειρήσεις, τράπεζες, ιδιοκτησία και διοίκηση.']]){\n        const b=B('',()=>a1Directory(k),'a1-directory-card');b.dataset.kind=k;b.append(E('h2',t),E('p',desc),E('strong','Άνοιγμα ευρετηρίου →'),E('small','Ανάκτηση πλήθους…','a1-count'));cards.append(b);\n    }\n    rec.append(E('h2','Ξεκίνα την εξερεύνηση'),recent);\n    const research=E('div');research.append(E('h2','Ο χώρος έρευνάς σου'));\n    const folder=E('section',null,'a1-card');folder.append(E('h3','Ερευνητικός φάκελος'),E('p','Αποθηκευμένα τεκμήρια, σημειώσεις και ερευνητικό πλαίσιο.'),B('Άνοιγμα φακέλου',a1Folder));\n    ux06ResumeButton=B('Συνέχεια τελευταίας έρευνας',()=>ux06Resume(),'a1-resume');\n    try{ux06ResumeButton.disabled=!localStorage.getItem(ux06Key)}catch{ux06ResumeButton.disabled=true}\n    folder.append(ux06ResumeButton);research.append(folder);\n    results.append(rec,research);body.replaceChildren(hero,cards,results);\n    const samples=await Promise.allSettled(['person','organization'].map(kind=>req({mode:'search',q:'',kind,offset:0})));\n    if(token!==ticket||!dialog.open)return;\n    const seen=new Set(),rows=[];\n    samples.forEach((v,i)=>{\n        const count=cards.children[i].querySelector('.a1-count');\n        if(v.status==='fulfilled'){count.textContent=v.value.total+' καταχωρίσεις';rows.push(...v.value.rows.slice(0,3))}\n        else count.textContent='Το πλήθος δεν είναι διαθέσιμο';\n    });\n    for(const n of [...a1Recent(),...rows])if(!seen.has(n.id)&&seen.size<8){seen.add(n.id);recent.append(a1Row(n))}\n    if(!seen.size)recent.append(E('p','Δεν ανακτήθηκαν οντότητες.'));\n    dialog.dataset.ready='true';\n}\nfunction a1RenderDirectory(d,s){\n    body.append(a1Heading(a1Kinds[s.kind]||'Ιστορικές οντότητες',d.total+' καταχωρίσεις · όχι πιστοποιημένες ταυτότητες'));\n    if(a1ComparePending)body.append(E('p','Επίλεξε την πρώτη οντότητα της σύγκρισης.','a1-notice'));\n    body.append(a1Search('Αναζήτηση ονόματος ή alias',s.q,q=>a1Directory(s.kind,q)));\n    const tabs=E('div',null,'a1-tabs');\n    for(const [k,v] of [['','Όλες'],...Object.entries(a1Kinds)]){const b=B(v,()=>a1Directory(k,s.q));b.setAttribute('aria-pressed',String(s.kind===k));tabs.append(b)}\n    body.append(tabs);\n    const list=E('div',null,'a1-list');\n    for(const n of d.rows)list.append(a1Row(n));\n    if(!d.rows.length)list.append(E('p','Δεν βρέθηκαν καταχωρίσεις.','a1-empty'));\n    body.append(list);\n}\nfunction a1Hero(d,s,sub){\n    const hero=E('section',null,'a1-hero');\n    const preset=d.profile?.preset;\n    hero.append(E('p',sub||ui88Templates[preset]?.label||a1KindLabel(d.node),'a1-kicker'),E('h1',d.node.label),E('p',s.year?'Ιστορική προβολή · '+s.year:'Όλες οι καταγεγραμμένες περίοδοι','a1-muted'));\n    if(d.node.kind==='unresolved_name')hero.append(E('span','Ταυτότητα προς επαλήθευση','a1-warning'));\n    const actions=E('div',null,'a1-actions');\n    actions.append(B('Σύγκριση',a1Compare),B('Τεκμήρια',()=>a1SetRail(true)),B(s.mode==='canvas'?'Προφίλ':'Σχέσεις →',()=>{S.mode(s.mode==='canvas'?'profile':'canvas');return render()},'a1-primary'));\n    hero.append(actions);return hero;\n}\nfunction a1Profile(d,s){\n    const model=ui88Model(d,s);if(!model)return ui88OriginalEntity(d,s);\n    const page=E('section',null,'a1-profile');page.dataset.preset=model.preset;page.dataset.entityId=d.node.id;page.dataset.total=String(d.total);\n    page.append(a1Hero(d,s));\n    const tabs=E('div',null,'a1-tabs');tabs.setAttribute('aria-label','Θεματικές προφίλ');\n    for(const m of [{key:'',label:'Επισκόπηση',total:d.claim_total},...model.modules]){\n        const b=B(m.label,()=>move({facet:m.key,offset:0}),'a1-topic');b.dataset.facet=m.key;b.setAttribute('aria-pressed',String(s.facet===m.key));if(Number.isInteger(m.total))b.title=m.total+' καταχωρίσεις';tabs.append(b);\n    }\n    tabs.append(B('Τεκμήρια',()=>a1SetRail(true)));page.append(tabs);\n    if(['','finance'].includes(s.facet)&&model.readouts.length){\n        const metrics=E('section',null,'a1-metrics');\n        for(const m of model.readouts){\n            const r=m.record,valid=m.value!=null&&r&&!r.blocked&&!['unknown','conflicting'].includes(m.state),card=E('article',null,'a1-metric');\n            card.dataset.metric=m.key||'';card.dataset.claimId=r?.id||'';\n            card.append(E('p',ui88Metrics[m.key]||m.key),E('strong',valid?String(m.value):'Μη διαθέσιμο'),E('small',r?.scope?.unit||'Μονάδα άγνωστη'),E('small',[m.day||'Άγνωστη ημερομηνία',ui88Reviews[r?.decision]||ui88States[m.state]||'Μη αξιολογημένο'].join(' · ')));\n            if(r?.id&&Number.isInteger(m.offset)&&typeof m.category==='string'){\n                const b=B('Τεκμήριο ↗',()=>ui88OpenClaim(s,m.category,m.offset,r.id),'a1-link');b.dataset.claimId=r.id;card.append(b);\n            }\n            metrics.append(card);\n        }page.append(metrics);\n    }\n    page.append(E('p',d.total+' καταχωρίσεις στο ενεργό εύρος · δεν αποτελούν ανεξάρτητες αποδείξεις.','a1-notice'));\n    const records=E('section',null,'a1-records');\n    records.append(E('h2',s.facet?ui88Labels[s.facet]||'Καταχωρίσεις':'Ιστορικές καταχωρίσεις'));\n    const list=E('div',null,'a1-list');\n    for(const r of model.rows){\n        const b=B('',()=>{a1SetRail(true);return selectClaim(r)},'a1-record');\n        b.dataset.claimId=r.id;b.setAttribute('aria-pressed',String(s.selected===r.id));\n        const meta=E('span',null,'a1-record-date');meta.append(E('strong',r.date||'Άγνωστη ημερομηνία'),E('small',ui88Labels[r.category]||r.category||''));\n        const title=E('span',null,'a1-rowtext');title.append(E('strong',r.peer_label||r.predicate||claimText(r)),E('small',r.locator||'Θέση πηγής μη καταγεγραμμένη'));\n        const value=r.value??r.amount;\n        if(value!=null)title.append(E('small',String(value)+' '+(r.unit||'Μονάδα άγνωστη')));\n        b.append(meta,title,E('span',ui88Reviews[r.decision]||r.decision||'','a1-record-review'),E('span','↗','a1-arrow'));list.append(b);\n    }\n    if(!model.rows.length)list.append(E('p','Δεν έχουν καταγραφεί στοιχεία σε αυτό το εύρος. Αυτό δεν αποδεικνύει ιστορική απουσία.','a1-empty'));\n    records.append(list);page.append(records);\n    const legacy=E('details',null,'a1-card a1-advanced');legacy.append(E('summary','Πλήρης αναλυτική προβολή'));\n    // Keep original live renderer in a collapsible component, without cloning.\n    ui88OriginalEntity(d,s);legacy.append(...body.childNodes);page.append(legacy);body.append(page);\n}\nfunction a1Canvas(d,s){\n    body.append(a1Hero(d,s,'Εξερεύνηση σχέσεων'));\n    ux03Canvas(d,s);\n    const box=body.querySelector('.ux03-canvas');if(!box)return;\n    box.firstElementChild?.remove();\n    const svg=box.querySelector('svg.ux03-svg');\n    if(svg&&s.level===1){\n        const a=E('div',null,'a1-actions');let z=1;const v=svg.viewBox.baseVal,base=[v.x,v.y,v.width,v.height];let x=base[0],y=base[1];\n        const apply=()=>svg.setAttribute('viewBox',[x,y,base[2]/z,base[3]/z].join(' '));\n        a.append(B('−',()=>{z=Math.max(1,z/1.3);if(z===1){x=base[0];y=base[1]}apply()}),B('+',()=>{z=Math.min(5,z*1.3);apply()}),B('Επαναφορά',()=>{z=1;x=base[0];y=base[1];apply()}));\n        box.querySelector('.ux03-scroll')?.before(a);let drag=null;\n        svg.addEventListener('pointerdown',e=>{if(z===1||e.target.closest('[role=button]'))return;drag=[e.clientX,e.clientY,x,y];svg.setPointerCapture(e.pointerId)});\n        svg.addEventListener('pointermove',e=>{if(!drag)return;const r=svg.getBoundingClientRect();x=drag[2]-(e.clientX-drag[0])*base[2]/z/r.width;y=drag[3]-(e.clientY-drag[1])*base[3]/z/r.height;apply()});\n        for(const ev of ['pointerup','pointercancel'])svg.addEventListener(ev,()=>drag=null);\n    }\n}\nasync function a1RenderLibrary(s,token){\n    const d=await api('library?'+new URLSearchParams({q:s.q,offset:s.offset}));\n    if(token!==ticket||!dialog.open)return;\n    body.append(a1Heading('Βιβλιοθήκη',d.total+' πρωτότυπα αρχεία'),a1Search('Τίτλος, URL ή SHA-256',s.q,q=>move({q,offset:0})));\n    const list=E('div',null,'a1-list');\n    for(const r of d.rows){\n        const row=E('article',null,'a1-library-row');row.append(E('h3',r.title||r.url||r.sha256),E('small',r.sha256),E('p',String(r.bytes)+' bytes'));\n        if(r.url)row.append(urlLink(r.url));row.append(B('Μεταδεδομένα',async()=>{const data=await api('object?sha='+encodeURIComponent(r.sha256));if(token!==ticket)return;const pre=E('pre',JSON.stringify(data,null,2));row.append(pre)}));list.append(row);\n    }\n    if(!d.rows.length)list.append(E('p','Δεν βρέθηκαν διαθέσιμα αρχεία.','a1-empty'));\n    body.append(list);a1Pager(d,s,60);dialog.dataset.ready='true';\n}\nfunction a1Pager(d,s,step){\n    const p=E('div',null,'a1-pager'),prev=B('← Προηγούμενη',()=>move({offset:Math.max(0,s.offset-step)})),next=B('Επόμενη →',()=>move({offset:s.offset+step}));\n    prev.disabled=s.offset===0;next.disabled=s.offset+step>=d.total;\n    p.append(prev,E('span',d.total?(s.offset+1)+'–'+Math.min(s.offset+step,d.total)+' / '+d.total:'0 καταχωρίσεις'),next);body.append(p);\n}\n"
CSS='/* ATLAS 1.0 / approved model design tokens and components */\ndialog.atlas1[open]{--a-bg:#f4f4ee;--a-paper:#fffefa;--a-ink:#1d302d;--a-muted:#52645d;--a-line:#d6ded5;--a-accent:#185a4c;--a-gold:#ab763b;position:fixed;inset:0;width:100vw;height:100dvh;max-width:none;max-height:none;margin:0;padding:0;border:0;border-radius:0;background:var(--a-bg);color:var(--a-ink);overflow:auto;font:14px/1.5 system-ui,sans-serif;overscroll-behavior:contain}\n.atlas1 [hidden]{display:none!important}\n.atlas1 *{box-sizing:border-box;min-width:0}\n.atlas1 h1,.atlas1 h2,.atlas1 h3{color:var(--a-ink);font-family:Georgia,serif;font-weight:400;line-height:1.18}\n.atlas1 h1{font-size:clamp(29px,3.8vw,52px);margin:8px 0 12px;overflow-wrap:break-word}\n.atlas1 h2{font-size:25px;margin:12px 0 15px}\n.atlas1 h3{font-size:19px;margin:5px 0 10px}\n.atlas1 p{margin:8px 0;line-height:1.55}\n.atlas1 button,.atlas1 input,.atlas1 select{border:1px solid var(--a-line);border-radius:5px;color:var(--a-ink);background:var(--a-paper);min-height:39px;padding:8px 12px;font:inherit;white-space:normal;box-sizing:border-box}\n.atlas1 button:hover:not(:disabled){border-color:var(--a-accent);background:#e8eee7}\n.atlas1 button:disabled{opacity:.52}\n.atlas1 button:focus-visible,.atlas1 a:focus-visible,.atlas1 input:focus-visible,.atlas1 summary:focus-visible{outline:2px solid var(--a-accent);outline-offset:3px}\n.atlas1 button.a1-primary{background:var(--a-accent);color:white;border-color:var(--a-accent)}\n.atlas1 small{color:var(--a-muted);font-size:12px}\n.atlas1 .a1-top{position:sticky;top:0;z-index:25;min-height:66px;display:grid;grid-template-columns:224px minmax(0,1fr) auto;align-items:center;gap:12px;background:var(--a-paper);border-bottom:1px solid var(--a-line);padding:0 20px;box-shadow:none}\n.atlas1 .a1-brand{display:flex;align-items:center;text-align:left;gap:10px;border:0;background:transparent;padding:5px 0}\n.atlas1 .a1-mark{display:grid;place-items:center;width:35px;height:35px;border:1px solid var(--a-accent);border-radius:50%;font:25px Georgia,serif;color:var(--a-accent)}\n.atlas1 .a1-wordmark{font:700 20px Georgia,serif;letter-spacing:.13em}\n.atlas1 .a1-wordmark small{font:9px/1.4 system-ui;letter-spacing:.1em;margin:4px 0 0}\n.atlas1 .ux01-modes{display:flex;align-items:stretch;justify-content:center;gap:6px;flex-wrap:wrap}\n.atlas1 .ux01-modes button{min-height:63px;border:0;border-bottom:2px solid transparent;border-radius:0;background:transparent;color:var(--a-muted);font-weight:600;padding:10px 16px}\n.atlas1 .ux01-modes [aria-pressed=true]{border-bottom-color:var(--a-accent);background:transparent;color:var(--a-accent)}\n.atlas1 .a1-top-tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap}\n.atlas1 .a1-top-tools button{border:0;background:transparent}\n.atlas1 .a1-world{color:var(--a-muted);font-size:12px;white-space:nowrap;border:1px solid var(--a-line);padding:8px}\n.atlas1 .a1-grid{display:grid;grid-template-columns:224px minmax(0,1fr);align-items:start;min-height:calc(100dvh - 66px)}\n.atlas1 .a1-side{position:sticky;top:66px;width:224px;height:calc(100dvh - 66px);overflow:auto;background:#ecefe5;color:var(--a-muted);border-right:1px solid var(--a-line);padding:18px 14px;display:flex;flex-direction:column;gap:24px}\n.atlas1 .a1-index{display:grid;gap:3px}\n.atlas1 .a1-side h3{font:700 10px/1.4 system-ui;letter-spacing:.12em;text-transform:uppercase;color:var(--a-accent);margin:16px 8px 5px}\n.atlas1 .a1-side-button{border:0;background:transparent;text-align:left;color:var(--a-muted);width:100%;padding:10px 12px;min-height:39px;display:block}\n.atlas1 .a1-side-button[aria-current=page]{background:#dae6d9;color:var(--a-accent);font-weight:700}\n.atlas1 .a1-main{min-width:0;padding:22px clamp(18px,3vw,44px) 48px}\n.atlas1 .a1-context{display:flex;align-items:center;gap:12px;margin:0 0 14px;min-width:0}\n.atlas1 .a1-context .ux01-context{font-size:12px;flex:1;background:transparent;border:0;padding:0;color:var(--a-muted);margin:0}\n.atlas1 .a1-context .ux01-back{border:0;background:transparent;font-size:17px}\n.atlas1[data-a1-page=home] .a1-context{display:none}\n.atlas1 .ux01-controls{display:flex;gap:8px;padding:12px;background:var(--a-paper);border:1px solid var(--a-line);border-radius:6px;flex-wrap:wrap;margin-bottom:16px}\n.atlas1 .ux01-controls input{flex:1 1 160px;width:auto}\n.atlas1 .ux01-controls select{flex:0 1 auto;width:auto}\n.atlas1 .ux01-controls[data-a1-page=entity] :is([aria-label="Αναζήτηση οντότητας"],[aria-label="Τύπος οντότητας"],.ux01-search){display:none}\n.atlas1 .ux01-controls[data-a1-page=directory] :is([aria-label="Έτος"],[aria-label="Θεματική"],.ux01-filter){display:none}\n.atlas1 .ux01-status:empty{display:none}\n.atlas1 .a1-content{display:grid;grid-template-columns:minmax(0,1fr);align-items:start;gap:20px;min-width:0}\n.atlas1[data-a1-evidence=open] .a1-content{grid-template-columns:minmax(0,1fr) minmax(270px,330px)}\n.atlas1 .a1-body{padding:0;border:0;border-radius:0;background:transparent;overflow:visible;width:100%;min-width:0}\n.atlas1 .a1-homehero{padding:18px 0 10px;max-width:950px}\n.atlas1 .a1-homehero h1{font:400 clamp(36px,5.1vw,68px)/1.12 Georgia,serif;letter-spacing:-.025em;max-width:800px}\n.atlas1 .a1-homehero>p{font-size:16px;color:var(--a-muted);max-width:690px;margin:22px 0}\n.atlas1 .a1-search{display:flex;gap:7px;align-items:center;max-width:720px;border:1px solid #b5c5b6;background:var(--a-paper);border-radius:6px;padding:6px;margin:16px 0 20px}\n.atlas1 .a1-search input{flex:1;width:100%;min-width:0;border:0;background:transparent;font-size:14px}\n.atlas1 .a1-search button{flex:none}\n.atlas1 .a1-homecards,.atlas1 .a1-home-results{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}\n.atlas1 .a1-home-results{margin-top:30px}\n.atlas1 .a1-directory-card,.atlas1 .a1-card{border:1px solid var(--a-line);border-radius:6px;background:var(--a-paper);padding:20px 22px;text-align:left;min-width:0;box-shadow:none}\n.atlas1 .a1-directory-card strong{display:block;color:var(--a-accent);margin:10px 0}\n.atlas1 .a1-directory-card p,.atlas1 .a1-card p{color:var(--a-muted)}\n.atlas1 .a1-card button{margin:8px 6px 0 0}\n.atlas1 .a1-list{background:var(--a-paper);border:1px solid var(--a-line);border-radius:6px;overflow:hidden}\n.atlas1 .a1-row,.atlas1 .a1-record{width:100%;display:grid;align-items:center;grid-template-columns:42px minmax(0,1fr) auto;gap:12px;text-align:left;border:0;border-bottom:1px solid var(--a-line);border-radius:0;padding:13px 15px;background:var(--a-paper);color:var(--a-ink);margin:0}\n.atlas1 .a1-row:last-child,.atlas1 .a1-record:last-child{border-bottom:0}\n.atlas1 .a1-icon{width:39px;height:39px;background:#e7eee6;border:1px solid var(--a-line);border-radius:5px;display:grid;place-items:center;color:var(--a-accent);font:20px Georgia,serif}\n.atlas1 .a1-rowtext strong{display:block;font:400 18px/1.35 Georgia,serif}\n.atlas1 .a1-rowtext small{margin:3px 0 0}\n.atlas1 .a1-arrow{color:var(--a-accent)}\n.atlas1 .a1-hero{position:relative;padding:14px 0 20px;border-bottom:1px solid var(--a-line)}\n.atlas1 .a1-kicker{font-size:11px;letter-spacing:.10em;font-weight:700;text-transform:uppercase;color:var(--a-accent)}\n.atlas1 .a1-muted{color:var(--a-muted)}\n.atlas1 .a1-actions{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end;margin:12px 0}\n.atlas1 .a1-warning{display:inline-block;background:#f6eedb;color:#775329;border:1px solid #e8d4af;border-radius:3px;padding:4px 8px;font-size:12px}\n.atlas1 .a1-tabs{display:flex;gap:4px;flex-wrap:wrap;border-bottom:1px solid var(--a-line);margin:10px 0 18px}\n.atlas1 .a1-tabs button{border:0;border-radius:0;border-bottom:2px solid transparent;background:transparent;color:var(--a-muted);padding:11px 12px}\n.atlas1 .a1-tabs [aria-pressed=true]{background:transparent;border-bottom:2px solid var(--a-accent);color:var(--a-accent);font-weight:700}\n.atlas1 .a1-profile{max-width:none;width:100%}\n.atlas1 .a1-metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr));gap:0;border:1px solid var(--a-line);background:var(--a-paper);border-radius:6px;overflow:hidden;margin:16px 0}\n.atlas1 .a1-metric{background:var(--a-paper);border:0;border-right:1px solid var(--a-line);border-radius:0;padding:16px;margin:0;box-shadow:none}\n.atlas1 .a1-metric:nth-child(even){background:#e5ece3}\n.atlas1 .a1-metric strong{display:block;font:400 30px Georgia,serif;color:var(--a-accent)}\n.atlas1 .a1-link{border:0;background:transparent;padding:0;min-height:30px;color:var(--a-accent);font-size:12px}\n.atlas1 .a1-notice{border-left:3px solid var(--a-gold);padding:10px 12px;background:#f4eedf;color:#775329;font-size:12px}\n.atlas1 .a1-record{grid-template-columns:minmax(90px,130px) minmax(0,1fr) minmax(75px,115px) auto}\n.atlas1 .a1-record .a1-rowtext strong{font:600 14px/1.4 system-ui}\n.atlas1 .a1-record-date strong{font-size:12px;color:var(--a-accent)}\n.atlas1 .a1-record-review{font-size:11px;color:var(--a-muted)}\n.atlas1 .a1-record[aria-pressed=true]{background:#e5ece3;color:var(--a-ink);box-shadow:inset 3px 0 var(--a-accent)}\n.atlas1 .a1-empty{padding:20px;color:var(--a-muted)}\n.atlas1 .a1-pager{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:14px;margin-top:18px}\n.atlas1 .a1-advanced{margin:20px 0}\n.atlas1 .a1-advanced summary{cursor:pointer;color:var(--a-accent);font-weight:600}\n.atlas1 .a1-rail{position:sticky;top:82px;max-height:calc(100dvh - 98px);overflow:auto;align-self:start;display:block;border:1px solid var(--a-line);border-radius:6px;background:var(--a-paper);padding:14px}\n.atlas1 .a1-rail-title{display:flex;justify-content:space-between;align-items:center;gap:8px;border-bottom:1px solid var(--a-line)}\n.atlas1 .a1-rail-title h2{font-size:20px}\n.atlas1 .a1-rail .ux01-inspector,.atlas1 .a1-rail .ux01-raw{border:0;padding:12px 0;background:transparent}\n.atlas1 .a1-rail .ux01-inspector h3{display:none}\n.atlas1 .a1-rail .ux01-inspector small{overflow-wrap:anywhere}\n.atlas1 .a1-rail .ux01-inspector button,.atlas1 .a1-rail .ux01-raw button{width:100%;text-align:left}\n.atlas1 .a1-rail .a1-raw-panel{border-top:1px solid var(--a-line);padding:12px 0}\n.atlas1 .a1-library-row{border:0;border-bottom:1px solid var(--a-line);padding:14px 18px;margin:0;background:var(--a-paper);border-radius:0}\n.atlas1 .a1-library-row a{display:block;overflow-wrap:anywhere}\n.atlas1 .a1-library-row pre{white-space:pre-wrap;overflow-wrap:anywhere}\n.atlas1 .ux03-canvas,.atlas1 .ux04-desk{margin-top:18px;min-width:0}\n.atlas1 .ux03-scroll,.atlas1 .ux01-scroll{max-width:100%;overflow:auto}\n.atlas1 .ux03-svg{min-width:620px}\n.atlas1 .ux03-nav,.atlas1 .ui87-primary,.atlas1 .ui87-secondary{display:flex;flex-wrap:wrap;gap:6px}\n.atlas1 [data-ui87-visible="0"]{display:none!important}\n.atlas1 .a1-body:has(.ux04-desk[data-ui87-group]:not([data-ui87-group=records]):not([data-ui87-group=all]))>.ux01-scroll{display:none}\n.atlas1 .a1-body:has(.ux04-desk[data-ui87-group]:not([data-ui87-group=records]):not([data-ui87-group=all]))>.a1-desk-heading{display:none}\n.atlas1 .ux04-desk .ui87-desk-nav{margin-top:0}\n.atlas1 .ux04-desk .ui87-task-note{font-size:12px;color:var(--a-muted)}\n.atlas1 .ux04-desk .ui87-secondary button,.atlas1 .ux04-desk .ui87-primary button{font-size:13px!important}\n@media(max-width:1150px){.atlas1 .a1-top{grid-template-columns:165px minmax(0,1fr) auto;padding:0 12px}.atlas1 .a1-top-tools{gap:3px}.atlas1 .a1-top-tools .a1-world{display:none}.atlas1 .a1-grid{grid-template-columns:185px minmax(0,1fr)}.atlas1 .a1-side{width:185px}.atlas1 .a1-main{padding:18px}}\n@media(max-width:900px){.atlas1 .a1-top{grid-template-columns:1fr auto;gap:0;min-height:60px}.atlas1 .ux01-modes{grid-column:1/-1;grid-row:2}.atlas1 .ux01-modes button{min-height:41px;padding:8px 12px}.atlas1 .a1-grid{display:block}.atlas1 .a1-side{width:100%;height:auto;position:static;padding:8px 12px;display:block;border-right:0;border-bottom:1px solid var(--a-line)}.atlas1 .a1-index{display:flex;overflow-x:auto;gap:4px}.atlas1 .a1-side h3,.atlas1 .a1-recent{display:none}.atlas1 .a1-side-button{white-space:nowrap;width:auto;flex:none;padding:7px 10px}.atlas1 .a1-content,.atlas1[data-a1-evidence=open] .a1-content{grid-template-columns:minmax(0,1fr)}.atlas1 .a1-rail{position:fixed;z-index:40;bottom:0;top:auto;left:0;right:0;width:100%;max-height:72dvh;border-radius:12px 12px 0 0;box-shadow:0 -8px 32px #1d302d33;padding:12px 18px}.atlas1 .a1-context{gap:4px}.atlas1 .a1-main{padding:14px}.atlas1 .a1-homehero h1{font-size:clamp(34px,6vw,48px)}}\n@media(max-width:540px){.atlas1 .a1-homecards,.atlas1 .a1-home-results{grid-template-columns:minmax(0,1fr)}.atlas1 .a1-top-tools button{padding:6px;min-height:35px;font-size:12px}.atlas1 .a1-top-tools .a1-compat{display:none}.atlas1 .a1-record{grid-template-columns:85px minmax(0,1fr) auto;gap:7px;padding:10px}.atlas1 .a1-record-review{grid-column:2;grid-row:2;display:block}.atlas1 .a1-record .a1-arrow{grid-column:3;grid-row:1}.atlas1 .a1-actions{justify-content:flex-start}.atlas1 .a1-metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.atlas1 .a1-metric{padding:12px}.atlas1 .a1-metric strong{font-size:24px}.atlas1 .a1-directory-card,.atlas1 .a1-card{padding:16px}}\n'
EXPECTED={'atlas.py': '5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62', 'atlas_knowledge.py': '66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7', 'web/app.js': 'b342e5e6fc1c60f5fbee4f55045c24d382a1eaeefa3fac5231c593136a52baec', 'web/index.html': '0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8', 'web/style.css': '310eaa9731fa0d60b02659bdd576266b6d8a8fbf1d1f10c79c46a758c988ae32'}
QA90='6e6927d74142ae377eb0b92bbe96204e98a92518806e87fe5aca811dd73e4da3'
CANDIDATE={'web/app.js': 'cc694705ec04e1937a550c51bd3b9e8b48b165490d22c0c8102b09f451f1a008', 'web/style.css': '09b5fc15329e91e73c1b3bbb3a536724932488af281f6d204247a7e5abf82826'}
# ATLAS 1.0 / production installation: one transactional frontend stage.
from pathlib import Path
import sys,hashlib,json,datetime,importlib.util,subprocess,shutil,socket,time,tempfile
ROOT=Path.home()/'Documents'/'Codex'/'Atlas-Workstation'
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def readjson(p):return json.loads(p.read_bytes().decode('utf-8-sig'))
def load():
    base=readjson(ROOT/'qa/atlasui90_manifest.json')
    need(base['version']=='UI-090' and base['source_hashes']==EXPECTED,'Unexpected UI-090 manifest')
    path=ROOT/'qa/atlasui90_standalone.py'
    need(sha(path.read_bytes())==QA90,'UI-090 QA source differs')
    spec=importlib.util.spec_from_file_location('atlasui90_permanent',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    old,previous,chain,b=mod.load_qa()
    q05,inner,q43,q=mod.qa_parts(chain)
    need(base['database_hashes']==b['database_hashes'],'Protected database manifest differs')
    return base,q05,inner,q43,q
def browser(q):
    def run(c):
        def w(expr,label):q.wait(c,expr,label,timeout=45)
        def click(sel):q.click(c,sel)
        def js(s):return json.dumps(s,ensure_ascii=False)
        def ready(page=None,mode=None):
            expr="document.querySelector('dialog.atlas1')?.dataset.ready==='true'"
            if page:expr+="&&AGUX.state().page==="+js(page)
            if mode:expr+="&&AGUX.state().mode==="+js(mode)
            w(expr,'ATLAS 1.0 '+str(page or '')+' '+str(mode or ''))
        def visible(sel):
            return c.ev("(()=>{const e=document.querySelector("+js(sel)+");return !!e&&e.getClientRects().length>0&&getComputedStyle(e).display!=='none'})()")
        def go_viewport(wd,h):
            c.call('Emulation.setDeviceMetricsOverride',{'width':wd,'height':h,'deviceScaleFactor':1,'mobile':False})
            w('innerWidth==='+str(wd),'VIEWPORT '+str(wd))
            dims=c.ev("(()=>{const d=document.querySelector('dialog.atlas1'),b=d.querySelector('.a1-body');return {window:innerWidth,scroll:d.scrollWidth,width:b.getBoundingClientRect().width,client:d.clientWidth}})()")
            need(dims['scroll']<=dims['window']+2 and dims['width']>0,'Workspace horizontal overflow '+str(dims))
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'})
        ready('home')
        need(visible('.a1-homehero') and visible('.a1-side'),'New shell missing')
        go_viewport(1440,1000)
        for k in ('person','organization'):
            click('.a1-directory-card[data-kind="'+k+'"]');ready('directory')
            data=q.get({'mode':'search','q':'','kind':k,'offset':0})
            ids=c.ev("[...document.querySelectorAll('.a1-body .a1-row')].map(e=>e.dataset.entityId)")
            need(ids==[r['id'] for r in data['rows']],'Directory ID mismatch '+k)
            print('EXACT DIRECTORY',k,'PASS',len(ids))
            click('[data-a1-route=home]');ready('home')
        nid=q.NIBID
        # Search from the actual home form.
        c.ev("(()=>{const f=document.querySelector('.a1-homehero form');f.querySelector('input').value='NIBID';f.requestSubmit();return true})()")
        ready('directory')
        click('.a1-body .a1-row[data-entity-id="'+nid+'"]')
        ready('entity','profile')
        p=q.get({'mode':'ux02_context','id':nid,'year':'','category':'','offset':0})
        ids=c.ev("[...document.querySelectorAll('.a1-profile .a1-record')].map(e=>e.dataset.claimId)")
        need(ids==[r['id'] for r in p['rows']],'Profile claim IDs differ from API')
        need(c.ev("document.querySelector('.a1-profile').dataset.preset")=='bank','Bank preset missing')
        need(c.ev("document.querySelectorAll('.a1-metric').length")<=4,'Excess metric readouts')
        print('REAL BANK PROFILE AND CLAIM IDS: PASS')
        click('.a1-profile .a1-record');ready('entity','profile')
        selected=c.ev('AGUX.state()')
        need(selected['selected']==ids[0],'Wrong exact claim')
        need(visible('.a1-rail') and c.ev("document.querySelector('.ux01-inspector').textContent.includes("+js(ids[0])+")"),'Evidence mismatch')
        click('.a1-close-evidence')
        need(not visible('.a1-rail') and c.ev('AGUX.state()')==selected,'Inspector close changed context')
        click('.a1-evidence-button')
        need(visible('.a1-rail'),'Inspector reopen failed')
        click('.ux05-pin-claim')
        w("(async()=>{const d=await AGUX.folderSnapshot('historical');return d.pins.some(x=>x.active&&x.item.record?.id==="+js(ids[0])+")})()",'TRANSACTIONAL CLAIM PIN')
        click('.a1-close-evidence')
        for mode in ('canvas','desk','profile'):
            click('.ux01-modes [data-mode='+mode+']');ready('entity',mode)
            need(c.ev('AGUX.state()')==dict(selected,mode=mode),'Mode changed canonical context')
        print('SHARED HISTORICAL CONTEXT: PASS')
        click('.ux01-modes [data-mode=canvas]');ready('entity','canvas')
        for level in range(6):
            click('.ux03-nav [data-level="'+str(level)+'"]');ready('entity','canvas')
            need(c.ev('AGUX.state().level')==level and visible('.ux03-canvas'),'Canvas level unavailable')
        print('SIX ORIGINAL CANVAS LEVELS: PASS')
        click('.ux01-modes [data-mode=desk]');ready('entity','desk')
        click('.ui87-task[data-section=compare]')
        need(visible('.ux04-comparison'),'Comparison pane not visible')
        click('.ui87-task[data-section=lab]')
        need(visible('.h67-panel'),'Laboratory catalog missing')
        need(c.ev("document.querySelectorAll('.h67-navigation-button').length")==7,'Lab catalog incomplete')
        for nm in ['h60','h61','h62','h63','h64','h65','h66']:
            need(c.ev("!!document.querySelector('."+nm+"-panel')"),'Missing lab '+nm)
        print('SEVEN LABS AND COMPARISON: ACCESSIBLE')
        click('[data-a1-route=folder]');ready('folder')
        need(c.ev("Number(document.querySelector('.ux05-folder').dataset.active)>=1"),'Folder pin not present')
        click('[data-a1-route=library]');ready('library')
        lib=q.api('library',{'q':'','offset':0})
        need(c.ev("document.querySelectorAll('.a1-library-row').length")==len(lib['rows']),'Library row mismatch')
        print('REAL LIBRARY: PASS')
        click('[data-a1-route=home]');ready('home')
        for wd in (1280,768,390,360):go_viewport(wd,844)
        click('.a1-directory-card[data-kind=person]');ready('directory')
        go_viewport(390,844)
        click('.a1-body .a1-row');ready('entity','profile')
        go_viewport(390,844)
        c.call('Emulation.clearDeviceMetricsOverride')
        # Compatibility route preserves access to prior certified application.
        c.call('Page.navigate',{'url':q.BASE+'?atlasui=090'})
        w("!!document.querySelector('.ux06-home')&&!document.querySelector('dialog.atlas1')",'UI-090 COMPATIBILITY ROUTE')
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'})
        ready('home')
        print('ATLAS 1.0 TARGETED BROWSER QA: PASS')
    q.qa_namespace={'run_browser':run}
    q.browser_qa()
def main():
    start=time.perf_counter();base,q05,inner,q43,q=load()
    verified=ROOT/'qa/atlas100_manifest.json';permanent=ROOT/'qa/atlas100_standalone.py'
    if '--verify-only' in sys.argv:
        current=readjson(verified)
        for name,digest in current['source_hashes'].items():need(sha((ROOT/name).read_bytes())==digest,name)
        q05.protected(q43,base);browser(q);q05.protected(q43,base)
        print('ATLAS 1.0 TARGETED REVERIFY: PASS');return
    need(not permanent.exists() and not verified.exists(),'Atlas 1.0 already installed; use --verify-only')
    originals={name:(ROOT/name).read_bytes() for name in EXPECTED}
    for name,digest in EXPECTED.items():need(sha(originals[name])==digest,'Source baseline mismatch '+name)
    q05.protected(q43,base)
    print('CERTIFIED UI-090 BASELINE: PASS')
    with socket.socket() as sock:
        sock.settimeout(1);running=sock.connect_ex(('127.0.0.1',8765))==0
    if not running:
        q.wait_port_free();p=q.start_server(sys.executable);q.ready(p)
    server=q.server_identity()
    routes={'web/app.js':'/app.js','web/index.html':'/','web/style.css':'/style.css'}
    for name,route in routes.items():need(q.fetch(route)==originals[name],'Live source differs '+name)
    all_tests=q05.regression_tests(inner[2],inner[5],inner[6])
    keys=('stats','ux02_0','ux03a_0','ux03b_0','ux04_0')
    tests={k:all_tests[k] for k in keys}
    before={k:q.get(v) for k,v in tests.items()}
    new={'web/app.js':patch(originals['web/app.js'].decode('utf-8'),JS).encode('utf-8'),
         'web/style.css':originals['web/style.css']+b'\n'+CSS.encode('utf-8')}
    for name,digest in CANDIDATE.items():need(sha(new[name])==digest,'Candidate digest mismatch '+name)
    with tempfile.TemporaryDirectory(prefix='atlas100_check_') as td:
        tmp=Path(td)/'app.js';tmp.write_bytes(new['web/app.js'])
        node=shutil.which('node');need(node,'Node.js not found')
        subprocess.run([node,'--check',str(tmp)],check=True)
    print('COMPLETE JAVASCRIPT SYNTAX: PASS')
    backup=ROOT/'graph-v2-backups'/('atlas100-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(parents=True,exist_ok=False)
    for name,blob in originals.items():
        dest=backup/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(blob)
        need(sha(dest.read_bytes())==EXPECTED[name],'Backup digest mismatch')
    print('VERIFIED BACKUP:',backup)
    written=[];created=[]
    try:
        for name,blob in originals.items():need((ROOT/name).read_bytes()==blob,'Concurrent source change '+name)
        need(q.server_identity()==server,'Server changed')
        for name,blob in new.items():
            q.atomic_write(ROOT/name,blob);written.append(name)
            need((ROOT/name).read_bytes()==blob,'Write mismatch '+name)
            print('WRITE PASS:',name,len(blob),sha(blob))
        for name,route in routes.items():need(q.fetch(route)==new.get(name,originals[name]),'Live update failure '+name)
        for k,v in tests.items():need(q.get(v)==before[k],'Engine regression '+k);print('ENGINE REGRESSION PASS:',k)
        browser(q)
        for k,v in tests.items():need(q.get(v)==before[k],'Engine regression '+k)
        q05.protected(q43,base);need(q.server_identity()==server,'Server changed')
        for name,blob in originals.items():need((ROOT/name).read_bytes()==new.get(name,blob),'Concurrent source change '+name)
        report={'version':'ATLAS-1.0-UI','previous_version':'UI-090','source_hashes':{name:sha((ROOT/name).read_bytes()) for name in originals},
            'database_hashes':base['database_hashes'],'design_contract_sha256':base['design_contract_sha256'],'qa_profile':'targeted','regression_modules':list(keys),
            'production_browser_qa':True,'historical_data_expansion':False,'human_usability_review':False,'full_feature_parity_visual_review':False,'full_cumulative_qa':False}
        q.atomic_write(permanent,Path(__file__).read_bytes());created.append(permanent)
        q.atomic_write(verified,json.dumps(report,indent=2).encode());created.append(verified)
    except BaseException:
        for path in created:path.unlink(missing_ok=True)
        for name in reversed(written):
            if (ROOT/name).read_bytes()==new[name]:q.atomic_write(ROOT/name,originals[name])
            else:print('CONCURRENT CHANGE; MANUAL RECOVERY:',backup/name)
        restored=all((ROOT/name).read_bytes()==blob for name,blob in originals.items())
        print('UI-090 RESTORED:', 'PASS' if restored else 'CHECK BACKUP')
        raise
    print('ATLAS 1.0 UI: CERTIFIED TARGETED')
    print('PROTECTED DATABASE WRITES: 0')
    print('BACKEND CHANGES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('HUMAN USABILITY REVIEW: PENDING')
    print('TOTAL INSTALLATION SECONDS:',round(time.perf_counter()-start,2))
if __name__=='__main__':main()
