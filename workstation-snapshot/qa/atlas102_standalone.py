QA101='21cdf9ae83ad19d17f75610ae92454e3c1a060ee3c16a18e7b421684cca7688f'
EXPECTED={'web/app.js': 'd267094588b9ac2cfb2642861a8142fbba75527b747727091685e3c4e79289d1', 'web/style.css': 'd175ada1441cff8202bbc8195f10d88d3941e9ec1ca1b82cef2ad66372fd33b4', 'web/index.html': '0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8', 'atlas.py': '5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62', 'atlas_knowledge.py': '66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7'}
CANDIDATE={'web/app.js': '6f9f25d782299c9532851bfc745081640df24cb4d750812748ac49ac53998daa', 'web/style.css': '747973bd109e467555ec4d6fc1c181ac80320dfa7dac865493a7e4dff6b7a2f1'}
JS="/* ATLAS 1.2 — coordinated evidence, temporal scope and strict comparison */\nfunction a3Scope(s){\n    const f=E('form',null,'a3-scope');f.setAttribute('aria-label','Ιστορικό εύρος');\n    const y=E('input');y.type='text';y.inputMode='numeric';y.maxLength=4;y.pattern='[0-9]{4}';y.placeholder='Όλα τα έτη';y.value=s.year;y.setAttribute('aria-label','Ιστορικό έτος');\n    const subject=options([['','Όλες οι θεματικές'],...Object.entries(cats)],'Ιστορική θεματική');subject.value=s.facet;\n    const apply=E('button','Εφαρμογή','a3-scope-apply');apply.type='submit';\n    const reset=B('Επαναφορά',()=>move({year:'',facet:'',offset:0}),'a3-scope-reset');reset.disabled=!s.year&&!s.facet;\n    f.append(E('span','Χρονικό εύρος','a3-field-label'),y,subject,apply,reset);\n    f.addEventListener('submit',e=>{e.preventDefault();const yr=y.value.trim();if(yr&&!/^\\d{4}$/.test(yr)){y.reportValidity();return}return move({year:yr,facet:subject.value,offset:0})});\n    return f\n}\nfunction a3OpenRaw(){\n    if(S.get().page!=='entity')return;\n    a1SetRail(true);\n    const panel=a1Rail.querySelector('.a1-raw-panel');if(panel)panel.open=true;\n    rawQuery.focus();rawQuery.scrollIntoView({block:'nearest'});\n}\nfunction a3LibraryFor(digest){\n    if(!/^[a-f0-9]{64}$/.test(digest||''))throw Error('Μη έγκυρο SHA-256');\n    return move({page:'library',entity:null,kind:'',q:digest,facet:'',offset:0})\n}\nfunction a3Fields(entries){\n    const dl=E('dl',null,'a3-fields');\n    for(const [k,v] of entries)dl.append(E('dt',k),E('dd',v==null||v===''?'Άγνωστο':String(v)));\n    return dl\n}\nfunction a3SourceLinks(records){\n    const div=E('div',null,'a3-source-links');\n    const pages=new Map();\n    for(const p of records||[]){\n        if(!/^[a-f0-9]{64}$/.test(p.sha256||''))continue;\n        if(!pages.has(p.sha256))pages.set(p.sha256,[]);\n        if(Number.isInteger(p.page))pages.get(p.sha256).push(p.page);\n    }\n    for(const [sha,nums] of pages){\n        const row=E('section',null,'a3-source-link');\n        row.append(E('small','SHA-256: '+sha),E('p',nums.length?'Φυσικές σελίδες: '+[...new Set(nums)].join(', '):'Αρχείο'));\n        const b=B('Ταυτότητα αρχείου στη βιβλιοθήκη',()=>a3LibraryFor(sha),'a3-source-library');b.dataset.sha=sha;row.append(b);div.append(row)\n    }\n    return div\n}\nfunction a3Citation(r,s){\n    if(s.raw)return ['Πρωτογενής αναφορά',r.entityLabel||'', 'Φυσική σελίδα '+r.page,'PDF SHA-256: '+r.sha256,'Text SHA-256: '+r.body_hash,r.snippet||'','Αναφορά κειμένου — όχι ιστορικός ισχυρισμός'].join('\\n');\n    return [claimText(r),r.predicate,describe(r),r.summary||r.literal||'',r.collection||'',r.locator||'Άγνωστος εντοπιστής',r.url||'',...['value','amount','share_percent'].filter(k=>r[k]!=null).map(k=>k+': '+r[k]+(k==='share_percent'?'%':' '+(r.unit||'Άγνωστη μονάδα'))),'Claim ID: '+r.id,'Καταχώριση, όχι αυτόματη ιστορική επαλήθευση'].filter(Boolean).join('\\n')\n}\nfunction a3Inspect(d,s){\n    if(!a1Enabled())return;\n    const r=s.raw||d?.rows?.find(x=>x.id===s.selected);\n    if(!r){\n        if(s.page==='entity'){\n            inspector.replaceChildren(E('h3','Τεκμήριο'),E('p','Επίλεξε μια καταχώριση ή αναζήτησε το κείμενο σε πρωτογενείς πηγές.'),B('Αναζήτηση στις πηγές της οντότητας',a3OpenRaw,'a3-raw-open'));\n        }\n        return\n    }\n    // Move the existing native actions, rather than recreating the pin/reopen/page logic.\n    const native=[...inspector.children].filter(n=>n.tagName==='BUTTON'||n.tagName==='A');\n    const pins=native.filter(n=>n.matches('.ux05-pin-claim,.ux01-pin'));\n    const actions=native.filter(n=>!pins.includes(n));\n    for(const n of actions)if(n.tagName==='BUTTON'&&n.textContent.startsWith('Φυσική σελίδα '))n.classList.add('a3-open-page');\n    const top=E('div',null,'a3-inspect-title'),type=E('small',s.raw?'Πρωτογενής αναφορά':'Ιστορική καταχώριση');\n    top.append(type,E('h3',s.raw?'Φυσική σελίδα '+r.page:claimText(r)));\n    const main=E('section',null,'a3-inspect-main');\n    if(s.raw){\n        main.append(E('blockquote',r.snippet||''),E('p','Αντιστοίχιση κειμένου, όχι απόδειξη σχέσης ή δημιουργία ισχυρισμού.','a1-notice'),a3Fields([['Οντότητα αναζήτησης',r.entityLabel||r.entity_label],['Αρχείο SHA-256',r.sha256],['Κείμενο SHA-256',r.body_hash]]))\n    }else{\n        const review=E('span',ui88Reviews[r.decision]||r.decision||'Μη αξιολογημένο','a3-review');review.dataset.decision=r.decision||'unknown';top.append(review);\n        main.append(E('p',r.predicate),a3Fields([['Ημερομηνία',r.date],...(r.end_date?[['Έως',r.end_date]]:[]),['Κατάσταση',r.status],['Αξιολόγηση',r.decision]]));\n        const values=[['Ποσοστό',r.share_percent==null?null:String(r.share_percent)+'%'],['Τιμή',r.value],['Ποσό',r.amount]].filter(x=>x[1]!=null);\n        if(values.length)main.append(a3Fields([...values,['Μονάδα',r.unit]]));\n        if(r.polarity===-1)main.append(E('p','Αρνητικός ισχυρισμός','a1-notice'));\n        if(r.summary||r.literal)main.append(E('blockquote',r.summary||r.literal));\n        main.append(a3Fields([['Συλλογή',r.collection],['Εντοπιστής',r.locator],['Claim ID',r.id]]))\n    }\n    const source=E('section',null,'a3-inspect-sources');source.append(E('h4','Προέλευση και πρωτότυπο'));\n    if(actions.length)source.append(...actions);else source.append(E('p','Δεν υπάρχει διαθέσιμη σύνδεση προς πρωτότυπο σε αυτή την καταχώριση.'));\n    source.append(a3SourceLinks(s.raw?[r]:r.pages));\n    const tools=E('div',null,'a3-inspect-actions');\n    const copy=B('Αντιγραφή παραπομπής',async()=>{await navigator.clipboard.writeText(a3Citation(r,s));copy.textContent='Αντιγράφηκε'},'a3-copy-citation');\n    tools.append(...pins,copy);\n    if(s.page==='entity')tools.append(B('Αναζήτηση άλλων σελίδων',a3OpenRaw,'a3-raw-open'));\n    const raw=E('details',null,'a3-exact-record');raw.append(E('summary','Ακριβή δεδομένα καταχώρισης'),E('pre',JSON.stringify(r,null,2)));\n    inspector.replaceChildren(E('h3','Τεκμήριο'),top,main,tools,source,raw)\n}\nasync function a3RawSearch(){\n    const s=S.get(),n=cached?.data?.node;\n    if(!n||s.page!=='entity'||s.world!=='historical')return;\n    const token=++rawTicket,phrase=rawQuery.value.trim(),live=()=>token===rawTicket&&S.get().entity===s.entity&&S.get().page==='entity'&&dialog.open;\n    rawOut.dataset.ready='false';rawOut.replaceChildren(E('p','Αναζήτηση…'));\n    if(!phrase){rawOut.replaceChildren(E('p','Πληκτρολόγησε φράση.'));rawOut.dataset.ready='true';return}\n    try{\n        const d=await req({mode:'primary_evidence_discovery',id:s.entity,q:phrase});\n        if(!live())return;\n        rawOut.replaceChildren(E('p',d.total+' σελίδες · έως 25 αποτελέσματα. Αναζήτηση κειμένου χωρίς χρονικό φίλτρο.'));\n        rawOut.dataset.total=String(d.total);\n        for(const r of d.rows){\n            const b=B('',()=>{S.raw({...r,definition:d.definition,entityLabel:n.label});return render()},'ux01-raw-result a3-raw-result');\n            b.dataset.sha256=r.sha256;b.dataset.page=String(r.page);b.dataset.bodyHash=r.body_hash;\n            b.append(E('strong','Φυσική σελίδα '+r.page),E('span',r.snippet||''),E('small','SHA-256: '+r.sha256));rawOut.append(b);\n        }\n        if(!d.rows.length)rawOut.append(E('p','Δεν βρέθηκε αντιστοίχιση στο διαθέσιμο κείμενο.'));\n        rawOut.dataset.ready='true'\n    }catch(e){if(live()){rawOut.replaceChildren(E('p','Αδυναμία αναζήτησης: '+String(e.message||e)),B('Επανάληψη',a3RawSearch));rawOut.dataset.ready='error'}}\n}\nconst a3Pairs=new Map();\nfunction a3RememberPair(world,a,b){\n    for(const [x,y] of [[a,b],[b,a]]){a3Pairs.set(world+'|'+x,y);if(a3Pairs.size>48)a3Pairs.delete(a3Pairs.keys().next().value)}\n    ux04Peers.set(world,b)\n}\nfunction a3ComparePanel(host,d,s){\n    const box=E('section',null,'ux04-panel ux04-comparison a3-comparison');\n    const out=E('div',null,'ux04-comparison-output');\n    box.dataset.ready='false';\n    const top=E('div',null,'a3-compare-heading');top.append(E('h3','Σύγκριση οντοτήτων'),E('p','Κοινό χρονικό εύρος: '+(s.year||'όλες οι χρονολογίες')));\n    const form=E('form',null,'a3-peer-form'),input=E('input');input.className='ux04-peer-query';input.type='search';input.placeholder='Όνομα δεύτερης οντότητας';input.setAttribute('aria-label','Αναζήτηση δεύτερης οντότητας');\n    const submit=E('button','Αναζήτηση','ux04-peer-search');submit.type='submit';form.append(input,submit);\n    const matches=E('div',null,'ux04-peer-results');matches.setAttribute('role','status');\n    let serial=0;\n    const live=()=>box.isConnected&&dialog.open;\n    const choosePeer=n=>{a3RememberPair(s.world,s.entity,n.id);return render()};\n    form.addEventListener('submit',async e=>{\n        e.preventDefault();const q=input.value.trim(),token=++serial;\n        if(!q){matches.replaceChildren();return}\n        matches.replaceChildren(E('p','Αναζήτηση…'));\n        try{\n            const data=await req({mode:'search',q,offset:0});if(!live()||serial!==token)return;\n            matches.replaceChildren();for(const n of data.rows.filter(n=>n.id!==s.entity)){\n                const b=B('',()=>choosePeer(n),'ux04-peer');b.dataset.entityId=n.id;b.append(E('strong',n.label),E('small',a1KindLabel(n)));matches.append(b)\n            }\n            if(!matches.children.length)matches.append(E('p','Δεν βρέθηκε διαφορετική οντότητα.'));\n        }catch(e){if(live()&&serial===token)matches.replaceChildren(E('p',String(e.message||e)))}\n    });\n    const quick=E('div',null,'a3-quick-peers');for(const n of a1Recent().filter(n=>n.id!==s.entity)){\n        const b=B(n.label,()=>choosePeer(n),'a3-quick-peer');b.dataset.entityId=n.id;quick.append(b)\n    }\n    box.append(top,form,matches);if(quick.children.length)box.append(quick);box.append(out);host.append(box);\n    let peer=ux04Peers.get(s.world);\n    if(peer===s.entity)peer=a3Pairs.get(s.world+'|'+s.entity)||null;\n    if(!peer||peer===s.entity){out.append(E('p','Επίλεξε τη δεύτερη οντότητα για να δεις συγκρίσιμες καταγραφές.','a1-empty'));box.dataset.ready='empty';return}\n    a3RememberPair(s.world,s.entity,peer);\n    const clear=B('Κατάργηση σύγκρισης',()=>{a3Pairs.delete(s.world+'|'+s.entity);if(a3Pairs.get(s.world+'|'+peer)===s.entity)a3Pairs.delete(s.world+'|'+peer);ux04Peers.delete(s.world);return render()},'a3-clear-peer');top.append(clear);\n    const names={assets:'Ενεργητικό',equity:'Ίδια κεφάλαια',disbursements:'Ετήσιες εκταμιεύσεις',capital:'Ονομαστικό κεφάλαιο'};\n    const reasons={missing_observation:'Λείπει παρατήρηση',different_metric:'Διαφορετικό μέγεθος',different_date:'Διαφορετική ημερομηνία',different_original_definition:'Διαφορετικός αρχικός ορισμός',different_value_field:'Διαφορετικό πεδίο τιμής',additional_endpoint_scope:'Πρόσθετη οντότητα στην περίμετρο',different_dimensions:'Διαφορετικές διαστάσεις',incomplete_dimensions:'Ελλιπείς διαστάσεις',blocked_or_conflicting:'Αμφισβητούμενη ή αντικρουόμενη τιμή',missing_numeric_value:'Απουσία αριθμητικής τιμής'};\n    let started=false;\n    async function compare(){\n        if(started)return;started=true;box.dataset.ready='false';out.replaceChildren(E('p','Ανάκτηση συγκριτικών δεδομένων…'));\n        try{\n            const v=await req({mode:'ux04_compare',id:s.entity,other:peer,year:s.year});if(!live())return;\n            if(v.a.id!==s.entity||v.b.id!==peer||v.year!==s.year)throw Error('Ασυμφωνία πλαισίου σύγκρισης');\n            const entities=E('div',null,'a3-compare-entities');\n            for(const n of [v.a,v.b]){const e=E('section');e.dataset.entityId=n.id;e.append(E('small',a1KindLabel(n)),E('h3',n.label));entities.append(e)}\n            const grid=E('div',null,'a3-metric-grid');\n            const select=(x,n,other)=>{a3RememberPair(s.world,n.id,other.id);S.restoreClaim({entity:n.id,page:'entity',facet:x.category,offset:x.offset},x.record.id);ui87Memory.set(JSON.stringify(h50Scope(S.get())),{group:'compare',tool:'compare'});a1SetRail(true);return render()};\n            const cell=(x,n,other,side)=>{\n                const c=E('div',null,'a3-compare-cell');c.dataset.side=side;c.dataset.entityId=n.id;c.append(E('small',n.label));\n                if(!x){c.append(E('strong','Άγνωστο'));c.dataset.available='false';return c}\n                const r=x.record;c.dataset.available=String(x.value!=null);c.dataset.claimId=r.id;\n                c.append(E('strong',x.value??'Μη υπολογίσιμο'),a3Fields([['Ημερομηνία',r.day],['Μονάδα',r.scope.unit],['Νόμισμα',r.scope.currency],['Περίμετρος',r.scope.perimeter],['Βάση τιμών',r.scope.price_basis],['Λογιστική βάση',r.scope.accounting_basis],['Αρχικός ορισμός',r.metric],['Αξιολόγηση',r.decision]]));\n                const b=B('Ακριβές τεκμήριο',()=>select(x,n,other),'a3-compare-evidence');b.dataset.claimId=r.id;c.append(b);return c\n            };\n            for(const m of v.metrics){\n                const row=E('article',null,'a3-comparison-metric');row.dataset.metric=m.key;row.dataset.comparable=String(m.comparison.comparable);\n                const head=E('div',null,'a3-metric-heading');head.append(E('h4',names[m.key]||m.key),E('span',m.comparison.comparable?'Συμβατό στο μοντέλο':'Μη συγκρίσιμο','a3-compatibility'));\n                const columns=E('div',null,'a3-metric-columns');columns.append(cell(m.a,v.a,v.b,'a'),cell(m.b,v.b,v.a,'b'));\n                const note=E('div',null,'a3-comparison-reason');\n                if(m.comparison.comparable){note.dataset.delta=String(m.comparison.delta);note.append(E('strong','Β − Α: '+m.comparison.delta+' '+m.a.record.scope.unit))}\n                else for(const reason of m.comparison.reasons){const p=E('small',reasons[reason]||reason);p.dataset.reason=reason;note.append(p)}\n                row.append(head,columns,note);grid.append(row)\n            }\n            const details=E('details',null,'a3-exact-comparison');details.append(E('summary','Ακριβής απόκριση σύγκρισης'),E('pre',JSON.stringify(v,null,2)));\n            out.replaceChildren(entities,E('p',v.comparable_metrics+' από '+v.metrics.length+' μεγέθη συμβατά. Χωρίς μετατροπή νομισμάτων ή συμπλήρωση αγνώστων με μηδέν.'),grid,details);\n            box.dataset.fingerprint=v.fingerprint;box.dataset.ready='true'\n        }catch(e){if(live()){started=false;out.replaceChildren(E('p',String(e.message||e)),B('Επανάληψη',compare));box.dataset.ready='error'}}\n    }\n    // Run only for the selected comparison task, not every research desk visit.\n    box.a3Activate=compare;\n}\n"
CSS='/* ATLAS 1.2 — coordinated evidence / comparison */\n.atlas1 .a3-scope{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:14px;padding:12px;background:var(--a-paper);border:1px solid var(--a-line);border-radius:6px}\n.atlas1 .a3-field-label{font-size:12px;color:var(--a-muted);font-weight:600}\n.atlas1 .a3-scope input{width:128px;max-width:100%;font-variant-numeric:tabular-nums}\n.atlas1 .a3-scope select{max-width:100%;flex:1 1 155px}\n.atlas1 .a3-scope-apply{background:var(--a-accent);color:#fff;border-color:var(--a-accent)}\n.atlas1 .a3-scope-apply:hover{background:#12473c;color:#fff}\n.atlas1 .a3-inspect-title{padding:10px 0 12px;border-bottom:1px solid var(--a-line);overflow-wrap:anywhere}\n.atlas1 .a1-rail .ux01-inspector .a3-inspect-title h3{display:block;font:22px/1.2 Georgia,serif;margin:8px 0}\n.atlas1 .a3-review{display:inline-block;padding:4px 8px;border:1px solid var(--a-line);font-size:12px;border-radius:4px;background:#f4eedf;color:#71512c}\n.atlas1 .a3-review[data-decision=accepted]{color:var(--a-accent);background:#e5ece3}\n.atlas1 .a3-inspect-main>blockquote{margin:12px 0;padding:12px;border-left:3px solid var(--a-line);background:#f5f6ef;overflow-wrap:anywhere}\n.atlas1 .a3-fields{display:grid;grid-template-columns:minmax(0,1fr);margin:10px 0;gap:2px;overflow-wrap:anywhere}\n.atlas1 .a3-fields dt{font-size:11px;font-weight:600;color:var(--a-muted);margin-top:7px}\n.atlas1 .a3-fields dd{font-size:13px;margin:0;padding:0 0 5px}\n.atlas1 .a3-inspect-sources,.atlas1 .a3-exact-record{border-top:1px solid var(--a-line);margin-top:15px;padding-top:12px}\n.atlas1 .a3-inspect-actions{display:grid;gap:6px}\n.atlas1 .a3-inspect-actions .ux05-pin-claim,.atlas1 .a3-inspect-actions .ux01-pin{background:var(--a-accent);color:white;border-color:var(--a-accent)}\n.atlas1 .a3-inspect-sources>a,.atlas1 .a3-inspect-sources>button{display:block;margin-bottom:7px;overflow-wrap:anywhere}\n.atlas1 .a3-source-link{padding:10px 0;margin-top:7px;border-top:1px solid var(--a-line);overflow-wrap:anywhere}\n.atlas1 .a3-source-link small{display:block;font-size:11px}\n.atlas1 .a3-exact-record pre,.atlas1 .a3-exact-comparison pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:11px;max-height:300px;overflow:auto;background:#f5f6ef;padding:10px}\n.atlas1 .a1-raw-panel>.ux01-raw>h3{display:none}\n.atlas1 .ux01-raw input{width:100%;margin-bottom:6px}\n.atlas1 .a3-raw-result{display:flex;flex-direction:column;align-items:flex-start;gap:6px;text-align:left;width:100%;padding:10px;margin:6px 0;overflow-wrap:anywhere}\n.atlas1 .a3-raw-result span{font-size:13px}\n.atlas1 .a3-raw-result small{font-size:10px;overflow-wrap:anywhere}\n.atlas1 .a3-comparison{border:1px solid var(--a-line);border-radius:8px;background:var(--a-paper);padding:18px}\n.atlas1 .a3-compare-heading{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:12px}\n.atlas1 .a3-compare-heading h3{font-size:24px;margin:0}\n.atlas1 .a3-compare-heading p{font-size:12px;color:var(--a-muted);margin:0}\n.atlas1 .a3-peer-form{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}\n.atlas1 .a3-peer-form input{width:100%}\n.atlas1 .a3-comparison .ux04-peer-results{display:flex;flex-direction:column;gap:5px;margin:10px 0;max-height:280px;overflow:auto}\n.atlas1 .a3-comparison .ux04-peer{width:100%;text-align:left}\n.atlas1 .a3-comparison .ux04-peer strong,.atlas1 .a3-comparison .ux04-peer small{display:block;overflow-wrap:anywhere}\n.atlas1 .a3-quick-peers{display:flex;flex-wrap:wrap;gap:5px;margin:10px 0}\n.atlas1 .a3-quick-peer{font-size:12px;min-height:33px;padding:6px 10px}\n.atlas1 .a3-compare-entities,.atlas1 .a3-metric-columns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}\n.atlas1 .a3-compare-entities>section{border:1px solid var(--a-line);border-radius:5px;background:#eef3eb;padding:14px}\n.atlas1 .a3-compare-entities>section:nth-child(2){background:#f1eee4}\n.atlas1 .a3-compare-entities h3{font:21px/1.2 Georgia,serif;overflow-wrap:anywhere;margin:5px 0}\n.atlas1 .a3-metric-grid{display:grid;gap:12px;margin:16px 0}\n.atlas1 .a3-comparison-metric{border:1px solid var(--a-line);border-radius:6px;overflow:hidden;padding:0}\n.atlas1 .a3-metric-heading{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:7px;padding:12px 14px;background:#f3f5ef;border-bottom:1px solid var(--a-line)}\n.atlas1 .a3-metric-heading h4{margin:0;font:18px Georgia,serif}\n.atlas1 .a3-compatibility{font-size:12px;padding:3px 7px;background:#f6eedb;color:#775329;border-radius:4px}\n.atlas1 .a3-comparison-metric[data-comparable=true] .a3-compatibility{background:#e1ece0;color:var(--a-accent)}\n.atlas1 .a3-metric-columns{gap:0}\n.atlas1 .a3-compare-cell{padding:12px 14px;border-right:1px solid var(--a-line);overflow-wrap:anywhere}\n.atlas1 .a3-compare-cell:last-child{border:0}\n.atlas1 .a3-compare-cell>strong{display:block;font:28px/1.2 Georgia,serif;color:var(--a-accent);margin:6px 0}\n.atlas1 .a3-compare-cell[data-available=false]>strong{font-size:20px;color:var(--a-muted)}\n.atlas1 .a3-compare-cell .a3-fields{grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:4px 8px}\n.atlas1 .a3-compare-cell .a3-fields dt,.atlas1 .a3-compare-cell .a3-fields dd{margin:0;padding:2px 0}\n.atlas1 .a3-comparison-reason{padding:12px;background:#f8f6ee;border-top:1px solid var(--a-line);overflow-wrap:anywhere}\n.atlas1 .a3-comparison-reason small{display:block}\n.atlas1 .a3-comparison-metric[data-comparable=true] .a3-comparison-reason{color:var(--a-accent);background:#eef3eb}\n.atlas1 .a3-compare-evidence{width:100%;text-align:left}\n.atlas1 .a3-skip{position:fixed;top:-150px;left:8px;z-index:90}\n.atlas1 .a3-skip:focus-visible{top:8px}\nbody:has(dialog.atlas1[open]) dialog.a44-viewer{max-width:min(96vw,1500px);max-height:96dvh;border:1px solid #d6ded5;background:#fffefa;color:#1d302d}\n@media(max-width:900px){.atlas1 .a3-compare-cell .a3-fields{grid-template-columns:minmax(0,1fr)}}\n@media(max-width:540px){.atlas1 .a3-scope .a3-field-label{width:100%}.atlas1 .a3-scope select{flex:1 1 120px}.atlas1 .a3-comparison{padding:10px}.atlas1 .a3-compare-entities>section,.atlas1 .a3-compare-cell{padding:10px}.atlas1 .a3-compare-entities h3{font-size:17px}.atlas1 .a3-compare-cell>strong{font-size:21px}.atlas1 .a3-compare-cell .a3-fields dd{font-size:12px}.atlas1 .a3-compare-evidence{font-size:12px;padding:7px}.atlas1 .a3-compare-heading h3{font-size:20px}}\n'
def patch102(s,block):
    def one(a,b):
        nonlocal s
        need(s.count(a)==1,'Patch anchor mismatch: '+a[:110])
        s=s.replace(a,b,1)
    one('function a1Canvas(d,s){',block+'\nfunction a1Canvas(d,s){')
    one(' function ux04Comparison(host,d,s){\n\n    const box=', ' function ux04Comparison(host,d,s){\n    if(a1Enabled())return a3ComparePanel(host,d,s);\n\n    const box=')
    one("        if(chosen?.node.tagName==='DETAILS')\n            chosen.node.open=true;", "        if(chosen?.node.tagName==='DETAILS')\n            chosen.node.open=true;\n        if(a1Enabled()){for(const p of panes)if(p.node.dataset.ui87Visible==='1'&&p.node.a3Activate)p.node.a3Activate();}")
    one(' async function searchRaw(){\n\n    const s=S.get();',' async function searchRaw(){\n    if(a1Enabled())return a3RawSearch();\n\n    const s=S.get();')
    one("    inspect(null);\n\n    dialog.dataset.ready='true';","    inspect(null);\n    if(a1Enabled())a3Inspect(null,S.get());\n\n    dialog.dataset.ready='true';")
    one("        dialog.dataset.ready='true';\n\n        dialog.dataset.total=String(d.total);","        if(a1Enabled()&&s.page==='entity')a3Inspect(d,s);\n        dialog.dataset.ready='true';\n\n        dialog.dataset.total=String(d.total);")
    one("    hero.append(actions);return hero;","    hero.append(a3Scope(s),actions);return hero;")
    one("    actions.append(B('Σύγκριση',a1Compare),B('Τεκμήρια',()=>a1SetRail(true)),","    actions.append(B('Σύγκριση',a1Compare),B('Πρωτογενείς πηγές',a3OpenRaw),B('Τεκμήρια',()=>a1SetRail(true)),")
    one("    dialog.replaceChildren(header,grid);","    const skip=B('Μετάβαση στο περιεχόμενο',()=>{body.focus({preventScroll:true});body.scrollIntoView({block:'start'})},'a3-skip');\n    dialog.replaceChildren(skip,header,grid);")
    one("    const rawPanel=E('details',null,'a1-raw-panel');rawPanel.append(E('summary','Αναζήτηση πρωτογενών σελίδων'),raw);right.append(rawPanel);","    const rawPanel=E('details',null,'a1-raw-panel');rawPanel.append(E('summary','Αναζήτηση πρωτογενών σελίδων'),raw);right.append(rawPanel);\n    rawQuery.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();searchRaw()}});")
    one("    grid.append(list,detail);body.append(heading,tools,grid);a1Pager(d,s,60);dialog.dataset.ready='true';","    grid.append(list,detail);body.append(heading,tools,grid);a1Pager(d,s,60);dialog.dataset.ready='true';\n    if(/^[a-f0-9]{64}$/.test(s.q)){const r=d.rows.find(x=>x.sha256===s.q);const row=[...list.children].find(x=>x.dataset.sha===s.q);if(r&&row)await select(r,row);}")
    return s
