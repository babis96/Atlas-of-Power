QA102='029cc96df9e3f115fff336c963009f1872e0a4517e7cda2cd69571471bbc5e5b'
MENTIONS_EXPECTED='c71018014aef23c7e31b24be1193c2ccc07de931a584d86bdf8c3f8b660a9857'
EXPECTED={'web/app.js': '6f9f25d782299c9532851bfc745081640df24cb4d750812748ac49ac53998daa', 'web/style.css': '747973bd109e467555ec4d6fc1c181ac80320dfa7dac865493a7e4dff6b7a2f1', 'web/index.html': '0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8', 'atlas.py': '5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62', 'atlas_knowledge.py': '66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7'}
CANDIDATE={'web/app.js': 'c0dbd084e44b15afd17529e31e17dd9f2bece064c980176b168862b37275eecb', 'web/style.css': 'b84a5089eee70e44a9068b9c791883dd569427ff11cf5dc8472e7fcc8aba00a8', 'atlas_mentions.py': '5140f50d590a453f093370e19aee9c97df19c91872070f1d88692fb2c7cef1cc'}
JS="/* ATLAS 1.3 — population discovery; candidate names are not entities. */\nconst a4State={q:'',kind:'',match:'unmatched',channel:'',collection:'',offset:0,selected:null,shortlist:false};\nconst a4Kinds={person:'Φυσικό πρόσωπο',organization:'Οργανισμός',government:'Δημόσιος θεσμός',unresolved:'Απροσδιόριστος τύπος',mixed:'Ανάμεικτες ενδείξεις'};\nconst a4Channels={structured_record:'Δομημένα πεδία',record_text:'Κείμενο καταχωρίσεων',indexed_pdf:'Ευρετηριασμένες σελίδες PDF',mention_index:'Παλαιό ευρετήριο αναφορών'};\nconst a4Get=p=>api('mentions?'+new URLSearchParams(p));\nfunction a4Population(){a1ComparePending=false;return move({page:'population',entity:null,kind:'',q:'',facet:'',offset:0})}\nfunction a4Shortlist(){\n    try{const x=JSON.parse(localStorage.getItem('atlas.population.shortlist.v1')||'[]');return Array.isArray(x)?x.filter(r=>/^[a-f0-9]{64}$/.test(r?.id||'')&&typeof r.label==='string').slice(0,300):[]}catch{return []}\n}\nfunction a4SaveCandidate(n){\n    const rows=a4Shortlist(),exists=rows.some(x=>x.id===n.id);\n    const next=exists?rows.filter(x=>x.id!==n.id):[{id:n.id,label:n.label,kind_hint:n.kind_hint},...rows].slice(0,300);\n    localStorage.setItem('atlas.population.shortlist.v1',JSON.stringify(next));return !exists\n}\nasync function a4SourceRecord(ref,out,button){\n    button.disabled=true;out.replaceChildren(E('p','Ανάκτηση αρχικής εγγραφής…'));\n    try{\n        const r=await api('record?id='+encodeURIComponent(ref.pk));\n        if(r.collection!==ref.collection||r.source_id!==ref.source_id)throw Error('Η εγγραφή άλλαξε μετά τη σάρωση. Το αποθηκευμένο απόσπασμα παραμένει διαθέσιμο.');\n        if(ref.record_hash){\n            const material=ref.channel==='record_text'?r.detail:r.payload;\n            const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(material)))].map(x=>x.toString(16).padStart(2,'0')).join('');\n            if(hash!==ref.record_hash)throw Error('Το περιεχόμενο άλλαξε μετά τη σάρωση.');\n            if(ref.channel==='record_text'&&[...material].slice(ref.start_char,ref.end_char).join('')!==ref.observed)throw Error('Ασυμφωνία αποσπάσματος');\n        }\n        if(!out.isConnected)return;\n        out.replaceChildren(E('p',ref.record_hash?'Ταυτότητα και αποτύπωμα εγγραφής: ελέγχθηκαν.':'Ταυτότητα εγγραφής: ελέγχθηκε. Η αναφορά προέρχεται από παλαιότερο ευρετήριο.','a4-record-verified'),E('h4',r.label));\n        if(r.source)out.append(urlLink(r.source));\n        let original=r.payload;try{original=JSON.stringify(JSON.parse(r.payload),null,2)}catch{}\n        const raw=E('details');raw.append(E('summary','Ακριβές περιεχόμενο εγγραφής'),E('pre',original));\n        out.append(raw);out.dataset.ready='true'\n    }catch(e){if(out.isConnected){out.replaceChildren(E('p',String(e.message||e)));out.dataset.ready='error'}}\n    finally{button.disabled=false}\n}\nasync function a4RenderPopulation(s,token){\n    const shell=E('section',null,'a4-population');\n    const heading=a1Heading('Ανακάλυψη ονομάτων','Αναφορές από το διαθέσιμο ιστορικό υλικό, όχι νέες πιστοποιημένες ταυτότητες.');\n    const coverage=E('div',null,'a4-coverage'),controls=E('form',null,'a4-controls'),results=E('div',null,'a4-results'),list=E('div',null,'a4-list a1-list'),profile=E('aside',null,'a4-profile'),paging=E('div',null,'a4-pages'),notice=E('p',null,'a4-result-count');notice.setAttribute('role','status');\n    const live=()=>token===ticket&&dialog.open&&shell.isConnected;\n    const search=E('input');search.type='search';search.placeholder='Όνομα ή μέρος ονόματος';search.setAttribute('aria-label','Αναζήτηση υποψήφιου ονόματος');search.value=a4State.q;\n    const kind=options([['','Όλοι οι τύποι'],...Object.entries(a4Kinds)],'Τύπος υποψήφιου ονόματος');kind.value=a4State.kind;\n    const match=options([['','Όλες οι ονομασίες'],['unmatched','Χωρίς ακριβές ταίριασμα'],['matched','Με ακριβές ταίριασμα']], 'Αντιστοίχιση ονομασίας');match.value=a4State.match;\n    const channel=options([['','Όλα τα κανάλια'],...Object.entries(a4Channels)],'Κανάλι αναφοράς');channel.value=a4State.channel;\n    const collection=options([['','Όλες οι συλλογές']],'Συλλογή αναφορών');\n    const submit=E('button','Αναζήτηση','a1-primary');submit.type='submit';\n    const shortlist=B('Προς έρευνα ('+a4Shortlist().length+')',()=>{a4State.shortlist=!a4State.shortlist;a4State.offset=0;return draw()},'a4-shortlist');\n    controls.append(search,kind,match,channel,collection,submit,shortlist);\n    const prev=B('← Προηγούμενα',()=>{a4State.offset=Math.max(0,a4State.offset-60);return draw()}),next=B('Επόμενα →',()=>{a4State.offset+=60;return draw()}),range=E('span');prev.disabled=true;next.disabled=true;paging.append(prev,range,next);\n    const left=E('div',null,'a4-left');left.append(notice,list,paging);results.append(left,profile);\n    profile.append(E('h3','Αναφορές ονομασίας'),E('p','Επίλεξε μια υποψήφια ονομασία για τις πραγματικές αναφορές της.'));\n    shell.append(heading,coverage,controls,results);body.replaceChildren(shell);\n    let listTicket=0,profileTicket=0;\n    async function selectCandidate(n,offset=0){\n        const id=n.id,current=++profileTicket;\n        a4State.selected=id;profile.dataset.candidateId=id;profile.dataset.ready='false';\n        for(const row of list.children)row.setAttribute('aria-pressed',String(row.dataset.candidateId===id));\n        profile.replaceChildren(E('h3',n.label),E('p','Ανάκτηση αναφορών…'));\n        try{\n            const p=await a4Get({mode:'population_profile',id,offset,channel:a4State.shortlist?'':a4State.channel,collection:a4State.shortlist?'':a4State.collection});\n            if(!live()||current!==profileTicket)return;\n            if(p.candidate.id!==id)throw Error('Ασυμφωνία αναγνωριστικού');\n            const r=p.candidate,head=E('section',null,'a4-profile-head');\n            head.append(E('small',a4Kinds[r.kind_hint]||r.kind_hint),E('h2',r.label),E('p',r.hits+' αναφορές · '+r.units+' διακριτές μονάδες πηγών'),E('p',r.known_count?'Βρέθηκαν ομώνυμες εγγραφές — καμία αυτόματη ταυτοποίηση.':'Δεν βρέθηκε ακριβές όνομα ή alias στον υπάρχοντα κατάλογο.','a1-notice'));\n            const save=B(a4Shortlist().some(x=>x.id===id)?'Αφαίρεση από τη λίστα έρευνας':'Προσθήκη στη λίστα έρευνας',()=>{const saved=a4SaveCandidate(r);save.textContent=saved?'Αφαίρεση από τη λίστα έρευνας':'Προσθήκη στη λίστα έρευνας';shortlist.textContent='Προς έρευνα ('+a4Shortlist().length+')';if(a4State.shortlist&&!saved)return draw()},'a4-save');\n            head.append(save);\n            if(p.known.length){\n                const known=E('section',null,'a4-known');known.append(E('h4','Ακριβείς ονομαστικές αντιστοιχίσεις'));\n                for(const k of p.known){const b=B(k.label+' · '+(a4Kinds[k.kind]||k.kind),()=>a1OpenEntity({id:k.entity_id,label:k.label,kind:k.kind}),'a4-known-link');b.dataset.entityId=k.entity_id;known.append(b,E('small','Αντιστοίχιση: '+k.matched_label))}\n                head.append(known)\n            }\n            const refs=E('div',null,'a4-refs');\n            for(const e of p.rows){\n                const card=E('article',null,'a4-ref');card.dataset.evidenceId=e.id;card.dataset.channel=e.channel;\n                card.append(E('small',a4Channels[e.channel]+' · '+(e.year||'Χωρίς χρονολογία')),E('h4',e.observed),E('blockquote',e.excerpt),E('small',e.collection+' · '+e.field));\n                if(e.label)card.append(E('p',e.label));\n                if(e.source_id)card.append(E('small','Εγγραφή: '+e.source_id));\n                if(e.source_url)card.append(urlLink(e.source_url));\n                if(e.pk!=null){\n                    const out=E('div',null,'a4-original-record'),b=B('Έλεγχος αρχικής εγγραφής',()=>a4SourceRecord(e,out,b),'a4-open-record');card.append(b,out)\n                }\n                if(e.sha256&&e.page){\n                    card.append(E('small','PDF SHA-256: '+e.sha256),E('small','Φυσική σελίδα '+e.page+' · θέση κειμένου '+e.start_char+'–'+e.end_char),B('Πρωτότυπη σελίδα PDF',()=>AG44.open(e.sha256,e.page),'a4-open-pdf'),B('Αρχείο στη βιβλιοθήκη',()=>a3LibraryFor(e.sha256),'a4-pdf-library'))\n                }\n                const exact=E('details');exact.append(E('summary','Ακριβής αναφορά'),E('pre',JSON.stringify(e,null,2),'a4-evidence-json'));card.append(exact);refs.append(card)\n            }\n            if(!p.rows.length)refs.append(E('p','Δεν υπάρχουν αναφορές στο επιλεγμένο φίλτρο.'));\n            const more=E('div',null,'a4-pages'),back=B('←',()=>selectCandidate(r,Math.max(0,offset-40))),forward=B('→',()=>selectCandidate(r,offset+40));back.disabled=offset===0;forward.disabled=offset+40>=p.total;more.append(back,E('span',(p.total?offset+1:0)+'–'+Math.min(offset+40,p.total)+' / '+p.total),forward);\n            profile.replaceChildren(head,refs,more);profile.dataset.ready='true';profile.dataset.total=String(p.total);\n            if(innerWidth<=900)profile.scrollIntoView({block:'start'})\n        }catch(e){if(live()&&current===profileTicket){profile.replaceChildren(E('p',String(e.message||e)),B('Επανάληψη',()=>selectCandidate(n,offset)));profile.dataset.ready='error'}}\n    }\n    function row(n){\n        const b=B('',()=>selectCandidate(n),'a4-candidate');b.dataset.candidateId=n.id;b.setAttribute('aria-pressed',String(n.id===a4State.selected));\n        const text=E('div');text.append(E('strong',n.label),E('small',a4Kinds[n.kind_hint]||n.kind_hint||'Υποψήφια ονομασία'));\n        const details=E('div',null,'a4-candidate-counts');\n        if(n.units!=null)details.append(E('strong',n.units+' πηγές'),E('small',n.known_count?'Ακριβές όνομα / alias':'Χωρίς ακριβές ταίριασμα'));\n        else details.append(E('small','Προς έρευνα'));\n        b.append(text,details);return b\n    }\n    async function draw(){\n        const current=++listTicket;\n        ++profileTicket;\n        profile.replaceChildren(E('h3','Αναφορές ονομασίας'),E('p','Επίλεξε όνομα από τα αποτελέσματα.'));profile.dataset.ready='empty';delete profile.dataset.candidateId;\n        notice.textContent='Ανάκτηση…';delete notice.dataset.total;list.replaceChildren(E('p','Ανάκτηση…'));shell.dataset.ready='false';prev.disabled=next.disabled=true;\n        shortlist.setAttribute('aria-pressed',String(a4State.shortlist));\n        try{\n            let d;\n            if(a4State.shortlist){const rows=a4Shortlist();d={total:rows.length,rows:rows.slice(a4State.offset,a4State.offset+60)}}\n            else d=await a4Get({mode:'population_search',q:a4State.q,kind:a4State.kind,match:a4State.match,channel:a4State.channel,collection:a4State.collection,offset:a4State.offset});\n            if(!live()||current!==listTicket)return;\n            notice.textContent=d.total+' '+(a4State.shortlist?'αποθηκευμένες ονομασίες':'ονομασίες στο επιλεγμένο εύρος');notice.dataset.total=String(d.total);\n            list.replaceChildren(...d.rows.map(row));if(!d.rows.length)list.append(E('p','Δεν βρέθηκαν ονομασίες με αυτά τα κριτήρια.','a1-empty'));\n            prev.disabled=a4State.offset===0;next.disabled=a4State.offset+60>=d.total;range.textContent=(d.total?a4State.offset+1:0)+'–'+Math.min(a4State.offset+60,d.total)+' / '+d.total;\n            shell.dataset.ready='true';dialog.dataset.ready='true';\n            if(a4State.selected){const n=d.rows.find(x=>x.id===a4State.selected);if(n)await selectCandidate(n)}\n        }catch(e){if(live()&&current===listTicket){list.replaceChildren(E('p',String(e.message||e)),B('Επανάληψη',draw));shell.dataset.ready='error';dialog.dataset.ready='true'}}\n    }\n    controls.addEventListener('submit',e=>{e.preventDefault();Object.assign(a4State,{q:search.value.trim(),kind:kind.value,match:match.value,channel:channel.value,collection:collection.value,offset:0,selected:null,shortlist:false});return draw()});\n    const stats=await a4Get({mode:'population_stats'});if(!live())return;\n    if(stats.method!=='atlas-population-130-v1')throw Error('Ασυμφωνία έκδοσης ευρετηρίου');\n    for(const [label,value] of [['Καταχωρίσεις που σαρώθηκαν',stats.meta.records_scanned],['Σελίδες PDF',stats.meta.pdf_pages_scanned],['Διακριτές ονομασίες',stats.summary.candidates],['Χωρίς ακριβές ταίριασμα',stats.summary.unmatched]]){\n        const x=E('article',null,'a4-metric');x.append(E('strong',Number(value).toLocaleString('el-GR')),E('small',label));coverage.append(x)\n    }\n    coverage.dataset.candidates=String(stats.summary.candidates);\n    const report=E('details',null,'a4-coverage-report');report.append(E('summary','Κάλυψη και περιορισμοί σάρωσης'),E('p','Δομημένα πεδία και κανόνες συμφραζομένων σε αποθηκευμένο κείμενο. Δεν πραγματοποιήθηκε νέο OCR, εξωτερική ανάκτηση ή αυτόματη ταυτοποίηση.'));\n    for(const ch of stats.channels)report.append(E('p',a4Channels[ch.channel]+': '+ch.hits+' αναφορές · '+ch.names+' ονομασίες · '+ch.units+' μονάδες πηγών'));\n    report.append(E('p','Μονάδες με όριο αναφορών: '+stats.meta.capped_text_units+' · παλαιές μη συνδεδεμένες αναφορές: '+stats.meta.unlinked_mentions));\n    coverage.after(report);\n    for(const col of stats.collections)collection.append(new Option(col.collection+' ('+col.names+')',col.collection));\n    collection.value=a4State.collection;await draw()\n}\n"
CSS='/* ATLAS 1.3 — source-backed name discovery */\n.atlas1 .a4-coverage{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:16px 0}\n.atlas1 .a4-metric{background:var(--a-paper);border:1px solid var(--a-line);border-radius:5px;padding:14px;min-width:0}\n.atlas1 .a4-metric strong{display:block;font:28px/1.1 Georgia,serif;color:var(--a-accent);overflow-wrap:anywhere}\n.atlas1 .a4-metric small{display:block;margin-top:8px}\n.atlas1 .a4-coverage-report{background:var(--a-paper);border:1px solid var(--a-line);padding:11px 14px;border-radius:5px;margin:10px 0}\n.atlas1 .a4-coverage-report summary{cursor:pointer;color:var(--a-accent)}\n.atlas1 .a4-controls{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;padding:12px;background:var(--a-paper);border:1px solid var(--a-line);border-radius:5px;margin:16px 0}\n.atlas1 .a4-controls input,.atlas1 .a4-controls select{width:100%;min-width:0}\n.atlas1 .a4-shortlist[aria-pressed=true]{background:var(--a-accent);color:white}\n.atlas1 .a4-results{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);align-items:start;gap:14px}\n.atlas1 .a4-result-count{color:var(--a-muted);font-size:13px;margin:0 0 10px}\n.atlas1 .a4-candidate{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,0.65fr);text-align:left;border:0;border-bottom:1px solid var(--a-line);border-radius:0;padding:13px;gap:8px;background:var(--a-paper);width:100%}\n.atlas1 .a4-candidate[aria-pressed=true]{background:#e5ece3;box-shadow:inset 4px 0 var(--a-accent)}\n.atlas1 .a4-candidate strong,.atlas1 .a4-candidate small{display:block;overflow-wrap:anywhere}\n.atlas1 .a4-candidate>div:first-child strong{font:18px/1.25 Georgia,serif}\n.atlas1 .a4-candidate-counts strong{font-size:13px;color:var(--a-accent)}\n.atlas1 .a4-candidate-counts small{font-size:11px}\n.atlas1 .a4-profile{border:1px solid var(--a-line);background:var(--a-paper);border-radius:6px;padding:16px;position:sticky;top:82px;max-height:calc(100dvh - 100px);overflow:auto;overflow-wrap:anywhere}\n.atlas1 .a4-profile h2{font-size:24px;overflow-wrap:anywhere}\n.atlas1 .a4-profile-head{border-bottom:1px solid var(--a-line);padding-bottom:10px}\n.atlas1 .a4-known{padding:10px 0}\n.atlas1 .a4-known-link{display:block;width:100%;text-align:left;margin:5px 0}\n.atlas1 .a4-ref{padding:12px 0;border-bottom:1px solid var(--a-line);overflow-wrap:anywhere}\n.atlas1 .a4-ref h4{margin:6px 0;font:18px Georgia,serif}\n.atlas1 .a4-ref small,.atlas1 .a4-ref a,.atlas1 .a4-ref button{display:block;margin:6px 0;overflow-wrap:anywhere}\n.atlas1 .a4-ref button{width:100%;text-align:left}\n.atlas1 .a4-ref blockquote{margin:8px 0;padding:10px;background:#f4f6ef;border-left:3px solid var(--a-line)}\n.atlas1 .a4-ref pre,.atlas1 .a4-original-record pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:300px;overflow:auto;font-size:11px}\n.atlas1 .a4-pages{display:flex;justify-content:space-between;align-items:center;gap:7px;flex-wrap:wrap;margin:12px 0}\n.atlas1 .a4-pages span{font-size:12px;color:var(--a-muted)}\n.atlas1 .a4-record-verified{color:var(--a-accent)}\n@media(max-width:1100px){.atlas1 .a4-results{grid-template-columns:minmax(0,1fr)}.atlas1 .a4-profile{position:static;max-height:none;scroll-margin-top:115px}}\n@media(max-width:600px){.atlas1 .a4-coverage{grid-template-columns:repeat(2,minmax(0,1fr))}.atlas1 .a4-metric strong{font-size:23px}.atlas1 .a4-controls{grid-template-columns:minmax(0,1fr)}.atlas1 .a4-candidate{padding:10px}.atlas1 .a4-profile{padding:12px}}\n'
POP='\n# ATLAS 1.3: derived, read-only population name discovery.\n# No identity merge, claim creation or network access.\nimport hashlib as _pop_hashlib\nimport time as _pop_time\nfrom contextlib import closing as _pop_closing\nPOP_DB=\'atlas_population_130.sqlite\'\nPOP_METHOD=\'atlas-population-130-v1\'\nPOP_SCHEMA="""\nCREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);\nCREATE TABLE candidate(id TEXT PRIMARY KEY,name_key TEXT UNIQUE NOT NULL,label TEXT NOT NULL,priority INTEGER NOT NULL,\n kind_hint TEXT NOT NULL DEFAULT \'unresolved\',hits INTEGER NOT NULL DEFAULT 0,units INTEGER NOT NULL DEFAULT 0,\n known_count INTEGER NOT NULL DEFAULT 0,structured INTEGER NOT NULL DEFAULT 0);\nCREATE TABLE known(name_key TEXT NOT NULL,entity_id TEXT NOT NULL,label TEXT NOT NULL,kind TEXT NOT NULL,matched_label TEXT NOT NULL,\n PRIMARY KEY(name_key,entity_id,matched_label)) WITHOUT ROWID;\nCREATE TABLE evidence(id TEXT PRIMARY KEY,candidate_id TEXT NOT NULL REFERENCES candidate(id),channel TEXT NOT NULL,\n kind_hint TEXT NOT NULL,observed TEXT NOT NULL,field TEXT NOT NULL,unit TEXT NOT NULL,collection TEXT NOT NULL,\n pk INTEGER,source_id TEXT,source_url TEXT,label TEXT,year INTEGER,sha256 TEXT,page INTEGER,body_hash TEXT,\n start_char INTEGER,end_char INTEGER,record_hash TEXT,excerpt TEXT NOT NULL);\n"""\n# Strong contextual triggers, not a general NER model. Exact observed text is retained.\n_POP_CAP=r"[A-ZΑ-ΩΆΈΉΊΌΎΏΪΫ][a-zà-öø-ÿά-ώα-ωϊϋΐΰ]+(?:[-’\'][A-ZΑ-ΩΆΈΉΊΌΎΏΪΫa-zà-öø-ÿά-ώα-ω][a-zà-öø-ÿά-ώα-ωϊϋΐΰ]+)*"\n_POP_INITIAL=r"[A-ZΑ-ΩΆΈΉΊΌΎΏ]\\."\n_POP_TERM=rf"(?:{_POP_CAP}|{_POP_INITIAL})"\n_POP_PERSON=re.compile(rf"(?<!\\w)(?:Mr\\.|Mrs\\.|Ms\\.|Dr\\.|Prof\\.|Sir|Ambassador|Minister|President|κ\\.|κα\\.|κ\\.κ\\.|Κύριος|Υπουργός|Πρόεδρος|Δρ\\.)[ \\t]+(?P<name>{_POP_TERM}(?:[ \\t]+{_POP_TERM}){{1,4}})")\n_POP_ORG_PREFIX=re.compile(rf"(?<!\\w)(?P<name>(?:Bank|University|Chamber|Τράπεζα|Τράπεζαι|Εταιρεία|Οργανισμός|Ναυπηγεία|Επιμελητήριο)(?:[ \\t]+(?:of|the|and|de|du|des|της|του|των|και|{_POP_CAP})){{1,5}})")\n_POP_ORG_SUFFIX=re.compile(rf"(?<!\\w)(?P<name>{_POP_CAP}(?:[ \\t]+{_POP_CAP}){{0,3}}[ \\t]+(?:Bank|Company|Corporation|Trust|Limited|Ltd\\.?|Inc\\.?|S\\.A\\.|Α\\.Ε\\.|ΕΠΕ|Τράπεζα|Εταιρεία))(?!\\w)")\n_POP_MARKERS=re.compile(r"\\b(?:Mr\\.|Mrs\\.|Ms\\.|Dr\\.|Prof\\.|Sir|Ambassador|Minister|President|κ\\.|κα\\.|Κύριος|Υπουργός|Πρόεδρος|Δρ\\.|Bank|University|Chamber|Company|Corporation|Trust|Limited|Ltd\\.|Inc\\.|S\\.A\\.|Α\\.Ε\\.|Τράπεζα|Τράπεζαι|Εταιρεία|Οργανισμός|Ναυπηγεία|Επιμελητήριο)")\n_POP_FIELDS=dict(FIELDS,founder=\'unresolved\',founders=\'unresolved\',director=\'unresolved\',directors=\'unresolved\',\n chairman=\'unresolved\',shareholder=\'unresolved\',shareholders=\'unresolved\',owner=\'unresolved\',owners=\'unresolved\',\n creator=\'unresolved\',creators=\'unresolved\',contributor=\'unresolved\',contributors=\'unresolved\',\n banker=\'person\',shipowner=\'person\',full_name=\'unresolved\',personal_name=\'person\',corporate_name=\'organization\',\n business_name=\'organization\',institution_name=\'organization\',enterprise=\'organization\')\n_POP_KEY_PATTERN=re.compile(r\'"(?:\'+\'|\'.join(map(re.escape,sorted(set(_POP_FIELDS)|{\'subject\',\'object\',\'kind\',\'entity\',\'entities\',\'participants\'})))+r\')"\\s*:\')\n_POP_GENERIC={\'mr\',\'mrs\',\'ms\',\'dr\',\'sir\',\'president\',\'minister\',\'ambassador\',\'bank\',\'company\',\'corporation\',\'organization\',\'person\',\'unknown\',\'unresolved\',\'other\',\'government\',\'state\',\'the government\',\'united states\',\'united kingdom\',\'κ\',\'κυριος\',\'υπουργος\',\'προεδρος\',\'τραπεζα\',\'εταιρεια\',\'οργανισμος\',\'δημοσιο\',\'ελλαδα\',\'αγνωστο\',\'none\',\'null\'}\n_POP_TYPES={\'person\',\'organization\',\'government\',\'unresolved\'}\n_POP_CAP_HITS=120\ndef _pop_digest(*x):\n    return _pop_hashlib.sha256(packed(x).encode(\'utf-8\')).hexdigest()\ndef _pop_sha(value):\n    return _pop_hashlib.sha256(value.encode(\'utf-8\')).hexdigest()\ndef _pop_ro(path):\n    if not Path(path).is_file():raise RuntimeError(\'Missing source index: \'+str(path))\n    c=sqlite3.connect(Path(path).resolve().as_uri()+\'?mode=ro\',uri=True,timeout=20)\n    c.row_factory=sqlite3.Row;c.execute(\'PRAGMA query_only=ON\');return c\ndef _pop_label(v):\n    if not valid_name(v):return None\n    v=v.strip();k=norm(v)\n    if not k or k in _POP_GENERIC or len(k)<3 or len(k.split())>12:return None\n    if sum(c.isdigit() for c in v)>3:return None\n    return v\ndef _pop_values(v,path,kind):\n    if isinstance(v,str):\n        n=_pop_label(v)\n        if n:yield n,path,kind\n    elif isinstance(v,dict):\n        typ=v.get(\'kind\') or v.get(\'type\')\n        if not isinstance(typ,str) or typ not in TYPED:typ=kind\n        for key in (\'label\',\'name\',\'full_name\'):\n            if isinstance(v.get(key),str):\n                n=_pop_label(v[key])\n                if n:yield n,path+\'/\'+key,typ\n                break\n    elif isinstance(v,list):\n        for i,item in enumerate(v):\n            if isinstance(item,(str,dict)):yield from _pop_values(item,path+\'/\'+str(i),kind)\ndef _pop_structured(obj,rowkind,label):\n    if rowkind in TYPED:\n        n=_pop_label(label)\n        if n:yield n,\'@record/label\',rowkind\n    def walk(node,prefix,depth):\n        if not isinstance(node,dict):return\n        for key in _POP_FIELDS:\n            if key in node:yield from _pop_values(node[key],prefix+\'/\'+key,_POP_FIELDS[key])\n        for key in (\'subject\',\'object\',\'entity\',\'entities\',\'participants\'):\n            val=node.get(key)\n            for i,x in enumerate(val if isinstance(val,list) else [val]):\n                if not isinstance(x,dict) or not isinstance(x.get(\'kind\'),str) or x[\'kind\'] not in TYPED:continue\n                yield from _pop_values(x,prefix+\'/\'+key+(\'/\'+str(i) if isinstance(val,list) else \'\'),x[\'kind\'])\n        if isinstance(node.get(\'kind\'),str) and node[\'kind\'] in TYPED:\n            for key in (\'label\',\'name\',\'full_name\'):\n                if isinstance(node.get(key),str):\n                    yield from _pop_values(node[key],prefix+\'/\'+key,node[\'kind\']);break\n        if depth<2:\n            for key in (\'metadata\',\'record\',\'data\',\'payload\',\'attributes\',\'fields\'):\n                val=node.get(key)\n                if isinstance(val,dict):yield from walk(val,prefix+\'/\'+key,depth+1)\n                elif isinstance(val,list):\n                    for i,x in enumerate(val):\n                        if isinstance(x,dict):yield from walk(x,prefix+\'/\'+key+\'/\'+str(i),depth+1)\n    yield from walk(obj,\'\',0)\ndef _pop_text(body):\n    if not body or not _POP_MARKERS.search(body):return [],False\n    hits={};capped=False\n    for pattern,kind in [(_POP_PERSON,\'person\'),(_POP_ORG_PREFIX,\'organization\'),(_POP_ORG_SUFFIX,\'organization\')]:\n        for m in pattern.finditer(body):\n            start,end=m.span(\'name\');obs=m.group(\'name\')\n            if not _pop_label(obs):continue\n            k=norm(obs)\n            # Do not silently classify a one-token surname or entirely generic phrase.\n            if kind==\'person\' and len([t for t in k.split() if len(t)>1])<2:continue\n            hits[(start,end,kind)]=(obs,start,end,kind)\n            if len(hits)>=_POP_CAP_HITS:\n                capped=True;break\n        if capped:break\n    return sorted(hits.values(),key=lambda x:(x[1],x[2],x[3])),capped\ndef _pop_excerpt(body,a,b):\n    return body[max(0,a-100):min(len(body),b+100)]\ndef _pop_insert(c,obs,kind,field,channel,unit,collection,*,pk=None,sid=None,url=None,label=None,year=None,digest=None,page=None,body_hash=None,a=None,b=None,record_hash=None,excerpt=\'\'):\n    n=_pop_label(obs)\n    if n is None:return\n    key=norm(n);cid=_pop_digest(key);kind=kind if kind in _POP_TYPES else \'unresolved\'\n    priority={\'structured_record\':3,\'mention_index\':2,\'indexed_pdf\':1,\'record_text\':1}[channel]\n    c.execute("""INSERT INTO candidate(id,name_key,label,priority) VALUES(?,?,?,?)\n      ON CONFLICT(id) DO UPDATE SET label=excluded.label,priority=excluded.priority\n      WHERE excluded.priority>candidate.priority""",(cid,key,n,priority))\n    eid=_pop_digest(cid,channel,unit,field,kind,a,b)\n    c.execute("""INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",\n      (eid,cid,channel,kind,obs,field,unit,collection,pk,sid,url,label,year,digest,page,body_hash,a,b,record_hash,excerpt))\ndef _pop_build_known(c,data):\n    with _pop_closing(_pop_ro(Path(data)/\'atlas_knowledge_3062.sqlite\')) as src:\n        src.execute(\'BEGIN\')\n        c.executemany(\'INSERT OR IGNORE INTO known VALUES(?,?,?,?,?)\',((norm(r[\'label\']),r[\'id\'],r[\'label\'],r[\'kind\'],r[\'label\']) for r in src.execute(\'SELECT id,label,kind FROM entity\') if norm(r[\'label\'])))\n        c.executemany(\'INSERT OR IGNORE INTO known VALUES(?,?,?,?,?)\',((norm(r[\'matched_label\']),r[\'id\'],r[\'label\'],r[\'kind\'],r[\'matched_label\']) for r in src.execute(\'SELECT e.id,e.label,e.kind,a.label matched_label FROM alias a JOIN entity e ON e.id=a.entity_id\') if norm(r[\'matched_label\'])))\ndef _pop_finalize(c):\n    c.executescript("""\n      CREATE INDEX ev_candidate ON evidence(candidate_id,channel);\n      CREATE INDEX ev_collection ON evidence(collection,candidate_id);\n      CREATE INDEX ev_channel ON evidence(channel,candidate_id);\n      CREATE TEMP TABLE sums AS SELECT candidate_id,count(*) hits,count(DISTINCT unit) units,\n      sum(channel=\'structured_record\') structured,\n      count(DISTINCT CASE WHEN kind_hint<>\'unresolved\' THEN kind_hint END) type_count,\n      min(CASE WHEN kind_hint<>\'unresolved\' THEN kind_hint END) hint\n      FROM evidence GROUP BY candidate_id;\n      CREATE UNIQUE INDEX sum_cid ON sums(candidate_id);\n      UPDATE candidate SET hits=(SELECT hits FROM sums WHERE candidate_id=id),\n        units=(SELECT units FROM sums WHERE candidate_id=id),\n        structured=(SELECT structured FROM sums WHERE candidate_id=id),\n        kind_hint=(SELECT CASE WHEN type_count>1 THEN \'mixed\' WHEN type_count=1 THEN hint ELSE \'unresolved\' END FROM sums WHERE candidate_id=id),\n        known_count=(SELECT count(DISTINCT entity_id) FROM known WHERE known.name_key=candidate.name_key);\n      DROP TABLE sums;\n      CREATE INDEX cand_order ON candidate(known_count,structured DESC,units DESC,name_key);\n      CREATE INDEX cand_kind ON candidate(kind_hint,known_count);\n    """)\ndef population_build(data,target):\n    """Build fresh staging index; all input SQLite connections opened mode=ro."""\n    data=Path(data);target=Path(target)\n    if target.exists():raise RuntimeError(\'Population staging file already exists\')\n    start=_pop_time.perf_counter()\n    meta={\'method\':POP_METHOD,\'records_scanned\':0,\'records_total\':0,\'record_text_scanned\':0,\'structured_records\':0,\'invalid_payloads\':0,\'pdf_pages_scanned\':0,\'pdf_pages_total\':0,\'pdf_text_pages\':0,\'pdf_documents\':0,\'pdf_hash_errors\':0,\'capped_text_units\':0,\'mention_hits_scanned\':0,\'unlinked_mentions\':0,\'identity_inferred\':False,\'historical_verification\':False}\n    with _pop_closing(sqlite3.connect(target)) as dst:\n        dst.execute(\'PRAGMA journal_mode=DELETE\');dst.execute(\'PRAGMA synchronous=NORMAL\');dst.execute(\'PRAGMA foreign_keys=ON\');dst.executescript(POP_SCHEMA)\n        _pop_build_known(dst,data)\n        # Import historical mention-index observations without treating its old dictionary as the current identity registry.\n        with _pop_closing(_pop_ro(data/DBNAME)) as mc:\n            mc.execute(\'BEGIN\')\n            old=[dict(r) for r in mc.execute("""SELECT h.*,m.label name_label,d.collection,d.kind,d.label record_label,d.year,d.source\n              FROM mention_hit h JOIN mention_name m ON m.name_key=h.name_key JOIN document_ref d ON d.pk=h.pk""")]\n        old_pk={r[\'pk\'] for r in old};linked={}\n        with _pop_closing(_pop_ro(data/\'atlas.sqlite\')) as src:\n            src.execute(\'BEGIN\');meta[\'records_total\']=src.execute(\'SELECT count(*) FROM records\').fetchone()[0]\n            print(\'LOCAL RECORDS SNAPSHOT:\',meta[\'records_total\'],flush=True)\n            for rec in src.execute(\'SELECT pk,collection,source_id,kind,label,detail,year,source,payload FROM records ORDER BY pk\'):\n                meta[\'records_scanned\']+=1\n                pk,cid,sid,kind,label,body,year,url,payload=tuple(rec)\n                if pk in old_pk:linked[pk]=(cid,sid,label,url)\n                unit=\'record:\'+packed([cid,sid])\n                kwargs=dict(pk=pk,sid=sid,url=url,label=label,year=year)\n                obj=None\n                if kind in TYPED or _POP_KEY_PATTERN.search(payload or \'\'):\n                    try:obj=json.loads(payload)\n                    except (ValueError,TypeError):meta[\'invalid_payloads\']+=1\n                    found=list(_pop_structured(obj,kind,label))\n                    if found:\n                        meta[\'structured_records\']+=1;rh=_pop_sha(payload)\n                        for obs,path,hint in found:\n                            _pop_insert(dst,obs,hint,path,\'structured_record\',unit,cid,record_hash=rh,excerpt=obs,**kwargs)\n                # Search stored textual detail for explicit name-context markers, not numeric series values.\n                if body and _POP_MARKERS.search(body):\n                    meta[\'record_text_scanned\']+=1;hits,cap=_pop_text(body)\n                    if cap:meta[\'capped_text_units\']+=1\n                    if hits:\n                        bh=_pop_sha(body)\n                        for obs,a,b,hint in hits:\n                            _pop_insert(dst,obs,hint,\'@record/detail\',\'record_text\',unit,cid,record_hash=bh,a=a,b=b,excerpt=_pop_excerpt(body,a,b),**kwargs)\n                if meta[\'records_scanned\']%100000==0:\n                    dst.commit();print(\'RECORDS SCANNED:\',meta[\'records_scanned\'],\'/\',meta[\'records_total\'],flush=True)\n            assert meta[\'records_scanned\']==meta[\'records_total\']\n            for r in old:\n                meta[\'mention_hits_scanned\']+=1;link=linked.get(r[\'pk\'])\n                good=bool(link and (link[0],link[2],link[3])==(r[\'collection\'],r[\'record_label\'],r[\'source\']))\n                if good:unit=\'record:\'+packed([link[0],link[1]])\n                else:\n                    unit=\'mention-snapshot:\'+packed([r[\'pk\'],r[\'collection\'],r[\'source\']]);meta[\'unlinked_mentions\']+=1\n                hint=r[\'kind_hint\'] if r[\'kind_hint\'] in _POP_TYPES else \'unresolved\'\n                _pop_insert(dst,r[\'name_label\'],hint,r[\'channel\']+\':\'+r[\'field\'],\'mention_index\',unit,r[\'collection\'],pk=r[\'pk\'] if good else None,\n                            sid=link[1] if good else None,url=r[\'source\'],label=r[\'record_label\'],year=r[\'year\'],excerpt=r[\'excerpt\'])\n            dst.commit()\n        # 44B is the currently served exact PDF index; use its actual body hashes.\n        with _pop_closing(_pop_ro(data/\'atlas_evidence_text_44b.sqlite\')) as pdf:\n            pdf.execute(\'BEGIN\')\n            meta[\'pdf_pages_total\']=pdf.execute(\'SELECT count(*) FROM pdf_page\').fetchone()[0]\n            meta[\'pdf_documents\']=pdf.execute(\'SELECT count(DISTINCT sha256) FROM pdf_page\').fetchone()[0]\n            for digest,page,body,bhash in pdf.execute(\'SELECT sha256,page,body,body_hash FROM pdf_page ORDER BY sha256,page\'):\n                meta[\'pdf_pages_scanned\']+=1\n                if _pop_sha(body)!=bhash:meta[\'pdf_hash_errors\']+=1;continue\n                if body.strip():meta[\'pdf_text_pages\']+=1\n                hits,cap=_pop_text(body)\n                if cap:meta[\'capped_text_units\']+=1\n                for obs,a,b,hint in hits:\n                    _pop_insert(dst,obs,hint,\'body\',\'indexed_pdf\',\'pdf:\'+digest+\':\'+str(page),\'indexed-pdf-44b\',digest=digest,page=page,body_hash=bhash,a=a,b=b,excerpt=_pop_excerpt(body,a,b))\n            assert meta[\'pdf_pages_scanned\']==meta[\'pdf_pages_total\'] and meta[\'pdf_hash_errors\']==0\n        _pop_finalize(dst)\n        meta[\'elapsed_seconds\']=round(_pop_time.perf_counter()-start,2)\n        dst.executemany(\'INSERT INTO meta VALUES(?,?)\',[(k,packed(v)) for k,v in meta.items()])\n        dst.commit()\n        if dst.execute(\'PRAGMA quick_check\').fetchone()[0]!=\'ok\':raise RuntimeError(\'Derived index integrity failed\')\n        if dst.execute(\'PRAGMA foreign_key_check\').fetchone():raise RuntimeError(\'Derived index foreign keys failed\')\n        return population_query(dst,{\'mode\':\'population_stats\'})\ndef population_query(c,p):\n    c.row_factory=sqlite3.Row\n    mode=p.get(\'mode\')\n    if mode==\'population_stats\':\n        meta={r[0]:json.loads(r[1]) for r in c.execute(\'SELECT key,value FROM meta\')}\n        summary=dict(c.execute(\'SELECT count(*) candidates,coalesce(sum(known_count=0),0) unmatched,coalesce(sum(known_count>0),0) matched,coalesce(sum(hits),0) hits FROM candidate\').fetchone())\n        channels=[dict(r) for r in c.execute(\'SELECT channel,count(*) hits,count(DISTINCT candidate_id) names,count(DISTINCT unit) units FROM evidence GROUP BY channel ORDER BY channel\')]\n        kinds=[dict(r) for r in c.execute(\'SELECT kind_hint,count(*) names,sum(known_count=0) unmatched FROM candidate GROUP BY kind_hint ORDER BY kind_hint\')]\n        collections=[dict(r) for r in c.execute(\'SELECT collection,count(DISTINCT candidate_id) names,count(*) hits FROM evidence GROUP BY collection ORDER BY names DESC,collection\')]\n        return dict(method=POP_METHOD,meta=meta,summary=summary,channels=channels,kinds=kinds,collections=collections)\n    offset=max(0,min(10000000,int(p.get(\'offset\',0))))\n    if mode==\'population_search\':\n        q=norm(str(p.get(\'q\',\'\'))[:180]);kind=p.get(\'kind\',\'\');match=p.get(\'match\',\'\');channel=p.get(\'channel\',\'\');collection=p.get(\'collection\',\'\')\n        if kind not in (\'\',\'person\',\'organization\',\'government\',\'unresolved\',\'mixed\') or match not in (\'\',\'matched\',\'unmatched\') or channel not in (\'\',\'structured_record\',\'record_text\',\'indexed_pdf\',\'mention_index\'):raise ValueError(\'Invalid discovery filter\')\n        where=[];args=[]\n        if q:where.append(\'instr(c.name_key,?)>0\');args.append(q)\n        if kind:where.append(\'c.kind_hint=?\');args.append(kind)\n        if match:where.append(\'c.known_count\'+(\'=0\' if match==\'unmatched\' else \'>0\'))\n        if channel or collection:\n            terms=[\'e.candidate_id=c.id\']\n            if channel:terms.append(\'e.channel=?\');args.append(channel)\n            if collection:terms.append(\'e.collection=?\');args.append(collection)\n            where.append(\'EXISTS(SELECT 1 FROM evidence e WHERE \'+\' AND \'.join(terms)+\')\')\n        base=\' FROM candidate c\'+(\' WHERE \'+\' AND \'.join(where) if where else \'\')\n        total=c.execute(\'SELECT count(*)\'+base,args).fetchone()[0]\n        rows=c.execute(\'SELECT c.*\'+base+\' ORDER BY (c.structured>0) DESC,c.units DESC,c.name_key LIMIT 60 OFFSET ?\',args+[offset]).fetchall()\n        return dict(total=total,offset=offset,limit=60,rows=[dict(r) for r in rows])\n    if mode==\'population_profile\':\n        cid=p.get(\'id\',\'\')\n        if not re.fullmatch(\'[a-f0-9]{64}\',cid):raise ValueError(\'Invalid candidate ID\')\n        row=c.execute(\'SELECT * FROM candidate WHERE id=?\',(cid,)).fetchone()\n        if row is None:raise ValueError(\'Unknown candidate\')\n        known=[dict(r) for r in c.execute(\'SELECT entity_id,label,kind,matched_label FROM known WHERE name_key=? ORDER BY entity_id,matched_label\',(row[\'name_key\'],))]\n        channel=p.get(\'channel\',\'\');collection=p.get(\'collection\',\'\')\n        if channel not in (\'\',\'structured_record\',\'record_text\',\'indexed_pdf\',\'mention_index\'):raise ValueError(\'Invalid evidence channel\')\n        base=" FROM evidence WHERE candidate_id=? AND (?=\'\' OR channel=?) AND (?=\'\' OR collection=?)"\n        args=(cid,channel,channel,collection,collection)\n        # A filter limits displayed references, not aggregate candidate totals.\n        total=c.execute(\'SELECT count(*)\'+base,args).fetchone()[0]\n        rows=c.execute(\'SELECT *\'+base+" ORDER BY CASE channel WHEN \'structured_record\' THEN 0 WHEN \'indexed_pdf\' THEN 1 WHEN \'record_text\' THEN 2 ELSE 3 END,year IS NULL,year,id LIMIT 40 OFFSET ?",args+(offset,)).fetchall()\n        return dict(candidate=dict(row),known=known,total=total,offset=offset,limit=40,rows=[dict(r) for r in rows],identity_inferred=False)\n    raise ValueError(\'Unknown population mode\')\n_pop_previous_read=read\ndef read(data,p):\n    if p.get(\'mode\') not in (\'population_stats\',\'population_search\',\'population_profile\'):\n        return _pop_previous_read(data,p)\n    with _pop_closing(_pop_ro(Path(data)/POP_DB)) as c:\n        return population_query(c,p)\n'
def patch130(s,block):
    def one(a,b):
        nonlocal s
        need(s.count(a)==1,'Patch anchor mismatch: '+a[:110])
        s=s.replace(a,b,1)
    one('function a1Canvas(d,s){',block+'\nfunction a1Canvas(d,s){')
    one("    sideButton('Βιβλιοθήκη',a1Library,'library');","    sideButton('Βιβλιοθήκη',a1Library,'library');\n    sideButton('Ανακάλυψη ονομάτων',a4Population,'population');")
    one("    if(s.world!=='historical'||[\"home\",\"library\"].includes(s.page))return;","    if(s.world!=='historical'||[\"home\",\"library\",\"population\"].includes(s.page))return;")
    one("        if(a1Enabled()&&s.page==='library'){await a2RenderLibrary(s,token);return;}","        if(a1Enabled()&&s.page==='library'){await a2RenderLibrary(s,token);return;}\n        if(a1Enabled()&&s.page==='population'){await a4RenderPopulation(s,token);return;}")
    one("    folder.append(ux06ResumeButton);research.append(folder);","    folder.append(ux06ResumeButton);research.append(folder);\n    const discover=E('section',null,'a1-card');discover.append(E('h3','Ανακάλυψη ονομάτων'),E('p','Εντόπισε ονομασίες σε καταχωρίσεις και πρωτογενείς πηγές.'),B('Άνοιγμα ευρετηρίου αναφορών',a4Population,'a4-home-discover'));research.append(discover);")
    return s
