QA100="4a8a96278d800152089e05d3de283d9877f534d5c47d2c005d9d33cbee0f49bf"
EXPECTED={'web/app.js': 'cc694705ec04e1937a550c51bd3b9e8b48b165490d22c0c8102b09f451f1a008', 'web/style.css': '09b5fc15329e91e73c1b3bbb3a536724932488af281f6d204247a7e5abf82826', 'web/index.html': '0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8', 'atlas.py': '5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62', 'atlas_knowledge.py': '66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7'}
CANDIDATE={'web/app.js': 'd267094588b9ac2cfb2642861a8142fbba75527b747727091685e3c4e79289d1', 'web/style.css': 'd175ada1441cff8202bbc8195f10d88d3941e9ec1ca1b82cef2ad66372fd33b4'}
JS="/* ATLAS 1.1 — research surfaces, backed by the canonical historical context. */\nfunction a2Canvas(d,s,box){\n    const c=d.canvas,grid=E('div',null,'a2-canvas-grid'),index=E('aside',null,'a2-relation-index');\n    box.before(grid);grid.append(box,index);\n    const total=E('div',null,'a2-canvas-summary');\n    for(const [n,t] of [[c.peer_total,'Γείτονες'],[c.claim_total,'Ισχυρισμοί'],[c.omitted_peers,'Εκτός ορίου']]){\n        const v=E('div');v.append(E('strong',n),E('small',t));total.append(v)\n    }\n    box.prepend(total);\n    const caption=E('div',null,'a2-index-title');\n    caption.append(E('h3','Ευρετήριο σχέσεων'),E('small','Αναζήτηση στις διαθέσιμες ομάδες του καμβά'));\n    const search=E('input');search.type='search';search.placeholder='Όνομα ή καταγραφή';search.setAttribute('aria-label','Αναζήτηση σχέσεων');\n    const categories=[...new Set(c.groups.flatMap(g=>g.claims.map(r=>r.category)))];\n    const filter=options([['','Όλες οι θεματικές'],...categories.map(k=>[k,cats[k]||k])],'Θεματική σχέσεων');\n    const count=E('p',null,'a2-match-count');count.setAttribute('role','status');\n    const list=E('div',null,'a2-relation-list'),pages=E('div',null,'a2-index-pages');\n    const prior=B('←',()=>{page--;draw()}),next=B('→',()=>{page++;draw()}),where=E('span');\n    prior.setAttribute('aria-label','Προηγούμενες σχέσεις');next.setAttribute('aria-label','Επόμενες σχέσεις');\n    pages.append(prior,where,next);\n    const norm=v=>String(v??'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLocaleLowerCase('el');\n    let page=0;\n    const initial=c.groups.findIndex(g=>g.claims.some(r=>r.id===s.selected));\n    if(initial>=0)page=Math.floor(initial/8);\n    function draw(){\n        const q=norm(search.value.trim()),category=filter.value;\n        const found=c.groups.map(g=>({g,rs:g.claims.filter(r=>(!category||r.category===category)&&(!q||norm([g.node.label,r.predicate,r.date,r.id,cats[r.category],r.decision].join(' ')).includes(q)))})).filter(x=>x.rs.length);\n        const max=Math.max(0,Math.ceil(found.length/8)-1);page=Math.max(0,Math.min(max,page));\n        count.textContent=found.length+' ομάδες · '+found.reduce((n,x)=>n+x.rs.length,0)+' καταγραφές';\n        count.dataset.matches=String(found.length);\n        list.replaceChildren();\n        for(const {g,rs} of found.slice(page*8,(page+1)*8)){\n            const el=E('details',null,'a2-relation');el.dataset.peerId=g.node.id;\n            const selected=rs.some(r=>r.id===s.selected);el.open=selected||Boolean(q)||Boolean(category);\n            const summary=E('summary');summary.append(E('strong',g.node.label),E('small',rs.length+' καταγραφές'));el.append(summary);\n            el.append(B('Άνοιγμα προφίλ',()=>a1OpenEntity(g.node),'a1-link'));\n            for(const r of rs){\n                const b=B('',()=>{S.scope({offset:r.offset});S.claim(r.id);a1SetRail(true);return render()},'a2-relation-claim');\n                b.dataset.claimId=r.id;b.setAttribute('aria-pressed',String(r.id===s.selected));\n                b.append(E('strong',r.predicate),E('small',[r.date||'Χωρίς ημερομηνία',cats[r.category]||r.category,r.decision].filter(Boolean).join(' · ')));\n                el.append(b)\n            }\n            list.append(el)\n        }\n        if(!found.length)list.append(E('p','Δεν υπάρχουν σχέσεις με αυτά τα κριτήρια.','a1-empty'));\n        prior.disabled=page===0;next.disabled=page===max;where.textContent=(page+1)+' / '+(max+1)\n    }\n    search.addEventListener('input',()=>{page=0;draw()});filter.addEventListener('change',()=>{page=0;draw()});index.append(caption,search,filter,count,list,pages);draw();\n    // Native graph/matrix/timeline remain unchanged and use the exact same claim selectors.\n    const native=box.querySelector('.ux03-claims');\n    if(native){const details=E('details',null,'a2-native-list');details.append(E('summary','Καταγραφές της τρέχουσας σελίδας'));native.before(details);details.append(native)}\n}\nfunction a2Desk(box,d,s){\n    box.classList.add('a2-desk');\n    const nav=box.querySelector('.ui87-desk-nav');if(!nav)return;\n    const descriptions={records:'Κατανομές, χρόνος και καταγραφές',economy:'Μετοχική σύνθεση και κεφάλαιο',compare:'Δύο οντότητες, κοινό πλαίσιο',discovery:'Αναζήτηση και υποθέσεις',research:'Σύνθεση, σχέδια και τεκμηρίωση',lab:'Ελεγχόμενα συνθετικά πειράματα',all:'Πλήρης κατάλογος'};\n    const title=nav.querySelector('h2');if(title)title.textContent='Ερευνητικές εργασίες';\n    for(const b of nav.querySelectorAll('.ui87-task')){\n        const label=b.textContent;b.replaceChildren(E('strong',label),E('small',descriptions[b.dataset.section]||''));\n    }\n    const catalog=box.querySelector('.h67-panel');\n    if(catalog){\n        const nav=catalog.querySelector('.h67-navigation');\n        if(nav){\n            const descriptions=['Δομή και σχέσεις δικτύου','HHI και άγνωστο κεφάλαιο','Ταμειακές ροές και παραδοχές','Εισροές–εκροές, ζήτηση','Πραγματικές και ονομαστικές τιμές','Μεταβάσεις και κοινωνικές τάξεις','Συγκριτικός σχεδιασμός και ευαισθησία'];\n            [...nav.querySelectorAll('.h67-navigation-button')].forEach((b,i)=>{\n                const label=b.textContent;b.replaceChildren(E('strong',label),E('small',descriptions[i]||''),E('span','Άνοιγμα εργαστηρίου →','a2-lab-link'))\n            })\n        }\n    }\n}\nfunction a2Folder(box){\n    const items=[...box.querySelectorAll('.ux05-item')];\n    const header=E('div',null,'a2-folder-head'),heading=E('div');\n    heading.append(E('h1','Ερευνητικός φάκελος'),E('p','Αποθηκευμένες αναφορές και σημειώσεις'));\n    const exportButton=box.querySelector('.ux05-export');header.append(heading,exportButton);box.querySelector('h2')?.remove();box.prepend(header);\n    const filter=E('div',null,'a2-folder-filter'),search=E('input');search.type='search';search.placeholder='Αναζήτηση στον φάκελο';search.setAttribute('aria-label','Αναζήτηση στον φάκελο');\n    const kinds=options([['','Όλοι οι τύποι'],['claim','Ιστορικοί ισχυρισμοί'],['raw','Πρωτογενή τεκμήρια']],'Τύπος αναφοράς');\n    // Native kind values are authoritative, including any new types.\n    kinds.replaceChildren(new Option('Όλοι οι τύποι',''));\n    for(const k of new Set(items.map(x=>x.dataset.kind)))kinds.append(new Option(k==='claim'?'Ιστορικοί ισχυρισμοί':k==='raw'?'Πρωτογενή τεκμήρια':k,k));\n    const states=options([['all','Όλες'],['true','Ενεργές'],['false','Αρχειοθετημένες']],'Κατάσταση αναφοράς');\n    const result=E('p',null,'a2-folder-count');result.setAttribute('role','status');\n    filter.append(search,kinds,states,result);header.after(filter);\n    function draw(){\n        const q=search.value.trim().toLocaleLowerCase('el');let n=0,archived=0;\n        for(const item of items){\n            const show=(!q||item.textContent.toLocaleLowerCase('el').includes(q))&&(!kinds.value||item.dataset.kind===kinds.value)&&(states.value==='all'||item.dataset.active===states.value);\n            item.hidden=!show;if(show){n++;if(item.dataset.active==='false')archived++}\n        }\n        const archive=box.querySelector('.ux05-archived');archive.hidden=states.value==='true'||(states.value==='all'&&!archived&&Boolean(q||kinds.value));\n        if(archived&&(states.value==='false'||q||kinds.value))archive.open=true;\n        result.textContent=n+' από '+items.length+' αναφορές';result.dataset.matches=String(n)\n    }\n    search.addEventListener('input',draw);kinds.addEventListener('change',draw);states.addEventListener('change',draw);draw();\n}\nasync function a2RenderLibrary(s,token){\n    const d=await api('library?'+new URLSearchParams({q:s.q,offset:s.offset}));\n    if(token!==ticket||!dialog.open)return;\n    const heading=a1Heading('Βιβλιοθήκη',d.total+' αποθηκευμένα πρωτότυπα αρχεία');\n    const tools=E('div',null,'a2-library-tools');tools.append(a1Search('Τίτλος, URL ή SHA-256',s.q,q=>move({q,offset:0})));\n    const grid=E('div',null,'a2-library-grid'),list=E('div',null,'a1-list a2-library-list'),detail=E('aside',null,'a2-library-detail');\n    detail.append(E('h3','Ταυτότητα πηγής'),E('p','Επίλεξε αρχείο για τα μεταδεδομένα του.'));\n    let serial=0;\n    async function select(r,row){\n        const generation=++serial;\n        for(const item of list.children)item.dataset.selected=String(item===row);\n        detail.dataset.sha=r.sha256;detail.dataset.ready='false';\n        detail.replaceChildren(E('h3',r.title||'Πρωτότυπο αρχείο'),E('p','Ανάκτηση μεταδεδομένων…'));\n        try{\n            const data=await api('object?sha='+encodeURIComponent(r.sha256));\n            if(generation!==serial||token!==ticket||!detail.isConnected)return;\n            if(data.object?.sha256!==r.sha256)throw Error('Ασυμφωνία SHA-256');\n            const fields=E('dl',null,'a2-source-meta');\n            for(const [label,value] of [['SHA-256',r.sha256],['Μέγεθος',String(data.object.bytes)+' bytes'],['Καταχώριση',data.object.created],['Git blob',data.object.git_blob]]){\n                if(value!==undefined&&value!==null&&value!=='')fields.append(E('dt',label),E('dd',value))\n            }\n            const copy=B('Αντιγραφή SHA-256',async()=>{await navigator.clipboard.writeText(r.sha256);copy.textContent='Αντιγράφηκε'},'a2-copy-sha');\n            const urls=E('section',null,'a2-source-urls');urls.append(E('h4','Προέλευση · '+data.urls.length));\n            for(const v of data.urls){const link=urlLink(v.url);if(link.tagName==='A')link.textContent=v.url;urls.append(link,E('small',v.retrieved||''))}\n            if(!data.urls.length)urls.append(E('p','Δεν υπάρχει καταγεγραμμένο URL.'));\n            const collections=E('section',null,'a2-source-collections');collections.append(E('h4','Συλλογές · '+data.collections.length));\n            for(const v of data.collections){const item=E('div');item.append(E('strong',v.label||v.id));if(v.rights)item.append(E('p',v.rights));collections.append(item)}\n            if(!data.collections.length)collections.append(E('p','Δεν υπάρχει συνδεδεμένη συλλογή.'));\n            const raw=E('details');raw.append(E('summary','Ακριβή μεταδεδομένα API'),E('pre',JSON.stringify(data,null,2),'a2-source-json'));\n            detail.replaceChildren(E('h3',r.title||'Πρωτότυπο αρχείο'),fields,copy,urls,collections,raw);\n            detail.dataset.ready='true';\n        }catch(e){\n            if(generation!==serial||token!==ticket||!detail.isConnected)return;\n            detail.replaceChildren(E('h3','Αδυναμία ανάκτησης πηγής'),E('p',String(e.message||e)),B('Επανάληψη',()=>select(r,row)));\n            detail.dataset.ready='error'\n        }\n        if(innerWidth<=900&&generation===serial&&detail.isConnected)detail.scrollIntoView({block:'start'})\n    }\n    for(const r of d.rows){\n        const row=E('article',null,'a1-library-row');row.dataset.sha=r.sha256;row.dataset.selected='false';\n        let host='Χωρίς URL';try{host=new URL(r.url).hostname||host}catch{}\n        const title=B('',()=>select(r,row),'a2-library-select');\n        title.append(E('strong',r.title||host),E('small',r.url||r.sha256),E('span','Προβολή μεταδεδομένων →','a2-lab-link'));\n        const labels=E('div',null,'a2-library-tags');labels.append(E('span',String(r.bytes)+' bytes'),E('span',String(r.urls??0)+' URL'),E('span',r.created||''));\n        row.append(title,labels);list.append(row);\n    }\n    if(!d.rows.length)list.append(E('p','Δεν βρέθηκαν διαθέσιμα αρχεία.','a1-empty'));\n    grid.append(list,detail);body.append(heading,tools,grid);a1Pager(d,s,60);dialog.dataset.ready='true';\n}\nfunction a2Evidence(s){\n    const heading=a1Rail?.querySelector('.a1-rail-title');if(!heading)return;\n    let context=a1Rail.querySelector('.a2-evidence-context');\n    if(!context){\n        context=E('div',null,'a2-evidence-context');\n        heading.after(context)\n    }\n    context.replaceChildren();\n    if(s.selected||s.raw){\n        context.append(E('small',s.raw?'Πρωτογενής αναφορά':'Ιστορικός ισχυρισμός'));\n        const id=s.selected||s.raw?.sha256;\n        if(id){const copy=B('Αντιγραφή αναγνωριστικού',async()=>{await navigator.clipboard.writeText(id);copy.textContent='Αντιγράφηκε'},'a2-copy-evidence');context.append(copy)}\n    }\n}\n"
CSS='/* ATLAS 1.1 — research surfaces */\n.atlas1 .a2-canvas-grid,.atlas1 .a2-library-grid{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(255px,1fr);align-items:start;gap:16px;margin-top:18px}\n.atlas1 .a2-canvas-grid>.ux03-canvas{margin:0;min-width:0;background:var(--a-paper);border:1px solid var(--a-line);border-radius:8px;padding:14px;overflow:hidden}\n.atlas1 .a2-canvas-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-bottom:1px solid var(--a-line);margin-bottom:14px;padding-bottom:12px}\n.atlas1 .a2-canvas-summary>div{padding:5px 10px;border-right:1px solid var(--a-line)}\n.atlas1 .a2-canvas-summary>div:last-child{border:0}\n.atlas1 .a2-canvas-summary strong{display:block;font:28px/1.1 Georgia,serif;color:var(--a-accent)}\n.atlas1 .a2-canvas-summary small{display:block;margin-top:4px}\n.atlas1 .ux03-nav{padding-bottom:10px;border-bottom:1px solid var(--a-line)}\n.atlas1 .ux03-nav button{flex:1 1 95px;font-size:12px}\n.atlas1 .ux03-nav button[aria-pressed=true],.atlas1 .ui87-primary button[aria-pressed=true],.atlas1 .ui87-secondary button[aria-pressed=true]{background:var(--a-accent)!important;color:white!important;border-color:var(--a-accent)!important}\n.atlas1 .a2-canvas-grid .ux03-scroll{border:1px solid var(--a-line);border-radius:6px;background:#fafbf7;margin:12px 0}\n.atlas1 .a2-canvas-grid .ux03-svg{min-width:0;max-width:100%;height:auto;width:100%}\n.atlas1 .a2-native-list{margin-top:12px;padding:8px;border-top:1px solid var(--a-line)}\n.atlas1 .a2-relation-index,.atlas1 .a2-library-detail{background:var(--a-paper);border:1px solid var(--a-line);border-radius:8px;padding:16px;position:sticky;top:82px;max-height:calc(100dvh - 100px);overflow:auto}\n.atlas1 .a2-index-title{margin-bottom:12px}\n.atlas1 .a2-relation-index>input,.atlas1 .a2-relation-index>select{display:block;width:100%;margin-bottom:7px}\n.atlas1 .a2-match-count,.atlas1 .a2-folder-count{font-size:12px;color:var(--a-muted)}\n.atlas1 .a2-relation{border:0;border-bottom:1px solid var(--a-line);border-radius:0;margin:0;padding:10px 0;background:transparent}\n.atlas1 .a2-relation>summary{cursor:pointer;line-height:1.35;overflow-wrap:anywhere}\n.atlas1 .a2-relation summary strong,.atlas1 .a2-relation summary small{display:block;margin:4px 0}\n.atlas1 .a2-relation-claim{width:100%;text-align:left;background:#f6f7f1;border:1px solid var(--a-line);margin:3px 0;padding:8px}\n.atlas1 .a2-relation-claim strong,.atlas1 .a2-relation-claim small{display:block;overflow-wrap:anywhere}\n.atlas1 .a2-relation-claim[aria-pressed=true]{border-color:var(--a-accent);background:#dce9df;color:var(--a-accent)}\n.atlas1 .a2-index-pages{display:flex;align-items:center;justify-content:space-between;margin-top:12px}\n.atlas1 .a2-desk .ui87-desk-nav{background:transparent;border:0;padding:0;margin:0 0 22px}\n.atlas1 .a2-desk>.ui87-desk-nav>.ui87-primary{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(150px,100%),1fr));gap:8px}\n.atlas1 .a2-desk .ui87-task{display:flex;flex-direction:column;justify-content:space-between;align-items:flex-start;gap:8px;min-height:84px;text-align:left;padding:12px;line-height:1.3}\n.atlas1 .a2-desk .ui87-task strong{font-size:15px}\n.atlas1 .a2-desk .ui87-task small{font-size:11px;color:inherit;font-weight:400}\n.atlas1 .a2-desk .ui87-secondary{border-top:1px solid var(--a-line);padding:10px 0;margin-top:10px}\n.atlas1 .a2-desk .h67-panel{padding:18px;background:var(--a-paper);border:1px solid var(--a-line);border-radius:8px}\n.atlas1 .a2-desk .h67-navigation{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(210px,100%),1fr));gap:10px}\n.atlas1 .a2-desk .h67-navigation-button{display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;gap:8px;text-align:left;min-height:110px;padding:16px;background:#f7f8f2;border-color:var(--a-line)}\n.atlas1 .a2-desk .h67-navigation-button strong{font:19px/1.2 Georgia,serif}\n.atlas1 .a2-lab-link{color:var(--a-accent);font-size:12px;font-weight:600;display:block;margin-top:4px}\n.atlas1 .a2-desk [data-ui87-visible="1"]{max-width:100%;min-width:0}\n.atlas1 .a2-desk table{max-width:100%}\n.atlas1 .a2-folder-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}\n.atlas1 .a2-folder-head h1{margin-top:0}\n.atlas1 .a2-folder-filter{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(0,1fr) minmax(0,1fr);gap:8px;margin:12px 0;padding:14px;background:var(--a-paper);border:1px solid var(--a-line);border-radius:6px}\n.atlas1 .a2-folder-count{grid-column:1/-1;margin:0}\n.atlas1 .ux05-folder{background:transparent;border:0;padding:0}\n.atlas1 .ux05-item{border:1px solid var(--a-line);background:var(--a-paper);border-radius:6px;padding:14px;margin:10px 0;overflow-wrap:anywhere}\n.atlas1 .ux05-item>summary{font:18px/1.3 Georgia,serif;cursor:pointer}\n.atlas1 .ux05-notes textarea{width:100%;resize:vertical;min-height:85px;background:#fafbf7;border:1px solid var(--a-line);padding:12px}\n.atlas1 .ux05-notes{border:0;border-top:1px solid var(--a-line);background:transparent;margin-top:16px;padding:10px 0}\n.atlas1 .a2-library-tools form{max-width:none}\n.atlas1 .a2-library-list{overflow:hidden}\n.atlas1 .a2-library-list .a1-library-row{padding:14px}\n.atlas1 .a2-library-list .a1-library-row[data-selected=true]{box-shadow:inset 4px 0 var(--a-accent);background:#e8eee7}\n.atlas1 .a2-library-select{display:block;width:100%;text-align:left;border:0;background:transparent;padding:0}\n.atlas1 .a2-library-select strong,.atlas1 .a2-library-select small{display:block;overflow-wrap:anywhere}\n.atlas1 .a2-library-select strong{font:19px/1.3 Georgia,serif;margin-bottom:6px}\n.atlas1 .a2-library-tags{display:flex;flex-wrap:wrap;gap:8px;font-size:11px;color:var(--a-muted);margin-top:9px}\n.atlas1 .a2-source-meta{margin:0}\n.atlas1 .a2-source-meta dt{font-size:11px;font-weight:700;color:var(--a-muted);margin-top:10px}\n.atlas1 .a2-source-meta dd{margin:3px 0;overflow-wrap:anywhere;font-size:13px}\n.atlas1 .a2-source-urls,.atlas1 .a2-source-collections{border-top:1px solid var(--a-line);margin:14px 0;padding:10px 0;overflow-wrap:anywhere}\n.atlas1 .a2-source-urls a,.atlas1 .a2-source-urls small{display:block;overflow-wrap:anywhere;margin-bottom:5px}\n.atlas1 .a2-copy-sha{margin-top:12px}\n.atlas1 .a2-source-json{white-space:pre-wrap;overflow-wrap:anywhere;font-size:11px}\n.atlas1 .a2-evidence-context{padding:8px 0;border-bottom:1px solid var(--a-line)}\n.atlas1 .a2-evidence-context:empty{display:none}\n.atlas1 .a2-evidence-context button{display:block;width:100%;margin-top:8px;font-size:12px}\n@media(max-width:1300px){.atlas1[data-a1-evidence=open] .a2-canvas-grid{grid-template-columns:minmax(0,1fr)}.atlas1[data-a1-evidence=open] .a2-relation-index{position:static;max-height:none}}\n@media(max-width:1050px){.atlas1 .a2-canvas-grid,.atlas1 .a2-library-grid{grid-template-columns:minmax(0,1fr)}.atlas1 .a2-relation-index,.atlas1 .a2-library-detail{position:static;max-height:none}.atlas1 .a2-library-detail{scroll-margin-top:120px}}\n@media(max-width:540px){.atlas1 .a2-folder-filter{grid-template-columns:minmax(0,1fr)}.atlas1 .a2-canvas-summary strong{font-size:22px}.atlas1 .a2-canvas-summary>div{padding:3px 6px}.atlas1 .a2-desk>.ui87-desk-nav>.ui87-primary{grid-template-columns:repeat(2,minmax(0,1fr))}}\n.atlas1 .a2-canvas-grid .ux03-svg{min-width:540px;max-width:none}\n'
def patch101(s,block):
    def one(a,b):
        nonlocal s
        need(s.count(a)==1,'Patch anchor mismatch: '+a[:110])
        s=s.replace(a,b,1)
    one('function a1Canvas(d,s){',block+'\nfunction a1Canvas(d,s){')
    one("    if(a1Enabled()){ownership.classList.add('a1-ownership');ui87Arrange(box,d,s);}","    if(a1Enabled()){ownership.classList.add('a1-ownership');ui87Arrange(box,d,s);a2Desk(box,d,s);}")
    one("    body.replaceChildren(box);\n\n    inspect(null);","    if(a1Enabled())a2Folder(box);\n    body.replaceChildren(box);\n\n    inspect(null);")
    one("    a1Filter.setAttribute('aria-expanded',String(!filter.hidden));","    a1Filter.setAttribute('aria-expanded',String(!filter.hidden));\n    a2Evidence(s);")
    one("}\nasync function a1RenderLibrary(s,token){","    a2Canvas(d,s,box);\n}\nasync function a1RenderLibrary(s,token){")
    one("if(a1Enabled()&&s.page==='library'){await a1RenderLibrary(s,token);return;}","if(a1Enabled()&&s.page==='library'){await a2RenderLibrary(s,token);return;}")
    return s