def browser(q):
    def run(c):
        def js(s):return json.dumps(s,ensure_ascii=False)
        def w(e,l):q.wait(c,e,l,timeout=45)
        def click(s):q.click(c,s)
        def ready(page,mode=None):
            expr="document.querySelector('dialog.atlas1')?.dataset.ready==='true'&&AGUX.state().page==="+js(page)
            if mode:expr+="&&AGUX.state().mode==="+js(mode)
            w(expr,'WORKSPACE '+page+' '+str(mode or ''))
        def viewport(width):
            c.call('Emulation.setDeviceMetricsOverride',{'width':width,'height':900,'deviceScaleFactor':1,'mobile':False})
            w('innerWidth==='+str(width),'VIEWPORT '+str(width))
            dims=c.ev("(()=>{const d=document.querySelector('dialog.atlas1');return {window:innerWidth,scroll:d.scrollWidth,body:d.querySelector('.a1-body').getBoundingClientRect().width}})()")
            need(dims['scroll']<=width+2 and dims['body']>0,'Workspace horizontal overflow '+str(dims))
        def val(sel,v,event='input'):
            need(c.ev("(()=>{const e=document.querySelector("+js(sel)+");if(!e)return false;e.value="+js(v)+";e.dispatchEvent(new Event("+js(event)+",{bubbles:true}));return true})()"),'Control missing '+sel)
        nid=q.NIBID
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'});ready('home');viewport(1440)
        c.ev("(()=>{const f=document.querySelector('.a1-homehero form');f.querySelector('input').value='NIBID';f.requestSubmit();return true})()")
        ready('directory');click('.a1-body .a1-row[data-entity-id="'+nid+'"]');ready('entity','profile')
        p=q.get({'mode':'ux02_context','id':nid,'year':'','category':'','offset':0})
        need(c.ev("[...document.querySelectorAll('.a1-profile .a1-record')].map(e=>e.dataset.claimId)")==[x['id'] for x in p['rows']],'Profile records differ')
        click('.a1-profile .a1-record');ready('entity','profile')
        initial=c.ev('AGUX.state()');cid=initial['selected']
        record=next(r for r in p['rows'] if r['id']==cid)
        need(c.ev("JSON.parse(document.querySelector('.a3-exact-record pre').textContent)")==record,'Inspector record differs from API')
        need(c.ev("!!document.querySelector('.a3-copy-citation')&&!!document.querySelector('.ux05-pin-claim')"),'Evidence actions missing')
        click('.ux05-pin-claim')
        w("(async()=>{const d=await AGUX.folderSnapshot('historical');return d.pins.some(x=>x.active&&x.item.record?.id==="+js(cid)+")})()",'EXACT CLAIM PIN')
        val('.a3-scope input','1974');click('.a3-scope-apply');ready('entity','profile')
        need(c.ev('AGUX.state().year')=='1974' and c.ev('AGUX.state().selected') is None,'New period retained stale claim')
        year=q.get({'mode':'ux02_context','id':nid,'year':'1974','category':'','offset':0})
        need(c.ev("[...document.querySelectorAll('.a1-profile .a1-record')].map(e=>e.dataset.claimId)")==[x['id'] for x in year['rows']],'Year scoped records differ')
        click('.ux01-back');ready('entity','profile');need(c.ev('AGUX.state()')==initial,'Back did not restore exact context')
        print('VISIBLE TEMPORAL SCOPE, EXACT INSPECTOR AND BACK: PASS')
        # Real document discovery; the search is deliberately not represented as a historical relationship.
        click('.a3-inspect-actions .a3-raw-open')
        val('.ux01-raw input','NIBID')
        click('.ux01-raw-search')
        w("document.querySelector('.ux01-raw-results').dataset.ready==='true'&&!!document.querySelector('.ux01-raw-result')",'REAL PRIMARY SOURCE SEARCH')
        raw=q.get({'mode':'primary_evidence_discovery','id':nid,'q':'NIBID'})
        need(c.ev("[...document.querySelectorAll('.ux01-raw-result')].map(x=>[x.dataset.sha256,Number(x.dataset.page),x.dataset.bodyHash])")==[[x['sha256'],x['page'],x['body_hash']] for x in raw['rows']],'Raw search page identity mismatch')
        click('.ux01-raw-result');ready('entity','profile')
        state=c.ev('AGUX.state()');r=raw['rows'][0];digest=r['sha256']
        need(state['selected'] is None and all(state['raw'][k]==r[k] for k in ('sha256','page','body_hash')),'Raw selection created claim or wrong page')
        need(c.ev("JSON.parse(document.querySelector('.a3-exact-record pre').textContent)")==state['raw'],'Exact raw inspector differs')
        click('.ux01-pin')
        w("(async()=>{const d=await AGUX.folderSnapshot('historical');return d.pins.some(x=>x.active&&x.item.kind==='raw'&&x.item.raw.sha256==="+js(digest)+"&&x.item.raw.page==="+str(r['page'])+"&&x.item.raw.body_hash==="+js(r['body_hash'])+")})()",'SOURCE ONLY PIN')
        click('.a3-open-page')
        w("document.querySelector('dialog.a44-viewer')?.dataset.ready==='true'&&document.querySelector('dialog.a44-viewer').dataset.imageVerified==='true'",'VERIFIED ORIGINAL PDF PAGE')
        need(c.ev("document.querySelector('dialog.a44-viewer').dataset.sha256")==digest and c.ev("Number(document.querySelector('dialog.a44-viewer').dataset.page)")==r['page'],'Viewer page mismatch')
        click('.a44-close');need(c.ev('AGUX.state()')==state,'Viewer changed context')
        click('.a3-source-library[data-sha="'+digest+'"]');ready('library')
        lib=q.api('library',{'q':digest,'offset':0})
        need(c.ev("[...document.querySelectorAll('.a1-library-row')].map(x=>x.dataset.sha)")==[x['sha256'] for x in lib['rows']],'Exact source library search mismatch')
        if any(x['sha256']==digest for x in lib['rows']):
            w("document.querySelector('.a2-library-detail')?.dataset.ready==='true'",'EXACT SOURCE OBJECT AUTO SELECTION')
            need(c.ev("JSON.parse(document.querySelector('.a2-source-json').textContent)")==q.api('object',{'sha':digest}),'Exact library metadata differs')
        else:print('Source has no matching library object: explicit empty result verified')
        click('.ux01-back');ready('entity','profile');need(c.ev('AGUX.state()')==state,'Library back did not restore raw selection')
        print('RAW SEARCH, SOURCE PIN, VERIFIED PDF AND LIBRARY ROUNDTRIP: PASS')
        viewport(390);viewport(1440)
        click('.a1-close-evidence')
        val('.a3-scope input','1974');click('.a3-scope-apply');ready('entity','profile')
        click('[data-a1-route=compare]');ready('entity','desk')
        other='src:1c82da1f308bd69c8ff8ab8277a2e792d599327db22af5712bfddc9f116b6b04'
        expected=q.get({'mode':'ux04_compare','id':nid,'other':other,'year':'1974'})
        need(expected['fingerprint']=='e24503bc44236fb9fcc256f8619461b443582e82945f7c445ae843abacafbc8b','Certified comparison fingerprint drift')
        val('.ux04-peer-query',expected['b']['label']);click('.ux04-peer-search')
        w("!!document.querySelector("+js('.ux04-peer[data-entity-id="'+other+'"]')+")",'REAL SECOND ENTITY SEARCH')
        click('.ux04-peer[data-entity-id="'+other+'"]');ready('entity','desk')
        w("document.querySelector('.a3-comparison')?.dataset.ready==='true'",'STRICT COMPARISON')
        need(c.ev("JSON.parse(document.querySelector('.a3-exact-comparison pre').textContent)")==expected,'Comparison differs from API')
        for metric in expected['metrics']:
            sel='.a3-comparison-metric[data-metric="'+metric['key']+'"]'
            need(c.ev("document.querySelector("+js(sel)+").dataset.comparable")==str(metric['comparison']['comparable']).lower(),'Wrong comparability flag')
            if metric['comparison']['comparable']:
                need(c.ev("document.querySelector("+js(sel+' .a3-comparison-reason')+").dataset.delta")==str(metric['comparison']['delta']),'Wrong comparison delta')
            else:
                need(c.ev("[...document.querySelectorAll("+js(sel+' [data-reason]')+")].map(x=>x.dataset.reason)")==metric['comparison']['reasons'],'Wrong unavailable reasons')
            for side in ('a','b'):
                cell=sel+' [data-side="'+side+'"]'
                item=metric[side]
                need(c.ev("document.querySelector("+js(cell)+").dataset.claimId||null")== (item['record']['id'] if item else None),'Wrong comparison claim ID')
                if not item:need(c.ev("document.querySelector("+js(cell)+").dataset.available")=='false','Missing displayed as available')
                else:
                    displayed=c.ev("document.querySelector("+js(cell+' > strong')+").textContent")
                    need(displayed== (str(item['value']) if item['value'] is not None else 'Μη υπολογίσιμο'),'Displayed strict comparison value differs')
        print('REAL COMPARISON, EXACT VALUES, REASONS AND CLAIM IDS: PASS')
        viewport(390);viewport(768);viewport(1440)
        m=next(x for x in expected['metrics'] if x['a'])
        evidence=m['a']
        before=c.ev('AGUX.state()')
        click('.a3-compare-evidence[data-claim-id="'+evidence['record']['id']+'"]');ready('entity','desk')
        selected=c.ev('AGUX.state()')
        need(selected['selected']==evidence['record']['id'] and selected['offset']==evidence['offset'] and selected['facet']==evidence['category'] and selected['year']=='1974','Comparison evidence context mismatch')
        need(c.ev("document.querySelector('.ux01-inspector').textContent.includes("+js(selected['selected'])+")"),'Wrong exact comparison evidence')
        click('.a1-close-evidence');click('.ux01-back');ready('entity','desk')
        need(c.ev('AGUX.state()')==before,'Comparison Back context mismatch')
        w("document.querySelector('.a3-comparison')?.dataset.ready==='true'",'COMPARISON RESTORED')
        click('.ui87-task[data-section=records]')
        c.ev('performance.clearResourceTimings()')
        click('.ux01-modes [data-mode=profile]');ready('entity','profile')
        click('.ux01-modes [data-mode=desk]');ready('entity','desk')
        need(c.ev("performance.getEntriesByType('resource').filter(x=>x.name.includes('mode=ux04_compare')).length")==0,'Hidden comparison performed API requests')
        click('.ui87-task[data-section=compare]');w("document.querySelector('.a3-comparison')?.dataset.ready==='true'",'LAZY COMPARISON ON ACTIVATION')
        print('COMPARISON EVIDENCE ROUNDTRIP AND LAZY LOADING: PASS')
        click('[data-a1-route=folder]');ready('folder')
        need(c.ev("!!document.querySelector('.ux05-item[data-kind=raw]')&&!!document.querySelector('.ux05-item[data-kind=claim]')"),'Distinct raw and claim pins missing')
        viewport(360)
        c.call('Emulation.clearDeviceMetricsOverride')
        c.call('Page.navigate',{'url':q.BASE+'?atlasui=090'})
        w("!!document.querySelector('.ux06-home')&&!document.querySelector('dialog.atlas1')",'UI-090 COMPATIBILITY ROUTE')
        c.call('Page.navigate',{'url':q.BASE+'?atlas1=1'});ready('home')
        print('ATLAS 1.2 TARGETED BROWSER QA: PASS')
    q.qa_namespace={'run_browser':run}
    q.browser_qa()