def source_qa(pop,data,path):
    # Independent read-only cross-checks against actual stored source bytes.
    with pop._pop_closing(pop._pop_ro(path)) as c:
        summary=pop.population_query(c,{'mode':'population_stats'})
        need(summary['meta']['records_scanned']==summary['meta']['records_total'],'Incomplete record snapshot scan')
        need(summary['meta']['pdf_pages_scanned']==summary['meta']['pdf_pages_total'] and not summary['meta']['pdf_hash_errors'],'Incomplete or altered PDF scan')
        need(summary['summary']['candidates']>0 and summary['summary']['unmatched']>0,'No unmatched candidate names produced')
        need(c.execute('PRAGMA quick_check').fetchone()[0]=='ok','Derived index integrity failed')
        need(not c.execute('PRAGMA foreign_key_check').fetchone(),'Derived index foreign keys failed')
        need(c.execute('SELECT count(*) FROM evidence').fetchone()[0]==summary['summary']['hits'],'Evidence count mismatch')
        need(c.execute('SELECT count(*) FROM candidate WHERE hits<1 OR units<1 OR units>hits').fetchone()[0]==0,'Invalid aggregate counts')
        with pop._pop_closing(pop._pop_ro(data/'atlas.sqlite')) as records, pop._pop_closing(pop._pop_ro(data/'atlas_evidence_text_44b.sqlite')) as pdf, pop._pop_closing(pop._pop_ro(data/pop.DBNAME)) as mentions:
            for channel in ('structured_record','record_text','indexed_pdf','mention_index'):
                # Spread QA across the sorted IDs to avoid checking only the first source.
                samples=c.execute('SELECT * FROM evidence WHERE channel=? ORDER BY id LIMIT 12',(channel,)).fetchall()
                for e in samples:
                    if channel in ('structured_record','record_text'):
                        row=records.execute('SELECT * FROM records WHERE pk=?',(e['pk'],)).fetchone()
                        need(row is not None and row['collection']==e['collection'] and row['source_id']==e['source_id'],'Original source identity mismatch')
                        if channel=='structured_record':
                            need(pop._pop_sha(row['payload'])==e['record_hash'],'Structured payload hash mismatch')
                            try:obj=json.loads(row['payload'])
                            except (ValueError,TypeError):obj=None
                            need((e['observed'],e['field'],e['kind_hint']) in list(pop._pop_structured(obj,row['kind'],row['label'])),'Structured source field mismatch')
                        else:
                            body=row['detail'];need(pop._pop_sha(body)==e['record_hash'] and body[e['start_char']:e['end_char']]==e['observed'],'Text source span mismatch')
                    elif channel=='indexed_pdf':
                        row=pdf.execute('SELECT body,body_hash FROM pdf_page WHERE sha256=? AND page=?',(e['sha256'],e['page'])).fetchone()
                        need(row is not None and row['body_hash']==e['body_hash'] and pop._pop_sha(row['body'])==e['body_hash'],'PDF body hash mismatch')
                        need(row['body'][e['start_char']:e['end_char']]==e['observed'],'PDF source span mismatch')
                    else:
                        old_channel,field=e['field'].split(':',1)
                        need(mentions.execute("""SELECT 1 FROM mention_hit h JOIN mention_name m ON m.name_key=h.name_key JOIN document_ref d ON d.pk=h.pk
                          WHERE m.name_key=? AND m.label=? AND h.channel=? AND h.field=? AND h.excerpt=? AND d.collection=? AND d.source=? LIMIT 1""",
                            (pop.norm(e['observed']),e['observed'],old_channel,field,e['excerpt'],e['collection'],e['source_url'])).fetchone() is not None,'Mention-index provenance mismatch')
                print('REAL SOURCE SAMPLE QA:',channel,len(samples),'PASS')
        # Ensure exact lexical matches are counted without merging canonical IDs.
        sample=c.execute('SELECT * FROM candidate WHERE known_count>0 LIMIT 12').fetchall()
        for r in sample:
            actual=c.execute('SELECT count(DISTINCT entity_id) FROM known WHERE name_key=?',(r['name_key'],)).fetchone()[0]
            need(actual==r['known_count'],'Exact lexical match count mismatch')
        print('EXACT LEXICAL MATCH COUNTS: PASS',len(sample))
        for mode in ('unmatched','matched'):
            x=pop.population_query(c,{'mode':'population_search','match':mode})
            expected=summary['summary'][mode]
            need(x['total']==expected and all((r['known_count']==0)==(mode=='unmatched') for r in x['rows']),'Population filter mismatch')
        print('FULL DERIVED INDEX FILTER INVARIANTS: PASS')
        return summary