def browser(q):
    def run(c):
        def js(s):return json.dumps(s,ensure_ascii=False)
        def w(e,l):q.wait(c,e,l,timeout=35)
        def click(s):q.click(c,s)
        def ready(page,mode=None):
            expr="document.querySelector('dialog.atlas1')?.dataset.ready==='true'&&AGUX.state().page==="+js(page)
            if mode:expr+="&&AGUX.state().mode==="+js(mode)
            w(expr,'WORKSPACE '+page+' '+str(mode or ''))
        def visible(s):
            return c.ev("(()=>{const e=document.querySelector("+js(s)+");return !!e&&e.getClientRects().length>0&&getComputedStyle(e).display!=='none'})()")
        def viewport(width):
            c.call('Emulation.setDeviceMetricsOverride',{'width':width,'height':900,'deviceScaleFactor':1,'mobile':False})
            w('innerWidth==='+str(width),'VIEWPORT '+str(width))
            dims=c.ev("(()=>{const d=document.querySelector('dialog.atlas1');return {window:innerWidth,scroll:d.scrollWidth,body:d.querySelector('.a1-body').getBoundingClientRect().width}})()")
            need(dims['scroll']<=width+2 and dims['body']>0,'Workspace horizontal overflow '+str(dims))
        def input_value(selector,value,event='input'):
            need(c.ev("(()=>{const e=document.querySelector("+js(selector)+");if(!e)return false;e.value="+js(value)+";e.dispatchEvent(new Event("+js(event)+",{bubbles:true}));return true})()"),'Control missing '+selector)
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'})
        ready('home');viewport(1440)
        c.ev("(()=>{const f=document.querySelector('.a1-homehero form');f.querySelector('input').value='NIBID';f.requestSubmit();return true})()")
        ready('directory')
        nid=q.NIBID
        click('.a1-body .a1-row[data-entity-id="'+nid+'"]');ready('entity','profile')
        profile=q.get({'mode':'ux02_context','id':nid,'year':'','category':'','offset':0})
        need(c.ev("[...document.querySelectorAll('.a1-profile .a1-record')].map(e=>e.dataset.claimId)")==[r['id'] for r in profile['rows']],'Profile claim IDs changed')
        click('.ux01-modes [data-mode=canvas]');ready('entity','canvas')
        data=q.get({'mode':'ux03_context','id':nid,'year':'','category':'','offset':0})['canvas']
        need(bool(data['groups']),'Historical bank relation groups missing')
        need(c.ev("Number(document.querySelector('.a2-match-count').dataset.matches)")==len(data['groups']),'Relation group total mismatch')
        need(c.ev("[...document.querySelectorAll('.a2-relation')].map(x=>x.dataset.peerId)")==[g['node']['id'] for g in data['groups'][:8]],'Visible relations differ from API')
        g=data['groups'][0];r=g['claims'][0];cid=r['id']
        input_value('.a2-relation-index input','__atlas_no_match_7fa1__')
        need(c.ev("document.querySelector('.a2-match-count').dataset.matches")== '0','Empty filter mismatch')
        input_value('.a2-relation-index input',cid)
        need(c.ev("document.querySelector('.a2-match-count').dataset.matches")=='1','Exact claim filter mismatch')
        need(c.ev("[...document.querySelectorAll('.a2-relation-claim')].map(x=>x.dataset.claimId)")==[cid],'Exact result identity mismatch')
        click('.a2-relation-claim[data-claim-id="'+cid+'"]')
        ready('entity','canvas')
        state=c.ev('AGUX.state()')
        need(state['selected']==cid and state['offset']==r['offset'],'Relation did not restore exact claim and offset')
        need(visible('.a1-rail') and c.ev("document.querySelector('.ux01-inspector').textContent.includes("+js(cid)+")"),'Evidence mismatch')
        need(visible('.a2-copy-evidence'),'Evidence copy action missing')
        click('.ux05-pin-claim')
        w("(async()=>{const d=await AGUX.folderSnapshot('historical');return d.pins.some(x=>x.active&&x.item.record?.id==="+js(cid)+")})()",'EXACT RELATION PIN')
        click('.a1-close-evidence')
        print('LIVE RELATION INDEX, EXACT CLAIM FILTER AND EVIDENCE: PASS')
        for level in range(6):
            click('.ux03-nav [data-level="'+str(level)+'"]');ready('entity','canvas')
            need(c.ev('AGUX.state().level')==level and c.ev("!!document.querySelector('.a2-relation-index')"),'Canvas level missing')
            need(c.ev('AGUX.state().selected')==cid,'Canvas level changed selection')
        print('SIX LIVE CANVAS LEVELS: PASS')
        viewport(390);viewport(1440)
        click('.ux01-modes [data-mode=desk]');ready('entity','desk')
        current=c.ev('AGUX.state()')
        need(current==dict(state,level=5,mode='desk'),'Desk changed historical context')
        click('.ui87-task[data-section=compare]');need(visible('.ux04-comparison'),'Comparison route broken')
        click('.ui87-task[data-section=economy]');need(visible('.a1-ownership'),'Ownership route broken')
        click('.ui87-task[data-section=lab]');need(visible('.h67-panel'),'Laboratory catalog missing')
        need(c.ev("document.querySelectorAll('.h67-navigation-button').length")==7,'Lab catalog incomplete')
        for i,nm in enumerate(['h60','h61','h62','h63','h64','h65','h66'],1):
            # The actual catalog controls reveal existing native computational panels.
            click('.h67-navigation .h67-navigation-button:nth-child('+str(i)+')')
            need(visible('.'+nm+'-panel'),'Laboratory route unavailable '+nm)
            need(c.ev("document.querySelector('."+nm+"-panel').open"),'Laboratory panel closed '+nm)
            need(c.ev('AGUX.state()')==current,'Laboratory changed canonical context')
            click('.ui87-task[data-section=lab]')
        print('SEVEN LABORATORY ROUTES, OWNERSHIP AND COMPARISON: PASS')
        click('.ui87-task[data-section=records]');viewport(390);viewport(1440)
        click('[data-a1-route=folder]');ready('folder')
        need(c.ev("Number(document.querySelector('.ux05-folder').dataset.active)>=1"),'Active pin missing')
        input_value('.a2-folder-filter input','__atlas_no_match_7fa1__')
        need(c.ev("document.querySelector('.a2-folder-count').dataset.matches")=='0','Folder filter no-match failure')
        input_value('.a2-folder-filter input',cid)
        need(c.ev("Number(document.querySelector('.a2-folder-count').dataset.matches)")>=1,'Exact folder filter failed')
        click('.ux05-item[data-active="true"]>summary')
        input_value('.ux05-item[data-active="true"] .ux05-note-input','ATLAS 1.1 isolated browser QA')
        click('.ux05-item[data-active="true"] .ux05-note-save');ready('folder')
        need(c.ev("document.querySelector('.ux05-item[data-active=true]').textContent.includes('ATLAS 1.1 isolated browser QA')"),'Note not persisted')
        c.ev("document.querySelector('.ux05-item[data-active=true]').open=true")
        click('.ux05-item[data-active="true"] .ux05-remove');ready('folder')
        input_value('.a2-folder-filter select[aria-label="Κατάσταση αναφοράς"]','false','change')
        need(visible('.ux05-archived') and c.ev("Number(document.querySelector('.a2-folder-count').dataset.matches)")>=1,'Archived filter failed')
        c.ev("document.querySelector('.ux05-item[data-active=false]').open=true")
        click('.ux05-item[data-active="false"] .ux05-restore');ready('folder')
        need(c.ev("Number(document.querySelector('.ux05-folder').dataset.active)>=1"),'Restore failed')
        print('FOLDER SEARCH, VERSIONED NOTE, ARCHIVE AND RESTORE: PASS')
        viewport(360);viewport(1440)
        click('[data-a1-route=library]');ready('library')
        lib=q.api('library',{'q':'','offset':0})
        need(c.ev("[...document.querySelectorAll('.a1-library-row')].map(x=>x.dataset.sha)")==[r['sha256'] for r in lib['rows']],'Library object IDs differ from API')
        if lib['rows']:
            sha1=lib['rows'][0]['sha256']
            click('.a1-library-row[data-sha="'+sha1+'"] .a2-library-select')
            w("document.querySelector('.a2-library-detail')?.dataset.ready==='true'",'SOURCE METADATA')
            obj=q.api('object',{'sha':sha1})
            need(c.ev("JSON.parse(document.querySelector('.a2-source-json').textContent)")==obj,'Exact source metadata mismatch')
            need(c.ev("document.querySelector('.a2-library-detail').dataset.sha")==sha1,'Wrong selected object')
            print('EXACT LIBRARY OBJECT AND ACQUISITION METADATA: PASS')
        else:print('LIBRARY EMPTY: exact empty state verified; metadata QA unavailable')
        viewport(390);viewport(768)
        c.call('Emulation.clearDeviceMetricsOverride')
        c.call('Page.navigate',{'url':q.BASE+'?atlasui=090'})
        w("!!document.querySelector('.ux06-home')&&!document.querySelector('dialog.atlas1')",'UI-090 COMPATIBILITY ROUTE')
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'});ready('home')
        print('ATLAS 1.1 TARGETED BROWSER QA: PASS')
    q.qa_namespace={'run_browser':run}
    q.browser_qa()