# ATLAS 1.2 — coordinated evidence and comparison release
from pathlib import Path
import sys,hashlib,json,datetime,importlib.util,subprocess,shutil,socket,time,tempfile,os
ROOT=Path.home()/'Documents'/'Codex'/'Atlas-Workstation'
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def readjson(p):return json.loads(p.read_bytes().decode('utf-8-sig'))
def load():
    permanent=ROOT/'qa/atlas101_standalone.py'
    need(sha(permanent.read_bytes())==QA101,'Unexpected certified 1.1 QA source')
    previous=readjson(ROOT/'qa/atlas101_manifest.json')
    need(previous['version']=='ATLAS-1.1-UI' and previous['source_hashes']==EXPECTED,'Unexpected Atlas 1.1 manifest')
    need(previous['production_browser_qa'] is True,'Atlas 1.1 browser certification missing')
    spec=importlib.util.spec_from_file_location('atlas101_permanent',permanent)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    base,q05,inner,q43,q=old.load()
    need(previous['database_hashes']==base['database_hashes'],'Protected database manifest differs')
    need(previous['design_contract_sha256']==base['design_contract_sha256'],'Design contract changed')
    print('CERTIFIED ATLAS 1.1 BASELINE MANIFEST: PASS')
    return previous,q05,inner,q43,q