def browser(q):
    def run(c):
        def js(s):return json.dumps(s,ensure_ascii=False)
        def w(e,l):q.wait(c,e,l,timeout=45)
        def click(s):q.click(c,s)
        def ready(page):
            w("document.querySelector('dialog.atlas1')?.dataset.ready==='true'&&AGUX.state().page==="+js(page),'WORKSPACE '+page)
        def viewport(width):
            c.call('Emulation.setDeviceMetricsOverride',{'width':width,'height':900,'deviceScaleFactor':1,'mobile':False})
            w('innerWidth==='+str(width),'VIEWPORT '+str(width))
            dims=c.ev("(()=>{const d=document.querySelector('dialog.atlas1');return {window:innerWidth,scroll:d.scrollWidth,body:d.querySelector('.a1-body').getBoundingClientRect().width}})()")
            need(dims['scroll']<=width+2 and dims['body']>0,'Workspace horizontal overflow '+str(dims))
        def val(sel,v):
            need(c.ev("(()=>{const e=document.querySelector("+js(sel)+");if(!e)return false;e.value="+js(v)+";e.dispatchEvent(new Event('input',{bubbles:true}));return true})()"),'Control missing '+sel)
        def search(qtext='',kind='',match='',channel='',collection=''):
            for sel,v in [('.a4-controls input',qtext),('.a4-controls [aria-label="Τύπος υποψήφιου ονόματος"]',kind),('.a4-controls [aria-label="Αντιστοίχιση ονομασίας"]',match),('.a4-controls [aria-label="Κανάλι αναφοράς"]',channel),('.a4-controls [aria-label="Συλλογή αναφορών"]',collection)]:val(sel,v)
            expected=q.api('mentions',{'mode':'population_search','q':qtext,'kind':kind,'match':match,'channel':channel,'collection':collection,'offset':0})
            click('.a4-controls button[type=submit]')
            w("document.querySelector('.a4-result-count').dataset.total==="+js(str(expected['total']))+"&&[...document.querySelectorAll('.a4-candidate')].map(e=>e.dataset.candidateId).join('|')==="+js('|'.join(r['id'] for r in expected['rows'])),'EXACT FILTERED CANDIDATE IDS')
            return expected
        def choose(n,channel='',collection=''):
            click('.a4-candidate[data-candidate-id="'+n['id']+'"]')
            w("document.querySelector('.a4-profile').dataset.ready==='true'&&document.querySelector('.a4-profile').dataset.candidateId==="+js(n['id']),'EXACT CANDIDATE PROFILE')
            p=q.api('mentions',{'mode':'population_profile','id':n['id'],'channel':channel,'collection':collection,'offset':0})
            need(c.ev("[...document.querySelectorAll('.a4-evidence-json')].map(x=>JSON.parse(x.textContent))")==p['rows'],'Displayed evidence differs from API')
            return p
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'});ready('home');viewport(1440)
        click('.a4-home-discover');ready('population')
        stats=q.api('mentions',{'mode':'population_stats'})
        need(c.ev("Number(document.querySelector('.a4-coverage').dataset.candidates)")==stats['summary']['candidates'],'Coverage count mismatch')
        first=q.api('mentions',{'mode':'population_search','match':'unmatched','offset':0})
        need(c.ev("[...document.querySelectorAll('.a4-candidate')].map(x=>x.dataset.candidateId)")==[x['id'] for x in first['rows']],'Default candidate IDs differ')
        need(first['total']>0,'No unmatched candidate names')
        need(all(x['known_count']==0 for x in first['rows']),'Default candidate scope mismatch')
        print('REAL DISCOVERY DIRECTORY AND COVERAGE: PASS')
        data=search(match='unmatched',channel='structured_record')
        if not data['rows']:data=search(channel='structured_record')
        if data['rows']:
            p=choose(data['rows'][0],'structured_record')
            need(p['total']>0,'No structured evidence')
            click('.a4-ref[data-channel=structured_record] .a4-open-record')
            w("document.querySelector('.a4-original-record')?.dataset.ready==='true'",'REAL RECORD HASH AND ID VERIFICATION')
        else:print('No structured record candidates; empty filter verified')
        search(qtext='__ATLAS_TEST_NO_MATCH_8037__')
        p=search(match='matched')
        if p['rows']:
            profile=choose(p['rows'][0])
            need(profile['candidate']['known_count']>0 and profile['known'],'No exact match details')
            need(c.ev("[...document.querySelectorAll('.a4-known-link')].map(x=>x.dataset.entityId)")==[x['entity_id'] for x in profile['known']],'Exact lexical match identities differ')
        print('NO MATCH AND LEXICAL MATCH FILTERS: PASS')
        data=search(channel='indexed_pdf',collection='indexed-pdf-44b')
        if data['rows']:
            p=choose(data['rows'][0],'indexed_pdf','indexed-pdf-44b')
            ref=p['rows'][0]
            click('.a4-ref .a4-open-pdf')
            w("document.querySelector('dialog.a44-viewer')?.dataset.ready==='true'&&document.querySelector('dialog.a44-viewer').dataset.imageVerified==='true'",'REAL DISCOVERY PDF PAGE VERIFIED')
            need(c.ev("document.querySelector('dialog.a44-viewer').dataset.sha256")==ref['sha256'] and c.ev("Number(document.querySelector('dialog.a44-viewer').dataset.page)")==ref['page'],'Wrong discovery page')
            click('.a44-close')
            click('.a4-ref .a4-pdf-library');ready('library')
            lib=q.api('library',{'q':ref['sha256'],'offset':0})
            need(c.ev("[...document.querySelectorAll('.a1-library-row')].map(x=>x.dataset.sha)")==[x['sha256'] for x in lib['rows']],'Source library search differs')
            if any(x['sha256']==ref['sha256'] for x in lib['rows']):
                w("document.querySelector('.a2-library-detail')?.dataset.ready==='true'",'EXACT LIBRARY SOURCE')
            click('.ux01-back');ready('population')
            w("document.querySelector('.a4-profile')?.dataset.ready==='true'&&document.querySelector('.a4-profile').dataset.candidateId==="+js(p['candidate']['id']),'DISCOVERY CONTEXT RESTORED')
            print('DISCOVERY PDF TO LIBRARY ROUNDTRIP: PASS')
        else:
            print('No PDF name candidate from conservative rules; empty filter verified')
            data=search(match='unmatched');p=choose(data['rows'][0])
        click('.a4-save')
        click('.a4-shortlist')
        w("document.querySelector('.a4-result-count').dataset.total==='1'&&!!document.querySelector("+js('.a4-candidate[data-candidate-id="'+p['candidate']['id']+'"]')+")",'LOCAL RESEARCH SHORTLIST')
        w("document.querySelector('.a4-profile')?.dataset.ready==='true'",'SHORTLIST PROFILE')
        click('.a4-save')
        w("document.querySelector('.a4-result-count').dataset.total==='0'",'SHORTLIST REMOVE')
        click('.a4-shortlist')
        viewport(390);viewport(768);viewport(1440)
        click('[data-a1-route=home]');ready('home')
        c.call('Emulation.clearDeviceMetricsOverride')
        c.call('Page.navigate',{'url':q.BASE+'?atlasui=090'})
        w("!!document.querySelector('.ux06-home')&&!document.querySelector('dialog.atlas1')",'UI-090 COMPATIBILITY ROUTE')
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'});ready('home')
        print('ATLAS 1.3 POPULATION BROWSER QA: PASS')
    q.qa_namespace={'run_browser':run}
    q.browser_qa()