# ATLAS 1.1 — transactional research surfaces release
from pathlib import Path
import sys,hashlib,json,datetime,importlib.util,subprocess,shutil,socket,time,tempfile,os
ROOT=Path.home()/'Documents'/'Codex'/'Atlas-Workstation'
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def readjson(p):return json.loads(p.read_bytes().decode('utf-8-sig'))
def load():
    permanent=ROOT/'qa/atlas100_standalone.py'
    need(sha(permanent.read_bytes())==QA100,'Unexpected certified 1.0 QA source')
    previous=readjson(ROOT/'qa/atlas100_manifest.json')
    need(previous['version']=='ATLAS-1.0-UI' and previous['source_hashes']==EXPECTED,'Unexpected Atlas 1.0 manifest')
    need(previous['production_browser_qa'] is True,'Atlas 1.0 browser certification missing')
    spec=importlib.util.spec_from_file_location('atlas100_permanent',permanent)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    base,q05,inner,q43,q=old.load()
    need(previous['database_hashes']==base['database_hashes'],'Protected database manifest differs')
    need(previous['design_contract_sha256']==base['design_contract_sha256'],'Design contract changed')
    print('CERTIFIED ATLAS 1.0 BASELINE MANIFEST: PASS')
    return previous,q05,inner,q43,q