def main():
    start=time.perf_counter();previous,q05,inner,q43,q=load()
    verified=ROOT/'qa/atlas102_manifest.json';permanent=ROOT/'qa/atlas102_standalone.py'
    source_hashes=dict(EXPECTED);source_hashes.update(CANDIDATE)
    already=permanent.exists() or verified.exists()
    if already:
        need(permanent.exists() and verified.exists(),'Incomplete previous 1.2 certification')
        manifest=readjson(verified)
        need(manifest['version']=='ATLAS-1.2-UI' and manifest['source_hashes']==source_hashes and manifest['database_hashes']==previous['database_hashes'],'Unexpected 1.2 manifest')
        need(sha(permanent.read_bytes())==sha(Path(__file__).read_bytes()),'Different 1.2 installer version')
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
    keys=('stats','ux02_0','ux04_0','ux04_3','evidence_nibid')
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
        print('ATLAS 1.2 REVERIFY: PASS')
        print('TOTAL QA SECONDS:',round(time.perf_counter()-start,2));return
    new={'web/app.js':patch102(originals['web/app.js'].decode('utf-8'),JS).encode('utf-8'),
         'web/style.css':originals['web/style.css']+b'\n'+CSS.encode('utf-8')}
    for name,digest in CANDIDATE.items():need(sha(new[name])==digest,'Candidate digest mismatch '+name)
    with tempfile.TemporaryDirectory(prefix='atlas102_check_') as td:
        tmp=Path(td)/'app.js';tmp.write_bytes(new['web/app.js'])
        node=shutil.which('node');need(node,'Node.js not found')
        subprocess.run([node,'--check',str(tmp)],check=True)
    print('COMPLETE JAVASCRIPT SYNTAX: PASS')
    backup=ROOT/'graph-v2-backups'/('atlas102-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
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
        report={'version':'ATLAS-1.2-UI','previous_version':'ATLAS-1.1-UI','source_hashes':source_hashes,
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
        print('CERTIFIED ATLAS 1.1 RESTORED:', 'PASS' if restored else 'CHECK BACKUP')
        raise
    print('ATLAS 1.2 UI: CERTIFIED TARGETED')
    print('VISIBLE TEMPORAL SCOPE: ENABLED')
    print('STRUCTURED EXACT EVIDENCE: ENABLED')
    print('SOURCE ONLY PINS: PRESERVED')
    print('PRIMARY PDF TO LIBRARY ROUNDTRIP: ENABLED')
    print('STRICT COMPARISON AND LAZY LOADING: ENABLED')
    print('HISTORICAL VERIFICATION: NOT INFERRED')
    print('PROTECTED DATABASE WRITES: 0')
    print('BACKEND CHANGES: 0')
    print('NEW LIBRARIES: 0')
    print('DOWNLOADS: 0')
    print('PAID API CALLS: 0')
    print('HUMAN USABILITY REVIEW: PENDING')
    print('TOTAL INSTALLATION SECONDS:',round(time.perf_counter()-start,2))
if __name__=='__main__':main()