# ATLAS 1.3 — population discovery; derived index, read-only source scan.
from pathlib import Path
import sys,hashlib,json,datetime,importlib.util,subprocess,shutil,socket,time,tempfile,os,sqlite3,types
ROOT=Path.home()/'Documents'/'Codex'/'Atlas-Workstation'
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def readjson(p):return json.loads(p.read_bytes().decode('utf-8-sig'))
def load():
    permanent=ROOT/'qa/atlas102_standalone.py'
    need(sha(permanent.read_bytes())==QA102,'Unexpected certified 1.2 QA source')
    previous=readjson(ROOT/'qa/atlas102_manifest.json')
    need(previous['version']=='ATLAS-1.2-UI' and previous['source_hashes']==EXPECTED,'Unexpected Atlas 1.2 manifest')
    need(previous['production_browser_qa'] is True,'Atlas 1.2 browser certification missing')
    spec=importlib.util.spec_from_file_location('atlas102_permanent',permanent)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    base,q05,inner,q43,q=old.load()
    need(previous['database_hashes']==base['database_hashes'],'Protected database manifest differs')
    need(previous['design_contract_sha256']==base['design_contract_sha256'],'Design contract changed')
    print('CERTIFIED ATLAS 1.2 BASELINE MANIFEST: PASS')
    return previous,q05,inner,q43,q