def main():
    start=time.perf_counter();previous,q05,inner,q43,q=load()
    verified=ROOT/'qa/atlas101_manifest.json';permanent=ROOT/'qa/atlas101_standalone.py'
    source_hashes=dict(EXPECTED);source_hashes.update(CANDIDATE)
    already=permanent.exists() or verified.exists()
    if already:
        need(permanent.exists() and verified.exists(),'Incomplete previous 1.1 certification')
        manifest=readjson(verified)
        need(manifest['version']=='ATLAS-1.1-UI' and manifest['source_hashes']==source_hashes and manifest['database_hashes']==previous['database_hashes'],'Unexpected 1.1 manifest')
        need(sha(permanent.read_bytes())==sha(Path(__file__).read_bytes()),'Different 1.1 installer version')
    originals={name:(ROOT/name).read_bytes() for name in EXPECTED}
    for name,digest in (source_hashes if already else EXPECTED).items():need(sha(originals[name])==digest,'Source baseline mismatch '+name)
    q05.protected(q43,previous)
    print('PROTECTED DATABASES AND SOURCE HASHES: PASS')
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
    print('QA PROFILE: TARGETED')
    print('SELECTED REGRESSION TESTS:',len(keys))
    print('PREFLIGHT SECONDS:',round(time.perf_counter()-start,2))
    if already:
        browser(q)
        for k,v in tests.items():need(q.get(v)==before[k],'Engine regression '+k)
        q05.protected(q43,previous);need(q.server_identity()==server,'Server changed')
        for name,digest in source_hashes.items():need(sha((ROOT/name).read_bytes())==digest,'Source changed '+name)
        print('ATLAS 1.1 REVERIFY: PASS')
        print('TOTAL QA SECONDS:',round(time.perf_counter()-start,2));return
    new={'web/app.js':patch101(originals['web/app.js'].decode('utf-8'),JS).encode('utf-8'),
         'web/style.css':originals['web/style.css']+b'\n'+CSS.encode('utf-8')}
    for name,digest in CANDIDATE.items():need(sha(new[name])==digest,'Candidate digest mismatch '+name)
    with tempfile.TemporaryDirectory(prefix='atlas101_check_') as td:
        tmp=Path(td)/'app.js';tmp.write_bytes(new['web/app.js'])
        node=shutil.which('node');need(node,'Node.js not found')
        subprocess.run([node,'--check',str(tmp)],check=True)
    print('COMPLETE JAVASCRIPT SYNTAX: PASS')
    backup=ROOT/'graph-v2-backups'/('atlas101-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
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
        q05.protected(q43,previous);need(q.server_identity()==server,'Server changed')
        for name,blob in originals.items():need((ROOT/name).read_bytes()==new.get(name,blob),'Concurrent source change '+name)
        report={'version':'ATLAS-1.1-UI','previous_version':'ATLAS-1.0-UI','source_hashes':source_hashes,
            'database_hashes':previous['database_hashes'],'design_contract_sha256':previous['design_contract_sha256'],'qa_profile':'targeted','regression_modules':list(keys),
            'production_browser_qa':True,'historical_data_expansion':False,'human_usability_review':False,'full_feature_parity_visual_review':False,'full_cumulative_qa':False}
        q.atomic_write(permanent,Path(__file__).read_bytes());created.append(permanent)
        q.atomic_write(verified,json.dumps(report,indent=2).encode());created.append(verified)
    except BaseException:
        for path in created:path.unlink(missing_ok=True)
        for name in reversed(written):
            if (ROOT/name).read_bytes()==new[name]:q.atomic_write(ROOT/name,originals[name])
            else:print('CONCURRENT CHANGE; MANUAL RECOVERY:',backup/name)
        restored=all((ROOT/name).read_bytes()==blob for name,blob in originals.items())
        print('CERTIFIED ATLAS 1.0 RESTORED:', 'PASS' if restored else 'CHECK BACKUP')
        raise
    print('ATLAS 1.1 UI: CERTIFIED TARGETED')
    print('LIVE RELATION INDEX: ENABLED')
    print('RESEARCH TASK ROUTER: ENABLED')
    print('SEVEN LABORATORY ROUTES: PRESERVED')
    print('FOLDER SEARCH AND ARCHIVE: ENABLED')
    print('EXACT LIBRARY METADATA INSPECTOR: ENABLED')
    print('PROTECTED DATABASE WRITES: 0')
    print('BACKEND CHANGES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')
    print('HUMAN USABILITY REVIEW: PENDING')
    print('TOTAL INSTALLATION SECONDS:',round(time.perf_counter()-start,2))
if __name__=='__main__':main()