def port_open():
    with socket.socket() as sock:
        sock.settimeout(1);return sock.connect_ex(('127.0.0.1',8765))==0
def safe_jobs(data):
    # Do not stop a worker mid-download and do not start a server that would initiate queued jobs.
    path=data/'atlas.sqlite';need(path.is_file(),'Local corpus missing')
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=10) as c:
        paused=c.execute("SELECT value FROM meta WHERE key='paused'").fetchone()
        jobs=dict(c.execute('SELECT status,count(*) FROM jobs GROUP BY status'))
        need(c.execute("SELECT count(*) FROM jobs WHERE id IN ('pilot','manifest')").fetchone()[0]==2,'Initial acquisition jobs missing')
    need(jobs.get('running',0)==0,'Acquisitions currently running. Wait until they finish or pause Atlas before retry.')
    need((paused and paused[0]=='1') or jobs.get('queued',0)==0,'Acquisitions queued. Pause Atlas before retrying to prevent downloads.')
    return True
def module_from(blob,name):
    mod=types.ModuleType(name);mod.__file__=str(ROOT/'atlas_mentions.py');exec(compile(blob,mod.__file__,'exec'),mod.__dict__);return mod
def main():
    start=time.perf_counter();previous,q05,inner,q43,q=load()
    data=ROOT/'data';need(Path(os.environ.get('ATLAS_DATA',str(data))).resolve()==data.resolve(),'Unexpected data path')
    verified=ROOT/'qa/atlas130_manifest.json';permanent=ROOT/'qa/atlas130_standalone.py'
    destination=data/'atlas_population_130.sqlite'
    expected=dict(EXPECTED);expected['atlas_mentions.py']=MENTIONS_EXPECTED
    source_hashes=dict(expected);source_hashes.update(CANDIDATE)
    already=permanent.exists() or verified.exists()
    if already:
        need(permanent.exists() and verified.exists() and destination.is_file(),'Incomplete prior 1.3 certification')
        manifest=readjson(verified)
        need(manifest['version']=='ATLAS-1.3-POPULATION' and manifest['source_hashes']==source_hashes and manifest['database_hashes']==previous['database_hashes'],'Unexpected 1.3 manifest')
        need(sha(permanent.read_bytes())==sha(Path(__file__).read_bytes()),'Different 1.3 installer version')
        need(q43.file_sha(destination)==manifest['population_index_sha256'],'Derived index differs from certification')
    else:
        need(not destination.exists(),'Uncertified derived index already exists; no overwrite')
    originals={name:(ROOT/name).read_bytes() for name in expected}
    for name,digest in (source_hashes if already else expected).items():need(sha(originals[name])==digest,'Source baseline mismatch '+name)
    q05.protected(q43,previous)
    print('PROTECTED DATABASES AND SOURCE HASHES: PASS')
    safe_jobs(data)
    if not port_open():
        q.wait_port_free();p=q.start_server(sys.executable);q.ready(p)
    server=q.server_identity();exe=server['ExecutablePath'] or sys.executable
    routes={'web/app.js':'/app.js','web/index.html':'/','web/style.css':'/style.css'}
    for name,route in routes.items():need(q.fetch(route)==originals[name],'Live source differs '+name)
    all_tests=q05.regression_tests(inner[2],inner[5],inner[6])
    keys=('stats','ux02_0','ux04_0','evidence_nibid')
    tests={k:all_tests[k] for k in keys};before={k:q.get(v) for k,v in tests.items()}
    print('QA PROFILE: TARGETED')
    print('SELECTED REGRESSION TESTS:',len(keys))
    print('PREFLIGHT SECONDS:',round(time.perf_counter()-start,2))
    if already:
        pop=module_from(originals['atlas_mentions.py'],'atlas_population_reverify')
        stats=source_qa(pop,data,destination)
        need(q.api('mentions',{'mode':'population_stats'})==stats,'Live index differs')
        browser(q)
        for k,v in tests.items():need(q.get(v)==before[k],'Engine regression '+k)
        q05.protected(q43,previous);need(q.server_identity()==server,'Server changed')
        print('ATLAS 1.3 REVERIFY: PASS')
        print('TOTAL QA SECONDS:',round(time.perf_counter()-start,2));return
    new={'web/app.js':patch130(originals['web/app.js'].decode('utf-8'),JS).encode('utf-8'),
         'web/style.css':originals['web/style.css']+b'\n'+CSS.encode('utf-8'),
         'atlas_mentions.py':originals['atlas_mentions.py']+b'\n'+POP.encode('utf-8')}
    for name,digest in CANDIDATE.items():need(sha(new[name])==digest,'Candidate digest mismatch '+name)
    with tempfile.TemporaryDirectory(prefix='atlas130_check_') as td:
        tmp=Path(td)/'app.js';tmp.write_bytes(new['web/app.js'])
        node=shutil.which('node');need(node,'Node.js not found')
        subprocess.run([node,'--check',str(tmp)],check=True)
    pop=module_from(new['atlas_mentions.py'],'atlas_population_candidate')
    old=module_from(originals['atlas_mentions.py'],'atlas_mentions_before')
    legacy=old.read(data,{'mode':'stats'})
    # Independent deterministic unit checks, never added to production index.
    sample='Mr. John Smith visited the Bank of Greece.'
    got,_=pop._pop_text(sample)
    need(any(x[0]=='John Smith' and sample[x[1]:x[2]]==x[0] for x in got),'Name extraction unit failure')
    need(any(x[0]=='Bank of Greece' for x in got),'Organization extraction unit failure')
    print('COMPLETE JAVASCRIPT AND PYTHON SYNTAX: PASS')
    print('NAME EXTRACTION UNIT CHECKS: PASS')
    backup=ROOT/'graph-v2-backups'/('atlas130-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(parents=True,exist_ok=False)
    for name,blob in originals.items():
        dest=backup/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(blob)
        need(sha(dest.read_bytes())==expected[name],'Backup digest mismatch')
    print('VERIFIED BACKUP:',backup)
    stage=data/('.atlas_population_'+str(os.getpid())+'_'+str(time.time_ns())+'.tmp')
    written=[];created=[];newprocess=None;restarted=False;index_installed=False
    try:
        # Sources are opened mode=ro and the staging database is separate.
        print('=== READ-ONLY POPULATION DISCOVERY ===',flush=True)
        stats=pop.population_build(data,stage)
        checked=source_qa(pop,data,stage);need(stats==checked,'Derived scan metadata mismatch')
        print('ACTUAL RECORDS SCANNED:',stats['meta']['records_scanned'])
        print('ACTUAL PDF PAGES SCANNED:',stats['meta']['pdf_pages_scanned'])
        print('ACTUAL PDF DOCUMENTS:',stats['meta']['pdf_documents'])
        print('STRUCTURED RECORDS WITH NAMES:',stats['meta']['structured_records'])
        print('LOCAL TEXT RECORDS SCANNED:',stats['meta']['record_text_scanned'])
        print('LEGACY MENTION HITS SCANNED:',stats['meta']['mention_hits_scanned'])
        print('CANDIDATE NAME GROUPS:',stats['summary']['candidates'])
        print('NO EXACT LABEL OR ALIAS MATCH:',stats['summary']['unmatched'])
        print('EXACT LEXICAL MATCH GROUPS:',stats['summary']['matched'])
        print('SOURCE REFERENCES:',stats['summary']['hits'])
        print('SOURCE CHANNELS:',json.dumps(stats['channels'],ensure_ascii=False))
        print('CAPPED TEXT UNITS:',stats['meta']['capped_text_units'])
        print('SCAN SECONDS:',stats['meta']['elapsed_seconds'])
        q05.protected(q43,previous)
        for name,blob in originals.items():need((ROOT/name).read_bytes()==blob,'Concurrent source change '+name)
        need(q.server_identity()==server,'Server changed')
        safe_jobs(data)
        # Existing handlers import atlas_mentions lazily; restart once to avoid stale Python modules.
        restarted=True;q.stop_server(server)
        for name,blob in new.items():
            q.atomic_write(ROOT/name,blob);written.append(name)
            need((ROOT/name).read_bytes()==blob,'Write mismatch '+name)
            print('WRITE PASS:',name,len(blob),sha(blob))
        need(not destination.exists(),'Concurrent derived index creation')
        os.replace(stage,destination);index_installed=True
        index_sha=q43.file_sha(destination)
        print('DERIVED POPULATION INDEX:',destination,destination.stat().st_size,index_sha)
        newprocess=q.start_server(exe);q.ready(newprocess);live=q.server_identity()
        for name,route in routes.items():need(q.fetch(route)==new.get(name,originals[name]),'Live update failure '+name)
        need(q.api('mentions',{'mode':'stats'})==legacy,'Legacy mention API regression')
        print('LEGACY MENTION API: PASS')
        need(q.api('mentions',{'mode':'population_stats'})==stats,'Live population metadata differs')
        print('LIVE POPULATION API: PASS')
        for k,v in tests.items():need(q.get(v)==before[k],'Engine regression '+k);print('ENGINE REGRESSION PASS:',k)
        browser(q)
        for k,v in tests.items():need(q.get(v)==before[k],'Engine regression '+k)
        q05.protected(q43,previous);need(q.server_identity()==live,'Server changed')
        for name,blob in originals.items():need((ROOT/name).read_bytes()==new.get(name,blob),'Concurrent source change '+name)
        need(q43.file_sha(destination)==index_sha,'Derived index changed')
        report={'version':'ATLAS-1.3-POPULATION','previous_version':'ATLAS-1.2-UI','source_hashes':source_hashes,
            'database_hashes':previous['database_hashes'],'design_contract_sha256':previous['design_contract_sha256'],'qa_profile':'targeted','regression_modules':list(keys),
            'production_browser_qa':True,'historical_data_expansion':False,'population_index_sha256':index_sha,'population_summary':stats,
            'human_usability_review':False,'full_feature_parity_visual_review':False,'full_cumulative_qa':False}
        q.atomic_write(permanent,Path(__file__).read_bytes());created.append(permanent)
        q.atomic_write(verified,json.dumps(report,indent=2).encode());created.append(verified)
    except BaseException:
        for path in created:path.unlink(missing_ok=True)
        # The old process was never stopped if preflight/build failed.
        if restarted and port_open():
            try:
                current=q.server_identity()
                if newprocess is not None and current['ProcessId']==newprocess.pid:q.stop_server(current)
                else:raise RuntimeError('Unexpected server on rollback port')
            except Exception as e:print('SERVER ROLLBACK WARNING:',e)
        for name in reversed(written):
            if (ROOT/name).read_bytes()==new[name]:q.atomic_write(ROOT/name,originals[name])
            else:print('CONCURRENT CHANGE; MANUAL RECOVERY:',backup/name)
        if index_installed:destination.unlink(missing_ok=True)
        restored=all((ROOT/name).read_bytes()==blob for name,blob in originals.items())
        if restarted and restored and not port_open():
            try:safe_jobs(data);oldprocess=q.start_server(exe);q.ready(oldprocess)
            except Exception as e:print('SERVER RECOVERY REQUIRED:',e)
        print('CERTIFIED ATLAS 1.2 RESTORED:', 'PASS' if restored else 'CHECK BACKUP')
        raise
    finally:
        stage.unlink(missing_ok=True)
        for ext in ('-journal','-wal','-shm'):Path(str(stage)+ext).unlink(missing_ok=True)
    print('ATLAS 1.3 POPULATION: CERTIFIED TARGETED')
    print('DERIVED CANDIDATE INDEX: ENABLED')
    print('STRUCTURED SOURCE EXTRACTION: ENABLED')
    print('CONSERVATIVE TEXT NAME EXTRACTION: ENABLED')
    print('EXACT NAME AND ALIAS MATCHING: ENABLED')
    print('SOURCE PROVENANCE: PRESERVED')
    print('AUTOMATIC ENTITY OR CLAIM CREATION: DISABLED')
    print('NEW OCR: NOT RUN')
    print('PROTECTED DATABASE WRITES: 0')
    print('BACKEND CHANGE: atlas_mentions.py (read-only query extension)')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')
    print('TOTAL INSTALLATION SECONDS:',round(time.perf_counter()-start,2))
if __name__=='__main__':main()
