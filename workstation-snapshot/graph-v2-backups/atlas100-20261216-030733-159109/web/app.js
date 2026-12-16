'use strict';const $=id=>document.getElementById(id);let token='',active='atlas-people',offset=0,last=0,cols=[],series=[];const E=(tag,text,cls)=>{let x=document.createElement(tag);if(text!=null)x.textContent=String(text);if(cls)x.className=cls;return x};const fmt=x=>Number(x||0).toLocaleString('el-GR');function urlLink(u){try{let x=new URL(u);if(!['http:','https:'].includes(x.protocol))return E('span',u);let a=E('a','Πηγή ↗');a.href=x.href;a.target='_blank';a.rel='noopener noreferrer';return a}catch{return E('span',u||'Χωρίς URL')}}async function api(path,method='GET',body){let r=await fetch('/api/'+path,{method,headers:method==='POST'?{'X-Atlas-Token':token,'Content-Type':'application/json'}:undefined,body:body===undefined?undefined:JSON.stringify(body)});let d=await r.json();if(!r.ok)throw Error(d.error||r.status);return d}function err(e){$('notice').textContent=String(e.message||e)}function clear(){ $('notice').textContent='' }async function stats(){let s=await api('stats');$('live').textContent=s.paused?'Σε παύση':s.jobs.running?'Εισαγωγή…':'Τοπική σύνδεση';$('metrics').replaceChildren(...[['Pilot',s.pilot],['Κεντρικές εγγραφές',s.master],['FRUS έγγραφα',s.frus],['Εισαγμένες συλλογές',s.collections],['Αρχεία (MiB)',Math.round(s.bytes/1048576)],['Αποτυχίες',s.jobs.failed||0]].map(([k,v])=>{let a=E('div',null,'metric');a.append(E('strong',fmt(v)),E('small',k));return a}));$('statusline').textContent=`Συλλογές καταλόγου: ${s.catalogued} · εκκρεμείς εργασίες: ${s.jobs.queued||0} · επιτυχίες: ${s.jobs.done||0} · Node.js: ${s.node?'διαθέσιμο':'λείπει — οι εργασίες master περιμένουν'}`}
async function collections(){cols=await api('collections');let selected=$('collection').value;$('collection').replaceChildren(new Option('Όλες',''),...cols.filter(c=>c.status==='indexed').map(c=>new Option(c.label,c.id)));$('collection').value=selected;renderCols()}
function renderCols(){let q=$('col-filter').value.toLowerCase();$('col-list').replaceChildren(...cols.filter(c=>(c.label+' '+c.id+' '+c.domain).toLowerCase().includes(q)).map(c=>{let a=E('article',null,'card');a.append(E('span',c.status,'tag'),E('span',c.domain,'tag'),E('h3',c.label),E('p',`${c.actual==null?'—':fmt(c.actual)} / ${c.expected==null?'άγνωστο':fmt(c.expected)} · ${c.rights}`),urlLink(c.origin));return a}))}
function params(){return new URLSearchParams({q:$('q').value,collection:$('collection').value,kind:$('kind').value,from:$('from').value,to:$('to').value,offset})}async function search(){clear();let d=await api('records?'+params());last=d.total;$('results-count').textContent=`${fmt(d.total)} εγγραφές · ${d.total?offset+1:0}–${Math.min(d.total,offset+d.rows.length)}`;$('prev').disabled=offset===0;$('next').disabled=offset+60>=last;$('results').replaceChildren(...d.rows.map(r=>{let a=E('article',null,'card');a.append(E('span',r.collection,'tag'),E('span',r.status,'tag'),E('h3',r.label),E('p',r.detail),E('p',`${r.year??'Άγνωστο έτος'}${r.end_year&&r.end_year!==r.year?'–'+r.end_year:''} · ${r.rights}`));let b=E('button','Πλήρης εγγραφή');b.onclick=()=>detail(r.pk).catch(err);a.append(b,E('span',' '),urlLink(r.source));return a}))}
async function detail(pk){let r=await api('record?id='+pk);$('detail-body').replaceChildren(E('h2',r.label),urlLink(r.source),E('pre',JSON.stringify(JSON.parse(r.payload),null,2)));let n=E('button','Σύνδεση με σημείωση');n.onclick=()=>{$('detail').close();noteRef={collection:r.collection,source_id:r.source_id};$('note-ref').textContent=r.collection+' / '+r.source_id;view('notes').catch(err)};if(r.pdf)$('detail-body').prepend(netButton('Άνοιγμα τοπικής σελίδας PDF',async()=>{$('detail').close();await view('pages');await pdfOpen(r.pdf.id,r.pdf.page)}));$('detail-body').prepend(n);$('detail').showModal()}
async function jobs(){let d=await api('jobs');$('job-list').replaceChildren(...d.filter(j=>!$('job-filter').value||j.status===$('job-filter').value).map(j=>{let a=E('article',null,'card');a.append(E('span',j.status,'tag'),E('h3',j.label),E('p',`${j.kind} · προσπάθειες ${j.attempts} · ${j.updated}`));if(j.error)a.append(E('pre',j.error));return a}))}
async function economic(){series=await api('economics');$('series').replaceChildren(new Option('Επιλογή σειράς',''),...series.map((s,i)=>new Option(s.label,i)));$('plot').replaceChildren();$('series-table').replaceChildren()}
function draw(){let s=series[$('series').value];if(!s)return;let p=s.points,lo=Math.min(...p.map(x=>x.value)),hi=Math.max(...p.map(x=>x.value)),min=Math.min(...p.map(x=>x.year)),max=Math.max(...p.map(x=>x.year)),ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 720 260');let X=x=>50+(x-min)/(max-min||1)*630,Y=y=>215-(y-lo)/(hi-lo||1)*175;function shape(t,attrs){let z=document.createElementNS(ns,t);for(let [k,v] of Object.entries(attrs))z.setAttribute(k,v);svg.append(z);return z}shape('line',{x1:50,y1:215,x2:680,y2:215,stroke:'#778b99'});for(let x of p)shape('circle',{cx:X(x.year),cy:Y(x.value),r:5,fill:'#116b73'});for(let [x,y,t] of [[50,245,min],[640,245,max],[4,45,hi],[4,215,lo]]){let a=shape('text',{x,y,fill:'#526879','font-size':12});a.textContent=t}$('plot').replaceChildren(svg);let table=E('table'),head=E('tr');for(let t of ['Έτος','Τιμή','Τεκμήριο'])head.append(E('th',t));table.append(head);for(let x of p){let r=E('tr'),src=E('td');src.append(urlLink(x.source));r.append(E('td',x.year),E('td',x.value),src);table.append(r)}$('series-table').replaceChildren(table)}
async function refresh(){await stats();if(active==='jobs')await jobs();if(active==='collections')await collections()}
async function view(v){active=v;document.querySelectorAll('.view').forEach(x=>x.hidden=x.id!==v);document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.view===v));$('title').textContent=document.querySelector(`nav button[data-view="${v}"]`).textContent;clear();if(v==='search'){await collections();offset=0;await search()}if(v==='collections')await collections();if(v==='jobs')await jobs();if(v==='economic')await economic();if(v==='library')await libraryView();if(v==='pages')await pdfSearch();if(v==='subjects')await subjectView();if(v==='newspapers')await paperSearch();if(v==='period')await periodView();if(v==='register')await registerView();if(v==='history')await historyView();if(v==='network'&&!$('net-names').childElementCount)await network();if(v==='claims')await claimView();if(v==='notes')await notesView()}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>view(b.dataset.view).catch(err));document.querySelectorAll('[data-action]').forEach(b=>b.onclick=async()=>{try{clear();let r=await api(b.dataset.action,'POST');if(r.path)$('notice').textContent='Αντίγραφο: '+r.path;await refresh()}catch(e){err(e)}});$('filters').onsubmit=e=>{e.preventDefault();offset=0;search().catch(err)};$('prev').onclick=()=>{offset=Math.max(0,offset-60);search().catch(err)};$('next').onclick=()=>{if(offset+60<last)offset+=60;search().catch(err)};$('export').onclick=async()=>{try{let d=await api('export?'+params()),u=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:'application/json'})),a=E('a');a.href=u;a.download='atlas-search.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}catch(e){err(e)}};$('col-filter').oninput=renderCols;$('series').onchange=draw;$('close-detail').onclick=()=>$('detail').close();$('run-qa').onclick=async()=>{try{$('qa-result').textContent=JSON.stringify(await api('qa'),null,2)}catch(e){err(e)}};(async()=>{token=(await api('session')).token;await refresh();setInterval(()=>refresh().catch(err),4000)})().catch(err);

let libraryOffset=0,libraryTotal=0,noteRef={};
async function libraryView(){let d=await api('library?'+new URLSearchParams({q:$('library-q').value,offset:libraryOffset}));libraryTotal=d.total;$('library-count').textContent=fmt(d.total)+' πρωτότυπα αρχεία';$('library-prev').disabled=libraryOffset===0;$('library-next').disabled=libraryOffset+60>=libraryTotal;$('library-list').replaceChildren(...d.rows.map(r=>{let a=E('article',null,'card');a.append(E('h3',r.title||r.url||r.sha256),E('p',fmt(r.bytes)+' bytes · '+r.created),E('pre',r.sha256),urlLink(r.url));let b=E('button','Προέλευση και τοπική διαδρομή');b.onclick=async()=>{try{let x=await api('object?sha='+r.sha256);$('detail-body').replaceChildren(E('h2','Αρχείο'),E('pre',JSON.stringify(x,null,2)));$('detail').showModal()}catch(e){err(e)}};a.append(b);return a}))}
$('library-search').onclick=()=>{libraryOffset=0;libraryView().catch(err)};$('library-prev').onclick=()=>{libraryOffset=Math.max(0,libraryOffset-60);libraryView().catch(err)};$('library-next').onclick=()=>{if(libraryOffset+60<libraryTotal)libraryOffset+=60;libraryView().catch(err)};$('library-qa').onclick=async()=>{try{$('library-check').textContent='Έλεγχος…';$('library-check').textContent=JSON.stringify(await api('object-qa'),null,2)}catch(e){err(e)}};
async function claimView(){let d=await api('claims?'+new URLSearchParams({q:$('claim-q').value,from:$('claim-from').value,to:$('claim-to').value}));$('claim-count').textContent=fmt(d.total)+' ισχυρισμοί · έως 200 ανά προβολή';$('claim-list').replaceChildren(...d.rows.map(r=>{let a=E('article',null,'card');a.append(E('span',r.grade,'tag'),E('h3',r.subject+' → '+r.object),E('p',(r.predicate||'')+' · '+(r.date||'Άγνωστο')),E('p',r.limit),urlLink(r.source));return a}))}
$('claim-search').onclick=()=>claimView().catch(err);
async function notesView(){let d=await api('notes');$('note-list').replaceChildren(...d.map(n=>{let a=E('article',null,'card');a.append(E('h3',n.title),E('pre',n.body),E('p',n.created+(n.collection?' · '+n.collection+' / '+n.source_id:'')));return a}))}
$('note-clear').onclick=()=>{noteRef={};$('note-ref').textContent=''};$('note-save').onclick=async()=>{try{await api('note','POST',{title:$('note-title').value,body:$('note-body').value,...noteRef});$('note-title').value='';$('note-body').value='';$('note-clear').click();await notesView()}catch(e){err(e)}};$('job-filter').onchange=()=>jobs().catch(err);

async function harvestStatus(){try{const d=await api("stats");$("harvest-status").textContent=JSON.stringify(d.harvest,null,2)}catch(e){err(e)}}
harvestStatus();setInterval(harvestStatus,5000);
let netRequest=0;
function netButton(label,action){
  const b=E('button',label);
  b.onclick=()=>Promise.resolve(action()).catch(err);
  return b;
}
function netRecord(r){
  const card=E('article',null,'card');
  card.append(E('small',[r.year,r.collection].filter(Boolean).join(' · ')),
    E('h3',r.label),E('p',r.excerpt||''),netButton('Πλήρης εγγραφή',()=>detail(r.pk)),urlLink(r.source));
  return card;
}
async function network(name='',q='',start=0){
  const ticket=++netRequest;
  clear();
  $('net-q').value=name||q;
  const d=await api('network?'+new URLSearchParams({name,q,offset:start}));
  if(ticket!==netRequest)return;
  const list=$('net-names'),focus=$('net-focus'),hits=$('net-hits');
  list.replaceChildren(E('small',fmt(d.names.length)+' από '+fmt(d.total)+' ονομασίες'));
  const options=E('div',null,'actions');
  list.append(options);
  let index=0;
  function expand(){
    for(const [key,n] of d.names.slice(index,index+20))
      options.append(netButton(key+' · '+fmt(n),()=>network(key)));
    index+=20;
    if(index>=d.names.length)more.remove();
  }
  const more=netButton('Περισσότερες ονομασίες',expand);
  list.append(more);expand();
  focus.replaceChildren();hits.replaceChildren();
  if(name){
    focus.append(E('h2',name),E('p',fmt(d.timeline.length)+' εγγραφές · '+fmt(d.urls)+' διαφορετικές διευθύνσεις πηγών'));
    focus.append(netButton('Αναζήτηση ονομασίας στα πρόσωπα και τους θεσμούς',()=>goRegister(name)));
    entityGraph(focus,name,d.timeline);
    const peers=new Map();
    for(const r of d.timeline){
      for(const key of new Set([r.subject,r.object].map(x=>String(x||'').trim())))
        if(key&&key!==name)peers.set(key,(peers.get(key)||0)+1);
    }
    const links=E('div',null,'actions');
    for(const [k,n] of [...peers].sort((a,b)=>b[1]-a[1]))
      links.append(netButton(k+' · '+n,()=>network(k)));
    if(peers.size)focus.append(E('h3','Άλλα μέρη των εγγραφών'),links);
    if(d.docs.length){
      const box=E('details');
      box.append(E('summary','Έγγραφα με ίδια διεύθυνση πηγής · '+d.docs.length),...d.docs.map(netRecord));
      focus.append(box);
    }
    focus.append(E('h3','Χρονολόγιο ανά έτος'));
    const filter=E('select');
    filter.setAttribute('aria-label','Τύπος εγγραφής');
    filter.append(new Option('Όλες οι εγγραφές',''),new Option('Σχέσεις','relation'),new Option('Οικονομικές παρατηρήσεις','financial_observation'));
    const events=E('div');
    focus.append(filter,events);
    function render(){
      events.replaceChildren();
      for(const r of d.timeline){
        if(filter.value&&filter.value!==r.kind)continue;
        const card=E('article',null,'card');
        card.append(E('span',r.date||r.year||'Χωρίς χρονολογία','tag'),
          E('small',[r.kind==='relation'?'Σχέση':'Οικονομική παρατήρηση',r.grade,r.evidence_status].filter(Boolean).join(' · ')),
          E('h3',[r.subject,r.predicate,r.object].filter(Boolean).join(' → ')));
        if(r.value!=null)card.append(E('strong',r.value+' '+(r.unit||'')));
        if(r.description)card.append(E('p',r.description));
        if(r.limit)card.append(E('p','Όριο ερμηνείας — '+r.limit));
        if(r.archive_ref)card.append(E('p',r.archive_ref));
        const related=d.docs.filter(doc=>doc.source===r.source);
        if(related.length){
          const refs=E('details');
          refs.append(E('summary','Ίδια διεύθυνση πηγής · '+related.length),...related.map(netRecord));
          card.append(refs);
        }
        card.append(netButton('Τεκμήριο & σημείωση',()=>detail(r.pk)),urlLink(r.source));
        events.append(card);
      }
      if(!events.childElementCount)events.append(E('p','Δεν υπάρχουν εγγραφές αυτού του τύπου.'));
    }
    filter.onchange=render;render();
  }
  if((name||q).length>=3){
    hits.append(E('h2','Αναφορές σε έγγραφα και συλλογές'),E('p','Αντιστοιχίες φράσης στο κείμενο ή στα μεταδεδομένα του ευρετηρίου. Δεν αποδεικνύουν σχέση. Τα αποσπάσματα εμφανίζονται χωρίς τόνους.'),...d.hits.map(netRecord));
    if(!d.hits.length)hits.append(E('p','Δεν βρέθηκε η φράση. Δοκίμασε άλλη γραφή ή επώνυμο.'));
    for(const [label,step] of [['Προηγούμενες',-25],['Επόμενες',25]])
      if(step<0?start:d.more)hits.append(netButton(label,async()=>{await network(name,q,start+step);hits.scrollIntoView()}));
  }else if(name||q)hits.append(E('p','Για αναζήτηση στις άλλες συλλογές χρειάζονται τουλάχιστον 3 χαρακτήρες.'));
}
$('net-form').onsubmit=e=>{e.preventDefault();network('',$('net-q').value.trim()).catch(err)};
$('net-reset').onclick=()=>network().catch(err);
let histTicket=0;
async function historyView(kind='',offset=0){
  const ticket=++histTicket,year=$('hist-year').value,category=$('hist-category').value;
  clear();
  const data=await api('history?'+new URLSearchParams({year,category,kind,offset}));
  if(ticket!==histTicket)return;
  const years=E('select');
  years.setAttribute('aria-label','Έτη με διαθέσιμο υλικό');
  years.append(new Option('Έτη με διαθέσιμο υλικό · πλήθος',''));
  for(const y of data.years)years.append(new Option((y.yr||'Χωρίς έτος')+' · '+fmt(y.n),y.yr||0));
  years.onchange=()=>{if(years.value){$('hist-year').value=years.value;historyView().catch(err)}};
  $('hist-years').replaceChildren(years);
  $('hist-info').textContent={
    base:'Το έτος αφορά την εγγραφή ή την αρχή περιόδου. Περιλαμβάνονται στατιστικές σειρές και κατάλογοι.',
    frus:'Έτος εγγράφου FRUS. Λεκτικές αντιστοιχίες για Ελλάδα, Έλληνες και επιλεγμένα τοπωνύμια. Έλεγξε το πρωτότυπο για αμφίσημες αναφορές.',
    mention:'Ημερομηνίες μέσα σε περιγραφές χωρίς καταχωρισμένο έτος. Χρειάζονται επιβεβαίωση.',
    multiple:'Το κείμενο περιέχει διαφορετικές ημερομηνίες. Κάθε αναφορά εμφανίζεται χωριστά.',
    catalog:'Το έτος ανήκει στον κατάλογο. Η χρονολογία κάθε σελίδας παραμένει αβέβαιη.'
  }[category];
  const labels={archive_metadata:'Αρχεία',document:'Έγγραφα',economic:'Οικονομία',economics:'Οικονομικοί δείκτες',economy:'Οικονομικές σειρές',financial_observation:'Οικονομικές παρατηρήσεις',geopolitics:'Γεωπολιτική',historical:'Ιστορία',institutional:'Θεσμοί',political:'Πολιτική',press:'Τύπος',relation:'Σχέσεις',social:'Κοινωνία'};
  const types=$('hist-kinds'),rows=$('hist-rows');
  types.replaceChildren();rows.replaceChildren();
  for(const t of data.counts.filter(x=>x.category===category))
    types.append(netButton((labels[t.kind]||t.kind)+' · '+fmt(t.n),()=>historyView(t.kind)));
  if(kind)types.append(netButton('Όλα',()=>historyView()));
  rows.append(E('h2',(Number(year)||'Χωρίς έτος')+' · '+(labels[kind]||'Όλο το υλικό της επιλογής')));
  if(kind==='press')rows.append(E('p','Οι καταλογογραφικές εγγραφές βοηθούν στον εντοπισμό φύλλων. Η χρονολογία δεν τεκμηριώνει κάλυψη συγκεκριμένου γεγονότος.'));
  if(category==='base')rows.append(netButton('Πρόσωπα και θεσμοί του έτους',()=>goRegister('',Number(year)||-1)));
  if(!Number(year)||(+year>=1943&&+year<=1981))rows.append(netButton('Θέματα FRUS',()=>openSubjects(year)));
  if(Number(year))rows.append(netButton('Μνείες του έτους σε PDF',async()=>{
    $('pdf-q').value='';$('pdf-year').value=year;await view('pages');$('pdf-form').scrollIntoView();
  }));
  if(!data.rows.length)rows.append(E('p','Δεν βρέθηκαν εγγραφές. Δες τα έτη με διαθέσιμο υλικό.'));
  for(const r of data.rows){
    const card=netRecord({...r,year:r.stamp||r.yr,excerpt:r.excerpt||r.detail});
    card.prepend(E('small',[labels[r.kind],r.status,r.pos!=null?'Θέση αναφοράς '+r.pos:'',category==='base'&&r.end_year>r.yr?'έως '+r.end_year:''].filter(Boolean).join(' · ')));
    rows.append(card);
  }
  for(const [label,step] of [['Προηγούμενα',-30],['Επόμενα',30]])
    if(step<0?offset:data.more)rows.append(netButton(label,async()=>{await historyView(kind,offset+step);rows.scrollIntoView()}));
}
$('hist-form').onsubmit=e=>{e.preventDefault();historyView().catch(err)};
$('hist-category').onchange=()=>historyView().catch(err);
let regTicket=0,regNode='';
async function goRegister(q='',year=''){
  $('reg-form').reset();
  $('reg-q').value=q;
  $('reg-year').value=year;
  regNode='';
  await view('register');
  $('reg-form').scrollIntoView();
}
async function registerView(offset=0){
  const ticket=++regTicket;
  clear();
  const args=new URLSearchParams({node:regNode,q:$('reg-q').value,year:$('reg-year').value,status:$('reg-status').value,offset});
  const d=await api('register?'+args);
  if(ticket!==regTicket)return;
  const list=$('reg-list');
  const kinds={person:'Πρόσωπο',organization:'Φορέας',government:'Κυβέρνηση',event:'Γεγονός',archive:'Αρχείο',publication:'Έκδοση'};
  function person(n){
    const b=netButton(n.label,async()=>{
      $('reg-form').reset();regNode=n.id;
      await registerView();list.scrollIntoView();
    });
    b.title=kinds[n.kind]+' · '+n.id+' · Όλα τα έτη';
    return b;
  }
  list.replaceChildren(E('h2',d.node?d.node.label+' · '+d.node.id:'Ιστορικές σχέσεις'),
    E('p',fmt(d.total)+' εγγραφές · '+fmt(d.urls)+' διευθύνσεις πηγών. Επίλεξε όνομα για όλες τις εγγραφές του συγκεκριμένου αναγνωριστικού.'));
  if(d.node)list.append(netButton('Άνοιγμα προφίλ και γράφου',()=>AG.open(d.node)));
  if(d.node)list.append(netButton('Αναζήτηση ονομασίας στις υπόλοιπες συλλογές',async()=>{await view('network');await network('',d.node.label);$('net-form').scrollIntoView()}));
  for(const n of d.identities){
    const b=person(n);b.textContent+=' · '+n.id;list.append(b);
  }
  for(const r of d.events){
    const card=E('article',null,'card'),pair=E('div',null,'actions');
    pair.append(person(r.subject),E('strong',r.action),person(r.object));
    card.append(E('span',r.status==='reported'?'Αναφερόμενη':'Τεκμηριωμένη στην πηγή','tag'),
      E('strong',(r.date||'Άγνωστη αρχή')+(r.end?' – '+r.end:'')),pair);
    if(r.note)card.append(E('p',r.note));
    card.append(E('p',[r.sourceKind,r.locator,r.ref,r.predicate].filter(Boolean).join(' · ')),
      urlLink(r.source),netButton('Εγγραφή & σημείωση',()=>detail(r.pk)));
    list.append(card);
  }
  for(const [label,step] of [['Προηγούμενα',-40],['Επόμενα',40]])
    if(step<0?offset:offset+40<d.total)list.append(netButton(label,async()=>{await registerView(offset+step);list.scrollIntoView()}));
}
$('reg-form').onsubmit=e=>{e.preventDefault();regNode='';registerView().catch(err)};
$('reg-all').onclick=()=>goRegister().catch(err);
let periodTicket=0;
function periodCard(e){
  const card=E('article',null,'card'),refs=E('details');
  if(e.publication){
    card.append(E('small',(e.eventDate?'Γεγονός ή πράξη '+e.eventDate+' · ':'')+'Ελληνικός Τηλέγραφος · φύλλο '+e.publication));
    const pages=E('div',null,'actions');
    for(const p of e.paperPages)pages.append(netButton('Σελίδα '+p.n,async()=>{
      $('paper-year').replaceChildren(new Option(p.stamp.slice(0,4),p.stamp.slice(0,4)));
      $('paper-title').value='';$('paper-q').value='';
      await view('newspapers');await paperPage(p.id);
    }));
    card.append(pages);
  }else if(e.date&&e.date.length>4)card.append(E('small',e.date));
  refs.append(E('summary','Εγγραφές και πηγές · '+e.refs.length));
  refs.ontoggle=()=>{
    if(refs.open&&refs.childElementCount===1){
      for(const r of e.refs)refs.append(netRecord({...r,collection:r.source_id,excerpt:r.detail}));
    }
  };
  card.append(E('h3',e.title),E('p',e.text));
  if(e.rows){
    const wrap=E('div',null,'source-table'),table=E('table');
    for(const [i,row] of [e.headers||['Μέγεθος','Κατηγορία','Τιμή','Μονάδα','Έλεγχος'],...e.rows].entries()){
      const tr=E('tr');
      for(const field of row)tr.append(E(i?'td':'th',field));
      table.append(tr);
    }
    wrap.append(table);card.append(wrap);
    if(!e.pdfDoc)for(const page of e.pages)card.append(netButton('USDA · σελ. '+page,async()=>{await view('pages');await pdfOpen('usda-pl480',page)}));
  }
  if(e.pdfDoc)for(const page of e.pages)card.append(netButton(e.pdfDoc+' · σελ. '+page,async()=>{await view('pages');await pdfOpen(e.pdfDoc,page)}));
  if(e.links){
    const links=E('div',null,'actions');
    for(const [label,url] of e.links){
      const a=urlLink(url);a.textContent=label+' ↗';links.append(a);
    }
    card.append(links);
  }
  if(e.refs.length)card.append(refs);
  return card;
}
async function periodView(){
  clear();
  const t=++periodTicket,body=$('period-body');
  body.replaceChildren();
  const d=await api('period?'+new URLSearchParams({from:$('period-from').value,to:$('period-to').value}));
  if(t!==periodTicket)return;
  body.append(...d.overview.map(periodCard));
  for(const [year,events] of Object.entries(d.years)){
    const section=E('details',null,'card');
    section.append(E('summary',year+' · '+(events.length?events.length+' ενότητες':'Κενό στις επιλεγμένες σειρές')));
    section.ontoggle=()=>{
      if(section.open&&section.childElementCount===1){
        if([1821,1822,1828,1829,1830,1831,1832,1833,1834,1835,1836].includes(+year))section.append(netButton('Ανάγνωση Τύπου',async()=>{
          $('paper-year').replaceChildren(new Option(year,year));$('paper-title').value='';$('paper-q').value='';
          await view('newspapers');$('paper-form').scrollIntoView();
        }));
        if(d.press[year])section.append(netButton('Κατάλογος Τύπου · '+fmt(d.press[year]),async()=>{
          $('hist-year').value=year;$('hist-category').value='base';
          await view('history');await historyView('press');$('hist-form').scrollIntoView();
        }));
        if(+year>=1943&&+year<=1981)section.append(netButton('Θέματα FRUS',()=>openSubjects(year)));
        section.append(netButton('Όλα τα τεκμήρια του έτους',async()=>{
          $('hist-year').value=year;$('hist-category').value='base';await view('history');$('hist-form').scrollIntoView();
        }),netButton('Πρόσωπα & θεσμοί',()=>goRegister('',year)),...events.map(periodCard));
      }
    };
    body.append(section);
    if(year===$('period-from').value)section.open=true;
  }
}
$('period-form').onsubmit=e=>{e.preventDefault();periodView().catch(err)};
for(const [a,b] of [[1821,1832],[1878,1898],[1918,1928],[1946,1962],[1963,1979],[1833,1862],[1863,1912],[1913,1922],[1923,1940],[1941,1949],[1950,1966],[1967,1974],[1974,1981],[1982,2009],[2010,2019],[2020,2026]]){
  $('period-quick').append(netButton(a+'–'+b,()=>{$('period-from').value=a;$('period-to').value=b;return periodView()}));
}
let pdfTicket=0;
async function pdfSearch(){
  clear();
  const ticket=++pdfTicket;
  $('pdf-reader').replaceChildren();$('pdf-results').replaceChildren();
  const d=await api('pages?'+new URLSearchParams({q:$('pdf-q').value,year:$('pdf-year').value}));
  if(ticket!==pdfTicket)return;
  const list=$('pdf-results');
  list.append(E('h2',fmt(d.hits.length)+' σελίδες'));
  for(const doc of d.docs){
    const hits=d.hits.filter(h=>h.id===doc.id),box=E('details',null,'card');
    box.append(E('summary',doc.title+' · '+hits.length+' / '+doc.pages));
    for(const h of hits){
      box.append(netButton('Σελ. '+h.page,()=>pdfOpen(doc.id,h.page)),E('p',h.short?'Ελάχιστο κείμενο · δες την εικόνα':h.excerpt));
    }
    list.append(box);
  }
}
async function pdfOpen(id,page){
  const ticket=++pdfTicket,args=new URLSearchParams({id,page}),d=await api('pages?'+args);
  if(ticket!==pdfTicket)return;
  const reader=$('pdf-reader'),pic=E('img'),tools=E('div',null,'actions'),text=E('details'),links=E('details');
  pic.src='/api/page-image?'+args;pic.alt=d.doc.title+' · σελίδα '+page;
  pic.onerror=()=>err(Error('Αδυναμία φόρτωσης εικόνας'));
  for(const [label,step] of [['Προηγούμενη',-1],['Επόμενη',1]])
    if(page+step>0&&page+step<=d.doc.pages)tools.append(netButton(label,()=>pdfOpen(id,page+step)));
  tools.append(urlLink(d.doc.source+'#page='+page),netButton('Επιστροφή στα αποτελέσματα',()=>{reader.replaceChildren();$('pdf-results').scrollIntoView()}));
  text.append(E('summary','Εξαγόμενο κείμενο'),E('pre',d.body||'Δεν ανακτήθηκε κείμενο.'));
  links.append(E('summary','Παραπομπές του Pilot · '+d.refs.length));
  for(const r of d.refs)links.append(netRecord({...r,collection:r.source_id,excerpt:r.detail}));
  reader.replaceChildren(E('h2',d.doc.title+' · '+page+' / '+d.doc.pages),tools,E('small',d.doc.rights),links,text,pic);
  reader.scrollIntoView();
}
$('pdf-form').onsubmit=e=>{e.preventDefault();pdfSearch().catch(err)};
let subjectTicket=0;
for(let y=1943;y<=1981;y++)$('sub-year').append(new Option(y,y));
$('sub-year').append(new Option('Χωρίς ημερομηνία',0));
$('sub-year').value='1947';
async function openSubjects(year){
  $('sub-year').value=String(+year);
  $('sub-q').value='';
  await view('subjects');
  $('sub-form').scrollIntoView();
}
async function subjectView(topic='',offset=0){
  clear();
  const ticket=++subjectTicket,year=$('sub-year').value;
  const d=await api('frus-subjects?'+new URLSearchParams({year,topic,offset,q:$('sub-q').value}));
  if(ticket!==subjectTicket)return;
  const tags=$('sub-tags'),list=$('sub-results');
  tags.replaceChildren(netButton('Όλα',()=>subjectView()));
  for(const [name,n] of Object.entries(d.counts))tags.append(netButton(name+' · '+fmt(n),()=>subjectView(name)));
  list.replaceChildren(E('h2',topic||'Όλα τα αποσπάσματα'),E('p',fmt(d.total)+' αποσπάσματα από '+fmt(d.documents)+' έγγραφα'));
  for(const r of d.rows){
    const card=netRecord({...r,collection:r.source_id});
    card.prepend(E('small',r.tags.join(' · ')));
    list.append(card);
  }
  for(const [label,step] of [['Προηγούμενα',-25],['Επόμενα',25]])
    if(step<0?offset:offset+25<d.total)list.append(netButton(label,async()=>{await subjectView(topic,offset+step);list.scrollIntoView()}));
}
$('sub-form').onsubmit=e=>{e.preventDefault();subjectView().catch(err)};
$('sub-year').onchange=()=>subjectView().catch(err);

function entityGraph(root,name,rows){
 const box=E('section'),filter=E('select'),plot=E('div'),info=E('div');
 root.append(box);box.append(E('h3','Γράφος σχέσεων'),filter,plot,info);
 const edges=rows.flatMap(r=>{
  const a=String(r.subject||'').trim(),b=String(r.object||'').trim();
  return a&&b&&(a===name||b===name)?[{r,out:a===name,key:a===name?b:a,type:r.predicate||'Χωρίς τύπο'}]:[];
 });
 filter.add(new Option('Όλες οι σχέσεις',''));
 for(const t of new Set(edges.map(e=>e.type)))filter.add(new Option(t,t));
 let page=0;
 function draw(){
  plot.replaceChildren();info.replaceChildren();
  const map=new Map();
  for(const e of edges){
   if(filter.value&&filter.value!==e.type)continue;
   const id=JSON.stringify([e.out,e.type,e.key]);
   if(!map.has(id))map.set(id,[]);
   map.get(id).push(e);
  }
  const groups=[...map.values()].sort((a,b)=>b.length-a.length);
  if(!groups.length){plot.append(E('p','Δεν υπάρχουν σχέσεις με δύο άκρα.'));return}
  const part=groups.slice(page,page+6),h=part.length*90;
  const canvas=E('div');
  canvas.style.cssText='position:relative;height:'+h+'px;background:#eff6f6;border-radius:12px;margin:12px 0';
  plot.append(canvas);
  function node(x,y,w,label,fn){
   const b=netButton(label,fn);
   b.style.cssText='position:absolute;left:'+x+'%;top:'+y+'px;width:'+w+'%;transform:translateY(-50%);max-height:84px;overflow:auto;overflow-wrap:anywhere;padding:5px;font-size:13px';
   canvas.append(b);return b
  }
  part.forEach((g,i)=>{
   const {key,out,type}=g[0],y=45+i*90;
   const line=E('div');
   canvas.append(line);
   line.style.cssText='position:absolute;inset:0;pointer-events:none;background:#529694;clip-path:polygon(25% '+(h/2-1)+'px,30% '+(y-1)+'px,70% '+(y-1)+'px,70% '+(y+1)+'px,30% '+(y+1)+'px,25% '+(h/2+1)+'px)';
   node(70,y,30,key,()=>network(key));
   node(29,y,38,(out?'→ ':'← ')+type+' ×'+g.length,()=>{
    info.replaceChildren(E('h3',out?name+' → '+key:key+' → '+name));
    for(const {r} of g)info.append(E('p',[r.date||r.year,r.predicate,r.grade,r.evidence_status,r.description,r.limit].filter(Boolean).join(' · ')),netButton('Εγγραφή '+r.pk,()=>detail(r.pk)),urlLink(r.source));
    info.scrollIntoView({block:'nearest'});
   });
  });
  node(0,h/2,25,name,()=>info.replaceChildren()).style.cssText+=';background:#116b73;color:white';
  if(page)plot.append(netButton('←',()=>{page-=6;draw()}));
  plot.append(E('span',' '+(page+1)+'–'+(page+part.length)+' / '+groups.length+' '));
  if(page+6<groups.length)plot.append(netButton('→',()=>{page+=6;draw()}));
 }
 filter.onchange=()=>{page=0;draw()};draw();
}
let paperTicket=0;
$('paper-year').append(new Option('1821','1821'));
async function paperSearch(offset=0){
  clear();
  const ticket=++paperTicket,year=$('paper-year').value,title=$('paper-title').value,list=$('paper-list');
  $('paper-page').replaceChildren();list.replaceChildren();
  const d=await api('newspapers?'+new URLSearchParams({year,title,q:$('paper-q').value,offset}));
  if(ticket!==paperTicket)return;
  $('paper-year').replaceChildren(new Option('Όλα',''),...d.years.map(y=>new Option(y,y)));
  $('paper-title').replaceChildren(new Option('Όλα',''),...d.titles.map(t=>new Option(t,t)));
  $('paper-year').value=year;$('paper-title').value=title;
  list.append(E('h2',fmt(d.total)+' σελίδες · '+fmt(d.issues)+' φύλλα'));
  for(const r of d.rows){
    const a=E('article',null,'card');
    a.append(E('h3',r.title+' · '+r.stamp),E('p',r.excerpt),netButton('Ανάγνωση σελίδας '+r.n,()=>paperPage(r.id)));
    list.append(a);
  }
  for(const [label,step] of [['Προηγούμενα',-25],['Επόμενα',25]])
    if(step<0?offset:offset+25<d.total)list.append(netButton(label,async()=>{await paperSearch(offset+step);list.scrollIntoView()}));
}
async function paperPage(id){
  const ticket=++paperTicket,d=await api('newspapers?id='+id);
  if(ticket!==paperTicket)return;
  const reader=$('paper-page'),nav=E('div',null,'actions'),links=E('div',null,'actions'),info=E('details');
  for(const item of d.pages){
    const b=netButton('Σελ. '+item.n,()=>paperPage(item.id));b.disabled=item.id===id;nav.append(b);
  }
  for(const [name,url] of [['Εικόνα σελίδας στην ÖNB',d.scan],['Φύλλο στη Europeana',d.url],['Σύνολο BigLAM',d.dataset]]){
    if(url){const a=urlLink(url);a.textContent=name+' ↗';links.append(a)}
  }
  links.append(netButton('Κατάλογος & σημείωση',()=>detail(d.pk)));
  info.append(E('summary','Προέλευση και έλεγχος κειμένου'),E('p','Συμφωνία SHA-256 με το κείμενο του καταλόγου · '+d.sha));
  if(d.original)info.append(E('p',d.sameLetters?'Η έκδοση EDM της Europeana συμφωνεί μετά την αφαίρεση κενών και αλλαγών γραμμής.':'Απόκλιση από την έκδοση EDM της Europeana.'),E('pre',d.original));
  reader.replaceChildren(E('h2',d.title+' · '+d.stamp+' · σελ. '+d.n),nav,links,
    ...d.stories.flatMap(s=>[E('h3',s.title),E('p',s.text)]),
    E('h3','Αυτόματη αναγνώριση κειμένου'),E('p',d.body,'paper-text'),info,
    netButton('Επιστροφή στα αποτελέσματα',()=>{reader.replaceChildren();$('paper-list').scrollIntoView()}));
  reader.scrollIntoView();
}
$('paper-form').onsubmit=e=>{e.preventDefault();paperSearch().catch(err)};


/* ATLAS GRAPH 2.1 */


/* ATLAS ENTITY INTELLIGENCE 2.3 */


/* ATLAS FAMILY EXPLORER 2.5 */


/* ATLAS OWNERSHIP EXPLORER 2.6 */


/* ATLAS CAPITAL EXPLORER 2.7 */


/* ATLAS HISTORICAL TIMELINE 2.8 */

const AG28 = (() => {

    const norm=s=>String(s??'').trim();

    function year(value){
        const s=norm(value);

        const match=s.match(
            /^(\d{4})(?:$|[-/]\d{1,2}(?:[-/]\d{1,2})?(?:T.*)?$)/
        );

        if(!match)return null;

        const y=Number(match[1]);

        return y>=1&&y<=9999?y:null;
    }

    function interval(e){
        const r=e.event||{};

        const start=year(r.date)??year(r.year);
        const end=year(r.end)??year(r.end_year);

        if(start!==null&&end!==null&&end<start){
            return {
                start,end,kind:'invalid'
            };
        }

        if(start!==null&&end!==null){
            return {
                start,end,
                kind:start===end?'point':'interval'
            };
        }

        if(start!==null){
            return {
                start,end:null,kind:'start'
            };
        }

        if(end!==null){
            return {
                start:null,end,kind:'end'
            };
        }

        return {
            start:null,end:null,kind:'unknown'
        };
    }

    function matches(e,y,mode){
        const t=interval(e);

        if(mode==='all')return true;

        if(mode==='unknown'){
            return [
                'unknown','end','invalid'
            ].includes(t.kind);
        }

        if(t.kind==='invalid'||t.start===null){
            return false;
        }

        if(mode==='starts'){
            return t.start===y;
        }

        if(t.kind==='interval'){
            return t.start<=y&&y<=t.end;
        }

        // A start date does not establish an ongoing relation.
        return t.start===y;
    }

    function dateLabel(e){
        const t=interval(e);

        if(t.kind==='invalid'){
            return 'Ασυνεπής χρονολόγηση: '+
                t.start+'–'+t.end;
        }

        if(t.kind==='unknown'){
            return 'Χωρίς χρονολόγηση';
        }

        if(t.kind==='end'){
            return 'Μόνο λήξη: '+t.end;
        }

        if(t.kind==='start'){
            return t.start+
                ' · άγνωστη διάρκεια';
        }

        if(t.kind==='point'){
            return String(t.start);
        }

        return t.start+'–'+t.end;
    }

    function B(t,fn,cls){
        const b=E('button',t,cls);
        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    function S(tag,attrs={},text){
        const el=document.createElementNS(
            'http://www.w3.org/2000/svg',tag
        );

        for(const [k,v] of Object.entries(attrs)){
            el.setAttribute(k,String(v));
        }

        if(text!=null){
            el.textContent=String(text);
        }

        return el;
    }

    function key(n){
        return JSON.stringify([
            n.kind||'unknown',
            String(n.id),n.label
        ]);
    }

    function category(e){
        return AG23.classify(e);
    }

    const categories={
        family:'Οικογένεια',
        ownership:'Ιδιοκτησίες',
        finance:'Οικονομικές σχέσεις',
        management:'Διοικήσεις',
        membership:'Θεσμικές συμμετοχές',
        career:'Εργασία και εκπαίδευση',
        public:'Δημόσιες σχέσεις',
        other:'Λοιπές σχέσεις'
    };

    const colors={
        family:'#a16d8a',
        ownership:'#ab8b4e',
        finance:'#5d79ab',
        management:'#488b85',
        membership:'#658c67',
        career:'#72849a',
        public:'#aa745c',
        other:'#8495a5'
    };

    function record(e){
        const r=e.event||{};
        const a=E('article',null,'at-record');

        a.append(
            E('small',[
                dateLabel(e),r.status,
                r.grade,r.evidence_status
            ].filter(Boolean).join(' · ')),
            E('h3',[
                r.subject?.label||r.subject,
                r.action||r.predicate||e.type,
                r.object?.label||r.object
            ].filter(Boolean).join(' → '))
        );

        if(r.value!==null&&
           r.value!==undefined&&
           r.value!==''){

            a.append(
                E('strong',
                    String(r.value)+' '+(r.unit||''),
                    'at-value'
                )
            );
        }

        for(const text of [
            r.note,r.description,
            r.limit?'Όριο ερμηνείας: '+r.limit:'',
            [
                r.sourceKind,r.locator,
                r.ref,r.archive_ref
            ].filter(Boolean).join(' · ')
        ]){
            if(text)a.append(E('p',text));
        }

        if(r.pk!=null){
            a.append(
                B('Πλήρης εγγραφή',()=>detail(r.pk))
            );
        }

        if(r.source){
            a.append(urlLink(r.source));
        }

        return a;
    }

    function interactive(el,label,fn){
        el.setAttribute('role','button');
        el.setAttribute('tabindex','0');
        el.setAttribute('aria-label',label);

        const run=()=>Promise.resolve()
            .then(fn).catch(err);

        el.addEventListener('click',run);

        el.addEventListener('keydown',ev=>{
            if(ev.key==='Enter'||ev.key===' '){
                ev.preventDefault();
                run();
            }
        });
    }

    function render(
        host,n,edges,openPeer,drawGraph,pilot=false
    ){

        const box=E('section',null,'at-box');

        box.append(
            E('small','ATLAS / HISTORICAL TIMELINE'),
            E('h2','Χρονική εξέλιξη του δικτύου'),
            E('p',
                pilot?
                'Χρονολόγιο ονομασιών Pilot χωρίς επιβεβαιωμένη ταυτότητα.':
                'Χρονολόγιο καταγεγραμμένων σχέσεων της επιλεγμένης ταυτότητας.'
            )
        );

        host.append(box);

        const years=edges.flatMap(e=>{
            const t=interval(e);

            if(t.kind==='invalid')return [];

            return [t.start,t.end]
                .filter(y=>y!==null);
        });

        const min=years.length?
            Math.min(...years):1900;

        const max=years.length?
            Math.max(...years):2000;

        const mode=E('select');
        const type=E('select');
        const status=E('select');
        const chosen=E('input');
        const slider=E('input');

        mode.append(
            new Option('Όλες οι χρονολογίες','all'),
            new Option('Σχέσεις του επιλεγμένου έτους','overlap'),
            new Option('Έναρξη στο επιλεγμένο έτος','starts'),
            new Option('Ελλιπής ή ασυνεπής χρονολόγηση','unknown')
        );

        type.append(
            new Option('Όλες οι κατηγορίες',''),
            ...Object.entries(categories).map(
                ([k,t])=>new Option(t,k)
            )
        );

        status.append(
            new Option('Όλες οι καταστάσεις',''),
            new Option('Τεκμηριωμένη στην πηγή','documented'),
            new Option('Αναφερόμενη','reported')
        );

        chosen.type='number';
        chosen.min=min;
        chosen.max=max;
        chosen.step=1;
        chosen.value=max;

        slider.type='range';
        slider.min=min;
        slider.max=max;
        slider.step=1;
        slider.value=max;
        slider.setAttribute(
            'aria-label','Επιλογή ιστορικού έτους'
        );

        const filters=E('div',null,'at-filters');

        for(const [title,el] of [
            ['Χρονική προβολή',mode],
            ['Κατηγορία σχέσης',type],
            ['Τεκμηρίωση',status],
            ['Έτος',chosen]
        ]){
            const l=E('label',title);
            l.append(el);
            filters.append(l);
        }

        if(pilot){
            status.parentElement.hidden=true;
        }

        box.append(filters);

        const sliderBox=E('div',null,'at-slider');

        sliderBox.append(
            E('strong',min),
            slider,
            E('strong',max)
        );

        box.append(sliderBox);

        const yearTitle=E('h2',null,'at-year');
        const stats=E('div',null,'at-stats');
        const toolbar=E('div',null,'actions');
        const note=E('p',null,'at-note');
        const stage=E('div',null,'at-stage');
        const pager=E('div',null,'actions');
        const graphHost=E('div');
        const listing=E('div',null,'at-list');
        const inspector=E('div',null,'at-inspector');

        let page=0,filtered=[],graphVisible=false;

        function currentYear(){
            const v=Number(chosen.value);

            return Number.isInteger(v)&&
                v>=min&&v<=max?v:max;
        }

        function setYear(y){
            const value=Math.min(
                max,Math.max(min,y)
            );

            chosen.value=value;
            slider.value=value;
            mode.value='overlap';
            page=0;

            update();
        }

        function inspect(e){
            inspector.replaceChildren(
                E('small','ΕΠΙΛΕΓΜΕΝΗ ΙΣΤΟΡΙΚΗ ΣΧΕΣΗ'),
                E('h2',e.peer.label),
                B('Άνοιγμα προφίλ και γράφου →',
                    ()=>openPeer(e.peer),
                    'ag-primary'),
                record(e)
            );

            inspector.scrollIntoView({
                block:'nearest'
            });
        }

        function snapshot(){
            graphHost.replaceChildren();

            if(!graphVisible)return;

            graphHost.append(
                E('h2',
                    mode.value==='all'?
                    'Γράφος όλων των επιλεγμένων σχέσεων':
                    mode.value==='unknown'?
                    'Γράφος ελλιπώς χρονολογημένων σχέσεων':
                    'Γράφος ιστορικής προβολής · '+currentYear()
                )
            );

            drawGraph(graphHost,filtered);
        }

        const graphButton=B(
            'Άνοιγμα ιστορικού γράφου',
            ()=>{
                graphVisible=!graphVisible;

                graphButton.textContent=graphVisible?
                    'Απόκρυψη ιστορικού γράφου':
                    'Άνοιγμα ιστορικού γράφου';

                snapshot();

                if(graphVisible){
                    graphHost.scrollIntoView({
                        block:'start'
                    });
                }
            },
            'ag-primary'
        );

        toolbar.append(
            B('← Προηγούμενο έτος',
                ()=>setYear(currentYear()-1)),
            B('Επόμενο έτος →',
                ()=>setYear(currentYear()+1)),
            graphButton
        );

        box.append(
            yearTitle,stats,toolbar,note,
            stage,pager,graphHost,
            listing,inspector
        );

        function drawTimeline(rows){
            stage.replaceChildren();

            const dated=rows.filter(e=>{
                const t=interval(e);

                return t.start!==null&&
                    t.kind!=='invalid';
            });

            if(!dated.length){
                stage.append(
                    E('p',
                        'Δεν υπάρχουν εγγραφές με ασφαλή ημερομηνία έναρξης στην επιλεγμένη σελίδα.'
                    )
                );
                return;
            }

            const width=1100;
            const left=280;
            const right=1060;
            const height=80+dated.length*43;

            const X=y=>left+
                (y-min)/Math.max(1,max-min)*
                (right-left);

            const svg=S('svg',{
                viewBox:`0 0 ${width} ${height}`,
                width,height,
                role:'group',
                'aria-label':'Ιστορική χρονογραμμή σχέσεων'
            });

            const step=Math.max(
                1,Math.ceil((max-min)/10)
            );

            const ticks=new Set([min,max]);

            for(let y=min;y<=max;y+=step){
                ticks.add(y);
            }

            for(const y of [...ticks].sort(
                (a,b)=>a-b
            )){
                svg.append(
                    S('line',{
                        x1:X(y),x2:X(y),
                        y1:35,y2:height-10,
                        class:'at-gridline'
                    }),
                    S('text',{
                        x:X(y),y:24,
                        'text-anchor':'middle',
                        class:'at-axis'
                    },y)
                );
            }

            if(
                mode.value==='overlap'||
                mode.value==='starts'
            ){
                svg.append(
                    S('line',{
                        x1:X(currentYear()),
                        x2:X(currentYear()),
                        y1:35,y2:height-10,
                        class:'at-selected-year'
                    })
                );
            }

            dated.forEach((e,i)=>{
                const t=interval(e);
                const y=58+i*43;
                const c=colors[category(e)]||colors.other;

                const row=S('g',{
                    class:'at-timeline-row'
                });

                const label=String(e.peer.label);

                row.append(
                    S('text',{
                        x:12,y:y+4,
                        class:'at-label'
                    },label.length>32?
                        label.slice(0,31)+'…':label),
                    S('title',{},
                        label+' · '+e.type+
                        ' · '+dateLabel(e)
                    )
                );

                if(t.kind==='interval'){
                    row.append(
                        S('line',{
                            x1:X(t.start),
                            x2:X(t.end),
                            y1:y,y2:y,
                            stroke:c,
                            'stroke-width':9,
                            'stroke-linecap':'round',
                            'stroke-dasharray':
                                e.event?.status==='reported'||
                                pilot?'7 5':'none'
                        }),
                        S('circle',{
                            cx:X(t.start),cy:y,r:5,
                            fill:c
                        }),
                        S('circle',{
                            cx:X(t.end),cy:y,r:5,
                            fill:c
                        })
                    );
                }else{
                    row.append(
                        S('circle',{
                            cx:X(t.start),cy:y,r:7,
                            fill:t.kind==='start'?
                                '#ffffff':c,
                            stroke:c,
                            'stroke-width':3
                        })
                    );
                }

                row.append(
                    S('line',{
                        x1:0,x2:width,
                        y1:y+19,y2:y+19,
                        class:'at-rowline'
                    })
                );

                interactive(
                    row,label+' · '+dateLabel(e),
                    ()=>inspect(e)
                );

                svg.append(row);
            });

            stage.append(svg);
        }

        function update(){
            const y=currentYear();

            filtered=edges.filter(e=>
                matches(e,y,mode.value)&&
                (!type.value||
                    category(e)===type.value)&&
                (!status.value||
                    e.event?.status===status.value)
            ).sort((a,b)=>{
                const x=interval(a).start;
                const y=interval(b).start;

                return (x??10000)-(y??10000)||
                    a.peer.label.localeCompare(
                        b.peer.label,'el'
                    );
            });

            const dated=filtered.filter(e=>
                interval(e).start!==null&&
                interval(e).kind!=='invalid'
            );

            const intervals=filtered.filter(e=>
                interval(e).kind==='interval'
            );

            const uncertain=filtered.filter(e=>
                ['unknown','end','invalid'].includes(
                    interval(e).kind
                )
            );

            const peers=new Set(
                filtered.map(e=>key(e.peer))
            );

            yearTitle.textContent=
                mode.value==='all'?
                    'Όλη η διαθέσιμη ιστορική περίοδος':
                mode.value==='unknown'?
                    'Ελλιπής χρονολόγηση':
                    'Ιστορικό έτος '+y;

            stats.replaceChildren();

            for(const [v,title] of [
                [filtered.length,'Εγγραφές'],
                [peers.size,'Συνδεδεμένες οντότητες'],
                [intervals.length,'Γνωστή διάρκεια'],
                [uncertain.length,'Ελλιπείς ημερομηνίες']
            ]){
                const card=E('div',null,'at-stat');

                card.append(
                    E('strong',v),
                    E('small',title)
                );

                stats.append(card);
            }

            note.textContent=
                filtered.length+' / '+edges.length+
                ' φορτωμένες εγγραφές · '+
                dated.length+' με γνωστή έναρξη. '+
                'Κοίλος κύκλος: γνωστή έναρξη, άγνωστη διάρκεια. '+
                'Γραμμή: ρητά καταγεγραμμένη περίοδος.';

            const size=12;

            const pages=Math.max(
                1,Math.ceil(filtered.length/size)
            );

            page=Math.max(
                0,Math.min(page,pages-1)
            );

            const rows=filtered.slice(
                page*size,(page+1)*size
            );

            drawTimeline(rows);

            pager.replaceChildren();

            const prev=B('← Προηγούμενες',()=>{
                page--;
                update();
            });

            const next=B('Επόμενες →',()=>{
                page++;
                update();
            });

            prev.disabled=page===0;
            next.disabled=page+1>=pages;

            pager.append(
                prev,
                E('span',
                    'Σελίδα '+(page+1)+' / '+pages
                ),
                next
            );

            listing.replaceChildren(
                E('h3','Ιστορικές σχέσεις')
            );

            for(const e of rows){
                const row=E('div',null,'at-list-row');

                row.append(
                    E('strong',dateLabel(e),'at-date'),
                    B(e.peer.label+' →',
                        ()=>openPeer(e.peer),'at-link'),
                    E('span',
                        e.event?.action||
                        e.event?.predicate||
                        e.type
                    ),
                    E('small',
                        categories[category(e)]||
                        'Λοιπές σχέσεις'
                    ),
                    B('Τεκμήριο',()=>inspect(e))
                );

                listing.append(row);
            }

            if(!rows.length){
                listing.append(
                    E('p',
                        'Δεν βρέθηκαν σχέσεις με τα επιλεγμένα φίλτρα.'
                    )
                );
            }

            inspector.replaceChildren(
                E('h3','Ιστορική τεκμηρίωση'),
                E('p',
                    'Επίλεξε μία σχέση ή μία γραμμή της χρονογραμμής.'
                )
            );

            snapshot();
        }

        chosen.onchange=()=>{
            setYear(currentYear());
        };

        slider.oninput=()=>{
            chosen.value=slider.value;
            yearTitle.textContent=
                'Ιστορικό έτος '+slider.value;
        };

        slider.onchange=()=>{
            setYear(Number(slider.value));
        };

        for(const el of [mode,type,status]){
            el.onchange=()=>{
                page=0;
                update();
            };
        }

        if(!years.length){
            chosen.disabled=true;
            slider.disabled=true;
        }

        box.append(
            E('p',
                'Μία γνωστή ημερομηνία έναρξης δεν σημαίνει '+
                'ότι η σχέση συνέχισε να ισχύει τα επόμενα έτη. '+
                'Δεν συμπληρώνονται αυτόματα ημερομηνίες λήξης. '+
                'Η απουσία εγγραφής δεν αποδεικνύει απουσία σχέσης.',
                'at-note'
            )
        );

        update();
    }

    function qa(){

        const edge=(date,end)=>({
            event:{date,end}
        });

        function check(expected,actual,label){
            if(expected!==actual){
                throw Error(
                    label+': '+actual+' != '+expected
                );
            }
        }

        check(1950,year('1950'),'Year');
        check(1950,year('1950-05-01'),'ISO date');
        check(null,year('unknown'),'Unknown');
        check(null,year('1950–1960'),'Ambiguous date');

        check('interval',
            interval(edge('1950','1960')).kind,
            'Interval');

        check('start',
            interval(edge('1950',null)).kind,
            'Start only');

        check('unknown',
            interval(edge(null,null)).kind,
            'Unknown dates');

        check('end',
            interval(edge(null,'1960')).kind,
            'End only');

        check('invalid',
            interval(edge('1960','1950')).kind,
            'Invalid interval');

        check(true,
            matches(edge('1950','1960'),1955,'overlap'),
            'Interval inclusion');

        check(false,
            matches(edge('1950','1960'),1961,'overlap'),
            'Interval exclusion');

        check(false,
            matches(edge('1950',null),1951,'overlap'),
            'No invented persistence');

        check(true,
            matches(edge('1950',null),1950,'overlap'),
            'Known start');

        check(false,
            matches(edge('1950','1960'),1955,'starts'),
            'Start-year mode');

        check(true,
            matches(edge(null,null),1955,'unknown'),
            'Unknown mode');

        check(true,
            matches(edge('1960','1950'),1955,'unknown'),
            'Invalid mode');

        check(false,
            matches(edge(null,'1960'),1955,'overlap'),
            'No inferred start');

        check(true,
            matches(edge(null,null),1955,'all'),
            'All mode');

        check(1950,
            interval({event:{year:1950}}).start,
            'Numeric year');

        check(1960,
            interval({
                event:{year:1950,end_year:1960}
            }).end,
            'Numeric end year');

        return true;
    }

    return {
        render,interval,matches,year,qa
    };

})();

AG28.qa();

const AG27 = (() => {

    const norm=s=>String(s||'')
        .normalize('NFD')
        .replace(/\p{M}/gu,'')
        .toLowerCase()
        .replace(/ς/g,'σ')
        .replace(/[_-]/g,' ')
        .replace(/\s+/g,' ')
        .trim();

    const types={
        loan:'Δάνεια και πιστώσεις',
        funding:'Χρηματοδοτήσεις',
        guarantee:'Εγγυήσεις',
        donation:'Δωρεές και επιχορηγήσεις',
        payment:'Πληρωμές και αποπληρωμές',
        debt:'Οφειλές και πιστωτικές σχέσεις',
        other:'Λοιπές οικονομικές σχέσεις'
    };

    const rules=[
        ['loan',1,[
            'lent to','loan to','lender of',
            'lender to','loaned to',
            'provided loan to','granted loan to',
            'credit extended to',
            'δανειοδοτησε','χορηγησε δανειο σε'
        ]],
        ['loan',-1,[
            'borrowed from','borrower from',
            'loan from','received loan from',
            'borrowed money from',
            'δανειστηκε απο','ελαβε δανειο απο'
        ]],
        ['funding',1,[
            'financed','financed by means of',
            'financier of','funded','funded by means of',
            'financed project of',
            'provided funding to',
            'financial support to',
            'χρηματοδοτησε','χρηματοδοτης του'
        ]],
        ['funding',-1,[
            'financed by','funded by',
            'received funding from',
            'received financing from',
            'χρηματοδοτηθηκε απο'
        ]],
        ['guarantee',1,[
            'guaranteed loan of',
            'provided guarantee for',
            'guarantor for','guaranteed for',
            'εγγυηθηκε δανειο του'
        ]],
        ['guarantee',-1,[
            'loan guaranteed by',
            'guaranteed by','guarantee from'
        ]],
        ['donation',1,[
            'donated to','donor to',
            'grant to','granted funds to',
            'provided grant to',
            'made donation to',
            'δωρεα προς','χορηγησε επιχορηγηση σε'
        ]],
        ['donation',-1,[
            'received donation from',
            'received grant from',
            'grant from','donation from'
        ]],
        ['payment',1,[
            'paid to','payment to','repaid to',
            'repaid loan to','transferred funds to',
            'remitted to','πληρωσε','κατεβαλε σε'
        ]],
        ['payment',-1,[
            'received payment from',
            'payment from','received funds from'
        ]],
        ['debt',1,[
            'creditor of','has debtor'
        ]],
        ['debt',-1,[
            'debtor of','owes money to',
            'owes to','has creditor',
            'indebted to','οφειλετης του'
        ]]
    ];

    const dictionary=new Map();

    for(const [type,direction,terms] of rules){
        for(const term of terms){
            dictionary.set(
                norm(term),{type,direction}
            );
        }
    }

    function negative(value){
        const s=norm(value);

        return /\b(not|alleged|possible|suspected|denied|proposed|requested|planned|rejected)\b/.test(s)
            || /δεν |πιθαν|φερομεν|ανεπιβεβαιωτ|προτεινομ|αιτηθ|απορριφ/.test(s);
    }

    function relation(e){
        const r=e.event||{};

        const values=[
            r.predicate,r.action,e.type
        ].filter(Boolean).map(norm);

        if(values.some(negative)){
            return {type:'other',side:'uncertain'};
        }

        if(!['in','out'].includes(e.dir)){
            return {type:'other',side:'uncertain'};
        }

        const matches=values
            .map(v=>dictionary.get(v))
            .filter(Boolean);

        if(!matches.length){
            return {type:'other',side:'uncertain'};
        }

        const first=matches[0];

        if(matches.some(m=>
            m.direction!==first.direction ||
            m.type!==first.type
        )){
            return {type:'other',side:'uncertain'};
        }

        const outgoing=e.dir==='out';

        return {
            type:first.type,
            side:(first.direction===1)===outgoing?
                'outgoing':'incoming'
        };
    }

    const explicit=e=>
        relation(e).side!=='uncertain';

    function recordedValue(r){
        if(!r||
           r.value===null||
           r.value===undefined||
           r.value===''){
            return '';
        }

        return [
            String(r.value),
            String(r.unit||'').trim()
        ].filter(Boolean).join(' ');
    }

    const key=n=>JSON.stringify([
        n.kind||'unknown',
        String(n.id),n.label
    ]);

    function groups(edges){
        const m=new Map();

        for(const e of edges){
            const r=relation(e);

            const id=JSON.stringify([
                r.side,key(e.peer)
            ]);

            if(!m.has(id)){
                m.set(id,{
                    side:r.side,
                    peer:e.peer,
                    edges:[]
                });
            }

            m.get(id).edges.push({
                ...e,financialType:r.type
            });
        }

        return [...m.values()].sort(
            (a,b)=>a.peer.label.localeCompare(
                b.peer.label,'el'
            )
        );
    }

    function B(t,fn,cls){
        const b=E('button',t,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);
        return b;
    }

    function S(tag,attrs={},text){
        const el=document.createElementNS(
            'http://www.w3.org/2000/svg',tag
        );

        for(const [k,v] of Object.entries(attrs)){
            el.setAttribute(k,String(v));
        }

        if(text!=null){
            el.textContent=String(text);
        }

        return el;
    }

    function short(text,max=30){
        const t=String(text||'');

        return t.length>max?
            t.slice(0,max-1)+'…':t;
    }

    function year(e){
        const m=String(
            e.event?.date||e.event?.year||''
        ).match(/^\d{4}/);

        return m?Number(m[0]):null;
    }

    function caption(g){
        const categories=[...new Set(
            g.edges.map(e=>types[e.financialType])
        )];

        return categories.length===1?
            categories[0]:'Πολλαπλές οικονομικές σχέσεις';
    }

    let markerSequence=0;

    function render(host,n,edges,openPeer,evidence,pilot=false){

        const box=E('section',null,'cf-box');

        box.append(
            E('small','ATLAS / CAPITAL EXPLORER'),
            E('h2','Οικονομικό δίκτυο'),
            E('p',
                pilot?
                'Αντιστοιχίσεις ονομασιών Pilot χωρίς επιβεβαιωμένη ταυτότητα.':
                'Οικονομικές σχέσεις της επιλεγμένης ταυτότητας.'
            ),
            E('p',
                'Η κατεύθυνση δηλώνει τον καταγεγραμμένο '+
                'οικονομικό ρόλο. Δεν αποδεικνύει από μόνη '+
                'της πραγματοποιημένη μεταβίβαση χρημάτων.',
                'cf-note'
            )
        );

        host.append(box);

        const filters=E('div',null,'cf-filters');
        const type=E('select');
        const status=E('select');
        const from=E('input'),to=E('input');

        type.append(
            new Option('Όλες οι οικονομικές σχέσεις',''),
            ...Object.entries(types).map(
                ([k,t])=>new Option(t,k)
            )
        );

        status.append(
            new Option('Όλες οι καταστάσεις',''),
            new Option('Τεκμηριωμένες στην πηγή','documented'),
            new Option('Αναφερόμενες','reported')
        );

        from.type=to.type='number';

        for(const [label,el] of [
            ['Κατηγορία',type],
            ['Τεκμηρίωση',status],
            ['Από έτος',from],
            ['Έως έτος',to]
        ]){
            const l=E('label',label);
            l.append(el);
            filters.append(l);
        }

        if(pilot){
            status.parentElement.hidden=true;
        }

        const stats=E('div',null,'cf-stats');
        const meta=E('p',null,'cf-note');
        const toolbar=E('div',null,'actions');
        const stage=E('div',null,'cf-stage');
        const pager=E('div',null,'actions');
        const lists=E('div',null,'cf-lists');
        const inspector=E('div',null,'cf-inspector');

        const titles={
            incoming:'Πάροχοι / πιστωτές',
            outgoing:'Αποδέκτες / οφειλέτες',
            uncertain:'Μη ασφαλής κατεύθυνση'
        };

        box.append(
            filters,stats,meta,toolbar,stage,pager,
            lists,inspector
        );

        let page=0,zoom=1,svg=null;
        let width=1320,height=500;

        function scale(){
            if(!svg)return;

            svg.setAttribute('width',width*zoom);
            svg.setAttribute('height',height*zoom);
        }

        function fit(){
            zoom=Math.max(
                .65,Math.min(1,stage.clientWidth/width)
            );
            scale();
        }

        toolbar.append(
            B('−',()=>{
                zoom=Math.max(.4,zoom/1.2);
                scale();
            }),
            B('+',()=>{
                zoom=Math.min(2.5,zoom*1.2);
                scale();
            }),
            B('Προσαρμογή',fit),
            B('100%',()=>{
                zoom=1;
                scale();
            }),
            E('small',
                'Κλικ στον κόμβο: προφίλ · Κλικ στην ακμή: τεκμήρια'
            )
        );

        function inspect(g){
            inspector.replaceChildren(
                E('small',titles[g.side]),
                E('h2',g.peer.label),
                E('p',caption(g)),
                B(
                    'Άνοιγμα προφίλ και γράφου →',
                    ()=>openPeer(g.peer),
                    'ag-primary'
                )
            );

            for(const e of g.edges){
                const card=evidence(e.event);
                const value=recordedValue(e.event);

                if(value){
                    card.prepend(
                        E('strong',
                            'Καταγεγραμμένη τιμή: '+value,
                            'cf-value'
                        )
                    );
                }

                inspector.append(card);
            }

            inspector.scrollIntoView({
                block:'nearest'
            });
        }

        function interactive(el,label,fn){
            el.setAttribute('role','button');
            el.setAttribute('tabindex','0');
            el.setAttribute('aria-label',label);

            const run=()=>Promise.resolve()
                .then(fn).catch(err);

            el.addEventListener('click',run);

            el.addEventListener('keydown',ev=>{
                if(ev.key==='Enter'||ev.key===' '){
                    ev.preventDefault();
                    run();
                }
            });
        }

        function draw(){

            stage.replaceChildren();
            pager.replaceChildren();
            lists.replaceChildren();
            stats.replaceChildren();

            inspector.replaceChildren(
                E('h3','Τεκμηρίωση οικονομικών σχέσεων'),
                E('p','Επίλεξε μία σύνδεση του γράφου.')
            );

            if(from.value&&to.value&&
                +from.value>+to.value){

                meta.textContent=
                    'Μη έγκυρη χρονική περίοδος.';

                svg=null;
                return;
            }

            const filtered=edges.filter(e=>{
                const r=relation(e);
                const y=year(e);

                return (
                    (!type.value||r.type===type.value)&&
                    (!status.value||
                        e.event?.status===status.value)&&
                    (!from.value||(
                        y!==null&&y>=+from.value
                    ))&&
                    (!to.value||(
                        y!==null&&y<=+to.value
                    ))
                );
            });

            const all=groups(filtered);

            const sides={
                incoming:all.filter(
                    g=>g.side==='incoming'
                ),
                outgoing:all.filter(
                    g=>g.side==='outgoing'
                ),
                uncertain:all.filter(
                    g=>g.side==='uncertain'
                )
            };

            for(const [k,title] of Object.entries(titles)){
                const card=E('div',null,'cf-stat');

                card.append(
                    E('strong',sides[k].length),
                    E('small',title)
                );

                stats.append(card);
            }

            meta.textContent=
                filtered.length+' / '+edges.length+
                ' φορτωμένες εγγραφές. '+
                'Τα ποσά δεν αθροίζονται και τα νομίσματα '+
                'δεν μετατρέπονται αυτόματα.';

            const size=6;

            const pages=Math.max(1,Math.ceil(
                Math.max(
                    sides.incoming.length,
                    sides.outgoing.length
                )/size
            ));

            page=Math.max(
                0,Math.min(page,pages-1)
            );

            const left=sides.incoming.slice(
                page*size,(page+1)*size
            );

            const right=sides.outgoing.slice(
                page*size,(page+1)*size
            );

            height=Math.max(
                420,
                110+Math.max(
                    left.length,right.length
                )*100
            );

            svg=S('svg',{
                viewBox:`0 0 ${width} ${height}`,
                role:'group',
                'aria-label':'Οικονομικός γράφος'
            });

            const markerId='cf-arrow-'+(++markerSequence);

            const defs=S('defs');

            const marker=S('marker',{
                id:markerId,
                viewBox:'0 0 10 10',
                refX:9,refY:5,
                markerWidth:6,markerHeight:6,
                orient:'auto'
            });

            marker.append(S('path',{
                d:'M0 0L10 5L0 10Z',
                fill:'#476b91'
            }));

            defs.append(marker);
            svg.append(defs);

            const lines=S('g'),nodes=S('g');

            svg.append(lines,nodes);

            const cx=660,cy=height/2;

            function text(x,y,t,cls){
                return S('text',{
                    x,y,
                    'text-anchor':'middle',
                    class:cls
                },t);
            }

            for(const [x,title] of [
                [145,'ΠΑΡΟΧΟΙ / ΠΙΣΤΩΤΕΣ'],
                [660,'ΕΠΙΛΕΓΜΕΝΗ ΟΝΤΟΤΗΤΑ'],
                [1175,'ΑΠΟΔΕΚΤΕΣ / ΟΦΕΙΛΕΤΕΣ']
            ]){
                nodes.append(
                    text(x,28,title,'cf-column')
                );
            }

            function node(entity,x,y,g){
                const el=S('g',{
                    transform:`translate(${x} ${y})`,
                    class:'cf-node '+(
                        !g?'center':
                        entity.kind==='person'?
                            'person':'organization'
                    )
                });

                el.append(S('rect',{
                    x:-115,y:-33,
                    width:230,height:66,
                    rx:entity.kind==='person'?22:10
                }));

                const label=String(entity.label);

                const split=label.length>27?
                    label.lastIndexOf(' ',27):-1;

                if(split>4){
                    el.append(
                        text(0,-8,
                            label.slice(0,split),
                            'cf-name'
                        ),
                        text(0,9,
                            short(label.slice(split+1),28),
                            'cf-name'
                        )
                    );
                }else{
                    el.append(
                        text(0,0,
                            short(label,30),'cf-name'
                        )
                    );
                }

                el.append(
                    text(0,25,g?
                        g.edges.length+' εγγραφές':
                        'Κεντρική οντότητα','cf-kind'),
                    S('title',{},label)
                );

                if(g){
                    interactive(
                        el,label,
                        ()=>openPeer(entity)
                    );
                }

                nodes.append(el);
            }

            function edge(g,x,y,isLeft){

                const a=isLeft?
                    {x:x+115,y}:
                    {x:cx+115,y:cy};

                const b=isLeft?
                    {x:cx-115,y:cy}:
                    {x:x-115,y};

                const mid=(a.x+b.x)/2;

                const d=
                    `M ${a.x} ${a.y} C ${mid} ${a.y},`+
                    ` ${mid} ${b.y}, ${b.x} ${b.y}`;

                const reported=g.edges.every(
                    e=>e.event?.status==='reported'
                );

                const obligation=g.edges.every(
                    e=>['guarantee','debt'].includes(
                        e.financialType
                    )
                );

                const el=S('g',{
                    class:'cf-edge'
                });

                el.append(
                    S('path',{
                        d,
                        class:'cf-line '+(
                            obligation?'obligation ':''
                        )+(
                            reported||pilot?
                            'reported':''
                        ),
                        'marker-end':
                            `url(#${markerId})`
                    }),
                    S('path',{d,class:'cf-hit'}),
                    S('title',{},
                        g.edges.map(e=>
                            [
                                e.type,
                                recordedValue(e.event)
                            ].filter(Boolean).join(' · ')
                        ).join('\n')
                    )
                );

                const lx=isLeft?375:945;

                el.append(
                    text(lx,y-13,
                        short(caption(g),34),
                        'cf-caption'
                    ),
                    text(lx,y+7,
                        g.edges.length+' εγγραφές',
                        'cf-caption-small'
                    )
                );

                if(g.edges.length===1){
                    const value=recordedValue(
                        g.edges[0].event
                    );

                    if(value){
                        el.append(
                            text(lx,y+24,
                                short(value,32),
                                'cf-caption-value'
                            )
                        );
                    }
                }

                interactive(
                    el,
                    'Οικονομική σχέση: '+g.peer.label,
                    ()=>inspect(g)
                );

                lines.append(el);

                node(g.peer,x,y,g);
            }

            left.forEach((g,i)=>{
                edge(
                    g,145,
                    cy+(i-(left.length-1)/2)*100,
                    true
                );
            });

            right.forEach((g,i)=>{
                edge(
                    g,1175,
                    cy+(i-(right.length-1)/2)*100,
                    false
                );
            });

            node(n,cx,cy,null);

            if(!left.length&&!right.length){
                nodes.append(
                    text(
                        cx,cy+105,
                        'Δεν υπάρχουν σχέσεις με ασφαλή κατεύθυνση.',
                        'cf-column'
                    )
                );
            }

            stage.append(svg);
            scale();

            const prev=B('← Προηγούμενοι',()=>{
                page--;
                draw();
            });

            const next=B('Επόμενοι →',()=>{
                page++;
                draw();
            });

            prev.disabled=page===0;
            next.disabled=page+1>=pages;

            pager.append(
                prev,
                E('span',
                    'Σελίδα '+(page+1)+' / '+pages
                ),
                next
            );

            for(const [side,title] of Object.entries(titles)){
                const card=E('section',null,'cf-list');

                card.append(
                    E('h3',title+' · '+sides[side].length)
                );

                if(!sides[side].length){
                    card.append(
                        E('p','Δεν υπάρχουν εγγραφές.')
                    );
                }

                for(const g of sides[side]){
                    const row=E('div',null,'cf-row');

                    row.append(
                        B(
                            g.peer.label+' →',
                            ()=>openPeer(g.peer),
                            'cf-link'
                        ),
                        E('small',caption(g))
                    );

                    for(const e of g.edges.slice(0,3)){
                        row.append(
                            E('small',[
                                e.type,
                                e.event?.date||
                                    e.event?.year,
                                recordedValue(e.event)
                            ].filter(Boolean).join(' · '))
                        );
                    }

                    if(g.edges.length>3){
                        row.append(
                            E('small',
                                '+'+(g.edges.length-3)+
                                ' επιπλέον εγγραφές'
                            )
                        );
                    }

                    row.append(B(
                        'Τεκμήρια ('+g.edges.length+')',
                        ()=>inspect(g)
                    ));

                    card.append(row);
                }

                lists.append(card);
            }
        }

        for(const el of [type,status,from,to]){
            el.onchange=()=>{
                page=0;
                draw();
            };
        }

        draw();

        requestAnimationFrame(()=>{
            if(stage.isConnected)fit();
        });

        box.append(
            E('p',
                'Μωβ γραμμές: εγγυήσεις ή οφειλές, '+
                'όχι τεκμηριωμένες εκταμιεύσεις. '+
                'Διακεκομμένες: αναφερόμενες σχέσεις '+
                'ή αταυτοποίητες ονομασίες Pilot. '+
                'Οι αμφίσημες σχέσεις εμφανίζονται χωρίς βέλη.',
                'cf-note'
            )
        );
    }

    function qa(){

        function check(type,side,predicate,dir='out'){
            const r=relation({
                dir,type:predicate,
                event:{predicate}
            });

            if(r.type!==type||r.side!==side){
                throw Error(
                    predicate+' '+dir+
                    ': '+JSON.stringify(r)
                );
            }
        }

        check('loan','outgoing','lent_to');
        check('loan','incoming','lent_to','in');
        check('loan','incoming','borrowed_from');
        check('loan','outgoing','borrowed_from','in');

        check('funding','outgoing','financed');
        check('funding','incoming','financed_by');

        check('guarantee','outgoing','guarantor_for');
        check('guarantee','incoming','guaranteed_by');

        check('payment','outgoing','repaid_to');
        check('donation','outgoing','donated_to');
        check('debt','outgoing','creditor_of');
        check('debt','incoming','debtor_of');

        check('other','uncertain','not financed');
        check('other','uncertain','proposed loan to');
        check('other','uncertain','possible lender of');
        check('other','uncertain','shareholder_of');
        check('other','uncertain','cofounder_of');
        check('other','uncertain','loan');
        check('other','uncertain','financed','self');

        const conflict=relation({
            dir:'out',
            event:{
                predicate:'lent_to',
                action:'borrowed_from'
            }
        });

        if(conflict.side!=='uncertain'){
            throw Error('Direction conflict QA failed');
        }

        if(recordedValue({
            value:1000000,unit:'USD'
        })!=='1000000 USD'){
            throw Error('Currency preservation failed');
        }

        if(recordedValue({
            value:0,unit:'USD'
        })!=='0 USD'){
            throw Error('Zero value QA failed');
        }

        if(recordedValue({
            value:null,unit:'USD'
        })!==''){
            throw Error('Missing amount QA failed');
        }

        return true;
    }

    return {render,relation,explicit,qa};

})();

AG27.qa();

const AG26 = (() => {

    const norm=s=>String(s||'')
        .normalize('NFD')
        .replace(/\p{M}/gu,'')
        .toLowerCase()
        .replace(/ς/g,'σ')
        .replace(/[_-]/g,' ')
        .replace(/\s+/g,' ')
        .trim();

    const forward=[
        'owns','owned','owner of',
        'is owner of','shareholder of',
        'shareholder in','shareholding in',
        'holds shares in','holds stake in',
        'stake in','equity stake in',
        'ownership of','has ownership in',
        'beneficial owner of',
        'parent company of','has subsidiary',
        'majority shareholder of',
        'minority shareholder of',
        'ιδιοκτήτης του','ιδιοκτήτης της',
        'κατέχει','μέτοχος της','μέτοχος του',
        'μετοχική συμμετοχή σε',
        'συμμετοχή στο κεφάλαιο'
    ].map(norm);

    const reverse=[
        'owned by','is owned by',
        'has owner','has shareholder',
        'has beneficial owner',
        'subsidiary of','is subsidiary of',
        'has parent company',
        'majority owned by',
        'minority owned by',
        'ιδιοκτησία του','ιδιοκτησία της',
        'ανήκει στον','ανήκει στην',
        'θυγατρική της','θυγατρική του'
    ].map(norm);

    function role(e){
        const r=e.event||{};

        const values=[
            r.predicate,r.action,e.type
        ].filter(Boolean).map(norm);

        if(values.some(v=>
            /\b(not|alleged|possible|suspected|denied)\b/.test(v)
            || /δεν |πιθαν|φερομεν|ανεπιβεβαιωτ/.test(v)
        )){
            return 'uncertain';
        }

        if(!['in','out'].includes(e.dir)){
            return 'uncertain';
        }

        const f=values.some(v=>forward.includes(v));
        const b=values.some(v=>reverse.includes(v));

        if(f===b)return 'uncertain';

        const outgoing=e.dir==='out';

        return f===outgoing?'holdings':'owners';
    }

    function explicit(e){
        return role(e)!=='uncertain';
    }

    const K=n=>JSON.stringify([
        n.kind||'unknown',String(n.id),n.label
    ]);

    function B(t,fn,cls){
        const b=E('button',t,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);
        return b;
    }

    function S(tag,attrs={},text){
        const e=document.createElementNS(
            'http://www.w3.org/2000/svg',tag
        );

        for(const [k,v] of Object.entries(attrs)){
            e.setAttribute(k,String(v));
        }

        if(text!=null)e.textContent=String(text);

        return e;
    }

    function group(edges){
        const m=new Map();

        for(const e of edges){
            const side=role(e);

            const id=JSON.stringify([
                side,K(e.peer)
            ]);

            if(!m.has(id)){
                m.set(id,{
                    side,peer:e.peer,edges:[]
                });
            }

            m.get(id).edges.push(e);
        }

        return [...m.values()].sort(
            (a,b)=>a.peer.label.localeCompare(
                b.peer.label,'el'
            )
        );
    }

    function amount(r){
        const value=r.value;
        const unit=norm(r.unit);

        if(value==null||value==='')return '';

        if([
            '%','percent','percentage',
            'ποσοστο','percent ownership'
        ].includes(unit)){
            return String(value)+'%';
        }

        return '';
    }

    function short(text,max=26){
        const t=String(text||'');
        return t.length>max?
            t.slice(0,max-1)+'…':t;
    }

    function render(host,n,edges,openPeer,evidence,pilot=false){
        const groups=group(edges);

        const categories={
            owners:groups.filter(g=>g.side==='owners'),
            holdings:groups.filter(g=>g.side==='holdings'),
            uncertain:groups.filter(g=>g.side==='uncertain')
        };

        const titles={
            owners:'Ιδιοκτήτες / μέτοχοι / μητρικές',
            holdings:'Ιδιοκτησίες / συμμετοχές / θυγατρικές',
            uncertain:'Λοιπές εγγραφές ιδιοκτησίας'
        };

        const box=E('section',null,'ao-box');

        box.append(
            E('small','ATLAS / OWNERSHIP EXPLORER'),
            E('h2','Δίκτυο ιδιοκτησίας και κεφαλαίου'),
            E('p',
                pilot?
                'Αντιστοιχίσεις ονομασιών Pilot χωρίς επιβεβαιωμένη ταυτότητα.':
                'Καταγεγραμμένες σχέσεις της επιλεγμένης ταυτότητας.'
            ),
            E('p',
                'Η κατεύθυνση αποδίδεται μόνο όταν προκύπτει '+
                'από αναγνωρισμένο τύπο σχέσης. '+
                'Δεν υπολογίζεται έμμεση ιδιοκτησία ή έλεγχος.'
            )
        );

        host.append(box);

        const stats=E('div',null,'ao-stats');

        for(const [id,title] of Object.entries(titles)){
            const a=E('div',null,'ao-stat');

            a.append(
                E('strong',categories[id].length),
                E('small',title)
            );

            stats.append(a);
        }

        box.append(stats);

        const inspector=E('div',null,'ao-inspector');

        inspector.append(
            E('h3','Τεκμηρίωση ιδιοκτησίας'),
            E('p','Επίλεξε μία σύνδεση του γράφου.')
        );

        function inspect(g){
            inspector.replaceChildren(
                E('small',titles[g.side]),
                E('h2',g.peer.label),
                B('Άνοιγμα προφίλ και γράφου →',
                    ()=>openPeer(g.peer),'ag-primary'),
                E('p',g.edges.length+' εγγραφές')
            );

            for(const e of g.edges){
                const a=evidence(e.event);
                const pct=amount(e.event);

                if(pct){
                    a.prepend(
                        E('strong',
                            'Καταγεγραμμένο ποσοστό: '+pct,
                            'ao-percent'
                        )
                    );
                }

                inspector.append(a);
            }

            inspector.scrollIntoView({
                block:'nearest'
            });
        }

        const stage=E('div',null,'ao-stage');
        const toolbar=E('div',null,'actions');
        const pagination=E('div',null,'actions');

        const count=Math.max(
            categories.owners.length,
            categories.holdings.length
        );

        const size=8;
        let page=0,zoom=1,svg=null,w=1120,h=500;

        function scale(){
            if(!svg)return;

            svg.setAttribute('width',w*zoom);
            svg.setAttribute('height',h*zoom);
        }

        toolbar.append(
            B('−',()=>{
                zoom=Math.max(.4,zoom/1.2);
                scale();
            }),
            B('+',()=>{
                zoom=Math.min(2.5,zoom*1.2);
                scale();
            }),
            B('Προσαρμογή',()=>{
                zoom=Math.max(
                    .4,Math.min(1,stage.clientWidth/w)
                );
                scale();
            }),
            B('100%',()=>{
                zoom=1;
                scale();
            }),
            E('small',
                'Κλικ στον κόμβο: προφίλ · Κλικ στην ακμή: τεκμήρια'
            )
        );

        function action(el,label,fn){
            el.setAttribute('role','button');
            el.setAttribute('tabindex','0');
            el.setAttribute('aria-label',label);

            const run=()=>Promise.resolve()
                .then(fn).catch(err);

            el.addEventListener('click',run);

            el.addEventListener('keydown',ev=>{
                if(ev.key==='Enter'||ev.key===' '){
                    ev.preventDefault();
                    run();
                }
            });
        }

        function draw(){
            stage.replaceChildren();
            pagination.replaceChildren();

            const left=categories.owners.slice(
                page*size,(page+1)*size
            );

            const right=categories.holdings.slice(
                page*size,(page+1)*size
            );

            h=Math.max(
                420,
                100+Math.max(left.length,right.length)*86
            );

            svg=S('svg',{
                viewBox:`0 0 ${w} ${h}`,
                role:'group',
                'aria-label':'Γράφος εταιρικής ιδιοκτησίας'
            });

            const markerId='ao-arrow-'+Math.random()
                .toString(36).slice(2);

            const defs=S('defs');

            const marker=S('marker',{
                id:markerId,
                viewBox:'0 0 10 10',
                refX:9,refY:5,
                markerWidth:6,markerHeight:6,
                orient:'auto'
            });

            marker.append(S('path',{
                d:'M0 0 L10 5 L0 10 Z',
                fill:'#967947'
            }));

            defs.append(marker);
            svg.append(defs);

            const lines=S('g'),nodes=S('g');

            svg.append(lines,nodes);

            const cx=560,cy=h/2;

            function text(x,y,t,cls){
                return S('text',{
                    x,y,
                    'text-anchor':'middle',
                    class:cls
                },t);
            }

            for(const [x,t] of [
                [155,'ΙΔΙΟΚΤΗΤΕΣ / ΜΕΤΟΧΟΙ'],
                [560,'ΕΠΙΛΕΓΜΕΝΗ ΟΝΤΟΤΗΤΑ'],
                [965,'ΙΔΙΟΚΤΗΣΙΕΣ / ΣΥΜΜΕΤΟΧΕΣ']
            ]){
                nodes.append(text(x,28,t,'ao-column'));
            }

            function node(entity,x,y,g){
                const cls=!g?'ao-node center':
                    entity.kind==='person'?
                    'ao-node person':'ao-node';

                const el=S('g',{
                    transform:`translate(${x} ${y})`,
                    class:cls
                });

                el.append(S('rect',{
                    x:-125,y:-31,
                    width:250,height:62,
                    rx:entity.kind==='person'?22:9
                }));

                const label=String(entity.label);

                const splitAt=label.length>28?
                    label.lastIndexOf(' ',28):-1;

                if(splitAt>5){
                    el.append(
                        text(0,-7,label.slice(0,splitAt),
                            'ao-name'),
                        text(0,10,short(label.slice(splitAt+1),29),
                            'ao-name')
                    );
                }else{
                    el.append(text(
                        0,1,short(label,31),'ao-name'
                    ));
                }

                el.append(
                    text(0,24,g?
                        g.edges.length+' εγγραφές':
                        'Κεντρική οντότητα','ao-kind'),
                    S('title',{},label)
                );

                if(g)action(
                    el,label,()=>openPeer(entity)
                );

                nodes.append(el);
            }

            function edge(g,x,y,leftSide){
                const el=S('g',{class:'ao-edge'});

                const a=leftSide?
                    {x:x+125,y}:{x:cx+125,y:cy};

                const b=leftSide?
                    {x:cx-125,y:cy}:{x:x-125,y};

                const mid=(a.x+b.x)/2;

                const d=`M ${a.x} ${a.y} C ${mid} ${a.y}, ${mid} ${b.y}, ${b.x} ${b.y}`;

                const reported=g.edges.every(
                    e=>e.event?.status==='reported'
                );

                el.append(
                    S('path',{
                        d,
                        class:'ao-line '+(
                            reported||pilot?'reported':''
                        ),
                        'marker-end':`url(#${markerId})`
                    }),
                    S('path',{d,class:'ao-hit'}),
                    S('title',{},
                        [...new Set(g.edges.map(
                            e=>e.type
                        ))].join(' · ')
                    )
                );

                const mx=leftSide?335:785;
                const my=y;

                el.append(
                    S('circle',{
                        cx:mx,cy:my,r:13,
                        class:'ao-badge'
                    }),
                    text(mx,my+4,g.edges.length,
                        'ao-number')
                );

                action(
                    el,'Τεκμήρια: '+g.peer.label,
                    ()=>inspect(g)
                );

                lines.append(el);

                node(g.peer,x,y,g);
            }

            left.forEach((g,i)=>{
                edge(
                    g,155,
                    cy+(i-(left.length-1)/2)*86,true
                );
            });

            right.forEach((g,i)=>{
                edge(
                    g,965,
                    cy+(i-(right.length-1)/2)*86,false
                );
            });

            node(n,cx,cy,null);

            if(!left.length&&!right.length){
                nodes.append(text(
                    cx,cy+100,
                    'Δεν υπάρχουν σχέσεις με ασφαλή κατεύθυνση.',
                    'ao-column'
                ));
            }

            stage.append(svg);
            scale();

            const prev=B('← Προηγούμενοι',()=>{
                page--;
                draw();
            });

            const next=B('Επόμενοι →',()=>{
                page++;
                draw();
            });

            prev.disabled=page===0;
            next.disabled=(page+1)*size>=count;

            pagination.append(
                prev,
                E('span',
                    'Σελίδα '+(page+1)+' / '+
                    Math.max(1,Math.ceil(count/size))
                ),
                next
            );
        }

        box.append(toolbar,stage,pagination);

        draw();

        requestAnimationFrame(()=>{
            if(stage.isConnected){
                zoom=Math.max(
                    .4,Math.min(1,stage.clientWidth/w)
                );

                scale();
            }
        });

        const lists=E('div',null,'ao-lists');

        for(const [id,title] of Object.entries(titles)){
            const card=E('section',null,'ao-list');

            card.append(
                E('h3',title+' · '+categories[id].length)
            );

            if(!categories[id].length){
                card.append(E('p',
                    'Δεν υπάρχουν καταχωρισμένες σχέσεις.'
                ));
            }

            for(const g of categories[id]){
                const row=E('div',null,'ao-row');

                row.append(
                    B(g.peer.label+' →',
                        ()=>openPeer(g.peer),'ao-link'),
                    E('small',
                        [...new Set(g.edges.map(e=>
                            [
                                e.type,
                                e.event?.date||e.event?.year,
                                amount(e.event||{})
                            ].filter(Boolean).join(' · ')
                        ))].join(' / ')
                    ),
                    B('Τεκμήρια ('+g.edges.length+')',
                        ()=>inspect(g))
                );

                card.append(row);
            }

            lists.append(card);
        }

        box.append(
            E('p',
                'Οι σχέσεις αβέβαιης κατεύθυνσης εμφανίζονται '+
                'στον κατάλογο χωρίς βέλος ιδιοκτησίας. '+
                'Ιστορική καταχώριση δεν σημαίνει σημερινή ιδιοκτησία.',
                'ao-note'
            ),
            lists,inspector
        );
    }

    function qa(){
        function check(expected,predicate,dir='out'){
            const actual=role({
                dir,type:predicate,
                event:{predicate}
            });

            if(actual!==expected){
                throw Error(
                    predicate+' '+dir+
                    ': '+actual+' != '+expected
                );
            }
        }

        check('holdings','owns');
        check('owners','owns','in');
        check('holdings','shareholder_of');
        check('owners','shareholder_of','in');
        check('owners','owned_by');
        check('holdings','owned_by','in');
        check('owners','subsidiary_of');
        check('holdings','parent_company_of');
        check('owners','has_shareholder');
        check('uncertain','cofounder_of');
        check('uncertain','president_of');
        check('uncertain','not owner of');
        check('uncertain','possible shareholder of');
        check('uncertain','owns','self');

        if(amount({value:40,unit:'%'})!=='40%'){
            throw Error('Percentage QA failed');
        }

        if(amount({value:40,unit:'USD'})!==''){
            throw Error('Currency as percentage QA failed');
        }

        const peer={id:'2',kind:'organization',label:'B'};

        const test=group([
            {peer,dir:'out',type:'owns'},
            {peer,dir:'out',type:'owns'},
            {peer,dir:'in',type:'owns'}
        ]);

        if(test.length!==2){
            throw Error('Directional grouping QA failed');
        }

        return true;
    }

    return {render,explicit,role,qa};

})();

AG26.qa();

const AG25 = (() => {
    const titles={
        parents:'Γονείς',
        siblings:'Αδέλφια',
        partners:'Σύζυγοι και σύντροφοι',
        children:'Παιδιά',
        other:'Λοιποί συγγενείς',
        uncertain:'Μη προσδιορισμένη συγγενική θέση'
    };

    function norm(s){
        return String(s||'').normalize('NFD')
            .replace(/\p{M}/gu,'')
            .toLowerCase()
            .replace(/ς/g,'σ')
            .replace(/[_-]/g,' ')
            .replace(/\s+/g,' ')
            .trim();
    }

    const negative=s=>
        /\b(not|alleged|possible|suspected|denied|former)\b/.test(norm(s))
        || /δεν |πιθαν|φερομεν|ανεπιβεβαιωτ/.test(norm(s));

    function role(e){
        const r=e.event||{};
        const values=[r.predicate,r.action,e.type]
            .filter(Boolean).map(norm);

        if(values.some(negative))return 'uncertain';

        if(e.dir==='self')return 'uncertain';

        const out=e.dir==='out';

        if(!out&&e.dir!=='in')return 'uncertain';

        const matches=terms=>values.some(
            v=>terms.map(norm).includes(v)
        );

        if(matches([
            'father of','mother of','parent of',
            'is father of','is mother of','is parent of',
            'πατέρας του','μητέρα του','γονέας του',
            'πατέρας της','μητέρα της','γονέας της'
        ])){
            return out?'children':'parents';
        }

        if(matches([
            'son of','daughter of','child of',
            'is son of','is daughter of','is child of',
            'has father','has mother','has parent',
            'γιος του','υιός του','κόρη του',
            'γιος της','κόρη της','τέκνο του','τέκνο της'
        ])){
            return out?'parents':'children';
        }

        if(matches([
            'has child','has son','has daughter'
        ])){
            return out?'children':'parents';
        }

        if(matches([
            'brother','brother of','sister','sister of',
            'sibling','sibling of',
            'has brother','has sister','has sibling',
            'αδελφός','αδελφή','αδερφός','αδερφή',
            'αδελφός του','αδελφή του',
            'αδελφός της','αδελφή της'
        ])){
            return 'siblings';
        }

        if(matches([
            'spouse','spouse of','wife','wife of',
            'husband','husband of','married',
            'married to','marriage','marriage to',
            'σύζυγος','σύζυγος του','σύζυγος της',
            'παντρεμένος με','παντρεμένη με',
            'γάμος με'
        ])){
            return 'partners';
        }

        if(matches([
            'cousin','cousin of','uncle','uncle of',
            'aunt','aunt of','nephew','niece',
            'grandfather','grandmother','grandchild',
            'relative','relative of',
            'ξάδελφος','ξαδέλφη','ξάδερφος',
            'θείος','θεία','ανιψιός','ανιψιά',
            'παππούς','γιαγιά','εγγόνι',
            'συγγενής','πεθερός','πεθερά'
        ])){
            return 'other';
        }

        return 'uncertain';
    }

    const K=n=>JSON.stringify([
        n.kind||'unknown',String(n.id),n.label
    ]);

    function groups(edges){
        const m=new Map();

        for(const e of edges){
            const id=K(e.peer);

            if(!m.has(id)){
                m.set(id,{id,peer:e.peer,edges:[]});
            }

            m.get(id).edges.push(e);
        }

        return [...m.values()].map(g=>{
            const roles=new Set(
                g.edges.map(role)
            );

            roles.delete('uncertain');

            return {
                ...g,
                role:roles.size===1?
                    [...roles][0]:'uncertain',
                conflict:roles.size>1
            };
        }).sort((a,b)=>
            a.peer.label.localeCompare(b.peer.label,'el')
        );
    }

    function B(t,f,c){
        const b=E('button',t,c);
        b.type='button';
        b.onclick=()=>Promise.resolve().then(f).catch(err);
        return b;
    }

    function S(tag,attrs={},text){
        const el=document.createElementNS(
            'http://www.w3.org/2000/svg',tag
        );

        for(const [k,v] of Object.entries(attrs)){
            el.setAttribute(k,String(v));
        }

        if(text!=null)el.textContent=text;
        return el;
    }

    function split(text){
        const lines=[];
        let line='';

        for(const w of String(text).split(/\s+/)){
            if(line&&(line+' '+w).length>24){
                lines.push(line);
                line=w;
            }else{
                line+=(line?' ':'')+w;
            }
        }

        if(line)lines.push(line);

        return lines.slice(0,2).map((s,i)=>
            s.length>27||(i===1&&lines.length>2)?
                s.slice(0,26)+'…':s
        );
    }

    function render(host,n,edges,openPeer,evidence,pilot=false){
        const peers=groups(edges);

        const by=new Map(
            Object.keys(titles).map(k=>[k,[]])
        );

        for(const g of peers){
            by.get(g.role).push(g);
        }

        const box=E('section',null,'af-box');

        box.append(
            E('small','ATLAS / FAMILY EXPLORER'),
            E('h2','Οικογενειακό δίκτυο'),
            E('p',
                pilot?
                'Ονομασίες Pilot χωρίς επιβεβαιωμένη ταυτοποίηση.':
                'Καταγεγραμμένες συγγένειες της επιλεγμένης ταυτότητας.'
            ),
            E('p',
                peers.length+' συνδεδεμένες οντότητες · '+
                edges.length+' εγγραφές. '+
                'Δεν συμπληρώνονται αυτόματα συγγενικά κενά.'
            )
        );

        host.append(box);

        const info=E('div',null,'af-inspector');
        const stage=E('div',null,'af-stage');
        const tools=E('div',null,'actions');
        const counts=E('div',null,'af-counts');

        function inspect(g){
            info.replaceChildren(
                E('small','ΤΕΚΜΗΡΙΑ ΣΥΓΓΕΝΕΙΑΣ'),
                E('h3',g.peer.label),
                E('p',titles[g.role]),
                B(
                    'Μετάβαση στο προφίλ και τον γράφο →',
                    ()=>openPeer(g.peer),
                    'ag-primary'
                )
            );

            if(g.conflict){
                info.append(E('p',
                    'Οι εγγραφές δηλώνουν διαφορετικές '+
                    'συγγενικές θέσεις. Απαιτείται έλεγχος.'
                ));
            }

            for(const e of g.edges){
                info.append(evidence(e.event));
            }

            info.scrollIntoView({block:'nearest'});
        }

        for(const [k,title] of Object.entries(titles)){
            const c=E('div',null,'af-stat');
            c.append(
                E('strong',by.get(k).length),
                E('small',title)
            );
            counts.append(c);
        }

        box.append(counts);

        if(!peers.length){
            box.append(E('p',
                'Δεν υπάρχουν ταξινομημένες οικογενειακές '+
                'σχέσεις στις φορτωμένες εγγραφές.'
            ));
            return;
        }

        let zoom=1;

        const visible=new Map(
            [...by].map(([k,a])=>[k,a.slice(0,6)])
        );

        const width=Math.max(
            1000,
            visible.get('parents').length*200+100,
            visible.get('children').length*200+100,
            visible.get('other').length*200+100,
            visible.get('uncertain').length*200+100,
            (visible.get('siblings').length+
             visible.get('partners').length+1)*200+100
        );

        const cx=width/2;
        const cy=300;
        const height=890;

        const svg=S('svg',{
            viewBox:`0 0 ${width} ${height}`,
            role:'group',
            'aria-label':'Γενεαλογικός γράφος'
        });

        function applyZoom(){
            svg.setAttribute('width',width*zoom);
            svg.setAttribute('height',height*zoom);
        }

        tools.append(
            B('−',()=>{
                zoom=Math.max(.4,zoom/1.2);
                applyZoom();
            }),
            B('+',()=>{
                zoom=Math.min(2.5,zoom*1.2);
                applyZoom();
            }),
            B('Προσαρμογή',()=>{
                zoom=Math.max(.4,
                    Math.min(1,stage.clientWidth/width)
                );
                applyZoom();
            }),
            B('100%',()=>{
                zoom=1;
                applyZoom();
            }),
            E('small','Κλικ στο όνομα: μετάβαση · Κλικ στη γραμμή: τεκμήρια')
        );

        box.append(tools,stage);

        stage.append(svg);

        const edgesLayer=S('g');
        const nodesLayer=S('g');

        svg.append(edgesLayer,nodesLayer);

        function text(x,y,t,cls){
            return S('text',{
                x,y,
                'text-anchor':'middle',
                class:cls
            },t);
        }

        function interactive(el,label,fn){
            el.setAttribute('role','button');
            el.setAttribute('tabindex','0');
            el.setAttribute('aria-label',label);

            el.addEventListener('click',fn);

            el.addEventListener('keydown',ev=>{
                if(ev.key==='Enter'||ev.key===' '){
                    ev.preventDefault();
                    fn();
                }
            });
        }

        function node(entity,x,y,g){
            const el=S('g',{
                transform:`translate(${x} ${y})`,
                class:'af-node '+(g?'':'af-center')
            });

            el.append(S('rect',{
                x:-85,y:-34,width:170,height:68,rx:14
            }));

            const lines=split(entity.label);

            lines.forEach((s,i)=>{
                el.append(text(
                    0,-8+i*16,s,'af-name'
                ));
            });

            el.append(
                text(
                    0,25,
                    g?titles[g.role]:'Κεντρικό πρόσωπο',
                    'af-node-role'
                ),
                S('title',{},entity.label)
            );

            if(g){
                interactive(
                    el,entity.label,
                    ()=>Promise.resolve()
                        .then(()=>openPeer(entity))
                        .catch(err)
                );
            }

            nodesLayer.append(el);
        }

        function connection(g,x,y){
            const dx=x-cx,dy=y-cy;
            const d=Math.hypot(dx,dy)||1;
            const ux=dx/d,uy=dy/d;

            const trim=Math.min(
                85/Math.max(Math.abs(ux),.0001),
                34/Math.max(Math.abs(uy),.0001)
            );

            const x1=cx+ux*trim;
            const y1=cy+uy*trim;
            const x2=x-ux*trim;
            const y2=y-uy*trim;

            const reported=g.edges.every(
                e=>e.event?.status==='reported'
            );

            const el=S('g',{class:'af-edge'});

            const attrs={x1,y1,x2,y2};

            el.append(
                S('line',{
                    ...attrs,
                    class:'af-line '+(
                        reported||pilot?'af-reported':''
                    )
                }),
                S('line',{...attrs,class:'af-hit'}),
                S('title',{},
                    g.edges.map(e=>e.type).join(' · ')
                )
            );

            const mx=(x1+x2)/2,my=(y1+y2)/2;

            el.append(
                S('circle',{
                    cx:mx,cy:my,r:12,class:'af-badge'
                }),
                text(mx,my+4,g.edges.length,'af-number')
            );

            interactive(
                el,'Τεκμήρια: '+g.peer.label,
                ()=>inspect(g)
            );

            edgesLayer.append(el);
            node(g.peer,x,y,g);
        }

        function band(role,y,titleY){
            const items=visible.get(role);

            if(!items.length)return;

            nodesLayer.append(text(
                cx,titleY,titles[role].toUpperCase(),
                'af-band'
            ));

            items.forEach((g,i)=>{
                connection(
                    g,
                    cx+(i-(items.length-1)/2)*200,
                    y
                );
            });
        }

        band('parents',105,40);

        const siblings=visible.get('siblings');
        const partners=visible.get('partners');

        const midCount=Math.max(
            siblings.length,partners.length
        );

        const available=(width/2-110);

        const step=Math.min(
            200,
            available/Math.max(midCount,1)
        );

        // Expand horizontal spacing by drawing excess
        // peers in the full clickable list below.
        const sideCap=Math.max(
            1,Math.floor(available/185)
        );

        siblings.slice(0,sideCap).forEach((g,i)=>{
            connection(g,cx-(i+1)*Math.max(185,step),cy);
        });

        partners.slice(0,sideCap).forEach((g,i)=>{
            connection(g,cx+(i+1)*Math.max(185,step),cy);
        });

        band('children',490,425);
        band('other',650,585);
        band('uncertain',810,745);

        node(n,cx,cy,null);

        applyZoom();

        requestAnimationFrame(()=>{
            if(stage.isConnected){
                zoom=Math.max(
                    .4,Math.min(1,stage.clientWidth/width)
                );
                applyZoom();
                stage.scrollLeft=
                    Math.max(0,(stage.scrollWidth-stage.clientWidth)/2);
            }
        });

        box.append(
            E('p',
                'Οι γραμμές δηλώνουν καταγεγραμμένες σχέσεις, '+
                'όχι πλήρες βιολογικό οικογενειακό δέντρο. '+
                'Η διάταξη δεν συνδέει αυτομάτως τους γονείς '+
                'μεταξύ τους ούτε αποδίδει κοινή γονεϊκότητα.',
                'af-note'
            ),
            E('p',
                'Ο γράφος περιορίζει τους κόμβους ανά κατηγορία. '+
                'Ο πλήρης κατάλογος ακολουθεί.',
                'af-note'
            )
        );

        const cards=E('div',null,'af-groups');

        for(const [k,title] of Object.entries(titles)){
            const list=by.get(k);

            if(!list.length)continue;

            const card=E('div',null,'af-group');

            card.append(
                E('h3',title+' · '+list.length)
            );

            for(const g of list){
                const row=E('div',null,'af-row');

                row.append(
                    B(
                        g.peer.label+' →',
                        ()=>openPeer(g.peer),
                        'af-link'
                    ),
                    E('small',
                        [...new Set(
                            g.edges.map(e=>
                                [
                                    e.type,
                                    e.event?.date||e.event?.year
                                ].filter(Boolean).join(' · ')
                            )
                        )].join(' / ')
                    ),
                    B(
                        'Τεκμήρια ('+g.edges.length+')',
                        ()=>inspect(g)
                    )
                );

                card.append(row);
            }

            cards.append(card);
        }

        info.append(
            E('h3','Τεκμηρίωση συγγενικών σχέσεων'),
            E('p','Επίλεξε σύνδεση για να δεις τις εγγραφές της.')
        );

        box.append(cards,info);
    }

    function qa(){
        function check(expected,predicate,dir='out'){
            const actual=role({
                dir,type:predicate,
                event:{predicate}
            });

            if(actual!==expected){
                throw Error(
                    predicate+' '+dir+
                    ': '+actual+' != '+expected
                );
            }
        }

        check('children','father of');
        check('parents','father of','in');
        check('parents','daughter of');
        check('children','daughter of','in');
        check('parents','has father');
        check('children','has child');
        check('siblings','brother of');
        check('partners','married to');
        check('other','cousin');
        check('uncertain','not father of');
        check('uncertain','possible father of');
        check('uncertain','father');
        check('uncertain','same surname');
        check('uncertain','father of','self');
        check('parents','γιος του');
        check('children','μητέρα του');

        const peer={id:'2',kind:'person',label:'B'};

        const conflict=groups([
            {peer,dir:'out',type:'father of'},
            {peer,dir:'out',type:'son of'}
        ]);

        if(conflict.length!==1||
           conflict[0].role!=='uncertain'||
           !conflict[0].conflict){
            throw Error('Conflicting roles QA failed');
        }

        return true;
    }

    return {role,render,qa,negative};
})();

AG25.qa();

const AG23 = (() => {

    const defs = [
        ['family','Οικογένεια','Συγγενικές σχέσεις','ΟΙΚ'],
        ['ownership','Ιδιοκτησίες και κεφάλαιο','Μετοχές, περιουσία, ιδιοκτησία','ΚΕΦ'],
        ['orgs','Οργανισμοί','Όλοι οι συνδεδεμένοι φορείς','ΟΡΓ'],
        ['management','Διοικήσεις','Διοικητικές και διευθυντικές θέσεις','ΔΣ'],
        ['finance','Οικονομικές σχέσεις','Δάνεια, χρηματοδοτήσεις, εγγυήσεις','ΟΙΚΟΝ'],
        ['membership','Θεσμικές συμμετοχές','Μέλη και συμμετοχές σε φορείς','ΜΕΛ'],
        ['career','Εργασία και εκπαίδευση','Επαγγελματική και ακαδημαϊκή πορεία','ΕΡΓ'],
        ['public','Διορισμοί και δημόσιες πράξεις','Δημόσιες και διοικητικές σχέσεις','ΔΗΜ'],
        ['other','Λοιπές σχέσεις','Σχέσεις χωρίς ασφαλή ταξινόμηση','ΛΟΙ']
    ];

    function norm(x){
        return String(x||'')
            .normalize('NFD')
            .replace(/\p{M}/gu,'')
            .toLowerCase()
            .replace(/ς/g,'σ')
            .replace(/[_-]/g,' ');
    }

    
        function classify(edge){
            
        if(AG27.explicit(edge)){
            return 'finance';
        }

        if(AG26.explicit(edge)){
        
                return 'ownership';
            }
        
        
        const r=edge.event||{};

        if([r.action,r.predicate].filter(Boolean)
            .some(AG25.negative)){
            return 'other';
        }

        if(r.subject?.kind==='person'&&
           r.object?.kind==='person'&&
           AG25.role(edge)!=='uncertain'){
            return 'family';
        }
        
        const text=norm([
            r.action,r.predicate
        ].filter(Boolean).join(' '));

        const words=text.match(/\p{L}+/gu)||[];

        const has=(...roots)=>words.some(
            w=>roots.some(root=>w.startsWith(norm(root)))
        );

        const exact=(...items)=>words.some(
            w=>items.map(norm).includes(w)
        );

        const a=r.subject?.kind;
        const b=r.object?.kind;

        const persons=a==='person'&&b==='person';

        const institution=['organization','government'];

        const org= institution.includes(a) ||
                   institution.includes(b);

        if(!org && (
            has(
                'συγγεν','συζυγ','αδελφ','αδερφ',
                'πατερα','μητερα','θυγατερα',
                'εγγον','ξαδελφ','ξαδερφ',
                'γονε','ανιψ','πεθερ','γαμπρ',
                'νυφ','οικογενεια',
                'spouse','married','marriage',
                'husband','wife','father','mother',
                'brother','sister','daughter',
                'cousin','nephew','niece',
                'grandfather','grandmother',
                'grandchild','kinship','sibling'
            ) ||
            exact('υιοσ','γιοσ','son') ||
            (persons && has('parent','child','children','family'))
        )){
            return 'family';
        }

        if(
            has(
                'ιδιοκτη','μετοχ','μετοχικ',
                'μετοχολογ','ακινητ','περιουσ',
                'shareholder','shareholding',
                'ownership','owner','owned',
                'property','realestate','equity',
                'subsidiary','θυγατρικ'
            ) ||
            text.includes('συμμετοχη στο κεφαλαιο') ||
            text.includes('parent company') ||
            text.includes('capital stake') ||
            text.includes('beneficial owner')
        ){
            return 'ownership';
        }

        if(has(
            'δανει','πιστωσ','χρηματοδοτ',
            'εγγυη','χορηγι','δωρε',
            'επιχορηγ','πληρωμ','εκταμιευ',
            'οφειλ','υποθηκ',
            'loan','lending','borrow',
            'financ','credit','guarant',
            'donat','grant','payment',
            'mortgage','debt','disburse'
        )){
            return 'finance';
        }

        if(has(
            'προεδρ','αντιπροεδρ','διοικητ',
            'διευθυντ','διαχειριστ',
            'chairman','chairperson','chairwoman',
            'president','director','executive',
            'manager','management','trustee'
        ) ||
            text.includes('board member') ||
            text.includes('board of directors') ||
            text.includes('διοικητικο συμβουλιο')
        ){
            return 'management';
        }

        if(has(
            'διορισ','εκλογ','κυβερνητικ',
            'υπουργ','βουλευτ','πρεσβευτ',
            'appoint','election','elected',
            'minister','ambassador','parliament'
        )){
            return 'public';
        }

        if(has(
            'εργαζ','εργοδοτ','απασχολ',
            'σπουδ','αποφοιτ','καθηγητ',
            'διδασκ','φοιτητ','εκπαιδευ',
            'employ','worked','studied',
            'graduat','professor','student',
            'teacher','education'
        )){
            return 'career';
        }

        if(has(
            'μελοσ','μελη','εγγραφη',
            'membership','member','affiliat',
            'joined'
        )){
            return 'membership';
        }

        return 'other';
    }

    const orgPeer=e=>[
        'organization','government'
    ].includes(e.peer?.kind);

    const K=n=>JSON.stringify([
        n.kind||'unknown',String(n.id),n.label
    ]);

    function B(text,fn,cls){
        const b=E('button',text,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve().then(fn).catch(err);
        return b;
    }

    function peerGroups(edges){
        const map=new Map();

        for(const e of edges){
            const id=K(e.peer);

            if(!map.has(id)){
                map.set(id,{peer:e.peer,edges:[]});
            }

            map.get(id).edges.push(e);
        }

        return [...map.values()].sort(
            (a,b)=>b.edges.length-a.edges.length ||
                a.peer.label.localeCompare(b.peer.label,'el')
        );
    }

    function relationText(e){
        const r=e.event||{};

        const arrow=e.dir==='out'?'→':
                    e.dir==='in'?'←':'↔';

        const date=[
            r.date||r.year,
            r.end
        ].filter(Boolean).join('–');

        return [
            arrow,
            r.action||r.predicate||e.type,
            date
        ].filter(Boolean).join(' ');
    }

    function mount(host,n,edges,options){
        const groups=new Map(
            defs.map(([id])=>[id,[]])
        );

        for(const e of edges){
            groups.get(classify(e)).push(e);

            if(orgPeer(e)){
                groups.get('orgs').push(e);
            }
        }

        groups.set('all',edges);

        const header=E('div',null,'ai-profile-head');

        header.append(
            E('small','ATLAS / ENTITY INTELLIGENCE'),
            E('h2','Χάρτης σχέσεων'),
            E('p',
                peerGroups(edges).length+
                ' συνδεδεμένες οντότητες · '+
                edges.length+' καταγεγραμμένες σχέσεις'
            )
        );

        const summary=E('div',null,'ai-metrics');

        for(const [id,title] of [
            ['family','Οικογενειακές συνδέσεις'],
            ['ownership','Ιδιοκτησία και κεφάλαιο'],
            ['orgs','Συνδεδεμένοι οργανισμοί'],
            ['finance','Οικονομικές συνδέσεις']
        ]){
            const m=B('',()=>select(id,true),'ai-metric');

            m.append(
                E('strong',peerGroups(groups.get(id)).length),
                E('span',title)
            );

            summary.append(m);
        }

        const note=E('p',
            'Τα πλήθη αφορούν τη φορτωμένη τεκμηρίωση. '+
            'Μηδενική καταχώριση δεν σημαίνει ανυπαρξία σχέσης. '+
            'Οι οργανισμοί εμφανίζονται και στις επιμέρους κατηγορίες.',
            'ai-note'
        );

        const cards=E('div',null,'ai-cards');

        const graphSection=E('section',null,'ai-graph-section');
        const graphTitle=E('div',null,'ai-graph-title');
        const graphHost=E('div');

        graphSection.append(graphTitle,graphHost);

        let selected=options.selected||'all';

        function select(id,scroll=false){
            if(id!=='timeline'&&!groups.has(id))id='all';

            selected=id;

            if(options.onSelect)options.onSelect(id);

            const def=defs.find(d=>d[0]===id);

            graphTitle.replaceChildren(
                E('small','ΕΠΙΛΕΓΜΕΝΗ ΟΨΗ ΔΙΚΤΥΟΥ'),
                
        E('h2',
            id==='timeline'?
            'Χρονική εξέλιξη':
            def?def[1]:'Πλήρες δίκτυο'
        ),
        B('Χρονογραμμή',()=>select('timeline',true)),
        
                B('Πλήρες δίκτυο',()=>select('all',true)),
                B('Επιστροφή στις κατηγορίες',()=>{
                    header.scrollIntoView({block:'start'});
                })
            );

            graphHost.replaceChildren();

            
        if(id==='timeline'){
            AG28.render(
                graphHost,n,edges,
                options.openPeer,
                (target,subset)=>{
                    options.draw(target,subset,'all');
                }
            );
        }else{
            options.draw(graphHost,groups.get(id),id);
        }
        

            for(const card of cards.children){
                card.classList.toggle(
                    'ai-active',
                    card.dataset.category===id
                );
            }

            if(scroll){
                graphSection.scrollIntoView({block:'start'});
            }
        }

        function peerRow(g){
            const row=E('div',null,'ai-peer');

            const button=B(
                g.peer.label+' →',
                ()=>options.openPeer(g.peer),
                'ai-peer-button'
            );

            const rels=[...new Set(
                g.edges.map(relationText)
            )];

            row.append(
                button,
                E('small',rels.slice(0,2).join(' · '))
            );

            if(rels.length>2){
                row.append(E('small',
                    '+'+(rels.length-2)+' ακόμη περιγραφές'
                ));
            }

            row.append(
                E('small',
                    g.edges.length+' εγγραφές'
                )
            );

            return row;
        }

        for(const [id,title,description,icon] of defs){
            const rows=groups.get(id);
            const peers=peerGroups(rows);

            const card=E('section',null,'ai-card');
            card.dataset.category=id;

            const titleRow=E('div',null,'ai-card-title');

            titleRow.append(
                E('span',icon,'ai-icon'),
                E('h3',title),
                E('strong',peers.length,'ai-count')
            );

            card.append(
                titleRow,
                E('p',description,'ai-description')
            );

            if(peers.length){
                card.append(
                    B(
                        'Άνοιγμα γράφου →',
                        ()=>select(id,true),
                        'ai-graph-button'
                    )
                );

                for(const g of peers.slice(0,4)){
                    card.append(peerRow(g));
                }

                if(peers.length>4){
                    const more=E('details');

                    more.append(
                        E('summary',
                            'Άλλες '+(peers.length-4)+' οντότητες'
                        )
                    );

                    more.ontoggle=()=>{
                        if(more.open && more.childElementCount===1){
                            for(const g of peers.slice(4)){
                                more.append(peerRow(g));
                            }
                        }
                    };

                    card.append(more);
                }
            }else{
                card.append(
                    E('p',
                        'Δεν υπάρχουν ταξινομημένες εγγραφές στη φορτωμένη προβολή.',
                        'ai-empty'
                    )
                );
            }

            cards.append(card);
        }

        const controls=E('div',null,'actions');

        controls.append(
            B(
                'Προβολή όλων των σχέσεων στον γράφο',
                ()=>select('all',true),
                'ag-primary'
            ),
            B(
                'Χρονική εξέλιξη δικτύου',
                ()=>select('timeline',true)
            )
        );

        if(options.loaded<options.total){
            controls.append(
                E('span',
                    'Μερική κάλυψη: '+
                    options.loaded+' / '+options.total,
                    'tag'
                )
            );
        }

        host.append(
            header,summary,note,cards,
            controls,graphSection
        );

        select(selected,false);

        return {graphSection};
    }

    function qa(){
        function check(expected,predicate,a='person',b='person'){
            const edge={
                peer:{kind:b,id:'2',label:'B'},
                event:{
                    predicate,
                    subject:{kind:a},
                    object:{kind:b}
                }
            };

            const actual=classify(edge);

            if(actual!==expected){
                throw Error(
                    predicate+': '+actual+' != '+expected
                );
            }
        }

        check('family','Σύζυγος');
        check('family','father of');
        check('family','parent of');
        check('ownership','parent company','organization','organization');
        check('ownership','shareholder','person','organization');
        check('ownership','Ιδιοκτήτης','person','organization');
        check('finance','Δανειοδότηση','organization','organization');
        check('finance','loan guarantee');
        check('management','board member','person','organization');
        check('management','Πρόεδρος','person','organization');
        check('membership','Μέλος','person','organization');
        check('career','Καθηγητής','person','organization');
        check('public','Διορισμός');
        check('other','met with');
        check('other','mentioned');

        const r={
            peer:{id:'B',label:'B',kind:'person'},
            event:{
                predicate:'mentioned',
                note:'brother and shareholder'
            }
        };

        if(classify(r)!=='other'){
            throw Error('Free-text inference QA failed');
        }

        const groups=peerGroups([
            {...r,dir:'in'},
            {...r,dir:'out'}
        ]);

        if(groups.length!==1||groups[0].edges.length!==2){
            throw Error('Peer grouping QA failed');
        }

        return true;
    }

    return {mount,classify,qa};
})();

AG23.qa();


/* ATLAS CONNECTED PROFILES 2.4 */

const AG24 = (() => {
    const categories = [
        ['family','Οικογένεια'],
        ['ownership','Ιδιοκτησίες και κεφάλαιο'],
        ['finance','Οικονομικές σχέσεις'],
        ['management','Διοικήσεις'],
        ['membership','Θεσμικές συμμετοχές'],
        ['career','Εργασία και εκπαίδευση'],
        ['public','Δημόσιες σχέσεις'],
        ['other','Λοιπές σχέσεις']
    ];

    const clean=x=>String(x??'').trim();

    function B(text,fn,cls){
        const b=E('button',text,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve().then(fn).catch(err);
        return b;
    }

    function partition(name,rows){
        const edges=[],observations=[],other=[];

        for(const r of rows){
            const a=clean(r.subject);
            const b=clean(r.object);

            if(a!==name&&b!==name)continue;

            if(r.kind==='financial_observation'){
                observations.push(r);
                continue;
            }

            if(r.kind!=='relation'||!a||!b){
                other.push(r);
                continue;
            }

            const peer=a===name?b:a;

            edges.push({
                peer:{
                    id:peer,label:peer,kind:'unknown'
                },
                dir:a===b?'self':a===name?'out':'in',
                type:r.predicate||'Χωρίς τύπο',
                event:r
            });
        }

        return {edges,observations,other};
    }

    function category(e){
        const text=clean(e.type).toLowerCase();

        if(/\b(not|alleged|possible|suspected|denied)\b/i.test(text)
            || /δεν |πιθαν|φερομεν|ανεπιβεβαιωτ/i.test(text)){
            return 'other';
        }

        return AG23.classify(e);
    }

    function grouped(edges){
        const groups=new Map(
            categories.map(([k])=>[k,[]])
        );

        for(const e of edges){
            const k=category(e);
            (groups.get(k)||groups.get('other')).push(e);
        }

        return groups;
    }

    function peers(edges){
        const m=new Map();

        for(const e of edges){
            const k=e.peer.label;

            if(!m.has(k)){
                m.set(k,{
                    label:k,edges:[]
                });
            }

            m.get(k).edges.push(e);
        }

        return [...m.values()].sort(
            (a,b)=>b.edges.length-a.edges.length ||
                a.label.localeCompare(b.label,'el')
        );
    }

    async function jump(name){
        await view('network');
        await network(name);

        $('net-focus').scrollIntoView({
            block:'start'
        });
    }

    function record(r){
        const card=E('article',null,'ac-record');

        card.append(
            E('small',[
                r.date||r.year||'Χωρίς χρονολογία',
                r.grade,r.evidence_status
            ].filter(Boolean).join(' · ')),
            E('h3',[
                r.subject,r.predicate,r.object
            ].filter(Boolean).join(' → '))
        );

        if(r.value!==null&&
           r.value!==undefined&&
           r.value!==''){

            card.append(
                E('strong',
                    String(r.value)+' '+(r.unit||''),
                    'ac-amount'
                )
            );
        }

        for(const t of [
            r.description,r.note,r.archive_ref,
            r.limit?'Όριο ερμηνείας: '+r.limit:''
        ]){
            if(t)card.append(E('p',t));
        }

        const tools=E('div',null,'actions');

        if(r.pk!=null){
            tools.append(
                B('Πλήρες τεκμήριο',()=>detail(r.pk))
            );
        }

        if(r.source){
            tools.append(urlLink(r.source));
        }

        card.append(tools);
        return card;
    }

    function financial(host,rows){
        const box=E('section',null,'ac-financial');

        box.append(
            E('h2','Οικονομικές παρατηρήσεις'),
            E('p',
                rows.length+' εγγραφές. Τα ποσά παρουσιάζονται '+
                'όπως καταγράφηκαν, χωρίς αυτόματη άθροιση '+
                'ή μετατροπή νομίσματος.'
            )
        );

        if(!rows.length){
            box.append(
                E('p','Δεν βρέθηκαν οικονομικές παρατηρήσεις.')
            );
        }

        const sorted=[...rows].sort(
            (a,b)=>clean(a.date||a.year)
                .localeCompare(clean(b.date||b.year))
        );

        const details=E('details');

        details.append(
            E('summary',
                'Προβολή οικονομικών εγγραφών · '+rows.length
            )
        );

        let rendered=false;

        details.ontoggle=()=>{
            if(details.open&&!rendered){
                rendered=true;

                for(const r of sorted){
                    details.append(record(r));
                }
            }
        };

        box.append(details);
        host.append(box);
    }

    function preview(host,name,data){
        const groups=grouped(data.edges);
        const grid=E('div',null,'ac-grid');

        for(const [id,title] of categories){
            const entries=peers(groups.get(id));

            if(!entries.length)continue;

            const card=E('div',null,'ac-category');

            card.append(
                E('h3',title),
                E('small',
                    entries.length+' ονομασίες · '+
                    groups.get(id).length+' εγγραφές'
                )
            );

            function item(p){
                const row=E('div',null,'ac-peer');

                const descriptions=[...new Set(
                    p.edges.map(e=>{
                        const r=e.event;

                        return [
                            e.dir==='out'?'→':'←',
                            e.type,
                            r.date||r.year
                        ].filter(Boolean).join(' ');
                    })
                )];

                row.append(
                    B(p.label+' →',()=>jump(p.label),'ac-link'),
                    E('small',descriptions.slice(0,2).join(' · '))
                );

                return row;
            }

            for(const p of entries.slice(0,4)){
                card.append(item(p));
            }

            if(entries.length>4){
                const more=E('details');
                more.append(E('summary',
                    'Άλλες '+(entries.length-4)+' ονομασίες'
                ));

                more.ontoggle=()=>{
                    if(more.open&&more.childElementCount===1){
                        for(const p of entries.slice(4)){
                            more.append(item(p));
                        }
                    }
                };

                card.append(more);
            }

            grid.append(card);
        }

        host.append(grid);
    }

    async function profile(host,n,isCurrent){
        const panel=E('section',null,'ac-profile');

        panel.append(
            E('small','ΠΡΟΣΘΕΤΟ ΙΣΤΟΡΙΚΟ ΥΛΙΚΟ'),
            E('h3','Συνδέσεις στο Pilot'),
            E('p',
                'Αναζήτηση εγγραφών με την ίδια ακριβή ονομασία. '+
                'Δεν θεωρούνται αυτομάτως η ίδια ιστορική ταυτότητα.',
                'ac-warning'
            )
        );

        const status=E('p','Ανάκτηση πρόσθετων εγγραφών…');
        const actions=E('div',null,'actions');
        const content=E('div');

        panel.append(status,actions,content);
        host.append(panel);

        actions.append(
            B('Άνοιγμα δικτύου Pilot',()=>jump(n.label))
        );

        try{
            const d=await api(
                'network?'+new URLSearchParams({
                    name:n.label,q:'',offset:0
                })
            );

            if(!isCurrent()||!panel.isConnected)return;

            if(!Array.isArray(d.timeline)){
                throw Error('Μη έγκυρη απόκριση Pilot');
            }

            const data=partition(n.label,d.timeline);

            status.textContent=
                peers(data.edges).length+' συνδεδεμένες ονομασίες · '+
                data.edges.length+' σχέσεις · '+
                data.observations.length+' οικονομικές παρατηρήσεις · '+
                data.other.length+' λοιπές εγγραφές '+
                'στην επιστρεφόμενη προβολή.';

            if(data.edges.length){
                const details=E('details');

                details.append(
                    E('summary','Εξερεύνηση πρόσθετων συνδέσεων')
                );

                preview(details,n.label,data);
                content.append(details);
                details.open=true;
            }

            if(data.observations.length){
                financial(content,data.observations);
            }

            if(!data.edges.length&&!data.observations.length){
                content.append(
                    E('p',
                        'Δεν βρέθηκαν πρόσθετες αντιστοιχίσεις '+
                        'στη συγκεκριμένη απόκριση.'
                    )
                );
            }

        }catch(e){
            if(isCurrent()){
                status.textContent=
                    'Αδυναμία ανάκτησης Pilot: '+e.message;
            }
        }
    }

    function pilot(host,name,rows,draw){
        const data=partition(name,rows);
        const groups=grouped(data.edges);

        const box=E('section',null,'ac-pilot');

        box.append(
            E('small','ATLAS / PILOT NETWORK'),
            E('h2','Κατηγορίες σχέσεων'),
            E('p',
                'Οι κατηγορίες βασίζονται στους καταγεγραμμένους '+
                'τύπους σχέσεων. Οι ονομασίες δεν έχουν '+
                'αυτομάτως ταυτοποιηθεί.'
            )
        );

        const controls=E('div',null,'ac-tabs');
        const canvas=E('div');
        const graphTitle=E('h3');

        let current='all';

        function select(id){
            current=id;

            const edges=(id==='all'||id==='timeline')?
                data.edges:(groups.get(id)||[]);

            const def=categories.find(d=>d[0]===id);

            graphTitle.textContent=
                (id==='timeline'?'Χρονική εξέλιξη':def?def[1]:'Πλήρες δίκτυο')+
                ' · '+peers(edges).length+' ονομασίες';

            canvas.replaceChildren();
            
        if(id==='timeline'){
            AG28.render(
                canvas,
                {id:name,label:name,kind:'unknown'},
                edges,
                p=>jump(p.label),
                (target,subset)=>{
                    draw(target,subset,'all');
                },
                true
            );
        }else{
            draw(canvas,edges,id);
        }
        

            for(const b of controls.children){
                b.classList.toggle(
                    'ac-active',
                    b.dataset.category===current
                );
            }
        }

        function tab(id,title,edges){
            const b=B(
                title+' · '+peers(edges).length,
                ()=>select(id)
            );

            b.dataset.category=id;
            controls.append(b);
        }

        
        tab('all','Όλες',data.edges);
        tab('timeline','Χρονογραμμή',data.edges);
        

        for(const [id,title] of categories){
            tab(id,title,groups.get(id));
        }

        box.append(controls);
        preview(box,name,data);
        box.append(graphTitle,canvas);
        host.append(box);

        select('all');

        financial(host,data.observations);

        if(data.other.length){
            const other=E('details');

            other.append(
                E('summary',
                    'Λοιπές εγγραφές · '+data.other.length
                )
            );

            other.ontoggle=()=>{
                if(other.open&&other.childElementCount===1){
                    for(const r of data.other){
                        other.append(record(r));
                    }
                }
            };

            host.append(other);
        }
    }

    function qa(){
        const rows=[
            {
                kind:'relation',
                subject:'A',object:'B',
                predicate:'shareholder'
            },
            {
                kind:'relation',
                subject:'C',object:'A',
                predicate:'brother'
            },
            {
                kind:'financial_observation',
                subject:'A',object:'Assets',
                value:500,unit:'USD'
            },
            {
                kind:'relation',
                subject:'X',object:'Y',
                predicate:'member'
            },
            {
                kind:'relation',
                subject:'A',object:'D',
                predicate:'not owner'
            }
        ];

        const d=partition('A',rows);

        if(d.edges.length!==3||
           d.observations.length!==1){
            throw Error('Pilot separation QA failed');
        }

        const g=grouped(d.edges);

        if(g.get('ownership').length!==1){
            throw Error('Ownership QA failed');
        }

        if(g.get('family').length!==1){
            throw Error('Family QA failed');
        }

        if(g.get('other').length!==1){
            throw Error('Negative relation QA failed');
        }

        if(d.edges[1].dir!=='in'){
            throw Error('Direction QA failed');
        }

        if(partition('Z',rows).edges.length!==0){
            throw Error('Exact-name QA failed');
        }

        return true;
    }

    return {profile,pilot,qa,jump};
})();

AG24.qa();


/* ATLAS IDENTITY INTELLIGENCE 2.9 */

const AG29 = (() => {

    const labels={
        person:'Φυσικό πρόσωπο',
        organization:'Οργανισμός',
        government:'Κρατικός φορέας',
        event:'Γεγονός',
        archive:'Αρχείο',
        publication:'Έκδοση',
        unknown:'Μη ταξινομημένη οντότητα'
    };

    const cache=new Map();
    const seenPages=new Set();
    const listeners=new Set();

    let offset=0;
    let total=null;
    let complete=false;
    let running=null;
    let stopRequested=false;
    let problem='';

    const valid=n=>
        n&&n.id!=null&&
        typeof n.label==='string'&&
        n.label.trim().length>0;

    const key=n=>JSON.stringify([
        n.kind||'unknown',
        String(n.id),n.label
    ]);

    function norm(s){
        return String(s??'')
            .normalize('NFD')
            .replace(/\p{M}/gu,'')
            .toLowerCase()
            .replace(/ς/g,'σ')
            .replace(/[^\p{L}\p{N}]+/gu,' ')
            .replace(/\s+/g,' ')
            .trim();
    }

    const greek={
        'α':'a','β':'v','γ':'g',
        'δ':'d','ε':'e','ζ':'z',
        'η':'i','θ':'th','ι':'i',
        'κ':'k','λ':'l','μ':'m',
        'ν':'n','ξ':'x','ο':'o',
        'π':'p','ρ':'r','σ':'s',
        'τ':'t','υ':'y','φ':'f',
        'χ':'ch','ψ':'ps','ω':'o'
    };

    function latin(s){
        const text=norm(s)
            .replace(/ου/g,'u')
            .replace(/αι/g,'e')
            .replace(/ει/g,'i')
            .replace(/οι/g,'i');

        return [...text].map(
            c=>greek[c]??c
        ).join('');
    }

    const compact=s=>
        latin(s).replace(/([a-z])\1+/g,'$1');

    const greekScript=s=>
        /[\u0370-\u03ff\u1f00-\u1fff]/u.test(
            String(s||'')
        );

    const tokens=s=>
        norm(s).split(' ').filter(Boolean);

    function sortedTokens(s){
        return tokens(s).sort().join(' ');
    }

    function compare(a,b){

        if(!valid(a)||!valid(b)){
            return null;
        }

        if(key(a)===key(b)){
            return null;
        }

        if(a.kind!==b.kind){
            return null;
        }

        const x=norm(a.label);
        const y=norm(b.label);

        if(!x||!y)return null;

        if(x===y){
            return {
                rank:100,
                reason:'Ίδια κανονικοποιημένη ονομασία'
            };
        }

        if(String(a.id)===String(b.id)){
            return {
                rank:95,
                reason:'Ίδιο αναγνωριστικό, διαφορετική ονομασία'
            };
        }

        if(tokens(x).length>1&&
           sortedTokens(x)===sortedTokens(y)){
            return {
                rank:85,
                reason:'Ίδιες λέξεις με διαφορετική σειρά'
            };
        }

        if(greekScript(a.label)!==
           greekScript(b.label)){

            if(latin(x)===latin(y)){
                return {
                    rank:75,
                    reason:'Πιθανή διαγλωσσική μεταγραφή'
                };
            }

            if(compact(x)===compact(y)){
                return {
                    rank:65,
                    reason:'Πιθανή ορθογραφική παραλλαγή μεταγραφής'
                };
            }
        }

        return null;
    }

    function searchMatch(n,q){
        const needle=norm(q);

        if(!needle)return true;

        const text=norm(
            n.label+' '+String(n.id)
        );

        if(text.includes(needle))return true;

        const l=latin(text);
        const t=latin(needle);

        if(l.includes(t))return true;

        return compact(text)
            .includes(compact(needle));
    }

    function group(n){
        if(n.kind==='person'){
            return 'people';
        }

        if([
            'organization','government'
        ].includes(n.kind)){
            return 'orgs';
        }

        return 'other';
    }

    function add(n){
        if(valid(n)){
            cache.set(key(n),n);
        }
    }

    function statusText(){
        return cache.size+
            ' διαφορετικές καταχωρίσεις οντοτήτων · '+
            offset+' / '+(total??'άγνωστο')+
            ' εξετασμένες εγγραφές μητρώου. '+
            (complete?
                'Η διαθέσιμη σελιδοποίηση ολοκληρώθηκε.':
                'Το ευρετήριο είναι ακόμη μερικό.'
            )+
            (problem?' '+problem:'');
    }

    function notify(){
        for(const f of listeners){
            try{
                f(statusText());
            }catch(_){}
        }
    }

    function reset(){
        if(running)return false;

        cache.clear();
        seenPages.clear();

        offset=0;
        total=null;
        complete=false;
        stopRequested=false;
        problem='';

        notify();

        return true;
    }

    async function scan(listener){

        if(listener){
            listeners.add(listener);
        }

        try{
            if(complete){
                notify();
                return;
            }

            if(!running){

                stopRequested=false;
                problem='';

                running=(async()=>{

                    try{
                        for(let i=0;i<150;i++){

                            if(stopRequested)break;

                            const d=await api(
                                'register?'+
                                new URLSearchParams({
                                    offset
                                })
                            );

                            if(!Array.isArray(d.events)){
                                throw Error(
                                    'Μη έγκυρη απόκριση μητρώου.'
                                );
                            }

                            const count=Number(d.total);

                            if(!Number.isInteger(count)||
                                count<0){
                                throw Error(
                                    'Μη έγκυρο πλήθος εγγραφών.'
                                );
                            }

                            if(total!==null&&
                               total!==count){
                                throw Error(
                                    'Το μητρώο άλλαξε. '+
                                    'Χρειάζεται επαναφορά του ευρετηρίου.'
                                );
                            }

                            total=count;

                            const rows=d.events;

                            if(!rows.length){

                                if(offset>=total){
                                    complete=true;
                                    break;
                                }

                                throw Error(
                                    'Πρόωρο τέλος σελιδοποίησης.'
                                );
                            }

                            const signature=JSON.stringify(
                                rows.map(r=>[
                                    r.pk,
                                    r.subject?.id,
                                    r.object?.id,
                                    r.predicate,
                                    r.date
                                ])
                            );

                            if(seenPages.has(signature)){
                                throw Error(
                                    'Επαναλαμβανόμενη σελίδα.'
                                );
                            }

                            if(offset+rows.length>total){
                                throw Error(
                                    'Ασυνεπές πλήθος εγγραφών.'
                                );
                            }

                            if(rows.length!==40&&
                               offset+rows.length<total){
                                throw Error(
                                    'Μη αναμενόμενο μέγεθος σελίδας.'
                                );
                            }

                            seenPages.add(signature);

                            for(const n of d.identities||[]){
                                add(n);
                            }

                            for(const r of rows){
                                add(r.subject);
                                add(r.object);
                            }

                            offset+=rows.length;

                            if(offset>=total){
                                complete=true;
                            }

                            notify();

                            if(complete)break;
                        }

                    }catch(e){
                        problem=e.message;
                    }finally{
                        running=null;
                        notify();
                    }

                })();
            }

            await running;

        }finally{
            if(listener){
                listeners.delete(listener);
            }
        }
    }

    function B(t,fn,cls){
        const b=E('button',t,cls);
        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    async function pilot(name){
        await view('network');
        await network(name);

        $('net-focus').scrollIntoView({
            block:'start'
        });
    }

    async function references(name){
        await view('network');
        await network('',name);

        $('net-hits').scrollIntoView({
            block:'start'
        });
    }

    async function identityNote(a,b){

        await view('notes');

        $('note-clear').click();

        $('note-title').value=
            'Έλεγχος ιστορικής ταυτότητας: '+
            a.label+' / '+b.label;

        $('note-body').value=[
            'ΥΠΟΨΗΦΙΑ ΑΝΤΙΣΤΟΙΧΙΣΗ',
            '',
            'Οντότητα Α: '+a.label,
            'Αναγνωριστικό Α: '+a.id,
            'Τύπος Α: '+a.kind,
            '',
            'Οντότητα Β: '+b.label,
            'Αναγνωριστικό Β: '+b.id,
            'Τύπος Β: '+b.kind,
            '',
            'Κατάσταση: προς διερεύνηση.',
            '',
            'Πρωτογενές τεκμήριο:',
            '',
            'Στοιχεία που στηρίζουν την ταύτιση:',
            '',
            'Στοιχεία που αντιτίθενται στην ταύτιση:',
            '',
            'Συμπέρασμα:'
        ].join('\n');

        $('note-title').scrollIntoView({
            block:'start'
        });
    }

    function shell(title,description,isCurrent){

        const box=E('details',null,'id-box');

        box.append(
            E('summary',title),
            E('p',description,'id-note')
        );

        const status=E('p',statusText(),'id-status');
        const tools=E('div',null,'actions');

        const load=B(
            complete?
                'Ευρετήριο ολοκληρωμένο':
                'Σάρωση μητρώου οντοτήτων',
            async()=>{

                load.disabled=true;

                await scan(text=>{
                    if(isCurrent()&&
                       box.isConnected){
                        status.textContent=text;
                    }
                });

                if(isCurrent()&&box.isConnected){
                    refresh();
                }
            },
            'ag-primary'
        );

        const stop=B('Παύση σάρωσης',()=>{
            stopRequested=true;
        });

        const restart=B(
            'Επαναφορά ευρετηρίου',
            ()=>{
                if(reset())refresh();
            }
        );

        tools.append(load,stop,restart);

        const input=E('input');

        input.placeholder=
            'Ελληνική ή ξενόγλωσση ονομασία…';

        const output=E('div',null,'id-results');
        const extra=E('div',null,'actions');

        box.append(
            status,tools,input,extra,output
        );

        let redraw=()=>{};

        function refresh(){
            status.textContent=statusText();

            load.disabled=complete||!!running;

            load.textContent=complete?
                'Ευρετήριο ολοκληρωμένο':
                offset?
                    'Συνέχιση σάρωσης':
                    'Σάρωση μητρώου οντοτήτων';

            redraw();
        }

        box.ontoggle=()=>{
            if(box.open)refresh();
        };

        return {
            box,input,output,extra,refresh,
            setRedraw:fn=>{redraw=fn;}
        };
    }

    function candidateRow(
        current,n,reason,openPeer
    ){

        const row=E('article',null,'id-candidate');

        row.append(
            E('small',
                labels[n.kind]||
                n.kind||
                'Άλλη οντότητα'
            ),
            B(n.label+' →',
                ()=>openPeer(n),'id-link'),
            E('p',
                'Αναγνωριστικό: '+String(n.id),
                'id-note'
            )
        );

        if(reason){
            row.append(
                E('span',reason,'id-reason')
            );
        }

        const tools=E('div',null,'actions');

        tools.append(
            B('Προφίλ και γράφος',()=>openPeer(n)),
            B('Pilot',()=>pilot(n.label)),
            B('Αναφορές',()=>references(n.label))
        );

        if(current&&key(current)!==key(n)){
            tools.append(
                B(
                    'Σημείωση ταυτοποίησης',
                    ()=>identityNote(current,n)
                )
            );
        }

        row.append(tools);

        return row;
    }

    function mount(host,n,openPeer,isCurrent){

        add(n);

        const ui=shell(
            'Ιστορική ταυτότητα και άλλες ονομασίες',
            'Εξερεύνηση πιθανών παραλλαγών της ίδιας '+
            'ονομασίας ή ιστορικής ταυτότητας. '+
            'Η ομοιότητα δεν αποτελεί απόδειξη ταύτισης.',
            isCurrent
        );

        ui.box.classList.add('id-profile');

        ui.extra.append(
            B(
                'Αναζήτηση ονομασίας στο Pilot',
                ()=>pilot(
                    ui.input.value.trim()||n.label
                )
            ),
            B(
                'Αναζήτηση στα έγγραφα',
                ()=>references(
                    ui.input.value.trim()||n.label
                )
            )
        );

        let limit=40;

        function redraw(){

            const q=ui.input.value.trim();

            const found=[];

            for(const candidate of cache.values()){

                if(key(candidate)===key(n))continue;

                if(candidate.kind!==n.kind)continue;

                const match=compare(n,candidate);

                if(q){
                    if(!searchMatch(candidate,q)){
                        continue;
                    }
                }else if(!match){
                    continue;
                }

                found.push({
                    node:candidate,
                    rank:match?.rank||0,
                    reason:match?.reason||
                        'Χειροκίνητη αναζήτηση'
                });
            }

            found.sort(
                (a,b)=>b.rank-a.rank||
                    a.node.label.localeCompare(
                        b.node.label,'el'
                    )
            );

            ui.output.replaceChildren(
                E('h3',
                    q?
                    'Αποτελέσματα αναζήτησης':
                    'Πιθανές εναλλακτικές ταυτότητες'
                ),
                E('p',
                    found.length+
                    ' υποψήφιες καταχωρίσεις. '+
                    (complete?
                        'Από το σαρωμένο μητρώο.':
                        'Από το μερικό ευρετήριο.'
                    ),
                    'id-note'
                )
            );

            if(!found.length){
                ui.output.append(
                    E('p',
                        'Δεν βρέθηκαν υποψήφιες '+
                        'ταυτότητες στα διαθέσιμα δεδομένα.'
                    )
                );
            }

            for(const f of found.slice(0,limit)){
                ui.output.append(
                    candidateRow(
                        n,f.node,
                        f.reason,openPeer
                    )
                );
            }

            if(found.length>limit){
                ui.output.append(
                    B('Περισσότερες καταχωρίσεις',()=>{
                        limit+=40;
                        redraw();
                    })
                );
            }
        }

        ui.setRedraw(redraw);

        ui.input.oninput=()=>{
            limit=40;
            redraw();
        };

        host.append(ui.box);

        ui.refresh();
    }

    function directory(
        host,before,g,openPeer,isCurrent
    ){

        const ui=shell(
            'Πλήρες ευρετήριο οντοτήτων',
            'Συγκέντρωση των οντοτήτων από όλες τις '+
            'διαθέσιμες σελίδες του μητρώου. '+
            'Αναζήτηση με ελληνική ή λατινική γραφή.',
            isCurrent
        );

        let limit=60;

        function redraw(){

            const q=ui.input.value;

            const rows=[...cache.values()]
                .filter(n=>
                    group(n)===g&&
                    searchMatch(n,q)
                )
                .sort((a,b)=>
                    a.label.localeCompare(
                        b.label,'el'
                    )
                );

            ui.output.replaceChildren(
                E('p',
                    rows.length+
                    ' καταχωρίσεις οντοτήτων. '+
                    (complete?
                        'Πλήρης διαθέσιμη σάρωση.':
                        'Μερική κάλυψη.'
                    ),
                    'id-note'
                )
            );

            for(const n of rows.slice(0,limit)){
                ui.output.append(
                    candidateRow(
                        null,n,'',openPeer
                    )
                );
            }

            if(rows.length>limit){
                ui.output.append(
                    B('Περισσότερες οντότητες',()=>{
                        limit+=60;
                        redraw();
                    })
                );
            }
        }

        ui.setRedraw(redraw);

        ui.input.oninput=()=>{
            limit=60;
            redraw();
        };

        ui.extra.append(
            B(
                'Αναζήτηση στο Pilot',
                ()=>{
                    const q=ui.input.value.trim();

                    if(q)return references(q);
                }
            )
        );

        
        host.insertBefore(
            B(
                'Διευρυμένο ευρετήριο ιστορικής γνώσης →',
                ()=>AG30.browse(
                    g==='people'?'person':
                    g==='orgs'?'organization':''
                ),
                'ag-primary'
            ),
            before
        );

        host.insertBefore(ui.box,before);
        

        ui.refresh();
    }

    function qa(){

        const p=(id,label,kind='person')=>({
            id,label,kind
        });

        function check(expected,actual,label){
            if(expected!==actual){
                throw Error(
                    label+': '+actual+
                    ' != '+expected
                );
            }
        }

        check(
            'αριστοτελησ ωνασησ',
            norm('Αριστοτέλης Ωνάσης'),
            'Greek normalization'
        );

        check(
            'onasis',
            latin('Ωνάσης'),
            'Greek transliteration'
        );

        check(
            100,
            compare(
                p('1','Γεώργιος Παπαδόπουλος'),
                p('2','ΓΕΩΡΓΙΟΣ ΠΑΠΑΔΟΠΟΥΛΟΣ')
            )?.rank,
            'Accent normalization'
        );

        check(
            85,
            compare(
                p('1','Γεώργιος Παπαδόπουλος'),
                p('2','Παπαδόπουλος Γεώργιος')
            )?.rank,
            'Token order'
        );

        check(
            75,
            compare(
                p('1','Ωνάσης'),
                p('2','Onasis')
            )?.rank,
            'Cross-script candidate'
        );

        check(
            65,
            compare(
                p('1','Ωνάσης'),
                p('2','Onassis')
            )?.rank,
            'Orthographic candidate'
        );

        check(
            null,
            compare(
                p('1','Ωνάσης'),
                p('1','Ωνάσης')
            ),
            'Identical record'
        );

        check(
            null,
            compare(
                p('1','Αλέξανδρος Ωνάσης'),
                p('2','Αριστοτέλης Ωνάσης')
            ),
            'Different persons'
        );

        check(
            null,
            compare(
                p('1','Atlas','person'),
                p('2','Atlas','organization')
            ),
            'Different entity kinds'
        );

        check(
            true,
            searchMatch(
                p('1','Αριστοτέλης Ωνάσης'),
                'Onassis'
            ),
            'Manual alias search'
        );

        check(
            'people',
            group(p('1','A')),
            'Person directory'
        );

        check(
            'orgs',
            group(
                p('1','A','government')
            ),
            'Organization directory'
        );

        if(key(p('1','A'))===
           key(p('2','A'))){
            throw Error(
                'Homonym separation QA failed'
            );
        }

        return true;
    }

    return {
        mount,directory,compare,
        norm,latin,searchMatch,qa
    };

})();

AG29.qa();


/* ATLAS KNOWLEDGE ENGINE 3.0.1 */


/* ATLAS ENTITY DISCOVERY 3.0.2 */


/* ATLAS RELATIONSHIP DISCOVERY 3.0.3 */


/* ATLAS IDENTITY AND EVIDENCE INTELLIGENCE 3.0.4 */


/* ATLAS FINANCIAL AND INSTITUTIONAL INTELLIGENCE 3.0.5 */


/* ATLAS OWNERSHIP CHAINS 3.0.6 */



/* ATLAS OWNERSHIP DISPLAY 3.0.6.2 */

const AG3062=(()=>{

    function B(t,f,c){
        const b=E('button',t,c);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(f).catch(err);
        return b;
    }

    function alternatives(host,rows){

        if(!rows?.length)return;

        const box=E('details',null,'ax306-side');

        box.append(
            E('summary',
                'Μετοχικά δεδομένα σε άλλες πιθανές ταυτότητες · '+
                rows.length
            ),
            E('p',
                'Οι παρακάτω καταχωρίσεις παραμένουν χωριστές. '+
                'Δεν προστίθενται αυτόματα στον τρέχοντα γράφο.',
                'ax306-note'
            )
        );

        for(const row of rows){

            const n=row.node;
            const card=E('div',null,'ax306-evidence');

            card.append(
                B(n.label+' →',
                    ()=>AG30.open(n.id),'ak-link'),
                E('small',n.namespace+' · '+n.kind),
                E('p',
                    row.direct.incoming+
                    ' εισερχόμενες και '+
                    row.direct.outgoing+
                    ' εξερχόμενες συνδέσεις'
                ),
                E('small',
                    n.decision||
                    'Υποψήφια ταύτιση προς έλεγχο'
                )
            );

            box.append(card);
        }

        box.open=true;
        host.append(box);
    }

    function evidence(host,r){

        if(r.amount!==null&&
           r.amount!==undefined&&
           r.amount!==''){

            host.append(
                E('strong',
                    String(r.amount)+' '+(r.unit||''),
                    'ax305-value'
                )
            );
        }

        if(r.share_class){

            host.append(
                E('small',
                    'Κατηγορία μετοχών: '+r.share_class
                )
            );
        }

        if(r.summary){

            host.append(
                E('p',r.summary)
            );
        }

        if(r.evidence_status){

            host.append(
                E('small',
                    'Χαρακτηρισμός πηγής: '+
                    r.evidence_status
                )
            );
        }

        if(r.identity_status){

            host.append(
                E('small',
                    'Καθεστώς ταυτότητας: '+
                    r.identity_status
                )
            );
        }
    }

    return {alternatives,evidence};

})();

const AG306=(()=>{

    const names={
        ownership:'Ιδιοκτησία',
        equity:'Μετοχική συμμετοχή',
        beneficial:'Πραγματικός δικαιούχος',
        corporate:'Μητρική / θυγατρική'
    };

    const reviews={
        accepted:'Αποδεκτός από ερευνητή',
        unreviewed:'Μη αξιολογημένος',
        contested:'Αμφισβητούμενος',
        rejected:'Απορριφθείς'
    };

    function B(t,f,c){

        const b=E('button',t,c);

        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(f).catch(err);

        return b;
    }

    function mount(host,seed,isCurrent){

        const box=E('section',null,'ax306');

        const status=E('p','Ανάκτηση αλυσίδων…');
        const body=E('div');

        const depth=E('select');

        for(const n of [1,2,3]){
            depth.append(
                new Option(n+' βαθμοί',String(n))
            );
        }

        depth.value='1';

        const category=E('select');

        category.append(
            new Option('Όλες οι κατηγορίες',''),
            ...Object.entries(names).map(
                ([k,t])=>new Option(t,k)
            )
        );

        const review=E('select');

        review.append(
            new Option(
                'Μη απορριφθέντες / μη αμφισβητούμενοι',
                '0'
            ),
            new Option(
                'Μόνο αποδεκτοί από ερευνητή',
                '1'
            )
        );

        const year=E('input');

        year.type='number';
        year.min='1';
        year.max='9999';
        year.step='1';
        year.placeholder='Όλα τα έτη';

        const controls=E(
            'div',null,'ax306-controls'
        );

        for(const [t,e] of [
            ['Βάθος',depth],
            ['Σχέση',category],
            ['Αξιολόγηση',review],
            ['Έτος',year]
        ]){

            const l=E('label',t);

            l.append(e);
            controls.append(l);
        }

        box.append(
            E('small','ATLAS / OWNERSHIP CHAINS'),
            E('h3',
                'Αλυσίδες ιδιοκτησίας και συμμετοχών'
            ),
            E('p',
                'Διαδρομές καταγεγραμμένων ισχυρισμών. '+
                'Δεν συνιστούν απόδειξη έμμεσης ιδιοκτησίας '+
                'ή ταυτόχρονης συμμετοχής. '+
                'Δεν συγχωνεύονται ομώνυμες ταυτότητες. '+
        'Οι αλυσίδες αταυτοποίητων ονομασιών είναι '+
        'ερευνητικές διαδρομές και όχι βεβαιωμένη '+
        'νομική συνέχεια. Δεν υπολογίζονται έμμεσα ποσοστά.',
                'ax306-note'
            ),
            controls,
            B('Ανανέωση',()=>load()),
            status,body
        );

        host.append(box);

        let ticket=0;

        async function load(){

            const t=++ticket;

            status.textContent=
                'Ανάκτηση αλυσίδων…';

            body.replaceChildren();

            try{

                const d=await api(
                    'ownership?'+
                    new URLSearchParams({
                        ...seed,
                        depth:depth.value,
                        category:category.value,
                        accepted:review.value,
                        year:year.value
                    })
                );

                if(
                    t!==ticket||
                    !isCurrent()||
                    !box.isConnected
                )return;

                
        AG3062.alternatives(
            body,d.alternatives
        );

        if(!d.node){
        

                    status.textContent=
                        'Δεν υπάρχει αντίστοιχη ταυτότητα '+
                        'στη βάση γνώσης.';

                    return;
                }

                status.textContent=
                    d.direct.incoming+
                    ' άμεσες συνδέσεις προς ιδιοκτήτες / μητρικές · '+
                    d.direct.outgoing+
                    ' άμεσες ιδιοκτησιακές / εταιρικές συνδέσεις '+
                    '(με τα επιλεγμένα φίλτρα).';

                if(d.truncated){

                    body.append(E(
                        'p',
                        'Η προβολή περιορίστηκε σε 60 '+
                        'διαδρομές ανά κατεύθυνση.',
                        'ax306-note'
                    ));
                }

                const inspector=E(
                    'div',null,'ax306-inspector'
                );

                inspector.append(
                    E('h4','Τεκμηρίωση ακμής'),
                    E('p',
                        'Επίλεξε το βέλος μιας σύνδεσης.'
                    )
                );

                function inspect(step){

                    inspector.replaceChildren(
                        E('h4',step.node.label),
                        E('p',
                            step.claim_count+
                            ' καταχωρίσεις σχέσεων'
                        )
                    );

                    for(const r of step.claims){

                        const card=E(
                            'article',null,
                            'ax306-evidence'
                        );

                        card.append(
                            E('strong',r.predicate),
                            E('small',
                                names[r.kind]+' · '+
                                (reviews[r.decision]||
                                 r.decision)
                            )
                        );

                        if(r.percent!==null){

                            card.append(
                                E(
                                    'strong',
                                    r.percent+'%',
                                    'ax306-percent'
                                )
                            );
                        }

                        
        AG3062.evidence(card,r);

        if(r.date||r.end){
        

                            card.append(
                                E('p',
                                    [r.date,r.end]
                                    .filter(Boolean)
                                    .join(' – ')
                                )
                            );
                        }

                        if(r.limit){

                            card.append(
                                E('p',String(r.limit))
                            );
                        }

                        card.append(
                            E('small',
                                r.collection+' · '+
                                r.locator
                            )
                        );

                        if(r.pk!=null){

                            card.append(
                                B(
                                    'Πλήρες τεκμήριο',
                                    ()=>detail(r.pk)
                                )
                            );
                        }

                        if(r.url){
                            card.append(urlLink(r.url));
                        }

                        card.append(AG304.claim(r));

                        inspector.append(card);
                    }

                    if(
                        step.claim_count>
                        step.claims.length
                    ){

                        inspector.append(
                            E('p',
                                'Εμφανίζονται έως 8 '+
                                'τεκμήρια ανά ακμή. '+
                                'Άνοιξε το αντίστοιχο προφίλ '+
                                'για τις υπόλοιπες εγγραφές.'
                            )
                        );
                    }

                    inspector.scrollIntoView({
                        block:'nearest'
                    });
                }

                function node(n,central=false){

                    const b=B(
                        n.label,
                        ()=>AG30.open(n.id),
                        'ax306-node'+
                        (central?' center':'')
                    );

                    b.title=n.namespace+' · '+n.kind;

                    return b;
                }

                for(const [side,title,arrow] of [

                    [
                        'incoming',
                        'Προς ιδιοκτήτες / μητρικές',
                        '←'
                    ],

                    [
                        'outgoing',
                        'Προς ιδιοκτησίες / θυγατρικές',
                        '→'
                    ]

                ]){

                    const panel=E(
                        'details',null,'ax306-side'
                    );

                    panel.open=true;

                    const paths=d[side];

                    panel.append(
                        E('summary',
                            title+' · '+
                            paths.length+' διαδρομές'
                        )
                    );

                    if(!paths.length){

                        panel.append(
                            E('p',
                                'Δεν βρέθηκε διαδρομή '+
                                'με αυτά τα φίλτρα.'
                            )
                        );
                    }

                    const rows=E('div');

                    panel.append(rows);

                    let shown=0;

                    const more=B(
                        'Περισσότερες διαδρομές',
                        ()=>draw()
                    );

                    function draw(){

                        for(
                            const steps of
                            paths.slice(shown,shown+10)
                        ){

                            const row=E(
                                'div',null,'ax306-path'
                            );

                            row.append(node(d.node,true));

                            for(const step of steps){

                                const kinds=step.kinds.map(
                                    k=>names[k]||k
                                );

                                const link=B(
                                    arrow+' '+
                                    kinds.join(' / ')+' · '+
                                    step.claim_count,
                                    ()=>inspect(step),
                                    'ax306-edge'
                                );

                                row.append(
                                    link,node(step.node)
                                );
                            }

                            rows.append(row);
                        }

                        shown=Math.min(
                            shown+10,paths.length
                        );

                        more.hidden=shown>=paths.length;
                    }

                    panel.append(more);

                    draw();

                    body.append(panel);
                }

                body.append(inspector);

            }catch(e){

                if(t===ticket&&isCurrent()){

                    status.textContent=
                        'Αδυναμία ανάκτησης: '+e.message;
                }
            }
        }

        for(const el of [
            depth,category,review,year
        ]){

            el.onchange=()=>load().catch(err);
        }

        load().catch(err);
    }

    return {mount};

})();

const AG305=(()=>{

    const labels={
        institutional_parent_authority:
            'Θεσμική υπαγωγή',
        institutional_subunit_authority:
            'Υπαγόμενος φορέας',
        
        institutional_earlier_form:
            'Προγενέστερη μορφή οργανισμού',

        institutional_later_form:
            'Μεταγενέστερη μορφή οργανισμού',

        institutional_former_parent:
            'Παλαιότερη θεσμική υπαγωγή',

        institutional_former_subunit:
            'Παλαιότερος υπαγόμενος φορέας',

        institutional_product_of_split:
            'Προϊόν διάσπασης',


        institutional_split_into:
            'Διάσπαση σε',

        institutional_absorbed_by:
            'Απορροφήθηκε από',

        institutional_component_of_merger:
            'Συστατικός φορέας συγχώνευσης',

        catalogued_role_at:
            'Καταγεγραμμένη διοικητική σχέση',
        catalogued_security_of:
            'Καταλογογραφημένος χρηματοπιστωτικός τίτλος',
        balance_sheet_line:
            'Στοιχείο ισολογισμού',
        biographical_catalogue_entry:
            'Βιογραφική καταχώριση'
    };

    function B(t,f,c){
        const b=E('button',t,c);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(f).catch(err);
        return b;
    }

    function amount(raw){

        function valid(v){

            if(typeof v==='number'){
                return Number.isFinite(v);
            }

            return typeof v==='string'&&
                /^[+-]?\d+(?:\.\d+)?$/.test(v.trim());
        }

        const unit=String(raw.unit||'').trim();

        const v=valid(raw.value)?
            String(raw.value):'';

        const a=valid(raw.amount)?
            String(raw.amount):'';

        if(v&&a&&v!==a){
            return 'value: '+v+' '+unit+
                ' / amount: '+a+' '+unit;
        }

        const value=v||a;

        return value?
            [value,unit].filter(Boolean).join(' '):
            '';
    }

    function link(n){

        return B(
            n.label+' →',
            ()=>AG30.open(n.id),
            'ak-link'
        );
    }

    function record(r){

        const raw=r.raw||{};

        const card=E('article',null,'ax305-record');

        card.append(
            E('small',
                r.record_kind==='financial_observation'?
                'ΟΙΚΟΝΟΜΙΚΗ ΠΑΡΑΤΗΡΗΣΗ':
                'ΚΑΤΑΛΟΓΟΓΡΑΦΗΜΕΝΗ ΕΓΓΡΑΦΗ'
            ),
            link(r.subject),
            E('strong',
                labels[r.predicate]||r.predicate
            )
        );

        if(r.object){
            card.append(link(r.object));
        }

        for(const v of [
            raw.metric,
            typeof raw.object==='string'?
                raw.object:'',
            raw.role_as_reported,
            raw.date,
            raw.accounting_side,
            raw.accounting_status,
            raw.aggregation_scope,
            raw.source_status
        ]){
            if(v)card.append(E('small',String(v)));
        }

        const value=amount(raw);

        if(value){

            card.append(
                E('strong',value,'ax305-value')
            );

        }else if(
            r.record_kind==='financial_observation'
        ){

            card.append(
                E('p','Δεν αναγνωρίστηκε αριθμητική τιμή.')
            );
        }

        if(raw.limit){
            card.append(
                E('p',raw.limit,'ax305-note')
            );
        }

        if(raw.graph_eligible===false){
            card.append(
                E('small',
                    'Η πηγή δεν χαρακτηρίζει την εγγραφή ως ακμή γράφου.'
                )
            );
        }

        const tools=E('div',null,'actions');

        if(r.pk!=null){
            tools.append(
                B('Πλήρες τεκμήριο',()=>detail(r.pk))
            );
        }

        if(r.url)tools.append(urlLink(r.url));

        const source=E('details');

        source.append(
            E('summary','Αρχικά δεδομένα'),
            E('pre',JSON.stringify(raw,null,2))
        );

        card.append(
            E('small',r.collection),
            tools,source,
            AG304.claim(r)
        );

        return card;
    }

    function mount(host,name,isCurrent){

        const box=E('section',null,'ax305-panel');

        const status=E('p','Ανάκτηση συλλογών…');
        const tabs=E('div',null,'actions');
        const content=E('div');

        box.append(
            E('small','ATLAS / FINANCIAL & INSTITUTIONAL'),
            E('h3',
                'Οικονομικές και θεσμικές συλλογές'
            ),
            E('p',
                'Πρόσθετες εγγραφές ίδιας ονομασίας από '+
                'εξειδικευμένες συλλογές. Οι ταυτότητες '+
                'παραμένουν χωριστές.',
                'ax305-note'
            ),
            status,tabs,content
        );

        host.append(box);

        let offset=0,ticket=0,filter='';

        async function load(){

            const t=++ticket;

            try{

                const d=await api(
                    'knowledge?'+new URLSearchParams({
                        mode:'adapter_name',
                        q:name,
                        filter,offset
                    })
                );

                if(
                    t!==ticket||
                    !isCurrent()||
                    !box.isConnected
                )return;

                const counts=d.counts||{};

                const total=Object.values(counts)
                    .reduce((a,b)=>a+b,0);

                box.hidden=!total;

                if(!total)return;

                status.textContent=
                    (counts.relation||0)+
                    ' θεσμικές ή εταιρικές εγγραφές · '+
                    (counts.financial_observation||0)+
                    ' οικονομικές παρατηρήσεις · '+
                    (counts.catalogue_statement||0)+
                    ' βιογραφικές καταχωρίσεις';

                tabs.replaceChildren();

                for(const [id,title,n] of [
                    ['', 'Όλες',total],
                    [
                        'relation','Σχέσεις',
                        counts.relation||0
                    ],
                    [
                        'financial_observation',
                        'Οικονομικά στοιχεία',
                        counts.financial_observation||0
                    ],
                    [
                        'catalogue_statement',
                        'Βιογραφικά',
                        counts.catalogue_statement||0
                    ]
                ]){

                    const tab=B(
                        title+' · '+n,
                        ()=>{
                            filter=id;
                            offset=0;
                            return load();
                        },
                        filter===id?'ag-primary':''
                    );

                    tabs.append(tab);
                }

                content.replaceChildren(
                    E('p',
                        'Τα ποσά διατηρούνται στις αρχικές '+
                        'μονάδες τους. Δεν αθροίζονται '+
                        'αυτόματα και δεν αποτελούν από '+
                        'μόνα τους μεταβιβάσεις κεφαλαίου.',
                        'ax305-note'
                    )
                );

                for(const r of d.rows){

                    content.append(record(r));
                }

                const tools=E('div',null,'actions');

                const prev=B(
                    '← Προηγούμενες',()=>{
                        offset=Math.max(0,offset-20);
                        return load();
                    }
                );

                const next=B(
                    'Επόμενες →',()=>{
                        offset+=20;
                        return load();
                    }
                );

                prev.disabled=offset===0;
                next.disabled=offset+20>=d.total;

                tools.append(
                    prev,
                    E('span',d.total?
                        (offset+1)+'–'+
                        Math.min(offset+20,d.total)+
                        ' / '+d.total:'0'),
                    next
                );

                content.append(tools);

            }catch(e){

                if(isCurrent()){
                    status.textContent=
                        'Αδυναμία ανάκτησης: '+e.message;
                }
            }
        }

        load().catch(err);
    }

    function qa(){

        if(amount({
            amount:581.6,unit:'GRD million'
        })!=='581.6 GRD million'){
            throw Error('Pilot amount QA');
        }

        if(amount({
            value:'3267282',unit:'1000 drachmes'
        })!=='3267282 1000 drachmes'){
            throw Error('Original scale QA');
        }

        if(amount({
            amount:0,unit:'USD'
        })!=='0 USD'){
            throw Error('Zero amount QA');
        }

        if(amount({amount:null})!==''){
            throw Error('Missing amount QA');
        }

        return true;
    }

    return {mount,amount,qa};

})();

AG305.qa();

const AG304=(()=>{

    const get=p=>api(
        'review?'+new URLSearchParams(p)
    );

    const reasons={
        same_normalized_name:'Ίδια κανονικοποιημένη ονομασία',
        same_words_reordered:'Ίδιες λέξεις, διαφορετική σειρά',
        possible_transliteration:'Πιθανή διαγλωσσική μεταγραφή'
    };

    const decisions={
        accepted:'Αποδεκτός από τον ερευνητή',
        contested:'Αμφισβητούμενος',
        rejected:'Απορριφθείς',
        unreviewed:'Μη αξιολογημένος',
        same_identity:'Ίδια ιστορική ταυτότητα',
        different_identity:'Διαφορετικές ταυτότητες',
        uncertain:'Αβέβαιη ταύτιση'
    };

    function B(t,fn,cls){
        const b=E('button',t,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);
        return b;
    }

    function editor(params){

        const box=E('details',null,'av-editor');

        box.append(
            E('summary',
                params.mode==='claim'?
                'Αξιολόγηση ιστορικού ισχυρισμού':
                'Αξιολόγηση πιθανής ταύτισης'
            )
        );

        const body=E('div');
        box.append(body);

        let loaded=false;

        async function render(){

            const d=await get(params);

            if(!box.isConnected)return;

            body.replaceChildren();

            const history=d.history||[];

            body.append(
                E('p',
                    history.length?
                    'Τελευταία απόφαση: '+
                    decisions[history[0].decision]:
                    'Δεν έχει αξιολογηθεί ακόμη.',
                    'av-note'
                )
            );

            const select=E('select');

            const allowed=params.mode==='claim'?
                [
                    'accepted','contested',
                    'rejected','unreviewed'
                ]:
                [
                    'same_identity',
                    'different_identity',
                    'uncertain'
                ];

            select.append(
                new Option('Επιλογή αξιολόγησης',''),
                ...allowed.map(
                    k=>new Option(decisions[k],k)
                )
            );

            const rationale=E('textarea');

            rationale.rows=4;
            rationale.maxLength=12000;

            rationale.placeholder=
                'Αιτιολόγηση και συγκεκριμένα τεκμήρια…';

            const status=E('p',null,'av-note');

            const save=B(
                'Καταχώριση αξιολόγησης',
                async()=>{

                    if(!select.value||
                       rationale.value.trim().length<5){

                        status.textContent=
                            'Απαιτείται απόφαση και αιτιολόγηση.';
                        return;
                    }

                    save.disabled=true;

                    try{

                        await api(
                            'review',
                            'POST',
                            {
                                ...params,
                                decision:select.value,
                                rationale:rationale.value
                            }
                        );

                        await render();

                    }catch(e){

                        status.textContent=e.message;
                        save.disabled=false;
                    }
                },
                'ag-primary'
            );

            body.append(
                select,rationale,save,status,
                E('p',
                    'Η απόφαση καταγράφεται στο ερευνητικό ιστορικό. '+
                    'Δεν αλλάζει αυτόματα τις αρχικές πηγές ή τους γράφους.',
                    'av-note'
                )
            );

            if(history.length){

                const old=E('details');

                old.append(
                    E('summary',
                        'Ιστορικό αξιολογήσεων · '+history.length
                    )
                );

                for(const r of history){

                    const a=E('article',null,'av-history');

                    a.append(
                        E('strong',
                            decisions[r.decision]||r.decision
                        ),
                        E('small',r.recorded),
                        E('p',r.rationale)
                    );

                    old.append(a);
                }

                body.append(old);
            }
        }

        box.ontoggle=()=>{

            if(box.open&&!loaded){

                loaded=true;

                render().catch(e=>{
                    loaded=false;

                    body.replaceChildren(
                        E('p',e.message)
                    );
                });
            }
        };

        return box;
    }

    function claim(r){
        return editor({mode:'claim',id:r.id});
    }

    function identities(host,n){

        const box=E('section',null,'av-panel');

        const status=E('p','Ανάκτηση υποψήφιων ταυτοτήτων…');
        const content=E('div');

        box.append(
            E('small','ATLAS / IDENTITY INTELLIGENCE'),
            E('h3','Εναλλακτικές ιστορικές ταυτότητες'),
            E('p',
                'Οι αντιστοιχίσεις αποτελούν προτάσεις προς έλεγχο, '+
                'όχι αυτόματες συγχωνεύσεις.',
                'av-note'
            ),
            status,content
        );

        host.append(box);

        let offset=0,ticket=0;

        async function load(){

            const t=++ticket;

            try{

                const d=await get({
                    mode:'candidates',
                    id:n.id,
                    offset
                });

                if(!box.isConnected||t!==ticket)return;

                status.textContent=
                    d.total+' υποψήφιες ταυτίσεις';

                content.replaceChildren();

                for(const r of d.rows){

                    const row=E('article',null,'av-candidate');

                    row.append(
                        B(
                            r.label+' →',
                            ()=>AG30.open(r.id),
                            'ak-link'
                        ),
                        E('small',
                            r.kind+' · '+r.namespace
                        ),
                        E('p',
                            reasons[r.reason]||r.reason
                        ),
                        E('p',
                            decisions[r.decision]||
                            'Εκκρεμεί αξιολόγηση',
                            'av-note'
                        ),
                        editor({
                            mode:'identity',
                            a:r.a,b:r.b
                        })
                    );

                    content.append(row);
                }

                const tools=E('div',null,'actions');

                const prev=B('← Προηγούμενες',()=>{
                    offset=Math.max(0,offset-30);
                    return load();
                });

                const next=B('Επόμενες →',()=>{
                    offset+=30;
                    return load();
                });

                prev.disabled=offset===0;
                next.disabled=offset+30>=d.total;

                if(d.total){

                    tools.append(
                        prev,
                        E('span',
                            (offset+1)+'–'+
                            Math.min(offset+30,d.total)+
                            ' / '+d.total
                        ),
                        next
                    );

                    content.append(tools);

                }else{

                    content.append(E('p',
                        'Δεν υπάρχουν υποψήφιες αντιστοιχίσεις '+
                        'με τους τρέχοντες κανόνες.'
                    ));
                }

            }catch(e){

                status.textContent=
                    'Η υπηρεσία αξιολογήσεων δεν είναι διαθέσιμη: '+
                    e.message;
            }
        }

        load().catch(err);
    }

    return {claim,identities};

})();

const AG303=(()=>{

    function B(t,fn,cls){
        const b=E('button',t,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);
        return b;
    }

    const names={
        member_of:'Μέλος',
        president_of:'Πρόεδρος',
        chairman_of:'Πρόεδρος διοίκησης',
        shareholder_of:'Μετοχική συμμετοχή',
        shareholder_in:'Μετοχική συμμετοχή',
        subsidiary_of:'Θυγατρική',
        son_of:'Γιος',
        daughter_of:'Κόρη',
        married_to:'Συζυγική σχέση',
        recorded_office_in:'Καταγεγραμμένο αξίωμα',
        recorded_office:'Καταγεγραμμένο αξίωμα'
    };

    function record(r){

        const raw=r.raw||{};
        const ext=raw._extraction||{};

        const card=E('article',null,'ar-candidate');

        card.append(
            E('small','ΥΠΟΨΗΦΙΟΣ ΙΣΤΟΡΙΚΟΣ ΙΣΧΥΡΙΣΜΟΣ'),
            B(
                r.subject.label+' →',
                ()=>AG30.open(r.subject.id),
                'ak-link'
            ),
            E('strong',
                names[r.predicate]||r.predicate
            )
        );

        if(r.object){
            card.append(
                B(
                    r.object.label+' →',
                    ()=>AG30.open(r.object.id),
                    'ak-link'
                )
            );
        }

        if(r.polarity===-1){
            card.append(
                E('p','Αρνητικός ισχυρισμός','ar-warning')
            );
        }

        for(const v of [
            raw.office,
            raw.date||raw.start,
            raw.end,
            raw._exact_statement,
            raw.note,
            raw.description,
            raw.limit
        ]){
            if(v)card.append(E('p',String(v)));
        }

        if(raw.value!==null&&
           raw.value!==undefined&&
           raw.value!==''){

            card.append(
                E('strong',
                    String(raw.value)+' '+(raw.unit||'')
                )
            );
        }

        card.append(
            E('small',
                r.collection+' · '+(ext.method||'')
            ),
            E('p','Τεκμήριο: '+r.locator)
        );

        const tools=E('div',null,'actions');

        if(r.pk!=null){
            tools.append(
                B('Πλήρης ιστορική εγγραφή',
                    ()=>detail(r.pk))
            );
        }

        if(r.url)tools.append(urlLink(r.url));

        const data=E('details');

        data.append(
            E('summary','Δεδομένα εξαγωγής'),
            E('pre',JSON.stringify(raw,null,2))
        );

        card.append(tools,data,AG304.claim(r));

        return card;
    }

    function mount(host,name,isCurrent){

        const panel=E('section',null,'ar-panel');
        const status=E('p','Ανάκτηση υποψήφιων σχέσεων…');
        const body=E('div');

        panel.append(
            E('small','ATLAS / RELATIONSHIP DISCOVERY'),
            E('h3','Νέες υποψήφιες ιστορικές σχέσεις'),
            E('p',
                'Αντιστοιχίσεις της ονομασίας από νέες εξαγωγές. '+
                'Δεν έχουν συγχωνευθεί με την επιλεγμένη ταυτότητα '+
                'και δεν αποτελούν αξιολογημένα γεγονότα.',
                'ar-note'
            ),
            status,body
        );

        host.append(panel);

        let offset=0,ticket=0;

        async function load(){

            const t=++ticket;

            try{

                const d=await api(
                    'knowledge?'+new URLSearchParams({
                        mode:'candidate_name',
                        q:name,
                        offset
                    })
                );

                if(t!==ticket||
                   !isCurrent()||
                   !panel.isConnected)return;

                status.textContent=
                    d.total+' υποψήφιοι ισχυρισμοί';

                body.replaceChildren();

                if(!d.total){

                    panel.hidden=true;
                    return;
                }

                panel.hidden=false;

                const details=E('details');

                details.append(
                    E('summary',
                        'Εξερεύνηση συνδέσεων και τεκμηρίων'
                    )
                );

                for(const r of d.rows){
                    details.append(record(r));
                }

                const tools=E('div',null,'actions');

                const prev=B('← Προηγούμενα',()=>{
                    offset=Math.max(0,offset-40);
                    return load();
                });

                const next=B('Επόμενα →',()=>{
                    offset+=40;
                    return load();
                });

                prev.disabled=offset===0;
                next.disabled=offset+40>=d.total;

                tools.append(
                    prev,
                    E('span',
                        (offset+1)+'–'+
                        Math.min(offset+40,d.total)+
                        ' / '+d.total
                    ),
                    next
                );

                details.append(tools);
                body.append(details);

                details.open=true;

            }catch(e){

                if(isCurrent()){
                    status.textContent=
                        'Αδυναμία ανάκτησης: '+e.message;
                }
            }
        }

        load().catch(err);
    }

    return {mount};

})();

const AG302=(()=>{

    const get=p=>api(
        'mentions?'+new URLSearchParams(p)
    );

    const kinds={
        person:'Πρόσωπο',
        organization:'Οργανισμός',
        government:'Κρατικός φορέας',
        unresolved:'Αταυτοποίητη αναφορά'
    };

    function B(t,fn,cls){
        const b=E('button',t,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);
        return b;
    }

    function documentRow(r){
        const row=E('article',null,'am-document');

        row.append(
            E('small',[
                r.channel==='explicit'?
                    'Δομημένο πεδίο':
                    'Αντιστοίχιση ονομασίας στο κείμενο',
                r.field,
                kinds[r.kind_hint]||r.kind_hint,
                r.year
            ].filter(Boolean).join(' · ')),
            E('h3',r.label),
            E('p',r.excerpt,'am-excerpt'),
            E('small',r.collection+' · '+r.kind)
        );

        const tools=E('div',null,'actions');

        tools.append(
            B('Άνοιγμα ιστορικής εγγραφής',
                ()=>detail(r.pk))
        );

        if(r.source){
            tools.append(urlLink(r.source));
        }

        row.append(tools);
        return row;
    }

    function officeRow(r){
        const box=E('article',null,'am-office');

        box.append(
            E('small','ΚΑΤΑΓΕΓΡΑΜΜΕΝΗ ΘΕΣΗ'),
            E('h3',r.person),
            E('strong',r.office),
            E('p',r.government),
            E('p',[r.date,r.end]
                .filter(Boolean).join(' – ')),
            B('Πλήρες τεκμήριο',()=>detail(r.pk))
        );

        const raw=E('details');

        raw.append(
            E('summary','Αρχικά δεδομένα'),
            E('pre',r.raw)
        );

        box.append(raw);

        return box;
    }

    function renderProfile(
        host,name,isCurrent=()=>true
    ){

        let offset=0,ticket=0;
        const box=E('section',null,'am-panel');

        const status=E('p','Ανάκτηση τεκμηρίων…');
        const content=E('div');
        const channel=E('select');

        channel.append(
            new Option('Όλες οι αναφορές',''),
            new Option('Μόνο δομημένα πεδία','explicit'),
            new Option('Μόνο αναφορές σε κείμενο','text')
        );

        box.append(
            E('small','ATLAS / ENTITY DISCOVERY'),
            E('h2','Πρόσθετα ιστορικά τεκμήρια'),
            E('strong',name),
            E('p',
                'Αντιστοιχίσεις ονομασιών και δομημένα πεδία. '+
                'Δεν αποτελούν από μόνα τους '+
                'επιβεβαιωμένη ιστορική ταυτότητα.',
                'am-note'
            ),
            status,channel,content
        );

        host.append(box);

        async function load(){
            const t=++ticket;

            status.textContent='Ανάκτηση…';

            try{
                const d=await get({
                    mode:'profile',
                    q:name,
                    channel:channel.value,
                    offset
                });

                if(
                    t!==ticket||
                    !isCurrent()||
                    !box.isConnected
                )return;

                content.replaceChildren();

                const n=d.name;

                status.textContent=
                    (n?.documents||0)+
                    ' διαφορετικές ιστορικές εγγραφές · '+
                    (n?.explicit_hits||0)+
                    ' αντιστοιχίσεις δομημένων πεδίων · '+
                    (n?.text_hits||0)+
                    ' αντιστοιχίσεις κειμένου';

                if(d.known.length){
                    const known=E('details');

                    known.append(
                        E('summary',
                            'Καταχωρίσεις ίδιας ονομασίας · '+
                            d.known.length
                        ),
                        E('p',
                            'Επίλεξε συγκεκριμένη ταυτότητα. '+
                            'Δεν γίνεται αυτόματη συγχώνευση.',
                            'am-note'
                        )
                    );

                    for(const k of d.known){
                        const row=E('div',null,'am-known');

                        row.append(
                            B(k.label+' →',
                                ()=>AG30.open(k.id),
                                'ak-link'),
                            E('small',
                                (kinds[k.kind]||k.kind)+
                                ' · '+k.namespace
                            )
                        );

                        known.append(row);
                    }

                    content.append(known);
                }

                if(d.office_total){
                    const offices=E('details');

                    offices.append(
                        E('summary',
                            'Αξιώματα και διοικητικές εγγραφές · '+
                            d.office_total
                        ),
                        E('p',
                            'Διατηρείται η αρχική διατύπωση της '+
                            'εγγραφής χωρίς νέα ερμηνεία της θητείας.',
                            'am-note'
                        )
                    );

                    for(const r of d.offices){
                        offices.append(officeRow(r));
                    }

                    if(d.office_total>d.offices.length){
                        offices.append(
                            E('p',
                                'Εμφανίζονται έως 100 ειδικές εγγραφές.'
                            )
                        );
                    }

                    content.append(offices);
                    offices.open=true;
                }

                const results=E('details');

                results.append(
                    E('summary',
                        'Εξερεύνηση ιστορικών τεκμηρίων · '+
                        d.total
                    )
                );

                for(const r of d.rows){
                    results.append(documentRow(r));
                }

                const pager=E('div',null,'actions');

                const prev=B('← Προηγούμενα',()=>{
                    offset=Math.max(0,offset-40);
                    return load();
                });

                const next=B('Επόμενα →',()=>{
                    offset+=40;
                    return load();
                });

                prev.disabled=offset===0;
                next.disabled=offset+40>=d.total;

                pager.append(
                    prev,
                    E('span',d.total?
                        (offset+1)+'–'+
                        Math.min(offset+40,d.total)+
                        ' / '+d.total:'0'),
                    next
                );

                results.append(pager);
                content.append(results);

                if(offset>0){
                    results.open=true;
                }

                if(!d.total&&!d.office_total){
                    content.append(
                        E('p',
                            'Δεν βρέθηκαν πρόσθετες αντιστοιχίσεις '+
                            'στη συγκεκριμένη σάρωση.'
                        )
                    );
                }

            }catch(e){
                if(isCurrent()){
                    status.textContent=
                        'Η υπηρεσία ανακάλυψης δεν είναι διαθέσιμη: '+
                        e.message;
                }
            }
        }

        channel.onchange=()=>{
            offset=0;
            load().catch(err);
        };

        load().catch(err);
    }

    function directory(host,isCurrent){

        const box=E('details',null,'am-directory');

        box.append(
            E('summary',
                'Ανακάλυψη νέων ιστορικών ονομασιών'
            ),
            E('p',
                'Αναζήτησε στο ευρετήριο ονομασιών που '+
                'εξήχθησαν από τις τοπικές συλλογές.',
                'am-note'
            )
        );

        const stats=E('p','Ανάκτηση στατιστικών…');
        const form=E('form',null,'am-search');
        const q=E('input');

        q.placeholder='Ονομασία προσώπου ή οργανισμού…';

        form.append(q,E('button','Αναζήτηση'));

        const output=E('div');
        const preview=E('div');

        let offset=0,ticket=0,search='';

        async function load(){
            if(!search)return;

            const t=++ticket;

            const d=await get({
                mode:'search',
                q:search,
                offset
            });

            if(
                t!==ticket||
                !isCurrent()||
                !box.isConnected
            )return;

            output.replaceChildren(
                E('p',d.total+' ονομασίες')
            );

            for(const r of d.rows){
                const row=E('article',null,'am-result');

                row.append(
                    B(r.label+' →',()=>{
                        preview.replaceChildren();

                        renderProfile(
                            preview,r.label,isCurrent
                        );

                        preview.scrollIntoView({
                            block:'start'
                        });
                    },'ak-link'),
                    E('small',
                        r.documents+' εγγραφές · '+
                        r.explicit_hits+
                        ' δομημένες αναφορές · '+
                        r.text_hits+' αναφορές κειμένου'
                    )
                );

                output.append(row);
            }

            const tools=E('div',null,'actions');

            const prev=B('← Προηγούμενα',()=>{
                offset=Math.max(0,offset-40);
                return load();
            });

            const next=B('Επόμενα →',()=>{
                offset+=40;
                return load();
            });

            prev.disabled=offset===0;
            next.disabled=offset+40>=d.total;

            tools.append(prev,next);
            output.append(tools);
        }

        form.onsubmit=ev=>{
            ev.preventDefault();
            search=q.value.trim();
            offset=0;
            preview.replaceChildren();
            load().catch(err);
        };

        box.append(stats,form,output,preview);
        host.append(box);

        get({mode:'stats'}).then(d=>{
            if(isCurrent()&&box.isConnected){
                stats.textContent=
                    d.names+' ονομασίες · '+
                    d.documents+' ιστορικές εγγραφές · '+
                    d.hits+' αντιστοιχίσεις · '+
                    d.office_records+
                    ' ειδικές διοικητικές εγγραφές';
            }
        }).catch(e=>{
            stats.textContent=
                'Απαιτείται έλεγχος ή επανεκκίνηση της υπηρεσίας.';
        });
    }

    return {
        mount:renderProfile,
        directory
    };
})();



/* ATLAS UNIFIED RESEARCH WORKSPACE 3.0.7 */



/* ATLAS VISUAL NETWORK 3.0.8.2 */

const AG3082=(()=>{

    const NS='http://www.w3.org/2000/svg';

    function svg(tag,attrs={},text=null){

        const e=document.createElementNS(NS,tag);

        for(const [k,v] of Object.entries(attrs)){
            e.setAttribute(k,String(v));
        }

        if(text!==null){
            e.textContent=String(text);
        }

        return e;
    }

    function button(title,fn,cls=''){

        const b=E('button',title,cls);

        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    function lines(text,max=26){

        const words=String(text||'')
            .trim().split(/\s+/);

        let out=[],current='';

        for(const word of words){

            if(
                current &&
                current.length+word.length+1>max
            ){
                out.push(current);
                current='';
            }

            if(word.length>max){

                if(current){
                    out.push(current);
                    current='';
                }

                for(let i=0;i<word.length;i+=max){
                    out.push(word.slice(i,i+max));
                }

            }else{

                current=current?
                    current+' '+word:word;
            }
        }

        if(current)out.push(current);

        if(out.length>2){

            return [
                out[0],
                out[1].slice(0,max-1)+'…'
            ];
        }

        return out.length?out:['—'];
    }

    function textBlock(parent,text,x,y,max,cls){

        const parts=lines(text,max);

        const t=svg('text',{
            x,
            y:y-(parts.length-1)*9,
            'text-anchor':'middle',
            class:cls
        });

        parts.forEach((s,i)=>{

            t.append(svg('tspan',{
                x,
                dy:i?18:0
            },s));
        });

        parent.append(t);

        return t;
    }

    function activate(node,fn){

        node.setAttribute('tabindex','0');
        node.setAttribute('role','button');

        node.addEventListener('click',()=>{

            Promise.resolve().then(fn).catch(err);
        });

        node.addEventListener('keydown',ev=>{

            if(ev.key==='Enter'||ev.key===' '){

                ev.preventDefault();

                Promise.resolve().then(fn).catch(err);
            }
        });
    }

    function state(row,compare){

        if(!compare)return 'normal';

        if(row.count_a&&row.count_b)return 'common';

        return row.count_a?'first':'second';
    }

    function stateLabel(s,d){

        return ({
            normal:'Σύνδεση',
            common:'Κοινή σύνδεση',
            first:'Μόνο '+d.a,
            second:'Μόνο '+d.b
        })[s];
    }

    function draw(host,d,n,inspect){

        const box=E('section',null,'av82');

        box.append(
            E('small','ATLAS / VISUAL NETWORK'),
            E('h3','Διαδραστικός ιστορικός γράφος'),
            E('p',
                'Επίλεξε έναν κόμβο για να ανοίξεις το προφίλ του. '+
                'Επίλεξε μία γραμμή για να εξετάσεις τα τεκμήρια.',
                'av82-note'
            )
        );

        const controls=E('div',null,'av82-tools');
        const pager=E('div',null,'av82-pager');
        const status=E('span');
        const zoomStatus=E('span','100%');

        const viewport=E('div',null,'av82-viewport');

        const canvas=svg('svg',{
            viewBox:'0 0 1100 600',
            class:'av82-svg',
            role:'group',
            'aria-label':'Ιστορικός γράφος '+n.label
        });

        viewport.append(canvas);

        let offset=0;
        let zoom=100;

        const step=10;
        const compare=d.b!==null;

        function setZoom(value){

            zoom=Math.min(200,Math.max(75,value));

            canvas.style.width=zoom+'%';

            canvas.style.minWidth=
                Math.round(820*zoom/100)+'px';

            canvas.dataset.zoom=String(zoom);

            zoomStatus.textContent=zoom+'%';
        }

        controls.append(
            button('−',()=>setZoom(zoom-25)),
            zoomStatus,
            button('+',()=>setZoom(zoom+25)),
            button('Επαναφορά',()=>{

                setZoom(100);

                viewport.scrollLeft=0;
                viewport.scrollTop=0;
            })
        );

        const prev=button('←',()=>{

            offset=Math.max(0,offset-step);
            render();
        });

        prev.dataset.graphPage='previous';

        const next=button('→',()=>{

            offset+=step;
            render();
        });

        next.dataset.graphPage='next';

        pager.append(prev,status,next);

        const legend=E('div',null,'av82-legend');

        if(compare){

            for(const s of ['common','first','second']){

                const item=E(
                    'span',stateLabel(s,d),
                    'av82-key '+s
                );

                legend.append(item);
            }

        }else{

            legend.append(
                E('span','Καταγεγραμμένη σχέση',
                    'av82-key normal')
            );
        }

        function render(){

            canvas.replaceChildren();

            canvas.append(svg('rect',{
                x:0,y:0,width:1100,height:600,
                rx:16,class:'av82-background'
            }));

            const rows=d.rows.slice(
                offset,offset+step
            );

            status.textContent=d.rows.length?
                (offset+1)+'–'+
                Math.min(offset+step,d.rows.length)+
                ' / '+d.rows.length+
                ' στην τρέχουσα σελίδα':
                '0 συνδέσεις';

            prev.disabled=offset===0;

            next.disabled=
                offset+step>=d.rows.length;

            const left=rows.slice(
                0,Math.ceil(rows.length/2)
            );

            const right=rows.slice(
                Math.ceil(rows.length/2)
            );

            const edges=svg('g');
            const nodes=svg('g');

            canvas.append(edges,nodes);

            const central=svg('g',{
                class:'av82-central'
            });

            central.append(svg('rect',{
                x:420,y:242,width:260,height:116,
                rx:18
            }));

            textBlock(
                central,n.label,550,292,
                28,'av82-center-name'
            );

            central.append(svg('text',{
                x:550,y:332,
                'text-anchor':'middle',
                class:'av82-center-caption'
            },'ΚΕΝΤΡΙΚΗ ΟΝΤΟΤΗΤΑ'));

            central.append(
                svg('title',{},n.label)
            );

            nodes.append(central);

            function side(items,isLeft){

                items.forEach((row,i)=>{

                    const y=items.length===1?
                        300:
                        75+i*450/(items.length-1);

                    const x=isLeft?25:835;

                    const startX=isLeft?265:835;
                    const endX=isLeft?420:680;

                    const endY=items.length===1?
                        300:
                        258+i*84/(items.length-1);

                    const s=state(row,compare);

                    const edge=svg('g',{
                        class:'av82-edge '+s,
                        'aria-label':
                            'Τεκμήρια σύνδεσης με '+
                            row.node.label,
                        'aria-pressed':'false'
                    });

                    const path=
                        'M '+startX+' '+y+
                        ' C '+(isLeft?340:760)+' '+y+
                        ', '+(isLeft?355:745)+' '+endY+
                        ', '+endX+' '+endY;

                    edge.append(
                        svg('path',{
                            d:path,
                            class:'av82-edge-line'
                        }),
                        svg('path',{
                            d:path,
                            class:'av82-edge-hit'
                        })
                    );

                    const cx=(startX+endX)/2;
                    const cy=(y+endY)/2;

                    edge.append(svg('circle',{
                        cx,cy,r:17,
                        class:'av82-edge-badge'
                    }));

                    const count=compare?
                        row.count_a+'/'+row.count_b:
                        String(row.count_a);

                    edge.append(svg('text',{
                        x:cx,y:cy+4,
                        'text-anchor':'middle',
                        class:'av82-edge-count'
                    },count));

                    edge.append(svg('title',{},
                        stateLabel(s,d)+' · '+
                        row.node.label
                    ));

                    activate(edge,()=>{

                        for(const e of edges.children){

                            e.classList.remove('chosen');

                            e.setAttribute(
                                'aria-pressed','false'
                            );
                        }

                        edge.classList.add('chosen');

                        edge.setAttribute(
                            'aria-pressed','true'
                        );

                        inspect(row);
                    });

                    edges.append(edge);

                    const g=svg('g',{
                        class:'av82-node '+s,
                        'data-entity-id':row.node.id,
                        'aria-label':
                            'Άνοιγμα '+row.node.label
                    });

                    g.append(svg('rect',{
                        x,y:y-39,
                        width:240,height:78,
                        rx:12
                    }));

                    textBlock(
                        g,row.node.label,
                        x+120,y-5,26,
                        'av82-node-name'
                    );

                    g.append(svg('text',{
                        x:x+120,y:y+27,
                        'text-anchor':'middle',
                        class:'av82-node-meta'
                    },
                        compare?stateLabel(s,d):
                        row.count_a+' ισχυρισμοί'
                    ));

                    g.append(svg('title',{},
                        row.node.label+' · '+
                        row.node.namespace
                    ));

                    activate(
                        g,
                        ()=>AG30.open(row.node.id)
                    );

                    nodes.append(g);
                });
            }

            side(left,true);
            side(right,false);

            if(!rows.length){

                canvas.append(svg('text',{
                    x:550,y:420,
                    'text-anchor':'middle',
                    class:'av82-empty'
                },'Δεν βρέθηκαν συνδέσεις'));
            }
        }

        box.append(
            controls,
            legend,
            viewport,
            pager,
            E('p',
                'Η διάταξη δεν δηλώνει ιεραρχία ή κατεύθυνση. '+
                'Οι αριθμοί δείχνουν πλήθος ισχυρισμών '+
                '(πρώτο/δεύτερο έτος στη σύγκριση). '+
                'Η πραγματική σχέση εμφανίζεται στα τεκμήρια.',
                'av82-note'
            )
        );

        host.append(box);

        setZoom(100);
        render();
    }

    return {draw,lines,state};

})();

const AG307=(()=>{

    let lastId='';
    let lastTab='overview';

    function B(t,f,c){

        const b=E('button',t,c);

        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(f).catch(err);

        return b;
    }

    function network(host,n,visual=false){

        const form=E('form',null,'au-filters');

        const a=E('input');
        const b=E('input');
        const category=E('select');
        const review=E('select');

        for(const el of [a,b]){

            el.type='number';
            el.min=1;
            el.max=9999;
            el.step=1;
        }

        a.placeholder='Όλα τα έτη';
        b.placeholder='Προαιρετικό';

        category.append(
            new Option('Όλες οι σχέσεις','all'),
            new Option('Μόνο ιδιοκτησιακές','ownership')
        );

        review.append(
            new Option('Μη απορριφθέντες / μη αμφισβητούμενοι','0'),
            new Option('Μόνο αποδεκτοί','1')
        );

        for(const [title,el] of [
            ['Πρώτο έτος',a],
            ['Δεύτερο έτος',b],
            ['Κατηγορία',category],
            ['Αξιολόγηση',review]
        ]){

            const l=E('label',title);
            l.append(el);
            form.append(l);
        }

        form.append(
            E('button','Προβολή / σύγκριση')
        );

        const status=E('p');
        const output=E('div');
        const inspector=E('section',null,'au-inspector');

        host.append(
            E('h3','Εξερεύνηση ιστορικού δικτύου'),
            E('p',
                'Άμεσες συνδέσεις από το σύνολο των '+
                'εισαγμένων ισχυρισμών της συγκεκριμένης '+
                'καταχώρισης, όχι μόνο από την τρέχουσα σελίδα.'
            ),
            form,status,output,inspector
        );

        let offset=0,ticket=0;

        function inspect(row){

            inspector.replaceChildren(
                E('h3',row.node.label),
                B('Άνοιγμα πλήρους προφίλ →',
                    ()=>AG30.open(row.node.id),
                    'ag-primary')
            );

            for(const [title,claims,count] of [
                ['Πρώτη προβολή',row.claims_a,row.count_a],
                ['Δεύτερη προβολή',row.claims_b,row.count_b]
            ]){

                if(!count)continue;

                inspector.append(
                    E('h4',title+' · '+count+' ισχυρισμοί')
                );

                for(const r of claims){

                    const card=E('article',null,'au-evidence');

                    card.append(
                        E('strong',r.predicate),
        E('small',
            r.direction==='out'?
            'Εξερχόμενος ισχυρισμός':
            'Εισερχόμενος ισχυρισμός'
        ),
                        E('small',
                            [r.date,r.end,r.decision]
                                .filter(Boolean).join(' · ')
                        )
                    );

                    if(r.percent!==null){

                        card.append(
                            E('strong',
                                r.percent+'%',
                                'ax306-percent')
                        );
                    }

                    if(r.summary)
                        card.append(E('p',String(r.summary)));

                    if(r.limit)
                        card.append(E('p',String(r.limit)));

                    card.append(
                        E('small',r.collection+' · '+r.locator)
                    );

                    if(r.pk!=null){

                        card.append(
                            B('Πλήρες τεκμήριο',
                                ()=>detail(r.pk))
                        );
                    }

                    if(r.url)
                        card.append(urlLink(r.url));

                    card.append(AG304.claim(r));

                    inspector.append(card);
                }

                if(count>claims.length){

                    inspector.append(
                        E('p',
                            'Προβάλλονται έως 5 τεκμήρια. '+
                            'Τα υπόλοιπα διατηρούνται στα προφίλ.'
                        )
                    );
                }
            }

            inspector.scrollIntoView({
                block:'nearest'
            });
        }

        async function load(){

            const t=++ticket;

            status.textContent='Ανάκτηση πλήρους δικτύου…';

            try{

                const d=await api(
                    'knowledge?'+new URLSearchParams({
                        mode:'network_compare',
                        id:n.id,
                        a:a.value,
                        b:b.value,
                        category:category.value,
                        accepted:review.value,
                        offset
                    })
                );

                if(t!==ticket||!host.isConnected)
                    return;

                const compare=d.b!==null;

                status.textContent=
                    d.inspected+' ισχυρισμοί εξετάστηκαν · '+
                    d.excluded+' εκτός φίλτρων · '+
                    d.undated+' επιλέξιμοι χωρίς γνωστή έναρξη';

                output.replaceChildren();

                const metrics=E('div',null,'au-metrics');

                const values=[
                    [
                        d.peers_a,
                        d.a===null?'Συνδεδεμένες οντότητες':
                        'Καταχωρίσεις '+d.a
                    ],
                    [d.claims_a,'Σχετικοί ισχυρισμοί']
                ];

                if(compare){

                    values.push(
                        [d.peers_b,'Καταχωρίσεις '+d.b],
                        [d.common,'Κοινές συνδέσεις'],
                        [d.only_a,'Μόνο στην πρώτη προβολή'],
                        [d.only_b,'Μόνο στη δεύτερη προβολή']
                    );
                }

                for(const [value,title] of values){

                    const card=E('div',null,'au-metric');

                    card.append(
                        E('strong',String(value)),
                        E('small',title)
                    );

                    metrics.append(card);
                }

                output.append(metrics);

                const graph=E('div',null,'au-network');

                const center=E('div',n.label,'au-center');

                graph.append(center);

                const links=E('div',null,'au-links');

                for(const row of d.rows){

                    const branch=E('div',null,'au-branch');

                    const state=compare?
                        row.count_a&&row.count_b?
                        'Κοινή σύνδεση':
                        row.count_a?
                        'Μόνο '+d.a:
                        'Μόνο '+d.b:
                        row.count_a+' ισχυρισμοί';

                    const edge=B(
                        '↔ '+state,
                        ()=>inspect(row),
                        'au-edge'
                    );

                    const peer=B(
                        row.node.label+' →',
                        ()=>AG30.open(row.node.id),
                        'au-node'
                    );

                    peer.title=
                        row.node.namespace+' · '+row.node.kind;

                    branch.append(
                        edge,peer,
                        E('small',
                            [...new Set([
                                ...row.predicates_a,
                                ...row.predicates_b
                            ])].join(' · ')
                        )
                    );

                    links.append(branch);
                }

                graph.append(links);

                
        if(visual){

            AG3082.draw(output,d,n,inspect);

            const accessible=E(
                'details',null,'av82-legacy'
            );

            accessible.append(
                E('summary','Εναλλακτική προβολή σε λίστα'),
                graph
            );

            output.append(accessible);

        }else{

            output.append(graph);
        }
        

                if(!d.total){

                    output.append(
                        E('p',
                            'Δεν βρέθηκαν συνδέσεις '+
                            'με τα επιλεγμένα φίλτρα.'
                        )
                    );
                }

                const pager=E('div',null,'actions');

                const prev=B('← Προηγούμενες',()=>{

                    offset=Math.max(0,offset-30);

                    return load();
                });

                const next=B('Επόμενες →',()=>{

                    offset+=30;

                    return load();
                });

                prev.disabled=offset===0;
                next.disabled=offset+30>=d.total;

                pager.append(
                    prev,
                    E('span',d.total?
                        (offset+1)+'–'+
                        Math.min(offset+30,d.total)+
                        ' / '+d.total:'0'),
                    next
                );

                output.append(pager);

                inspector.replaceChildren(
                    E('h4','Τεκμηρίωση σύνδεσης'),
                    E('p',
                        'Επίλεξε μία σύνδεση του δικτύου.'
                    )
                );

            }catch(e){

                if(t===ticket&&host.isConnected){

                    status.textContent=
                        'Αδυναμία ανάκτησης: '+e.message;
                }
            }
        }

        form.onsubmit=ev=>{

            ev.preventDefault();
            offset=0;
            load().catch(err);
        };

        host.append(
            E('p',
                'Η απουσία σύνδεσης σε ένα έτος δεν αποδεικνύει '+
                'ότι η σχέση έπαψε να υπάρχει. Δεν υποθέτουμε '+
                'συνέχεια μετά την τελευταία γνωστή ημερομηνία. '+
                'Οι συνδέσεις δεν αποτελούν αυτομάτως '+
                'επιβεβαιωμένα ιστορικά γεγονότα.',
                'au-note'
            )
        );

        load().catch(err);
    }

    function tabs(root,n,definitions){

        if(lastId!==n.id){

            lastId=n.id;
            lastTab='overview';
        }

        const nav=E('div',null,'au-tabs');
        const stage=E('div',null,'au-stage');

        const sections=new Map();
        const buttons=new Map();

        function select(id){

            if(!sections.has(id)){

                const def=definitions.find(
                    x=>x[0]===id
                );

                if(!def)return;

                const panel=E(
                    'section',null,'au-tab-panel'
                );

                stage.append(panel);
                sections.set(id,panel);

                try{

                    def[2](panel);

                }catch(e){

                    panel.append(
                        E('p',
                            'Σφάλμα προβολής: '+e.message)
                    );
                }
            }

            lastTab=id;

            for(const [k,panel] of sections){

                panel.hidden=k!==id;
            }

            for(const [k,btn] of buttons){

                btn.classList.toggle(
                    'selected',k===id
                );

                btn.setAttribute(
                    'aria-pressed',
                    String(k===id)
                );
            }
        }

        for(const [id,title] of definitions){

            const btn=B(
                title,()=>select(id)
            );

            btn.dataset.atlasTab=id;

            buttons.set(id,btn);
            nav.append(btn);
        }

        root.append(nav,stage);

        select(
            definitions.some(x=>x[0]===lastTab)?
            lastTab:'overview'
        );

        return select;
    }

    return {tabs,network};

})();



/* ATLAS RESEARCH INTELLIGENCE 3.0.9 */

const AG309=(()=>{

    const labels={
        polarity_disagreement:
            'Πιθανή αντίφαση ισχυρισμών',
        share_percent_disagreement:
            'Απόκλιση μετοχικών ποσοστών',
        contested:
            'Αμφισβητούμενοι ισχυρισμοί',
        no_url:
            'Χωρίς καταγεγραμμένο σύνδεσμο πηγής',
        local_locator_only:
            'Μόνο τοπικός ή άγνωστος εντοπιστής',
        no_date:
            'Χωρίς γνωστή ημερομηνία έναρξης',
        unknown_identity:
            'Αταυτοποίητες ονομασίες',
        missing_share_percent:
            'Άγνωστο ή μη έγκυρο ποσοστό συμμετοχής',
        missing_amount_unit:
            'Χρηματικό ποσό χωρίς μονάδα',
        unreviewed:
            'Χωρίς χειροκίνητη αξιολόγηση'
    };

    function B(title,fn,cls=''){

        const b=E('button',title,cls);

        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    function mount(host,n){

        const box=E('section',null,'ar309');

        box.append(
            E('small','ATLAS / RESEARCH INTELLIGENCE'),
            E('h3','Ερευνητικά κενά και διασταύρωση'),
            E('p',
                'Οι επισημάνσεις υποδεικνύουν σημεία προς '+
                'έρευνα. Δεν αποτελούν διαπιστωμένα σφάλματα '+
                'ή αποδεδειγμένες ιστορικές αντιφάσεις.'
            )
        );

        const metrics=E('div',null,'ar309-metrics');
        const filters=E('div',null,'ar309-filters');
        const select=E('select');
        const status=E('p');
        const results=E('div',null,'ar309-results');

        select.append(
            new Option('Όλες οι επισημάνσεις','')
        );

        for(const [code,label] of Object.entries(labels)){

            select.append(new Option(label,code));
        }

        let offset=0,ticket=0;

        filters.append(
            select,
            B('Ανανέωση',()=>load())
        );

        box.append(
            metrics,filters,status,results
        );

        host.append(box);

        function claim(r){

            const card=E('article',null,'ar309-claim');

            card.append(
                E('strong',
                    r.subject_label+' → '+
                    (r.object_label||'Καταγεγραμμένη τιμή')
                ),
                E('small',r.predicate),
                E('small',
                    [
                        r.date,
                        r.end,
                        r.decision,
                        r.polarity===-1?'Αρνητικός ισχυρισμός':''
                    ].filter(Boolean).join(' · ')
                )
            );

            if(r.share_percent!=null){

                card.append(
                    E('strong',r.share_percent+'%')
                );
            }

            if(r.share_class){

                card.append(
                    E('small',
                        'Κατηγορία μετοχών: '+r.share_class)
                );
            }

            if(r.amount!=null){

                card.append(
                    E('small',
                        String(r.amount)+' '+(r.unit||''))
                );
            }

            if(r.summary){

                card.append(E('p',String(r.summary)));
            }

            if(r.limit){

                card.append(E('p',String(r.limit)));
            }

            card.append(
                E('small',
                    r.collection+' · '+
                    (r.locator||'Άγνωστος εντοπιστής')
                )
            );

            const tools=E('div',null,'actions');

            if(r.pk!=null){

                tools.append(
                    B('Πλήρες τεκμήριο',()=>detail(r.pk))
                );
            }

            if(r.url){

                tools.append(urlLink(r.url));
            }

            card.append(tools);

            return card;
        }

        async function load(){

            const t=++ticket;

            status.textContent='Ανάλυση ιστορικών ισχυρισμών…';

            try{

                const d=await api(
                    'knowledge?'+new URLSearchParams({
                        mode:'research_audit',
                        id:n.id,
                        category:select.value,
                        offset
                    })
                );

                if(t!==ticket||!host.isConnected)
                    return;

                box.dataset.auditReady='true';

                box.dataset.entityId=n.id;

                box.dataset.claimTotal=String(
                    d.claim_total
                );

                box.dataset.issueTotal=String(
                    d.issue_total
                );

                metrics.replaceChildren();

                const counts=[
                    [d.claim_total,'Ισχυρισμοί που εξετάστηκαν'],
                    [d.issue_total,'Ερευνητικές επισημάνσεις'],
                    [
                        (d.counts.polarity_disagreement||0)+
                        (d.counts.share_percent_disagreement||0),
                        'Υποψήφιες αποκλίσεις'
                    ],
                    [
                        d.reviewed.unreviewed||0,
                        'Χωρίς αξιολόγηση'
                    ]
                ];

                for(const [number,label] of counts){

                    const metric=E('div',null,'au-metric');

                    metric.append(
                        E('strong',String(number)),
                        E('small',label)
                    );

                    metrics.append(metric);
                }

                for(const option of select.options){

                    const code=option.value;

                    option.textContent=
                        (labels[code]||'Όλες οι επισημάνσεις')+
                        ' · '+
                        (code?d.counts[code]:d.issue_total);
                }

                results.replaceChildren();

                status.textContent=
                    d.total+' επισημάνσεις στην επιλεγμένη κατηγορία. '+
                    'Ο ίδιος ισχυρισμός μπορεί να εμφανίζεται '+
                    'σε περισσότερες κατηγορίες.';

                for(const issue of d.rows){

                    const row=E('details',null,'ar309-issue');

                    row.dataset.auditCode=issue.code;

                    row.append(
                        E('summary',
                            labels[issue.code]+' · '+
                            issue.claim_count+' ισχυρισμοί'
                        )
                    );

                    if(
                        issue.code==='polarity_disagreement'||
                        issue.code==='share_percent_disagreement'
                    ){

                        row.append(
                            E('p',
                                'Χρειάζεται έλεγχος του ιστορικού '+
                                'πλαισίου, της ημερομηνίας, της '+
                                'ταυτότητας και της βάσης μέτρησης.'
                            )
                        );
                    }

                    for(const r of issue.claims){

                        row.append(claim(r));
                    }

                    if(issue.claim_count>issue.claims.length){

                        row.append(
                            E('p',
                                'Προβάλλονται έως 12 ισχυρισμοί '+
                                'αυτής της ομάδας.')
                        );
                    }

                    results.append(row);
                }

                if(!d.total){

                    results.append(
                        E('p',
                            'Δεν εντοπίστηκαν επισημάνσεις '+
                            'σε αυτή την κατηγορία.')
                    );
                }

                const prev=B('← Προηγούμενες',()=>{

                    offset=Math.max(0,offset-25);
                    return load();
                });

                const next=B('Επόμενες →',()=>{

                    offset+=25;
                    return load();
                });

                prev.disabled=offset===0;
                next.disabled=offset+25>=d.total;

                const pager=E('div',null,'actions');

                pager.append(
                    prev,
                    E('span',d.total?
                        (offset+1)+'–'+
                        Math.min(offset+25,d.total)+
                        ' / '+d.total:'0'),
                    next
                );

                results.append(pager);

            }catch(e){

                if(t===ticket&&host.isConnected){

                    status.textContent=
                        'Αδυναμία ανάλυσης: '+e.message;
                }
            }
        }

        select.onchange=()=>{

            offset=0;
            load().catch(err);
        };

        load().catch(err);
    }

    return {mount};

})();



/* ATLAS QUANTITATIVE FOUNDATIONS 3.3 */

const AG33=(()=>{

    const labels={
        signed:'Υπογεγραμμένα δάνεια',
        authorized:'Εγκεκριμένα / εξουσιοδοτημένα ποσά',
        disbursed:'Εκταμιεύσεις',
        request:'Αιτήματα δανεισμού',
        proposal:'Προτάσεις δανεισμού',
        approved:'Εγκρίσεις δανείων',
        debt_stock:'Υπόλοιπα χρέους',
        conditional:'Υπό όρους χρηματοδότηση',
        unspecified_operation:'Χρηματοδοτικές πράξεις',
        balance_sheet_stock:'Γραμμές ισολογισμού',
        financial_observation:'Οικονομικές παρατηρήσεις',
        unclassified:'Άλλες οικονομικές αναφορές'
    };

    const el=(tag,text=null,cls='')=>{

        const e=document.createElement(tag);

        if(text!==null)
            e.textContent=String(text);

        if(cls)e.className=cls;

        return e;
    };

    function B(text,fn){

        const b=el('button',text);

        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    function evidence(r){

        const row=el('div',null,'aq33-evidence');

        row.append(
            el('strong',
                r.subject_label+' → '+
                (r.object_label||'Καταγεγραμμένη τιμή')
            ),
            el('small',
                r.predicate+' · '+
                (r.date||'Άγνωστη ημερομηνία')+' · '+
                r.decision
            )
        );

        if(r.polarity===-1)
            row.append(el('small','Αρνητικός ισχυρισμός'));

        if(r.percent!=null)
            row.append(el('b',r.percent+'%'));

        else if(r.share_percent!=null)
            row.append(el('b','Αναφορά: '+r.share_percent+'%'));

        for(const [field,title] of [
            ['amount','Ποσό'],
            ['value','Τιμή']
        ]){

            if(r[field]!=null){

                row.append(
                    el('span',
                        title+': '+String(r[field])+
                        ' '+(r.unit||'[άγνωστη μονάδα]')
                    )
                );
            }
        }

        if(r.summary)
            row.append(el('p',r.summary));

        if(r.limit)
            row.append(el('small',r.limit));

        const dimensions=Object.entries(
            r.dimensions||{}
        ).filter(([k,v])=>v!=null&&v!=='');

        if(dimensions.length){

            row.append(
                el('small',dimensions.map(
                    ([k,v])=>k+': '+String(v)
                ).join(' · '))
            );
        }

        const links=el('div',null,'aq33-controls');

        if(r.subject)
            links.append(B(
                r.subject_label,
                ()=>AG30.open(r.subject)
            ));

        if(r.object)
            links.append(B(
                r.object_label,
                ()=>AG30.open(r.object)
            ));

        if(r.pk!=null)
            links.append(B(
                'Πλήρες τεκμήριο',
                ()=>detail(r.pk)
            ));

        if(
            typeof r.url==='string'
            && /^https?:\/\//i.test(r.url)
        ){
            links.append(urlLink(r.url));
        }

        row.append(
            el('small',
                r.collection+' · '+(r.locator||'—')
            ),
            links
        );

        return row;
    }

    function mount(host,n){

        const box=el('section',null,'aq33');

        box.dataset.entityId=n.id;

        const year=el('input');

        year.placeholder='Έτος (προαιρετικό)';

        const stage=el('select');

        stage.append(
            new Option('Όλες οι οικονομικές αναφορές','')
        );

        for(const [key,title] of Object.entries(labels))
            stage.append(new Option(title,key));

        const status=el('p','Ανάκτηση οικονομικών δεδομένων…');
        const metrics=el('div',null,'aq33-metrics');
        const result=el('div');
        const ledger=el('div',null,'aq33-ledger');

        let offset=0,snapshotOffset=0,ticket=0;

        const controls=el('div',null,'aq33-controls');

        controls.append(
            year,stage,
            B('Εφαρμογή φίλτρων',()=>{

                offset=0;
                snapshotOffset=0;

                return load();
            })
        );

        box.append(
            el('h3','Ποσοτική οικονομική ανάλυση'),
            el('p',
                'Αριθμητική επεξεργασία καταγεγραμμένων '+
                'ποσοστών και οικονομικών αναφορών. '+
                'Χωρίς εξίσωση ιδιοκτησίας, ψήφων και ελέγχου.',
                'd32-muted'
            ),
            controls,status,metrics,result,ledger
        );

        host.append(box);

        function snapshotCard(s){

            const card=el('details',null,'aq33-snapshot');

            const c=s.calculation;

            card.dataset.snapshotId=s.id;

            card.append(
                el('summary',
                    s.date+' · '+c.owners+
                    ' καταχωρίσεις μετόχων · '+
                    (s.dimensions.share_class||
                     'άγνωστη κατηγορία μετοχών')
                ),
                el('p',s.locator)
            );

            if(c.subtotal!=null){

                const values=el('div',null,'aq33-metrics');

                for(const [v,title] of [
                    [c.subtotal+'%',
                     'Μερικό άθροισμα'],
                    [c.difference_to_100+'%',
                     'Αριθμητική διαφορά από 100%'],
                    [c.partial_square_sum,
                     'Μερικό άθροισμα τετραγώνων']
                ]){

                    const m=el('div');

                    m.append(
                        el('strong',v),
                        el('small',title)
                    );

                    values.append(m);
                }

                card.append(values);

            }else{

                card.append(
                    el('p',
                        'Ο αριθμητικός υπολογισμός δεν είναι διαθέσιμος. '+
                        'Ελέγξτε την κατηγορία μετοχών, τις αποκλίσεις '+
                        'και την πληρότητα των ποσοστών.'
                    )
                );
            }

            card.append(
                el('p',
                    'Το άθροισμα αφορά διακριτά αποθηκευμένα '+
                    'αναγνωριστικά της συγκεκριμένης πηγής. '+
                    'Δεν αποτελεί πιστοποιημένο πλήρες μετοχολόγιο. '+
                    'Η διαφορά από το 100% δεν αποδεικνύει '+
                    'άγνωστη ιδιοκτησία και το άθροισμα τετραγώνων '+
                    'δεν αποτελεί πλήρη δείκτη HHI.',
                    'd32-muted'
                )
            );

            if(c.conflicts.length)
                card.append(el('p',
                    'Καταχωρίσεις με διαφορετικά ποσοστά: '+
                    c.conflicts.length
                ));

            if(c.missing.length)
                card.append(el('p',
                    'Καταχωρίσεις χωρίς έγκυρο ποσοστό: '+
                    c.missing.length
                ));

            if(c.over_100)
                card.append(el('p',
                    'Το αριθμητικό άθροισμα υπερβαίνει το 100%.'
                ));

            for(const r of s.rows)
                card.append(evidence(r));

            return card;
        }

        function pager(current,total,size,fn){

            const bar=el('div',null,'aq33-controls');

            const back=B('←',()=>fn(
                Math.max(0,current-size)
            ));

            const next=B('→',()=>fn(current+size));

            back.disabled=current===0;
            next.disabled=current+size>=total;

            bar.append(
                back,
                el('small',total?
                    (current+1)+'–'+
                    Math.min(current+size,total)+
                    ' / '+total:'0'),
                next
            );

            return bar;
        }

        async function load(){

            const t=++ticket;

            box.dataset.ready='false';
            status.textContent='Ανάλυση…';

            try{

                const d=await api(
                    'knowledge?'+new URLSearchParams({
                        mode:'economic_base',
                        id:n.id,
                        year:year.value.trim(),
                        stage:stage.value,
                        offset,
                        snapshot_offset:snapshotOffset
                    })
                );

                if(t!==ticket||!box.isConnected)return;

                metrics.replaceChildren();

                for(const [value,title] of [
                    [d.snapshot_total,'Μετοχικά στιγμιότυπα'],
                    [d.coverage.financial_claims||0,
                     'Οικονομικοί ισχυρισμοί'],
                    [d.coverage.numeric_claims||0,
                     'Αριθμητικές αναφορές'],
                    [d.coverage.numeric_without_basis||0,
                     'Αριθμητικές αναφορές χωρίς βάση'],
                    [d.coverage.numeric_without_perimeter||0,
                     'Χωρίς καταγεγραμμένη περίμετρο']
                ]){

                    const m=el('div');

                    m.append(
                        el('strong',value),
                        el('small',title)
                    );

                    metrics.append(m);
                }

                result.replaceChildren(
                    el('h4','Μετοχικά στιγμιότυπα ανά τεκμήριο')
                );

                for(const s of d.snapshots)
                    result.append(snapshotCard(s));

                if(!d.snapshot_total)
                    result.append(el('p',
                        'Δεν υπάρχουν επιλέξιμα στιγμιότυπα.'
                    ));

                result.append(
                    pager(
                        snapshotOffset,d.snapshot_total,8,
                        value=>{
                            snapshotOffset=value;
                            return load();
                        }
                    )
                );

                const excluded=Object.entries(
                    d.exclusions
                );

                if(excluded.length){

                    result.append(
                        el('small',
                            'Εξαιρέσεις: '+excluded.map(
                                ([k,v])=>k+': '+v
                            ).join(' · ')
                        )
                    );
                }

                for(const option of stage.options){

                    if(option.value){

                        option.textContent=
                            labels[option.value]+' · '+
                            (d.stage_counts[option.value]||0);
                    }
                }

                ledger.replaceChildren(
                    el('h4','Οικονομικό καθολικό'),
                    el('p',
                        d.ledger_total+
                        ' καταγραφές · χωρίς άθροιση ποσών.',
                        'd32-muted'
                    )
                );

                for(const r of d.ledger){

                    const row=evidence(r);

                    row.prepend(
                        el('small',
                            labels[r.stage]||r.stage,
                            'aq33-stage'
                        )
                    );

                    ledger.append(row);
                }

                ledger.append(
                    pager(
                        offset,d.ledger_total,25,
                        value=>{
                            offset=value;
                            return load();
                        }
                    )
                );

                box.dataset.snapshotTotal=String(
                    d.snapshot_total
                );

                box.dataset.ledgerTotal=String(
                    d.ledger_total
                );

                box.dataset.ready='true';

                status.textContent=
                    'Μέθοδος '+d.method_version+
                    ' · διακριτές πηγές και οικονομικές διαστάσεις';

            }catch(e){

                if(t===ticket)
                    status.textContent=
                        'Αδυναμία ανάλυσης: '+e.message;
            }
        }

        stage.onchange=()=>{

            offset=0;
            load();
        };

        load();
    }

    return {mount};

})();



/* ATLAS CAPITAL NETWORK MATHEMATICS 3.4 */

const AG34=(()=>{

    function el(tag,text=null,cls=''){

        const e=document.createElement(tag);

        if(text!==null)e.textContent=String(text);

        if(cls)e.className=cls;

        return e;
    }

    function B(text,fn){

        const b=el('button',text);

        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    function evidence(r){

        const box=el('article',null,'ac34-evidence');

        box.append(
            el('strong',
                r.subject_label+' → '+r.object_label
            ),
            el('p',
                (r.percent??'—')+'% · '+
                r.date+' · '+r.decision
            ),
            el('small',r.locator)
        );

        if(r.pk!=null){

            box.append(B(
                'Πλήρες τεκμήριο',
                ()=>detail(r.pk)
            ));
        }

        if(
            typeof r.url==='string'
            && /^https?:\/\//i.test(r.url)
        ){

            box.append(urlLink(r.url));
        }

        return box;
    }

    function pathCard(r,cycle=false){

        const box=el('details',null,'ac34-path');

        const title=r.entities.map(
            n=>n.label
        ).join(' / ');

        box.append(el(
            'summary',
            (cycle?'Κύκλος: ':'')+
            title+
            (cycle?'':' · '+r.percent+'%')
        ));

        const chain=el('div',null,'ac34-chain');

        for(const n of r.entities){

            chain.append(B(
                n.label,
                ()=>AG30.open(n.id)
            ));
        }

        box.append(chain);

        if(!cycle){

            box.append(el(
                'p',
                'Γινόμενο διαδρομής: '+
                r.edges.map(
                    e=>e.percent+'%'
                ).join(' × ')+
                ' = '+r.percent+'%'
            ));
        }

        for(const edge of r.edges){

            box.append(
                ...edge.evidence.map(evidence)
            );
        }

        return box;
    }

    function mount(host,n){

        const box=el('section',null,'ac34');

        box.dataset.entityId=n.id;

        const date=el('input');

        date.type='date';

        date.setAttribute(
            'aria-label','Ημερομηνία αναφοράς'
        );

        const cls=el('select');

        for(const [k,v] of [
            ['paid_in_share_capital',
             'Καταβεβλημένο μετοχικό κεφάλαιο'],
            ['common_voting','Κοινές μετοχές με ψήφο'],
            ['ordinary','Συνήθεις μετοχές'],
            ['common','Κοινές μετοχές'],
            ['equity','Equity']
        ]){

            cls.append(new Option(v,k));
        }

        const direction=el('select');

        direction.append(
            new Option('Προς τους μετόχους','in'),
            new Option('Προς τις συμμετοχές','out')
        );

        const depth=el('select');

        for(let i=1;i<=4;i++){

            depth.append(new Option(
                i+' επίπεδα',String(i)
            ));
        }

        depth.value='3';

        const result=el('div',null,'ac34-result');

        const parts=el(
            'div',null,'ac34-continuations'
        );

        let offset=0,ticket=0,partOffset=0;

        async function run(){

            if(!date.value){

                result.replaceChildren(el(
                    'p','Επίλεξε ακριβή ημερομηνία.'
                ));

                return;
            }

            const t=++ticket;

            result.dataset.ready='false';

            result.replaceChildren(el(
                'p','Υπολογισμός διαδρομών…'
            ));

            try{

                const d=await api(
                    'knowledge?'+new URLSearchParams({
                        mode:'capital_paths',
                        id:n.id,
                        date:date.value,
                        share_class:cls.value,
                        direction:direction.value,
                        depth:depth.value,
                        offset
                    })
                );

                if(t!==ticket||!box.isConnected)return;

                result.replaceChildren(
                    el('h4',
                        d.path_total+' διαδρομές')
                );

                const metrics=el(
                    'div',null,'aq33-metrics'
                );

                for(const [v,l] of [
                    [d.direct_total,'Άμεσες'],
                    [d.indirect_total,'Έμμεσες'],
                    [d.multi_path_endpoints,
                     'Πολλαπλές διαδρομές'],
                    [d.cycle_hits,'Κυκλικές διαδρομές']
                ]){

                    const m=el('div');

                    m.append(
                        el('strong',v),
                        el('small',l)
                    );

                    metrics.append(m);
                }

                result.append(metrics);

                result.append(el(
                    'p',
                    'Τα γινόμενα είναι ανά διαδρομή. '+
                    'Δεν αθροίζονται και δεν αποδεικνύουν '+
                    'τελική ιδιοκτησία ή έλεγχο.',
                    'd32-muted'
                ));

                if(d.truncated){

                    result.append(el(
                        'p',
                        'Εξαντλήθηκε το όριο αναζήτησης. '+
                        'Τα αποτελέσματα είναι μερικά.'
                    ));
                }

                for(const r of d.rows){

                    result.append(pathCard(r));
                }

                for(const r of d.cycles){

                    result.append(pathCard(r,true));
                }

                const prev=B('←',()=>{

                    offset=Math.max(0,offset-25);

                    return run();
                });

                const next=B('→',()=>{

                    offset+=25;

                    return run();
                });

                prev.disabled=offset===0;
                next.disabled=offset+25>=d.path_total;

                result.append(prev,next);

                result.dataset.total=String(d.path_total);

                result.dataset.ready='true';

            }catch(e){

                if(t===ticket){

                    result.replaceChildren(el(
                        'p','Αδυναμία ανάλυσης: '+e.message
                    ));
                }
            }
        }

        async function continuations(){

            parts.dataset.ready='false';

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'capital_continuations',
                    id:n.id,
                    offset:partOffset
                })
            );

            if(!box.isConnected)return;

            parts.replaceChildren(
                el('h4',
                    'Υποψήφιες συνέχειες μετοχολογίων'),
                el('p',
                    d.total+' υποψήφιες ομάδες. '+
                    'Απαιτείται έλεγχος του αρχικού πίνακα.',
                    'd32-muted')
            );

            for(const r of d.rows){

                const card=el(
                    'details',null,'ac34-continuation'
                );

                card.append(
                    el('summary',
                        r.date+' · σελίδες '+
                        r.pages.join(', ')),
                    el('p',
                        r.calculation?.subtotal!=null?
                        'Υποψήφιο άθροισμα: '+
                        r.calculation.subtotal+'%':
                        'Άθροιση μη επιλέξιμη')
                );

                for(const claim of r.claims){

                    card.append(evidence(claim));
                }

                const reasons={
                    different_source_urls:
                        'Διαφορετικά URL πηγών',
                    different_dimensions:
                        'Διαφορετικές οικονομικές διαστάσεις',
                    multiple_snapshots_per_page:
                        'Πολλαπλά στιγμιότυπα στην ίδια σελίδα',
                    overlapping_owner_ids:
                        'Επικαλυπτόμενες καταχωρίσεις μετόχων'
                };

                if(r.scope_blockers?.length){

                    card.append(el(
                        'p',
                        'Η αριθμητική συνένωση αποκλείστηκε: '+
                        r.scope_blockers.map(
                            k=>reasons[k]||k
                        ).join(' · ')
                    ));
                }

                card.append(el('small',
                    'Μη επιβεβαιωμένη συνέχεια πίνακα.'
                ));

                parts.append(card);
            }

            const prev=B('←',()=>{

                partOffset=Math.max(0,partOffset-10);

                return continuations();
            });

            const next=B('→',()=>{

                partOffset+=10;

                return continuations();
            });

            prev.disabled=partOffset===0;
            next.disabled=partOffset+10>=d.total;

            parts.append(prev,next);

            parts.dataset.total=String(d.total);
            parts.dataset.ready='true';
        }

        const controls=el(
            'div',null,'aq33-controls'
        );

        controls.append(
            date,cls,direction,depth,
            B('Υπολογισμός',()=>{

                offset=0;

                return run();
            })
        );

        box.append(
            el('h3','Μαθηματική ανάλυση κεφαλαίου'),
            el('p',
                'Ακριβής ημερομηνία, διακριτές κατηγορίες '+
                'μετοχών και τεκμηριωμένες ποσοτικές ακμές.',
                'd32-muted'),
            controls,result,parts
        );

        host.append(box);

        continuations().catch(err);
    }

    return {mount};

})();



/* ATLAS 3.5 FINANCIAL CUBE */

const AG35=(()=>{

 const E35=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);
    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn){

    const b=E35('button',text);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function evidence(r){

    const e=E35('div',null,'ac35-evidence');

    e.append(
        E35('strong',
            r.subject_label+' / '+
            (r.object_label||r.predicate)),
        E35('small',
            r.decision+' · '+
            (r.locator||'—')+' · '+r.id)
    );

    if(r.pk!=null)
        e.append(B('Τεκμήριο',()=>detail(r.pk)));

    if(
        typeof r.url==='string'
        && /^https?:\/\//i.test(r.url)
    )
        e.append(urlLink(r.url));

    return e;
 }

 function mount(host,n){

    const box=E35('section',null,'ac35 aq33');

    box.dataset.entityId=n.id;

    const status=E35('p','Ανάκτηση…');

    const catalog=E35('div',null,'ac35-catalog');

    const output=E35('div',null,'ac35-output');

    const assume=E35('input');

    assume.type='checkbox';

    const label=E35('label');

    label.append(
        assume,
        document.createTextNode(
            ' Υποθετική αριθμητική: θεωρώ προσωρινά '+
            'συγκρίσιμες τις άγνωστες οικονομικές διαστάσεις'
        )
    );

    box.append(
        E35('h3','Οικονομικές χρονοσειρές'),
        E35('p',
            'Διακριτές μονάδες, ισολογισμοί, υπόλοιπα και πηγές. '+
            'Οι διαφορές δεν είναι χρηματοροές. '+
            'Δεν γίνεται μετατροπή νομισμάτων.',
            'd32-muted'),
        label,status,catalog,output
    );

    host.append(box);

    let selected='',offset=0,pointOffset=0,ticket=0;

    function pager(total,off,fn){

        const div=E35('div',null,'aq33-controls');

        const p=B('←',()=>fn(Math.max(0,off-25)));

        const q=B('→',()=>fn(off+25));

        p.disabled=off===0;

        q.disabled=off+25>=total;

        div.append(
            p,
            E35('span',
                total?
                `${off+1}–${Math.min(off+25,total)} / ${total}`
                :'0'),
            q
        );

        return div;
    }

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';
        status.textContent='Ανάκτηση…';

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'financial_cube',
                    id:n.id,
                    assume:assume.checked?'1':'0',
                    series:selected,
                    offset,
                    point_offset:pointOffset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            status.textContent=
                d.series_total+' σειρές · '+
                (d.counts.observation_claims||0)+
                ' ισχυρισμοί παρατηρήσεων · '+d.method;

            catalog.replaceChildren();

            const stages=E35('details');

            stages.append(
                E35('summary',
                    'Διακριτά στάδια και παρατηρήσεις'),
                E35('p',
                    Object.entries(d.stage_counts)
                    .map(([k,v])=>k+': '+v)
                    .join(' · '))
            );

            catalog.append(stages);

            for(const s of d.catalog){

                const k=s.key;

                const b=B(
                    (k.scope.metric||k.predicate)+' · '+
                    (k.scope.unit||'άγνωστη μονάδα')+' · '+
                    s.point_count+' ημερομηνίες',
                    ()=>{
                        selected=s.id;
                        pointOffset=0;
                        return load();
                    }
                );

                b.dataset.seriesId=s.id;

                b.setAttribute(
                    'aria-pressed',
                    String(selected===s.id)
                );

                catalog.append(b);
            }

            catalog.append(
                pager(d.series_total,offset,o=>{
                    offset=o;
                    return load();
                })
            );

            output.replaceChildren();

            if(d.series){

                const s=d.series,k=s.key;

                output.append(
                    E35('h4',
                        k.scope.metric||k.predicate),
                    E35('p',
                        [
                            k.collection,k.stage,k.field,
                            k.scope.unit||'—'
                        ].join(' · ')),
                    E35('p',
                        s.missing_dimensions.length?
                        'Άγνωστες διαστάσεις: '+
                        s.missing_dimensions.join(', '):
                        'Απαιτούμενες διαστάσεις παρούσες. '+
                        'Δεν έχει επιβεβαιωθεί η ιστορική συγκρισιμότητα.',
                        'd32-muted')
                );

                const scope=E35('details');

                scope.append(
                    E35('summary','Πλήρες πλαίσιο σειράς'),
                    E35('pre',JSON.stringify(k,null,2))
                );

                output.append(scope);

                for(const p of s.points){

                    const e=E35(
                        'details',null,'ac35-point'
                    );

                    e.append(
                        E35('summary',
                            p.date+' · '+
                            (p.value??p.status)+' · '+
                            p.evidence.length+' τεκμήρια')
                    );

                    for(const r of p.evidence)
                        e.append(evidence(r));

                    output.append(e);
                }

                output.append(
                    pager(s.point_count,pointOffset,o=>{
                        pointOffset=o;
                        return load();
                    })
                );

                output.append(
                    E35('p',
                        'Οι μεταβολές αφορούν διαδοχικές διαθέσιμες '+
                        'ημερομηνίες της σειράς, όχι κατ’ ανάγκη '+
                        'διαδοχικές λογιστικές περιόδους.',
                        'd32-muted')
                );

                for(const ch of s.changes){

                    output.append(
                        E35('p',
                            (
                                ch.conditional?
                                'Υπόθεση — ':
                                'Αριθμητική διαφορά — '
                            )+
                            ch.start+' → '+ch.end+': '+
                            ch.delta+' '+k.scope.unit+
                            (
                                ch.percent_exact!==null?
                                ' ('+ch.percent_exact+'%)':''
                            ),
                            'ac35-change')
                    );
                }

                if(!s.changes.length){

                    output.append(
                        E35('p',
                            'Δεν προκύπτει επιλέξιμη αριθμητική '+
                            'διαφορά στην τρέχουσα προβολή.')
                    );
                }

                if(s.undated_count){

                    const u=E35('details');

                    u.append(
                        E35('summary',
                            'Χωρίς ακριβή ημερομηνία ('+
                            s.undated_count+
                            ', εμφανίζονται έως 25)')
                    );

                    for(const r of s.undated)
                        u.append(evidence(r));

                    output.append(u);
                }
            }

            box.dataset.total=String(d.series_total);
            box.dataset.series=selected;
            box.dataset.fingerprint=d.fingerprint;
            box.dataset.ready='true';

            output.append(
                E35('small',
                    'Αποτύπωμα ανάλυσης SHA-256: '+
                    d.fingerprint,
                    'd32-muted')
            );

        }catch(e){

            if(t===ticket)
                status.textContent=
                    'Αδυναμία ανάλυσης: '+e.message;
        }
    }

    assume.onchange=()=>{
        pointOffset=0;
        load();
    };

    load();
 }

 return {mount};

})();



/* ATLAS 3.6 TEMPORAL MULTIPLEX */

const AG36=(()=>{

 const labels={
    family:'Οικογένεια',
    ownership:'Ιδιοκτησία',
    roles:'Θητείες και συμμετοχές',
    finance:'Οικονομικές σχέσεις',
    institutions:'Θεσμικές σχέσεις',
    other:'Λοιπές σχέσεις'
 };

 const temporalLabels={
    point:'Χρονολογημένη αναφορά',
    tenure:'Καταγεγραμμένο διάστημα θητείας',
    reported_range:'Αναφερόμενο χρονικό διάστημα',
    invalid:'Μη έγκυρα ή αντικρουόμενα χρονικά στοιχεία',
    undated:'Χωρίς γνωστή έναρξη'
 };

 const coverageLabels={
    direct_relation_claims:'Σύνολο άμεσων ισχυρισμών σχέσεων',
    excluded:'Εξαιρεθέντες ισχυρισμοί',
    outside_or_unknown_time:'Εκτός φίλτρου ή άγνωστος χρόνος',
    role_predicate_claims:'Ισχυρισμοί σχετικοί με θητείες',
    role_type_or_status_excluded:'Μη επιλέξιμος τύπος ή κατάσταση',
    role_without_usable_interval:'Χωρίς χρησιμοποιήσιμο διάστημα θητείας',
    role_without_source:'Χωρίς επαρκή εντοπιστή πηγής',
    role_with_interval:'Θητείες επιλέξιμες για επικάλυψη',
    ...temporalLabels
 };

 const el=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn){

    const b=el('button',text);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function iso(ordinal){

    return new Date(
        (ordinal-719163)*86400000
    ).toISOString().slice(0,10);
 }

 function bounds(pair){

    if(!pair)return '—';

    return pair[0]===pair[1]?
        iso(pair[0]):
        iso(pair[0])+' έως '+iso(pair[1]);
 }

 function evidence(r){

    const e=el('article',null,'at36-evidence');

    e.append(
        el('strong',
            r.subject_label+' → '+r.object_label),

        el('small',
            r.predicate+' · '+r.decision),

        el('small',
            temporalLabels[r.period.kind]
            ||r.period.kind),

        el('span',
            'Αναφερόμενη έναρξη: '+
            bounds(r.period.start)),

        el('span',
            'Αναφερόμενο τέλος: '+
            bounds(r.period.end)),

        el('small',
            r.locator||'Χωρίς εντοπιστή')
    );

    const links=el('div',null,'aq33-controls');

    links.append(
        B(r.subject_label,
            ()=>AG30.open(r.subject)),

        B(r.object_label,
            ()=>AG30.open(r.object))
    );

    if(r.pk!=null){

        links.append(B(
            'Πλήρες τεκμήριο',
            ()=>detail(r.pk)
        ));
    }

    if(
        typeof r.url==='string'
        && /^https?:\/\//i.test(r.url)
    ){

        links.append(urlLink(r.url));
    }

    e.append(links);

    return e;
 }

 function mount(host,n){

    const box=el(
        'section',null,'at36 aq33'
    );

    box.dataset.entityId=n.id;

    const when=el('input');

    when.placeholder='Έτος, μήνας ή ημέρα';

    when.setAttribute(
        'aria-label','Χρονικό φίλτρο'
    );

    const layer=el('select');

    layer.append(new Option(
        'Όλα τα επίπεδα',''
    ));

    for(const [k,v] of Object.entries(labels)){

        layer.append(new Option(v,k));
    }

    const review=el('select');

    review.append(
        new Option(
            'Μη απορριφθέντες / μη αμφισβητούμενοι',
            ''
        ),

        new Option(
            'Μόνο αποδεκτοί','accepted'
        )
    );

    const status=el('p','Ανάκτηση…');

    const metrics=el(
        'div',null,'aq33-metrics'
    );

    const layers=el(
        'div',null,'at36-layers'
    );

    const results=el(
        'div',null,'at36-results'
    );

    const overlaps=el(
        'div',null,'at36-overlaps'
    );

    let offset=0,overlapOffset=0,ticket=0;

    function reset(){

        offset=0;
        overlapOffset=0;

        return load();
    }

    const controls=el(
        'div',null,'aq33-controls'
    );

    controls.append(
        when,layer,review,
        B('Ανάλυση',reset)
    );

    box.append(
        el('h3',
            'Χρονικά και πολυεπίπεδα δίκτυα'),

        el('p',
            'Η χρονική συμβατότητα μιας καταχώρισης '+
            'δεν αποδεικνύει διαρκή ή ενεργή σχέση. '+
            'Δεν επεκτείνονται θητείες χωρίς γνωστό τέλος.',
            'd32-muted'),

        controls,status,metrics,layers,
        results,overlaps
    );

    host.append(box);

    function pager(total,off,size,fn){

        const bar=el(
            'div',null,'aq33-controls'
        );

        const prev=B(
            '←',()=>fn(Math.max(0,off-size))
        );

        const next=B(
            '→',()=>fn(off+size)
        );

        prev.disabled=off===0;

        next.disabled=off+size>=total;

        bar.append(
            prev,
            el('span',
                total?
                `${off+1}–${Math.min(off+size,total)} / ${total}`
                :'0'),
            next
        );

        return bar;
    }

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';

        status.textContent='Ανάλυση…';

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'temporal_layers',
                    id:n.id,
                    when:when.value.trim(),
                    layer:layer.value,
                    review:review.value,
                    offset,
                    overlap_offset:overlapOffset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            metrics.replaceChildren();

            for(const [v,l] of [
                [d.peer_total,
                    'Συνδεδεμένες καταχωρίσεις'],

                [d.multiplex_peers,
                    'Σε περισσότερα επίπεδα'],

                [d.overlap_total,
                    'Ζεύγη επικαλυπτόμενων ισχυρισμών'],

                [d.overlap_examined,
                    'Ζεύγη θητειών που εξετάστηκαν']
            ]){

                const m=el('div');

                m.append(
                    el('strong',v),
                    el('small',l)
                );

                metrics.append(m);
            }

            layers.replaceChildren();

            for(const row of d.layers){

                const b=B(
                    labels[row.layer]+' · '+
                    row.total+' ισχυρισμοί',
                    ()=>{
                        layer.value=row.layer;

                        return reset();
                    }
                );

                b.dataset.layer=row.layer;

                b.setAttribute(
                    'aria-pressed',
                    String(layer.value===row.layer)
                );

                const card=el('div');

                card.append(
                    b,
                    el('small',
                        row.peers+' καταχωρίσεις · '+
                        row.urls+' URL · '+
                        row.all_time+
                        ' ισχυρισμοί διαχρονικά')
                );

                layers.append(card);
            }

            results.replaceChildren(
                el('h4',
                    'Ισχυρισμοί του επιλεγμένου δικτύου')
            );

            for(const r of d.rows){

                const card=el(
                    'details',null,'at36-record'
                );

                card.append(
                    el('summary',
                        r.peer_label+' · '+
                        labels[r.layer]+' · '+
                        r.predicate),

                    evidence(r)
                );

                results.append(card);
            }

            if(!d.total){

                results.append(
                    el('p',
                        'Δεν υπάρχουν επιλέξιμοι ισχυρισμοί.')
                );
            }

            results.append(
                pager(d.total,offset,25,o=>{
                    offset=o;

                    return load();
                })
            );

            overlaps.replaceChildren(
                el('h4','Επικαλυπτόμενες θητείες'),

                el('p',
                    'Υπολογισμός με ημι-ανοικτά διαστήματα '+
                    '[έναρξη, τέλος). Το τέλος δεν συμπεριλαμβάνεται. '+
                    'Η ελάχιστη διάρκεια αφορά το συγκεκριμένο μοντέλο, '+
                    'όχι επιβεβαιωμένη ιστορική συνύπαρξη. '+
                    'Η ανάλυση θητειών είναι ανεξάρτητη '+
                    'από το φίλτρο επιπέδου.',
                    'd32-muted')
            );

            if(d.overlap_truncated){

                overlaps.append(
                    el('p',
                        'Εξαντλήθηκε το όριο αναζήτησης. '+
                        'Τα αποτελέσματα είναι μερικά.')
                );
            }

            if(!d.overlap_total){

                overlaps.append(
                    el('p',
                        'Δεν βρέθηκαν επιλέξιμα ζεύγη θητειών. '+
                        'Αυτό δεν αποδεικνύει απουσία ιστορικής επικάλυψης.')
                );
            }

            for(const r of d.overlaps){

                const card=el(
                    'details',null,'at36-overlap'
                );

                card.append(
                    el('summary',
                        r.a.subject_label+' / '+
                        r.b.subject_label+' · '+
                        r.organization.label),

                    el('p',
                        r.status==='possible_only'?
                        'Μόνο πιθανή επικάλυψη':
                        'Επικάλυψη εντός του μοντέλου'),

                    el('p',
                        'Ελάχιστη διάρκεια: '+
                        r.minimum_days+
                        ' ημέρες · μέγιστη: '+
                        r.possible_days+' ημέρες'),

                    el('p',
                        'Πιθανό διάστημα: '+
                        r.possible_start+' έως '+
                        r.possible_end_exclusive+
                        ' (χωρίς την τελική ημέρα)'),

                    evidence(r.a),
                    evidence(r.b),

                    B('Προφίλ οργανισμού',
                        ()=>AG30.open(r.organization.id))
                );

                overlaps.append(card);
            }

            overlaps.append(
                pager(
                    d.overlap_total,
                    overlapOffset,20,o=>{
                        overlapOffset=o;

                        return load();
                    }
                )
            );

            const quality=el('details');

            quality.append(
                el('summary',
                    'Κάλυψη και περιορισμοί τεκμηρίωσης')
            );

            for(const [k,v] of Object.entries(
                d.coverage
            )){

                quality.append(el(
                    'p',
                    (coverageLabels[k]||k)+': '+v
                ));
            }

            overlaps.append(quality);

            overlaps.append(
                el('small',
                    'SHA-256: '+d.fingerprint,
                    'd32-muted')
            );

            box.dataset.ready='true';

            box.dataset.when=d.when;

            box.dataset.layer=d.layer;

            box.dataset.total=String(d.total);

            box.dataset.overlaps=String(
                d.overlap_total
            );

            box.dataset.fingerprint=d.fingerprint;

            status.textContent=
                d.total+' επιλέξιμοι ισχυρισμοί · '+
                (d.when||'Όλες οι περίοδοι');

        }catch(e){

            if(t===ticket){

                status.textContent=
                    'Αδυναμία ανάλυσης: '+e.message;
            }
        }
    }

    when.onkeydown=e=>{

        if(e.key==='Enter')reset();
    };

    layer.onchange=reset;

    review.onchange=reset;

    load();
 }

 return {mount};

})();



/* ATLAS 3.7 NETWORK MATHEMATICS */

const AG37=(()=>{

 const labels={
    family:'Οικογένεια',
    ownership:'Ιδιοκτησία',
    roles:'Θητείες και συμμετοχές',
    finance:'Οικονομικές σχέσεις',
    institutions:'Θεσμικές σχέσεις',
    other:'Λοιπές σχέσεις'
 };

 const el=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn){

    const b=el('button',text);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function select(options){

    const s=el('select');

    for(const [value,title] of options){

        s.append(new Option(title,value));
    }

    return s;
 }

 function evidence(r){

    const card=el(
        'article',null,'an37-evidence'
    );

    card.append(
        el('strong',
            r.subject_label+' → '+r.object_label),

        el('small',
            r.predicate+' · '+r.decision),

        el('small',
            r.locator||'Χωρίς εντοπιστή'),

        el('span',
            String(r.date||'Άγνωστη ημερομηνία'))
    );

    if(r.pk!=null){

        card.append(B(
            'Πλήρες τεκμήριο',
            ()=>detail(r.pk)
        ));
    }

    if(
        typeof r.url==='string'
        && /^https?:\/\//i.test(r.url)
    ){

        card.append(urlLink(r.url));
    }

    return card;
 }

 function mount(host,n){

    const box=el(
        'section',null,'an37 aq33'
    );

    box.dataset.entityId=n.id;

    const when=el('input');

    when.placeholder='Έτος, μήνας ή ημέρα';

    when.setAttribute(
        'aria-label','Χρονικό φίλτρο'
    );

    const radius=select([
        ['1','Άμεσο περιβάλλον'],
        ['2','Δύο επίπεδα δικτύου']
    ]);

    radius.dataset.filter='radius';

    const layer=select([
        ['','Όλα τα επίπεδα'],
        ...Object.entries(labels)
    ]);

    layer.dataset.filter='layer';

    const review=select([
        ['','Μη απορριφθέντες / μη αμφισβητούμενοι'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const sort=select([
        ['betweenness','Ενδιάμεση κεντρικότητα'],
        ['degree','Αριθμός συνδέσεων'],
        ['harmonic','Αρμονική κεντρικότητα'],
        ['clustering','Τοπική πυκνότητα'],
        ['lost_pairs','Δομική ευαισθησία']
    ]);

    const status=el('p','Ανάκτηση…');

    const metrics=el(
        'div',null,'aq33-metrics'
    );

    const results=el(
        'div',null,'an37-results'
    );

    const inspector=el(
        'div',null,'an37-inspector'
    );

    let offset=0,inspectOffset=0;

    let selected=n.id,ticket=0;

    function reset(){

        offset=0;
        inspectOffset=0;

        selected=n.id;

        return load();
    }

    const controls=el(
        'div',null,'aq33-controls'
    );

    controls.append(
        when,radius,layer,review,sort,

        B('Υπολογισμός',reset)
    );

    box.append(
        el('h3',
            'Μαθηματική ανάλυση δικτύου'),

        el('p',
            'Ανάλυση του διαθέσιμου υποδικτύου, '+
            'όχι μέτρηση πραγματικής ιστορικής ισχύος. '+
            'Οι συνδέσεις αντιμετωπίζονται ως μη κατευθυνόμενες '+
            'και χωρίς βάρη. Δεν δημιουργούνται νέες σχέσεις.',
            'd32-muted'),

        controls,status,metrics,
        results,inspector
    );

    host.append(box);

    function pager(total,off,fn){

        const bar=el(
            'div',null,'aq33-controls'
        );

        const prev=B(
            '←',()=>fn(Math.max(0,off-25))
        );

        const next=B(
            '→',()=>fn(off+25)
        );

        prev.disabled=off===0;

        next.disabled=off+25>=total;

        bar.append(
            prev,
            el('span',
                total?
                `${off+1}–${Math.min(off+25,total)} / ${total}`
                :'0'),
            next
        );

        return bar;
    }

    function inspect(id){

        selected=id;
        inspectOffset=0;

        return load();
    }

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';

        status.textContent='Υπολογισμός δικτύου…';

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'network_math',
                    id:n.id,
                    when:when.value.trim(),
                    radius:radius.value,
                    layer:layer.value,
                    review:review.value,
                    sort:sort.value,
                    offset,
                    inspect:selected,
                    inspect_offset:inspectOffset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            const g=d.graph;

            status.textContent=
                'Ανάλυση '+g.nodes+
                ' καταχωρίσεων · '+d.method;

            metrics.replaceChildren();

            for(const [v,title] of [

                [g.nodes,'Κόμβοι'],

                [g.edges,'Διακριτές συνδέσεις'],

                [g.claim_total,'Ισχυρισμοί'],

                [g.components,'Συνδεδεμένα υποδίκτυα'],

                [g.communities,'Υποψήφιες κοινότητες'],

                [g.articulation_points,'Σημεία άρθρωσης'],

                [g.boundary_edges,'Συνδέσεις εκτός ορίου'],

                [g.density,'Πυκνότητα']

            ]){

                const m=el('div');

                m.append(
                    el('strong',v),
                    el('small',title)
                );

                metrics.append(m);
            }

            results.replaceChildren();

            if(g.truncated){

                results.append(el(
                    'p',
                    'Περιορισμένη ανάλυση: '+g.nodes+
                    ' από '+g.reachable+
                    ' προσβάσιμες καταχωρίσεις. '+
                    'Η επιλογή γίνεται κατά επίπεδο και αναγνωριστικό. '+
                    'Οι μετρικές αφορούν μόνο το επιλεγμένο υποδίκτυο.',
                    'an37-warning'
                ));
            }

            if(!d.when){

                results.append(el(
                    'p',
                    'Προβολή όλων των περιόδων. '+
                    'Οι σχέσεις δεν είναι κατ’ ανάγκη σύγχρονες.',
                    'd32-muted'
                ));
            }

            if(d.when){

                results.append(el(
                    'p',
                    'Χρονική συμβατότητα με το επιλεγμένο φίλτρο, '+
                    'όχι επιβεβαιωμένο στιγμιότυπο όλων των σχέσεων.',
                    'd32-muted'
                ));
            }

            const table=el('table');

            table.className='an37-table';

            const thead=el('thead');

            const hr=el('tr');

            for(const title of [
                'Οντότητα','Degree','Betweenness',
                'Harmonic','Clustering',
                'Κοινότητα','Απώλεια ζευγών'
            ]){

                hr.append(el('th',title));
            }

            thead.append(hr);

            const body=el('tbody');

            for(const r of d.rows){

                const tr=el('tr');

                tr.dataset.nodeId=r.node.id;

                const name=el('td');

                name.append(B(
                    r.node.label,
                    ()=>inspect(r.node.id)
                ));

                if(r.articulation){

                    name.append(
                        el('small','Σημείο άρθρωσης')
                    );
                }

                tr.append(
                    name,

                    el('td',r.degree),

                    el('td',r.betweenness),

                    el('td',r.harmonic),

                    el('td',r.clustering),

                    el('td',r.community),

                    el('td',r.lost_pairs)
                );

                body.append(tr);
            }

            table.append(thead,body);

            const wrap=el(
                'div',null,'an37-table-wrap'
            );

            wrap.append(table);

            results.append(
                el('h4',
                    'Μετρικές καταγεγραμμένων οντοτήτων'),

                wrap,

                pager(d.total,offset,o=>{
                    offset=o;
                    return load();
                })
            );

            const communities=el('details');

            communities.append(
                el('summary',
                    'Διερευνητική ανάλυση κοινοτήτων'),

                el('p',
                    'Μεγέθη ομάδων: '+
                    d.community_sizes.join(', ')),

                el('p',
                    'Χρησιμοποιείται επαναληπτική '+
                    'διάδοση ετικετών, όχι βέλτιστη '+
                    'ή ιστορικά επιβεβαιωμένη ταξινόμηση. '+
                    'Σύγκλιση: '+
                    (g.community_converged?'Ναι':'Όχι'))
            );

            results.append(communities);

            const i=d.inspect;

            const m=i.metrics;

            inspector.replaceChildren(
                el('h4',i.node.label),

                B(
                    'Άνοιγμα ιστορικού προφίλ',
                    ()=>AG30.open(i.node.id)
                ),

                el('p',
                    'Προσομοίωση αφαίρεσης του κόμβου:'),

                el('p',
                    'Απώλεια συνδεσιμότητας μεταξύ '+
                    m.lost_pairs+
                    ' ζευγών εναπομεινάντων κόμβων.'),

                el('p',
                    'Υποδίκτυα μετά την αφαίρεση: '+
                    m.components_after+
                    ' · Μεγαλύτερο υποδίκτυο: '+
                    m.largest_after),

                el('p',
                    'Η προσομοίωση δεν προβλέπει ιστορικές '+
                    'ή κοινωνικές συνέπειες.',
                    'd32-muted')
            );

            for(const r of i.rows){

                const card=el(
                    'details',null,'an37-neighbor'
                );

                card.append(
                    el('summary',
                        r.node.label+' · '+
                        r.claim_total+' ισχυρισμοί'),

                    B(
                        'Άνοιγμα προφίλ',
                        ()=>AG30.open(r.node.id)
                    ),

                    el('p',
                        r.layers.map(
                            k=>labels[k]||k
                        ).join(' · '))
                );

                for(const claim of r.evidence){

                    card.append(evidence(claim));
                }

                if(r.claim_total>r.evidence.length){

                    card.append(el(
                        'small',
                        'Εμφανίζονται έως 5 ισχυρισμοί '+
                        'ανά σύνδεση. Οι υπόλοιποι '+
                        'στον ιστορικό φάκελο.'
                    ));
                }

                inspector.append(card);
            }

            inspector.append(
                pager(i.total,inspectOffset,o=>{
                    inspectOffset=o;
                    return load();
                })
            );

            const quality=el('details');

            quality.append(
                el('summary',
                    'Κάλυψη και αναπαραγωγιμότητα'),

                el('p',
                    'Χρονική κάλυψη: '+
                    JSON.stringify(d.temporal_coverage)),

                el('p',
                    'Κάλυψη τεκμηρίωσης: '+
                    JSON.stringify(d.evidence_coverage)),

                el('p',
                    'SHA-256: '+d.fingerprint)
            );

            inspector.append(quality);

            box.dataset.ready='true';

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.nodes=String(g.nodes);

            box.dataset.edges=String(g.edges);

            box.dataset.inspect=i.node.id;

            box.dataset.when=d.when;

            box.dataset.layer=d.layer;

        }catch(e){

            if(t===ticket){

                status.textContent=
                    'Αδυναμία ανάλυσης: '+e.message;
            }
        }
    }

    sort.onchange=()=>{

        offset=0;
        load();
    };

    load();
 }

 return {mount};

})();



/* ATLAS 3.8 HISTORICAL SYSTEMS */

const AG38=(()=>{

 const labels={
    family:'Οικογένεια',
    ownership:'Ιδιοκτησία',
    roles:'Θητείες και συμμετοχές',
    finance:'Οικονομικές σχέσεις',
    institutions:'Θεσμικές σχέσεις',
    other:'Λοιπές σχέσεις'
 };

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);
    if(cls)e.className=cls;

    return e;
 };

 const B=(text,fn,cls='')=>{

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 };

 const S=opts=>{

    const s=E('select');

    for(const [v,t] of opts)
        s.append(new Option(t,v));

    return s;
 };

 const req=p=>api(
    'knowledge?'+new URLSearchParams(p)
 );

 function evidence(r){

    const e=E(
        'article',null,'as38-evidence'
    );

    e.append(

        E('strong',
            r.subject_label+' → '+r.object_label),

        E('small',
            r.predicate+' · '+r.decision+
            ' · '+(r.date||'Άγνωστη ημερομηνία')),

        E('small',
            r.locator||'Χωρίς εντοπιστή')
    );

    if(r.pk!=null)
        e.append(B(
            'Πλήρες τεκμήριο',
            ()=>detail(r.pk)
        ));

    if(
        typeof r.url==='string'
        && /^https?:\/\//i.test(r.url)
    )
        e.append(urlLink(r.url));

    return e;
 }

 function mount(host,n){

    const box=E(
        'section',null,'as38 aq33'
    );

    box.dataset.entityId=n.id;

    const name=E('input');

    name.placeholder='Όνομα ιστορικού συστήματος';
    name.value=n.label+' — ερευνητικό σύστημα';
    name.maxLength=120;

    const q=E('input');

    q.placeholder='Αναζήτηση προσώπου ή οργανισμού';

    q.setAttribute(
        'aria-label','Αναζήτηση μέλους'
    );

    const options=E(
        'div',null,'as38-options'
    );

    const membersBox=E(
        'div',null,'as38-members'
    );

    const a=E('input'),b=E('input');

    a.placeholder='Περίοδος Α (προαιρετική)';
    b.placeholder='Περίοδος Β (προαιρετική)';

    a.dataset.period='a';
    b.dataset.period='b';

    const layer=S([
        ['','Όλα τα επίπεδα'],
        ...Object.entries(labels)
    ]);

    const review=S([
        ['', 'Μη απορριφθέντες / μη αμφισβητούμενοι'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const scope=S([
        ['','Όλες οι συνδέσεις'],
        ['internal','Εσωτερικές'],
        ['boundary','Εξωτερικές']
    ]);

    scope.dataset.filter='scope';

    const status=E(
        'p','Όρισε τα μέλη και υπολόγισε.'
    );

    const saveStatus=E('small');

    const out=E(
        'div',null,'as38-output'
    );

    let members=new Map([[n.id,n]]);

    let offset=0,ticket=0,searchTicket=0;

    const key='atlas.system.v38:'+n.id;

    let integrated39=null;

    function invalidate(){

        if(integrated39)
            integrated39.invalidate();

        ticket++;

        box.dataset.ready='false';

        out.replaceChildren();

        status.textContent=
            'Ο ορισμός άλλαξε. Υπολόγισε εκ νέου.';
    }

    function renderMembers(){

        membersBox.replaceChildren();

        for(const m of members.values()){

            const line=E('div');

            line.dataset.memberId=m.id;

            line.append(

                E('strong',m.label),

                E('small',
                    (m.kind||'')+
                    ' · '+(m.namespace||''))
            );

            if(m.id!==n.id){

                line.append(B('Αφαίρεση',()=>{

                    members.delete(m.id);

                    for(const button of options.querySelectorAll(
                        '[data-candidate-id]'
                    )){

                        if(button.dataset.candidateId===m.id)
                            button.disabled=false;
                    }

                    renderMembers();
                    invalidate();
                }));
            }

            membersBox.append(line);
        }

        box.dataset.members=String(
            members.size
        );
    }

    async function search(){

        const t=++searchTicket;

        const d=await req({
            mode:'system_candidates',
            q:q.value.trim()
        });

        if(t!==searchTicket||!box.isConnected)return;

        options.replaceChildren();

        for(const m of d.rows){

            const bt=B(

                m.label+' · '+m.kind+
                ' · '+m.namespace,

                ()=>{

                    if(members.has(m.id))return;

                    if(members.size>=50)
                        throw Error('Μέγιστο 50 μέλη.');

                    members.set(m.id,m);

                    renderMembers();
                    invalidate();

                    bt.disabled=true;
                }
            );

            bt.dataset.candidateId=m.id;
            bt.disabled=members.has(m.id);

            options.append(bt);
        }

        if(!d.rows.length)
            options.append(E(
                'small','Δεν βρέθηκαν καταχωρίσεις.'
            ));
    }

    function save(){

        try{

            localStorage.setItem(
                key,

                JSON.stringify({

                    name:name.value,

                    members:[...members.values()],

                    a:a.value,
                    b:b.value,

                    layer:layer.value,
                    review:review.value
                })
            );

            saveStatus.textContent=
                'Ο ορισμός αποθηκεύτηκε στον συγκεκριμένο browser.';

        }catch(e){

            saveStatus.textContent=
                'Αποτυχία τοπικής αποθήκευσης: '+e.message;
        }
    }

    function restore(){

        try{

            const d=JSON.parse(
                localStorage.getItem(key)||'null'
            );

            if(!d){

                saveStatus.textContent=
                    'Δεν υπάρχει αποθηκευμένος ορισμός.';

                return;
            }

            members=new Map([[n.id,n]]);

            for(const m of (d.members||[]).slice(0,50)){

                if(
                    m
                    && typeof m.id==='string'
                    && typeof m.label==='string'
                    && m.id!==n.id
                    && members.size<50
                ){

                    members.set(m.id,m);
                }
            }

            name.value=String(
                d.name||n.label
            ).slice(0,120);

            a.value=d.a||'';
            b.value=d.b||'';

            layer.value=d.layer||'';
            review.value=d.review||'';

            renderMembers();
            invalidate();

            options.replaceChildren();

            saveStatus.textContent=
                'Ο ορισμός ανακτήθηκε.';

        }catch(e){

            saveStatus.textContent=
                'Αποτυχία ανάκτησης: '+e.message;
        }
    }

    const keys=[

        ['members','Μέλη'],

        ['internal_pairs','Εσωτερικά ζεύγη'],

        ['boundary_pairs',
         'Ζεύγη με εξωτερικούς κόμβους'],

        ['outside_nodes','Εξωτερικές καταχωρίσεις'],

        ['layer_edges','Συνδέσεις ανά επίπεδο'],

        ['claims','Ισχυρισμοί'],

        ['internal_density','Εσωτερική πυκνότητα'],

        ['components','Εσωτερικά υποδίκτυα'],

        ['isolates','Μέλη χωρίς εσωτερικές συνδέσεις']
    ];

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';

        status.textContent='Υπολογισμός…';

        try{

            const d=await req({

                mode:'historical_system',
                id:n.id,

                members:[...members.keys()].join('|'),

                a:a.value.trim(),
                b:b.value.trim(),

                layer:layer.value,
                review:review.value,
                scope:scope.value,

                offset
            });

            if(t!==ticket||!box.isConnected)return;

            out.replaceChildren(E(
                'h4',name.value||'Ιστορικό σύστημα'
            ));

            const table=E(
                'table',null,'an37-table'
            );

            const tr=E('tr');

            tr.append(
                E('th','Μέτρηση'),
                E('th',d.a||'Όλες οι περίοδοι')
            );

            if(d.b)
                tr.append(E('th',d.b));

            table.append(tr);

            for(const [k,l] of keys){

                const r=E('tr');

                r.append(
                    E('td',l),
                    E('td',d.snapshot_a[k])
                );

                if(d.b)
                    r.append(E('td',d.snapshot_b[k]));

                table.append(r);
            }

            for(const [k,l] of Object.entries(labels)){

                const r=E('tr');

                r.append(
                    E('td',l+' (ανά επίπεδο)'),
                    E('td',d.snapshot_a.layers[k])
                );

                if(d.b)
                    r.append(E(
                        'td',d.snapshot_b.layers[k]
                    ));

                table.append(r);
            }

            const wrap=E(
                'div',null,'an37-table-wrap'
            );

            wrap.append(table);
            out.append(wrap);

            if(d.comparison){

                const c=d.comparison;

                out.append(

                    E('p',
                        `Συνδέσεις ανά επίπεδο: ${c.common} κοινές · ${c.only_a} μόνο στην Α · ${c.only_b} μόνο στη Β.`),

                    E('p',
                        'Εσωτερικές: '+
                        d.internal_comparison.common+
                        ' κοινές · '+
                        d.internal_comparison.only_a+
                        ' μόνο Α · '+
                        d.internal_comparison.only_b+
                        ' μόνο Β.')
                );
            }

            out.append(E(

                'p',

                'Τα μέλη είναι σταθερά και επιλέγονται από τον ερευνητή. '+
                'Οι εξωτερικοί κόμβοι δεν προστίθενται στα μέλη. '+
                'Η διαφορά μεταξύ περιόδων δεν αποδεικνύει έναρξη ή λήξη σχέσης.',

                'd32-muted'
            ));

            for(const r of d.rows){

                const card=E(
                    'details',null,'as38-edge'
                );

                card.append(

                    E('summary',
                        r.a.label+' / '+r.b.label+
                        ' · '+labels[r.layer]+
                        ' · '+(
                            r.scope==='internal'
                            ?'Εσωτερική':'Εξωτερική'
                        )),

                    B(r.a.label,
                        ()=>AG30.open(r.a.id)),

                    B(r.b.label,
                        ()=>AG30.open(r.b.id)),

                    E('h4',
                        'Α: '+r.count_a+' ισχυρισμοί')
                );

                for(const x of r.evidence_a)
                    card.append(evidence(x));

                if(d.b){

                    card.append(E(
                        'h4',
                        'Β: '+r.count_b+' ισχυρισμοί'
                    ));

                    for(const x of r.evidence_b)
                        card.append(evidence(x));
                }

                if(r.count_a>5||r.count_b>5){

                    card.append(E(
                        'small',
                        'Έως 5 τεκμήρια ανά περίοδο. Πλήρης πρόσβαση από τους φακέλους.'
                    ));
                }

                out.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return load();
            });

            const next=B('→',()=>{

                offset+=25;

                return load();
            });

            prev.disabled=offset===0;
            next.disabled=offset+25>=d.total;

            out.append(

                prev,

                E('span',
                    ' '+d.total+
                    ' συνδέσεις στο φίλτρο '),

                next
            );

            const details=E('details');

            details.append(

                E('summary',
                    'Κάλυψη και αποτύπωμα'),

                E('pre',JSON.stringify({

                    examined:d.coverage,

                    a:d.snapshot_a.coverage,

                    b:d.snapshot_b?.coverage,

                    fingerprint:d.fingerprint

                },null,2))
            );

            out.append(details);

            box.dataset.ready='true';

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.total=String(d.total);

            box.dataset.a=d.a;
            box.dataset.b=d.b;
            box.dataset.scope=d.scope;

            status.textContent=
                'Ανάλυση '+d.members.length+
                ' σταθερών μελών.';

        }catch(e){

            if(t===ticket){

                out.replaceChildren();

                status.textContent=
                    'Αδυναμία ανάλυσης: '+e.message;
            }
        }
    }

    function reset(){

        offset=0;

        return load();
    }

    const searchbar=E(
        'div',null,'aq33-controls'
    );

    searchbar.append(

        q,

        B(
            'Αναζήτηση μέλους',
            search,
            'as38-search'
        )
    );

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        a,b,layer,review,scope,

        B(
            'Υπολογισμός συστήματος',
            reset,
            'as38-run'
        )
    );

    const store=E(
        'div',null,'aq33-controls'
    );

    store.append(

        name,

        B(
            'Αποθήκευση ορισμού',
            save,
            'as38-save'
        ),

        B(
            'Ανάκτηση ορισμού',
            restore,
            'as38-restore'
        ),

        saveStatus
    );

    box.append(

        E('h3','Ιστορικό σύστημα'),

        E('p',

            'Δημιούργησε μια ερευνητική ομάδα με συγκεκριμένες αποθηκευμένες ταυτότητες '+
            'και σύγκρινε τη δομή της στον χρόνο. '+
            'Δεν αποτελεί επιβεβαιωμένη ιστορική ομάδα.',

            'd32-muted'),

        store,searchbar,options,membersBox,
        controls,status,out
    );

    host.append(box);

    integrated39=AG39.mount(

        box,

        n,

        ()=>({

            id:n.id,

            members:[...members.keys()].sort().join('|'),

            a:a.value.trim(),

            b:b.value.trim(),

            layer:layer.value,

            review:review.value
        }),

        status
    );



    box.addEventListener(
        'atlas40:apply',

        async event=>{

            const d=event.detail;

            if(
                !d
                ||!Array.isArray(d.members)
                ||d.members.length>50
                ||!d.members.some(m=>m.id===n.id)
            )return;

            members=new Map([[n.id,n]]);

            for(const m of d.members){

                if(
                    m
                    &&typeof m.id==='string'
                    &&typeof m.label==='string'
                    &&m.id!==n.id
                    &&members.size<50
                ){

                    members.set(m.id,m);
                }
            }

            name.value=String(
                d.question||'Ερευνητικός φάκελος'
            ).slice(0,120);

            a.value=d.a||'';

            b.value=d.b||'';

            layer.value=d.layer||'';

            review.value=d.review||'';

            scope.value='';

            renderMembers();

            invalidate();

            await reset();

            if(
                box.dataset.ready!=='true'
                ||!box.isConnected
            )return;

            const integrated=box.querySelector(
                '.ar39'
            );

            if(integrated){

                integrated.open=true;

                integrated.querySelector(
                    '.ar39-run'
                )?.click();
            }
        }
    );


    renderMembers();

    q.onkeydown=e=>{

        if(e.key==='Enter')
            search().catch(err);
    };

    for(const x of [
        a,b,layer,review,scope
    ]){

        x.onchange=invalidate;
    }

    load();
 }

 return {mount};

})();



/* ATLAS 3.9 INTEGRATED RESEARCH ENGINE */

const AG39=(()=>{

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)
        e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 const warnings={

    network_node_cap:
        'Περιορισμός αριθμού κόμβων',

    network_boundary:
        'Υπάρχουν συνδέσεις εκτός υποδικτύου',

    tenure_search_cap:
        'Περιορισμένη αναζήτηση θητειών',

    unreviewed_claims:
        'Υπάρχουν μη αξιολογημένοι ισχυρισμοί',

    missing_source_locator:
        'Ελλιπείς εντοπιστές πηγών',

    all_periods_projection:
        'Συνδυασμός διαφορετικών ιστορικών περιόδων',

    canonical_ontology_projection_empty:
        'Η κανονικοποιημένη οντολογική προβολή δεν έχει ακόμη πληρωθεί',

    claim_import_record_count_difference:
        'Διαφορά πλήθους ισχυρισμών και εισαγόμενων εγγραφών'
 };

 const checkNames={

    seed_degree:
        'Συμφωνία άμεσων συνδέσεων',

    one_hop_nodes:
        'Συμφωνία κόμβων ενός επιπέδου',

    system_claims:
        'Συμφωνία ισχυρισμών συστήματος',

    system_boundary:
        'Συμφωνία εξωτερικών συνδέσεων'
 };

 function mount(host,n,getDefinition,before){

    const box=E(
        'details',null,'ar39'
    );

    box.append(
        E('summary','Ενοποιημένο ερευνητικό εργαστήριο')
    );

    const inner=E('div',null,'ar39-inner');

    const radius=E('select');

    radius.append(

        new Option('Ένα επίπεδο δικτύου','1'),

        new Option('Δύο επίπεδα δικτύου','2')
    );

    radius.dataset.filter='radius';

    const status=E(
        'p','Χρησιμοποίησε τον τρέχοντα ορισμό του συστήματος.'
    );

    const out=E(
        'div',null,'ar39-output'
    );

    let result=null,ticket=0,signature='';

    function definition(){

        return {

            mode:'research_bundle',

            ...getDefinition(),

            radius:radius.value
        };
    }

    function invalidate(){

        ticket++;

        result=null;

        box.dataset.ready='false';

        download.disabled=true;

        out.replaceChildren();

        status.textContent=
            'Ο ορισμός άλλαξε. Απαιτείται νέα ανάλυση.';
    }

    function exportReport(){

        if(
            !result
            ||signature!==JSON.stringify(definition())
        ){

            invalidate();

            return;
        }

        const blob=new Blob(

            [JSON.stringify(result,null,2)],

            {type:'application/json;charset=utf-8'}
        );

        const url=URL.createObjectURL(blob);

        const a=document.createElement('a');

        a.href=url;

        a.download=
            'atlas-research-'+
            result.fingerprint.slice(0,16)+'.json';

        document.body.append(a);

        a.click();

        a.remove();

        setTimeout(
            ()=>URL.revokeObjectURL(url),
            1000
        );
    }

    const download=B(

        'Εξαγωγή αναφοράς JSON',

        exportReport,

        'ar39-export'
    );

    download.disabled=true;

    function table(rows){

        const t=E(
            'table',null,'an37-table'
        );

        for(const [label,value] of rows){

            const tr=E('tr');

            tr.append(
                E('th',label),
                E('td',value)
            );

            t.append(tr);
        }

        const wrap=E(
            'div',null,'an37-table-wrap'
        );

        wrap.append(t);

        return wrap;
    }

    function render(d){

        const m=d.manifest;

        out.replaceChildren();

        out.append(

            E('h4',
                'Ερευνητικός ορισμός'),

            E('p',
                m.members.length+
                ' σταθερά μέλη · αρχική οντότητα: '+
                m.seed.label)
        );

        const overall=E(

            'p',

            d.consistent
                ?'Οι εφαρμοστέοι διασταυρωτικοί έλεγχοι συμφωνούν.'
                :'Εντοπίστηκε ασυμφωνία μεταξύ μηχανών.',

            d.consistent?'ar39-ok':'ar39-warning'
        );

        out.append(overall);

        for(const [key,p] of Object.entries(m.periods)){

            const section=E(
                'article',null,'ar39-period'
            );

            const s=p.system;

            const g=p.network.graph;

            const z=p.network.seed_metrics;

            section.append(

                E('h4',
                    'Περίοδος '+key.toUpperCase()+
                    ' — '+(p.when||'Όλες οι περίοδοι')),

                E('p',
                    'Ιστορικό σύστημα: σταθερή ερευνητική ομάδα.'),

                table([

                    ['Μέλη',s.members],

                    ['Εσωτερικές συνδέσεις',s.internal_pairs],

                    ['Εξωτερικές συνδέσεις',s.boundary_pairs],

                    ['Ισχυρισμοί',s.claims],

                    ['Πυκνότητα',s.internal_density],

                    ['Απομονωμένα μέλη',s.isolates]
                ]),

                E('p',
                    'Μαθηματικό υποδίκτυο της αρχικής οντότητας.'),

                table([

                    ['Κόμβοι',g.nodes],

                    ['Συνδέσεις',g.edges],

                    ['Κοινότητες',g.communities],

                    ['Σημεία άρθρωσης',g.articulation_points],

                    ['Degree αρχικής οντότητας',z.degree],

                    ['Betweenness',z.betweenness],

                    ['Harmonic',z.harmonic],

                    ['Απώλεια ζευγών μετά την αφαίρεση',
                     z.lost_pairs],

                    ['Συνδέσεις εκτός υποδικτύου',
                     g.boundary_edges],

                    ['Επικαλυπτόμενοι ισχυρισμοί θητειών',
                     p.temporal.overlap_total]
                ])
            );

            const checks=E(
                'div',null,'ar39-checks'
            );

            for(const [k,v] of Object.entries(
                p.consistency
            )){

                checks.append(

                    E('p',

                        (checkNames[k]||k)+
                        ': '+(v?'PASS':'FAIL'),

                        v?'ar39-ok':'ar39-warning')
                );
            }

            section.append(checks);

            out.append(section);
        }

        if(m.comparison){

            const c=m.comparison;

            out.append(

                E('h4',
                    'Σύγκριση καταγεγραμμένων σχέσεων'),

                table([

                    ['Κοινές συνδέσεις ανά επίπεδο',c.common],

                    ['Μόνο στην Α',c.only_a],

                    ['Μόνο στη Β',c.only_b],

                    ['Ένωση',c.union]
                ])
            );
        }

        const f=m.financial;

        out.append(

            E('h4','Οικονομική κάλυψη'),

            E('p',
                'Αφορά αποκλειστικά την αρχική οντότητα, '+
                'όλες τις περιόδους και τους ανεξάρτητους κανόνες '+
                'αξιολόγησης της οικονομικής μηχανής. '+
                'Δεν εφαρμόζονται τα χρονικά φίλτρα της ομάδας.',
                'd32-muted'),

            table([

                ['Οικονομικές σειρές',f.series_total],

                ['Ισχυρισμοί παρατηρήσεων',
                    f.counts.observation_claims||0],

                ['Καταχωρίσεις μετρήσεων',
                    f.counts.measure_records||0]
            ])
        );

        const i=m.inventory;

        out.append(

            E('h4','Απογραφή διαθέσιμης γνώσης'),

            E('p',
                'Αφορά τη δομημένη βάση γνώσης, όχι το σύνολο των αρχείων.',
                'd32-muted'),

            table([

                ['Οντότητες',i.entities],

                ['Ισχυρισμοί',i.claims],

                ['Εισαγόμενες εγγραφές',i.imported_records],

                ['Με URL και εντοπιστή',i.source_locators],

                ['Μη αξιολογημένοι',
                    i.review_states.unreviewed||0],

                ['Αποδεκτοί',
                    i.review_states.accepted||0],

                ['Αμφισβητούμενοι',
                    i.review_states.contested||0]
            ])
        );

        const sources=E('details');

        sources.append(

            E('summary',
                'Κάλυψη ανά συλλογή και τύπο εγγραφής'),

            table(i.datasets.map(
                r=>[
                    r.dataset+' / '+r.record_kind,

                    r.with_locator+' / '+r.total
                ]
            ))
        );

        out.append(sources);

        const ontology=E('details');

        ontology.append(

            E('summary',
                'Κανονικοποιημένες υποψήφιες εγγραφές'),

            table(
                Object.entries(i.canonical_tables)
            )
        );

        out.append(ontology);

        out.append(
            E('h4','Περιορισμοί και ερευνητικά κενά')
        );

        for(const w of m.warnings){

            const key=w.split(':').pop();

            out.append(

                E('p',

                    warnings[key]||w,

                    'ar39-warning')
            );
        }

        out.append(

            E('p',
                'Οι έλεγχοι εξετάζουν τη συμφωνία των μηχανών. '+
                'Δεν πιστοποιούν την ιστορική αλήθεια των πηγών. '+
                'Η εξαγωγή περιλαμβάνει συνοπτικά αποτελέσματα '+
                'και αποτυπώματα, όχι όλα τα πρωτογενή τεκμήρια.',
                'd32-muted')
        );

        const manifest=E(
            'details',null,'ar39-manifest'
        );

        manifest.append(

            E('summary',
                'Αναπαραγώγιμη ερευνητική αναφορά'),

            E('pre',JSON.stringify(d,null,2))
        );

        out.append(

            E('small',
                'SHA-256: '+d.fingerprint),

            manifest
        );
    }

    async function run(){

        const t=++ticket;

        const params=definition();

        const requested=JSON.stringify(params);

        result=null;

        download.disabled=true;

        box.dataset.ready='false';

        out.replaceChildren();

        status.textContent='Ενοποιημένη ανάλυση…';

        try{

            const d=await api(

                'knowledge?'+
                new URLSearchParams(params)
            );

            if(
                t!==ticket
                ||!box.isConnected
                ||requested!==JSON.stringify(definition())
            )return;

            render(d);

            result=d;

            signature=requested;

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.consistent=String(d.consistent);

            box.dataset.ready='true';

            download.disabled=false;

            status.textContent=
                'Ανάλυση ολοκληρώθηκε · '+d.method;

        }catch(e){

            if(t===ticket){

                status.textContent=
                    'Αδυναμία ανάλυσης: '+e.message;
            }
        }
    }

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        radius,

        B(
            'Ενοποιημένη ανάλυση',
            run,
            'ar39-run'
        ),

        download
    );

    inner.append(

        E('p',
            'Χρησιμοποιεί τα ίδια μέλη, περιόδους και φίλτρα '+
            'με τον τρέχοντα ορισμό του ιστορικού συστήματος. '+
            'Κάθε μηχανή διατηρεί τα δικά της όρια.',
            'd32-muted'),

        controls,status,out
    );

    box.append(inner);

    host.insertBefore(box,before);

    radius.onchange=invalidate;

    return {invalidate};
 }

 return {mount};

})();



/* ATLAS 4.0 RESEARCH WORKSPACE */



/* ATLAS 4.1 ONTOLOGY PROJECTION */

const AG41=(()=>{

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn){

    const b=E('button',text);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function mount(host,n){

    const box=E('details',null,'a41');

    box.dataset.entityId=n.id;

    box.append(
        E('summary','Δομή ιστορικής γνώσης')
    );

    const output=E('div',null,'a41-output');

    box.append(output);

    host.append(box);

    let offset=0,ticket=0,loaded=false;

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Ανάκτηση…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'ontology_projection',
                    id:n.id,
                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',
                    'Κανονικοποιημένες υποψήφιες εγγραφές. '+
                    'Δεν αποτελούν πιστοποιημένα ιστορικά γεγονότα.',
                    'a40-muted'),

                E('p',
                    d.counts.total+' ισχυρισμοί · '+
                    d.counts.relations+' σχέσεις · '+
                    d.counts.interests+' μετοχικές εγγραφές · '+
                    d.counts.observations+' παρατηρήσεις')
            );

            for(const r of d.rows){

                const card=E(
                    'details',null,'a41-record'
                );

                card.append(

                    E('summary',
                        r.subject_label+' / '+
                        (r.object_label||r.predicate)),

                    E('p',
                        r.predicate+' · '+r.decision),

                    E('p',
                        r.relation_id
                        ?'Κανονικοποιημένη σχέση υποψηφίου'
                        :'Διατηρείται ως αρχικός ισχυρισμός'),

                    E('small',
                        'Στάδιο: '+r.stage)
                );

                if(r.bps!==null){

                    card.append(
                        E('p',
                            'Αναφερόμενο ποσοστό: '+
                            (r.bps/100)+'%'),

                        E('pre',r.basis)
                    );
                }

                card.append(
                    E('p',
                        'Χρονικό μοντέλο: '+r.period.kind),

                    E('small',
                        r.locator||'Χωρίς εντοπιστή'),

                    E('pre',
                        r.reasons.join('\n'))
                );

                if(r.pk!=null){

                    card.append(B(
                        'Αρχική καταχώριση',
                        ()=>detail(r.pk)
                    ));
                }

                if(
                    typeof r.url==='string'
                    && /^https?:\/\//i.test(r.url)
                ){

                    card.append(urlLink(r.url));
                }

                card.append(
                    E('small',
                        'SHA-256 αρχικής καταχώρισης: '+
                        r.raw_sha256)
                );

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return load();
            });

            const next=B('→',()=>{

                offset+=25;

                return load();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.total;

            output.append(
                prev,
                E('span',
                    ' '+d.total+' ισχυρισμοί '),
                next
            );

            box.dataset.total=String(d.total);

            box.dataset.relations=String(
                d.counts.relations
            );

            box.dataset.interests=String(
                d.counts.interests
            );

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            output.replaceChildren(
                E('p','Αδυναμία ανάκτησης: '+e.message)
            );
        }
    }

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)
            load();
    });
 }

 return {mount};

})();



/* ATLAS 4.2 EVIDENCE ARCHITECTURE */

const AG42=(()=>{

 const labels={
    pdf_page_candidate:
        'Υποψήφια σελίδα PDF',

    conflicting_page_references:
        'Αντικρουόμενες αναφορές σελίδας',

    unverified_remote_reference:
        'Μη πιστοποιημένη διαδικτυακή παραπομπή',

    local_or_unknown_reference:
        'Τοπική ή άγνωστη αναφορά'
 };

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn){

    const b=E('button',text);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function mount(host,n){

    const box=E('details',null,'a42');

    box.dataset.entityId=n.id;

    box.append(
        E('summary','Πρωτογενή αρχεία και τεκμήρια')
    );

    const inner=E('div',null,'a42-inner');

    const state=E('select');

    state.append(
        new Option('Όλες οι παραπομπές','')
    );

    for(const [k,v] of Object.entries(labels)){

        state.append(new Option(v,k));
    }

    const linked=E('input');

    linked.type='checkbox';

    const label=E('label');

    label.append(
        linked,
        document.createTextNode(
            ' Μόνο με καταγεγραμμένο τοπικό αρχείο πηγής'
        )
    );

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(state,label);

    const output=E('div',null,'a42-output');

    inner.append(

        E('p',
            'Η παραπομπή, το έγγραφο και η έκδοση του αρχείου '+
            'είναι διαφορετικά αντικείμενα. Η ύπαρξη PDF δεν '+
            'πιστοποιεί από μόνη της τον ιστορικό ισχυρισμό.',
            'a40-muted'),

        controls,output
    );

    box.append(inner);

    host.append(box);

    let offset=0,ticket=0,loaded=false;

    function reset(){

        offset=0;

        return load();
    }

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Ανάκτηση τεκμηρίων…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'evidence_index',
                    id:n.id,
                    offset,
                    state:state.value,
                    linked:linked.checked?'1':'0'
                })
            );

            if(t!==ticket||!box.isConnected)return;

            const g=d.global_stats.counts;

            output.replaceChildren(

                E('h4','Κάλυψη αρχείου'),

                E('p',
                    g.document+' αναγνωριστικά εγγράφων · '+
                    g.anchor+' συνδέσεις ισχυρισμών · '+
                    g.version+' καταγεγραμμένες εκδόσεις'),

                E('p',
                    g.local_file+' τοπικά αρχεία που απογράφηκαν · '+
                    g.certified_spatial_anchors+
                    ' πιστοποιημένες χωρικές παραπομπές',
                    'a40-muted')
            );

            const quality=E('details');

            quality.append(
                E('summary','Κατάσταση παραπομπών')
            );

            for(const [k,v] of Object.entries(
                d.summary
            )){

                quality.append(
                    E('p',(labels[k]||k)+': '+v)
                );
            }

            output.append(quality);

            for(const r of d.rows){

                const card=E(
                    'details',null,'a42-record'
                );

                card.append(

                    E('summary',
                        r.subject_label+' / '+
                        (r.object_label||r.predicate)),

                    E('p',
                        labels[r.state]||r.state),

                    E('p',
                        r.locator||'Χωρίς εντοπιστή'),

                    E('small',
                        'Υποψήφια φυσική σελίδα: '+
                        (r.physical_page??'Άγνωστη')),

                    E('small',
                        'Αναγνωριστικό εγγράφου: '+
                        r.document_id)
                );

                if(r.pk!=null){

                    card.append(
                        B('Αρχική καταχώριση',
                            ()=>detail(r.pk))
                    );
                }

                if(/^https?:\/\//i.test(r.url)){

                    card.append(urlLink(r.url));
                }

                if(!r.versions.length){

                    card.append(E(
                        'p',
                        'Δεν έχει συνδεθεί πραγματικό αρχείο '+
                        'με αυτή την παραπομπή.',
                        'a42-warning'
                    ));
                }

                for(const v of r.versions){

                    const version=E(
                        'div',null,'a42-version'
                    );

                    version.append(

                        E('strong',
                            'Ανακτημένο αρχείο'),

                        E('small',
                            'SHA-256: '+v.sha256),

                        E('small',
                            'Μέγεθος: '+v.bytes+' bytes'),

                        E('small',
                            'Τοπική διαδρομή: '+v.path),

                        E('small',
                            'Ανάκτηση: '+v.retrieved),

                        E('small',
                            'Έλεγχος: '+v.validation),

                        E('small',
                            'Αριθμός σελίδων: '+
                            (v.page_count??'Μη αναλυμένος')),

                        E('p',
                            v.page_exists_in_parsed_version===true
                            ?'Η αναφερόμενη σελίδα υπάρχει στην αναλυμένη έκδοση.'
                            :v.page_exists_in_parsed_version===false
                            ?'Η σελίδα βρίσκεται εκτός ορίων της έκδοσης.'
                            :'Η φυσική σελίδα δεν έχει ακόμη ελεγχθεί.'),

                        E('p',
                            'Το χωρίο και οι συντεταγμένες '+
                            'δεν έχουν πιστοποιηθεί.',
                            'a42-warning')
                    );

                    const viewer=B(

                        'Προβολή πραγματικού PDF',

                        ()=>AG43.open(
                            r.claim_id,v.sha256
                        )
                    );

                    viewer.className=
                        'a43-open a40-primary';

                    viewer.dataset.claimId=
                        r.claim_id;

                    viewer.dataset.sha256=
                        v.sha256;

                    version.append(viewer);

                    if(r.physical_page){

                        version.append(B(

                            'Αναλυμένη εικόνα σελίδας',

                            ()=>AG44.open(
                                v.sha256,
                                r.physical_page
                            )
                        ));
                    }

                    card.append(version);
                }

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return load();
            });

            const next=B('→',()=>{

                offset+=25;

                return load();
            });

            prev.disabled=offset===0;
            next.disabled=offset+25>=d.total;

            output.append(

                prev,

                E('span',
                    ' '+d.total+' παραπομπές '),

                next
            );

            box.dataset.total=String(d.total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(t===ticket){

                output.replaceChildren(
                    E('p',
                        'Αδυναμία ανάκτησης: '+e.message)
                );
            }
        }
    }

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)load();
    });

    state.onchange=reset;

    linked.onchange=reset;
 }

 return {mount};

})();



/* ATLAS 4.3 EVIDENCE VIEWER */

const AG43=(()=>{

 const KEY='atlas.evidence.notes.v43';

 const MAX_NOTES=500;

 let current=null;

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)
        e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function notes(){

    const raw=JSON.parse(
        localStorage.getItem(KEY)||'[]'
    );

    if(!Array.isArray(raw)){

        throw Error(
            'Μη έγκυρο αρχείο σημειώσεων.'
        );
    }

    return raw;
 }

 function exportNotes(){

    const payload={

        schema:'atlas-evidence-notebook-v43',

        exported_at:new Date().toISOString(),

        revisions:notes(),

        historical_verification:false
    };

    const blob=new Blob(

        [JSON.stringify(payload,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download='atlas-evidence-notebook.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
 }

 function renderNotebook(box){

    const output=box.querySelector(
        '.a43-notebook-list'
    );

    if(!output)return;

    try{

        const all=notes();

        output.replaceChildren(

            E('p',
                all.length+' αποθηκευμένες αναθεωρήσεις.')
        );

        if(!all.length){

            output.append(E(
                'p',

                'Οι σημειώσεις που καταγράφεις κατά την ανάγνωση '+
                'πρωτογενών εγγράφων εμφανίζονται εδώ.',

                'a40-muted'
            ));
        }

        for(const n of all.slice(-30).reverse()){

            const card=E(
                'details',null,'a43-note'
            );

            card.dataset.revisionId=n.id;

            card.append(

                E('summary',
                    'Σελίδα '+n.page+
                    ' · '+n.recorded_at),

                E('small',
                    n.locator||'Χωρίς αρχικό εντοπιστή'),

                E('p',n.note),

                E('small',
                    'SHA-256 έκδοσης: '+n.sha256)
            );

            if(n.quote){

                card.append(

                    E('h4',
                        'Μεταγραφή του ερευνητή'),

                    E('blockquote',n.quote)
                );
            }

            card.append(

                E('small',
                    'Μη πιστοποιημένη ερευνητική σημείωση.'),

                B(
                    'Άνοιγμα πρωτοτύπου',

                    ()=>open(
                        n.claim_id,
                        n.sha256,
                        n.page
                    )
                )
            );

            output.append(card);
        }

        if(all.length>30){

            output.append(E(

                'small',

                'Εμφανίζονται οι 30 νεότερες αναθεωρήσεις. '+
                'Η εξαγωγή περιλαμβάνει όλες.'
            ));
        }

        box.dataset.count=String(all.length);

    }catch(e){

        output.replaceChildren(

            E('p',
                'Αδυναμία ανάγνωσης σημειώσεων: '+
                e.message)
        );
    }
 }

 function refreshNotebooks(){

    for(const box of document.querySelectorAll(
        '.a43-notebook'
    )){

        renderNotebook(box);
    }
 }

 function notebook(host){

    const box=E(
        'details',null,'a43-notebook'
    );

    box.append(

        E('summary',
            'Σημειωματάριο πρωτογενών τεκμηρίων'),

        E('p',

            'Οι αναθεωρήσεις αποθηκεύονται στον συγκεκριμένο browser. '+
            'Δεν μεταβάλλουν τους ιστορικούς ισχυρισμούς '+
            'ή τις αξιολογήσεις τους.',

            'a40-muted'),

        B('Εξαγωγή όλων των σημειώσεων',
            exportNotes),

        E('div',null,'a43-notebook-list')
    );

    host.append(box);

    renderNotebook(box);
 }

 function pageNumber(value,count){

    if(
        !/^[1-9][0-9]{0,6}$/.test(
            String(value)
        )
    ){

        throw Error(
            'Χρησιμοποίησε θετικό αριθμό φυσικής σελίδας.'
        );
    }

    const page=Number(value);

    if(count!==null&&page>count){

        throw Error(
            'Η σελίδα υπερβαίνει το γνωστό πλήθος σελίδων.'
        );
    }

    return page;
 }

 function saveRevision(d,page,quote,note){

    const all=notes();

    if(all.length>=MAX_NOTES){

        throw Error(
            'Έχει συμπληρωθεί το όριο του σημειωματαρίου. '+
            'Εξήγαγε πρώτα τις σημειώσεις σου.'
        );
    }

    if(
        !note.trim()
        &&!quote.trim()
    ){

        throw Error(
            'Η σημείωση και η μεταγραφή είναι κενές.'
        );
    }

    const previous=[...all].reverse().find(

        x=>x.claim_id===d.claim_id
        &&x.sha256===d.sha256
        &&x.page===page
    );

    const revision={

        id:crypto.randomUUID(),

        previous_revision_id:
            previous?.id||null,

        recorded_at:
            new Date().toISOString(),

        claim_id:d.claim_id,

        document_id:d.document_id,

        sha256:d.sha256,

        source_url:d.url,

        locator:d.locator,

        page,

        quote:quote.trim(),

        note:note.trim(),

        verification:'researcher_note_unverified',

        spatial_certified:false
    };

    all.push(revision);

    localStorage.setItem(
        KEY,JSON.stringify(all)
    );

    refreshNotebooks();

    return revision;
 }

 function decode(data){

    const raw=atob(data);

    const bytes=new Uint8Array(raw.length);

    for(let i=0;i<raw.length;i++){

        bytes[i]=raw.charCodeAt(i);
    }

    return bytes;
 }

 async function verifyBytes(bytes,digest){

    const hash=await crypto.subtle.digest(
        'SHA-256',bytes
    );

    const actual=[...new Uint8Array(hash)]
        .map(x=>x.toString(16).padStart(2,'0'))
        .join('');

    if(actual!==digest){

        throw Error(
            'Αποτυχία ακεραιότητας αρχείου στον browser.'
        );
    }
 }

 async function open(cid,digest,initialPage){

    if(current&&current.open){

        current.close();
    }

    const dialog=E(
        'dialog',null,'a43-viewer'
    );

    dialog.setAttribute(
        'aria-label','Προβολή πρωτογενούς τεκμηρίου'
    );

    dialog.dataset.ready='false';

    dialog.dataset.claimId=cid;

    dialog.dataset.sha256=digest;

    current=dialog;

    const header=E(
        'div',null,'a43-header'
    );

    const status=E(
        'p','Έλεγχος τοπικού αρχείου…'
    );

    header.append(

        E('h2','Πρωτογενές τεκμήριο'),

        B(
            'Κλείσιμο',
            ()=>dialog.close(),
            'a43-close'
        )
    );

    const body=E(
        'div',null,'a43-body'
    );

    dialog.append(header,status,body);

    let blobUrl=null;

    dialog.addEventListener(
        'close',()=>{

            if(blobUrl){

                URL.revokeObjectURL(blobUrl);
            }

            dialog.remove();

            if(current===dialog)
                current=null;
        }
    );

    document.body.append(dialog);

    dialog.showModal();

    try{

        const d=await api(

            'knowledge?'+
            new URLSearchParams({

                mode:'evidence_document',

                claim_id:cid,

                sha256:digest
            })
        );

        if(!dialog.open)return;

        if(
            d.claim_id!==cid
            ||d.sha256!==digest
            ||!d.byte_verified
        ){

            throw Error(
                'Ασυμφωνία αναγνωριστικού τεκμηρίου.'
            );
        }

        const bytes=decode(d.content_b64);

        if(bytes.length!==d.bytes){

            throw Error(
                'Ασυμφωνία μεγέθους αρχείου.'
            );
        }

        await verifyBytes(bytes,digest);

        if(!dialog.open)return;

        const blob=new Blob(
            [bytes],{type:'application/pdf'}
        );

        blobUrl=URL.createObjectURL(blob);

        const page=E('input');

        page.type='number';

        page.min='1';

        page.value=String(
            initialPage||d.physical_page||1
        );

        page.className='a43-page';

        page.setAttribute(
            'aria-label','Φυσική σελίδα'
        );

        if(d.page_count!==null){

            page.max=String(d.page_count);
        }

        const frame=E('iframe');

        frame.title='Προβολή τοπικού PDF';

        frame.className='a43-pdf';

        frame.referrerPolicy='no-referrer';

        const original=E(
            'a','Άνοιγμα PDF σε νέα καρτέλα'
        );

        original.target='_blank';

        original.rel='noopener noreferrer';

        function navigate(){

            const p=pageNumber(
                page.value,d.page_count
            );

            const url=blobUrl+'#page='+p;

            original.href=url;

            frame.src=url;

            dialog.dataset.page=String(p);
        }

        const tools=E(
            'div',null,'a43-tools'
        );

        tools.append(

            E('span','Φυσική σελίδα'),

            page,

            B('Μετάβαση',navigate),

            original
        );

        const left=E(
            'section',null,'a43-document'
        );

        left.append(

            tools,

            E('p',

                'Αρχική παραπομπή: '+
                (d.locator||'Άγνωστη')),

            E('small',

                'Η αναφερόμενη σελίδα είναι υποψήφια. '+
                'Η προβολή χρησιμοποιεί τον PDF viewer του browser.',

                'a40-muted'),

            frame
        );

        const right=E(
            'section',null,'a43-research'
        );

        const quote=E('textarea');

        quote.rows=5;

        quote.maxLength=2000;

        quote.placeholder=
            'Προαιρετική χειροκίνητη μεταγραφή του χωρίου';

        quote.className='a43-quote';

        const note=E('textarea');

        note.rows=7;

        note.maxLength=3000;

        note.placeholder=
            'Τι παρατηρείς; Τι παραμένει αβέβαιο;';

        note.className='a43-note-input';

        const saveStatus=E('p');

        const history=E(
            'div',null,'a43-history'
        );

        function renderHistory(){

            history.replaceChildren(

                E('h4','Ιστορικό αναθεωρήσεων')
            );

            const all=notes().filter(

                x=>x.claim_id===cid
                &&x.sha256===digest
            );

            for(const r of all.slice(-10).reverse()){

                const card=E('details');

                card.append(

                    E('summary',

                        'Σελίδα '+r.page+
                        ' · '+r.recorded_at),

                    E('p',r.note),

                    E('blockquote',r.quote),

                    B('Χρήση ως βάση νέας αναθεώρησης',

                        ()=>{

                            page.value=String(r.page);

                            quote.value=r.quote;

                            note.value=r.note;

                            navigate();
                        })
                );

                history.append(card);
            }

            dialog.dataset.revisions=String(
                all.length
            );
        }

        const save=B(

            'Αποθήκευση νέας αναθεώρησης',

            ()=>{

                try{

                    const p=pageNumber(
                        page.value,d.page_count
                    );

                    saveRevision(

                        d,p,

                        quote.value,

                        note.value
                    );

                    renderHistory();

                    saveStatus.textContent=
                        'Η νέα αναθεώρηση αποθηκεύτηκε.';

                }catch(e){

                    saveStatus.textContent=e.message;
                }
            },

            'a43-save a40-primary'
        );

        right.append(

            E('h3','Ταυτότητα τεκμηρίου'),

            E('small',

                'SHA-256: '+d.sha256),

            E('p',

                d.bytes+' bytes · '+
                d.validation),

            E('p',

                'Φυσικές σελίδες: '+
                (d.page_count??'Μη αναλυμένο PDF')),

            E('p',

                'Η ακεραιότητα των bytes ελέγχθηκε '+
                'στον server και στον browser.',

                'a43-success'),

            E('p',

                'Δεν έχει πιστοποιηθεί συγκεκριμένο χωρίο '+
                'ή περιοχή της σελίδας.',

                'a42-warning'),

            E('h3','Ερευνητική σημείωση'),

            E('label','Χειροκίνητη μεταγραφή'),

            quote,

            E('label','Παρατηρήσεις και ερωτήματα'),

            note,

            save,

            saveStatus,

            history
        );

        body.append(left,right);

        navigate();

        renderHistory();

        dialog.dataset.ready='true';

        dialog.dataset.byteVerified='true';

        status.textContent=
            'Τοπικό αρχείο διαθέσιμο — έλεγχος SHA-256: PASS';

    }catch(e){

        if(dialog.open){

            status.textContent=
                'Αδυναμία προβολής: '+e.message;
        }
    }
 }

 return {
    open,
    notebook
 };

})();



/* ATLAS 4.4A EVIDENCE INDEX */

const AG44=(()=>{

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)
        e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 const req=p=>api(
    'knowledge?'+new URLSearchParams(p)
 );

 let current=null;

 async function open(digest,page){

    if(current?.open)
        current.close();

    const dialog=E(
        'dialog',null,'a44-viewer'
    );

    current=dialog;

    dialog.dataset.ready='false';

    const header=E(
        'div',null,'a43-header'
    );

    header.append(
        E('h2','Ψηφιακή σελίδα πρωτογενούς πηγής'),
        B('Κλείσιμο',
            ()=>dialog.close(),
            'a44-close')
    );

    const status=E('p','Ανάκτηση σελίδας…');

    const body=E(
        'div',null,'a44-body'
    );

    dialog.append(header,status,body);

    dialog.addEventListener('close',()=>{

        dialog.remove();

        if(current===dialog)
            current=null;
    });

    document.body.append(dialog);

    dialog.showModal();

    try{

        const d=await req({

            mode:'evidence_text_page',

            sha256:digest,

            page
        });

        if(!dialog.open)return;

        if(
            d.sha256!==digest
            ||d.page!==Number(page)
        )
            throw Error('Ασυμφωνία ταυτότητας σελίδας.');

        const bytes=Uint8Array.from(
            atob(d.png_b64),
            c=>c.charCodeAt(0)
        );

        const hash=await crypto.subtle.digest(
            'SHA-256',bytes
        );

        const actual=[...new Uint8Array(hash)]
            .map(x=>x.toString(16).padStart(2,'0'))
            .join('');

        if(actual!==d.png_hash)
            throw Error('Αλλοιωμένη εικόνα σελίδας.');

        if(!dialog.open)return;

        const left=E('section');

        const tools=E(
            'div',null,'a43-tools'
        );

        const prev=B(
            '←',
            ()=>open(digest,d.page-1)
        );

        const next=B(
            '→',
            ()=>open(digest,d.page+1)
        );

        prev.disabled=d.page===1;

        next.disabled=d.page===d.page_count;

        tools.append(
            prev,
            E('strong',
                `Σελίδα ${d.page} / ${d.page_count}`),
            next
        );

        const sheet=E(
            'div',null,'a44-sheet'
        );

        const img=E(
            'canvas',null,'a44-image'
        );

        img.setAttribute('role','img');

        img.setAttribute(
            'aria-label',
            'Αποδοσμένη σελίδα PDF'
        );

        const bitmap=await createImageBitmap(
            new Blob(
                [bytes],
                {type:'image/png'}
            )
        );

        try{

            if(!dialog.open)return;

            if(
                bitmap.width!==d.width
                ||bitmap.height!==d.height
            ){

                throw Error(
                    'Ασυμφωνία διαστάσεων εικόνας.'
                );
            }

            img.width=bitmap.width;

            img.height=bitmap.height;

            const ctx=img.getContext(
                '2d',{alpha:false}
            );

            if(!ctx){

                throw Error(
                    'Canvas renderer unavailable'
                );
            }

            ctx.drawImage(bitmap,0,0);

            sheet.append(img);

        }finally{

            bitmap.close();
        }

        const right=E(
            'section',null,'a44-text'
        );

        const word=E('input');

        word.placeholder=
            'Επισήμανση ακριβούς λέξης';

        word.className='a44-word';

        const result=E('p');

        function highlight(){

            for(const e of sheet.querySelectorAll(
                '.a44-highlight'
            ))
                e.remove();

            const q=word.value.trim()
                .normalize('NFC')
                .toLowerCase();

            if(!q){

                result.textContent='';
                return;
            }

            let count=0;

            for(const w of d.geometry.words){

                if(
                    w[4].normalize('NFC')
                    .toLowerCase()!==q
                )continue;

                const r=w[8];

                if(
                    !Array.isArray(r)
                    ||r.length!==4
                    ||!r.every(Number.isFinite)
                )continue;

                const x=Math.max(0,r[0]);
                const y=Math.max(0,r[1]);

                const x1=Math.min(1,r[2]);
                const y1=Math.min(1,r[3]);

                if(x1<=x||y1<=y)
                    continue;

                const box=E(
                    'span',null,'a44-highlight'
                );

                box.style.left=(x*100)+'%';
                box.style.top=(y*100)+'%';

                box.style.width=((x1-x)*100)+'%';
                box.style.height=((y1-y)*100)+'%';

                box.title=
                    w[4]+' · '+w.slice(0,4).join(', ');

                sheet.append(box);

                count++;
            }

            result.textContent=
                count+' γεωμετρικές αντιστοιχίσεις';

            dialog.dataset.highlights=String(count);
        }

        word.oninput=highlight;

        left.append(tools,sheet);

        right.append(

            E('h3','Εξαγόμενο κείμενο'),

            E('p',
                d.geometry.words.length+
                ' καταχωρίσεις λέξεων'),

            word,result,

            E('pre',
                d.body.trim()
                ?d.body
                :'Δεν υπάρχει εξαγόμενο επίπεδο κειμένου.'),

            E('small',
                'SHA-256 PDF: '+d.sha256),

            E('small',
                'SHA-256 κειμένου: '+d.body_hash),

            E('small',
                'SHA-256 εικόνας: '+d.png_hash),

            E('p',
                'Οι συντεταγμένες προέρχονται από τον parser. '+
                'Η επισήμανση δεν αποτελεί πιστοποίηση '+
                'ιστορικού ισχυρισμού.',
                'a42-warning')
        );

        body.append(left,right);

        dialog.dataset.sha256=d.sha256;

        dialog.dataset.page=String(d.page);

        dialog.dataset.imageVerified='true';

        dialog.dataset.ready='true';

        status.textContent=
            'Η εικόνα αποκωδικοποιήθηκε και ελέγχθηκε.';

    }catch(e){

        if(dialog.open){

            dialog.dataset.error=String(
                e.message||e
            );

            status.textContent=
                'Αδυναμία απόδοσης: '+

                dialog.dataset.error;

            console.error(
                'Atlas evidence renderer:',
                e
            );
        }
    }
 }

 function mount(host){

    const box=E(
        'details',null,'a44-index'
    );

    box.append(
        E('summary',
            'Αναζήτηση μέσα στα πρωτογενή αρχεία')
    );

    const stats=E(
        'div',null,'a44-stats'
    );

    const q=E('input');

    q.className='a44-query';

    q.placeholder='Λέξη ή ακριβής φράση';

    q.maxLength=120;

    const output=E(
        'div',null,'a44-results'
    );

    let offset=0,ticket=0,loaded=false;

    async function search(){

        const t=++ticket;

        box.dataset.searchReady='false';

        output.replaceChildren(
            E('p','Αναζήτηση…')
        );

        try{

            const d=await req({

                mode:'evidence_text_search',

                q:q.value.trim(),

                offset
            });

            if(t!==ticket||!box.isConnected)
                return;

            output.replaceChildren(
                E('h4',
                    d.total+' σελίδες αποτελεσμάτων')
            );

            for(const r of d.rows){

                const card=E(
                    'article',null,'a44-result'
                );

                card.append(

                    E('strong',
                        'Φυσική σελίδα '+r.page),

                    E('p',r.snippet),

                    E('small',
                        'PDF: '+r.sha256),

                    B('Προβολή σελίδας',
                        ()=>open(
                            r.sha256,r.page
                        ),
                        'a44-result-open')
                );

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return search();
            });

            const next=B('→',()=>{

                offset+=25;

                return search();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.total;

            output.append(prev,next);

            box.dataset.searchTotal=String(d.total);

            box.dataset.searchReady='true';

        }catch(e){

            if(t===ticket)
                output.replaceChildren(
                    E('p',e.message)
                );
        }
    }

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        q,

        B(
            'Αναζήτηση',
            ()=>{
                offset=0;
                return search();
            },
            'a44-search'
        )
    );

    q.onkeydown=e=>{

        if(e.key==='Enter'){

            offset=0;

            search();
        }
    };

    box.append(
        stats,controls,output
    );

    host.append(box);

    async function load(){

        try{

            const d=await req({
                mode:'evidence_text_stats'
            });

            if(!box.isConnected)return;

            stats.replaceChildren(

                E('p',

                    d.documents.length+
                    ' PDF · '+d.page_count+
                    ' σελίδες · '+d.words+
                    ' εξαγόμενες λέξεις'),

                E('p',

                    d.text_pages+
                    ' σελίδες με κείμενο · '+
                    d.no_text_pages+
                    ' χωρίς εξαγόμενο κείμενο'),

                E('p',

                    'Η αναζήτηση καλύπτει μόνο '+
                    'τα ήδη αναλυμένα αρχεία.',

                    'a40-muted')
            );

            const batch=d.metadata.batch_44b;

            if(batch){

                const coverage=E(
                    'div',null,'a44b-coverage'
                );

                coverage.dataset.linkedClaims=String(
                    batch.linked_claims
                );

                coverage.append(

                    E('strong',
                        'Επέκταση πρωτογενούς αρχείου'),

                    E('p',
                        batch.linked_claims+
                        ' ισχυρισμοί με τοπικά έγγραφα · +'+
                        batch.new_linked_claims+
                        ' νέες συνδέσεις'),

                    E('p',
                        batch.promoted+
                        ' νέα έγγραφα από '+
                        batch.attempts+
                        ' προσπάθειες ανάκτησης'),

                    E('p',
                        'Κάλυψη δεν σημαίνει πιστοποίηση '+
                        'ιστορικής αλήθειας.',
                        'a40-muted')
                );

                stats.append(coverage);
            }

            for(const r of d.documents){

                const b=B(

                    'Άνοιγμα PDF '+

                    r.sha256.slice(0,12)+

                    ' ('+r.pages+' σελίδες)',

                    ()=>open(r.sha256,1),

                    'a44-first'
                );

                b.dataset.sha256=r.sha256;

                const row=E(
                    'div',null,'a44b-document'
                );

                row.append(b);

                const versions=(
                    d.metadata.source_versions||[]
                ).filter(
                    v=>v.sha256===r.sha256
                );

                for(const v of versions){

                    if(
                        typeof v.url==='string'
                        &&/^https?:\/\//i.test(v.url)
                    ){

                        row.append(
                            urlLink(v.url)
                        );
                    }
                }

                stats.append(row);
            }

            loaded=true;

            box.dataset.ready='true';

        }catch(e){

            stats.replaceChildren(
                E('p',e.message)
            );
        }
    }

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)
            load();
    });
 }

 return {mount,open};

})();



/* ATLAS 4.5A DISCOVERY */

const AG45=(()=>{

 const E=(tag,text=null,cls='')=>{
    const e=document.createElement(tag);
    if(text!==null)e.textContent=String(text);
    if(cls)e.className=cls;
    return e;
 };

 function B(text,fn,cls=''){
    const b=E('button',text,cls);
    b.type='button';
    b.onclick=()=>Promise.resolve().then(fn).catch(err);
    return b;
 }

 function select(items){
    const s=E('select');
    for(const [v,t] of items)
        s.append(new Option(t,v));
    return s;
 }

 function link(n){
    return B(
        n.label+' · '+n.kind,
        ()=>AG30.open(n.id)
    );
 }

 function mount(host,n){

    const box=E('details',null,'a45');

    box.dataset.entityId=n.id;

    const a=E('input'),b=E('input');

    a.placeholder='Περίοδος Α (π.χ. 1964)';
    b.placeholder='Περίοδος Β (προαιρετική)';

    a.className='a45-a';
    b.className='a45-b';

    const layer=select([
        ['','Όλα τα επίπεδα'],
        ['family','Οικογένεια'],
        ['ownership','Ιδιοκτησία'],
        ['roles','Θητείες'],
        ['finance','Οικονομικές σχέσεις'],
        ['institutions','Θεσμοί'],
        ['other','Λοιπά']
    ]);

    const review=select([
        ['','Μη απορριφθέντες / μη αμφισβητούμενοι'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const minimum=select([
        ['1','≥1 ενδιάμεσος'],
        ['2','≥2 ενδιάμεσοι'],
        ['3','≥3 ενδιάμεσοι']
    ]);

    const output=E('div',null,'a45-output');

    let ticket=0,loaded=false,offset=0;

    function evidence(r){

        const card=E('div',null,'a45-evidence');

        card.dataset.claimId=r.id;

        card.append(
            E('strong',
                r.subject_label+' → '+r.object_label),

            E('p',
                r.predicate+' · '+r.layer+' · '+r.decision),

            E('small',
                r.locator||'Χωρίς εντοπιστή')
        );

        if(r.pk!=null)
            card.append(
                B('Αρχική εγγραφή',()=>detail(r.pk))
            );

        if(/^https?:\/\//i.test(r.url||''))
            card.append(urlLink(r.url));

        for(const p of r.pages){

            card.append(
                B(
                    'Υποψήφια σελίδα '+p.page,

                    ()=>AG44.open(p.sha256,p.page),

                    'a45-page'
                )
            );
        }

        return card;
    }

    function render(s,title){

        const block=E('section',null,'a45-period');

        block.append(

            E('h4',title),

            E('p',
                `${s.direct_total} άμεσοι γείτονες · `+
                `${s.candidate_total} υποψήφιοι δύο βημάτων · `+
                `${s.multiplex_total} πολυεπίπεδες συνδέσεις`),

            E('p',
                `${s.bridge_examined}/${s.bridge_total} `+
                'ενδιάμεσοι εξετάστηκαν. '+
                (
                    s.truncated
                    ?'Η εξερεύνηση είναι περιορισμένη.'
                    :'Δεν ενεργοποιήθηκε το όριο ενδιάμεσων.'
                ),

                'a40-muted'),

            E('p',
                s.coverage.with_indexed_page+
                '/'+s.coverage.claims+
                ' άμεσοι ισχυρισμοί με αναλυμένη σελίδα.')
        );

        for(const x of s.candidates){

            const card=E(
                'details',null,'a45-candidate'
            );

            card.append(

                E('summary',
                    x.target.label+' · '+x.shared+' ενδιάμεσοι'),

                link(x.target),

                E('p',
                    'Καταχωρισμένες διαδρομές, όχι άμεση '+
                    'σχέση ή απόδειξη επιρροής.')
            );

            for(const p of x.paths){

                const path=E(
                    'details',null,'a45-path'
                );

                path.append(

                    E('summary',
                        p.middle.label+' · '+
                        p.left_count+' / '+p.right_count+
                        ' ισχυρισμοί'),

                    link(p.middle),

                    E('h4','Πρώτο σκέλος')
                );

                for(const r of p.left)
                    path.append(evidence(r));

                path.append(E('h4','Δεύτερο σκέλος'));

                for(const r of p.right)
                    path.append(evidence(r));

                card.append(path);
            }

            if(x.shared>x.paths.length)

                card.append(E(
                    'p',
                    'Εμφανίζονται οι πρώτες '+
                    x.paths.length+' διαδρομές.'
                ));

            block.append(card);
        }

        const m=E('details');

        m.append(E(
            'summary',
            'Πολυεπίπεδες άμεσες συνδέσεις ('+
            s.multiplex_total+')'
        ));

        for(const x of s.multiplex){

            const card=E('details');

            card.append(
                E('summary',
                    x.peer.label+' · '+x.layers.join(', ')),

                link(x.peer)
            );

            for(const r of x.evidence)
                card.append(evidence(r));

            m.append(card);
        }

        block.append(m);

        return block;
    }

    async function run(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(E('p','Ανάλυση…'));

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'discovery',
                    id:n.id,
                    a:a.value.trim(),
                    b:b.value.trim(),
                    layer:layer.value,
                    review:review.value,
                    minimum:minimum.value,
                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',
                    'Οι διαδρομές χρησιμοποιούν καταχωρισμένους '+
                    'ισχυρισμούς, όχι αποδεδειγμένη ταυτότητα, '+
                    'χρονική συνύπαρξη ή αιτιότητα.',

                    'a42-warning'),

                render(
                    d.a,
                    d.definition.a||'Όλο το διαθέσιμο χρονικό εύρος'
                )
            );

            if(d.b){

                output.append(

                    render(d.b,d.definition.b),

                    E('p',
                        'Σύγκριση άμεσων γειτόνων: '+
                        JSON.stringify(d.comparison.direct)),

                    E('p',
                        'Σύγκριση υποψηφίων στο εξετασμένο εύρος: '+
                        JSON.stringify(d.comparison.candidates))
                );
            }

            output.append(E(
                'small',
                'SHA-256 ανάλυσης: '+d.fingerprint
            ));

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=Math.max(
                d.a.candidate_total,
                d.b?.candidate_total||0
            );

            output.append(prev,next);

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.total=String(d.a.candidate_total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(t===ticket)
                output.replaceChildren(E('p',e.message));
        }
    }

    function invalidate(){

        ++ticket;
        loaded=false;
        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(E(
            'p',
            'Οι παράμετροι άλλαξαν. Εκτέλεσε νέα ανάλυση.'
        ));
    }

    for(const field of [a,b,layer,review,minimum])
        field.addEventListener('input',invalidate);

    const controls=E('div',null,'aq33-controls');

    controls.append(

        a,b,layer,review,minimum,

        B(
            'Ανακάλυψη υποψηφίων',

            ()=>{
                offset=0;
                return run();
            },

            'a45-run a40-primary'
        )
    );

    box.append(

        E('summary','Ανακάλυψη ιστορικών προτύπων'),

        E('p',
            'Ενδιάμεσοι, πολλαπλά επίπεδα και μεταβολές ανά περίοδο. '+
            'Δεν αποθηκεύονται ως νέα γεγονότα.',

            'a40-muted'),

        controls,output
    );

    host.append(box);

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)run();
    });
 }

 return {mount};

})();



/* ATLAS 4.5B TEMPORAL DISCOVERY */

const AG45B=(()=>{

 const labels={

    common_date_in_model:
        'Κοινή ημερομηνία στο μοντέλο',

    possible_common_date:
        'Πιθανή κοινή ημερομηνία',

    unknown_time_or_range:
        'Ανεπαρκή χρονικά στοιχεία',

    disjoint_in_model:
        'Χωρίς κοινή ημερομηνία στο εξεταζόμενο εύρος',

    not_examined:
        'Δεν εξετάστηκε'
 };

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function select(items){

    const s=E('select');

    for(const [v,t] of items)
        s.append(new Option(t,v));

    return s;
 }

 function evidence(r){

    const box=E(
        'div',null,'a45-evidence'
    );

    box.dataset.claimId=r.id;

    box.append(

        E('strong',
            r.subject_label+' → '+r.object_label),

        E('p',
            r.predicate+' · '+r.decision),

        E('p',
            'Χρονικός τύπος: '+r.period.kind),

        E('p',
            'Κατάσταση: '+
            (r.reported_status||'Μη προσδιορισμένη')),

        E('small',
            r.locator||'Χωρίς εντοπιστή')
    );

    if(r.pk!=null)
        box.append(
            B('Αρχική εγγραφή',()=>detail(r.pk))
        );

    if(/^https?:\/\//i.test(r.url||''))
        box.append(urlLink(r.url));

    for(const p of r.pages||[]){

        box.append(
            B(
                'Πρωτογενής σελίδα '+p.page,

                ()=>AG44.open(
                    p.sha256,p.page
                )
            )
        );
    }

    return box;
 }

 function mount(host,n){

    const box=E('details',null,'a45b');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45b-when';

    when.placeholder=
        'Προαιρετικό έτος, μήνας ή ημερομηνία';

    const status=select([
        ['','Όλες οι διαδρομές'],
        ...Object.entries(labels)
    ]);

    status.className='a45b-status';

    const layer=select([
        ['','Όλα τα επίπεδα'],
        ['family','Οικογένεια'],
        ['ownership','Ιδιοκτησία'],
        ['roles','Θητείες'],
        ['finance','Οικονομικές σχέσεις'],
        ['institutions','Θεσμοί'],
        ['other','Λοιπά']
    ]);

    const review=select([
        ['','Μη απορριφθέντες / μη αμφισβητούμενοι'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const output=E(
        'div',null,'a45b-output'
    );

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Χρονική ανάλυση…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'temporal_discovery',
                    id:n.id,
                    when:when.value.trim(),
                    status:status.value,
                    layer:layer.value,
                    review:review.value,
                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',

                    'Η χρονική συμβατότητα δεν πιστοποιεί '+
                    'ότι οι δύο ιστορικές σχέσεις υπήρχαν '+
                    'πράγματι ταυτόχρονα.',

                    'a42-warning'),

                E('h4',
                    d.path_total+
                    ' καταχωρισμένες διαδρομές δύο βημάτων'),

                E('p',
                    d.examined+
                    ' εξετασμένα ζεύγη ισχυρισμών'),

                E('p',
                    d.limited_paths+
                    ' διαδρομές με μη πλήρη εξέταση')
            );

            if(d.structural_truncated){

                output.append(E(
                    'p',
                    'Ενεργοποιήθηκε και το όριο δομικής εξερεύνησης.',
                    'a42-warning'
                ));
            }

            const summary=E(
                'div',null,'a45b-summary'
            );

            for(const [key,text] of Object.entries(labels)){

                const item=E(
                    'article',null,'a45b-metric'
                );

                item.append(

                    E('strong',d.summary[key]||0),

                    E('small',text)
                );

                summary.append(item);
            }

            output.append(summary);

            output.append(E(

                'p',

                'Η κατάταξη κάθε διαδρομής δείχνει την καλύτερη '+
                'χρονική συμβατότητα που βρέθηκε, όχι την '+
                'κατάσταση όλων των ζευγών ισχυρισμών.',

                'a40-muted'
            ));

            for(const r of d.rows){

                const card=E(
                    'details',null,'a45b-path'
                );

                card.dataset.status=r.status;

                card.dataset.target=r.target.id;

                card.dataset.middle=r.middle.id;

                card.append(

                    E('summary',
                        r.target.label+' μέσω '+r.middle.label),

                    E('strong',
                        labels[r.status]||r.status),

                    E('p',
                        r.examined+'/'+r.total_pairs+
                        ' ζεύγη εξετάστηκαν'),

                    B(
                        r.middle.label,
                        ()=>AG30.open(r.middle.id)
                    ),

                    B(
                        r.target.label,
                        ()=>AG30.open(r.target.id)
                    )
                );

                if(!r.complete){

                    card.append(E(
                        'p',
                        'Η εξέταση είναι ελλιπής. Δεν τεκμηριώνεται απουσία.',
                        'a42-warning'
                    ));
                }

                for(const [key,count] of Object.entries(
                    r.pair_counts
                )){

                    card.append(E(
                        'small',
                        (labels[key]||key)+': '+count
                    ));
                }

                for(const hit of r.examples){

                    const section=E('details');

                    section.append(
                        E('summary',
                            labels[hit.status]||hit.status)
                    );

                    if(hit.possible_start){

                        section.append(E(
                            'p',

                            'Πιθανό χρονικό εύρος: '+

                            hit.possible_start+' — '+

                            hit.possible_end
                        ));
                    }

                    if(hit.core_start){

                        section.append(E(
                            'p',

                            'Κοινό χρονικό εύρος στο μοντέλο: '+

                            hit.core_start+' — '+

                            hit.core_end
                        ));
                    }

                    section.append(

                        E('h4','Πρώτος ισχυρισμός'),

                        evidence(hit.left),

                        E('h4','Δεύτερος ισχυρισμός'),

                        evidence(hit.right)
                    );

                    card.append(section);
                }

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.total;

            output.append(

                prev,

                E('span',
                    ' '+d.total+' αποτελέσματα '),

                next,

                E('p',
                    'SHA-256 ανάλυσης: '+d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.total=String(d.total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(t===ticket){

                output.replaceChildren(
                    E('p',e.message)
                );
            }
        }
    }

    function invalidate(){

        ticket++;

        loaded=false;

        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(E(
            'p',
            'Εκτέλεσε νέα χρονική ανάλυση.'
        ));
    }

    for(const field of [
        when,status,layer,review
    ]){

        field.addEventListener(
            'input',invalidate
        );
    }

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        when,status,layer,review,

        B(
            'Έλεγχος χρονικής συμβατότητας',

            ()=>{
                offset=0;
                return run();
            },

            'a45b-run a40-primary'
        )
    );

    box.append(

        E('summary',
            'Χρονική ανακάλυψη ιστορικών διαδρομών'),

        E('p',

            'Εξετάζει τα χρονικά όρια των καταχωρισμένων '+
            'ισχυρισμών χωρίς να υποθέτει διάρκεια '+
            'όπου αυτή δεν έχει καταγραφεί.',

            'a40-muted'),

        controls,

        output
    );

    host.append(box);

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)run();
    });
 }

 return {mount};

})();



/* ATLAS 4.5C ECONOMIC DISCOVERY */

const AG45C=(()=>{

 const E=(tag,text=null,cls='')=>{

    const el=document.createElement(tag);

    if(text!==null)
        el.textContent=String(text);

    if(cls)el.className=cls;

    return el;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function link(n){

    return B(
        n.label,
        ()=>AG30.open(n.id)
    );
 }

 function evidence(r){

    const box=E(
        'div',null,'a45-evidence'
    );

    box.dataset.claimId=r.id;

    box.append(

        E('strong',

            r.subject_label+' → '+

            r.object_label),

        E('p',

            r.predicate+' · '+r.decision),

        E('p',

            String(r.date??'Άγνωστη ημερομηνία')+

            (r.end?' — '+r.end:'')),

        E('small',

            r.locator||'Χωρίς εντοπιστή')
    );

    if(r.bps!=null){

        box.append(
            E('p',
                'Αναφερόμενο ποσοστό: '+r.bps/100+'%')
        );
    }

    if(r.amount!=null){

        box.append(
            E('p',

                'Αρχικό ποσό: '+

                String(r.amount)+' '+

                String(r.unit??'Άγνωστη μονάδα'))
        );
    }

    if(r.value!=null){

        box.append(
            E('p',

                'Αρχική τιμή: '+

                String(r.value)+' '+

                String(r.unit??'Άγνωστη μονάδα'))
        );
    }

    if(r.status){

        box.append(
            E('small',
                'Κατάσταση πηγής: '+r.status)
        );
    }

    if(r.pk!=null){

        box.append(
            B('Αρχική εγγραφή',()=>detail(r.pk))
        );
    }

    if(/^https?:\/\//i.test(r.url||'')){

        box.append(urlLink(r.url));
    }

    for(const p of r.pages||[]){

        box.append(
            B(

                'Υποψήφια σελίδα '+p.page,

                ()=>AG44.open(
                    p.sha256,p.page
                )
            )
        );
    }

    return box;
 }

 function claims(host,row){

    for(const r of row.claims||[]){

        host.append(evidence(r));
    }

    if(row.claim_total>row.claims.length){

        host.append(E(
            'small',

            'Εμφανίζονται '+row.claims.length+

            ' από '+row.claim_total+' ισχυρισμούς.'
        ));
    }
 }

 function section(title,count){

    const box=E('details',null,'a45c-section');

    box.append(
        E('summary',title+' ('+count+')')
    );

    if(!count){

        box.append(E(
            'p',

            'Δεν βρέθηκαν εγγραφές στο επιλεγμένο εύρος. '+

            'Αυτό δεν αποδεικνύει ιστορική απουσία.',

            'a40-muted'
        ));
    }

    return box;
 }

 function mount(host,n){

    const box=E('details',null,'a45c');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45c-when';

    when.placeholder=
        'Προαιρετικό έτος, μήνας ή ημερομηνία';

    const review=E('select');

    review.append(

        new Option(
            'Μη απορριφθέντες / μη αμφισβητούμενοι',''),

        new Option('Μόνο αποδεκτοί','accepted')
    );

    review.className='a45c-review';

    const output=E('div',null,'a45c-output');

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Οικονομική ανάλυση…')
        );

        try{

            const d=await api(

                'knowledge?'+new URLSearchParams({

                    mode:'economic_discovery',

                    id:n.id,

                    when:when.value.trim(),

                    review:review.value,

                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',

                    'Αναφερόμενα οικονομικά πρότυπα, όχι '+

                    'πιστοποιημένος εταιρικός έλεγχος. '+

                    'Δεν αθροίζονται διαφορετικές μονάδες '+

                    'ή χρηματοδοτικά στάδια.',

                    'a42-warning')
            );

            const metrics=E(
                'div',null,'a45c-metrics'
            );

            const values=[

                ['Μετοχικά στιγμιότυπα',d.totals.snapshots],

                ['Επαναλαμβανόμενοι μέτοχοι',
                    d.totals.recurring],

                ['Ζεύγη αναφορών κοινού μετόχου',
                    d.totals.common_claim_pairs],

                ['Οικονομικοί ισχυρισμοί',
                    d.totals.financing_claims]
            ];

            for(const [label,value] of values){

                const card=E('article');

                card.append(

                    E('strong',value),

                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(metrics);

            const s=section(
                'Μετοχική σύνθεση ανά πηγή',
                d.totals.snapshots
            );

            for(const r of d.snapshots){

                const card=E(
                    'details',null,'a45c-snapshot'
                );

                card.append(

                    E('summary',

                        r.day+' · '+r.owners+

                        ' καταχωρισμένοι μέτοχοι'),

                    E('p',

                        r.subtotal_bps===null

                        ?'Μη υπολογίσιμο άθροισμα.'

                        :'Αναφερόμενο υποσύνολο: '+

                          r.subtotal_bps/100+'%'),

                    E('p',

                        'Μερικό άθροισμα τετραγώνων ποσοστών: '+

                        (r.reported_square_sum??'Άγνωστο')),

                    E('p',

                        'Η πληρότητα του παρονομαστή '+

                        'δεν έχει πιστοποιηθεί.'),

                    E('small',r.locator),

                    E('pre',r.basis),

                    E('pre',r.scope)
                );

                if(r.conflicts.length){

                    card.append(E(

                        'p',

                        r.conflicts.length+

                        ' αντικρουόμενες εγγραφές μετόχων.',

                        'a42-warning'
                    ));
                }

                claims(card,r);

                s.append(card);
            }

            output.append(s);

            const recurrent=section(

                'Επαναλαμβανόμενες μετοχικές αναφορές',

                d.totals.recurring
            );

            for(const r of d.recurring){

                const card=E(
                    'details',null,'a45c-recurring'
                );

                card.append(

                    E('summary',

                        r.owner.label+' · '+

                        r.days.length+' ημερομηνίες'),

                    link(r.owner),

                    E('p',r.days.join(' · ')),

                    E('small',

                        'Δεν υποτίθεται αδιάλειπτη κατοχή '+

                        'μεταξύ των καταγραφών.')
                );

                claims(card,r);

                recurrent.append(card);
            }

            output.append(recurrent);

            const common=section(

                'Κοινός μέτοχος σε ίδια ημερομηνία',

                d.totals.common_claim_pairs
            );

            for(const r of d.common){

                const card=E('details');

                card.append(

                    E('summary',

                        r.asset.label+' μέσω '+

                        r.owner.label),

                    E('p',r.day),

                    link(r.owner),

                    link(r.asset),

                    E('small',

                        'Δύο αναφορές συμμετοχής. '+

                        'Δεν αποδεικνύουν κοινό έλεγχο.'),

                    evidence(r.left),

                    evidence(r.right)
                );

                common.append(card);
            }

            output.append(common);

            const portfolio=section(

                'Αναφερόμενες συμμετοχές της οντότητας',

                d.totals.holdings
            );

            for(const r of d.holdings){

                portfolio.append(evidence(r));
            }

            output.append(portfolio);

            const f=section(

                'Οικονομικές σχέσεις ανά αντισυμβαλλόμενο',

                d.totals.financing_groups
            );

            for(const r of d.finance){

                const card=E(
                    'details',null,'a45c-finance'
                );

                card.append(

                    E('summary',

                        r.peer.label+' · '+

                        r.claim_count+' ισχυρισμοί'),

                    link(r.peer),

                    E('p',

                        r.predicate+' · '+r.stage),

                    E('small',

                        'Κατεύθυνση καταχώρισης: '+

                        r.direction+
                        '. Όχι συμπέρασμα για ροή χρήματος.')
                );

                claims(card,r);

                f.append(card);
            }

            output.append(f);

            const prev=B('←',()=>{

                offset=Math.max(0,offset-20);

                return run();
            });

            const next=B('→',()=>{

                offset+=20;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+20>=Math.max(

                d.totals.snapshots,

                d.totals.recurring,

                d.totals.common_claim_pairs,

                d.totals.holdings,

                d.totals.financing_groups
            );

            output.append(

                prev,

                next,

                E('p',

                    'SHA-256 ανάλυσης: '+

                    d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.snapshots=String(
                d.totals.snapshots
            );

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(t===ticket){

                output.replaceChildren(
                    E('p',e.message)
                );
            }
        }
    }

    function invalidate(){

        ticket++;

        loaded=false;

        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(
            E('p','Εκτέλεσε νέα οικονομική ανάλυση.')
        );
    }

    when.addEventListener('input',invalidate);

    review.addEventListener('change',invalidate);

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        when,

        review,

        B(

            'Ανακάλυψη οικονομικών προτύπων',

            ()=>{

                offset=0;

                return run();
            },

            'a45c-run a40-primary'
        )
    );

    box.append(

        E('summary','Οικονομική ανακάλυψη'),

        controls,

        output
    );

    host.append(box);

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)run();
    });
 }

 return {mount};

})();



/* ATLAS 4.5D STATISTICAL DISCOVERY */

const AG45D=(()=>{

 const E=(tag,text=null,cls='')=>{
    const e=document.createElement(tag);
    if(text!==null)e.textContent=String(text);
    if(cls)e.className=cls;
    return e;
 };

 function B(text,fn,cls=''){
    const b=E('button',text,cls);
    b.type='button';
    b.onclick=()=>Promise.resolve().then(fn).catch(err);
    return b;
 }

 function select(items){
    const s=E('select');
    for(const [v,t] of items)
        s.append(new Option(t,v));
    return s;
 }

 function link(n){
    return B(
        n.label,
        ()=>AG30.open(n.id)
    );
 }

 function evidence(r){

    const box=E('article',null,'a45-evidence');

    box.dataset.claimId=r.id;

    box.append(
        E('strong',
            r.subject_label+' → '+r.object_label),
        E('p',
            r.predicate+' · '+r.decision),
        E('small',
            r.locator||'Χωρίς εντοπιστή')
    );

    if(r.pk!=null)
        box.append(
            B('Αρχική εγγραφή',()=>detail(r.pk))
        );

    if(/^https?:\/\//i.test(r.url||''))
        box.append(urlLink(r.url));

    for(const p of r.pages||[]){

        box.append(
            B(
                'Υποψήφια σελίδα '+p.page,
                ()=>AG44.open(p.sha256,p.page)
            )
        );
    }

    return box;
 }

 function section(title){

    const d=E('details',null,'a45d-section');

    d.append(E('summary',title));

    return d;
 }

 function mount(host,n){

    const box=E('details',null,'a45d');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45d-when';

    when.placeholder='Έτος, μήνας ή ημερομηνία';

    const radius=select([
        ['2','Δίκτυο δύο βημάτων'],
        ['1','Άμεσο περιβάλλον']
    ]);

    radius.className='a45d-radius';

    const layer=select([
        ['','Όλα τα επίπεδα'],
        ['family','Οικογένεια'],
        ['ownership','Ιδιοκτησία'],
        ['roles','Θητείες'],
        ['finance','Οικονομικές σχέσεις'],
        ['institutions','Θεσμοί'],
        ['other','Λοιπά']
    ]);

    const review=select([
        ['','Μη απορριφθέντες / μη αμφισβητούμενοι'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const output=E('div',null,'a45d-output');

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const token=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Στατιστική ανάλυση…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'statistical_discovery',
                    id:n.id,
                    when:when.value.trim(),
                    radius:radius.value,
                    layer:layer.value,
                    review:review.value,
                    offset
                })
            );

            if(token!==ticket||!box.isConnected)
                return;

            const m=d.metrics;

            output.replaceChildren(
                E('p',
                    'Μαθηματικά πρότυπα των διαθέσιμων '+
                    'καταχωρίσεων, όχι αποδείξεις συντονισμού, '+
                    'επιρροής ή ιστορικών κοινοτήτων.',
                    'a42-warning')
            );

            const metrics=E('div',null,'a45c-metrics');

            for(const [label,value] of [
                ['Οντότητες',m.nodes],
                ['Συνδέσεις',m.edges],
                ['Τρίγωνα της οντότητας',m.seed_triangles],
                ['Υποψήφιες κοινότητες',m.communities]
            ]){

                const card=E('article');

                card.append(
                    E('strong',value),
                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(
                metrics,

                E('p',
                    m.claims+' ισχυρισμοί · '+
                    m.indexed_page_claims+
                    ' με αναλυμένη σελίδα'),

                E('p',
                    m.boundary_edges+
                    ' συνδέσεις προς το εξωτερικό του δείγματος · '+
                    m.omitted_candidates+
                    ' υποψήφιοι εκτός ορίου')
            );

            const baseline=section(
                'Σύγκριση με συνθετικά δίκτυα'
            );

            const model=d.null_model;

            baseline.append(
                E('p',
                    'Παρατηρούμενα τρίγωνα: '+model.observed),

                E('p',
                    'Συνθετικά δείγματα: '+model.samples.length),

                E('p',
                    'Διατηρείται ο βαθμός κάθε κόμβου. '+
                    'Δεν διατηρούνται υποχρεωτικά οι '+
                    'συνιστώσες ή η ιστορική δομή.',

                    'a40-muted')
            );

            if(model.samples.length){

                const max=Math.max(
                    1,model.observed,...model.samples
                );

                const bars=E('div',null,'a45d-bars');

                for(const v of model.samples){

                    const bar=E('span');

                    bar.style.height=
                        Math.max(2,100*v/max)+'%';

                    bar.title='Συνθετικό δείγμα: '+v;

                    bars.append(bar);
                }

                baseline.append(
                    bars,

                    E('p',
                        'Ελάχιστο / μέγιστο: '+
                        Math.min(...model.samples)+' / '+
                        Math.max(...model.samples)),

                    E('p',
                        'Μέσος αριθμός: '+model.mean),

                    E('p',
                        model.at_least_observed+
                        ' από '+model.samples.length+
                        ' δείγματα είχαν τουλάχιστον '+
                        'τον παρατηρούμενο αριθμό τριγώνων.'),

                    E('p',
                        'Επιτυχείς ανταλλαγές ακμών: '+
                        model.accepted_swaps.reduce(
                            (a,b)=>a+b,0
                        ))
                );
            }

            baseline.append(
                E('p',
                    'Δεν αποτελεί έλεγχο στατιστικής σημαντικότητας. '+
                    'Η επαρκής ανάμειξη των συνθετικών δικτύων '+
                    'δεν έχει πιστοποιηθεί.',
                    'a42-warning')
            );

            output.append(baseline);

            const communities=section(
                'Υποψήφιες κοινότητες και σταθερότητα'
            );

            communities.append(
                E('p',
                    'Ομάδες με δύο σειρές ενημέρωσης: '+
                    d.partition.groups.length+' / '+
                    d.partition.alternative_groups.length),

                E('p',
                    'Συμφωνία κοινής ομαδοποίησης (Jaccard): '+
                    (d.partition.jaccard??'Μη ορισμένη')),

                E('p',
                    'Σύγκλιση: '+
                    d.partition.converged.map(
                        x=>x?'Ναι':'Όχι'
                    ).join(' / '))
            );

            for(const group of d.groups){

                const item=E('details',null,'a45d-community');

                item.append(
                    E('summary',
                        group.length+' οντότητες')
                );

                for(const entity of group)
                    item.append(link(entity));

                communities.append(item);
            }

            output.append(communities);

            const sensitivity=section(
                'Εξάρτηση από συγκεκριμένες πηγές'
            );

            sensitivity.append(
                E('p',
                    'Αφαιρούμε διαδοχικά τις τρεις πηγές '+
                    'με τους περισσότερους ισχυρισμούς '+
                    'στο εξεταζόμενο δίκτυο. Οι κόμβοι '+
                    'παραμένουν σταθεροί.',
                    'a40-muted')
            );

            for(const r of d.source_sensitivity){

                const card=E('article',null,'a45d-source');

                if(/^https?:\/\//i.test(r.url))
                    card.append(urlLink(r.url));

                card.append(
                    E('p',
                        r.removed_claims+
                        ' αφαιρούμενοι ισχυρισμοί · '+
                        r.removed_edges+
                        ' συνδέσεις χάνονται'),

                    E('p',
                        'Βαθμός οντότητας: '+
                        m.seed_degree+' → '+r.seed_degree),

                    E('p',
                        'Τρίγωνα: '+
                        m.seed_triangles+' → '+r.seed_triangles),

                    E('p',
                        'Συνιστώσες: '+
                        m.component_sizes.length+' → '+
                        r.component_sizes.length)
                );

                sensitivity.append(card);
            }

            output.append(sensitivity);

            const triangles=section(
                'Τριγωνικές δομές ('+d.triangle_total+')'
            );

            for(const r of d.triangles){

                const card=E('details',null,'a45d-triangle');

                card.append(
                    E('summary',
                        n.label+' — '+r.a.label+' — '+r.b.label),

                    link(r.a),
                    link(r.b)
                );

                for(const leg of r.legs){

                    const item=E('details');

                    item.append(
                        E('summary',
                            leg.a.label+' / '+leg.b.label+
                            ' · '+leg.claim_count+' ισχυρισμοί')
                    );

                    for(const claim of leg.evidence)
                        item.append(evidence(claim));

                    card.append(item);
                }

                triangles.append(card);
            }

            output.append(triangles);

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.triangle_total;

            output.append(
                prev,next,
                E('p',
                    'SHA-256 ανάλυσης: '+d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.nodes=String(m.nodes);

            box.dataset.triangles=String(
                m.seed_triangles
            );

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(token===ticket)
                output.replaceChildren(E('p',e.message));
        }
    }

    function invalidate(){

        ticket++;

        loaded=false;
        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(
            E('p','Εκτέλεσε νέα στατιστική ανάλυση.')
        );
    }

    for(const field of [
        when,radius,layer,review
    ]){

        field.addEventListener('input',invalidate);

        field.addEventListener('change',invalidate);
    }

    const controls=E('div',null,'aq33-controls');

    controls.append(
        when,radius,layer,review,

        B(
            'Στατιστική ανακάλυψη',
            ()=>{
                offset=0;
                return run();
            },
            'a45d-run a40-primary'
        )
    );

    box.append(
        E('summary',
            'Στατιστική δομή και κοινότητες'),

        controls,

        output
    );

    host.append(box);

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)run();
    });
 }

 return {mount};

})();



/* ATLAS 4.5E PRIMARY EVIDENCE DISCOVERY */

const AG45E=(()=>{

 const KEY='atlas.rawEvidencePins.v45e';

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function pins(){

    const rows=JSON.parse(
        localStorage.getItem(KEY)||'[]'
    );

    if(!Array.isArray(rows))
        throw Error('Invalid raw evidence notebook');

    return rows;
 }

 function refreshPins(){

    for(const box of document.querySelectorAll(
        '.a45e-pins'
    )){

        renderPins(box);
    }
 }

 function savePin(n,r,definition){

    const all=pins();

    const key=JSON.stringify([

        n.id,

        r.sha256,

        r.page,

        definition.q,

        definition.other
    ]);

    if(all.some(x=>x.key===key))
        return;

    if(all.length>=200)
        throw Error(
            'Το όριο είναι 200 αποθηκευμένα τεκμήρια.'
        );

    all.push({

        key,

        world:'historical',

        kind:'raw_page_reference',

        entity_context:n.id,

        entity_label:n.label,

        sha256:r.sha256,

        page:r.page,

        body_hash:r.body_hash,

        search_definition:definition,

        snippet:r.snippet,

        versions:r.versions,

        recorded_at:new Date().toISOString(),

        claim_created:false,

        spatial_certified:false,

        historical_verification:false
    });

    localStorage.setItem(
        KEY,JSON.stringify(all)
    );

    refreshPins();
 }

 function exportPins(){

    const blob=new Blob([

        JSON.stringify({

            schema:'atlas-raw-evidence-v45e',

            world:'historical',

            exported_at:new Date().toISOString(),

            references:pins()

        },null,2)

    ],{
        type:'application/json;charset=utf-8'
    });

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download='atlas-raw-evidence.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
 }

 function renderPins(box){

    const rows=pins();

    box.replaceChildren(

        E('h4',
            'Αποθηκευμένα πρωτογενή τεκμήρια ('+
            rows.length+')'),

        E('p',

            'Τοπικές αναφορές του browser. '+
            'Δεν δημιουργούν ιστορικούς ισχυρισμούς.',

            'a40-muted'),

        B('Εξαγωγή τεκμηρίων JSON',exportPins)
    );

    for(const r of rows.slice(-10).reverse()){

        const card=E('article',null,'a45e-pin-item');

        card.append(

            E('strong',
                r.entity_label+' · σελίδα '+r.page),

            E('p',r.snippet),

            B(
                'Άνοιγμα σελίδας',

                ()=>AG44.open(r.sha256,r.page)
            ),

            B(
                'Αφαίρεση αναφοράς',

                ()=>{

                    const next=pins().filter(
                        x=>x.key!==r.key
                    );

                    localStorage.setItem(
                        KEY,JSON.stringify(next)
                    );

                    refreshPins();
                }
            )
        );

        box.append(card);
    }

    box.dataset.count=String(rows.length);
 }

 function mount(host,n){

    const box=E('details',null,'a45e');

    box.dataset.entityId=n.id;

    const q=E('input');

    q.className='a45e-query';

    q.value=n.label.slice(0,120);

    q.maxLength=120;

    q.placeholder='Όνομα ή φράση';

    q.setAttribute('aria-label','Πρώτη φράση');

    const other=E('input');

    other.className='a45e-other';

    other.maxLength=120;

    other.placeholder='Δεύτερη φράση (προαιρετική)';

    other.setAttribute(
        'aria-label','Δεύτερη φράση'
    );

    const scope=E('select');

    scope.className='a45e-scope';

    scope.append(

        new Option('Όλες οι σελίδες','all'),

        new Option(
            'Με ήδη καταχωρισμένη παραπομπή',
            'linked'
        ),

        new Option(
            'Χωρίς καταχωρισμένη παραπομπή',
            'unlinked'
        )
    );

    const output=E('div',null,'a45e-output');

    const notebook=E('section',null,'a45e-pins');

    let offset=0,ticket=0,loaded=false;

    async function run(){

        const token=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Αναζήτηση στα πρωτογενή έγγραφα…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({

                    mode:'primary_evidence_discovery',

                    id:n.id,

                    q:q.value.trim(),

                    other:other.value.trim(),

                    scope:scope.value,

                    offset
                })
            );

            if(token!==ticket||!box.isConnected)
                return;

            output.replaceChildren(

                E('p',

                    'Η εμφάνιση μιας λέξης ή δύο φράσεων στην '+
                    'ίδια σελίδα δεν αποδεικνύει σχέση, '+
                    'ταυτότητα ή ιστορικό γεγονός.',

                    'a42-warning')
            );

            const metrics=E('div',null,'a45c-metrics');

            for(const [label,value] of [

                ['Σελίδες αποτελεσμάτων',d.summary.matches],

                ['Χωρίς καταχωρισμένη παραπομπή',
                    d.summary.unlinked],

                ['Με καταχωρισμένη παραπομπή',
                    d.summary.linked],

                ['Διαφορετικά PDF',
                    d.summary.distinct_pdf_hashes]
            ]){

                const card=E('article');

                card.append(

                    E('strong',value),

                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(

                metrics,

                E('p',

                    'Εξετάστηκαν '+d.summary.examined+

                    ' αποτελέσματα σε αρχείο '+

                    d.summary.indexed_pages+

                    ' σελίδων, από τις οποίες '+

                    d.summary.text_pages+

                    ' διαθέτουν εξαγόμενο κείμενο.')
            );

            if(d.truncated){

                output.append(E(
                    'p',
                    'Ενεργοποιήθηκε το όριο αποτελεσμάτων.',
                    'a42-warning'
                ));
            }

            for(const r of d.rows){

                const card=E(
                    'article',null,'a45e-result'
                );

                card.dataset.sha256=r.sha256;

                card.dataset.page=String(r.page);

                card.append(

                    E('h4','Φυσική σελίδα '+r.page),

                    E('p',

                        r.entity_claim_ids.length

                        ?'Υπάρχουν ήδη υποψήφιες παραπομπές '+
                         'ισχυρισμών της οντότητας σε αυτή τη σελίδα.'

                        :'Δεν υπάρχει καταχωρισμένη παραπομπή '+
                         'της επιλεγμένης οντότητας στην ίδια σελίδα.'),

                    E('blockquote',r.snippet),

                    E('small',

                        'Καταχωρισμένοι ισχυρισμοί στη σελίδα: '+

                        r.registered_claim_count),

                    E('small',

                        'SHA-256 έκδοσης: '+r.sha256)
                );

                for(const v of r.versions){

                    if(/^https?:\/\//i.test(v.url||''))
                        card.append(urlLink(v.url));
                }

                if(r.entity_claim_ids.length){

                    const ids=E('details');

                    ids.append(
                        E('summary',
                            'Υπάρχουσες παραπομπές ισχυρισμών')
                    );

                    for(const id of r.entity_claim_ids){

                        ids.append(E('small',id));
                    }

                    card.append(ids);
                }

                const open=B(

                    'Προβολή πραγματικής σελίδας',

                    ()=>AG44.open(
                        r.sha256,r.page
                    ),

                    'a45e-open'
                );

                const pin=B(

                    'Κράτησε το πρωτογενές τεκμήριο',

                    ()=>{

                        savePin(
                            n,r,d.definition
                        );

                        pin.textContent='Αποθηκεύτηκε';
                    },

                    'a45e-pin'
                );

                card.append(open,pin);

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return run();
            });

            const next=B('→',()=>{

                offset+=25;

                return run();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.total;

            output.append(

                prev,

                E('span',
                    ' '+d.total+' αποτελέσματα '),

                next,

                E('p',

                    'SHA-256 αναζήτησης: '+

                    d.fingerprint)
            );

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.total=String(d.total);

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            if(token===ticket){

                output.replaceChildren(
                    E('p',e.message)
                );
            }
        }
    }

    function invalidate(){

        ticket++;

        loaded=false;

        offset=0;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren(
            E('p','Εκτέλεσε νέα αναζήτηση.')
        );
    }

    for(const field of [q,other,scope]){

        field.addEventListener(
            'input',invalidate
        );

        field.addEventListener(
            'change',invalidate
        );
    }

    const controls=E(
        'div',null,'aq33-controls'
    );

    controls.append(

        q,other,scope,

        B(

            'Ανακάλυψη πρωτογενών τεκμηρίων',

            ()=>{
                offset=0;
                return run();
            },

            'a45e-run a40-primary'
        )
    );

    box.append(

        E('summary',
            'Ανακάλυψη μέσα στις πρωτογενείς πηγές'),

        E('p',

            'Αναζήτηση ακριβών φράσεων στο τοπικό '+
            'ευρετήριο PDF. Η δεύτερη φράση απαιτεί '+
            'εμφάνιση στην ίδια φυσική σελίδα.',

            'a40-muted'),

        controls,

        output,

        notebook
    );

    host.append(box);

    renderPins(notebook);

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)run();
    });
 }

 return {mount};

})();



/* ATLAS 4.5F INTEGRATED DISCOVERY */

const AG45F=(()=>{

 const E=(tag,text=null,cls='')=>{
    const el=document.createElement(tag);
    if(text!==null)el.textContent=String(text);
    if(cls)el.className=cls;
    return el;
 };

 function B(text,fn,cls=''){
    const b=E('button',text,cls);
    b.type='button';
    b.onclick=()=>Promise.resolve().then(fn).catch(err);
    return b;
 }

 function select(items){
    const s=E('select');
    for(const [v,t] of items)
        s.append(new Option(t,v));
    return s;
 }

 function section(title){
    const s=E('details',null,'a45f-section');
    s.append(E('summary',title));
    return s;
 }

 function link(n){
    return B(
        n.label,
        ()=>AG30.open(n.id)
    );
 }

 function save(d){

    const blob=new Blob(
        [JSON.stringify(d,null,2)],
        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download=
        'atlas-discovery-'+
        d.fingerprint.slice(0,12)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
 }

 function mount(host,n){

    const box=E('details',null,'a45f');

    box.dataset.entityId=n.id;

    const when=E('input');

    when.className='a45f-when';

    when.placeholder='Έτος, μήνας ή ημερομηνία';

    when.setAttribute('aria-label','Χρονικό φίλτρο');

    const q=E('input');

    q.value=n.label.slice(0,120);

    q.maxLength=120;

    q.placeholder='Φράση αναζήτησης στα τεκμήρια';

    q.setAttribute('aria-label','Πρώτη φράση');

    const other=E('input');

    other.maxLength=120;

    other.placeholder='Δεύτερη φράση';

    other.setAttribute('aria-label','Δεύτερη φράση');

    const layer=select([
        ['','Όλα τα επίπεδα'],
        ['family','Οικογένεια'],
        ['ownership','Ιδιοκτησία'],
        ['roles','Θητείες'],
        ['finance','Οικονομικές σχέσεις'],
        ['institutions','Θεσμοί'],
        ['other','Λοιπά']
    ]);

    const review=select([
        ['','Μη απορριφθέντες / μη αμφισβητούμενοι'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const radius=select([
        ['2','Δίκτυο δύο βημάτων'],
        ['1','Άμεσο περιβάλλον']
    ]);

    const output=E('div',null,'a45f-output');

    let ticket=0,current=null;

    const exportButton=B(

        'Εξαγωγή ενιαίας ανάλυσης JSON',

        ()=>{
            if(current)save(current);
        },

        'a45f-export'
    );

    exportButton.disabled=true;

    function evidence(host,r){

        const row=E('article',null,'a45-evidence');

        row.dataset.claimId=r.id;

        row.append(

            E('strong',
                r.subject_label+' → '+r.object_label),

            E('p',r.predicate+' · '+r.decision),

            E('small',r.locator||'Χωρίς εντοπιστή')
        );

        if(r.pk!=null)
            row.append(
                B('Αρχική εγγραφή',()=>detail(r.pk))
            );

        if(/^https?:\/\//i.test(r.url||''))
            row.append(urlLink(r.url));

        for(const p of r.pages||[]){

            row.append(B(
                'Υποψήφια σελίδα '+p.page,

                ()=>AG44.open(p.sha256,p.page)
            ));
        }

        host.append(row);
    }

    function invalidate(){

        ticket++;

        current=null;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        exportButton.disabled=true;

        output.replaceChildren(E(
            'p',
            'Οι παράμετροι άλλαξαν. Εκτέλεσε νέα ανάλυση.'
        ));
    }

    async function run(){

        const token=++ticket;

        current=null;

        box.dataset.ready='false';

        exportButton.disabled=true;

        output.replaceChildren(
            E('p','Ενοποίηση των πέντε μηχανών…')
        );

        try{

            const d=await api(

                'knowledge?'+new URLSearchParams({

                    mode:'integrated_discovery',

                    id:n.id,

                    when:when.value.trim(),

                    layer:layer.value,

                    review:review.value,

                    radius:radius.value,

                    q:q.value.trim(),

                    other:other.value.trim()
                })
            );

            if(token!==ticket||!box.isConnected)return;

            const m=d.manifest;

            const s=d.engines.structure.a;

            const t=d.engines.temporal;

            const ec=d.engines.economy;

            const g=d.engines.statistics;

            const r=d.engines.evidence;

            output.replaceChildren(

                E('h3',
                    n.label+' · Ερευνητική σύνθεση'),

                E('p',

                    d.consistent

                    ?'Οι εσωτερικοί έλεγχοι συμφωνίας πέρασαν.'

                    :'Εντοπίστηκε ασυμφωνία μεταξύ μηχανών.',

                    d.consistent?'a45f-ok':'a42-warning'),

                E('p',

                    'Η συμφωνία των υπολογισμών δεν αποτελεί '+
                    'πιστοποίηση ιστορικής αλήθειας.',

                    'a40-muted')
            );

            const metrics=E('div',null,'a45c-metrics');

            for(const [label,value] of [

                ['Άμεσες συνδέσεις',s.direct_total],

                ['Υποψήφιες έμμεσες οντότητες',
                    s.candidate_total],

                ['Χρονικά συμβατές διαδρομές',
                    t.summary.common_date_in_model||0],

                ['Σελίδες χωρίς καταχωρισμένη παραπομπή',
                    r.summary.unlinked]
            ]){

                const card=E('article');

                card.append(
                    E('strong',value),
                    E('small',label)
                );

                metrics.append(card);
            }

            output.append(metrics);

            const structure=section('1 · Δομική ανακάλυψη');

            structure.append(E(
                'p',

                s.candidate_total+
                ' υποψήφιοι · '+
                s.multiplex_total+
                ' πολυεπίπεδες συνδέσεις'
            ));

            if(s.truncated)
                structure.append(E(
                    'p','Περιορισμένο υπολογιστικό εύρος.'
                ));

            for(const x of s.candidates.slice(0,5)){

                const card=E('article');

                card.append(

                    link(x.target),

                    E('p',x.shared+' ενδιάμεσοι')
                );

                if(x.paths.length){

                    const path=x.paths[0];

                    card.append(link(path.middle));

                    for(const claim of [
                        ...path.left,...path.right
                    ]){

                        evidence(card,claim);
                    }
                }

                structure.append(card);
            }

            const temporal=section('2 · Χρονική συμβατότητα');

            for(const [key,label] of [

                ['common_date_in_model','Κοινή ημερομηνία'],

                ['possible_common_date','Πιθανή κοινή ημερομηνία'],

                ['unknown_time_or_range','Ανεπαρκή στοιχεία'],

                ['disjoint_in_model','Χρονικά ασύμβατες'],

                ['not_examined','Δεν εξετάστηκαν']
            ]){

                temporal.append(E(
                    'p',

                    label+': '+(t.summary[key]||0)
                ));
            }

            temporal.append(E(
                'p',

                t.examined+' εξετασμένα ζεύγη · '+
                t.limited_paths+' ελλιπείς διαδρομές'
            ));

            for(const x of t.rows.slice(0,3)){

                const card=E('article');

                card.append(

                    link(x.target),

                    E('p','Μέσω '+x.middle.label),

                    E('small',x.status)
                );

                for(const hit of x.examples.slice(0,1)){

                    evidence(card,hit.left);

                    evidence(card,hit.right);
                }

                temporal.append(card);
            }

            const economy=section('3 · Οικονομικά πρότυπα');

            economy.append(

                E('p',
                    'Μετοχικά στιγμιότυπα: '+ec.totals.snapshots),

                E('p',
                    'Επαναλαμβανόμενοι μέτοχοι: '+
                    ec.totals.recurring),

                E('p',
                    'Χρηματοδοτικοί ισχυρισμοί: '+
                    ec.totals.financing_claims),

                E('small',
                    'Δεν εφαρμόζεται το φίλτρο επιπέδου.')
            );

            for(const x of ec.recurring.slice(0,5)){

                const card=E('article');

                card.append(
                    link(x.owner),
                    E('p',x.days.join(' · '))
                );

                economy.append(card);
            }

            const statistics=section(
                '4 · Στατιστική και εξάρτηση από πηγές'
            );

            statistics.append(

                E('p',
                    g.metrics.nodes+' οντότητες · '+
                    g.metrics.edges+' συνδέσεις'),

                E('p',
                    g.metrics.communities+
                    ' υποψήφιες κοινότητες'),

                E('p',
                    g.metrics.seed_triangles+
                    ' τριγωνικές δομές'),

                E('small',
                    'Δεν πιστοποιείται στατιστική σημαντικότητα.')
            );

            for(const x of g.source_sensitivity){

                const card=E('article');

                if(/^https?:\/\//i.test(x.url||''))
                    card.append(urlLink(x.url));

                card.append(
                    E('p',

                        'Βαθμός οντότητας μετά την αφαίρεση: '+

                        g.metrics.seed_degree+' → '+x.seed_degree)
                );

                statistics.append(card);
            }

            const sources=section('5 · Πρωτογενή τεκμήρια');

            sources.append(

                E('p',

                    r.summary.matches+' αποτελέσματα σε '+

                    r.summary.indexed_pages+' σελίδες.'),

                E('p',

                    r.summary.unlinked+

                    ' χωρίς καταχωρισμένη παραπομπή της οντότητας.'),

                E('small',

                    'Η αναζήτηση κειμένου δεν περιορίζεται από '+
                    'το έτος, το επίπεδο ή την αξιολόγηση ισχυρισμών.')
            );

            for(const x of r.rows.slice(0,5)){

                const card=E('article',null,'a45f-source');

                card.append(

                    E('blockquote',x.snippet),

                    E('small',
                        'Φυσική σελίδα '+x.page+
                        ' · '+x.sha256.slice(0,12)),

                    B(

                        'Άνοιγμα πρωτογενούς σελίδας',

                        ()=>AG44.open(x.sha256,x.page)
                    )
                );

                sources.append(card);
            }

            output.append(
                structure,temporal,economy,statistics,sources
            );

            const checks=section('Έλεγχοι συμφωνίας και provenance');

            for(const [name,ok] of Object.entries(m.checks)){

                const item=E(
                    'p',
                    name+': '+(ok?'PASS':'FAIL'),
                    'a45f-check'
                );

                item.dataset.passed=String(ok);

                checks.append(item);
            }

            checks.append(

                E('p','Εύρος παραμέτρων ανά μηχανή'),

                E('pre',JSON.stringify(m.scope,null,2)),

                E('p',

                    'Η εξαγωγή περιλαμβάνει την πρώτη σελίδα '+

                    'αποτελεσμάτων κάθε μηχανής και τα πλήρη '+

                    'αποτυπώματα της ανάλυσης.'),

                E('pre',
                    JSON.stringify(m.engine_fingerprints,null,2))
            );

            output.append(
                checks,
                E('small','SHA-256 ανάλυσης: '+d.fingerprint)
            );

            current=d;

            exportButton.disabled=false;

            box.dataset.fingerprint=d.fingerprint;

            box.dataset.consistent=String(d.consistent);

            box.dataset.ready='true';

        }catch(e){

            if(token===ticket){

                output.replaceChildren(E('p',e.message));
            }
        }
    }

    for(const field of [
        when,q,other,layer,review,radius
    ]){

        field.addEventListener('input',invalidate);

        field.addEventListener('change',invalidate);
    }

    const controls=E('div',null,'aq33-controls');

    controls.append(
        when,layer,review,radius,q,other
    );

    box.append(

        E('summary','Ενιαία ιστορική ανακάλυψη'),

        E('p',

            'Μία ερευνητική εκτέλεση, πέντε επιστημονικές '+
            'μηχανές και κοινό manifest.',

            'a40-muted'),

        controls,

        B(
            'Εκτέλεση ενιαίας ανακάλυψης',
            run,
            'a45f-run a40-primary'
        ),

        exportButton,

        output
    );

    host.append(box);
 }

 return {mount};

})();



/* ATLAS TB150 UX-01 */
const AGUX=(()=>{
 const clone=x=>JSON.parse(JSON.stringify(x));
 const modes=['profile','canvas','desk'];
 const worlds=['historical','synthetic'];

 const blank=world=>({
    mode:'profile',
    world,
    year:'',
    page:'directory',
    entity:null,
    collection:'',
    facet:'',
    level:0,
    q:'',
    kind:'',
    selected:null,
    raw:null,
    offset:0
 });

 function store(){

  let s=blank('historical');

  const sessions=new Map();

  const history=new Map(
      worlds.map(w=>[w,[]])
  );

  function update(p,restoreSelection=false){

   const n={...s,...clone(p)};

   if(n.world!==s.world)
       throw Error('Use switchWorld');

   if(!modes.includes(n.mode))
       throw Error('Invalid mode');

   if(!restoreSelection && [
       'year','page','entity','collection',
       'facet','q','kind','offset'
   ].some(k=>n[k]!==s[k])){

       n.selected=null;
       n.raw=null;
   }

   if(n.selected&&n.raw)
       throw Error('Ambiguous selection');

   if(JSON.stringify(n)===JSON.stringify(s))
       return;

   const h=history.get(s.world);

   h.push(clone(s));

   if(h.length>200)h.shift();

   s=n;
  }

  return {

   get:()=>clone(s),

   mode:m=>update({mode:m}),

   scope:p=>{

       if(Object.keys(p).some(
           k=>![
               'year','page','entity','collection',
               'facet','level','q','kind','offset'
           ].includes(k)
       ))throw Error('Invalid scope');

       update(p);
   },

   resume:p=>update(ux06Validate(p),true),

        restoreClaim:(p,id)=>{

            if(

                typeof id!=='string'

                ||!id

                ||Object.keys(p).some(

                    k=>![

                        'year','page','entity',

                        'collection','facet',

                        'level','q','kind','offset'

                    ].includes(k)
                )
            ){

                throw Error('Invalid claim restoration');
            }

            update({

                ...p,

                selected:id,

                raw:null

            },true);
        },

        claim:id=>update({
       selected:id,raw:null
   }),

   raw:r=>update({
       raw:r,selected:null
   }),

   back:()=>{

       const h=history.get(s.world);

       if(h.length)s=h.pop();
   },

   switchWorld:w=>{

       if(!worlds.includes(w))
           throw Error('Invalid world');

       if(w!==s.world){

           sessions.set(
               s.world,clone(s)
           );

           s=clone(
               sessions.get(w)||blank(w)
           );
       }
   },

   depth:()=>history.get(s.world).length
  };
 }

 const S=store();

 const labels={
    profile:'Προφίλ',
    canvas:'Εξερεύνηση',
    desk:'Γραφείο'
 };

 const cats={
    family:'Οικογένεια',
    ownership:'Ιδιοκτησία',
    roles:'Θητείες',
    finance:'Οικονομία',
    institutions:'Θεσμοί',
    biography:'Βιογραφία',
    other:'Λοιπά'
 };

 const kinds={
    person:'Φυσικά πρόσωπα',
    organization:'Οργανισμοί',
    government:'Δημόσιοι θεσμοί',
    unresolved_name:'Μη επιλυμένες ταυτότητες'
 };

 const E=(tag,text=null,cls='')=>{

    const el=document.createElement(tag);

    if(text!==null)
        el.textContent=String(text);

    if(cls)el.className=cls;

    return el;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn)
        .catch(e=>{
            if(status)
                status.textContent=
                    String(e.message||e);
        });

    return b;
 }

 const req=p=>api(
     'knowledge?'+new URLSearchParams(p)
 );

 const options=(values,aria)=>{

    const s=E('select');

    s.setAttribute('aria-label',aria);

    for(const [v,t] of values)
        s.append(new Option(t,v));

    return s;
 };

 let dialog,status,bar,body,inspector;
 let nav,back,year,facet,kind,query;
 let rawQuery,rawOut;

 let ticket=0,rawTicket=0,cached=null;

 const rawKey='atlas.rawEvidencePins.v45e';

 function readList(key){

    const v=JSON.parse(
        localStorage.getItem(key)||'[]'
    );

    if(!Array.isArray(v))
        throw Error('Invalid stored list');

    return v;
 }

 function pinRaw(n,r,definition){

    const all=readList(rawKey);

    const key=JSON.stringify([
        n.id,r.sha256,r.page,
        definition.q,definition.other
    ]);

    if(all.some(x=>x.key===key))
        return;

    if(all.length>=200)
        throw Error('Όριο 200 τεκμηρίων');

    all.push({

        key,

        world:'historical',

        kind:'raw_page_reference',

        entity_context:n.id,

        entity_label:n.label,

        sha256:r.sha256,

        page:r.page,

        body_hash:r.body_hash,

        search_definition:definition,

        snippet:r.snippet,

        versions:r.versions,

        recorded_at:new Date().toISOString(),

        claim_created:false,

        spatial_certified:false,

        historical_verification:false
    });

    localStorage.setItem(
        rawKey,JSON.stringify(all)
    );
 }

 function choose(n){

    S.scope({
        page:'entity',
        entity:n.id,
        offset:0,
        facet:''
    });

    return render();
 }

 function move(p){

    S.scope(p);

    return render();
 }

 function pageButton(r){

    return B(
        'Φυσική σελίδα '+r.page,
        ()=>AG44.open(r.sha256,r.page)
    );
 }

 function claimText(r){

    return r.subject_label+' → '+(
        r.object_label||
        'Καταγεγραμμένη τιμή'
    );
 }

 function selectClaim(r){

    S.claim(r.id);

    return render();
 }

 function describe(r){

    return [
        r.date??'Άγνωστη ημερομηνία',
        r.end_date,
        r.decision,
        r.status
    ].filter(Boolean).join(' · ');
 }

 function selectButton(r){

    const b=B(
        r.predicate+' · '+
        (r.date??'Άγνωστη ημερομηνία'),
        ()=>selectClaim(r),
        'ux01-claim'
    );

    b.dataset.claimId=r.id;

    b.setAttribute(
        'aria-pressed',
        String(S.get().selected===r.id)
    );

    return b;
 }



/* ATLAS TB150 UX-05 TRANSACTIONAL RESEARCH FOLDER */

function ux05Store(name='atlas.research.folder.v05'){

 let opening;

 function db(){

  return opening||=(new Promise((resolve,reject)=>{

   const req=indexedDB.open(name,1);

   req.onupgradeneeded=()=>req.result.createObjectStore(
       'journals',{keyPath:'world'}
   );

   req.onsuccess=()=>{

       const d=req.result;

       d.onversionchange=()=>{
           d.close();
           opening=null;
       };

       resolve(d);
   };

   req.onerror=()=>{
       opening=null;
       reject(req.error);
   };

   req.onblocked=()=>reject(
       Error('Folder database blocked')
   );
  }));
 }

 function replay(events){

  const m=new Map();

  for(const e of events){

   if(e.op==='pin'){

       m.set(e.key,{
           key:e.key,
           item:e.item,
           active:true,
           notes:[]
       });

       continue;
   }

   const x=m.get(e.key);

   if(!x)throw Error('Missing journal pin');

   if(e.op==='remove')x.active=false;

   else if(e.op==='restore')x.active=true;

   else if(e.op==='note')x.notes.push({

       seq:e.seq,

       previous:e.previous,

       text:e.text,

       at:e.at
   });

   else throw Error('Unknown journal event');
  }

  return m;
 }

 async function transaction(world,op){

  if(!['historical','synthetic'].includes(world))
      throw Error('Invalid world');

  const d=await db();

  return new Promise((resolve,reject)=>{

   const tx=d.transaction(
       'journals',op?'readwrite':'readonly'
   );

   const st=tx.objectStore('journals');

   const r=st.get(world);

   let result,error;

   tx.oncomplete=()=>resolve(result);

   tx.onabort=()=>reject(
       error||tx.error||Error('Transaction aborted')
   );

   r.onsuccess=()=>{

    try{

     const j=r.result||{world,events:[]};

     let m=replay(j.events);

     if(op){

        const next=op(m);

        if(next){

           if(j.events.length>=10000)
               throw Error(
                   'Journal limit reached; export first'
               );

           j.events.push({

               ...next,

               seq:j.events.length+1,

               at:new Date().toISOString()
           });

           st.put(j);

           m=replay(j.events);
        }
     }

     result={
         world,
         events:j.events,
         pins:[...m.values()]
     };

    }catch(e){

        error=e;

        tx.abort();
    }
   };
  });
 }

 return {

  snapshot:w=>transaction(w),

  pin:(w,key,item,importOnly=false)=>transaction(w,m=>{

   if(item.world!==w)
       throw Error('World mismatch');

   const x=m.get(key);

   if(x)return !x.active&&!importOnly
       ?{op:'restore',key}:null;

   if(m.size>=500)
       throw Error('500 unique references limit');

   return {op:'pin',key,item};
  }),

  active:(w,key,active)=>transaction(w,m=>{

   const x=m.get(key);

   if(!x)throw Error('Unknown pin');

   return x.active===active
       ?null
       :{op:active?'restore':'remove',key};
  }),

  note:(w,key,text)=>transaction(w,m=>{

   const x=m.get(key);

   text=text.trim();

   if(!x?.active||!text||text.length>3000)
       throw Error('Invalid note');

   return {

       op:'note',

       key,

       text,

       previous:x.notes.at(-1)?.seq??null
   };
  })
 };
}

const ux05Journal=ux05Store();

function ux05RawKey(r){

    if(
        !/^[a-f0-9]{64}$/.test(r.sha256||'')
        ||!/^[a-f0-9]{64}$/.test(r.body_hash||'')
        ||!Number.isInteger(r.page)
        ||r.page<1
    ){

        throw Error('Invalid primary page reference');
    }

    return JSON.stringify([
        'raw',r.sha256,r.page,r.body_hash
    ]);
}

async function ux05PinRaw(s){

    if(s.world!=='historical'||!s.raw)
        throw Error('Invalid raw selection');

    const r=clone(s.raw);

    return ux05Journal.pin(

        s.world,

        ux05RawKey(r),

        {

            kind:'raw',

            world:s.world,

            context:clone(s),

            raw:r,

            origin:'shared_inspector',

            historical_verification:false,

            claim_created:false
        }
    );
}

async function ux05PinClaim(d,r,s){

    if(
        s.world!=='historical'
        ||s.selected!==r.id
        ||d.node.id!==s.entity
    ){

        throw Error('Invalid claim selection');
    }

    await ux05Journal.pin(

        s.world,

        JSON.stringify(['claim',r.id]),

        {

            kind:'claim',

            world:s.world,

            entity:clone(d.node),

            context:clone(s),

            record:clone(r),

            origin:'shared_inspector',

            historical_verification:false,

            claim_created:false
        }
    );

    status.textContent=
        'Ο ισχυρισμός αποθηκεύτηκε στον φάκελο.';
}

async function ux05ImportLegacy(world){

    if(world!=='historical')return 0;

    let invalid=0;

    for(const r of readList(rawKey)){

        if(r.world!=='historical')continue;

        let key;

        try{

            key=ux05RawKey(r);

        }catch(e){

            invalid++;

            continue;
        }

        await ux05Journal.pin(

            world,key,

            {

                kind:'raw',

                world,

                raw:clone(r),

                context:null,

                origin:'legacy_raw_notebook',

                historical_verification:false,

                claim_created:false

            },

            true
        );
    }

    return invalid;
}

async function ux05Export(world){

    const folder=await ux05Journal.snapshot(world);

    const data={

        schema:'atlas-research-folder-v05',

        world,

        exported_at:new Date().toISOString(),

        context:S.get(),

        comparison_peer:
            ux04Peers.get(world)||null,

        folder,

        historical_verification:false,

        complete_source_bytes_included:false
    };

    const content=JSON.stringify(data);

    const digest=await crypto.subtle.digest(

        'SHA-256',

        new TextEncoder().encode(content)
    );

    const hex=Array.from(
        new Uint8Array(digest),
        x=>x.toString(16).padStart(2,'0')
    ).join('');

    return {

        sha256:hex,

        digest_encoding:
            'UTF-8 JSON.stringify(payload)',

        payload:data
    };
}

async function ux05Download(world){

    const data=await ux05Export(world);

    const blob=new Blob(

        [JSON.stringify(data,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download=
        'atlas-folder-'+
        world+'-'+
        data.sha256.slice(0,12)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
}

async function ux05Reopen(item){

    const s=item.context;

    if(!s||s.world!==S.get().world)
        throw Error('Folder context mismatch');

    const original=JSON.stringify(S.get());

    const d=await req({

        mode:'ux02_context',

        id:s.entity,

        year:s.year,

        category:s.facet,

        offset:s.offset
    });

    if(
        original!==JSON.stringify(S.get())
        ||!dialog.open
    )return;

    if(!d.rows.some(r=>r.id===item.record.id)){

        throw Error(

            'Η αρχική εγγραφή δεν βρίσκεται πλέον '+

            'στο αποθηκευμένο εύρος. '+

            'Το στιγμιότυπο του φακέλου διατηρείται.'
        );
    }

    S.restoreClaim({

        page:'entity',

        entity:s.entity,

        year:s.year,

        facet:s.facet,

        collection:s.collection,

        offset:s.offset
    },item.record.id);

    return render();
}

async function ux05Folder(s,token){

    const invalid=await ux05ImportLegacy(s.world);

    const d=await ux05Journal.snapshot(s.world);

    if(token!==ticket||!dialog.open)return;

    const box=E('section',null,'ux05-folder');

    const active=d.pins.filter(x=>x.active);

    const removed=d.pins.filter(x=>!x.active);

    box.dataset.active=String(active.length);

    box.dataset.events=String(d.events.length);

    box.append(

        E('h2','Ερευνητικός φάκελος'),

        E('p',

            active.length+' ενεργές αναφορές · '+

            removed.length+' αρχειοθετημένες · '+

            d.events.length+' πράξεις'),

        E('small',

            'Μόνιμη τοπική αποθήκευση στο προφίλ του browser. '+

            'Οι σημειώσεις δεν αποτελούν ιστορικούς ισχυρισμούς.'),

        B(

            'Εξαγωγή φακέλου JSON',

            ()=>ux05Download(s.world),

            'ux05-export'
        )
    );

    if(invalid){

        box.append(E(

            'p',

            invalid+' παλιές αναφορές δεν είχαν '+

            'έγκυρο αποτύπωμα και δεν μεταφέρθηκαν.'
        ));
    }

    function card(pin){

        const item=pin.item;

        const a=E(
            'details',null,'ux05-item'
        );

        a.dataset.pinKey=pin.key;

        a.dataset.kind=item.kind;

        a.dataset.active=String(pin.active);

        a.dataset.notes=String(pin.notes.length);

        let title;

        if(item.kind==='claim'){

            title=item.entity.label+' · '+
                item.record.predicate;

        }else{

            title='Πρωτογενές τεκμήριο · σελίδα '+
                item.raw.page;
        }

        a.append(

            E('summary',title),

            E('small',

                item.kind==='claim'

                ?'Αποθηκευμένος ισχυρισμός'

                :'Πηγή χωρίς δημιουργία ισχυρισμού')
        );

        if(item.kind==='claim'){

            const r=item.record;

            a.append(

                E('strong',claimText(r)),

                E('p',describe(r)),

                E('p',r.summary||r.literal||''),

                E('small','Claim ID: '+r.id),

                E('small',

                    'Αποθηκευμένο εύρος: '+

                    (item.context.year||'Όλο')+

                    ' · '+

                    (item.context.facet||'Όλες οι θεματικές')),

                B(

                    'Επαναφορά ιστορικού context',

                    ()=>ux05Reopen(item),

                    'ux05-reopen'
                )
            );

            if(r.url)
                a.append(urlLink(r.url));

            for(const p of r.pages||[])
                a.append(pageButton(p));

            const raw=E('details');

            raw.append(

                E('summary','Ακριβές στιγμιότυπο εγγραφής'),

                E('pre',JSON.stringify(r,null,2))
            );

            a.append(raw);

        }else{

            const r=item.raw;

            a.append(

                E('blockquote',r.snippet||''),

                E('small','PDF SHA-256: '+r.sha256),

                E('small','Text SHA-256: '+r.body_hash),

                pageButton(r),

                B(

                    'Επιθεώρηση πρωτογενούς αναφοράς',

                    ()=>{

                        S.raw({

                            ...r,

                            definition:
                                r.definition||
                                r.search_definition,

                            entityLabel:
                                r.entityLabel||
                                r.entity_label
                        });

                        return render();
                    }
                )
            );

            for(const v of r.versions||[]){

                if(/^https?:\/\//i.test(v.url||''))
                    a.append(urlLink(v.url));
            }
        }

        const notes=E('section',null,'ux05-notes');

        notes.append(

            E('h4',

                'Σημειώσεις · '+pin.notes.length+' αναθεωρήσεις')
        );

        for(const n of pin.notes.slice().reverse()){

            notes.append(

                E('small',

                    '#'+n.seq+' · '+n.at+

                    ' · προηγούμενη '+

                    (n.previous??'—')),

                E('p',n.text)
            );
        }

        if(pin.active){

            const input=E('textarea');

            input.className='ux05-note-input';

            input.maxLength=3000;

            input.rows=3;

            input.placeholder='Νέα αναθεώρηση σημείωσης';

            input.setAttribute(
                'aria-label','Ερευνητική σημείωση'
            );

            notes.append(

                input,

                B(

                    'Αποθήκευση αναθεώρησης',

                    async()=>{

                        await ux05Journal.note(

                            s.world,

                            pin.key,

                            input.value
                        );

                        return render();
                    },

                    'ux05-note-save'
                )
            );
        }

        a.append(notes);

        a.append(B(

            pin.active
                ?'Αρχειοθέτηση αναφοράς'
                :'Αναίρεση αρχειοθέτησης',

            async()=>{

                await ux05Journal.active(

                    s.world,

                    pin.key,

                    !pin.active
                );

                return render();
            },

            pin.active
                ?'ux05-remove'
                :'ux05-restore'
        ));

        return a;
    }

    for(const p of active.slice().reverse())
        box.append(card(p));

    if(!active.length){

        box.append(

            E('p',

                'Ο φάκελος είναι κενός. '+

                'Επίλεξε έναν ιστορικό ισχυρισμό ή τεκμήριο.')
        );
    }

    const archived=E(
        'details',null,'ux05-archived'
    );

    archived.append(

        E('summary',

            'Αρχειοθετημένες αναφορές ('+

            removed.length+')')
    );

    for(const p of removed)
        archived.append(card(p));

    box.append(archived);

    const log=E(
        'details',null,'ux05-log'
    );

    log.append(

        E('summary',

            'Ημερολόγιο ενεργειών ('+

            d.events.length+')'),

        E('small',

            'Εμφανίζονται οι τελευταίες 50 ενέργειες. '+

            'Η εξαγωγή περιλαμβάνει ολόκληρο το ημερολόγιο.')
    );

    for(const event of d.events.slice(-50).reverse()){

        log.append(E(

            'p',

            '#'+event.seq+' · '+event.op+

            ' · '+event.at+' · '+event.key
        ));
    }

    box.append(log);

    body.replaceChildren(box);

    inspect(null);

    dialog.dataset.ready='true';
}


 function inspect(d){

    const s=S.get();

    inspector.replaceChildren(
        E('h3','Τεκμήριο')
    );

    if(s.raw){

        const r=s.raw;

        inspector.append(

            E('strong',
                'Πρωτογενής αναφορά · '+r.page),

            E('blockquote',r.snippet),

            E('small',
                'PDF SHA-256: '+r.sha256),

            E('small',
                'Κείμενο SHA-256: '+r.body_hash),

            E('p',
                'Συνύπαρξη φράσεων ≠ σχέση. '+
                'Χωρική παραπομπή μη πιστοποιημένη.'),

            pageButton(r)
        );

        for(const v of r.versions||[])
            inspector.append(urlLink(v.url));

        return;
    }

    const r=d?.rows?.find(
        x=>x.id===s.selected
    );

    if(!r){

        inspector.append(
            E('p',
                'Επίλεξε καταχωρισμένο ισχυρισμό '+
                'ή πρωτογενή σελίδα.')
        );

        return;
    }

    inspector.append(

        E('strong',claimText(r)),

        E('p',r.predicate),

        E('p',describe(r)),

        E('p',r.summary||r.literal||''),

        E('small',
            r.collection+' · '+
            (r.locator||'Άγνωστος εντοπιστής'))
    );

    for(const [label,value] of [

        ['Ποσοστό',
            r.share_percent==null
            ?null:r.share_percent+'%'],

        ['Τιμή',r.value],

        ['Ποσό',r.amount]
    ]){

        if(value!=null)
            inspector.append(E(
                'p',
                label+': '+value+
                (
                    label==='Ποσοστό'
                    ?''
                    :' '+(r.unit??'Άγνωστη μονάδα')
                )
            ));
    }

    if(r.polarity===-1)
        inspector.append(E(
            'p','Αρνητικός ισχυρισμός'
        ));

    if(r.url)
        inspector.append(urlLink(r.url));

    if(r.pk!=null)
        inspector.append(B(
            'Αρχική εγγραφή',()=>detail(r.pk)
        ));

    for(const p of r.pages||[])
        inspector.append(pageButton(p));

    if(r.peer)
        inspector.append(B(
            'Προφίλ: '+r.peer_label,
            ()=>choose({id:r.peer})
        ));

    inspector.append(

            E('small','Claim ID: '+r.id),

            B(

                'Αποθήκευση ισχυρισμού στον φάκελο',

                ()=>ux05PinClaim(d,r,s),

                'ux05-pin-claim'
            )
        );
 }

 function directory(d){

    body.append(

        E('h2','Ιστορικές οντότητες'),

        E('p',
            d.total+
            ' καταχωρίσεις · όχι πιστοποιημένες ταυτότητες')
    );

    for(const n of d.rows){

        const b=B(
            n.label+' · '+n.kind,
            ()=>choose(n),
            'ux01-entity'
        );

        b.dataset.entityId=n.id;

        body.append(b);
    }
 }



 const ux02Lens=new Map();

 const ux02Names={

    person:'Φυσικό πρόσωπο',

    bank:'Τράπεζα / πιστωτικός οργανισμός',

    industrial:'Βιομηχανική επιχείρηση',

    public:'Δημόσιος θεσμός',

    family:'Επιχειρηματική οικογένεια',

    group:'Εταιρικός όμιλος',

    generic:'Γενικό ιστορικό προφίλ'
 };

 const ux02Templates={

    person:[
        ['Βιογραφικές καταγραφές','biography'],
        ['Αξιώματα και ιδιότητες','roles'],
        ['Οικογένεια και συγγένεια','family'],
        ['Εταιρικές συμμετοχές','ownership'],
        ['Οικονομικές καταγραφές','finance'],
        ['Θεσμικές σχέσεις','institutions']
    ],

    bank:[
        ['Οικονομικές καταγραφές','finance'],
        ['Μετοχικές σχέσεις','ownership'],
        ['Διοίκηση και ιδιότητες','roles'],
        ['Θεσμικές μεταβολές','institutions'],
        ['Καταστήματα και γεωγραφία',null]
    ],

    industrial:[
        ['Παραγωγή και δυναμικότητα',null],
        ['Εγκαταστάσεις και εργασία',null],
        ['Οικονομικές καταγραφές','finance'],
        ['Ιδιοκτησία','ownership'],
        ['Διοίκηση','roles'],
        ['Θεσμικές σχέσεις','institutions']
    ],

    public:[
        ['Θεσμικές καταγραφές','institutions'],
        ['Νομική βάση και αρμοδιότητες',null],
        ['Διοίκηση και διορισμοί','roles'],
        ['Οικονομικές καταγραφές','finance']
    ],

    family:[
        ['Καταγραφές συγγένειας','family'],
        ['Βιογραφικές καταγραφές','biography'],
        ['Ιδιοκτησία και συμμετοχές','ownership'],
        ['Οικονομικές καταγραφές','finance'],
        ['Γενεές και διαδοχή',null]
    ],

    group:[
        ['Εταιρικές και ιδιοκτησιακές σχέσεις','ownership'],
        ['Θεσμικές μεταβολές','institutions'],
        ['Διοίκηση','roles'],
        ['Οικονομικές καταγραφές','finance'],
        ['Ενοποιημένα μεγέθη και έλεγχος',null]
    ],

    generic:Object.entries(cats).map(
        ([k,v])=>[v,k]
    )
 };

 function ux02Profile(d,s){

    const p=d.profile;

    const key=s.world+'|'+s.entity;

    const lens=ux02Lens.get(key)||p.preset;

    const box=E(
        'section',null,'ux02-profile'
    );

    box.dataset.preset=lens;

    box.append(
        E('h3',ux02Names[lens])
    );

    const pick=options(

        Object.entries(ux02Names),

        'Πρότυπο παρουσίασης'
    );

    pick.className='ux02-lens';

    pick.value=lens;

    pick.onchange=()=>{

        ux02Lens.set(key,pick.value);

        render();
    };

    box.append(

        pick,

        E('small',

            'Πρότυπο παρουσίασης, όχι ιστορική ταξινόμηση. '+
            'Κάλυψη για '+
            (s.year||'όλο το χρονικό εύρος')+'.')
    );

    const metrics=E(
        'div',null,'ux02-metrics'
    );

    const add=(label,value,note)=>{

        const a=E('article');

        a.append(

            E('small',label),

            E('strong',value),

            E('small',note)
        );

        metrics.append(a);

        return a;
    };

    const names={

        assets:'Ενεργητικό',

        equity:'Ίδια κεφάλαια',

        disbursements:'Ετήσιες εκταμιεύσεις',

        capital:'Ονομαστικό κεφάλαιο'
    };

    if(lens==='bank'){

        for(const x of p.readouts){

            const r=x.record;

            const card=add(

                names[x.key],

                x.value===null
                    ?'Μη υπολογίσιμο'
                    :x.value,

                r.day+' · '+
                (r.scope.unit||'Άγνωστη μονάδα')+' · '+
                (r.scope.currency||'Άγνωστο νόμισμα')
            );

            card.dataset.metric=x.key;

            card.dataset.state=x.state;

            card.append(
                E('small',

                    'Αρχικός όρος: '+
                    r.metric+' · '+r.decision)
            );

            if(x.value===null){

                card.append(E(

                    'small',

                    'Ασυμφωνία, αβεβαιότητα ή διαφορετική περίμετρος.'
                ));
            }

            card.append(B(

                'Καταχωρισμένο τεκμήριο',

                ()=>{

                    S.scope({
                        facet:x.category,
                        offset:x.offset
                    });

                    S.claim(r.id);

                    return render();
                },

                'ux02-readout'
            ));
        }

        if(!p.readouts.length){

            box.append(E(

                'p',

                'Δεν βρέθηκε ασφαλής αντιστοίχιση των '+
                'τεσσάρων βασικών τραπεζικών μεγεθών. '+
                'Δες τις αρχικές οικονομικές καταγραφές.'
            ));
        }
    }

    if(!metrics.children.length){

        add(
            'Καταχωρισμένοι ισχυρισμοί',
            p.scoped_claims,
            'Στο χρονικό εύρος'
        );

        add(
            'Καταχωρισμένες άλλες οντότητες',
            p.scoped_peers,
            'Όχι πιστοποιημένο δίκτυο'
        );

        add(
            'Παραπομπές με αναλυμένη σελίδα',
            p.scoped_page_claims,
            'Όχι πιστοποιημένα χωρία'
        );
    }

    box.append(metrics);

    const sections=E(
        'div',null,'ux02-modules'
    );

    const states={

        available:
            'Διαθέσιμο (αποδεκτές καταχωρίσεις)',

        partial:
            'Μερική / μη αξιολογημένη κάλυψη',

        unknown:
            'Άγνωστη κάλυψη',

        out_of_scope:
            'Εκτός χρονικού εύρους',

        conflicting:
            'Αντικρουόμενες τιμές'
    };

    for(const [label,cat] of ux02Templates[lens]){

        const m=cat?p.modules[cat]:null;

        const card=E(
            'article',null,'ux02-module'
        );

        card.dataset.state=m?.state||'unknown';

        if(cat)card.dataset.category=cat;

        card.append(

            E('strong',label),

            E('small',states[card.dataset.state]),

            E('p',

                m

                ?m.total+
                    ' καταχωρίσεις στο εύρος / '+
                    m.all_time+' συνολικά'

                :'Δεν υπάρχει ειδικός, ελεγμένος πίνακας '+
                 'για αυτή την ενότητα.')
        );

        if(cat){

            const b=B(

                'Καταχωρίσεις',

                ()=>move({
                    facet:cat,
                    offset:0
                }),

                'ux02-facet'
            );

            b.setAttribute(

                'aria-pressed',

                String(s.facet===cat)
            );

            card.append(b);
        }

        sections.append(card);
    }

    box.append(

        sections,

        B(

            'Όλες οι καταχωρίσεις',

            ()=>move({
                facet:'',
                offset:0
            }),

            'ux02-all'
        )
    );

    body.append(

        box,

        E('h3',
            cats[s.facet]||'Ιστορικές καταχωρίσεις')
    );
 }




 const ux03Pages=new Map();



 function ux03bMembers(s){

    return s.collection.startsWith('system:')

        ?s.collection.slice(7):'';
 }

 const ux03bPages=new Map();

 function ux03bRender(box,d,s){

    const g=d.system;

    box.dataset.systemFingerprint=g.fingerprint;

    const nodes=new Map(
        g.nodes.map(n=>[n.id,n])
    );

    const memberSet=new Set(g.members);

    const members=E(
        'section',null,'ux03b-members'
    );

    const setMembers=ids=>move({

        collection:'system:'+

            Array.from(new Set(ids))

            .sort().join('|'),

        offset:0
    });

    members.append(

        E('h4',
            'Ρητά επιλεγμένα μέλη του συστήματος'),

        E('p',

            'Οι υπόλοιποι κόμβοι είναι ερευνητικό '+
            'περιβάλλον, όχι μέλη ή θυγατρικές.')
    );

    for(const id of g.members){

        const row=E(
            'div',null,'ux03b-member'
        );

        row.dataset.memberId=id;

        row.append(E(
            'strong',nodes.get(id).label
        ));

        if(g.members.length>1){

            row.append(B(

                'Αφαίρεση',

                ()=>setMembers(
                    g.members.filter(x=>x!==id)
                )
            ));
        }

        members.append(row);
    }

    const candidates=g.nodes.filter(
        n=>!memberSet.has(n.id)
    );

    const pick=options(

        candidates.map(n=>[n.id,n.label]),

        'Πρόσθεσε μέλος'
    );

    pick.className='ux03b-member-pick';

    const add=B(

        'Προσθήκη μέλους',

        ()=>setMembers([
            ...g.members,pick.value
        ]),

        'ux03b-add'
    );

    add.disabled=
        !candidates.length||g.members.length>=12;

    members.append(

        pick,add,

        B(

            'Νέο σύστημα από την τρέχουσα οντότητα',

            ()=>move({
                collection:'',
                offset:0
            })
        )
    );

    box.append(

        members,

        E('p',

            `${g.nodes.length} κόμβοι · `+

            `${g.edges.length} ζεύγη · `+

            `${g.claim_total} ισχυρισμοί · `+

            `${g.internal_edges} εσωτερικά ζεύγη`),

        E('small',

            `${g.boundary_edges} ακμές προς το εξωτερικό · `+

            `${g.omitted_candidates} υποψήφιοι εκτός ορίου. `+

            'Δύο βήματα, έως 80 κόμβοι, έως 12 ρητά μέλη.')
    );

    if(g.unsupported_layer){

        box.append(E(
            'p',
            'Δεν υπάρχει ειδική δικτυακή προβολή '+
            'για τη βιογραφική θεματική.'
        ));
    }

    const select=async r=>{

        const before=JSON.stringify(S.get());

        const a=await req({

            mode:'ux03b_locate',

            id:s.entity,

            claim:r.id,

            year:s.year,

            category:s.facet
        });

        if(
            before!==JSON.stringify(S.get())
            ||!dialog.open
        )return;

        if(!a.found){

            throw Error(

                'Η εγγραφή δεν ανήκει στο ίδιο '+
                'χρονικό/θεματικό εύρος του φακέλου. '+
                'Δες την αρχική εγγραφή.'
            );
        }

        S.scope({

            page:'entity',

            entity:a.entity,

            offset:a.offset,

            collection:'system:'+g.members.join('|')
        });

        S.claim(r.id);

        return render();
    };

    if(s.level===4){

        const wrap=E(
            'div',null,'ux03-scroll'
        );

        const svg=(tag,attrs={},txt)=>{

            const a=document.createElementNS(
                'http://www.w3.org/2000/svg',tag
            );

            for(const [k,v] of Object.entries(attrs))
                a.setAttribute(k,String(v));

            if(txt!==undefined)a.textContent=txt;

            return a;
        };

        const v=svg('svg',{

            viewBox:'0 0 1000 760',

            class:'ux03-svg',

            role:'group',

            'aria-label':'Δομικό σύστημα δύο βημάτων'
        });

        const pos=new Map();

        for(const depth of [0,1,2]){

            const ns=g.nodes.filter(
                n=>n.distance===depth
            );

            const rad=[75,235,345][depth];

            ns.forEach((n,i)=>{

                const angle=
                    2*Math.PI*i/ns.length-Math.PI/2;

                pos.set(n.id,[

                    500+rad*Math.cos(angle),

                    380+rad*Math.sin(angle)
                ]);
            });
        }

        const visible=g.edges.slice(0,160);

        const selectedEdge=g.edges.find(

            e=>e.claims.some(
                r=>r.id===s.selected
            )
        );

        if(
            selectedEdge&&
            !visible.includes(selectedEdge)
        ){

            visible[visible.length-1]=selectedEdge;
        }

        for(const e of visible){

            const [x1,y1]=pos.get(e.a);

            const [x2,y2]=pos.get(e.b);

            const selected=e.claims.some(
                r=>r.id===s.selected
            );

            const line=svg('line',{

                x1,y1,x2,y2,

                stroke:selected?'#ab763b':

                    e.internal?'#185a4c':'#a6b4ae',

                'stroke-width':

                    selected?4:e.internal?2:1,

                opacity:selected?1:.7
            });

            line.append(svg('title',{},

                nodes.get(e.a).label+' / '+

                nodes.get(e.b).label+' · '+

                e.claims.length
            ));

            v.append(line);
        }

        for(const n of g.nodes){

            const [cx,cy]=pos.get(n.id);

            const el=svg('g',{

                role:'button',

                tabindex:0,

                'aria-label':n.label,

                'data-node-id':n.id
            });

            el.append(

                svg('circle',{

                    cx,cy,

                    r:n.member?12:6,

                    fill:n.member?'#185a4c':'#fffefa',

                    stroke:'#185a4c',

                    'stroke-width':2
                }),

                svg('title',{},n.label)
            );

            if(n.member){

                el.append(svg('text',{

                    x:cx+15,

                    y:cy+4,

                    'font-size':14

                },n.label.slice(0,24)));
            }

            const go=()=>{

                S.scope({

                    entity:n.id,

                    page:'entity',

                    offset:0,

                    collection:'system:'+g.members.join('|')
                });

                return render();
            };

            el.addEventListener('click',go);

            el.addEventListener('keydown',e=>{

                if(e.key==='Enter'||e.key===' '){

                    e.preventDefault();

                    go();
                }
            });

            v.append(el);
        }

        wrap.append(v);

        box.append(

            wrap,

            E('small',

                `Δομική θέση, όχι γεωγραφία. `+

                `${visible.length}/${g.edges.length} ζεύγη στον γράφο· `+

                'όλες οι καταχωρίσεις στον πίνακα. '+

                'Οι γραμμές ομαδοποιούν σχέσεις '+
                'χωρίς να υποδηλώνουν κατεύθυνση.')
        );

    }else{

        box.append(

            E('h4','Υποψήφιες δομικές κοινότητες'),

            E('p',

                'Αλγοριθμική ομαδοποίηση, όχι ιστορικές ή νομικές ομάδες. '+

                'Συμφωνία δύο σειρών ενημέρωσης: '+

                (g.community_jaccard??'μη ορισμένη')+

                ' · σύγκλιση '+

                g.community_converged.map(
                    x=>x?'ναι':'όχι'
                ).join('/')
            )
        );

        for(const group of g.communities){

            const card=E(
                'details',null,'ux03b-community'
            );

            card.append(E(
                'summary',group.length+' οντότητες'
            ));

            for(const id of group){

                const n=nodes.get(id);

                const b=B(

                    n.label+(n.member?' · ρητό μέλος':''),

                    ()=>move({

                        entity:id,

                        page:'entity',

                        offset:0,

                        collection:'system:'+g.members.join('|')
                    })
                );

                b.dataset.nodeId=id;

                card.append(b);
            }

            box.append(card);
        }
    }

    const index=g.edges.findIndex(

        e=>e.claims.some(
            r=>r.id===s.selected
        )
    );

    const key=g.fingerprint+'|'+(s.selected||'');

    const max=Math.max(
        0,Math.ceil(g.edges.length/20)-1
    );

    const page=Math.min(

        max,

        ux03bPages.get(key)??

            Math.max(0,Math.floor(index/20))
    );

    const list=E(
        'section',null,'ux03b-edges'
    );

    list.append(E(
        'h4','Καταχωρίσεις συστήματος'
    ));

    for(const e of g.edges.slice(
        page*20,(page+1)*20
    )){

        const card=E(
            'details',null,'ux03b-pair'
        );

        card.dataset.pair=JSON.stringify([
            e.a,e.b
        ]);

        card.open=e.claims.some(
            r=>r.id===s.selected
        );

        card.append(E(

            'summary',

            nodes.get(e.a).label+' / '+

            nodes.get(e.b).label+' · '+

            e.claims.length+

            (e.internal?' · εσωτερικό':'')
        ));

        for(const r of e.claims){

            const row=E(
                'div',null,'ux03b-evidence'
            );

            const b=B(

                nodes.get(r.subject).label+' → '+

                nodes.get(r.object).label+' · '+

                r.predicate+' · '+r.decision,

                ()=>select(r),

                'ux03b-claim'
            );

            b.dataset.claimId=r.id;

            b.setAttribute(

                'aria-pressed',

                String(s.selected===r.id)
            );

            row.append(b);

            if(r.pk!=null){

                row.append(B(
                    'Αρχική εγγραφή',
                    ()=>detail(r.pk)
                ));
            }

            card.append(row);
        }

        list.append(card);
    }

    const turn=i=>{

        ux03bPages.set(key,i);

        return render();
    };

    const prev=B(
        '← Ζεύγη',()=>turn(page-1)
    );

    const next=B(
        'Ζεύγη →',()=>turn(page+1)
    );

    prev.disabled=page===0;

    next.disabled=page===max;

    list.append(

        prev,

        E('span',` ${page+1}/${max+1} `),

        next
    );

    box.append(list);
 }

 function ux03Canvas(d,s){

    const c=d.canvas;

    const box=E('section',null,'ux03-canvas');

    box.dataset.fingerprint=c.fingerprint;

    const select=r=>{

        S.scope({offset:r.offset});

        S.claim(r.id);

        return render();
    };

    const title=r=>
        r.predicate+' · '+
        (r.date??'Άγνωστη ημερομηνία')+
        (r.end_date?' – '+r.end_date:'')+
        ' · '+r.decision+
        (r.status?' · '+r.status:'');

    const types=[
        'family','ownership','roles',
        'finance','institutions',
        'biography','other'
    ];

    const colors=[
        '#875c73','#185a4c','#506b98',
        '#ab763b','#6c7253','#7b6350',
        '#52645d'
    ];

    const levelNames=[
        'Επισκόπηση',
        'Γράφος',
        'Μήτρα',
        'Χρονολόγιο',
        'Σύστημα',
        'Κοινότητες'
    ];

    const nav=E('div',null,'ux03-nav');

    for(let i=0;i<levelNames.length;i++){

        const b=B(
            levelNames[i],
            ()=>move({level:i})
        );

        b.dataset.level=String(i);

        b.setAttribute(
            'aria-pressed',
            String(s.level===i)
        );

        nav.append(b);
    }

    box.append(

        E('h3','Atlas Canvas · '+d.node.label),

        nav,

        E('p',

            c.peer_total+' γείτονες · '+

            c.claim_total+' επιλέξιμοι ισχυρισμοί. '+

            c.omitted_peers+' γείτονες εκτός ορίου.'),

        E('small',

            'Ακμές καταχωρίσεων, όχι επιβεβαιωμένα γεγονότα. '+

            'Βέλος = υποκείμενο προς αντικείμενο, '+

            'όχι κατ’ ανάγκη ροή χρήματος ή έλεγχος.')
    );

    if(s.level>=4){
        ux03bRender(box,d,s);
        body.append(box);
        return;
    }

    const key=JSON.stringify([
        s.world,s.entity,s.year,s.facet,s.selected
    ]);

    const size=12;

    const max=Math.max(
        0,Math.ceil(c.groups.length/size)-1
    );

    const found=c.groups.findIndex(
        g=>g.claims.some(r=>r.id===s.selected)
    );

    const page=Math.min(
        max,
        ux03Pages.get(key)??
            Math.max(0,Math.floor(found/size))
    );

    const groups=c.groups.slice(
        page*size,(page+1)*size
    );

    const change=p=>{

        ux03Pages.set(key,p);

        return render();
    };

    const prev=B(
        '← Γείτονες',
        ()=>change(page-1)
    );

    const next=B(
        'Γείτονες →',
        ()=>change(page+1)
    );

    prev.disabled=page===0;

    next.disabled=page===max;

    box.append(
        prev,
        E('span',' '+(page+1)+' / '+(max+1)+' '),
        next
    );

    const batch=(parent,rs,fn)=>{

        parent.dataset.claimIds=JSON.stringify(
            rs.map(r=>r.id)
        );

        if(rs.some(r=>r.id===s.selected))
            parent.classList.add('ux03-selected');

        fn(parent);
    };

    const bins=(rs,f)=>{

        const m=new Map();

        for(const r of rs){

            const k=f(r);

            if(!m.has(k))m.set(k,[]);

            m.get(k).push(r);
        }

        return m;
    };

    const col=r=>r.category+'|'+r.direction;

    const color=r=>
        colors[types.indexOf(r.category)]||colors[6];

    const svg=(tag,attrs={},text=null)=>{

        const e=document.createElementNS(
            'http://www.w3.org/2000/svg',tag
        );

        for(const [k,v] of Object.entries(attrs))
            e.setAttribute(k,String(v));

        if(text!==null)e.textContent=String(text);

        return e;
    };

    const activate=(el,rs)=>batch(el,rs,g=>{

        g.setAttribute('role','button');

        g.setAttribute('tabindex','0');

        g.setAttribute(

            'aria-label',

            rs.map(title).slice(0,3).join('; ')+

            ' · '+rs.length+' ισχυρισμοί'
        );

        g.addEventListener(
            'click',
            ()=>select(
                rs.find(r=>r.id===s.selected)||rs[0]
            )
        );

        g.addEventListener('keydown',e=>{

            if(e.key==='Enter'||e.key===' '){

                e.preventDefault();

                g.dispatchEvent(new Event('click'));
            }
        });
    });

    const graphic=()=>{

        const wrap=E('div',null,'ux03-scroll');

        const v=svg('svg',{

            viewBox:'0 0 1000 620',

            class:'ux03-svg',

            role:'group',

            'aria-label':levelNames[s.level]
        });

        wrap.append(v);

        box.append(wrap);

        return v;
    };

    if(s.level===1){

        const v=graphic();

        const defs=svg('defs');

        for(let i=0;i<types.length;i++){

            const marker=svg('marker',{

                id:'ux03-arrow-'+i,

                viewBox:'0 0 10 10',

                refX:9,

                refY:5,

                markerWidth:6,

                markerHeight:6,

                orient:'auto'
            });

            marker.append(svg('path',{

                d:'M0 0 L10 5 L0 10 Z',

                fill:colors[i]
            }));

            defs.append(marker);
        }

        v.append(defs);

        groups.forEach((g,i)=>{

            const left=i%2===0;

            const x=left?220:780;

            const y=60+Math.floor(i/2)*98;

            const bundles=Array.from(
                bins(g.claims,col).values()
            );

            bundles.forEach((rs,j)=>{

                const off=(
                    j-(bundles.length-1)/2
                )*5;

                const start=[
                    500+(left?-70:70),
                    310+off
                ];

                const end=[
                    x+(left?24:-24),
                    y+off
                ];

                const [a,b]=rs[0].direction==='out'
                    ?[start,end]:[end,start];

                const t=svg(
                    'g',{class:'ux03-edge'}
                );

                const path=
                    `M${a[0]} ${a[1]} Q500 ${y+off} ${b[0]} ${b[1]}`;

                t.append(

                    svg('path',{

                        d:path,

                        fill:'none',

                        stroke:'transparent',

                        'stroke-width':15
                    }),

                    svg('path',{

                        d:path,

                        fill:'none',

                        stroke:color(rs[0]),

                        'stroke-width':2,

                        'stroke-dasharray':
                            rs.every(
                                r=>r.decision==='accepted'
                            )?'none':'6 3',

                        'marker-end':

                            'url(#ux03-arrow-'+

                            Math.max(
                                0,
                                types.indexOf(rs[0].category)
                            )+')'
                    }),

                    svg('title',{},
                        cats[rs[0].category]+
                        ' · '+rs[0].direction+
                        ' · '+rs.length)
                );

                activate(t,rs);

                v.append(t);
            });

            v.append(

                svg('circle',{

                    cx:x,cy:y,r:19,

                    fill:'#fffefa',

                    stroke:'#185a4c',

                    'stroke-width':2
                }),

                svg('text',{

                    x:left?10:805,

                    y:y-4,

                    'font-size':15

                },g.node.label.slice(0,23)),

                svg('text',{

                    x:left?10:805,

                    y:y+15,

                    'font-size':12,

                    fill:'#52645d'

                },g.claims.length+' καταχωρίσεις')
            );
        });

        v.append(

            svg('rect',{

                x:430,y:286,

                width:140,height:48,

                rx:9,

                fill:'#185a4c'
            }),

            svg('text',{

                x:500,y:315,

                'text-anchor':'middle',

                fill:'white',

                'font-size':15

            },d.node.label.slice(0,18))
        );

        const legend=E(
            'div',null,'ux03-legend'
        );

        for(const [i,t] of types.entries()){

            const l=E('span',cats[t]);

            l.style.borderLeft=
                '5px solid '+colors[i];

            legend.append(l);
        }

        box.append(

            legend,

            E('small',

                'Διακεκομμένη ακμή: περιλαμβάνει '+

                'μη αποδεκτούς ακόμη ισχυρισμούς.')
        );

    }else if(s.level===2){

        const columns=types.flatMap(
            t=>['in','out'].map(
                dir=>t+'|'+dir
            )
        ).filter(
            k=>groups.some(
                g=>g.claims.some(r=>col(r)===k)
            )
        );

        const wrap=E(
            'div',null,'ux03-scroll'
        );

        const table=E(
            'table',null,'ux03-matrix'
        );

        const head=E('tr');

        head.append(E('th','Οντότητα'));

        for(const k of columns){

            const [t,dir]=k.split('|');

            head.append(E(

                'th',

                cats[t]+
                (dir==='in'?' → κέντρο':' κέντρο →')
            ));
        }

        table.append(head);

        for(const g of groups){

            const tr=E('tr');

            tr.append(E('th',g.node.label));

            for(const k of columns){

                const td=E('td');

                const rs=g.claims.filter(
                    r=>col(r)===k
                );

                if(rs.length){

                    const b=B(

                        rs.length,

                        ()=>select(
                            rs.find(
                                r=>r.id===s.selected
                            )||rs[0]
                        )
                    );

                    batch(b,rs,()=>{});

                    td.append(b);

                }else{

                    td.append(E('span','—'));
                }

                tr.append(td);
            }

            table.append(tr);
        }

        wrap.append(table);

        box.append(

            wrap,

            E('small',

                '— : δεν υπάρχει επιλέξιμη καταχώριση '+

                'στο συγκεκριμένο κελί· όχι ιστορικό μηδέν.')
        );

    }else if(s.level===3){

        const v=graphic();

        const years=groups.flatMap(
            g=>g.claims.map(
                r=>r.year
            ).filter(Number.isInteger)
        );

        const lo=years.length?Math.min(...years):0;

        const hi=years.length?Math.max(...years):0;

        const pos=y=>Number.isInteger(y)

            ?(hi===lo?550:250+620*(y-lo)/(hi-lo))

            :945;

        v.append(

            svg('text',{x:250,y:28},

                years.length?lo:'Χωρίς χρονολογία'),

            svg('text',{

                x:870,y:28,

                'text-anchor':'end'

            },years.length?hi:''),

            svg('text',{

                x:945,y:28,

                'text-anchor':'middle',

                'font-size':12

            },'Άγνωστο')
        );

        groups.forEach((g,i)=>{

            const y=65+i*44;

            v.append(

                svg('text',{

                    x:8,y:y+4,

                    'font-size':14

                },g.node.label.slice(0,29)),

                svg('line',{

                    x1:240,y1:y,

                    x2:970,y2:y,

                    stroke:'#d6ded5'
                })
            );

            for(const rs of bins(

                g.claims,

                r=>r.year??'unknown'

            ).values()){

                const x=pos(rs[0].year);

                const n=svg(
                    'g',{class:'ux03-edge'}
                );

                n.append(

                    svg('circle',{

                        cx:x,cy:y,r:9,

                        fill:'#fffefa',

                        stroke:'#185a4c',

                        'stroke-width':2
                    }),

                    svg('text',{

                        x,y:y-13,

                        'text-anchor':'middle',

                        'font-size':12

                    },rs.length),

                    svg('title',{},
                        rs.map(title).slice(0,5).join('\n'))
                );

                activate(n,rs);

                v.append(n);
            }
        });

        box.append(E(

            'small',

            'Σημεία στο καταχωρισμένο αρχικό έτος· '+

            'δεν υποδηλώνουν διάρκεια. '+

            'Ακριβής ημερομηνία και δηλωμένη λήξη '+

            'στις καταχωρίσεις.'
        ));

    }else{

        box.append(E(

            'p',

            'Οι ίδιοι γείτονες παρουσιάζονται παρακάτω. '+

            'Επίλεξε γράφο, μήτρα ή χρονολόγιο.'
        ));
    }

    const list=E(
        'section',null,'ux03-claims'
    );

    for(const g of groups){

        const item=E('details');

        item.open=g.claims.some(
            r=>r.id===s.selected
        );

        item.append(

            E('summary',
                g.node.label+' · '+g.claims.length),

            B('Προφίλ οντότητας',
                ()=>choose(g.node))
        );

        for(const r of g.claims){

            const b=B(

                (cats[r.category]||r.category)+

                ' · '+title(r),

                ()=>select(r),

                'ux03-claim'
            );

            b.dataset.claimId=r.id;

            b.setAttribute(
                'aria-pressed',
                String(s.selected===r.id)
            );

            item.append(b);
        }

        list.append(item);
    }

    box.append(list);

    if(!groups.length){

        box.append(E(

            'p',

            'Δεν βρέθηκαν επιλέξιμες άμεσες '+

            'σχέσεις στο εύρος.'
        ));
    }

    if(
        s.selected&&!groups.some(
            g=>g.claims.some(
                r=>r.id===s.selected
            )
        )
    ){

        box.append(E(

            'p',

            'Ο επιλεγμένος ισχυρισμός παραμένει '+

            'στον επιθεωρητή, αλλά δεν ανήκει '+

            'στο τρέχον δείγμα σχέσεων.'
        ));
    }

    const rest=E('details');

    rest.append(E(

        'summary',

        'Καταχωρίσεις τρέχουσας σελίδας '+

        '(και τιμές χωρίς ακμή)'
    ));

    for(const r of d.rows)
        rest.append(selectButton(r));

    box.append(rest);

    body.append(box);
 }




 const ux04Peers=new Map();
 const ux04Snapshot=new Map();

 function ux04Desk(d,s){

    const model=d.desk;

    const box=E('section',null,'ux04-desk');

    box.dataset.fingerprint=model.fingerprint;

    box.append(

        E('h3','Ερευνητικό γραφείο'),

        E('p',
            'Διάγραμμα · Πίνακας · Τεκμήριο')
    );

    const go=r=>{

        S.scope({offset:r.offset});

        S.claim(r.id);

        return render();
    };

    function groupSelect(rs){

        return go(
            rs.find(r=>r.id===s.selected)||rs[0]
        );
    }

    function bar(label,value,width,rs,cls){

        const row=E('div',null,'ux04-bar-row');

        const b=B(
            label+' · '+value,
            ()=>groupSelect(rs),
            cls
        );

        b.dataset.claimIds=JSON.stringify(
            rs.map(r=>r.id)
        );

        b.setAttribute(
            'aria-pressed',
            String(rs.some(r=>r.id===s.selected))
        );

        const track=E('div',null,'ux04-track');

        const fill=E('span');

        fill.style.width=
            Math.max(0,Math.min(100,width))+'%';

        track.append(fill);

        row.append(b,track);

        return row;
    }

    const coverage=E(
        'section',null,'ux04-panel'
    );

    coverage.append(

        E('h4',
            'Κατανομή ιστορικών καταχωρίσεων'),

        E('small',

            'Πλήρες επιλεγμένο εύρος: '+

            model.claim_total+

            ' ισχυρισμοί. Οι αριθμοί μετρούν '+

            'καταχωρίσεις, όχι ιστορική ισχύ ή επιρροή.')
    );

    const maximum=Math.max(
        1,...model.bins.map(x=>x.count)
    );

    for(const g of model.bins){

        coverage.append(bar(

            cats[g.category]||g.category,

            g.count,

            100*g.count/maximum,

            g.claims,

            'ux04-count-bar'
        ));
    }

    const table=E(
        'table',null,'ux01-table ux04-count-table'
    );

    for(const g of model.bins){

        const tr=E('tr');

        const td=E('td');

        const b=B(

            g.count+' καταχωρίσεις',

            ()=>groupSelect(g.claims),

            'ux04-count-cell'
        );

        b.dataset.claimIds=JSON.stringify(
            g.claims.map(r=>r.id)
        );

        td.append(b);

        tr.append(
            E('th',cats[g.category]||g.category),
            td
        );

        table.append(tr);
    }

    coverage.append(table);

    if(!model.bins.length)
        coverage.append(
            E('p','Δεν βρέθηκαν καταχωρίσεις.')
        );

    box.append(coverage);

    const ownership=E(
        'section',null,'ux04-panel'
    );

    ownership.append(
        E('h4','Αναφερόμενη μετοχική σύνθεση')
    );

    const snapshots=model.ownership_snapshots;

    if(!snapshots.length){

        ownership.append(E(

            'p',

            'Δεν υπάρχει κατάλληλο μετοχικό στιγμιότυπο '+

            'στο επιλεγμένο εύρος. '+

            'Δεν υποτίθεται μηδενική ιδιοκτησία.'
        ));

    }else{

        const key=JSON.stringify([
            s.world,s.entity,s.year,s.facet
        ]);

        const selectedIndex=snapshots.findIndex(

            x=>x.owners.some(

                g=>g.claims.some(
                    r=>r.id===s.selected
                )
            )
        );

        const index=Math.min(

            snapshots.length-1,

            selectedIndex>=0
                ?selectedIndex
                :(ux04Snapshot.get(key)||0)
        );

        const snapshot=snapshots[index];

        const pick=options(

            snapshots.map((x,i)=>[

                String(i),

                x.day+' · '+x.locator
            ]),

            'Μετοχικό στιγμιότυπο'
        );

        pick.className='ux04-snapshot';

        pick.value=String(index);

        pick.onchange=()=>{

            ux04Snapshot.set(
                key,Number(pick.value)
            );

            S.claim(null);

            render();
        };

        ownership.append(

            pick,

            E('p',

                'Αναφερόμενο υποσύνολο: '+

                snapshot.subtotal_bps/100+'%'),

            E('small',

                'Μία ημερομηνία, μία πηγή και '+

                'μία καταχωρισμένη βάση ποσοστών. '+

                'Η πληρότητα δεν έχει πιστοποιηθεί.'),

            E('small',snapshot.basis),

            E('small',snapshot.locator)
        );

        if(snapshot.url)
            ownership.append(urlLink(snapshot.url));

        for(const g of snapshot.owners){

            ownership.append(bar(

                g.label,

                g.bps/100+'%',

                g.bps/100,

                g.claims,

                'ux04-share-bar'
            ));
        }

        const t=E(
            'table',null,'ux01-table ux04-share-table'
        );

        for(const g of snapshot.owners){

            const tr=E('tr');

            const cell=E('td');

            const b=B(

                g.bps/100+'%',

                ()=>groupSelect(g.claims),

                'ux04-share-cell'
            );

            b.dataset.claimIds=JSON.stringify(
                g.claims.map(r=>r.id)
            );

            cell.append(b);

            tr.append(E('th',g.label),cell);

            t.append(tr);
        }

        ownership.append(t);
    }

    box.append(ownership);

    ux06bAnalysis(box,d,s);
    h50Panel(box,d,s);
    h53Panel(box,d,s);
    h54Panel(box,d,s);
    h55Panel(box,d,s);
    h67Panel(box,d,s);
    h60Panel(box,d,s);
    h61Panel(box,d,s);
    h62Panel(box,d,s);
    h63Panel(box,d,s);
    h64Panel(box,d,s);
    h65Panel(box,d,s);
    h65Institution(box,d,s);
    h66Panel(box,d,s);
    ui87Arrange(box,d,s);
    h51Panel(box,d,s);
    ux04Comparison(box,d,s);

    body.append(

        box,

        E('h3','Αναλυτικές καταχωρίσεις'),

        E('small',
            'Ο πίνακας που ακολουθεί δείχνει '+

            '25 ισχυρισμούς ανά σελίδα. '+

            'Τα διαγράμματα καλύπτουν το δηλωμένο εύρος.')
    );
 }

 function ux04Comparison(host,d,s){

    const box=E(
        'section',null,'ux04-panel ux04-comparison'
    );

    box.append(

        E('h4','Σύγκριση δύο οντοτήτων'),

        E('p',

            'Κοινό χρονικό εύρος: '+

            (s.year||'όλες οι χρονολογίες')+'. '+

            'Κάθε μέγεθος διατηρεί τη δική του '+

            'ημερομηνία, μονάδα και περίμετρο.')
    );

    const input=E('input');

    input.placeholder='Δεύτερη οντότητα';

    input.className='ux04-peer-query';

    input.setAttribute(
        'aria-label','Αναζήτηση δεύτερης οντότητας'
    );

    const matches=E('div',null,'ux04-peer-results');

    const output=E('div',null,'ux04-comparison-output');

    let searchTicket=0;

    const live=()=>box.isConnected&&dialog.open;

    async function search(){

        const q=input.value.trim();

        const token=++searchTicket;

        if(!q)return;

        const found=await req({
            mode:'search',q
        });

        if(!live()||token!==searchTicket)return;

        matches.replaceChildren();

        for(const n of found.rows.filter(
            n=>n.id!==s.entity
        )){

            const b=B(

                n.label+' · '+n.kind,

                ()=>{

                    ux04Peers.set(s.world,n.id);

                    return render();
                },

                'ux04-peer'
            );

            b.dataset.entityId=n.id;

            matches.append(b);
        }

        if(!matches.children.length)
            matches.append(
                E('p','Δεν βρέθηκε δεύτερη οντότητα.')
            );
    }

    box.append(

        input,

        B(
            'Αναζήτηση για σύγκριση',
            search,
            'ux04-peer-search'
        ),

        matches,

        output
    );

    host.append(box);

    const peer=ux04Peers.get(s.world);

    if(!peer||peer===s.entity)return;

    const clear=B(

        'Κατάργηση σύγκρισης',

        ()=>{

            ux04Peers.delete(s.world);

            return render();
        }
    );

    box.append(clear);

    async function compare(){

        output.replaceChildren(
            E('p','Ανάκτηση συγκριτικών δεδομένων…')
        );

        try{

            const v=await req({

                mode:'ux04_compare',

                id:s.entity,

                other:peer,

                year:s.year
            });

            if(!live())return;

            output.replaceChildren(

                E('h4',v.a.label+' / '+v.b.label),

                E('p',

                    'Κοινή χρονολογία έρευνας: '+

                    (v.year||'όλες οι χρονολογίες')),

                E('small',

                    'Η οικονομική σύγκριση δεν εφαρμόζει '+

                    'το θεματικό φίλτρο του πίνακα.')
            );

            const names={

                assets:'Ενεργητικό',

                equity:'Ίδια κεφάλαια',

                disbursements:'Ετήσιες εκταμιεύσεις',

                capital:'Ονομαστικό κεφάλαιο'
            };

            function cell(x,n,other){

                const td=E('td');

                if(!x){

                    td.append(
                        E('p','Άγνωστο')
                    );

                    return td;
                }

                const r=x.record;

                td.append(

                    E('strong',
                        x.value??'Μη υπολογίσιμο'),

                    E('small',r.day),

                    E('small',
                        r.scope.unit||'Άγνωστη μονάδα'),

                    E('small',
                        r.scope.currency||'Άγνωστο νόμισμα'),

                    E('small',
                        r.scope.perimeter||'Άγνωστη περίμετρος'),

                    E('small',r.decision),

                    B(

                        'Τεκμήριο',

                        ()=>{

                            ux04Peers.set(
                                s.world,other.id
                            );

                            S.scope({

                                entity:n.id,

                                page:'entity',

                                facet:x.category,

                                offset:x.offset
                            });

                            S.claim(r.id);

                            return render();
                        }
                    )
                );

                return td;
            }

            const wrap=E('div',null,'ux01-scroll');

            const table=E(
                'table',null,'ux04-compare-table'
            );

            const head=E('tr');

            for(const title of [
                'Μέγεθος',
                v.a.label,
                v.b.label,
                'Συμβατότητα'
            ]){

                head.append(E('th',title));
            }

            table.append(head);

            const reasons={

                missing_observation:
                    'Λείπει παρατήρηση',

                different_metric:
                    'Διαφορετικό μέγεθος',

                different_date:
                    'Διαφορετική ημερομηνία',

                different_original_definition:
                    'Διαφορετικός αρχικός ορισμός',

                different_value_field:
                    'Διαφορετικό πεδίο τιμής',

                additional_endpoint_scope:
                    'Πρόσθετη οντότητα στην περίμετρο',

                different_dimensions:
                    'Διαφορετικές διαστάσεις',

                incomplete_dimensions:
                    'Ελλιπείς διαστάσεις',

                blocked_or_conflicting:
                    'Αμφισβητούμενη ή αντικρουόμενη τιμή',

                missing_numeric_value:
                    'Απουσία αριθμητικής τιμής'
            };

            for(const m of v.metrics){

                const tr=E('tr');

                const state=E('td');

                state.dataset.comparable=String(
                    m.comparison.comparable
                );

                if(m.comparison.comparable){

                    state.append(

                        E('strong',
                            'Συμβατό στο μοντέλο'),

                        E('p',

                            'Β − Α: '+

                            m.comparison.delta+' '+

                            m.a.record.scope.unit)
                    );

                }else{

                    state.append(
                        E('strong','Μη συγκρίσιμο')
                    );

                    for(const reason of m.comparison.reasons)
                        state.append(
                            E('small',reasons[reason]||reason)
                        );
                }

                tr.append(

                    E('th',names[m.key]||m.key),

                    cell(m.a,v.a,v.b),

                    cell(m.b,v.b,v.a),

                    state
                );

                table.append(tr);
            }

            wrap.append(table);

            output.append(

                wrap,

                E('p',

                    v.comparable_metrics+

                    ' από 4 μεγέθη συμβατά στο μοντέλο.'),

                E('small',

                    'Δεν πραγματοποιείται μετατροπή νομισμάτων, '+

                    'άθροιση ασύμβατων τιμών ή συμπλήρωση '+

                    'αγνώστων με μηδενικά.'),

                E('small',
                    'SHA-256: '+v.fingerprint)
            );

            box.dataset.fingerprint=v.fingerprint;

            box.dataset.ready='true';

        }catch(e){

            if(live())
                output.replaceChildren(
                    E('p',String(e.message||e))
                );
        }
    }

    compare();
 }




/* ATLAS TB150 UX-06B SCIENTIFIC INTEGRATION */

const ux06bCache=new Map();

function ux06bScope(s){

    return JSON.stringify([

        s.world,

        s.entity,

        s.year,

        s.facet,

        s.collection
    ]);
}

function ux06bArgs(s,o){

    if(

        s.world!=='historical'

        ||!s.entity

        ||![
            '',
            'family',
            'ownership',
            'roles',
            'finance',
            'institutions',
            'other'
        ].includes(s.facet)

    )throw Error('Μη υποστηριζόμενο ερευνητικό εύρος');

    const q=o.q.trim(),other=o.other.trim();

    if(

        !q

        ||q.length>120

        ||!/[\p{L}\p{N}]/u.test(q)

        ||other.length>120

        ||(other&&!/[\p{L}\p{N}]/u.test(other))

    )throw Error('Μη έγκυρη φράση αναζήτησης');

    if(

        !['1','2'].includes(o.radius)

        ||!['','accepted'].includes(o.review)

    )throw Error('Μη έγκυρες παράμετροι');

    return {

        mode:'integrated_discovery',

        id:s.entity,

        when:s.year,

        layer:s.facet,

        review:o.review,

        radius:o.radius,

        q,

        other
    };
}

function ux06bMatches(v,p){

    const d=v?.manifest?.definition;

    return !!d

        &&['id','when','layer','review','q','other']

        .every(k=>d[k]===p[k])

        &&String(d.radius)===p.radius;
}

function ux06bDownload(v){

    const file=new Blob(

        [JSON.stringify(v,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(file);

    const a=E('a');

    a.href=url;

    a.download=

        'atlas-analysis-'+

        v.fingerprint.slice(0,16)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
}

function ux06bAnalysis(host,d,s){

    const box=E(

        'details',

        null,

        'ux06b-analysis'
    );

    box.append(

        E('summary',
            'Διερεύνησε το ιστορικό πλαίσιο'),

        E('p',

            'Πέντε επιστημονικές αναλύσεις πάνω στην ίδια '+

            'οντότητα, χωρίς αλλαγή της ενεργής έρευνας.')
    );

    host.append(box);

    if(s.facet==='biography'){

        box.append(E(

            'p',

            'Η ολοκληρωμένη δικτυακή ανάλυση δεν '+

            'υποστηρίζει ακόμη ειδικό βιογραφικό φίλτρο. '+

            'Επίλεξε άλλη θεματική.'
        ));

        return;
    }

    const key=ux06bScope(s);

    if(!ux06bCache.has(key)){

        if(ux06bCache.size>=12){

            ux06bCache.delete(

                ux06bCache.keys().next().value
            );
        }

        ux06bCache.set(key,{

            q:d.node.label.slice(0,120),

            other:'',

            radius:'1',

            review:'',

            result:null,

            open:false
        });
    }

    const model=ux06bCache.get(key);

    box.open=model.open;

    box.addEventListener('toggle',()=>{

        model.open=box.open;
    });

    const phrase=E('input');

    phrase.className='ux06b-phrase';

    phrase.maxLength=120;

    phrase.value=model.q;

    phrase.setAttribute(
        'aria-label','Κύρια φράση τεκμηρίων'
    );

    const other=E('input');

    other.className='ux06b-other';

    other.maxLength=120;

    other.value=model.other;

    other.placeholder='Προαιρετική δεύτερη φράση';

    other.setAttribute(
        'aria-label','Δεύτερη φράση τεκμηρίων'
    );

    const radius=options([

        ['1','Άμεσο δίκτυο'],

        ['2','Δίκτυο δύο βημάτων']

    ],'Εύρος στατιστικού δικτύου');

    radius.className='ux06b-radius';

    radius.value=model.radius;

    const review=options([

        ['','Όλες οι επιλέξιμες καταγραφές'],

        ['accepted','Μόνο αποδεκτές καταγραφές']

    ],'Κατάσταση αξιολόγησης');

    review.value=model.review;

    review.className='ux06b-review';

    const progress=E(

        'p',null,'ux06b-progress'
    );

    progress.setAttribute('role','status');

    const output=E(

        'section',null,'ux06b-output'
    );

    output.setAttribute(
        'aria-label','Αποτελέσματα επιστημονικής έρευνας'
    );

    const controls=E(

        'div',null,'ux06b-controls'
    );

    controls.append(
        phrase,other,radius,review
    );

    let serial=0;

    function clear(){

        serial++;

        Object.assign(model,{

            q:phrase.value,

            other:other.value,

            radius:radius.value,

            review:review.value,

            result:null
        });

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        progress.textContent=

            'Οι παράμετροι άλλαξαν. '+

            'Απαιτείται νέος υπολογισμός.';
    }

    phrase.addEventListener('input',clear);

    other.addEventListener('input',clear);

    radius.addEventListener('change',clear);

    review.addEventListener('change',clear);

    function show(v){

        output.replaceChildren();

        const m=v.engines;

        output.append(

            E('h4','Αποτελέσματα διερεύνησης'),

            E('p',

                v.consistent

                ?'Οι εσωτερικοί έλεγχοι συμφωνίας πέρασαν.'

                :'Εντοπίστηκε ασυμφωνία μεταξύ αναλύσεων.'),

            E('small',

                'Η εσωτερική συμφωνία δεν αποτελεί '+

                'πιστοποίηση ιστορικής αλήθειας.')
        );

        const summaries=[

            [
                'structure',

                'Δομή δικτύου',

                m.structure.a.direct_total+

                    ' άμεσες συνδέσεις · '+

                m.structure.a.candidate_total+

                    ' υποψήφιες έμμεσες συνδέσεις'
            ],

            [
                'temporal',

                'Χρονικές σχέσεις',

                m.temporal.path_total+

                    ' διαδρομές προς χρονική αξιολόγηση'
            ],

            [
                'economy',

                'Οικονομικές σχέσεις',

                m.economy.totals.equity_claims_adjacent+

                    ' επιλέξιμες μετοχικές καταγραφές'
            ],

            [
                'statistics',

                'Στατιστική δικτύου',

                m.statistics.metrics.nodes+

                    ' κόμβοι · '+

                m.statistics.metrics.edges+' ακμές'
            ],

            [
                'evidence',

                'Πρωτογενή τεκμήρια',

                m.evidence.summary.matches+

                    ' σελίδες που αντιστοιχούν στην αναζήτηση'
            ]
        ];

        for(const [id,title,value] of summaries){

            const section=E(

                'section',null,'ux06b-engine'
            );

            section.dataset.engine=id;

            section.append(

                E('h4',title),

                E('p',value)
            );

            if(id==='evidence'){

                section.append(E(

                    'small',

                    'Η αναζήτηση PDF δεν περιορίζεται από '+

                    'το έτος ή τη θεματική του δικτύου.'
                ));

                for(const r of m.evidence.rows){

                    const b=B(

                        'Σελίδα '+r.page+' · '+r.snippet,

                        ()=>{

                            if(

                                ux06bScope(S.get())!==key

                            )throw Error(

                                'Το ερευνητικό εύρος άλλαξε'
                            );

                            S.raw({

                                ...r,

                                definition:m.evidence.definition,

                                entityLabel:d.node.label
                            });

                            return render();
                        },

                        'ux06b-source'
                    );

                    b.dataset.sha256=r.sha256;

                    b.dataset.page=String(r.page);

                    b.dataset.bodyHash=r.body_hash;

                    section.append(b);
                }
            }

            const details=E('details');

            details.append(

                E('summary',

                    'Ακριβές αποτέλεσμα μηχανής')
            );

            details.addEventListener('toggle',()=>{

                if(details.open&&details.children.length===1){

                    details.append(

                        E('pre',

                            JSON.stringify(m[id],null,2))
                    );
                }
            });

            section.append(details);

            output.append(section);
        }

        const limitations=E('details');

        limitations.append(

            E('summary',

                'Μεθοδολογικά όρια και έλεγχοι')
        );

        for(const [name,passed] of Object.entries(

            v.manifest.checks
        )){

            limitations.append(E(

                'p',

                name+' · '+(passed?'PASS':'FAIL')
            ));
        }

        for(const text of v.manifest.limitations){

            limitations.append(E('p',text));
        }

        output.append(

            limitations,

            E('small',

                'Η οικονομική ανάλυση χρησιμοποιεί '+

                'το έτος αλλά όχι το θεματικό φίλτρο. '+

                'Το δίκτυο υπολογίζεται γύρω από τη '+

                'συγκεκριμένη οντότητα και όχι από '+

                'όλα τα μέλη του συστήματος.'),

            E('small',

                'Αποτύπωμα ανάλυσης: '+v.fingerprint),

            B(

                'Εξαγωγή αναπαραγώγιμης ανάλυσης',

                ()=>ux06bDownload(v),

                'ux06b-export'
            )
        );

        box.dataset.fingerprint=v.fingerprint;

        box.dataset.ready='true';

        progress.textContent=

            'Η ανάλυση ολοκληρώθηκε.';
    }

    async function run(){

        const p=ux06bArgs(s,{

            q:phrase.value,

            other:other.value,

            radius:radius.value,

            review:review.value
        });

        const current=++serial;

        const live=()=>

            dialog.open

            &&box.isConnected

            &&ux06bScope(S.get())===key

            &&serial===current;

        Object.assign(model,{

            q:p.q,

            other:p.other,

            radius:p.radius,

            review:p.review,

            result:null
        });

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        progress.textContent=

            'Υπολογισμός επιστημονικών αναλύσεων…';

        try{

            const v=await req(p);

            if(!live())return;

            if(!ux06bMatches(v,p)){

                throw Error(

                    'Το αποτέλεσμα δεν αντιστοιχεί '+

                    'στις παραμέτρους της έρευνας.'
                );
            }

            model.result=v;

            show(v);

        }catch(e){

            if(live()){

                progress.textContent=

                    String(e.message||e);
            }
        }
    }

    controls.append(B(

        'Εκτέλεση ολοκληρωμένης ανάλυσης',

        run,

        'ux06b-run'
    ));

    box.append(

        E('p',

            d.node.label+' · '+

            (s.year||'Όλο το χρονικό εύρος')+' · '+

            (cats[s.facet]||'Όλες οι θεματικές')),

        controls,

        progress,

        output
    );

    if(model.result)show(model.result);
}




/* ATLAS 5.0A KNOWLEDGE SYNTHESIS */

function h50Canonical(v){

    if(Array.isArray(v))
        return v.map(h50Canonical);

    if(v&&typeof v==='object')
        return Object.fromEntries(

            Object.keys(v).sort().map(
                k=>[k,h50Canonical(v[k])]
            )
        );

    return v;
}

async function h50Hash(v){

    const bytes=await crypto.subtle.digest(

        'SHA-256',

        new TextEncoder().encode(

            JSON.stringify(h50Canonical(v))
        )
    );

    return Array.from(

        new Uint8Array(bytes),

        b=>b.toString(16).padStart(2,'0')

    ).join('');
}

async function h50Build(scope,model,rows){

    const refs=model.bins.flatMap(

        g=>g.claims.map(
            r=>({...r,category:g.category})
        )
    );

    const map=new Map(rows.map(
        r=>[r.id,r]
    ));

    if(

        refs.length!==model.claim_total

        ||new Set(
            refs.map(r=>r.id)
        ).size!==refs.length

        ||map.size!==rows.length

        ||rows.length!==refs.length

    )throw Error('Incomplete or duplicate scope');

    const sections=[];

    for(const g of model.bins){

        const records=g.claims.map(ref=>{

            const r=map.get(ref.id);

            if(

                !r

                ||r.category!==g.category

                ||r.predicate!==ref.predicate

                ||r.date!==ref.date

                ||r.decision!==ref.decision

            )throw Error('Claim scope mismatch');

            return {

                ...r,

                offset:ref.offset
            };
        });

        const content={

            category:g.category,

            query_scope:scope,

            records,

            counts:{

                total:records.length,

                negative:records.filter(
                    r=>r.polarity===-1
                ).length,

                unreviewed:records.filter(
                    r=>r.decision==='unreviewed'
                ).length,

                missing_locator:records.filter(
                    r=>!r.locator
                ).length,

                indexed_page:records.filter(
                    r=>r.pages?.length
                ).length
            }
        };

        sections.push({

            ...content,

            fingerprint:await h50Hash(content)
        });
    }

    const content={

        method:'5.0A',

        scope,

        sections,

        source_scope_fingerprint:model.fingerprint,

        claim_total:rows.length,

        historical_verification:false,

        automatic_claim_creation:false,

        limitations:[

            'Recorded assertions, not a verified historical narrative.',

            'Indexed page references do not establish support.',

            'Cross-request snapshot is not transactional.',

            'Unrecorded claims are unknown, not absent.'
        ]
    };

    return {

        ...content,

        fingerprint:await h50Hash(content)
    };
}

const h50Cache=new Map();

function h50Scope(s){

    return {

        world:s.world,

        id:s.entity,

        year:s.year,

        category:s.facet
    };
}

function h50Download(v){

    const blob=new Blob(

        [JSON.stringify(v,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download=

        'atlas-synthesis-'+

        v.fingerprint.slice(0,16)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
}

function h50Panel(host,d,s){

    const scope=h50Scope(s);

    const key=JSON.stringify(scope);

    const box=E('details',null,'h50-synthesis');

    box.append(

        E('summary','Ιστορική σύνθεση'),

        E('p',

            'Δομημένος ιστορικός φάκελος · '+

            d.node.label
        ),

        E('small',

            'Οι καταχωρίσεις παρουσιάζονται με τις '+

            'πηγές τους. Δεν μετατρέπονται αυτόματα '+

            'σε επαληθευμένα ιστορικά γεγονότα.')
    );

    host.append(box);

    const message=E('p',null,'h50-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h50-output');

    let serial=0;

    function show(result,comparison){

        output.replaceChildren();

        box.dataset.fingerprint=result.fingerprint;

        box.dataset.claimTotal=String(
            result.claim_total
        );

        box.dataset.ready='true';

        output.append(

            E('h4','Δομημένη ιστορική σύνθεση'),

            E('p',

                result.claim_total+

                ' καταχωρίσεις · '+

                result.sections.length+

                ' θεματικές ενότητες'
            ),

            E('small',

                'Χρονικό εύρος: '+

                (scope.year||'Όλο')+

                ' · '+

                (cats[scope.category]||'Όλες οι θεματικές')
            )
        );

        if(comparison){

            const change=E('p',

                'Επανέλεγχος: '+

                comparison.unchanged+

                ' αμετάβλητες, '+

                comparison.changed+

                ' νέες ή τροποποιημένες και '+

                comparison.removed+

                ' αφαιρεθείσες ενότητες.',

                'h50-impact'
            );

            change.dataset.changed=String(
                comparison.changed
            );

            change.dataset.unchanged=String(
                comparison.unchanged
            );

            change.dataset.removed=String(
                comparison.removed
            );

            output.append(change);
        }

        for(const section of result.sections){

            const part=E(

                'details',

                null,

                'h50-section'
            );

            part.dataset.category=section.category;

            part.dataset.fingerprint=
                section.fingerprint;

            const c=section.counts;

            part.append(

                E('summary',

                    (cats[section.category]||

                    section.category)+

                    ' · '+c.total
                ),

                E('p',

                    'Μη αξιολογημένες: '+

                    c.unreviewed+

                    ' · Αρνητικές: '+c.negative+

                    ' · Χωρίς locator: '+

                    c.missing_locator
                ),

                E('p',

                    'Με ευρετηριασμένη σελίδα: '+

                    c.indexed_page
                )
            );

            for(const r of section.records){

                const article=E(

                    'article',

                    null,

                    'h50-record'
                );

                article.dataset.claimId=r.id;

                article.append(

                    E('strong',claimText(r)),

                    E('p',r.predicate),

                    E('small',describe(r)),

                    E('p',r.summary||r.literal||''),

                    E('small',

                        r.locator||

                        'Άγνωστος εντοπιστής'
                    )
                );

                if(r.polarity===-1){

                    article.append(E(

                        'strong',

                        'Αρνητικός ισχυρισμός'
                    ));
                }

                const b=B(

                    'Επιθεώρηση ακριβούς ισχυρισμού',

                    async()=>{

                        if(

                            JSON.stringify(
                                h50Scope(S.get())
                            )!==key

                        )throw Error(
                            'Το ερευνητικό εύρος άλλαξε.'
                        );

                        const check=await req({

                            mode:'ux02_context',

                            id:scope.id,

                            year:scope.year,

                            category:scope.category,

                            offset:r.offset
                        });

                        if(

                            !dialog.open

                            ||!box.isConnected

                            ||JSON.stringify(
                                h50Scope(S.get())
                            )!==key

                        )return;

                        if(!check.rows.some(
                            x=>x.id===r.id
                        ))throw Error(
                            'Η εγγραφή έχει μετακινηθεί.'
                        );

                        S.restoreClaim({

                            page:'entity',

                            entity:scope.id,

                            year:scope.year,

                            facet:scope.category,

                            offset:r.offset

                        },r.id);

                        return render();
                    },

                    'h50-claim'
                );

                b.dataset.claimId=r.id;

                article.append(b);

                if(r.url)
                    article.append(urlLink(r.url));

                for(const p of r.pages||[])
                    article.append(pageButton(p));

                part.append(article);
            }

            output.append(part);
        }

        const gaps=E(
            'section',null,'h50-gaps'
        );

        gaps.append(E('h4','Όρια τεκμηρίωσης'));

        if(!result.claim_total){

            gaps.append(E(

                'p',

                'Δεν βρέθηκαν καταχωρίσεις. '+

                'Δεν τεκμηριώνεται ιστορική απουσία.'
            ));
        }

        for(const text of [

            'Η ιστορική ακρίβεια δεν έχει πιστοποιηθεί.',

            'Οι πολλαπλές αναφορές δεν θεωρούνται ανεξάρτητες αποδείξεις.',

            'Η σύνθεση δεν αποτελεί αιτιώδη ιστορική ερμηνεία.',

            'Οι πολλαπλές ανακτήσεις δεν αποτελούν ενιαία συναλλαγή βάσης.',

            'Δεν έχει γίνει ακόμη αυτόματη ανίχνευση αντιφάσεων.'

        ])gaps.append(E('p',text));

        output.append(

            gaps,

            E('small',

                'SHA-256: '+result.fingerprint
            ),

            B(

                'Εξαγωγή ιστορικού φακέλου',

                ()=>h50Download(result),

                'h50-export'
            )
        );

        message.textContent=
            'Η σύνθεση ολοκληρώθηκε.';
    }

    async function run(){

        const token=++serial;

        const live=()=>

            dialog.open

            &&box.isConnected

            &&serial===token

            &&JSON.stringify(
                h50Scope(S.get())
            )===key;

        const previous=h50Cache.get(key);

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        message.textContent=
            'Σύνθεση ιστορικών καταχωρίσεων…';

        try{

            const p={

                mode:'ux04_context',

                id:scope.id,

                year:scope.year,

                category:scope.category,

                offset:0
            };

            const initial=await req(p);

            if(!live())return;

            if(initial.total>500){

                throw Error(

                    'Το εύρος περιέχει '+

                    initial.total+

                    ' καταχωρίσεις. '+

                    'Επίλεξε έτος ή θεματική '+

                    'για πλήρη σύνθεση έως 500 εγγραφών.'
                );
            }

            const rows=[];

            for(

                let offset=0;

                offset<initial.total;

                offset+=25

            ){

                const page=await req({

                    ...p,

                    mode:'ux02_context',

                    offset
                });

                if(!live())return;

                if(

                    page.total!==initial.total

                    ||page.node.id!==scope.id

                )throw Error(
                    'Το εύρος μεταβλήθηκε.'
                );

                rows.push(...page.rows);

                message.textContent=

                    rows.length+

                    ' / '+initial.total+

                    ' καταχωρίσεις';
            }

            const final=await req(p);

            if(!live())return;

            if(

                final.desk.fingerprint!==

                initial.desk.fingerprint

            )throw Error(

                'Η πηγή της σύνθεσης άλλαξε. '+

                'Επανεκτέλεσε την έρευνα.'
            );

            const result=await h50Build(

                scope,

                initial.desk,

                rows
            );

            if(!live())return;

            let comparison=null;

            if(previous){

                const old=new Map(

                    previous.sections.map(

                        x=>[
                            x.category,
                            x.fingerprint
                        ]
                    )
                );

                comparison={

                    unchanged:0,

                    changed:0,

                    removed:0
                };

                for(const part of result.sections){

                    if(

                        old.get(part.category)===

                        part.fingerprint

                    )comparison.unchanged++;

                    else comparison.changed++;

                    old.delete(part.category);
                }

                comparison.removed=old.size;
            }

            if(!h50Cache.has(key)&&h50Cache.size>=6){

                h50Cache.delete(

                    h50Cache.keys().next().value
                );
            }

            h50Cache.set(key,result);

        document.querySelector('.h53-panel')

            ?.dispatchEvent(new Event('atlas53-refresh'));
        

            show(result,comparison);

        }catch(e){

            if(live()){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        B(

            'Δημιουργία / επανέλεγχος σύνθεσης',

            run,

            'h50-run'
        ),

        message,

        output
    );

    if(h50Cache.has(key)){

        show(h50Cache.get(key),null);
    }
}




/* ATLAS 5.0B HYPOTHESIS ENGINE */

const H51_STATUS=[
    'common_date_in_model',
    'possible_common_date',
    'unknown_time_or_range',
    'disjoint_in_model',
    'not_examined'
];

function h51PairKey(r){

    return JSON.stringify([
        r.middle.id,r.target.id
    ]);
}

async function h51Build(first,rows){

    const d=first.definition;

    const seed=first.seed.id;

    if(

        first.total!==first.path_total

        ||rows.length!==first.total

        ||d.id!==seed

    )throw Error('Incomplete path set');

    const counts=Object.fromEntries(

        H51_STATUS.map(k=>[k,0])
    );

    const pairs={};

    const seen=new Set();

    const candidates=[];

    let examined=0,limited=0;

    for(const r of rows){

        const key=h51PairKey(r);

        if(

            seen.has(key)

            ||new Set([
                seed,r.middle.id,r.target.id
            ]).size!==3

            ||!H51_STATUS.includes(r.status)

        )throw Error('Invalid path');

        seen.add(key);

        counts[r.status]++;

        let n=0;

        for(const [k,v] of Object.entries(

            r.pair_counts
        )){

            if(

                !H51_STATUS.slice(0,4).includes(k)

                ||!Number.isInteger(v)

                ||v<1

            )throw Error('Invalid pair counts');

            n+=v;

            pairs[k]=(pairs[k]||0)+v;
        }

        if(

            n!==r.examined

            ||n>r.total_pairs

            ||r.complete!==(n===r.total_pairs)

            ||r.status!==(

                H51_STATUS.find(
                    k=>r.pair_counts[k]>0
                )||'not_examined'
            )

        )throw Error('Invalid path classification');

        examined+=n;

        if(!r.complete)limited++;

        if(!H51_STATUS.slice(0,2).includes(r.status))
            continue;

        const e=r.examples.find(
            x=>x.status===r.status
        );

        const leg=(x,a,b)=>

            x&&typeof x.id==='string'&&x.id

            &&(

                (x.subject===a&&x.object===b)

                ||(x.subject===b&&x.object===a)
            );

        if(

            !e

            ||!leg(e.left,seed,r.middle.id)

            ||!leg(e.right,r.middle.id,r.target.id)

            ||e.left.id===e.right.id

            ||!e.possible_start

            ||!e.possible_end

            ||e.possible_start>e.possible_end

        )throw Error('Invalid candidate evidence');

        if(

            r.status==='common_date_in_model'

            &&(

                !e.core_start

                ||!e.core_end

                ||e.core_start>e.core_end
            )

        )throw Error('Missing core interval');

        const id=await h50Hash({

            method:'5.0B',

            definition:d,

            middle:r.middle.id,

            target:r.target.id
        });

        candidates.push({

            id,

            status:'unreviewed_hypothesis',

            question_type:'joint_activity_search',

            temporal_status:r.status,

            seed:first.seed,

            middle:r.middle,

            target:r.target,

            example:e,

            pair_counts:r.pair_counts,

            examined:r.examined,

            total_pairs:r.total_pairs,

            complete:r.complete,

            claim_ids:[
                e.left.id,e.right.id
            ],

            rival:

                'Two independent relationships with no joint activity.',

            test:

                'Seek dated primary documents identifying the three entities, the roles, and the same specific activity.',

            falsifiers:[

                'A verified identity mismatch or corrected dates invalidate this example.',

                'Reliable records incompatible with the proposed specific joint activity challenge that proposal.'
            ],

            historical_verification:false,

            inferred_edge:false
        });
    }

    for(const k of H51_STATUS){

        if(

            counts[k]!==(first.summary[k]||0)

            ||(pairs[k]||0)!==(first.pair_counts[k]||0)

        )throw Error('Scope counts mismatch');
    }

    if(

        examined!==first.examined

        ||limited!==first.limited_paths

    )throw Error('Coverage mismatch');

    const payload={

        method:'5.0B',

        definition:d,

        source_fingerprint:first.fingerprint,

        counts,

        pair_counts:pairs,

        examined,

        limited_paths:limited,

        structural_truncated:first.structural_truncated,

        candidates,

        paths:rows,

        historical_verification:false,

        automatic_claim_creation:false,

        limitations:[

            'Only two-step paths in the bounded discovery model.',

            'Coexisting dates do not demonstrate joint activity, direct links, or causation.',

            'Examples are recorded claims, not independently verified evidence.',

            'Unknown and disjoint paths are not positive candidates; no result proves absence.',

            'Multi-request read is not a transactional snapshot.'
        ]
    };

    return {

        ...payload,

        fingerprint:await h50Hash(payload)
    };
}

const h51Cache=new Map();

function h51Scope(s){

    return JSON.stringify([

        s.world,

        s.entity,

        s.year,

        s.facet
    ]);
}

function h51Panel(host,d,s){

    const key=h51Scope(s);

    const box=E('details',null,'h51-panel');

    box.append(

        E('summary','Ερευνητικές υποθέσεις'),

        E('p',

            'Εντοπισμός ερωτημάτων προς διερεύνηση '+

            'γύρω από την οντότητα '+d.node.label+'.'),

        E('small',

            'Οι υποθέσεις δεν αποτελούν ιστορικά γεγονότα. '+

            'Δεν εισάγονται νέες σχέσεις στη βάση.')
    );

    host.append(box);

    if(

        s.world!=='historical'

        ||![
            '',
            'family',
            'ownership',
            'roles',
            'finance',
            'institutions',
            'other'
        ].includes(s.facet)

    ){

        box.append(E(

            'p',

            'Η συγκεκριμένη θεματική δεν υποστηρίζεται '+

            'από το χρονικό μοντέλο.'
        ));

        return;
    }

    if(!h51Cache.has(key)){

        if(h51Cache.size>=6){

            h51Cache.delete(

                h51Cache.keys().next().value
            );
        }

        h51Cache.set(key,{

            review:'',

            result:null
        });
    }

    const model=h51Cache.get(key);

    const review=options([

        ['','Όλες οι επιλέξιμες καταγραφές'],

        ['accepted','Μόνο αποδεκτές καταγραφές']

    ],'Ερευνητική αξιολόγηση');

    review.className='h51-review';

    review.value=model.review;

    const message=E('p',null,'h51-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h51-output');

    let serial=0;

    function clear(){

        serial++;

        model.review=review.value;

        model.result=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';
    }

    review.onchange=clear;

    function show(result){

        output.replaceChildren();

        box.dataset.fingerprint=result.fingerprint;

        box.dataset.ready='true';

        box.dataset.candidates=String(

            result.candidates.length
        );

        box.dataset.paths=String(

            result.paths.length
        );

        const labels={

            common_date_in_model:

                'Κοινή ημερομηνία στο μοντέλο',

            possible_common_date:

                'Πιθανή χρονική συνύπαρξη',

            unknown_time_or_range:

                'Άγνωστη χρονική συμβατότητα',

            disjoint_in_model:

                'Ασύμβατες χρονικές διαδρομές',

            not_examined:

                'Μη εξετασμένες διαδρομές'
        };

        const counts=E('section',null,'h51-counts');

        for(const k of H51_STATUS){

            const row=E(

                'p',

                labels[k]+': '+result.counts[k]
            );

            row.dataset.status=k;

            row.dataset.count=String(

                result.counts[k]
            );

            counts.append(row);
        }

        output.append(

            E('h4',

                result.candidates.length+

                ' υποθέσεις προς διερεύνηση'),

            counts,

            E('p',

                'Εξετασμένα ζεύγη καταχωρίσεων: '+

                result.examined),

            E('p',

                'Διαδρομές με περιορισμένη εξέταση: '+

                result.limited_paths)
        );

        if(result.structural_truncated){

            output.append(E(

                'strong',

                'Η δομική αναζήτηση περιορίστηκε '+

                'από τα όρια της μηχανής. '+

                'Τα αποτελέσματα δεν είναι εξαντλητικά.'
            ));
        }

        for(const h of result.candidates){

            const card=E('details',null,'h51-candidate');

            card.dataset.pathKey=JSON.stringify([

                h.middle.id,h.target.id
            ]);

            card.dataset.hypothesisId=h.id;

            card.dataset.claimIds=JSON.stringify(

                h.claim_ids
            );

            card.append(

                E('summary',

                    h.seed.label+' — '+

                    h.middle.label+' — '+

                    h.target.label),

                E('strong',

                    'Μη αξιολογημένη ερευνητική υπόθεση'),

                E('p',

                    labels[h.temporal_status]),

                E('h4','Ερευνητικό ερώτημα'),

                E('p',

                    'Υπάρχουν ανεξάρτητα τεκμήρια '+

                    'συγκεκριμένης κοινής δραστηριότητας '+

                    'των οντοτήτων '+

                    h.seed.label+', '+

                    h.middle.label+' και '+

                    h.target.label+';'),

                E('p',

                    'Πιθανό χρονικό εύρος: '+

                    h.example.possible_start+' — '+

                    h.example.possible_end)
            );

            if(h.example.core_start){

                card.append(E(

                    'p',

                    'Κοινό χρονικό εύρος στο μοντέλο: '+

                    h.example.core_start+' — '+

                    h.example.core_end
                ));
            }

            card.append(

                E('h4','Εναλλακτική εξήγηση'),

                E('p',

                    'Πρόκειται για δύο ανεξάρτητες '+

                    'σχέσεις, χωρίς κοινή δραστηριότητα.'),

                E('h4','Τρόπος διερεύνησης'),

                E('p',

                    'Αναζήτησε χρονολογημένα πρωτογενή '+

                    'έγγραφα που ταυτοποιούν τις τρεις '+

                    'οντότητες, τους ρόλους και τη '+

                    'συγκεκριμένη δραστηριότητα.'),

                E('h4','Κριτήρια διάψευσης'),

                E('p',

                    'Επαληθευμένη ασυμφωνία ταυτότητας '+

                    'ή διορθωμένη χρονολόγηση μπορεί '+

                    'να ακυρώσει την αρχική διαδρομή.'),

                E('p',

                    'Αξιόπιστα αντίθετα τεκμήρια μπορούν '+

                    'να αντικρούσουν μια συγκεκριμένη '+

                    'πρόταση κοινής δραστηριότητας.'),

                E('small',

                    'Η απουσία τεκμηρίου δεν συνιστά '+

                    'από μόνη της διάψευση.'),

                E('h4','Αρχικές καταχωρίσεις')
            );

            for(const r of [

                h.example.left,

                h.example.right

            ]){

                const evidence=E(

                    'section',null,'h51-evidence'
                );

                evidence.dataset.claimId=r.id;

                evidence.append(

                    E('strong',

                        (r.subject_label||r.subject)+

                        ' → '+

                        (r.object_label||r.object)),

                    E('p',

                        r.predicate+' · '+r.decision),

                    E('small',

                        'Claim ID: '+r.id),

                    E('p',

                        r.locator||'Άγνωστος locator')
                );

                if(r.url)

                    evidence.append(urlLink(r.url));

                if(r.pk!=null){

                    evidence.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));
                }

                for(const p of r.pages||[]){

                    evidence.append(pageButton(p));
                }

                card.append(evidence);
            }

            card.append(E(

                'small',

                'Αναγνωριστικό υπόθεσης: '+h.id
            ));

            h52Panel(card,h,result,s);
output.append(card);
        }

        if(!result.candidates.length){

            output.append(E(

                'p',

                'Δεν βρέθηκαν χρονικά επιλέξιμες '+

                'υποθέσεις στο εξετασμένο εύρος. '+

                'Αυτό δεν αποδεικνύει απουσία ιστορικής σχέσης.'
            ));
        }

        output.append(

            E('small',

                'Η εξαγωγή περιλαμβάνει και τις '+

                'ασύμβατες ή άγνωστες διαδρομές.'),

            E('small',

                'SHA-256: '+result.fingerprint),

            B(

                'Εξαγωγή ερευνητικών υποθέσεων',

                ()=>{

                    const blob=new Blob(

                        [JSON.stringify(result,null,2)],

                        {type:'application/json;charset=utf-8'}
                    );

                    const url=URL.createObjectURL(blob);

                    const a=E('a');

                    a.href=url;

                    a.download=

                        'atlas-hypotheses-'+

                        result.fingerprint.slice(0,16)+'.json';

                    document.body.append(a);

                    a.click();

                    a.remove();

                    setTimeout(

                        ()=>URL.revokeObjectURL(url),

                        1000
                    );
                },

                'h51-export'
            )
        );

        message.textContent='Η διερεύνηση ολοκληρώθηκε.';
    }

    async function run(){

        const token=++serial;

        const live=()=>

            dialog.open

            &&box.isConnected

            &&serial===token

            &&h51Scope(S.get())===key;

        const p={

            mode:'temporal_discovery',

            id:s.entity,

            when:s.year,

            layer:s.facet,

            review:review.value,

            offset:0
        };

        model.review=review.value;

        model.result=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        message.textContent=

            'Εξέταση χρονικών διαδρομών…';

        try{

            const first=await req(p);

            if(!live())return;

            for(const k of [

                'id','when','layer','review'

            ]){

                if(first.definition[k]!==p[k])

                    throw Error('Scope mismatch');
            }

            if(first.total>500){

                throw Error(

                    'Πάνω από 500 διαδρομές. '+

                    'Περιόρισε τη θεματική ή επίλεξε '+

                    'μόνο αποδεκτές καταγραφές.'
                );
            }

            const rows=[...first.rows];

            for(let offset=25;offset<first.total;offset+=25){

                const page=await req({...p,offset});

                if(!live())return;

                if(

                    page.fingerprint!==first.fingerprint

                    ||page.total!==first.total

                )throw Error('Η πηγή της ανάλυσης άλλαξε.');

                rows.push(...page.rows);

                message.textContent=

                    rows.length+' / '+first.total+

                    ' διαδρομές';
            }

            const last=await req(p);

            if(!live())return;

            if(last.fingerprint!==first.fingerprint)

                throw Error('Η πηγή της ανάλυσης άλλαξε.');

            const result=await h51Build(first,rows);

            if(!live())return;

            model.result=result;

            show(result);

        }catch(e){

            if(live()){

                message.textContent=String(e.message||e);
            }
        }
    }

    box.append(

        review,

        B(

            'Παραγωγή ερευνητικών υποθέσεων',

            run,

            'h51-run'
        ),

        message,

        output
    );

    if(model.result)show(model.result);
}




/* ATLAS 5.0C COUNTEREVIDENCE ENGINE */

function h52Classify(h,scans){

    const legs=[
        h.example.left,h.example.right
    ];

    const seen=new Map();

    const signature=r=>JSON.stringify([

        r.subject,r.object,r.predicate,
        r.polarity,r.date,r.end_date,
        r.decision,r.url,r.locator
    ]);

    for(const scan of scans){

        if(

            scan.rows.length!==
                Math.min(scan.total,scan.limit)

            ||new Set(
                scan.rows.map(r=>r.id)
            ).size!==scan.rows.length

        )throw Error('Incomplete bounded scan');

        for(const r of scan.rows){

            if(
                r.subject!==scan.id
                &&r.object!==scan.id
            )throw Error('Wrong entity scope');

            if(

                seen.has(r.id)

                &&signature(seen.get(r.id))
                    !==signature(r)

            )throw Error('Conflicting snapshot');

            seen.set(r.id,r);
        }
    }

    const hits=[];

    for(const r of seen.values()){

        const matched=legs.filter(l=>

            r.subject===l.subject

            &&r.object===l.object

            &&r.predicate===l.predicate

            &&r.polarity===-1
        );

        const direct=(

            r.subject===h.seed.id

            &&r.object===h.target.id

        )||(

            r.object===h.seed.id

            &&r.subject===h.target.id
        );

        if(matched.length||direct){

            hits.push({

                record:r,

                kind:matched.length
                    ?'opposite_polarity_candidate'
                    :'direct_context',

                matched_leg_ids:matched.map(
                    l=>l.id
                ),

                verdict:null
            });
        }
    }

    return hits.sort((a,b)=>

        a.record.id<b.record.id?-1:

        a.record.id>b.record.id?1:0
    );
}

const h52Cache=new Map();

function h52Panel(host,h,parent,s){

    const key=parent.fingerprint+':'+h.id;

    const box=E('details',null,'h52-panel');

    box.append(

        E('summary',
            'Αντίθετα τεκμήρια και εναλλακτικές εξηγήσεις'),

        E('p',

            'Εξέτασε την υπόθεση αναζητώντας '+

            'και στοιχεία που ενδέχεται να την αντικρούουν.'),

        E('small',

            'Η συνύπαρξη λέξεων ή η αντίθετη πολικότητα '+

            'δεν αποδεικνύουν αυτομάτως αντίφαση.')
    );

    host.append(box);

    if(!h52Cache.has(key)){

        if(h52Cache.size>=20){

            h52Cache.delete(
                h52Cache.keys().next().value
            );
        }

        h52Cache.set(key,{

            q:h.seed.label.slice(0,120),

            other:h.target.label.slice(0,120),

            rival:'',

            result:null,

            reviews:{}
        });
    }

    const model=h52Cache.get(key);

    const controls=E('div',null,'h52-controls');

    function field(label,cls,value){

        const wrap=E('label');

        const input=E('input');

        input.className=cls;

        input.maxLength=120;

        input.value=value;

        input.setAttribute('aria-label',label);

        wrap.append(E('span',label),input);

        controls.append(wrap);

        return input;
    }

    const phrase=field(

        'Κύρια φράση',

        'h52-phrase',

        model.q
    );

    const other=field(

        'Σχετιζόμενη οντότητα ή φράση',

        'h52-other',

        model.other
    );

    const rival=field(

        'Όρος εναλλακτικής αναζήτησης (προαιρετικός)',

        'h52-rival',

        model.rival
    );

    const message=E('p',null,'h52-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h52-output');

    let serial=0;

    function clear(){

        serial++;

        Object.assign(model,{

            q:phrase.value,

            other:other.value,

            rival:rival.value,

            result:null,

            reviews:{}
        });

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';
    }

    for(const input of [phrase,other,rival])

        input.addEventListener('input',clear);

    function active(){

        return dialog.open

            &&box.isConnected

            &&h51Scope(S.get())===h51Scope(s)

            &&h51Cache.get(
                h51Scope(S.get())
            )?.result?.fingerprint===parent.fingerprint;
    }

    function reviewControl(host,id){

        const select=options([

            ['unreviewed','Μη αξιολογημένο'],

            ['support_candidate','Πιθανή υποστήριξη'],

            ['counter_candidate','Πιθανό αντίθετο τεκμήριο'],

            ['context','Συναφές πλαίσιο'],

            ['irrelevant','Μη συναφές'],

            ['uncertain','Αβέβαιο']

        ],'Χειροκίνητη αξιολόγηση ευρήματος');

        select.className='h52-review';

        select.value=

            model.reviews[id]?.classification

            ||'unreviewed';

        const note=E('textarea');

        note.maxLength=2000;

        note.placeholder='Αιτιολόγηση αξιολόγησης';

        note.setAttribute(

            'aria-label','Αιτιολόγηση αξιολόγησης'
        );

        note.value=model.reviews[id]?.note||'';

        const save=B(

            'Καταγραφή αξιολόγησης',

            ()=>{

                if(!active()||!model.result)

                    throw Error('Το εύρος άλλαξε.');

                if(!note.value.trim())

                    throw Error('Προσθέστε αιτιολόγηση.');

                model.reviews[id]={

                    classification:select.value,

                    note:note.value.trim(),

                    reviewed_at:new Date().toISOString(),

                    historical_verification:false
                };

                host.dataset.reviewed='true';

                message.textContent=

                    'Καταγράφηκε αξιολόγηση ερευνητή.';
            },

            'h52-save-review'
        );

        host.append(select,note,save);
    }

    function show(result){

        output.replaceChildren();

        box.dataset.fingerprint=result.fingerprint;

        box.dataset.ready='true';

        box.dataset.structured=String(
            result.structured.length
        );

        const count=result.structured.filter(

            x=>x.kind==='opposite_polarity_candidate'

        ).length;

        output.append(

            E('h4','Έλεγχος αρχικών καταχωρίσεων'),

            E('p',

                'Υποψήφιες καταχωρίσεις αντίθετης '+

                'πολικότητας: '+count)
        );

        for(const scan of result.scans){

            const p=E(

                'p',

                scan.id+' · '+scan.rows.length+

                ' / '+scan.total+

                ' καταχωρίσεις εξετάστηκαν.'
            );

            p.dataset.entityId=scan.id;

            p.dataset.examined=String(scan.rows.length);

            p.dataset.total=String(scan.total);

            p.className='h52-coverage';

            output.append(p);

            if(scan.rows.length<scan.total){

                output.append(E(

                    'strong',

                    'Μερική κάλυψη. Δεν επιτρέπεται '+

                    'συμπέρασμα ιστορικής απουσίας.'
                ));
            }
        }

        for(const hit of result.structured){

            const r=hit.record;

            const card=E('article',null,'h52-record');

            card.dataset.claimId=r.id;

            card.dataset.kind=hit.kind;

            card.append(

                E('strong',

                    hit.kind==='opposite_polarity_candidate'

                    ?'Πιθανή αντίθετη καταχώριση'

                    :'Άμεσο συναφές πλαίσιο'),

                E('p',claimText(r)),

                E('p',

                    r.predicate+' · '+

                    (r.date||'Άγνωστη ημερομηνία')),

                E('p',

                    'Αξιολόγηση καταχώρισης: '+r.decision),

                E('small',

                    r.locator||'Άγνωστος locator'),

                E('small','Claim ID: '+r.id)
            );

            if(r.url)

                card.append(urlLink(r.url));

            if(r.pk!=null)

                card.append(B(

                    'Αρχική καταχώριση',

                    ()=>detail(r.pk)
                ));

            for(const p of r.pages||[])

                card.append(pageButton(p));

            reviewControl(card,'claim:'+r.id);

            output.append(card);
        }

        for(const branch of result.searches){

            const group=E(

                'section',null,'h52-branch'
            );

            group.dataset.branch=branch.kind;

            group.dataset.total=String(

                branch.response.total
            );

            group.dataset.fingerprint=

                branch.response.fingerprint;

            group.append(

                E('h4',

                    branch.kind==='context'

                    ?'Σχετικά πρωτογενή τεκμήρια'

                    :'Ανεξάρτητη εναλλακτική αναζήτηση'),

                E('p',

                    branch.response.definition.q+

                    ' / '+

                    branch.response.definition.other),

                E('p',

                    branch.response.rows.length+

                    ' εμφανιζόμενες από '+

                    branch.response.total+' σελίδες')
            );

            for(const r of branch.response.rows){

                const card=E(

                    'article',null,'h52-page'
                );

                card.dataset.sha256=r.sha256;

                card.dataset.page=String(r.page);

                card.dataset.bodyHash=r.body_hash;

                const button=B(

                    'Επιθεώρηση πρωτογενούς σελίδας '+

                    r.page,

                    ()=>{

                        if(!active())

                            throw Error('Το εύρος άλλαξε.');

                        S.raw({

                            ...r,

                            definition:

                                branch.response.definition,

                            entityLabel:h.seed.label
                        });

                        return render();
                    },

                    'h52-source'
                );

                card.append(

                    E('p',r.snippet),

                    E('small',

                        'Ανεξέταστη συνύπαρξη φράσεων'),

                    E('small',

                        r.sha256+' / '+r.page),

                    button
                );

                reviewControl(

                    card,

                    JSON.stringify([

                        branch.kind,

                        r.sha256,

                        r.page,

                        r.body_hash
                    ])
                );

                group.append(card);
            }

            output.append(group);
        }

        output.append(

            E('small',

                'Οι αναζητήσεις PDF δεν έχουν '+

                'ιστορικό χρονικό φίλτρο. '+

                'Η απουσία αποτελέσματος δεν είναι διάψευση.'),

            E('small',

                'Δεν έχει επιβεβαιωθεί η ανεξαρτησία '+

                'των πηγών ή η χρονική και σημασιολογική '+

                'ισοδυναμία των καταχωρίσεων.'),

            E('small',

                'SHA-256: '+result.fingerprint),

            B(

                'Εξαγωγή φακέλου αξιολόγησης',

                async()=>{

                    if(!active())

                        throw Error('Το εύρος άλλαξε.');

                    const payload={

                        analysis:result,

                        researcher_reviews:

                            clone(model.reviews),

                        historical_verification:false
                    };

                    h50Download({

                        ...payload,

                        fingerprint:await h50Hash(payload)
                    });
                },

                'h52-export'
            )
        );

        message.textContent='Ο έλεγχος ολοκληρώθηκε.';
    }

    async function run(){

        clear();

        const token=++serial;

        const live=()=>

            active()&&token===serial;

        const q=phrase.value.trim();

        const second=other.value.trim();

        const alternative=rival.value.trim();

        const valid=v=>

            v.length<=120&&/[\p{L}\p{N}]/u.test(v);

        try{

            if(

                !valid(q)||!valid(second)

                ||(alternative&&!valid(alternative))

            )throw Error('Μη έγκυρες φράσεις.');

            const scans=[];

            for(const id of [

                h.seed.id,

                h.target.id

            ]){

                const limit=200;

                const rows=[];

                let total=null;

                for(let offset=0;offset<limit;offset+=25){

                    message.textContent=

                        'Εξέταση καταχωρίσεων · '+offset;

                    const page=await req({

                        mode:'ux02_context',

                        id,

                        year:'',

                        category:'',

                        offset
                    });

                    if(!live())return;

                    if(total===null)

                        total=page.total;

                    if(

                        page.node.id!==id

                        ||page.total!==total

                    )throw Error('Το εύρος μεταβλήθηκε.');

                    rows.push(...page.rows);

                    if(rows.length>=total)break;
                }

                scans.push({

                    id,total,limit,rows
                });
            }

            const structured=h52Classify(h,scans);

            const searches=[];

            for(const [kind,term] of [

                ['context',second],

                ['alternative',alternative]

            ]){

                if(!term)continue;

                const response=await req({

                    mode:'primary_evidence_discovery',

                    id:h.seed.id,

                    q,

                    other:term,

                    scope:'all',

                    offset:0
                });

                if(!live())return;

                if(

                    response.definition.id!==h.seed.id

                    ||response.definition.q!==q

                    ||response.definition.other!==term

                )throw Error('Search scope mismatch');

                searches.push({kind,response});
            }

            const payload={

                method:'5.0C',

                parent_fingerprint:parent.fingerprint,

                hypothesis:h,

                scans,

                structured,

                searches,

                historical_verification:false,

                automatic_verdict:false,

                source_independence_verified:false,

                transactional_snapshot:false,

                limits:{

                    records_per_entity:200,

                    pages_per_search:25
                }
            };

            const result={

                ...payload,

                fingerprint:await h50Hash(payload)
            };

            if(!live())return;

            model.result=result;

            show(result);

        }catch(e){

            if(live()){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        controls,

        B(

            'Αναζήτηση αντίθετων τεκμηρίων',

            run,

            'h52-run'
        ),

        message,

        output
    );

    if(model.result)show(model.result);
}




/* ATLAS 5.0D RESEARCH BRAIN */

async function h53Build(synthesis,preset){

    const {scope,sections,fingerprint}=synthesis;

    if(scope.world!=='historical')
        throw Error('World mismatch');

    const rows=sections.flatMap(x=>x.records);

    if(

        rows.length!==synthesis.claim_total

        ||new Set(
            rows.map(r=>r.id)
        ).size!==rows.length

    )throw Error('Invalid synthesis');

    const rules=[

        [
            'contested',

            r=>r.decision==='contested',

            3,2,

            'Επανεξέταση αμφισβητούμενων καταχωρίσεων'
        ],

        [
            'missing_locator',

            r=>!r.locator||!r.url,

            3,2,

            'Αναζήτηση ακριβούς πηγής και locator'
        ],

        [
            'missing_date',

            r=>!r.date,

            2,2,

            'Αναζήτηση χρονολόγησης'
        ],

        [
            'unreviewed',

            r=>r.decision==='unreviewed',

            2,1,

            'Αξιολόγηση καταχωρίσεων'
        ],

        [
            'not_indexed',

            r=>!r.pages?.length,

            1,2,

            'Έλεγχος πρόσβασης σε πρωτογενή σελίδα'
        ]
    ];

    const tasks=[];

    async function add(
        kind,category,records,impact,effort,title
    ){

        records=[...records].sort(

            (a,b)=>a.id<b.id?-1:a.id>b.id?1:0
        );

        const identity={

            method:'5.0D',

            scope,

            kind,

            category
        };

        const id=await h50Hash(identity);

        const input=await h50Hash({

            identity,records
        });

        tasks.push({

            ...identity,

            id,input,title,impact,effort,

            claim_ids:records.map(r=>r.id),

            records,

            priority:impact*3-effort,

            historical_verification:false
        });
    }

    for(const section of sections){

        for(const [

            kind,test,impact,effort,title

        ] of rules){

            const hits=section.records.filter(test);

            if(hits.length){

                await add(

                    kind,section.category,

                    hits,impact,effort,title
                );
            }
        }
    }

    const expected={

        bank:['ownership','finance','roles'],

        person:['biography','roles','family']
    };

    if(!scope.category){

        const present=new Set(

            rows.map(r=>r.category)
        );

        for(const category of expected[preset]||[]){

            if(!present.has(category)){

                await add(

                    'unrecorded_topic',

                    category,

                    [],1,3,

                    'Διερεύνηση μη καταγεγραμμένης θεματικής'
                );
            }
        }
    }

    tasks.sort(

        (a,b)=>b.priority-a.priority||

        (a.id<b.id?-1:a.id>b.id?1:0)
    );

    const payload={

        method:'5.0D',

        scope,preset,

        source_fingerprint:fingerprint,

        tasks,

        priority_model:

            'ordinal heuristic: 3*impact-effort; neither calibrated probability nor measured cost',

        historical_verification:false
    };

    return {

        ...payload,

        fingerprint:await h50Hash(payload)
    };
}


const H53_STATES=[

    'planned',

    'in_progress',

    'investigated',

    'deferred'
];

let h53DB=null;

function h53Open(){

    if(h53DB)return h53DB;

    h53DB=new Promise((resolve,reject)=>{

        const request=indexedDB.open(

            'atlas.research.brain.v53',1
        );

        request.onupgradeneeded=()=>{

            request.result.createObjectStore(

                'tasks',{keyPath:'key'}
            );
        };

        request.onsuccess=()=>{

            const db=request.result;

            db.onversionchange=()=>{

                db.close();

                h53DB=null;
            };

            resolve(db);
        };

        request.onerror=()=>reject(

            request.error
        );

        request.onblocked=()=>reject(

            Error('Research storage blocked')
        );
    });

    h53DB.catch(()=>{h53DB=null;});

    return h53DB;
}

async function h53Journal(task,state=null,note=''){

    if(

        task.scope.world!=='historical'

        ||!(/^[a-f0-9]{64}$/.test(task.id))

        ||!(/^[a-f0-9]{64}$/.test(task.input))

    )throw Error('Invalid task identity');

    if(state!==null){

        if(

            !H53_STATES.includes(state)

            ||typeof note!=='string'

            ||!note.trim()

            ||note.length>1000

        )throw Error('Invalid task revision');
    }

    const db=await h53Open();

    const key=JSON.stringify([

        task.scope.world,task.id,task.input
    ]);

    return new Promise((resolve,reject)=>{

        const tx=db.transaction(

            'tasks',

            state===null?'readonly':'readwrite'
        );

        const store=tx.objectStore('tasks');

        const get=store.get(key);

        let result=null;

        let problem=null;

        get.onsuccess=()=>{

            try{

                result=get.result||{

                    key,

                    world:task.scope.world,

                    task_id:task.id,

                    input:task.input,

                    events:[]
                };

                if(

                    result.key!==key

                    ||result.task_id!==task.id

                    ||result.input!==task.input

                    ||result.world!==task.scope.world

                    ||!Array.isArray(result.events)

                )throw Error('Invalid task journal');

                for(let i=0;i<result.events.length;i++){

                    const event=result.events[i];

                    if(

                        event.seq!==i+1

                        ||event.previous!==i

                        ||!H53_STATES.includes(event.state)

                    )throw Error('Invalid revision chain');
                }

                if(state!==null){

                    if(result.events.length>=100){

                        throw Error(

                            'Task revision limit reached'
                        );
                    }

                    result.events.push({

                        seq:result.events.length+1,

                        previous:result.events.length,

                        state,

                        note:note.trim(),

                        at:new Date().toISOString(),

                        historical_verification:false
                    });

                    store.put(result);
                }

            }catch(e){

                problem=e;

                tx.abort();
            }
        };

        tx.oncomplete=()=>resolve(result);

        tx.onabort=()=>reject(

            problem||tx.error||Error('Transaction aborted')
        );

        tx.onerror=()=>reject(

            tx.error||Error('Task storage failed')
        );
    });
}


function h53Panel(host,d,s){

    const scope=h50Scope(s);

    const key=JSON.stringify(scope);

    const preset=d.profile?.preset||'generic';

    const box=E('details',null,'h53-panel');

    box.append(

        E('summary','Ερευνητικές εργασίες'),

        E('p',

            'Μετατροπή των τεκμηριωτικών κενών '+

            'του ιστορικού φακέλου σε συγκεκριμένες εργασίες.'),

        E('small',

            'Βασίζεται στην τελευταία επιτυχημένη σύνθεση '+

            '5.0A. Δημιούργησε πρώτα τη σύνθεση, '+

            'εάν δεν υπάρχει ήδη.')
    );

    host.append(box);

    const message=E('p',null,'h53-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h53-output');

    let serial=0;

    let report=null;

    function clear(){

        serial++;

        report=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        box.dataset.ready='false';
    }

    box.addEventListener(

        'atlas53-refresh',

        ()=>{

            clear();

            message.textContent=

                'Η σύνθεση επανυπολογίστηκε. '+

                'Ανανέωσε τις ερευνητικές εργασίες.';
        }
    );

    function active(){

        return dialog.open

            &&box.isConnected

            &&JSON.stringify(

                h50Scope(S.get())

            )===key

            &&report

            &&h50Cache.get(key)?.fingerprint===

                report.source_fingerprint;
    }

    const labels={

        planned:'Προς διερεύνηση',

        in_progress:'Σε εξέλιξη',

        investigated:'Εξετάστηκε',

        deferred:'Αναβλήθηκε'
    };

    async function showTask(task,token){

        const journal=await h53Journal(task);

        if(serial!==token||!active())return;

        const card=E('details',null,'h53-task');

        card.dataset.taskId=task.id;

        card.dataset.input=task.input;

        card.dataset.kind=task.kind;

        card.dataset.category=task.category;

        card.dataset.claimIds=JSON.stringify(

            task.claim_ids
        );

        card.append(

            E('summary',

                task.title+' · '+

                (cats[task.category]||task.category)),

            E('p',

                task.claim_ids.length+

                ' σχετικές καταχωρίσεις'),

            E('p',

                'Προτεραιότητα: '+task.priority+

                ' · Σημασία: '+task.impact+

                ' · Εκτιμώμενη δυσκολία: '+task.effort),

            E('small',

                'Οι βαθμοί αποτελούν κανόνες '+

                'ιεράρχησης, όχι μετρημένο κόστος '+

                'ή πιθανότητα ιστορικής αλήθειας.')
        );

        if(task.kind==='unrecorded_topic'){

            card.append(E(

                'p',

                'Δεν υπάρχουν καταχωρίσεις στην '+

                'εξετασμένη θεματική. Η ιστορική '+

                'ύπαρξη ή εφαρμοσιμότητά της παραμένει άγνωστη.'
            ));
        }

        const state=options(

            H53_STATES.map(v=>[v,labels[v]]),

            'Κατάσταση ερευνητικής εργασίας'
        );

        state.className='h53-state';

        const note=E('textarea');

        note.maxLength=1000;

        note.placeholder='Τι εξετάστηκε ή τι απομένει;';

        note.setAttribute(

            'aria-label','Σημείωση ερευνητικής εργασίας'
        );

        const history=E('div',null,'h53-history');

        function update(j){

            const latest=j.events.at(-1);

            state.value=latest?.state||'planned';

            card.dataset.state=state.value;

            card.dataset.revisions=String(j.events.length);

            history.replaceChildren(

                E('p',

                    'Κατάσταση: '+labels[state.value]+

                    ' · Αναθεωρήσεις: '+j.events.length)
            );

            for(const event of j.events.slice(-10)){

                history.append(E(

                    'p',

                    '#'+event.seq+' · '+

                    labels[event.state]+' · '+event.note
                ));
            }
        }

        update(journal);

        card.append(

            state,note,

            B(

                'Καταγραφή προόδου',

                async()=>{

                    if(!active())

                        throw Error('Το εύρος άλλαξε.');

                    const j=await h53Journal(

                        task,state.value,note.value
                    );

                    if(card.isConnected){

                        update(j);

                        note.value='';

                        message.textContent=

                            'Η πρόοδος αποθηκεύτηκε μόνιμα.';
                    }
                },

                'h53-save'
            ),

            history
        );

        const evidence=E('details');

        evidence.append(E(

            'summary',

            'Αρχικές καταχωρίσεις ('+

            task.claim_ids.length+')'
        ));

        for(const r of task.records){

            const row=E('article',null,'h53-record');

            row.append(

                E('strong',claimText(r)),

                E('p',r.predicate),

                E('small',r.id),

                E('small',

                    r.locator||'Άγνωστος locator'),

                B(

                    'Επιθεώρηση καταχώρισης',

                    async()=>{

                        if(!active())

                            throw Error('Το εύρος άλλαξε.');

                        const check=await req({

                            mode:'ux02_context',

                            id:scope.id,

                            year:scope.year,

                            category:scope.category,

                            offset:r.offset
                        });

                        if(!active())return;

                        if(!check.rows.some(

                            x=>x.id===r.id

                        ))throw Error(

                            'Η αρχική εγγραφή μεταβλήθηκε.'
                        );

                        S.restoreClaim({

                            page:'entity',

                            entity:scope.id,

                            year:scope.year,

                            facet:scope.category,

                            offset:r.offset

                        },r.id);

                        return render();
                    },

                    'h53-claim'
                )
            );

            if(r.url)row.append(urlLink(r.url));

            for(const p of r.pages||[])

                row.append(pageButton(p));

            evidence.append(row);
        }

        card.append(evidence);

        output.append(card);
    }

    async function run(){

        clear();

        const token=serial;

        const synthesis=h50Cache.get(key);

        if(!synthesis){

            message.textContent=

                'Δημιούργησε πρώτα την ιστορική σύνθεση.';

            return;
        }

        message.textContent=

            'Οργάνωση ερευνητικών κενών…';

        try{

            const result=await h53Build(

                synthesis,preset
            );

            if(

                token!==serial

                ||!box.isConnected

                ||!dialog.open

                ||JSON.stringify(h50Scope(S.get()))!==key

                ||h50Cache.get(key)?.fingerprint!==

                    synthesis.fingerprint

            )return;

            report=result;

            output.append(

                E('h4',

                    result.tasks.length+

                    ' ερευνητικές εργασίες'),

                E('p',

                    'Εργασίες που προκύπτουν από '+

                    synthesis.claim_total+

                    ' ιστορικές καταχωρίσεις.'),

                E('small',

                    'Η ίδια καταχώριση μπορεί να '+

                    'συμμετέχει σε περισσότερες εργασίες.')
            );

            for(const task of result.tasks){

                await showTask(task,token);

                if(token!==serial||!active())return;
            }

            output.append(

                E('small',

                    'Η κατάσταση «Εξετάστηκε» δεν '+

                    'πιστοποιεί τον ιστορικό ισχυρισμό.'),

                E('small',

                    'SHA-256: '+result.fingerprint),

                B(

                    'Εξαγωγή ερευνητικού προγράμματος',

                    async()=>{

                        if(!active())

                            throw Error('Το εύρος άλλαξε.');

                        const journals=[];

                        for(const task of result.tasks){

                            journals.push(

                                await h53Journal(task)
                            );
                        }

                        if(!active())return;

                        const payload={

                            research_plan:result,

                            journals,

                            historical_verification:false
                        };

                        h50Download({

                            ...payload,

                            fingerprint:

                                await h50Hash(payload)
                        });
                    },

                    'h53-export'
                )
            );

            box.dataset.fingerprint=result.fingerprint;

            box.dataset.ready='true';

            box.dataset.taskTotal=String(

                result.tasks.length
            );

            message.textContent=

                'Το ερευνητικό πρόγραμμα δημιουργήθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected){

                clear();

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        B(

            'Δημιουργία / ανανέωση ερευνητικών εργασιών',

            run,

            'h53-run'
        ),

        message,output
    );
}




/* ATLAS 5.0E DEPENDENCY ENGINE */

const h54Id=(kind,...parts)=>JSON.stringify([kind,...parts]);

const h54Order=(a,b)=>a<b?-1:a>b?1:0;

const h54Json=x=>JSON.stringify(h50Canonical(x));

function h54Specs(syn,plan,hyp=null,counters=[]){

    if(
        syn.scope.world!=='historical'
        ||h54Json(syn.scope)!==h54Json(plan.scope)
        ||plan.source_fingerprint!==syn.fingerprint
    )throw Error('Mismatched research scope');

    const nodes=[],ids=new Set(),roots=[];

    function add(kind,parts,value,deps=[]){

        const id=h54Id(kind,...parts);

        deps=[...new Set(deps)].sort(h54Order);

        if(ids.has(id)||deps.some(x=>!ids.has(x)))
            throw Error('Duplicate or missing dependency '+id);

        ids.add(id);

        nodes.push({id,kind,value,deps});

        return id;
    }

    const claimMap=new Map(),sections=[];

    for(const sec of syn.sections){

        const claims=[];

        for(const r of sec.records){

            if(
                claimMap.has(r.id)
                ||r.category!==sec.category
            )throw Error('Duplicate or mismatched claim');

            const ref=add(
                'source_reference',
                [r.id],
                {
                    claim_id:r.id,
                    pk:r.pk??null,
                    url:r.url??null,
                    locator:r.locator??null,
                    pages:r.pages||[]
                }
            );

            const c=add('claim',[r.id],r,[ref]);

            claimMap.set(r.id,c);

            claims.push(c);
        }

        const query=add(
            'section_query',
            [sec.category],
            {
                scope:syn.scope,
                category:sec.category,
                claim_ids:sec.records.map(
                    r=>r.id
                ).sort(h54Order)
            }
        );

        const {records,...summary}=sec;

        sections.push(
            add(
                'section',
                [sec.category],
                summary,
                [query,...claims]
            )
        );
    }

    if(claimMap.size!==syn.claim_total)
        throw Error('Incomplete synthesis');

    const sq=add(
        'synthesis_query',[],
        {
            scope:syn.scope,
            categories:syn.sections.map(
                x=>x.category
            ).sort(h54Order),
            total:syn.claim_total
        }
    );

    const {sections:ignored,...smeta}=syn;

    const sr=add(
        'synthesis',[],smeta,[sq,...sections]
    );

    roots.push(sr);

    const tasks=[];

    for(const t of plan.tasks){

        if(
            t.claim_ids.some(id=>!claimMap.has(id))
            ||h54Json(t.claim_ids)!==
                h54Json(t.records.map(r=>r.id))
        )throw Error('Unknown task dependency');

        const query=add(
            'task_query',
            [t.id],
            {
                scope:t.scope,
                kind:t.kind,
                category:t.category,
                preset:plan.preset,
                claim_ids:t.claim_ids
            }
        );

        const {records,...meta}=t;

        tasks.push(
            add(
                'task',
                [t.id],
                meta,
                [query,...t.claim_ids.map(
                    id=>claimMap.get(id)
                )]
            )
        );
    }

    const {tasks:ignored2,...pmeta}=plan;

    roots.push(
        add('research_plan',[],pmeta,[sr,...tasks])
    );

    const scope={
        base:syn.scope,
        preset:plan.preset,
        hypothesis:null,
        counters:[]
    };

    if(hyp){

        const d=hyp.definition;

        if(
            d.id!==syn.scope.id
            ||d.when!==syn.scope.year
            ||d.layer!==syn.scope.category
        )throw Error('Wrong hypothesis scope');

        scope.hypothesis=d;

        const paths=new Map(),candidates=new Map();

        for(const p of hyp.paths){

            const key=[p.middle.id,p.target.id];

            const refs=new Map();

            for(const e of p.examples||[]){

                for(const r of [e.left,e.right]){

                    if(!r?.id)
                        throw Error('Missing path claim');

                    if(refs.has(r.id))continue;

                    refs.set(
                        r.id,
                        add(
                            'path_claim',
                            [...key,r.id],
                            r
                        )
                    );
                }
            }

            paths.set(
                h54Json(key),
                add('path',key,p,[...refs.values()])
            );
        }

        for(const h of hyp.candidates){

            const path=paths.get(
                h54Json([h.middle.id,h.target.id])
            );

            if(!path)
                throw Error('Missing candidate path');

            candidates.set(
                h.id,
                add('hypothesis',[h.id],h,[path])
            );
        }

        const {
            paths:ignored3,
            candidates:ignored4,
            ...hmeta
        }=hyp;

        const hq=add(
            'hypothesis_query',[],
            {
                definition:d,
                path_ids:[...paths.keys()].sort(h54Order),
                source_fingerprint:hyp.source_fingerprint
            }
        );

        const hr=add(
            'hypothesis_set',[],hmeta,
            [hq,...paths.values(),...candidates.values()]
        );

        roots.push(hr);

        for(const item of [...counters].sort(
            (a,b)=>h54Order(
                a.result.hypothesis.id,
                b.result.hypothesis.id
            )
        )){

            const v=item.result;

            const hid=v.hypothesis.id;

            if(
                v.parent_fingerprint!==hyp.fingerprint
                ||!candidates.has(hid)
            )throw Error('Wrong counterevidence parent');

            scope.counters.push({
                hypothesis_id:hid,
                searches:v.searches.map(b=>({
                    kind:b.kind,
                    definition:b.response.definition
                }))
            });

            const inputs=[],scanClaims=new Map();

            for(const s of v.scans){

                const refs=s.rows.map(r=>{

                    const ref=add(
                        'scan_claim',
                        [hid,s.id,r.id],
                        r
                    );

                    if(!scanClaims.has(r.id))
                        scanClaims.set(r.id,[]);

                    scanClaims.get(r.id).push(ref);

                    return ref;
                });

                const {rows,...coverage}=s;

                const sq=add(
                    'scan_query',
                    [hid,s.id],
                    {
                        id:s.id,
                        year:'',
                        category:'',
                        coverage,
                        claim_ids:s.rows.map(r=>r.id)
                    }
                );

                inputs.push(
                    add(
                        'scan',[hid,s.id],
                        coverage,[sq,...refs]
                    )
                );
            }

            for(const b of v.searches){

                const refs=b.response.rows.map(
                    r=>add(
                        'raw_page',
                        [
                            hid,b.kind,r.sha256,
                            r.page,r.body_hash
                        ],
                        r
                    )
                );

                const {rows,...meta}=b.response;

                const query=add(
                    'page_query',
                    [hid,b.kind],
                    {
                        definition:b.response.definition,
                        returned_pages:b.response.rows.map(
                            r=>[
                                r.sha256,r.page,r.body_hash
                            ]
                        ),
                        total:b.response.total
                    }
                );

                inputs.push(
                    add(
                        'page_search',
                        [hid,b.kind],
                        meta,
                        [query,...refs]
                    )
                );
            }

            for(const hit of v.structured){

                const refs=scanClaims.get(hit.record.id);

                if(!refs)
                    throw Error('Missing counterevidence claim');

                inputs.push(
                    add(
                        'counter_candidate',
                        [hid,hit.record.id],
                        hit,
                        refs
                    )
                );
            }

            const rv=add(
                'researcher_reviews',
                [hid],
                item.reviews||{},
                inputs
            );

            const {
                scans,searches,structured,hypothesis,
                ...meta
            }=v;

            roots.push(
                add(
                    'counterevidence',
                    [hid],
                    meta,
                    [candidates.get(hid),rv,...inputs]
                )
            );
        }

    }else if(counters.length){

        throw Error('No hypothesis parent');
    }

    if(nodes.length>10000)
        throw Error('Graph node limit exceeded');

    return {scope,nodes,roots};
}

async function h54Validate(graph){

    if(
        graph.method!=='5.0E'
        ||graph.scope.base.world!=='historical'
        ||!Array.isArray(graph.nodes)
        ||graph.nodes.length>10000
    )throw Error('Invalid frozen graph');

    const seen=new Map();

    for(const n of graph.nodes){

        if(
            seen.has(n.id)
            ||!Array.isArray(n.deps)
            ||new Set(n.deps).size!==n.deps.length
            ||n.deps.some(id=>!seen.has(id))
        )throw Error('Broken graph order');

        const input=await h50Hash(n.value);

        const deps=n.deps.map(
            id=>[id,seen.get(id).fingerprint]
        );

        if(
            n.input!==input
            ||n.fingerprint!==await h50Hash({
                id:n.id,kind:n.kind,input,deps
            })
        )throw Error('Frozen node integrity mismatch');

        seen.set(n.id,n);
    }

    if(graph.roots.some(id=>!seen.has(id)))
        throw Error('Unknown graph root');

    const expected=await h50Hash({
        method:graph.method,
        scope:graph.scope,
        roots:graph.roots,
        nodes:graph.nodes.map(
            n=>[n.id,n.fingerprint]
        )
    });

    if(expected!==graph.fingerprint)
        throw Error('Frozen graph integrity mismatch');

    return seen;
}

async function h54Build(spec,previous=null){

    const old=previous
        ?await h54Validate(previous)
        :new Map();

    if(
        previous
        &&h54Json(previous.scope)!==h54Json(spec.scope)
    )throw Error('Different graph scope');

    const next=new Map();

    const impact={
        added:[],
        changed:[],
        removed:[],
        reused:[]
    };

    for(const n of spec.nodes){

        if(
            next.has(n.id)
            ||n.deps.some(id=>!next.has(id))
        )throw Error('Invalid DAG');

        const input=await h50Hash(n.value);

        const deps=n.deps.map(
            id=>[id,next.get(id).fingerprint]
        );

        const prior=old.get(n.id);

        const oldDeps=prior?.deps.map(
            id=>[id,old.get(id).fingerprint]
        );

        if(
            prior
            &&prior.kind===n.kind
            &&prior.input===input
            &&h54Json(deps)===h54Json(oldDeps)
        ){

            next.set(n.id,prior);

            impact.reused.push(n.id);

        }else{

            const fingerprint=await h50Hash({
                id:n.id,kind:n.kind,input,deps
            });

            next.set(n.id,{
                ...n,input,fingerprint
            });

            impact[
                prior?'changed':'added'
            ].push(n.id);
        }
    }

    impact.removed=[...old.keys()].filter(
        id=>!next.has(id)
    );

    const graph={
        method:'5.0E',
        scope:spec.scope,
        roots:spec.roots,
        nodes:[...next.values()]
    };

    graph.fingerprint=await h50Hash({
        method:graph.method,
        scope:graph.scope,
        roots:graph.roots,
        nodes:graph.nodes.map(
            n=>[n.id,n.fingerprint]
        )
    });

    if(
        new TextEncoder().encode(
            JSON.stringify(graph)
        ).length>16*1024*1024
    )throw Error('Graph exceeds 16 MiB');

    return {graph,impact};
}


let h54DB=null;

function h54Open(){

    if(h54DB)return h54DB;

    h54DB=new Promise((resolve,reject)=>{

        const r=indexedDB.open(
            'atlas.dependencies.v54',1
        );

        r.onupgradeneeded=()=>{

            r.result.createObjectStore(
                'heads',{keyPath:'key'}
            ).createIndex('base','base');

            r.result.createObjectStore(
                'versions',{keyPath:'key'}
            );
        };

        r.onsuccess=()=>{

            const db=r.result;

            db.onversionchange=()=>{

                db.close();

                h54DB=null;
            };

            resolve(db);
        };

        r.onerror=()=>reject(r.error);

        r.onblocked=()=>reject(
            Error('Dependency storage blocked')
        );
    });

    h54DB.catch(()=>{h54DB=null;});

    return h54DB;
}

const h54VersionKey=(key,seq)=>
    JSON.stringify([key,seq]);

async function h54Read(key,seq=null){

    const db=await h54Open();

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction(
            ['heads','versions'],'readonly'
        );

        let head=null,version=null;

        const r=tx.objectStore('heads').get(key);

        r.onsuccess=()=>{

            head=r.result||null;

            if(head){

                const v=tx.objectStore('versions').get(
                    h54VersionKey(key,seq??head.seq)
                );

                v.onsuccess=()=>{

                    version=v.result||null;
                };
            }
        };

        tx.oncomplete=()=>resolve({head,version});

        tx.onabort=()=>reject(
            tx.error||Error('Read aborted')
        );

        tx.onerror=()=>reject(
            tx.error||Error('Read failed')
        );
    });

    if(result.head&&!result.version)
        throw Error('Missing archived version');

    if(result.version){

        const {head,version:v}=result;

        if(
            v.key!==h54VersionKey(key,v.seq)
            ||v.seq!==(seq??head.seq)
            ||v.seq>head.seq
            ||await h50Hash(v.graph.scope)!==key
            ||head.base!==h54Json({
                base:v.graph.scope.base,
                preset:v.graph.scope.preset
            })
            ||(
                v.seq===head.seq
                &&v.graph.fingerprint!==head.fingerprint
            )
        )throw Error('Archive identity mismatch');

        await h54Validate(v.graph);
    }

    return result;
}

async function h54Heads(base){

    const db=await h54Open();

    return new Promise((resolve,reject)=>{

        const tx=db.transaction('heads','readonly');

        let rows=[];

        const r=tx.objectStore('heads')
            .index('base').getAll(base);

        r.onsuccess=()=>{rows=r.result;};

        tx.oncomplete=()=>resolve(
            rows.sort(
                (a,b)=>
                    h54Order(b.saved_at,a.saved_at)
                    ||h54Order(a.key,b.key)
            )
        );

        tx.onerror=()=>reject(tx.error);

        tx.onabort=()=>reject(
            tx.error||Error('Read aborted')
        );
    });
}

async function h54Save(result,expected){

    const {graph,impact}=result;

    await h54Validate(graph);

    const key=await h50Hash(graph.scope);

    const base=h54Json({
        base:graph.scope.base,
        preset:graph.scope.preset
    });

    const db=await h54Open();

    return new Promise((resolve,reject)=>{

        const tx=db.transaction(
            ['heads','versions'],'readwrite'
        );

        const heads=tx.objectStore('heads');

        const versions=tx.objectStore('versions');

        let out=null,problem=null;

        const r=heads.get(key);

        r.onsuccess=()=>{

            try{

                const prior=r.result||null;

                if(
                    (prior?.seq??0)!==(expected?.seq??0)
                    ||(prior?.fingerprint??null)!==
                        (expected?.fingerprint??null)
                )throw Error(
                    'Concurrent version: refresh and retry'
                );

                if(prior?.fingerprint===graph.fingerprint){

                    out={
                        key,seq:prior.seq,reused:true
                    };

                    return;
                }

                const seq=(prior?.seq??0)+1;

                if(seq>20)
                    throw Error(
                        'Version limit reached'
                    );

                const saved_at=new Date().toISOString();

                versions.add({
                    key:h54VersionKey(key,seq),
                    seq,saved_at,
                    parent_fingerprint:
                        prior?.fingerprint??null,
                    graph,impact
                });

                heads.put({
                    key,base,seq,saved_at,
                    fingerprint:graph.fingerprint,
                    scope:graph.scope
                });

                out={key,seq,reused:false};

            }catch(e){

                problem=e;

                tx.abort();
            }
        };

        tx.oncomplete=()=>resolve(out);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Save aborted')
        );
    });
}


function h54Panel(host,d,s){

    const scope=h50Scope(s);

    const synthesisKey=JSON.stringify(scope);

    const preset=d.profile?.preset||'generic';

    const base=h54Json({base:scope,preset});

    const box=E('details',null,'h54-panel');

    box.append(
        E('summary','Εξαρτήσεις και εκδόσεις έρευνας'),
        E('p',
            'Αποθήκευση της σύνθεσης, των εργασιών, '+
            'των υποθέσεων και των αξιολογήσεων '+
            'ως εκδόσιμος γράφος εξαρτήσεων.'),
        E('small',
            'Δημιούργησε ή ανανέωσε πρώτα τα αποτελέσματα '+
            'στις προηγούμενες μηχανές. Η παρούσα λειτουργία '+
            'αρχειοθετεί τα υπολογισμένα αποτελέσματα· '+
            'δεν ανακτά αυτόματα νέες ιστορικές πηγές.')
    );

    host.append(box);

    const include=E('input');

    include.type='checkbox';

    include.className='h54-include';

    const label=E('label');

    label.append(
        include,
        E('span',
            ' Συμπερίληψη υποθέσεων και διαθέσιμων '+
            'αναζητήσεων αντίθετων τεκμηρίων')
    );

    const message=E('p',null,'h54-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h54-output');

    const history=E('div',null,'h54-history');

    let serial=0;

    function live(token){

        return token===serial
            &&dialog.open
            &&box.isConnected
            &&JSON.stringify(h50Scope(S.get()))===
                synthesisKey;
    }

    function start(){

        const token=++serial;

        delete box.dataset.fingerprint;

        box.dataset.ready='false';

        output.replaceChildren();

        return token;
    }

    function show(version,key,impact=version.impact){

        const graph=version.graph;

        const counts={};

        for(const node of graph.nodes)
            counts[node.kind]=(counts[node.kind]||0)+1;

        box.dataset.key=key;

        box.dataset.seq=String(version.seq);

        box.dataset.fingerprint=graph.fingerprint;

        box.dataset.counts=JSON.stringify(counts);

        box.dataset.changed=JSON.stringify(
            impact.changed
        );

        box.dataset.reused=String(impact.reused.length);

        box.dataset.ready='true';

        output.replaceChildren();

        output.append(
            E('h4',
                'Αρχειοθετημένη έκδοση '+version.seq),
            E('p',
                graph.nodes.length+' κόμβοι · '+
                graph.roots.length+' κύρια αποτελέσματα'),
            E('p',
                impact.added.length+' νέοι · '+
                impact.changed.length+' τροποποιημένοι · '+
                impact.removed.length+' αφαιρεθέντες · '+
                impact.reused.length+' αμετάβλητοι'),
            E('small',
                'Αρχειοθετήθηκε: '+version.saved_at),
            E('small',
                'SHA-256: '+graph.fingerprint),
            E('small',
                'Η έκδοση είναι αποθηκευμένο snapshot, '+
                'όχι εγγύηση ότι οι σημερινές πηγές '+
                'παραμένουν αμετάβλητες.')
        );

        const map=new Map(
            graph.nodes.map(n=>[n.id,n])
        );

        const inspector=E('section',null,'h54-inspector');

        function inspect(id){

            const node=map.get(id);

            if(!node)throw Error('Unknown dependency');

            inspector.replaceChildren(
                E('h4',node.kind),
                E('small',node.id),
                E('small',node.fingerprint),
                E('p',
                    'Άμεσες εξαρτήσεις: '+node.deps.length),
                E('pre',
                    JSON.stringify(node.value,null,2))
            );

            const deps=E('div',null,'h54-dependencies');

            for(const dep of node.deps){

                const child=map.get(dep);

                deps.append(
                    B(
                        child.kind+' · '+child.id,
                        ()=>inspect(dep)
                    )
                );
            }

            inspector.append(deps);

            if(node.value.url)
                inspector.append(urlLink(node.value.url));

            if(node.value.pk!=null)
                inspector.append(
                    B(
                        'Αρχική καταχώριση',
                        ()=>detail(node.value.pk)
                    )
                );

            for(const p of node.value.pages||[])
                inspector.append(pageButton(p));

            if(node.kind==='raw_page'){
                const p=node.value;
                inspector.append(
                    B(
                        'Άνοιγμα πρωτογενούς σελίδας',
                        ()=>AG44.open(p.sha256,p.page)
                    )
                );
            }
        }

        for(const id of graph.roots){

            const node=map.get(id);

            const button=B(
                node.kind,
                ()=>inspect(id),
                'h54-root'
            );

            button.dataset.kind=node.kind;

            output.append(button);
        }

        const filter=E('input');

        filter.placeholder='Αναζήτηση κόμβων ή claim ID';

        filter.setAttribute(
            'aria-label','Αναζήτηση κόμβων εξάρτησης'
        );

        const matches=E('div',null,'h54-matches');

        function search(){

            const query=filter.value.trim().toLowerCase();

            const found=graph.nodes.filter(
                n=>n.id.toLowerCase().includes(query)
            );

            matches.replaceChildren(
                E('p',
                    Math.min(60,found.length)+' από '+
                    found.length+' κόμβους')
            );

            for(const node of found.slice(0,60))
                matches.append(
                    B(
                        node.kind+' · '+node.id,
                        ()=>inspect(node.id)
                    )
                );
        }

        output.append(
            filter,
            B('Αναζήτηση',search),
            matches,
            inspector
        );

        if(impact.changed.length||impact.removed.length){

            const changes=E('details');

            changes.append(
                E('summary','Μεταβολές εξαρτήσεων'),
                E('pre',JSON.stringify({
                    changed:impact.changed,
                    removed:impact.removed
                },null,2))
            );

            output.append(changes);
        }

        output.append(
            B(
                'Εξαγωγή πλήρους αρχειοθετημένου γράφου',
                async()=>{

                    await h54Validate(graph);

                    const payload={
                        schema:'atlas-dependency-archive-v54',
                        version,
                        historical_verification:false,
                        source_file_bytes_included:false
                    };

                    h50Download({
                        ...payload,
                        fingerprint:await h50Hash(payload)
                    });
                },
                'h54-export'
            )
        );

        message.textContent=
            'Η ακεραιότητα του γράφου επαληθεύτηκε.';
    }

    async function refreshHistory(){

        const heads=await h54Heads(base);

        if(!box.isConnected)return;

        history.replaceChildren();

        const select=E('select');

        select.className='h54-history-select';

        select.setAttribute(
            'aria-label','Αρχειοθετημένο ερευνητικό εύρος'
        );

        for(const h of heads){

            const option=E(
                'option',
                (
                    h.scope.hypothesis
                    ?'Σύνθεση και υποθέσεις'
                    :'Σύνθεση και εργασίες'
                )+' · '+h.scope.counters.length+
                ' αξιολογήσεις · '+h.seq+' εκδόσεις · '+
                h.key.slice(0,10)
            );

            option.value=h.key;

            select.append(option);
        }

        const seq=E('input');

        seq.type='number';

        seq.min='1';

        seq.max='20';

        seq.value='1';

        seq.className='h54-seq';

        seq.setAttribute(
            'aria-label','Αριθμός αρχειοθετημένης έκδοσης'
        );

        history.append(
            E('p',
                'Αποθηκευμένα ερευνητικά εύρη: '+heads.length),
            select,seq,
            B(
                'Άνοιγμα παλαιότερης έκδοσης',
                async()=>{

                    const token=start();

                    try{

                        const n=Number(seq.value);

                        if(
                            !select.value
                            ||!Number.isInteger(n)
                            ||n<1||n>20
                        )throw Error('Invalid version selection');

                        const v=await h54Read(
                            select.value,n
                        );

                        if(!live(token))return;

                        if(!v.version)
                            throw Error('Version not found');

                        show(v.version,select.value);

                    }catch(e){

                        if(live(token))
                            message.textContent=
                                String(e.message||e);
                    }
                },
                'h54-load'
            )
        );
    }

    async function capture(){

        const token=start();

        message.textContent='Κατασκευή γράφου εξαρτήσεων…';

        try{

            const current=h50Cache.get(synthesisKey);

            if(!current)
                throw Error(
                    'Δημιούργησε πρώτα την ιστορική σύνθεση.'
                );

            const syn=clone(current);

            let hyp=null;

            const counters=[];

            if(include.checked){

                const currentHyp=h51Cache.get(
                    h51Scope(s)
                )?.result;

                if(!currentHyp)
                    throw Error(
                        'Δημιούργησε πρώτα τις υποθέσεις.'
                    );

                hyp=clone(currentHyp);

                for(const h of hyp.candidates){

                    const model=h52Cache.get(
                        hyp.fingerprint+':'+h.id
                    );

                    if(model?.result){

                        counters.push({
                            result:clone(model.result),
                            reviews:clone(model.reviews)
                        });
                    }
                }
            }

            const plan=await h53Build(syn,preset);

            if(!live(token))return;

            const spec=h54Specs(
                syn,plan,hyp,counters
            );

            const key=await h50Hash(spec.scope);

            const prior=await h54Read(key);

            const result=await h54Build(
                spec,prior.version?.graph||null
            );

            if(!live(token))return;

            if(
                h50Cache.get(synthesisKey)?.fingerprint!==
                    syn.fingerprint
            )throw Error('Η σύνθεση μεταβλήθηκε.');

            const saved=await h54Save(
                result,prior.head
            );

            const stored=await h54Read(
                saved.key,saved.seq
            );

            if(!live(token))return;

            show(
                stored.version,
                saved.key,
                result.impact
            );

            message.textContent=saved.reused
                ?'Ίδιο αποτύπωμα: δεν δημιουργήθηκε διπλή έκδοση.'
                :'Δημιουργήθηκε νέα αμετάβλητη έκδοση.';

            await refreshHistory();

        }catch(e){

            if(live(token))
                message.textContent=String(e.message||e);
        }
    }

    box.append(
        label,
        B(
            'Αρχειοθέτηση / έλεγχος αλλαγών',
            capture,
            'h54-run'
        ),
        B(
            'Ιστορικό εκδόσεων',
            refreshHistory,
            'h54-history-button'
        ),
        message,
        history,
        output
    );
}




/* ATLAS 5.0F INTEGRATED RESEARCH INTELLIGENCE */

async function h55Pages(fetch,p,limit,guard,complete=true){

    const first=await fetch({...p,offset:0});

    guard();

    if(!Number.isInteger(first.total)||first.total<0)

        throw Error('Invalid total');

    if(complete&&first.total>limit)

        throw Error('Scope exceeds '+limit);

    const count=Math.min(first.total,limit),rows=[];

    for(let offset=0;offset<count;offset+=25){

        const page=offset===0

            ?first

            :await fetch({...p,offset});

        guard();

        if(

            page.total!==first.total

            ||!Array.isArray(page.rows)

            ||(first.fingerprint&&

                page.fingerprint!==first.fingerprint)

        )throw Error('Page scope changed');

        if(p.id&&page.node&&page.node.id!==p.id)

            throw Error('Entity mismatch');

        if(page.rows.length!==Math.min(25,count-offset))

            throw Error('Incomplete page');

        rows.push(...page.rows);
    }

    const last=await fetch({...p,offset:0});

    guard();

    if(h54Json(last)!==h54Json(first))

        throw Error('Initial page changed');

    return {first,rows};
}


async function h55Collect(fetch,scope,preset,o,guard){

    if(

        scope.world!=='historical'

        ||!scope.id

        ||!['','accepted'].includes(o.review)

    )throw Error('Invalid scope');

    const p={

        id:scope.id,

        year:scope.year,

        category:scope.category,

        offset:0
    };

    const initial=await fetch({

        ...p,mode:'ux04_context'
    });

    guard();

    const a=await h55Pages(

        fetch,

        {...p,mode:'ux02_context'},

        500,guard
    );

    if(

        a.first.total!==initial.total

        ||a.first.node.id!==scope.id

        ||initial.node.id!==scope.id

    )throw Error('Synthesis scope changed');

    const final=await fetch({

        ...p,mode:'ux04_context'
    });

    guard();

    if(final.desk.fingerprint!==initial.desk.fingerprint)

        throw Error('Desk scope changed');

    const syn=await h50Build(

        scope,initial.desk,a.rows
    );

    guard();

    const plan=await h53Build(syn,preset);

    guard();

    const t={

        mode:'temporal_discovery',

        id:scope.id,

        when:scope.year,

        layer:scope.category,

        review:o.review
    };

    const b=await h55Pages(fetch,t,500,guard);

    for(const k of ['id','when','layer','review']){

        if(b.first.definition[k]!==t[k])

            throw Error('Hypothesis scope changed');
    }

    const hyp=await h51Build(b.first,b.rows);

    guard();

    const counters=[];

    if(o.counter&&hyp.candidates.length){

        const h=o.hid

            ?hyp.candidates.find(x=>x.id===o.hid)

            :hyp.candidates[0];

        if(!h)

            throw Error(

                'Selected hypothesis no longer belongs to this scope'
            );

        const scans=[];

        for(const id of [h.seed.id,h.target.id]){

            const z=await h55Pages(

                fetch,

                {

                    mode:'ux02_context',

                    id,year:'',category:''
                },

                200,guard,false
            );

            if(z.first.node.id!==id)

                throw Error('Counter scan entity mismatch');

            scans.push({

                id,

                total:z.first.total,

                limit:200,

                rows:z.rows
            });
        }

        const structured=h52Classify(h,scans);

        const searches=[];

        const q=o.q.trim()||h.seed.label.slice(0,120);

        const other=o.other.trim()||h.target.label.slice(0,120);

        const rival=o.rival.trim();

        const valid=v=>

            v.length<=120&&/[\p{L}\p{N}]/u.test(v);

        if(!valid(q)||!valid(other)||(rival&&!valid(rival)))

            throw Error('Invalid evidence phrase');

        for(const [kind,term] of [

            ['context',other],

            ['alternative',rival]
        ]){

            if(!term)continue;

            const args={

                mode:'primary_evidence_discovery',

                id:h.seed.id,

                q,

                other:term,

                scope:'all',

                offset:0
            };

            const response=await fetch(args);

            guard();

            if(

                response.definition.id!==args.id

                ||response.definition.q!==q

                ||response.definition.other!==term

            )throw Error('Evidence scope mismatch');

            searches.push({kind,response});
        }

        const payload={

            method:'5.0C',

            parent_fingerprint:hyp.fingerprint,

            hypothesis:h,

            scans,

            structured,

            searches,

            historical_verification:false,

            automatic_verdict:false,

            source_independence_verified:false,

            transactional_snapshot:false,

            limits:{

                records_per_entity:200,

                pages_per_search:25
            }
        };

        const result={

            ...payload,

            fingerprint:await h50Hash(payload)
        };

        guard();

        counters.push({result,reviews:{}});

    }else if(o.counter&&o.hid){

        throw Error('Selected hypothesis unavailable');
    }

    return {syn,plan,hyp,counters};
}


function h55Extend(spec,plan,journals){

    if(journals.length!==plan.tasks.length)

        throw Error('Missing task journals');

    const nodes=[...spec.nodes];

    const roots=[...spec.roots];

    const ids=new Set(nodes.map(n=>n.id));

    const deps=[];

    for(let i=0;i<plan.tasks.length;i++){

        const t=plan.tasks[i],j=journals[i];

        const dep=h54Id('task',t.id);

        const id=h54Id('task_journal',t.id);

        if(

            !ids.has(dep)

            ||ids.has(id)

            ||j.task_id!==t.id

            ||j.input!==t.input

            ||j.world!==plan.scope.world

        )throw Error('Journal dependency mismatch');

        nodes.push({

            id,

            kind:'task_journal',

            value:j,

            deps:[dep]
        });

        ids.add(id);

        deps.push(id);
    }

    const id=h54Id('task_progress');

    const parent=h54Id('research_plan');

    if(

        ids.has(id)

        ||!ids.has(parent)

        ||nodes.length+1>10000

    )throw Error('Invalid progress root');

    nodes.push({

        id,

        kind:'task_progress',

        value:{

            method:'5.0F',

            task_total:journals.length
        },

        deps:[parent,...deps].sort(h54Order)
    });

    roots.push(id);

    return {

        scope:{

            ...spec.scope,

            workflow:'5.0F'
        },

        nodes,

        roots
    };
}


async function h55Prepare(bundle,guard){

    const b=clone(bundle);

    const journals=[];

    for(const task of b.plan.tasks){

        journals.push(await h53Journal(task));

        guard();
    }

    function spec(){

        return h55Extend(

            h54Specs(

                b.syn,b.plan,b.hyp,b.counters
            ),

            b.plan,journals
        );
    }

    let definition=spec();

    const key=await h50Hash(definition.scope);

    const prior=await h54Read(key);

    guard();

    const oldNodes=new Map(

        (prior.version?.graph.nodes||[])

            .map(n=>[n.id,n])
    );

    // Reuse researcher reviews only when bound to
    // the identical counterevidence result.

    for(const item of b.counters){

        const v=item.result;

        const hid=v.hypothesis.id;

        const old=oldNodes.get(

            h54Id('counterevidence',hid)
        );

        const reviews=oldNodes.get(

            h54Id('researcher_reviews',hid)
        );

        if(old?.value.fingerprint===v.fingerprint){

            Object.assign(

                item.reviews,

                clone(reviews?.value||{})
            );
        }

        const live=h52Cache.get(

            b.hyp.fingerprint+':'+hid
        );

        if(live?.result?.fingerprint===v.fingerprint){

            Object.assign(

                item.reviews,

                clone(live.reviews||{})
            );
        }
    }

    definition=spec();

    const result=await h54Build(

        definition,

        prior.version?.graph||null
    );

    guard();

    return {

        bundle:b,

        journals,

        result,

        prior:prior.head,

        key,

        archived:null
    };
}


const h55Cache=new Map();

function h55Panel(host,d,s){

    const scope=h50Scope(s);

    const key=h54Json(scope);

    const preset=d.profile?.preset||'generic';

    const box=E('details',null,'h55-panel');

    box.append(

        E('summary','Ενιαία ιστορική έρευνα'),

        E('p',

            'Σύνθεση, υποθέσεις, ερευνητικές εργασίες '+

            'και τεκμήρια σε μία διαδικασία.'),

        E('small',

            'Η διαδικασία εξετάζει την επιλεγμένη οντότητα '+

            'και όχι ολόκληρη την ιστορική βάση. '+

            'Οι υποθέσεις παραμένουν διακριτές από τα γεγονότα.')
    );

    host.append(box);

    if(

        s.world!=='historical'

        ||!['','family','ownership','roles','finance',

            'institutions','other'].includes(s.facet)

    ){

        box.append(E(

            'p',

            'Η θεματική δεν υποστηρίζεται ακόμη '+

            'από όλες τις μηχανές.'
        ));

        return;
    }

    if(!h55Cache.has(key)){

        if(h55Cache.size>=6)

            h55Cache.delete(h55Cache.keys().next().value);

        h55Cache.set(key,{

            options:{

                review:'',

                counter:true,

                hid:'',

                q:'',

                other:'',

                rival:''
            },

            candidates:[],

            current:null
        });
    }

    const model=h55Cache.get(key);

    const controls=E('div',null,'h55-controls');

    const review=options([

        ['','Όλες οι επιλέξιμες σχέσεις'],

        ['accepted','Μόνο αποδεκτές σχέσεις']

    ],'Εύρος παραγωγής υποθέσεων');

    review.className='h55-review';

    review.value=model.options.review;

    const counter=E('input');

    counter.type='checkbox';

    counter.className='h55-counter';

    counter.checked=model.options.counter;

    const counterLabel=E('label');

    counterLabel.append(

        counter,

        E('span','Αναζήτηση αντίθετων τεκμηρίων')
    );

    const hypothesis=E('select');

    hypothesis.className='h55-hypothesis';

    hypothesis.setAttribute(

        'aria-label','Υπόθεση προς διερεύνηση'
    );

    function populate(){

        hypothesis.replaceChildren();

        const auto=E(

            'option',

            'Πρώτη επιλέξιμη υπόθεση στο μοντέλο'
        );

        auto.value='';

        hypothesis.append(auto);

        for(const h of model.candidates){

            const o=E(

                'option',

                h.middle.label+' — '+h.target.label
            );

            o.value=h.id;

            hypothesis.append(o);
        }

        hypothesis.value=model.options.hid||'';
    }

    populate();

    function field(cls,label,value){

        const e=E('input');

        e.className=cls;

        e.maxLength=120;

        e.placeholder=label;

        e.value=value;

        e.setAttribute('aria-label',label);

        return e;
    }

    const phrase=field(

        'h55-phrase',

        'Κύρια φράση (αυτόματη αν είναι κενή)',

        model.options.q
    );

    const other=field(

        'h55-other',

        'Δεύτερη φράση (αυτόματη αν είναι κενή)',

        model.options.other
    );

    const rival=field(

        'h55-rival',

        'Προαιρετική εναλλακτική αναζήτηση',

        model.options.rival
    );

    const message=E('p',null,'h55-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h55-output');

    let serial=0;

    function guard(token){

        if(

            token!==serial

            ||!box.isConnected

            ||!dialog.open

            ||h54Json(h50Scope(S.get()))!==key

        )throw Error('Research context changed');
    }

    function readOptions(){

        return {

            review:review.value,

            counter:counter.checked,

            hid:hypothesis.value,

            q:phrase.value,

            other:other.value,

            rival:rival.value
        };
    }

    function clear(){

        serial++;

        model.options=readOptions();

        model.current=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archivedSeq;

        box.dataset.ready='false';
    }

    for(const e of [review,counter,hypothesis])

        e.addEventListener('change',clear);

    for(const e of [phrase,other,rival])

        e.addEventListener('input',clear);

    function show(current){

        output.replaceChildren();

        const b=current.bundle;

        const graph=current.result.graph;

        const impact=current.result.impact;

        const counts={};

        for(const n of graph.nodes)

            counts[n.kind]=(counts[n.kind]||0)+1;

        box.dataset.fingerprint=graph.fingerprint;

        box.dataset.counts=JSON.stringify(counts);

        box.dataset.changed=JSON.stringify(impact.changed);

        box.dataset.reused=String(impact.reused.length);

        box.dataset.ready='true';

        delete box.dataset.archivedSeq;

        if(current.archived){

            box.dataset.archivedSeq=

                String(current.archived.seq);
        }

        const overview=E('div',null,'h55-metrics');

        for(const [label,value] of [

            ['Καταχωρίσεις',b.syn.claim_total],

            ['Υποθέσεις',b.hyp.candidates.length],

            ['Εργασίες',b.plan.tasks.length],

            ['Κόμβοι εξάρτησης',graph.nodes.length]
        ]){

            const metric=E('article');

            metric.append(

                E('strong',String(value)),

                E('span',label)
            );

            overview.append(metric);
        }

        output.append(

            overview,

            E('p',

                b.hyp.paths.length+

                ' εξετασμένες χρονικές διαδρομές.'),

            E('p',

                impact.added.length+' νέοι · '+

                impact.changed.length+' τροποποιημένοι · '+

                impact.removed.length+' αφαιρεθέντες · '+

                impact.reused.length+' αμετάβλητοι κόμβοι.'),

            E('small',

                'Η επιλογή αποδεκτών σχέσεων αφορά '+

                'τις υποθέσεις. Η σύνθεση διατηρεί '+

                'τις αρχικές αξιολογήσεις των καταχωρίσεων.')
        );

        if(b.hyp.structural_truncated){

            output.append(E(

                'strong',

                'Η δομική αναζήτηση έχει περιορισμένη κάλυψη.'
            ));
        }

        const synthesis=E('details');

        synthesis.append(E(

            'summary','Θεματικές ενότητες σύνθεσης'
        ));

        for(const section of b.syn.sections){

            synthesis.append(E(

                'p',

                (cats[section.category]||section.category)+

                ' · '+section.records.length
            ));
        }

        const hypotheses=E('details');

        hypotheses.append(E(

            'summary',

            'Ερευνητικές υποθέσεις ('+

            b.hyp.candidates.length+')'
        ));

        for(const h of b.hyp.candidates){

            const row=E('article',null,'h55-candidate');

            row.dataset.hypothesisId=h.id;

            row.append(

                E('strong',

                    h.seed.label+' — '+

                    h.middle.label+' — '+h.target.label),

                E('p',h.temporal_status),

                E('small',

                    'Μη αξιολογημένη ερευνητική υπόθεση'),

                E('p',

                    'Εναλλακτική εξήγηση: δύο ανεξάρτητες '+

                    'σχέσεις χωρίς κοινή δραστηριότητα.')
            );

            for(const r of [h.example.left,h.example.right]){

                row.append(E('small','Claim ID: '+r.id));

                if(r.pk!=null)

                    row.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));

                if(r.url)row.append(urlLink(r.url));

                for(const p of r.pages||[])

                    row.append(pageButton(p));
            }

            hypotheses.append(row);
        }

        output.append(synthesis,hypotheses);

        const tasks=E('details',null,'h55-tasks');

        tasks.append(E(

            'summary','Ερευνητικό πρόγραμμα και πρόοδος'
        ));

        for(let i=0;i<b.plan.tasks.length;i++){

            const task=b.plan.tasks[i];

            const journal=current.journals[i];

            const latest=journal.events.at(-1);

            const card=E('article',null,'h55-task');

            card.dataset.taskId=task.id;

            card.dataset.revisions=String(

                journal.events.length
            );

            card.append(

                E('strong',task.title),

                E('p',

                    (cats[task.category]||task.category)+

                    ' · '+task.claim_ids.length+

                    ' καταχωρίσεις · P='+task.priority),

                E('small',

                    'Κατάσταση: '+

                    (latest?.state||'planned')+

                    ' · Αναθεωρήσεις: '+journal.events.length)
            );

            const state=options([

                ['planned','Προς διερεύνηση'],

                ['in_progress','Σε εξέλιξη'],

                ['investigated','Εξετάστηκε'],

                ['deferred','Αναβλήθηκε']

            ],'Κατάσταση εργασίας');

            state.className='h55-task-state';

            state.value=latest?.state||'planned';

            const note=E('textarea');

            note.maxLength=1000;

            note.placeholder='Αιτιολόγηση προόδου';

            note.setAttribute(

                'aria-label','Αιτιολόγηση προόδου'
            );

            card.append(

                state,note,

                B(

                    'Αποθήκευση προόδου και ενημέρωση γράφου',

                    async()=>{

                        if(model.current!==current)

                            throw Error('Stale research result');

                        const token=++serial;

                        guard(token);

                        await h53Journal(

                            task,state.value,note.value
                        );

                        guard(token);

                        const next=await h55Prepare(

                            b,()=>guard(token)
                        );

                        guard(token);

                        model.current=next;

                        show(next);

                        message.textContent=

                            'Η πρόοδος αποθηκεύτηκε. '+

                            'Ο γράφος ενημερώθηκε χωρίς '+

                            'νέα ιστορική αναζήτηση.';
                    },

                    'h55-task-save'
                )
            );

            tasks.append(card);
        }

        output.append(tasks);

        for(const item of b.counters){

            const evidence=E('details',null,'h55-evidence');

            evidence.append(E(

                'summary',

                'Τεκμήρια για '+

                item.result.hypothesis.target.label
            ));

            for(const hit of item.result.structured){

                const r=hit.record;

                evidence.append(

                    E('p',hit.kind+' · '+claimText(r)),

                    E('small',r.id)
                );

                if(r.pk!=null)

                    evidence.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));
            }

            for(const branch of item.result.searches){

                const group=E(

                    'section',null,'h55-branch'
                );

                group.dataset.branch=branch.kind;

                group.dataset.total=String(

                    branch.response.total
                );

                group.append(

                    E('h4',branch.kind),

                    E('p',

                        branch.response.definition.q+

                        ' / '+branch.response.definition.other),

                    E('p',

                        branch.response.rows.length+' από '+

                        branch.response.total+' σελίδες')
                );

                for(const r of branch.response.rows){

                    const btn=B(

                        'Σελίδα '+r.page+' · '+r.snippet,

                        ()=>{

                            if(model.current!==current)

                                throw Error('Stale result');

                            S.raw({

                                ...r,

                                definition:

                                    branch.response.definition,

                                entityLabel:d.node.label
                            });

                            return render();
                        },

                        'h55-source'
                    );

                    btn.dataset.sha256=r.sha256;

                    btn.dataset.page=String(r.page);

                    btn.dataset.bodyHash=r.body_hash;

                    group.append(btn);
                }

                evidence.append(group);
            }

            evidence.append(E(

                'small',

                'Οι σελίδες είναι υποψήφια τεκμήρια, '+

                'όχι αυτόματα επαληθευμένες αντιφάσεις.'
            ));

            output.append(evidence);
        }

        output.append(

            E('small',

                'SHA-256: '+graph.fingerprint),

            E('small',

                'Αποθηκευμένο ερευνητικό στιγμιότυπο, '+

                'όχι ενιαία συναλλαγή ιστορικής βάσης. '+

                'Η ενημέρωση προόδου δεν επανελέγχει πηγές.'),

            B(

                'Αρχειοθέτηση ενιαίου φακέλου',

                async()=>{

                    if(model.current!==current)

                        throw Error('Stale research result');

                    const token=++serial;

                    guard(token);

                    const saved=await h54Save(

                        current.result,current.prior
                    );

                    const stored=await h54Read(

                        saved.key,saved.seq
                    );

                    guard(token);

                    if(

                        stored.version.graph.fingerprint

                            !==graph.fingerprint

                    )throw Error('Archived graph mismatch');

                    current.prior=stored.head;

                    current.archived=saved;

                    show(current);

                    message.textContent=

                        'Αρχειοθετημένη έκδοση '+saved.seq+

                        (saved.reused

                            ?' · Δεν δημιουργήθηκε διπλότυπο.'

                            :' · Νέα έκδοση.');
                },

                'h55-archive'
            ),

            B(

                'Εξαγωγή ενιαίου ερευνητικού φακέλου',

                async()=>{

                    await h54Validate(graph);

                    const payload={

                        schema:'atlas-research-intelligence-v55',

                        bundle:b,

                        journals:current.journals,

                        graph,

                        archived:current.archived,

                        historical_verification:false,

                        full_source_bytes_included:false
                    };

                    h50Download({

                        ...payload,

                        fingerprint:await h50Hash(payload)
                    });
                },

                'h55-export'
            )
        );
    }

    async function run(){

        clear();

        const token=serial;

        const o=model.options;

        message.textContent='Εκτέλεση ενιαίας έρευνας…';

        try{

            const bundle=await h55Collect(

                async p=>{

                    guard(token);

                    message.textContent=

                        'Ανάκτηση: '+p.mode+

                        ' · '+(p.offset||0);

                    return req(p);
                },

                scope,preset,o,

                ()=>guard(token)
            );

            const current=await h55Prepare(

                bundle,()=>guard(token)
            );

            guard(token);

            model.candidates=bundle.hyp.candidates;

            populate();

            model.current=current;

            show(current);

            message.textContent=

                'Η ενιαία ιστορική έρευνα ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    controls.append(

        review,counterLabel,hypothesis,

        phrase,other,rival
    );

    box.append(

        controls,

        B(

            'Εκτέλεση ενιαίας ιστορικής έρευνας',

            run,

            'h55-run'
        ),

        message,output
    );

    if(model.current)show(model.current);
}




/* ATLAS 6.0A COMPUTATIONAL HISTORICAL LABORATORY */

function h60Check(scope,g){

    if(
        scope.world!=='historical'
        ||g.method!=='TB150-UX03B'
        ||g.unsupported_layer!==false
        ||g.historical_verification!==false
        ||g.membership_inferred!==false
        ||g.year!==scope.year
        ||g.layer!==scope.category
        ||g.review!==scope.review
        ||g.members.length!==1
        ||g.members[0]!==scope.id
        ||!Array.isArray(g.nodes)
        ||!Array.isArray(g.edges)
        ||g.nodes.length<1
        ||g.nodes.length>80
        ||!/^[a-f0-9]{64}$/.test(g.fingerprint)
    )throw Error('Invalid historical snapshot scope');

    const ids=new Set(g.nodes.map(n=>n.id));

    if(
        ids.size!==g.nodes.length
        ||!ids.has(scope.id)
        ||g.nodes.some(n=>
            typeof n.id!=='string'
            ||!n.id
            ||n.member!==(n.id===scope.id)
        )
    )throw Error('Invalid node set');

    const pairs=new Set(),claims=new Set();

    for(const e of g.edges){

        const key=JSON.stringify([e.a,e.b].sort());

        if(
            e.a===e.b
            ||!ids.has(e.a)
            ||!ids.has(e.b)
            ||pairs.has(key)
            ||!Array.isArray(e.claims)
            ||!e.claims.length
        )throw Error('Invalid edge set');

        pairs.add(key);

        for(const r of e.claims){

            if(
                typeof r.id!=='string'
                ||!r.id
                ||claims.has(r.id)
                ||!(
                    (r.subject===e.a&&r.object===e.b)
                    ||(r.subject===e.b&&r.object===e.a)
                )
            )throw Error('Invalid claim endpoints');

            claims.add(r.id);
        }
    }

    if(
        claims.size!==g.claim_total
        ||![g.boundary_edges,g.omitted_candidates]
            .every(x=>Number.isSafeInteger(x)&&x>=0)
    )throw Error('Invalid graph coverage');
}

const h60Pairs=n=>n*(n-1)/2;

function h60Measure(g,removed=null){

    const ids=g.nodes.map(n=>n.id)
        .filter(id=>id!==removed);

    const adj=new Map(ids.map(id=>[id,[]]));

    let edges=0;

    for(const e of g.edges){

        if(!adj.has(e.a)||!adj.has(e.b))continue;

        adj.get(e.a).push(e.b);

        adj.get(e.b).push(e.a);

        edges++;
    }

    const seen=new Set(),sizes=[];

    let connected=0,isolates=0;

    const sizeByNode=new Map();

    for(const id of ids){

        if(seen.has(id))continue;

        const component=[id];

        seen.add(id);

        for(let i=0;i<component.length;i++){

            for(const peer of adj.get(component[i])){

                if(!seen.has(peer)){

                    seen.add(peer);

                    component.push(peer);
                }
            }
        }

        const n=component.length;

        sizes.push(n);

        connected+=h60Pairs(n);

        if(n===1)isolates++;

        for(const x of component)

            sizeByNode.set(x,n);
    }

    sizes.sort((a,b)=>b-a);

    return {

        nodes:ids.length,
        edges,
        components:sizes,
        connected_pairs:connected,
        isolates,
        largest:sizes[0]||0,
        sizeByNode
    };
}

async function h60Experiment(scope,g,target){

    h60Check(scope,g);

    if(!g.nodes.some(n=>n.id===target))

        throw Error('Unknown scenario node');

    const {sizeByNode,...baseline}=h60Measure(g);

    const sweep=g.nodes.map(n=>{

        const {
            sizeByNode:ignored,...after
        }=h60Measure(g,n.id);

        const endpoint_loss=sizeByNode.get(n.id)-1;

        const lost_pairs=

            baseline.connected_pairs-after.connected_pairs;

        const fragmentation=lost_pairs-endpoint_loss;

        if(fragmentation<0)

            throw Error('Pair accounting mismatch');

        return {

            id:n.id,
            after,
            endpoint_loss,
            lost_pairs,
            fragmentation
        };

    }).sort((a,b)=>

        b.fragmentation-a.fragmentation

        ||(a.id<b.id?-1:a.id>b.id?1:0)
    );

    const input={scope,system:g};

    const result={

        method:'6.0A-node-removal-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{

            target,

            intervention:'delete_one_vertex_and_incident_edges',

            seed:null
        },

        estimand:

            'lost undirected connected pairs in the frozen induced graph',

        units:'nodes, edges, unordered vertex pairs',

        baseline,

        denominator_pairs:h60Pairs(baseline.nodes),

        selected:sweep.find(r=>r.id===target),

        sweep,

        missingness:{

            boundary_edges:g.boundary_edges,

            omitted_candidates:g.omitted_candidates,

            node_cap:g.node_cap
        },

        assumptions:[

            'Unweighted undirected simple graph; recorded relations only.',

            'Fixed induced node set; no rewiring or behavioral response.',

            'All surviving nodes retain their original identities.'
        ],

        limitations:[

            'Topology sensitivity only; not a causal estimate, economic loss or historical event.',

            'Coverage, temporal and identity uncertainties remain; no inference outside the frozen graph.',

            'No primary source bytes embedded.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {

        ...result,

        fingerprint:await h50Hash(result)
    };
}


async function h60Verify(run){

    if(

        run.world!=='synthetic'

        ||run.method!=='6.0A-node-removal-v1'

    )throw Error('Invalid experiment archive');

    const rebuilt=await h60Experiment(

        run.input.scope,

        run.input.system,

        run.parameters.target
    );

    if(h54Json(rebuilt)!==h54Json(run))

        throw Error('Experiment integrity mismatch');

    return rebuilt;
}


let h60DB=null;

function h60Open(){

    if(h60DB)return h60DB;

    h60DB=new Promise((resolve,reject)=>{

        const request=indexedDB.open(

            'atlas.synthetic.laboratory.v60',1
        );

        request.onupgradeneeded=()=>{

            request.result.createObjectStore(

                'runs',{keyPath:'fingerprint'}

            ).createIndex('scopeKey','scopeKey');
        };

        request.onsuccess=()=>{

            const db=request.result;

            db.onversionchange=()=>{

                db.close();

                h60DB=null;
            };

            resolve(db);
        };

        request.onerror=()=>reject(request.error);

        request.onblocked=()=>reject(

            Error('Synthetic laboratory storage blocked')
        );
    });

    h60DB.catch(()=>{h60DB=null;});

    return h60DB;
}


async function h60Catalog(scope){

    const db=await h60Open();

    const key=h54Json(scope);

    return new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readonly');

        let rows=[];

        const request=tx.objectStore('runs')

            .index('scopeKey').getAll(key);

        request.onsuccess=()=>{rows=request.result;};

        tx.oncomplete=()=>resolve(

            rows.sort((a,b)=>

                b.saved_at.localeCompare(a.saved_at)

                ||a.fingerprint.localeCompare(b.fingerprint)
            )
        );

        tx.onerror=()=>reject(tx.error);

        tx.onabort=()=>reject(

            tx.error||Error('Catalog read aborted')
        );
    });
}


async function h60Save(run){

    await h60Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={

        fingerprint:run.fingerprint,

        world:'synthetic',

        scopeKey,

        saved_at:new Date().toISOString(),

        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const existing=store.get(run.fingerprint);

        existing.onsuccess=()=>{

            if(existing.result){

                saved={

                    created:false,

                    record:existing.result
                };

                return;
            }

            const count=store.index('scopeKey')

                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(

                        'Experiment archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(

            problem||tx.error||Error('Archive aborted')
        );
    });

    if(

        result.record.world!=='synthetic'

        ||result.record.scopeKey!==scopeKey

        ||result.record.fingerprint!==run.fingerprint

    )throw Error('Archive identity mismatch');

    await h60Verify(result.record.run);

    return result;
}


function h60Download(run){

    const blob=new Blob(

        [JSON.stringify(run,null,2)],

        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;

    a.download=

        'atlas-synthetic-experiment-'+

        run.fingerprint.slice(0,16)+'.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(()=>URL.revokeObjectURL(url),1000);
}


const h60Cache=new Map();

function h60Panel(host,d,s){

    const base=h50Scope(s);

    const key=h54Json(base);

    const box=E('details',null,'h60-panel');

    box.append(

        E('summary','Υπολογιστικό ιστορικό εργαστήριο'),

        E('p',

            'Πείραμα ευαισθησίας πάνω σε παγωμένο '+

            'στιγμιότυπο του καταγεγραμμένου δικτύου.'),

        E('strong',

            'ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — όχι ιστορικό γεγονός')
    );

    host.append(box);

    if(

        base.world!=='historical'

        ||!['','family','ownership','roles','finance',

            'institutions','other'].includes(base.category)

    ){

        box.append(E(

            'p',

            'Το συγκεκριμένο εύρος δεν υποστηρίζεται '+

            'από το μοντέλο δικτύου.'
        ));

        return;
    }

    if(!h60Cache.has(key)){

        if(h60Cache.size>=6)

            h60Cache.delete(h60Cache.keys().next().value);

        h60Cache.set(key,{

            review:'',

            run:null
        });
    }

    const model=h60Cache.get(key);

    const review=options([

        ['','Όλες οι επιλέξιμες σχέσεις'],

        ['accepted','Μόνο αποδεκτές σχέσεις']

    ],'Εύρος ιστορικού στιγμιοτύπου');

    review.className='h60-review';

    review.value=model.review;

    const message=E('p',null,'h60-message');

    message.setAttribute('role','status');

    const history=E('div',null,'h60-history');

    const output=E('div',null,'h60-output');

    let serial=0;

    function scope(){

        return {

            ...base,

            review:review.value
        };
    }

    function guard(token){

        if(

            token!==serial

            ||!box.isConnected

            ||!dialog.open

            ||h54Json(h50Scope(S.get()))!==key

        )throw Error('Experiment context changed');
    }

    function clear(){

        serial++;

        model.review=review.value;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.target;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    review.addEventListener('change',()=>{

        clear();

        history.replaceChildren();

        message.textContent=

            'Το ιστορικό εύρος άλλαξε. '+

            'Απαιτείται νέο στιγμιότυπο.';
    });

    function show(run){

        output.replaceChildren();

        const g=run.input.system;

        const selected=run.selected;

        const baseline=run.baseline;

        const nodes=new Map(

            g.nodes.map(n=>[n.id,n])
        );

        box.dataset.ready='true';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.target=run.parameters.target;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.world='synthetic';

        box.dataset.baseline=JSON.stringify(baseline);

        box.dataset.sweep=JSON.stringify(run.sweep);

        delete box.dataset.archived;

        const banner=E(

            'div',null,'h60-synthetic'
        );

        banner.append(

            E('strong','Υποθετικό πείραμα'),

            E('p',

                'Δεν τροποποιείται το ιστορικό δίκτυο. '+

                'Η αφαίρεση κόμβου αποτελεί αποκλειστικά '+

                'μαθηματική παρέμβαση στο παγωμένο μοντέλο.')
        );

        const target=E('select');

        target.className='h60-target';

        target.setAttribute(

            'aria-label','Κόμβος υποθετικής αφαίρεσης'
        );

        for(const n of g.nodes){

            const o=E('option',n.label||n.id);

            o.value=n.id;

            target.append(o);
        }

        target.value=run.parameters.target;

        target.addEventListener('change',async()=>{

            const chosen=target.value;

            const token=++serial;

            box.dataset.ready='false';

            delete box.dataset.archived;

            try{

                const next=await h60Experiment(

                    run.input.scope,

                    run.input.system,

                    chosen
                );

                guard(token);

                model.run=next;

                show(next);

                message.textContent=

                    'Το πείραμα υπολογίστηκε '+

                    'χωρίς νέα ιστορική ανάκτηση.';

            }catch(e){

                if(token===serial&&box.isConnected){

                    model.run=null;

                    output.replaceChildren();

                    delete box.dataset.fingerprint;

                    message.textContent=

                        String(e.message||e);
                }
            }
        });

        const metrics=E('div',null,'h60-metrics');

        for(const [label,value] of [

            ['Ιστορικοί κόμβοι',baseline.nodes],

            ['Ιστορικές ακμές',baseline.edges],

            ['Συνδεδεμένα ζεύγη πριν',

                baseline.connected_pairs],

            ['Συνδεδεμένα ζεύγη μετά',

                selected.after.connected_pairs]

        ]){

            const metric=E('article');

            metric.append(

                E('strong',String(value)),

                E('span',label)
            );

            metrics.append(metric);
        }

        output.append(

            banner,

            E('h4','Παράμετρος πειράματος'),

            target,

            metrics,

            E('p',

                'Απώλεια ζευγών λόγω του αφαιρεθέντος '+

                'κόμβου: '+selected.endpoint_loss),

            E('p',

                'Πρόσθετη αποσύνδεση μεταξύ των '+

                'εναπομεινάντων κόμβων: '+

                selected.fragmentation),

            E('p',

                'Μέγιστη συνδεδεμένη συνιστώσα: '+

                baseline.largest+' → '+

                selected.after.largest),

            E('p',

                'Σταθερός αρχικός παρονομαστής: '+

                run.denominator_pairs+' πιθανά ζεύγη.')
        );

        const sweep=E('details');

        sweep.append(E(

            'summary',

            'Ανάλυση ευαισθησίας όλων των κόμβων'
        ));

        const scroll=E('div',null,'h60-scroll');

        const table=E('table',null,'h60-table');

        const head=E('thead');

        const tr=E('tr');

        for(const label of [

            'Υποθετική αφαίρεση',

            'Χαμένα ζεύγη',

            'Πρόσθετη αποσύνδεση',

            'Μεγαλύτερη συνιστώσα'

        ]){

            const th=E('th',label);

            th.scope='col';

            tr.append(th);
        }

        head.append(tr);

        table.append(head);

        const body=E('tbody');

        for(const row of run.sweep){

            const tr=E('tr');

            tr.dataset.nodeId=row.id;

            const name=E(

                'th',

                nodes.get(row.id).label||row.id
            );

            name.scope='row';

            tr.append(

                name,

                E('td',String(row.lost_pairs)),

                E('td',String(row.fragmentation)),

                E('td',String(row.after.largest))
            );

            body.append(tr);
        }

        table.append(body);

        scroll.append(table);

        sweep.append(scroll);

        output.append(sweep);

        const provenance=E('details');

        provenance.append(

            E('summary','Ιστορικό στιγμιότυπο και προέλευση'),

            E('p',

                g.claim_total+

                ' καταγεγραμμένοι ισχυρισμοί '+

                'στο αρχικό δίκτυο.'),

            E('p',

                'Ακμές ορίου: '+g.boundary_edges+

                ' · Παραλειφθέντες υποψήφιοι κόμβοι: '+

                g.omitted_candidates),

            E('small',

                'Αρχικό ιστορικό fingerprint: '+g.fingerprint)
        );

        for(const edge of g.edges){

            const row=E('details');

            row.append(E(

                'summary',

                (nodes.get(edge.a).label||edge.a)+

                ' — '+

                (nodes.get(edge.b).label||edge.b)
            ));

            for(const claim of edge.claims){

                row.append(

                    E('p',claim.predicate+' · '+claim.decision),

                    E('small',claim.id)
                );

                if(claim.pk!=null){

                    row.append(B(

                        'Αρχική ιστορική καταχώριση',

                        ()=>detail(claim.pk)
                    ));
                }
            }

            provenance.append(row);
        }

        output.append(provenance);

        const method=E('details');

        method.append(E('summary','Μέθοδος και περιορισμοί'));

        for(const text of [

            'Μοντέλο: μη κατευθυνόμενος, μη σταθμισμένος γράφος.',

            'Δεν μοντελοποιούνται χρηματικές ροές ή συμπεριφορικές αντιδράσεις.',

            'Δεν εξάγεται αιτιώδες ιστορικό συμπέρασμα.',

            'Δεν υπολογίζεται συνολική βαθμολογία ισχύος.',

            'Τα αποτελέσματα αφορούν μόνο το καταγεγραμμένο στιγμιότυπο.',

            'Η συνθετική προσομοίωση δεν δημιουργεί ιστορικούς ισχυρισμούς.'

        ])method.append(E('p',text));

        output.append(

            method,

            E('small','Input SHA-256: '+run.input_sha256),

            E('small','Experiment SHA-256: '+run.fingerprint),

            B(

                'Αρχειοθέτηση συνθετικού πειράματος',

                async()=>{

                    if(

                        model.run!==run

                        ||box.dataset.ready!=='true'

                    )throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h60Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created

                        ?'Το συνθετικό πείραμα αποθηκεύτηκε.'

                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },

                'h60-save'
            ),

            B(

                'Εξαγωγή αναπαραγώγιμου πειράματος',

                async()=>{

                    if(

                        model.run!==run

                        ||box.dataset.ready!=='true'

                    )throw Error('Stale experiment');

                    await h60Verify(run);

                    h60Download(run);
                },

                'h60-export'
            )
        );
    }


    async function refreshHistory(){

        const token=serial;

        const currentScope=scope();

        const rows=await h60Catalog(currentScope);

        guard(token);

        if(h54Json(scope())!==h54Json(currentScope))

            return;

        history.replaceChildren();

        const select=E('select');

        select.className='h60-history-select';

        select.setAttribute(

            'aria-label','Αποθηκευμένα συνθετικά πειράματα'
        );

        for(const row of rows){

            const o=E(

                'option',

                row.saved_at+' · '+

                row.fingerprint.slice(0,12)
            );

            o.value=row.fingerprint;

            select.append(o);
        }

        history.append(

            E('p','Αποθηκευμένα πειράματα: '+rows.length),

            select,

            B(

                'Άνοιγμα αποθηκευμένου πειράματος',

                async()=>{

                    const row=rows.find(

                        r=>r.fingerprint===select.value
                    );

                    if(!row)

                        throw Error('Experiment not found');

                    const token=++serial;

                    guard(token);

                    if(

                        row.world!=='synthetic'

                        ||row.scopeKey!==h54Json(scope())

                        ||row.fingerprint!==row.run.fingerprint

                    )throw Error('Archive scope mismatch');

                    const run=await h60Verify(row.run);

                    guard(token);

                    model.run=run;

                    show(run);

                    box.dataset.archived='true';

                    message.textContent=

                        'Το παγωμένο πείραμα '+

                        'επαναφέρθηκε και επαληθεύτηκε.';
                },

                'h60-load'
            )
        );
    }


    async function capture(){

        clear();

        const token=serial;

        const currentScope=scope();

        message.textContent=

            'Ανάκτηση ιστορικού στιγμιοτύπου…';

        try{

            const params={

                mode:'ux03b_context',

                id:base.id,

                year:base.year,

                category:base.category,

                review:currentScope.review,

                members:base.id
            };

            const first=await req(params);

            guard(token);

            h60Check(currentScope,first.system);

            const second=await req(params);

            guard(token);

            if(

                h54Json(first.system)!==

                    h54Json(second.system)

            )throw Error('Historical snapshot changed');

            const run=await h60Experiment(

                currentScope,

                clone(first.system),

                base.id
            );

            guard(token);

            model.run=run;

            show(run);

            message.textContent=

                'Το ιστορικό στιγμιότυπο πάγωσε. '+

                'Η συνθετική ανάλυση ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected){

                message.textContent=

                    String(e.message||e);
            }
        }
    }

    box.append(

        review,

        B(

            'Πάγωμα δικτύου και εκτέλεση πειράματος',

            capture,

            'h60-run'
        ),

        B(

            'Ιστορικό συνθετικών πειραμάτων',

            refreshHistory,

            'h60-history-button'
        ),

        message,history,output
    );

    if(model.run)show(model.run);
}




/* ATLAS 6.0B CAPITAL CONCENTRATION LABORATORY */

const h61Path=["snapshots"];



function h61List(scope,response,path){

    if(
        scope.world!=='historical'
        ||scope.method!=='6.0B'
        ||!['','accepted'].includes(scope.review)
        ||response.seed?.id!==scope.id
        ||!Number.isSafeInteger(
            response.totals?.snapshots
        )
        ||response.totals.snapshots<0
        ||response.totals.snapshots>25
        ||JSON.stringify(path)!=='["snapshots"]'
    )throw Error('Invalid capital scope');

    const raw=response.snapshots;

    if(
        !Array.isArray(raw)
        ||raw.length!==response.totals.snapshots
    )throw Error('Incomplete snapshot set');

    const flagged=v=>
        Array.isArray(v)
        ?v.length>0
        :v&&typeof v==='object'
            ?Object.keys(v).length>0
            :!!v&&v!=='false'&&v!=='0'&&v!=='none';

    const rows=raw.map(r=>({

        ...r,

        date:r.day,

        conflicting:[
            'conflict',
            'conflicting',
            'conflicts',
            'over_100',
            'invalid',
            'invalid_shares',
            'blocked'
        ].some(k=>flagged(r[k]))
    }));

    if(rows.some(r=>
        typeof r.date!=='string'
        ||!/^\d{4}-\d{2}-\d{2}$/.test(r.date)
        ||(
            scope.year
            &&!r.date.startsWith(scope.year+'-')
        )
    ))throw Error('Incompatible snapshot date');

    return rows;
}

function h61Numbers(row){

    const t=row.subtotal_bps;

    const m=/^(\d+)(?:\/(\d+)|\.(\d+))?$/
        .exec(String(row.reported_square_sum));

    if(
        !Number.isSafeInteger(t)
        ||t<0||t>10000||!m
        ||row.conflict===true
        ||row.conflicting===true
    )throw Error('Unusable source subtotal');

    const d=m[3]
        ?10n**BigInt(m[3].length)
        :BigInt(m[2]||1);

    const n=(
        m[3]
        ?BigInt(m[1]+m[3])
        :BigInt(m[1])
    )*10000n;

    if(d===0n||n%d!==0n)
        throw Error('Invalid squared-share precision');

    const s=Number(n/d);

    if(
        !Number.isSafeInteger(s)
        ||s<t||s>t*t
    )throw Error('Invalid squared-share sum');

    return {t,s,r:10000-t};
}


async function h61Experiment(
    scope,response,path,index,k
){

    const rows=h61List(scope,response,path);

    if(
        !Number.isInteger(index)
        ||index<0||index>=rows.length
    )throw Error('Invalid snapshot selection');

    const row=rows[index];

    const {t,s,r}=h61Numbers(row);

    const max=Math.min(r,100);

    if(
        !Number.isInteger(k)
        ||(r===0?k!==0:k<1||k>max)
    )throw Error('Invalid synthetic owner count');

    function split(n){

        if(!n)return {
            unknown_owners:0,
            allocation_bps:[],
            hhi_numerator:s
        };

        const q=Math.floor(r/n);

        const rem=r%n;

        return {
            unknown_owners:n,
            allocation_bps:Array.from(
                {length:n},
                (_,i)=>q+(i<rem?1:0)
            ),
            hhi_numerator:
                s+(n-rem)*q*q+rem*(q+1)*(q+1)
        };
    }

    const input={scope,response,path,index};

    const payload={

        method:'6.0B-residual-concentration-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{
            unknown_owners:k,
            seed:null
        },

        units:
            'HHI points (numerator / 10000); shares in basis points',

        estimand:
            'conditional concentration of one source-scoped reported equity distribution',

        reported:{
            subtotal_bps:t,
            square_sum_bps2:s,
            residual_bps:r,
            complete_certified:false
        },

        conditional_bounds:{
            continuous_infimum_numerator:s,
            integer_bps_min_numerator:s+r,
            max_numerator:s+r*r
        },

        selected:split(k),

        sweep:r
            ?Array.from(
                {length:max},(_,i)=>split(i+1)
            )
            :[split(0)],

        assumptions:[

            'Reported shares are distinct, non-overlapping holdings in one fixed equity denominator.',

            'Residual allocated only to new distinct owners; no change to recorded shares.',

            'Shares in scenario are integer basis points; equal split up to rounding.'
        ],

        limitations:[

            'Bounds conditional on distinct holders and fixed denominator, not unconditional historical estimates.',

            'A 100% subtotal is not independent proof of completeness or owner identity.',

            'Source scopes never merged. No voting, ultimate ownership, legal control or causality inferred.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {
        ...payload,
        fingerprint:await h50Hash(payload)
    };
}

async function h61Verify(run){

    if(
        run.method!=='6.0B-residual-concentration-v1'
        ||run.world!=='synthetic'
    )throw Error('Wrong experiment type');

    const rebuilt=await h61Experiment(
        run.input.scope,
        run.input.response,
        run.input.path,
        run.input.index,
        run.parameters.unknown_owners
    );

    if(h54Json(rebuilt)!==h54Json(run))
        throw Error('Capital archive integrity mismatch');

    return rebuilt;
}


/* Separate scope inside the existing synthetic archive. */

async function h61Save(run){

    await h61Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={
        fingerprint:run.fingerprint,
        world:'synthetic',
        scopeKey,
        saved_at:new Date().toISOString(),
        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const get=store.get(record.fingerprint);

        get.onsuccess=()=>{

            if(get.result){

                saved={
                    created:false,
                    record:get.result
                };

                return;
            }

            const count=store.index('scopeKey')
                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(
                        'Capital archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Archive aborted')
        );
    });

    if(
        result.record.scopeKey!==scopeKey
        ||result.record.world!=='synthetic'
        ||result.record.fingerprint!==run.fingerprint
    )throw Error('Capital archive identity mismatch');

    await h61Verify(result.record.run);

    return result;
}


const h61Cache=new Map();

function h61Panel(host,d,s){

    const base=h50Scope(s);

    const key=h54Json(base);

    const box=E('details',null,'h61-panel');

    box.append(
        E('summary','Εργαστήριο συγκέντρωσης κεφαλαίου'),

        E('p',
            'Ανάλυση μετοχικών κατανομών ανά '+
            'ημερομηνία και αυτοτελές τεκμήριο.'),

        E('strong',
            'ΣΥΝΘΕΤΙΚΑ ΣΕΝΑΡΙΑ — όχι ιστορικές συναλλαγές')
    );

    host.append(box);

    if(
        base.world!=='historical'
        ||!['','ownership'].includes(base.category)
    ){

        box.append(E(
            'p',
            'Επίλεξε όλες τις θεματικές ή ιδιοκτησία.'
        ));

        return;
    }

    if(!h61Cache.has(key)){

        if(h61Cache.size>=6)
            h61Cache.delete(
                h61Cache.keys().next().value
            );

        h61Cache.set(key,{
            review:'',
            frozen:null,
            run:null
        });
    }

    const model=h61Cache.get(key);

    const review=options([
        ['','Όλες οι επιλέξιμες συμμετοχές'],
        ['accepted','Μόνο αποδεκτές συμμετοχές']
    ],'Εύρος ιστορικών συμμετοχών');

    review.className='h61-review';

    review.value=model.review;

    const message=E('p',null,'h61-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h61-output');

    const history=E('div',null,'h61-history');

    let serial=0;

    function scope(){

        return {
            world:'historical',
            method:'6.0B',
            id:base.id,
            year:base.year,
            review:review.value
        };
    }

    function guard(token){

        if(
            token!==serial
            ||!dialog.open
            ||!box.isConnected
            ||h54Json(h50Scope(S.get()))!==key
        )throw Error('Capital context changed');
    }

    function clear(){

        serial++;

        model.review=review.value;

        model.frozen=null;

        model.run=null;

        output.replaceChildren();

        history.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    review.addEventListener('change',clear);

    function number(n){

        return (n/10000).toFixed(4);
    }

    function show(run){

        output.replaceChildren();

        const rows=h61List(
            run.input.scope,
            run.input.response,
            run.input.path
        );

        const r=run.reported;

        const bounds=run.conditional_bounds;

        box.dataset.ready='true';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.index=String(run.input.index);

        box.dataset.world='synthetic';

        box.dataset.reported=JSON.stringify(r);

        box.dataset.bounds=JSON.stringify(bounds);

        box.dataset.selected=JSON.stringify(run.selected);

        box.dataset.sweep=JSON.stringify(run.sweep);

        delete box.dataset.archived;

        const select=E('select');

        select.className='h61-snapshot';

        select.setAttribute(
            'aria-label','Αυτοτελές ιστορικό στιγμιότυπο'
        );

        for(let i=0;i<rows.length;i++){

            const row=rows[i];

            const option=E(
                'option',
                row.date+' · '+row.subtotal_bps/100+
                '% · τεκμήριο '+(i+1)
            );

            option.value=String(i);

            try{

                h61Numbers(row);

            }catch(e){

                option.disabled=true;

                option.textContent+=' · Μη αξιοποιήσιμο';
            }

            select.append(option);
        }

        select.value=String(run.input.index);

        async function change(index,k){

            const token=++serial;

            box.dataset.ready='false';

            delete box.dataset.archived;

            try{

                const next=await h61Experiment(
                    run.input.scope,
                    run.input.response,
                    run.input.path,
                    index,k
                );

                guard(token);

                model.run=next;

                show(next);

                message.textContent=
                    'Νέο σενάριο στο παγωμένο στιγμιότυπο.';

            }catch(e){

                if(token===serial&&box.isConnected){

                    model.run=null;

                    delete box.dataset.fingerprint;

                    message.textContent=
                        String(e.message||e);
                }
            }
        }

        select.addEventListener('change',()=>{

            const index=Number(select.value);

            const v=h61Numbers(rows[index]);

            return change(index,v.r?1:0);
        });

        const owners=E('select');

        owners.className='h61-owners';

        owners.setAttribute(
            'aria-label','Υποθετικός αριθμός νέων μετόχων'
        );

        for(const v of run.sweep){

            const option=E(
                'option',
                String(v.unknown_owners)
            );

            option.value=String(v.unknown_owners);

            owners.append(option);
        }

        owners.value=String(
            run.parameters.unknown_owners
        );

        owners.addEventListener('change',()=>change(
            run.input.index,
            Number(owners.value)
        ));

        const metrics=E('div',null,'h61-metrics');

        for(const [label,value] of [

            ['Καταγεγραμμένο κεφάλαιο',
                (r.subtotal_bps/100).toFixed(2)+'%'],

            ['Υπόλοιπο εκτός στιγμιοτύπου',
                (r.residual_bps/100).toFixed(2)+'%'],

            ['Καταγεγραμμένο άθροισμα τετραγώνων',
                number(r.square_sum_bps2)],

            ['HHI συνθετικού σεναρίου',
                number(run.selected.hhi_numerator)]

        ]){

            const card=E('article');

            card.append(
                E('strong',value),
                E('span',label)
            );

            metrics.append(card);
        }

        output.append(

            E('h4','Ιστορική μετοχική κατανομή'),

            select,

            metrics,

            E('p',
                'Το 100% των καταγεγραμμένων συμμετοχών '+
                'δεν αποδεικνύει ανεξάρτητα πληρότητα.'),

            E('h4','Υποθετική κατανομή υπολοίπου'),

            E('p',
                'Αριθμός νέων διακριτών μετόχων:'),

            owners,

            E('p',
                'Κάτω όριο με ακρίβεια 1 bps: '+
                number(bounds.integer_bps_min_numerator)),

            E('p',
                'Άνω όριο με όλο το υπόλοιπο '+
                'σε έναν νέο μέτοχο: '+
                number(bounds.max_numerator)),

            E('p',
                'Τα όρια ισχύουν μόνο εφόσον οι '+
                'άγνωστοι μέτοχοι είναι διαφορετικοί από '+
                'τους καταγεγραμμένους και ο παρονομαστής '+
                'παραμένει σταθερός.')
        );

        const sensitivity=E('details');

        sensitivity.append(E(
            'summary','Πλήρης ανάλυση ευαισθησίας'
        ));

        const scroll=E('div',null,'h61-scroll');

        const table=E('table',null,'h61-table');

        const header=E('thead');

        const line=E('tr');

        for(const label of [
            'Νέοι μέτοχοι',
            'HHI',
            'Κατανομή υπολοίπου (bps)'
        ]){

            const th=E('th',label);

            th.scope='col';

            line.append(th);
        }

        header.append(line);

        table.append(header);

        const body=E('tbody');

        for(const row of run.sweep){

            const tr=E('tr');

            tr.append(
                E('td',String(row.unknown_owners)),
                E('td',number(row.hhi_numerator)),
                E('td',row.allocation_bps.join(', '))
            );

            body.append(tr);
        }

        table.append(body);

        scroll.append(table);

        sensitivity.append(scroll);

        output.append(sensitivity);

        const provenance=E('details');

        provenance.append(

            E('summary',
                'Ακριβές αρχικό ιστορικό στιγμιότυπο'),

            E('pre',
                JSON.stringify(
                    rows[run.input.index],null,2
                ))
        );

        output.append(
            provenance,

            E('small',
                'Ημερομηνίες, πηγές και τάξεις κεφαλαίου '+
                'δεν συγχωνεύονται μεταξύ στιγμιοτύπων.'),

            E('small',
                'Δεν εξάγονται συμπεράσματα για ψήφους, '+
                'τελικό δικαιούχο, πραγματικό έλεγχο '+
                'ή αιτιώδεις σχέσεις.'),

            E('small',
                'Input SHA-256: '+run.input_sha256),

            E('small',
                'Experiment SHA-256: '+run.fingerprint),

            B(
                'Αρχειοθέτηση συνθετικού πειράματος',

                async()=>{

                    if(
                        model.run!==run
                        ||box.dataset.ready!=='true'
                    )throw Error('Stale capital experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h61Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created
                        ?'Το πείραμα αποθηκεύτηκε.'
                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },

                'h61-save'
            ),

            B(
                'Εξαγωγή πλήρους πειράματος',

                async()=>{

                    if(
                        model.run!==run
                        ||box.dataset.ready!=='true'
                    )throw Error('Stale capital experiment');

                    await h61Verify(run);

                    h60Download(run);
                },

                'h61-export'
            )
        );
    }

    async function refreshHistory(){

        const token=serial;

        const currentScope=scope();

        const rows=await h60Catalog(currentScope);

        guard(token);

        history.replaceChildren();

        const select=E('select');

        select.className='h61-history-select';

        select.setAttribute(
            'aria-label','Αποθηκευμένα πειράματα κεφαλαίου'
        );

        for(const row of rows){

            const option=E(
                'option',
                row.saved_at+' · '+
                row.fingerprint.slice(0,12)
            );

            option.value=row.fingerprint;

            select.append(option);
        }

        history.append(

            E('p',
                'Αποθηκευμένα πειράματα: '+rows.length),

            select,

            B(
                'Άνοιγμα αποθηκευμένου πειράματος',

                async()=>{

                    const row=rows.find(
                        r=>r.fingerprint===select.value
                    );

                    if(
                        !row
                        ||row.world!=='synthetic'
                        ||row.scopeKey!==h54Json(scope())
                        ||row.fingerprint!==row.run.fingerprint
                    )throw Error('Archive scope mismatch');

                    const token=++serial;

                    const run=await h61Verify(row.run);

                    guard(token);

                    model.frozen=run.input.response;

                    model.run=run;

                    show(run);

                    box.dataset.archived='true';

                    message.textContent=
                        'Το πείραμα επαναφέρθηκε '+
                        'και επαληθεύτηκε.';
                },

                'h61-load'
            )
        );
    }

    async function capture(){

        clear();

        const token=serial;

        const currentScope=scope();

        message.textContent=
            'Ανάκτηση μετοχικών στιγμιοτύπων…';

        try{

            const args={
                mode:'economic_discovery',
                id:base.id,
                when:base.year,
                review:currentScope.review,
                offset:0
            };

            const first=await req(args);

            guard(token);

            const rows=h61List(
                currentScope,first,h61Path
            );

            const second=await req(args);

            guard(token);

            if(h54Json(first)!==h54Json(second))
                throw Error('Historical capital input changed');

            const index=rows.findIndex(r=>{

                try{

                    h61Numbers(r);

                    return true;

                }catch(e){

                    return false;
                }
            });

            if(index<0){

                message.textContent=
                    'Δεν υπάρχουν αξιοποιήσιμες '+
                    'μετοχικές κατανομές στο εύρος. '+
                    'Δεν συμπεραίνεται ιστορική απουσία.';

                return;
            }

            const v=h61Numbers(rows[index]);

            const run=await h61Experiment(
                currentScope,
                clone(first),
                h61Path,
                index,
                v.r?1:0
            );

            guard(token);

            model.frozen=first;

            model.run=run;

            show(run);

            message.textContent=
                'Η ανάλυση συγκέντρωσης ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected){

                message.textContent=
                    String(e.message||e);
            }
        }
    }

    box.append(

        review,

        B(
            'Ανάλυση συγκέντρωσης κεφαλαίου',
            capture,
            'h61-run'
        ),

        B(
            'Ιστορικό πειραμάτων κεφαλαίου',
            refreshHistory,
            'h61-history-button'
        ),

        message,history,output
    );

    if(model.run)show(model.run);
}




/* ATLAS 6.0C FINANCIAL DYNAMICS */

function h62Schedule(p){

    const {principal,rate_bps,years,currency}=p;

    if(
        !Number.isSafeInteger(principal)
        ||principal<1
        ||principal>1e12
        ||!Number.isInteger(rate_bps)
        ||rate_bps<0
        ||rate_bps>10000
        ||!Number.isInteger(years)
        ||years<1
        ||years>30
        ||principal<years
        ||!['EUR','USD','GRD'].includes(currency)
    )throw Error('Invalid scenario parameters');

    const P=BigInt(principal);

    const N=BigInt(years);

    const R=BigInt(rate_bps);

    const q=P/N,rem=P%N;

    let balance=P,total=0n;

    const rows=[];

    for(let i=1;i<=years;i++){

        const repayment=q+(BigInt(i)<=rem?1n:0n);

        const interest=(balance*R+5000n)/10000n;

        rows.push({

            year:i,

            opening:Number(balance),

            principal:Number(repayment),

            interest:Number(interest),

            payment:Number(repayment+interest),

            closing:Number(balance-repayment)
        });

        balance-=repayment;

        total+=interest;
    }

    if(balance!==0n)
        throw Error('Principal conservation failure');

    return {

        rows,

        total_interest:Number(total),

        total_payment:Number(P+total)
    };
}


async function h62Experiment(input,p){

    if(
        input.scope.world!=='historical'
        ||input.scope.method!=='6.0C'
        ||input.rows.length!==input.total
        ||input.rows.length>500
        ||new Set(
            input.rows.map(r=>r.id)
        ).size!==input.total
        ||input.rows.some(r=>
            r.category!=='finance'
            ||(
                r.subject!==input.scope.id
                &&r.object!==input.scope.id
            )
        )
    )throw Error('Invalid frozen ledger');

    const result={

        method:'6.0C-equal-principal-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:p,

        schedule:h62Schedule(p),

        assumptions:[

            'User-entered hypothetical terms; no historical amounts or interest rates inferred.',

            'Annual payments, fixed rate, equal principal to minor-unit precision, half-up interest rounding, no fees or default.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {

        ...result,

        fingerprint:await h50Hash(result)
    };
}


async function h62Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0C-equal-principal-v1'
        ||h54Json(
            await h62Experiment(
                run.input,run.parameters
            )
        )!==h54Json(run)
    )throw Error('Archive integrity mismatch');

    return run;
}


async function h62Save(run){

    await h62Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={
        fingerprint:run.fingerprint,
        world:'synthetic',
        scopeKey,
        saved_at:new Date().toISOString(),
        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const get=store.get(record.fingerprint);

        get.onsuccess=()=>{

            if(get.result){

                saved={
                    created:false,
                    record:get.result
                };

                return;
            }

            const count=store.index('scopeKey')
                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(
                        'Capital archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Archive aborted')
        );
    });

    if(
        result.record.scopeKey!==scopeKey
        ||result.record.world!=='synthetic'
        ||result.record.fingerprint!==run.fingerprint
    )throw Error('Capital archive identity mismatch');

    await h62Verify(result.record.run);

    return result;
}





const h62Cache=new Map();

function h62Panel(host,d,s){

    const base=h50Scope(s);

    const key=h54Json(base);

    const box=E('details',null,'h62-panel');

    box.append(

        E('summary','Εργαστήριο χρηματοοικονομικής δυναμικής'),

        E('p',

            'Ιστορικές χρηματοοικονομικές καταχωρίσεις '+

            'και ανεξάρτητα παραμετρικά δανειακά πειράματα.')
    );

    host.append(box);

    if(
        base.world!=='historical'
        ||!['','finance'].includes(base.category)
    ){

        box.append(E(

            'p',

            'Επίλεξε όλες τις θεματικές ή χρηματοδότηση.'
        ));

        return;
    }

    if(!h62Cache.has(key)){

        if(h62Cache.size>=6)
            h62Cache.delete(
                h62Cache.keys().next().value
            );

        h62Cache.set(key,{

            input:null,

            run:null
        });
    }

    const model=h62Cache.get(key);

    const scope={

        world:'historical',

        method:'6.0C',

        id:base.id,

        year:base.year,

        category:'finance'
    };

    const message=E('p',null,'h62-message');

    message.setAttribute('role','status');

    const ledger=E('div',null,'h62-ledger');

    const controls=E('div',null,'h62-controls');

    const output=E('div',null,'h62-output');

    const history=E('div',null,'h62-history');

    let serial=0;

    function guard(token){

        if(
            token!==serial
            ||!dialog.open
            ||!box.isConnected
            ||h54Json(h50Scope(S.get()))!==key
        )throw Error('Financial context changed');
    }

    function field(cls,label,value,min,max){

        const wrapper=E('label');

        const input=E('input');

        input.type='number';

        input.step='1';

        input.min=String(min);

        input.max=String(max);

        input.value=String(value);

        input.className=cls;

        input.setAttribute('aria-label',label);

        wrapper.append(E('span',label),input);

        controls.append(wrapper);

        return input;
    }

    const principal=field(

        'h62-principal',

        'Κεφάλαιο σε εκατοστά νομισματικής μονάδας',

        1000000,1,1e12
    );

    const rate=field(

        'h62-rate',

        'Ετήσιο επιτόκιο (bps, 500 = 5%)',

        500,0,10000
    );

    const years=field(

        'h62-years',

        'Έτη αποπληρωμής',

        10,1,30
    );

    const currency=options([

        ['EUR','EUR'],

        ['USD','USD'],

        ['GRD','GRD']

    ],'Νόμισμα συνθετικού σεναρίου');

    currency.className='h62-currency';

    controls.append(currency);

    function invalidate(){

        serial++;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    for(const input of [principal,rate,years,currency])

        input.addEventListener('input',invalidate);

    currency.addEventListener('change',invalidate);

    function parameters(){

        if(
            !principal.value.trim()
            ||!rate.value.trim()
            ||!years.value.trim()
        )throw Error('Συμπλήρωσε όλες τις παραμέτρους.');

        return {

            principal:Number(principal.value),

            rate_bps:Number(rate.value),

            years:Number(years.value),

            currency:currency.value
        };
    }

    function showLedger(input){

        ledger.replaceChildren();

        box.dataset.ledgerTotal=String(input.total);

        box.dataset.ledgerIds=JSON.stringify(

            input.rows.map(r=>r.id).sort()
        );

        ledger.append(

            E('h4','Ιστορικά δεδομένα'),

            E('p',

                input.total+

                ' χρηματοοικονομικές καταχωρίσεις.'),

            E('small',

                'Τα ποσά παρουσιάζονται αυτοτελώς. '+

                'Δεν αθροίζονται αποθέματα, ροές, '+

                'διαφορετικά νομίσματα ή ασύμβατες μονάδες.')
        );

        const groups=new Map();

        for(const r of input.rows){

            if(!groups.has(r.predicate))

                groups.set(r.predicate,[]);

            groups.get(r.predicate).push(r);
        }

        for(const [predicate,rows] of groups){

            const section=E('details');

            section.append(E(

                'summary',

                predicate+' · '+rows.length
            ));

            for(const r of rows){

                const article=E('article',null,'h62-record');

                article.dataset.claimId=r.id;

                article.append(

                    E('strong',claimText(r)),

                    E('p',

                        (r.date||'Άγνωστη ημερομηνία')+

                        ' · '+r.decision),

                    E('p',

                        r.summary||r.literal||''),

                    E('small',

                        'Amount: '+(r.amount??'—')+

                        ' | Value: '+(r.value??'—')+

                        ' | Unit: '+(r.unit??'—')),

                    E('small',

                        r.locator||'Άγνωστος locator'),

                    E('small',r.id)
                );

                if(r.url)

                    article.append(urlLink(r.url));

                if(r.pk!=null)

                    article.append(B(

                        'Αρχική καταχώριση',

                        ()=>detail(r.pk)
                    ));

                for(const p of r.pages||[])

                    article.append(pageButton(p));

                section.append(article);
            }

            ledger.append(section);
        }
    }

    async function refreshHistory(){

        const token=serial;

        const rows=await h60Catalog(scope);

        guard(token);

        history.replaceChildren();

        const select=E('select');

        select.className='h62-history-select';

        select.setAttribute(

            'aria-label','Αποθηκευμένα οικονομικά πειράματα'
        );

        for(const r of rows){

            const o=E(

                'option',

                r.saved_at+' · '+r.fingerprint.slice(0,12)
            );

            o.value=r.fingerprint;

            select.append(o);
        }

        history.append(

            E('p','Αποθηκευμένα πειράματα: '+rows.length),

            select,

            B(

                'Επαναφορά οικονομικού πειράματος',

                async()=>{

                    const r=rows.find(

                        v=>v.fingerprint===select.value
                    );

                    if(
                        !r
                        ||r.world!=='synthetic'
                        ||r.scopeKey!==h54Json(scope)
                        ||r.fingerprint!==r.run.fingerprint
                    )throw Error('Archive scope mismatch');

                    const token=++serial;

                    const run=await h62Verify(r.run);

                    guard(token);

                    model.input=run.input;

                    model.run=run;

                    showLedger(run.input);

                    show(run);

                    box.dataset.archived='true';
                },

                'h62-load'
            )
        );
    }

    function show(run){

        const p=run.parameters;

        principal.value=String(p.principal);

        rate.value=String(p.rate_bps);

        years.value=String(p.years);

        currency.value=p.currency;

        output.replaceChildren();

        box.dataset.ready='true';

        box.dataset.world='synthetic';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.schedule=JSON.stringify(run.schedule);

        delete box.dataset.archived;

        const money=v=>

            (v/100).toFixed(2)+' '+p.currency;

        output.append(

            E('strong',

                'ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — όχι ιστορικό δάνειο'),

            E('p',

                'Κεφάλαιο: '+money(p.principal)),

            E('p',

                'Συνολικοί τόκοι: '+

                money(run.schedule.total_interest)),

            E('p',

                'Συνολικές πληρωμές: '+

                money(run.schedule.total_payment))
        );

        const scroll=E('div',null,'h62-scroll');

        const table=E('table',null,'h62-table');

        const head=E('thead');

        const header=E('tr');

        for(const v of [

            'Έτος','Αρχικό υπόλοιπο',

            'Κεφάλαιο','Τόκοι',

            'Πληρωμή','Τελικό υπόλοιπο'

        ]){

            const th=E('th',v);

            th.scope='col';

            header.append(th);
        }

        head.append(header);

        table.append(head);

        const body=E('tbody');

        for(const r of run.schedule.rows){

            const tr=E('tr');

            tr.append(E('td',String(r.year)));

            for(const k of [

                'opening','principal','interest',

                'payment','closing'

            ])tr.append(E('td',money(r[k])));

            body.append(tr);
        }

        table.append(body);

        scroll.append(table);

        output.append(

            scroll,

            E('small',

                'Σταθερό ετήσιο επιτόκιο, ίσα μερίδια '+

                'αποπληρωμής κεφαλαίου και τόκοι επί '+

                'του αρχικού ετήσιου υπολοίπου.'),

            E('small',

                'Δεν υπολογίζονται προμήθειες, φόροι, '+

                'πληθωρισμός, συναλλαγματικές μεταβολές '+

                'ή αθέτηση πληρωμών.'),

            E('small',

                'Οι παράμετροι είναι υποθετικές και '+

                'δεν αποδίδονται στην ιστορική οντότητα.'),

            E('small','Input SHA-256: '+run.input_sha256),

            E('small','Experiment SHA-256: '+run.fingerprint),

            B(

                'Αρχειοθέτηση πειράματος',

                async()=>{

                    if(model.run!==run)

                        throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h62Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created

                        ?'Το πείραμα αποθηκεύτηκε.'

                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },

                'h62-save'
            ),

            B(

                'Εξαγωγή πλήρους πειράματος',

                async()=>{

                    if(model.run!==run)

                        throw Error('Stale experiment');

                    await h62Verify(run);

                    h60Download(run);
                },

                'h62-export'
            )
        );
    }

    async function capture(){

        invalidate();

        model.input=null;

        ledger.replaceChildren();

        delete box.dataset.ledgerTotal;

        delete box.dataset.ledgerIds;

        const token=serial;

        message.textContent=

            'Ανάκτηση ιστορικών χρηματοοικονομικών δεδομένων…';

        try{

            const z=await h55Pages(

                req,

                {

                    mode:'ux02_context',

                    id:scope.id,

                    year:scope.year,

                    category:'finance'
                },

                500,

                ()=>guard(token)
            );

            guard(token);

            const input={

                scope,

                total:z.first.total,

                rows:z.rows
            };

            await h62Experiment(input,parameters());

            guard(token);

            model.input=input;

            showLedger(input);

            message.textContent=

                'Τα ιστορικά δεδομένα πάγωσαν. '+

                'Οι παράμετροι του σεναρίου είναι ανεξάρτητες.';

        }catch(e){

            if(token===serial&&box.isConnected)

                message.textContent=String(e.message||e);
        }
    }

    async function run(){

        invalidate();

        const token=serial;

        try{

            if(!model.input)

                throw Error(

                    'Πάγωσε πρώτα τα ιστορικά δεδομένα.'
                );

            const result=await h62Experiment(

                model.input,parameters()
            );

            guard(token);

            model.run=result;

            show(result);

            message.textContent=

                'Το πείραμα υπολογίστηκε χωρίς νέα ανάκτηση.';

        }catch(e){

            if(token===serial&&box.isConnected)

                message.textContent=String(e.message||e);
        }
    }

    box.append(

        B(

            'Πάγωμα χρηματοοικονομικών καταχωρίσεων',

            capture,

            'h62-capture'
        ),

        ledger,

        E('h4','Υποθετικές παράμετροι δανείου'),

        E('small',

            'Οι αρχικές τιμές είναι παραδείγματα, '+

            'όχι ιστορικά δεδομένα.'),

        controls,

        B(

            'Εκτέλεση χρηματοοικονομικού πειράματος',

            run,

            'h62-run'
        ),

        B(

            'Ιστορικό οικονομικών πειραμάτων',

            refreshHistory,

            'h62-history-button'
        ),

        message,output,history
    );

    if(model.input)showLedger(model.input);

    if(model.run)show(model.run);
}




/* ATLAS 6.0D INPUT OUTPUT LABORATORY */

function h63Solve(table,shock){

    const {sectors,Z,x,y,other}=table;

    const n=sectors?.length;

    const integer=(v,lo=0)=>
        Number.isSafeInteger(v)&&v>=lo&&v<=1e9;

    const vector=(v,lo=0)=>
        Array.isArray(v)
        &&v.length===n
        &&v.every(t=>integer(t,lo));

    if(
        !Array.isArray(sectors)
        ||n<2||n>6
        ||sectors.some(s=>
            typeof s!=='string'
            ||!s.trim()
            ||s!==s.trim()
            ||s.length>60
        )
        ||new Set(sectors).size!==n
        ||!vector(x,1)
        ||!vector(y)
        ||!vector(other,1)
        ||!vector(shock,-1e9)
        ||!Array.isArray(Z)
        ||Z.length!==n
        ||!Z.every(r=>vector(r))
    )throw Error('Invalid synthetic table');

    for(let i=0;i<n;i++){

        if(
            Z[i].reduce((a,b)=>a+b,0)+y[i]!==x[i]
            ||Z.reduce((a,r)=>a+r[i],0)+other[i]!==x[i]
        )throw Error(
            'Unbalanced row or column '+sectors[i]
        );

        if(y[i]+shock[i]<0)
            throw Error('Negative final demand');
    }

    const gcd=(a,b)=>{
        a=a<0n?-a:a;
        b=b<0n?-b:b;
        while(b)[a,b]=[b,a%b];
        return a;
    };

    function F(a,b=1n){
        a=BigInt(a);
        b=BigInt(b);
        if(!b)throw Error('Zero denominator');
        if(b<0n){a=-a;b=-b;}
        const g=gcd(a,b);
        return [a/g,b/g];
    }

    const add=(a,b)=>F(
        a[0]*b[1]+b[0]*a[1],a[1]*b[1]
    );

    const sub=(a,b)=>F(
        a[0]*b[1]-b[0]*a[1],a[1]*b[1]
    );

    const mul=(a,b)=>F(
        a[0]*b[0],a[1]*b[1]
    );

    const div=(a,b)=>F(
        a[0]*b[1],a[1]*b[0]
    );

    const str=a=>
        a[1]===1n
        ?String(a[0])
        :a[0]+'/'+a[1];

    const A=Z.map(
        r=>r.map((v,j)=>F(v,x[j]))
    );

    const B=A.map(
        (r,i)=>r.map(
            (v,j)=>sub(F(i===j?1:0),v)
        )
    );

    const M=B.map(
        (r,i)=>[...r,F(y[i]+shock[i])]
    );

    for(let j=0;j<n;j++){

        const pivot=M.findIndex(
            (r,i)=>i>=j&&r[j][0]!==0n
        );

        if(pivot<0)
            throw Error('Singular system');

        [M[j],M[pivot]]=[M[pivot],M[j]];

        const v=M[j][j];

        M[j]=M[j].map(t=>div(t,v));

        for(let i=0;i<n;i++){

            if(i===j)continue;

            const f=M[i][j];

            M[i]=M[i].map(
                (t,k)=>sub(t,mul(f,M[j][k]))
            );
        }
    }

    const out=M.map(r=>r[n]);

    for(let i=0;i<n;i++){

        const check=B[i].reduce(
            (sum,v,j)=>add(sum,mul(v,out[j])),
            F(0)
        );

        if(
            str(check)!==String(y[i]+shock[i])
            ||out[i][0]<0n
        )throw Error('Solution validation failed');
    }

    const delta=out.map(
        (v,i)=>sub(v,F(x[i]))
    );

    return {
        coefficients:A.map(r=>r.map(str)),
        final_demand:y.map((v,i)=>v+shock[i]),
        output:out.map(str),
        delta:delta.map(str),
        total_delta:str(delta.reduce(add,F(0))),
        balance_verified:true
    };
}

async function h63Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0D'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={
        method:'6.0D-leontief-v1',
        world:'synthetic',
        input,
        input_sha256:await h50Hash(input),
        parameters:{shock,seed:null},
        result:h63Solve(table,shock),
        assumptions:[
            'Synthetic domestic intermediate transactions; all entries use one common unspecified monetary unit.',
            'Fixed technical coefficients; strictly positive other-input residual per column ensures column sums below one.',
            'No capacity constraints, price changes, import feedback, substitution or causal inference.'
        ],
        historical_verification:false,
        automatic_claim_creation:false
    };

    return {
        ...run,
        fingerprint:await h50Hash(run)
    };
}

async function h63Verify(run){

    if(
        run.method!=='6.0D-leontief-v1'
        ||run.world!=='synthetic'
        ||h54Json(
            await h63Experiment(
                run.input.scope,
                run.input.table,
                run.parameters.shock
            )
        )!==h54Json(run)
    )throw Error('Experiment integrity mismatch');

    return run;
}

async function h63Save(run){

    await h63Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={
        fingerprint:run.fingerprint,
        world:'synthetic',
        scopeKey,
        saved_at:new Date().toISOString(),
        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const get=store.get(record.fingerprint);

        get.onsuccess=()=>{

            if(get.result){

                saved={
                    created:false,
                    record:get.result
                };

                return;
            }

            const count=store.index('scopeKey')
                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(
                        'Capital archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Archive aborted')
        );
    });

    if(
        result.record.scopeKey!==scopeKey
        ||result.record.world!=='synthetic'
        ||result.record.fingerprint!==run.fingerprint
    )throw Error('Capital archive identity mismatch');

    await h63Verify(result.record.run);

    return result;
}







const h63Cache=new Map();

function h63Panel(host,d,s){

    const base=h50Scope(s);

    const scope={
        world:'synthetic',
        method:'6.0D',
        context:base
    };

    const key=h54Json(scope);

    const box=E('details',null,'h63-panel');

    box.append(
        E('summary','Εργαστήριο παραγωγικών συστημάτων'),
        E('strong','ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Leontief'),
        E('p',
            'Οι πίνακες εισροών-εκροών εισάγονται '+
            'από τον ερευνητή. Δεν αποτελούν '+
            'ιστορικά δεδομένα της επιλεγμένης οντότητας.')
    );

    host.append(box);

    if(base.world!=='historical')return;

    const example={
        sectors:['Βιομηχανία','Υπηρεσίες'],
        Z:[[20,10],[30,20]],
        x:[100,100],
        y:[70,50],
        other:[50,70]
    };

    if(!h63Cache.has(key)){

        if(h63Cache.size>=6)
            h63Cache.delete(
                h63Cache.keys().next().value
            );

        h63Cache.set(key,{
            table:JSON.stringify(example,null,2),
            shock:'[10,0]',
            run:null
        });
    }

    const model=h63Cache.get(key);

    const table=E('textarea');

    table.className='h63-table';

    table.value=model.table;

    table.maxLength=20000;

    table.setAttribute(
        'aria-label','Συνθετικός πίνακας εισροών εκροών'
    );

    const shock=E('input');

    shock.className='h63-shock';

    shock.value=model.shock;

    shock.maxLength=200;

    shock.setAttribute(
        'aria-label','Μεταβολή τελικής ζήτησης'
    );

    const output=E('div',null,'h63-output');

    const history=E('div',null,'h63-history');

    const message=E('p',null,'h63-message');

    message.setAttribute('role','status');

    let serial=0;

    function guard(token){

        if(
            token!==serial
            ||!box.isConnected
            ||!dialog.open
            ||h54Json(h50Scope(S.get()))!==h54Json(base)
        )throw Error('Experiment context changed');
    }

    function invalidate(){

        serial++;

        model.table=table.value;

        model.shock=shock.value;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    table.addEventListener('input',invalidate);

    shock.addEventListener('input',invalidate);

    function show(run){

        const t=run.input.table;

        const r=run.result;

        table.value=JSON.stringify(t,null,2);

        shock.value=JSON.stringify(run.parameters.shock);

        model.table=table.value;

        model.shock=shock.value;

        output.replaceChildren();

        box.dataset.ready='true';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.result=JSON.stringify(r);

        box.dataset.world='synthetic';

        delete box.dataset.archived;

        output.append(
            E('h4','Αποτελέσματα παραγωγικού σεναρίου'),
            E('p','Συνολική μεταβολή ακαθάριστης παραγωγής: '+
                r.total_delta),
            E('small',
                'Ακριβείς ρητοί αριθμοί σε κοινή '+
                'υποθετική νομισματική μονάδα. '+
                'Δεν πρόκειται για μεταβολή ΑΕΠ.')
        );

        const scroll=E('div',null,'h63-scroll');

        const grid=E('table');

        const head=E('thead');

        const header=E('tr');

        for(const v of [
            'Κλάδος',
            'Αρχική παραγωγή',
            'Νέα τελική ζήτηση',
            'Νέα παραγωγή',
            'Μεταβολή'
        ]){

            const th=E('th',v);

            th.scope='col';

            header.append(th);
        }

        head.append(header);

        grid.append(head);

        const body=E('tbody');

        t.sectors.forEach((name,i)=>{

            const tr=E('tr');

            for(const v of [
                name,
                t.x[i],
                r.final_demand[i],
                r.output[i],
                r.delta[i]
            ])tr.append(E('td',String(v)));

            body.append(tr);
        });

        grid.append(body);

        scroll.append(grid);

        output.append(scroll);

        const coefficients=E('details');

        coefficients.append(
            E('summary','Τεχνικοί συντελεστές A'),
            E('pre',JSON.stringify(
                r.coefficients,null,2
            ))
        );

        output.append(
            coefficients,
            E('p','Έλεγχος ισοζυγίων: επιτυχής'),
            E('small',
                'Σταθεροί τεχνικοί συντελεστές. '+
                'Δεν μοντελοποιούνται τιμές, '+
                'περιορισμοί παραγωγής ή υποκατάσταση.'),
            E('small',
                'Το other είναι συνθετικό υπόλοιπο '+
                'λοιπών εισροών, όχι μετρημένη προστιθέμενη αξία.'),
            E('small','Input SHA-256: '+run.input_sha256),
            E('small','Experiment SHA-256: '+run.fingerprint),
            B(
                'Αρχειοθέτηση πειράματος',
                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h63Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created
                        ?'Το πείραμα αποθηκεύτηκε.'
                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },
                'h63-save'
            ),
            B(
                'Εξαγωγή αναπαραγώγιμου πειράματος',
                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    await h63Verify(run);

                    h60Download(run);
                },
                'h63-export'
            )
        );
    }

    async function run(){

        invalidate();

        const token=serial;

        try{

            const result=await h63Experiment(
                scope,
                JSON.parse(table.value),
                JSON.parse(shock.value)
            );

            guard(token);

            model.run=result;

            show(result);

            message.textContent=
                'Ο υπολογισμός ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected)
                message.textContent=String(e.message||e);
        }
    }

    async function refreshHistory(){

        const token=serial;

        const rows=await h60Catalog(scope);

        guard(token);

        history.replaceChildren();

        const select=E('select');

        select.className='h63-history-select';

        select.setAttribute(
            'aria-label','Συνθετικά παραγωγικά πειράματα'
        );

        for(const r of rows){

            const o=E(
                'option',
                r.saved_at+' · '+r.fingerprint.slice(0,12)
            );

            o.value=r.fingerprint;

            select.append(o);
        }

        history.append(
            E('p','Αποθηκευμένα πειράματα: '+rows.length),
            select,
            B(
                'Επαναφορά πειράματος',
                async()=>{

                    const r=rows.find(
                        v=>v.fingerprint===select.value
                    );

                    if(
                        !r
                        ||r.world!=='synthetic'
                        ||r.scopeKey!==key
                        ||r.fingerprint!==r.run.fingerprint
                    )throw Error('Archive identity mismatch');

                    const token=++serial;

                    const restored=await h63Verify(r.run);

                    guard(token);

                    model.run=restored;

                    show(restored);

                    box.dataset.archived='true';

                    message.textContent=
                        'Το πείραμα επαληθεύτηκε.';
                },
                'h63-load'
            )
        );
    }

    box.append(
        E('h4','Πίνακας παραγωγικών συναλλαγών'),
        E('p',
            'Z: ενδιάμεσες συναλλαγές, '+
            'x: συνολική παραγωγή, '+
            'y: τελική ζήτηση, other: λοιπές εισροές.'),
        E('small',
            'Υποστηρίζονται 2–6 κλάδοι και ακέραιες '+
            'τιμές στην ίδια νομισματική μονάδα.'),
        table,
        E('h4','Μεταβολή τελικής ζήτησης ανά κλάδο'),
        shock,
        B(
            'Εκτέλεση μοντέλου Leontief',
            run,
            'h63-run'
        ),
        B(
            'Επαναφορά αρχικού παραδείγματος',
            ()=>{
                table.value=JSON.stringify(example,null,2);
                shock.value='[10,0]';
                invalidate();
            }
        ),
        B(
            'Ιστορικό παραγωγικών πειραμάτων',
            refreshHistory,
            'h63-history-button'
        ),
        message,output,history
    );

    if(model.run)show(model.run);
}




/* ATLAS 6.0E MACROECONOMIC LABORATORY */

function h64Solve(t,shock){

    const {
        metric,currency,unit,perimeter,
        vintage,deflator_definition,rows
    }=t;

    if(
        !['GDP','wages','production_value'].includes(metric)
        ||!['GRD','EUR','USD'].includes(currency)
        ||![
            unit,perimeter,vintage,deflator_definition
        ].every(v=>
            typeof v==='string'
            &&v.trim()
            &&v.length<=120
        )
        ||!Array.isArray(rows)
        ||rows.length<2||rows.length>100
        ||!Array.isArray(shock)
        ||shock.length!==2
        ||!shock.every(v=>
            Number.isSafeInteger(v)
            &&v>=-9999&&v<=10000
        )
    )throw Error('Invalid macro definition');

    const positive=v=>
        v===null
        ||(
            Number.isSafeInteger(v)
            &&v>=1&&v<=1e9
        );

    for(let i=0;i<rows.length;i++){

        const r=rows[i];

        if(
            !r
            ||!Number.isInteger(r.year)
            ||r.year<1800||r.year>2100
            ||(i&&r.year<=rows[i-1].year)
            ||!positive(r.nominal)
            ||!positive(r.deflator)
        )throw Error(
            'Invalid observation or chronology'
        );
    }

    function F(a,b=1n){

        a=BigInt(a);
        b=BigInt(b);

        if(!b)throw Error('Zero denominator');

        if(b<0n){a=-a;b=-b;}

        let x=a<0n?-a:a,y=b;

        while(y)[x,y]=[y,x%y];

        return [a/x,b/x];
    }

    const mul=(a,b)=>F(
        a[0]*b[0],a[1]*b[1]
    );

    const div=(a,b)=>F(
        a[0]*b[1],a[1]*b[0]
    );

    const sub=(a,b)=>F(
        a[0]*b[1]-b[0]*a[1],a[1]*b[1]
    );

    const str=a=>
        a===null?null:
        a[1]===1n?String(a[0]):
        a[0]+'/'+a[1];

    const growth=(a,b)=>
        a&&b
        ?mul(sub(div(a,b),F(1)),F(100))
        :null;

    function calc(scenario){

        let previous=null,py=null,first=null;

        const series=rows.map((r,i)=>{

            let n=r.nominal===null
                ?null:F(r.nominal);

            let p=r.deflator===null
                ?null:F(r.deflator);

            if(scenario&&i===rows.length-1){

                if(n)n=mul(
                    n,F(10000+shock[0],10000)
                );

                if(p)p=mul(
                    p,F(10000+shock[1],10000)
                );
            }

            const real=n&&p
                ?div(mul(n,F(100)),p)
                :null;

            if(i===0)first=real;

            const out={

                year:r.year,

                nominal:str(n),

                deflator:str(p),

                real:str(real),

                real_index:str(
                    real&&first
                    ?mul(div(real,first),F(100))
                    :null
                ),

                yoy_real_pct:str(
                    py===r.year-1
                    ?growth(real,previous)
                    :null
                )
            };

            previous=real;

            py=r.year;

            return out;
        });

        const years=
            rows.at(-1).year-rows[0].year;

        let cagr_bps=null;

        if(first&&previous){

            const [a,b]=div(previous,first);

            const k=BigInt(years);

            const scale=10000n;

            const le=v=>
                v**k*b<=a*scale**k;

            let lo=0n,hi=scale;

            while(le(hi))hi*=2n;

            while(hi-lo>1n){

                const mid=(lo+hi)/2n;

                if(le(mid))lo=mid;
                else hi=mid;
            }

            if(
                (2n*lo+1n)**k*b
                <=a*(2n*scale)**k
            )lo++;

            cagr_bps=String(lo-scale);
        }

        return {

            series,

            years,

            period_real_growth_pct:str(
                growth(previous,first)
            ),

            cagr_bps,

            missing_real:series.filter(
                r=>r.real===null
            ).length,

            missing_calendar_years:
                years+1-series.length
        };
    }

    return {
        baseline:calc(false),
        scenario:calc(true)
    };
}


async function h64Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0E'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={

        method:'6.0E-macro-deflation-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{
            shock,
            seed:null
        },

        result:h64Solve(table,shock),

        assumptions:[

            'All observations have a common declared metric, currency, unit, perimeter, vintage and price-index definition.',

            'Deflator is a price index with a base value of 100.',

            'The two shocks change only the final observation: nominal amount and deflator in basis points.',

            'Missing observations are preserved. No interpolation or cross-currency conversion.',

            'CAGR is rounded to the nearest basis point, with ties toward positive infinity.',

            'Inputs are researcher-entered synthetic data, not verified historical observations.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {

        ...run,

        fingerprint:await h50Hash(run)
    };
}


async function h64Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0E-macro-deflation-v1'
        ||h54Json(
            await h64Experiment(
                run.input.scope,
                run.input.table,
                run.parameters.shock
            )
        )!==h54Json(run)
    )throw Error('Experiment integrity mismatch');

    return run;
}


async function h64Save(run){

    await h64Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={
        fingerprint:run.fingerprint,
        world:'synthetic',
        scopeKey,
        saved_at:new Date().toISOString(),
        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const get=store.get(record.fingerprint);

        get.onsuccess=()=>{

            if(get.result){

                saved={
                    created:false,
                    record:get.result
                };

                return;
            }

            const count=store.index('scopeKey')
                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(
                        'Capital archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Archive aborted')
        );
    });

    if(
        result.record.scopeKey!==scopeKey
        ||result.record.world!=='synthetic'
        ||result.record.fingerprint!==run.fingerprint
    )throw Error('Capital archive identity mismatch');

    await h64Verify(result.record.run);

    return result;
}









const h64Cache=new Map();

function h64Panel(host,d,s){

    const base=h50Scope(s);

    const scope={
        world:'synthetic',
        method:'6.0E',
        context:base
    };

    const key=h54Json(scope);

    const box=E('details',null,'h64-panel');

    box.append(
        E('summary','Μακροοικονομικό εργαστήριο'),
        E('strong','ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Μακροοικονομία'),
        E('p',
            'Οι μακροοικονομικές χρονοσειρές εισάγονται '+
            'από τον ερευνητή. Δεν αποτελούν '+
            'ιστορικά δεδομένα της επιλεγμένης οντότητας.')
    );

    host.append(box);

    if(base.world!=='historical')return;

    const example={"metric": "GDP", "currency": "GRD", "unit": "million", "perimeter": "synthetic economy", "vintage": "demo-v1", "deflator_definition": "synthetic index, base=100", "rows": [{"year": 1960, "nominal": 1000, "deflator": 100}, {"year": 1961, "nominal": 1210, "deflator": 110}, {"year": 1963, "nominal": 1464, "deflator": 120}]};

    if(!h64Cache.has(key)){

        if(h64Cache.size>=6)
            h64Cache.delete(
                h64Cache.keys().next().value
            );

        h64Cache.set(key,{
            table:JSON.stringify(example,null,2),
            shock:'[10,0]',
            run:null
        });
    }

    const model=h64Cache.get(key);

    const table=E('textarea');

    table.className='h64-table';

    table.value=model.table;

    table.maxLength=20000;

    table.setAttribute(
        'aria-label','Συνθετική μακροοικονομική χρονοσειρά'
    );

    const shock=E('input');

    shock.className='h64-shock';

    shock.value=model.shock;

    shock.maxLength=200;

    shock.setAttribute(
        'aria-label','Μεταβολή ονομαστικού μεγέθους και τιμών'
    );

    const output=E('div',null,'h64-output');

    const history=E('div',null,'h64-history');

    const message=E('p',null,'h64-message');

    message.setAttribute('role','status');

    let serial=0;

    function guard(token){

        if(
            token!==serial
            ||!box.isConnected
            ||!dialog.open
            ||h54Json(h50Scope(S.get()))!==h54Json(base)
        )throw Error('Experiment context changed');
    }

    function invalidate(){

        serial++;

        model.table=table.value;

        model.shock=shock.value;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    table.addEventListener('input',invalidate);

    shock.addEventListener('input',invalidate);



    function show(run){

        const t=run.input.table;

        const r=run.result;

        table.value=JSON.stringify(t,null,2);

        shock.value=JSON.stringify(
            run.parameters.shock
        );

        model.table=table.value;

        model.shock=shock.value;

        output.replaceChildren();

        box.dataset.ready='true';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.result=JSON.stringify(r);

        box.dataset.world='synthetic';

        delete box.dataset.archived;

        const fmt=v=>{

            if(v===null)return 'Άγνωστο';

            const [n,d='1']=String(v).split('/');

            const x=Number(n)/Number(d);

            return Number.isFinite(x)
                ?x.toLocaleString('el-GR',{
                    maximumFractionDigits:4
                })
                :String(v);
        };

        output.append(

            E('h4','Αποτελέσματα μακροοικονομικής ανάλυσης'),

            E('p',
                t.metric+' · '+t.currency+' · '+t.unit),

            E('p',
                t.perimeter+' · '+t.vintage),

            E('small',t.deflator_definition),

            E('small',
                'Πραγματικό μέγεθος = ονομαστικό × 100 / δείκτη τιμών.')
        );

        for(const [label,data] of [

            ['Αρχικό συνθετικό σενάριο',r.baseline],

            ['Τροποποιημένο συνθετικό σενάριο',r.scenario]
        ]){

            const section=E('section');

            section.append(

                E('h4',label),

                E('p',
                    'Συνολική πραγματική μεταβολή: '+
                    fmt(data.period_real_growth_pct)+
                    (data.period_real_growth_pct===null?'':'%')),

                E('p',
                    'CAGR: '+
                    (
                        data.cagr_bps===null
                        ?'Άγνωστο'
                        :fmt(data.cagr_bps+'/100')+'%'
                    )),

                E('p',
                    'Ελλιπείς παρατηρήσεις: '+
                    data.missing_real+
                    ' · Μη καταγεγραμμένα ημερολογιακά έτη: '+
                    data.missing_calendar_years)
            );

            const scroll=E('div',null,'h64-scroll');

            const grid=E('table');

            const head=E('thead');

            const header=E('tr');

            for(const name of [

                'Έτος',

                'Ονομαστικό',

                'Δείκτης τιμών',

                'Πραγματικό',

                'Δείκτης πραγματικού',

                'Ετήσια μεταβολή %'
            ]){

                const th=E('th',name);

                th.scope='col';

                header.append(th);
            }

            head.append(header);

            grid.append(head);

            const body=E('tbody');

            for(const row of data.series){

                const tr=E('tr');

                for(const field of [

                    'year',

                    'nominal',

                    'deflator',

                    'real',

                    'real_index',

                    'yoy_real_pct'
                ]){

                    const td=E('td',fmt(row[field]));

                    td.title=String(
                        row[field]??'missing'
                    );

                    tr.append(td);
                }

                body.append(tr);
            }

            grid.append(body);

            scroll.append(grid);

            section.append(scroll);

            output.append(section);
        }

        output.append(

            E('small',
                'Οι ετήσιες μεταβολές δεν γεφυρώνουν χρονικά κενά.'),

            E('small',
                'Ο CAGR χρησιμοποιεί τα δύο ακραία έτη και την πραγματική χρονική διάρκειά τους.'),

            E('small',
                'Δεν γίνεται παρεμβολή, μετατροπή νομισμάτων, εκτίμηση PPP ή αιτιώδης εξαγωγή συμπερασμάτων.'),

            E('small',
                'Οι αλλαγές αφορούν μόνο την τελευταία παρατήρηση. 100 bps = 1%.'),

            E('small',
                'Τα αποτελέσματα είναι συνθετικά, όχι επιβεβαιωμένα ιστορικά στοιχεία.'),

            E('small','Input SHA-256: '+run.input_sha256),

            E('small','Experiment SHA-256: '+run.fingerprint),

            B(

                'Αρχειοθέτηση πειράματος',

                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h64Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created
                        ?'Το πείραμα αποθηκεύτηκε.'
                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },

                'h64-save'
            ),

            B(

                'Εξαγωγή αναπαραγώγιμου πειράματος',

                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    await h64Verify(run);

                    h60Download(run);
                },

                'h64-export'
            )
        );
    }


    async function run(){

        invalidate();

        const token=serial;

        try{

            const result=await h64Experiment(
                scope,
                JSON.parse(table.value),
                JSON.parse(shock.value)
            );

            guard(token);

            model.run=result;

            show(result);

            message.textContent=
                'Ο υπολογισμός ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected)
                message.textContent=String(e.message||e);
        }
    }

    async function refreshHistory(){

        const token=serial;

        const rows=await h60Catalog(scope);

        guard(token);

        history.replaceChildren();

        const select=E('select');

        select.className='h64-history-select';

        select.setAttribute(
            'aria-label','Συνθετικά μακροοικονομικά πειράματα'
        );

        for(const r of rows){

            const o=E(
                'option',
                r.saved_at+' · '+r.fingerprint.slice(0,12)
            );

            o.value=r.fingerprint;

            select.append(o);
        }

        history.append(
            E('p','Αποθηκευμένα πειράματα: '+rows.length),
            select,
            B(
                'Επαναφορά πειράματος',
                async()=>{

                    const r=rows.find(
                        v=>v.fingerprint===select.value
                    );

                    if(
                        !r
                        ||r.world!=='synthetic'
                        ||r.scopeKey!==key
                        ||r.fingerprint!==r.run.fingerprint
                    )throw Error('Archive identity mismatch');

                    const token=++serial;

                    const restored=await h64Verify(r.run);

                    guard(token);

                    model.run=restored;

                    show(restored);

                    box.dataset.archived='true';

                    message.textContent=
                        'Το πείραμα επαληθεύτηκε.';
                },
                'h64-load'
            )
        );
    }

    box.append(
        E('h4','Ονομαστική χρονοσειρά και δείκτης τιμών'),
        E('p',
            'nominal: ονομαστικό μέγεθος, '+
            'deflator: δείκτης τιμών με βάση 100, '+
            'null: άγνωστη παρατήρηση.'),
        E('small',
            'Υποστηρίζονται 2–100 χρονολογημένες '+
            'παρατηρήσεις σε κοινό ορισμό και μονάδα.'),
        table,
        E('h4','Σενάριο τελευταίου έτους [ονομαστικό bps, τιμές bps]'),
        shock,
        B(
            'Εκτέλεση μακροοικονομικού πειράματος',
            run,
            'h64-run'
        ),
        B(
            'Επαναφορά αρχικού παραδείγματος',
            ()=>{
                table.value=JSON.stringify(example,null,2);
                shock.value='[10,0]';
                invalidate();
            }
        ),
        B(
            'Ιστορικό μακροοικονομικών πειραμάτων',
            refreshHistory,
            'h64-history-button'
        ),
        message,output,history
    );

    if(model.run)show(model.run);
}




/* ATLAS 6.0F SOCIAL AND INSTITUTIONAL LABORATORY */

function h65Solve(t,shock){

    const {
        classes,rows,cohort,mapping_version,unit
    }=t;

    const label=v=>
        typeof v==='string'
        &&v.trim()
        &&v===v.trim()
        &&v.length<=120;

    const n=classes?.length;

    const index=v=>
        Number.isInteger(v)&&v>=0&&v<n;

    if(
        !Array.isArray(classes)
        ||n<2||n>8
        ||!classes.every(label)
        ||new Set(classes).size!==n
        ||![cohort,mapping_version,unit].every(label)
        ||!Array.isArray(rows)
        ||rows.length<1||rows.length>500
        ||!Array.isArray(shock)
        ||shock.length!==2
        ||!shock.every(v=>v===-1||index(v))
    )throw Error('Invalid cohort definition');

    if(
        rows.some(r=>
            !r
            ||!label(r.id)
            ||!(r.origin===null||index(r.origin))
            ||!(r.destination===null||index(r.destination))
        )
        ||new Set(rows.map(r=>r.id)).size!==rows.length
    )throw Error('Invalid or duplicate cohort record');

    const keys=['up','down','same','mobile'];

    const all=classes.map((_,i)=>i);

    function calc(scenario){

        const matrix=classes.map(
            ()=>classes.map(()=>0)
        );

        const counts=Object.fromEntries(
            keys.map(k=>[k,0])
        );

        const bounds=Object.fromEntries(
            keys.map(k=>[
                k,{
                    min:0,
                    max:0,
                    denominator:rows.length
                }
            ])
        );

        let complete=0;
        let missing_origin=0;
        let missing_destination=0;
        let imputed_cells=0;

        for(const row of rows){

            let a=row.origin,b=row.destination;

            if(scenario&&a===null&&shock[0]>=0){
                a=shock[0];
                imputed_cells++;
            }

            if(scenario&&b===null&&shock[1]>=0){
                b=shock[1];
                imputed_cells++;
            }

            if(a===null)missing_origin++;

            if(b===null)missing_destination++;

            const type=(i,j)=>
                j>i?'up':j<i?'down':'same';

            if(a!==null&&b!==null){

                complete++;

                matrix[a][b]++;

                const k=type(a,b);

                counts[k]++;

                if(k!=='same')counts.mobile++;
            }

            const possible=new Set();

            for(const i of a===null?all:[a])
                for(const j of b===null?all:[b])
                    possible.add(type(i,j));

            for(const k of keys){

                const yes=[...possible].map(
                    v=>k==='mobile'?v!=='same':v===k
                );

                bounds[k].min+=Number(
                    yes.every(Boolean)
                );

                bounds[k].max+=Number(
                    yes.some(Boolean)
                );
            }
        }

        return {
            total:rows.length,
            complete,
            missing_origin,
            missing_destination,
            missing_either:rows.length-complete,
            imputed_cells,
            matrix,
            counts,
            bounds
        };
    }

    return {
        baseline:calc(false),
        scenario:calc(true)
    };
}


async function h65Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0F'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={

        method:'6.0F-cohort-mobility-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{shock,seed:null},

        result:h65Solve(table,shock),

        assumptions:[

            'One equally weighted distinct pair per record; class order is researcher-defined, lowest to highest.',

            'Null is unknown, not a class. Bounds are marginal over all allowed completions of this fixed cohort.',

            'Scenario assigns only missing origin/destination cells to selected classes; no historical imputation or population inference.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {
        ...run,
        fingerprint:await h50Hash(run)
    };
}


async function h65Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0F-cohort-mobility-v1'
        ||h54Json(
            await h65Experiment(
                run.input.scope,
                run.input.table,
                run.parameters.shock
            )
        )!==h54Json(run)
    )throw Error('Experiment integrity mismatch');

    return run;
}


async function h65Save(run){

    await h65Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={
        fingerprint:run.fingerprint,
        world:'synthetic',
        scopeKey,
        saved_at:new Date().toISOString(),
        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const get=store.get(record.fingerprint);

        get.onsuccess=()=>{

            if(get.result){

                saved={
                    created:false,
                    record:get.result
                };

                return;
            }

            const count=store.index('scopeKey')
                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(
                        'Capital archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Archive aborted')
        );
    });

    if(
        result.record.scopeKey!==scopeKey
        ||result.record.world!=='synthetic'
        ||result.record.fingerprint!==run.fingerprint
    )throw Error('Capital archive identity mismatch');

    await h65Verify(result.record.run);

    return result;
}











const h65Cache=new Map();

function h65Panel(host,d,s){

    const base=h50Scope(s);

    const scope={
        world:'synthetic',
        method:'6.0F',
        context:base
    };

    const key=h54Json(scope);

    const box=E('details',null,'h65-panel');

    box.append(
        E('summary','Εργαστήριο κοινωνικής κινητικότητας'),
        E('strong','ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Κοινωνική κινητικότητα'),
        E('p',
            'Τα διαγενεακά ζεύγη εισάγονται '+
            'από τον ερευνητή. Δεν αποτελούν '+
            'ιστορικά δεδομένα της επιλεγμένης οντότητας.')
    );

    host.append(box);

    if(base.world!=='historical')return;

    const example={"classes": ["Κατώτερη", "Μεσαία", "Ανώτερη"], "cohort": "Συνθετικό παράδειγμα έξι ζευγών", "mapping_version": "demo-v1", "unit": "parent-child pair", "rows": [{"id": "0", "origin": 0, "destination": 1}, {"id": "1", "origin": 2, "destination": 0}, {"id": "2", "origin": 1, "destination": 1}, {"id": "3", "origin": null, "destination": 2}, {"id": "4", "origin": 0, "destination": null}, {"id": "5", "origin": null, "destination": null}]};

    if(!h65Cache.has(key)){

        if(h65Cache.size>=6)
            h65Cache.delete(
                h65Cache.keys().next().value
            );

        h65Cache.set(key,{
            table:JSON.stringify(example,null,2),
            shock:'[0,1]',
            run:null
        });
    }

    const model=h65Cache.get(key);

    const table=E('textarea');

    table.className='h65-table';

    table.value=model.table;

    table.maxLength=100000;

    table.setAttribute(
        'aria-label','Συνθετικά διαγενεακά ζεύγη'
    );

    const shock=E('input');

    shock.className='h65-shock';

    shock.value=model.shock;

    shock.maxLength=200;

    shock.setAttribute(
        'aria-label','Υποθετική συμπλήρωση άγνωστης τάξης'
    );

    const output=E('div',null,'h65-output');

    const history=E('div',null,'h65-history');

    const message=E('p',null,'h65-message');

    message.setAttribute('role','status');

    let serial=0;

    function guard(token){

        if(
            token!==serial
            ||!box.isConnected
            ||!dialog.open
            ||h54Json(h50Scope(S.get()))!==h54Json(base)
        )throw Error('Experiment context changed');
    }

    function invalidate(){

        serial++;

        model.table=table.value;

        model.shock=shock.value;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    table.addEventListener('input',invalidate);

    shock.addEventListener('input',invalidate);





    function show(run){

        const t=run.input.table;

        const r=run.result;

        table.value=JSON.stringify(t,null,2);

        shock.value=JSON.stringify(
            run.parameters.shock
        );

        model.table=table.value;

        model.shock=shock.value;

        output.replaceChildren();

        box.dataset.ready='true';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.result=JSON.stringify(r);

        box.dataset.world='synthetic';

        delete box.dataset.archived;

        output.append(
            E('h4',t.cohort),
            E('small',
                'Μονάδα: '+t.unit+
                ' · Ταξινόμηση: '+t.mapping_version),
            E('p',
                'Οι τάξεις είναι διατεταγμένες '+
                'από τη χαμηλότερη προς την υψηλότερη.')
        );

        const labels={
            up:'Ανοδική κινητικότητα',
            down:'Καθοδική κινητικότητα',
            same:'Διατήρηση τάξης',
            mobile:'Συνολική κινητικότητα'
        };

        const pct=(a,b)=>
            b?((100*a/b).toFixed(2)+'%'):'Άγνωστο';

        for(const [label,data] of [
            ['Αρχικό δείγμα',r.baseline],
            ['Συνθετικό σενάριο',r.scenario]
        ]){

            const section=E('section');

            section.append(
                E('h4',label),
                E('p',
                    'Πλήρη ζεύγη: '+data.complete+
                    ' / '+data.total),
                E('p',
                    'Άγνωστη αρχική τάξη: '+
                    data.missing_origin+
                    ' · Άγνωστη επόμενη τάξη: '+
                    data.missing_destination),
                E('p',
                    'Υποθετικά συμπληρωμένα πεδία: '+
                    data.imputed_cells)
            );

            const scroll=E('div',null,'h65-scroll');

            const grid=E('table');

            const head=E('thead');

            const header=E('tr');

            for(const name of [
                'Αρχική / Επόμενη',...t.classes
            ]){

                const th=E('th',name);

                th.scope='col';

                header.append(th);
            }

            head.append(header);

            grid.append(head);

            const body=E('tbody');

            data.matrix.forEach((row,i)=>{

                const tr=E('tr');

                const th=E('th',t.classes[i]);

                th.scope='row';

                tr.append(th);

                for(const v of row)
                    tr.append(E('td',String(v)));

                body.append(tr);
            });

            grid.append(body);

            scroll.append(grid);

            section.append(scroll);

            for(const [k,name] of Object.entries(labels)){

                const b=data.bounds[k];

                section.append(
                    E('h4',name),
                    E('p',
                        'Μεταξύ πλήρων ζευγών: '+
                        data.counts[k]+' / '+data.complete+
                        ' ('+pct(
                            data.counts[k],
                            data.complete
                        )+')'),
                    E('p',
                        'Εφικτό εύρος στο συγκεκριμένο δείγμα: '+
                        b.min+'–'+b.max+
                        ' / '+b.denominator+
                        ' ('+pct(b.min,b.denominator)+
                        '–'+pct(b.max,b.denominator)+')')
                );
            }

            output.append(section);
        }

        output.append(

            E('small',
                'Τα όρια κάθε δείκτη υπολογίζονται χωριστά. '+
                'Δεν είναι διαστήματα εμπιστοσύνης ούτε '+
                'εκτιμήσεις κοινωνικής κινητικότητας του πληθυσμού.'),

            E('small',
                'Η συνθετική συμπλήρωση αφορά μόνο άγνωστα '+
                'πεδία, χωρίς αλλαγή των αρχικών παρατηρήσεων.'),

            E('small',
                'Οι κοινωνικές τάξεις ορίζονται από τον ερευνητή. '+
                'Δεν εξάγονται αυτόματα από επώνυμα ή επαγγέλματα.'),

            E('small','Input SHA-256: '+run.input_sha256),

            E('small','Experiment SHA-256: '+run.fingerprint),

            B(
                'Αρχειοθέτηση πειράματος',
                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h65Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created
                        ?'Το πείραμα αποθηκεύτηκε.'
                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },
                'h65-save'
            ),

            B(
                'Εξαγωγή αναπαραγώγιμου πειράματος',
                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    await h65Verify(run);

                    h60Download(run);
                },
                'h65-export'
            )
        );
    }


    async function run(){

        invalidate();

        const token=serial;

        try{

            const result=await h65Experiment(
                scope,
                JSON.parse(table.value),
                JSON.parse(shock.value)
            );

            guard(token);

            model.run=result;

            show(result);

            message.textContent=
                'Ο υπολογισμός ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected)
                message.textContent=String(e.message||e);
        }
    }

    async function refreshHistory(){

        const token=serial;

        const rows=await h60Catalog(scope);

        guard(token);

        history.replaceChildren();

        const select=E('select');

        select.className='h65-history-select';

        select.setAttribute(
            'aria-label','Συνθετικά πειράματα κινητικότητας'
        );

        for(const r of rows){

            const o=E(
                'option',
                r.saved_at+' · '+r.fingerprint.slice(0,12)
            );

            o.value=r.fingerprint;

            select.append(o);
        }

        history.append(
            E('p','Αποθηκευμένα πειράματα: '+rows.length),
            select,
            B(
                'Επαναφορά πειράματος',
                async()=>{

                    const r=rows.find(
                        v=>v.fingerprint===select.value
                    );

                    if(
                        !r
                        ||r.world!=='synthetic'
                        ||r.scopeKey!==key
                        ||r.fingerprint!==r.run.fingerprint
                    )throw Error('Archive identity mismatch');

                    const token=++serial;

                    const restored=await h65Verify(r.run);

                    guard(token);

                    model.run=restored;

                    show(restored);

                    box.dataset.archived='true';

                    message.textContent=
                        'Το πείραμα επαληθεύτηκε.';
                },
                'h65-load'
            )
        );
    }

    box.append(
        E('h4','Ορισμός κοινωνικής ομάδας και ταξινόμησης'),
        E('p',
            'origin: αρχική κοινωνική τάξη, '+
            'destination: επόμενη κοινωνική τάξη, '+
            'null: άγνωστη τάξη.'),
        E('small',
            'Υποστηρίζονται 2–8 διατεταγμένες τάξεις και '+
            'έως 500 αυτοτελή ζεύγη.'),
        table,
        E('h4','Σενάριο [origin, destination]: -1 = διατήρηση αγνώστου'),
        shock,
        B(
            'Υπολογισμός κοινωνικής κινητικότητας',
            run,
            'h65-run'
        ),
        B(
            'Επαναφορά αρχικού παραδείγματος',
            ()=>{
                table.value=JSON.stringify(example,null,2);
                shock.value='[0,1]';
                invalidate();
            }
        ),
        B(
            'Ιστορικό πειραμάτων κινητικότητας',
            refreshHistory,
            'h65-history-button'
        ),
        message,output,history
    );

    if(model.run)show(model.run);
}




/* Historical institutional inventory; no inferred authority. */

function h65Institution(host,d,s){

    const base=h50Scope(s);

    const key=h54Json(base);

    const box=E('details',null,'h65-institution');

    box.append(

        E('summary','Εργαστήριο θεσμικής ιστορίας'),

        E('p',
            'Καταγεγραμμένοι ρόλοι, οικογενειακές '+
            'και θεσμικές σχέσεις με αυτοτελή τεκμηρίωση.')
    );

    host.append(box);

    const layers=['roles','family','institutions'];

    if(
        base.world!=='historical'
        ||(base.category&&!layers.includes(base.category))
    ){

        box.append(E(
            'p',
            'Επίλεξε όλες τις θεματικές, ρόλους, '+
            'οικογένεια ή θεσμικές σχέσεις.'
        ));

        return;
    }

    const selected=base.category
        ?[base.category]
        :layers;

    const message=E('p',null,'h65i-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h65i-output');

    let serial=0;

    function guard(token){

        if(
            token!==serial
            ||!box.isConnected
            ||!dialog.open
            ||h54Json(h50Scope(S.get()))!==key
        )throw Error('Institutional context changed');
    }

    async function capture(){

        const token=++serial;

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        output.replaceChildren();

        message.textContent=
            'Ανάκτηση ιστορικών καταχωρίσεων…';

        try{

            const groups=[];

            const ids=new Set();

            for(const category of selected){

                const z=await h55Pages(
                    req,
                    {
                        mode:'ux02_context',
                        id:base.id,
                        year:base.year,
                        category
                    },
                    500,
                    ()=>guard(token)
                );

                guard(token);

                if(z.first.node.id!==base.id)
                    throw Error('Entity mismatch');

                for(const r of z.rows){

                    if(
                        !r.id
                        ||ids.has(r.id)
                        ||r.category!==category
                        ||(
                            r.subject!==base.id
                            &&r.object!==base.id
                        )
                    )throw Error(
                        'Invalid institutional claim'
                    );

                    ids.add(r.id);
                }

                groups.push({
                    category,
                    total:z.first.total,
                    rows:z.rows
                });
            }

            const payload={

                method:'6.0F-institutional-inventory-v1',

                world:'historical',

                scope:base,

                groups,

                total:ids.size,

                historical_verification:false,

                automatic_claim_creation:false,

                automatic_authority_inference:false,

                limitations:[
                    'Stored claims, not independently verified appointments or authority.',
                    'No missing date or tenure inferred.',
                    'No inference of kinship or succession from names or co-occurrence.',
                    'Separate API reads; not a transactional database snapshot.'
                ]
            };

            const result={
                ...payload,
                fingerprint:await h50Hash(payload)
            };

            guard(token);

            const names={
                roles:'Ρόλοι και αξιώματα',
                family:'Οικογενειακές σχέσεις',
                institutions:'Θεσμικές σχέσεις'
            };

            for(const group of groups){

                const section=E('details');

                section.append(
                    E('summary',
                        names[group.category]+
                        ' · '+group.total)
                );

                if(!group.total){

                    section.append(E(
                        'p',
                        'Δεν υπάρχουν καταχωρίσεις στο εύρος. '+
                        'Αυτό δεν αποδεικνύει ιστορική απουσία.'
                    ));
                }

                for(const r of group.rows){

                    const article=E(
                        'article',null,'h65i-record'
                    );

                    article.dataset.claimId=r.id;

                    article.append(

                        E('strong',claimText(r)),

                        E('p',
                            r.predicate+' · '+r.decision),

                        E('p',
                            'Αναφερόμενη ημερομηνία: '+
                            (r.date||'Άγνωστη')),

                        E('p',
                            'Αναφερόμενη λήξη: '+
                            (r.end_date||'Άγνωστη')),

                        E('small',
                            'Κατάσταση: '+(r.status||'Άγνωστη')),

                        E('small',
                            'Πηγή: '+(r.locator||'Άγνωστη θέση')),

                        E('small',r.id)
                    );

                    if(r.url)
                        article.append(urlLink(r.url));

                    if(r.pk!=null)
                        article.append(B(
                            'Αρχική καταχώριση',
                            ()=>detail(r.pk)
                        ));

                    for(const p of r.pages||[])
                        article.append(pageButton(p));

                    section.append(article);
                }

                output.append(section);
            }

            output.append(

                E('small',
                    'Οι ρόλοι δεν αποδεικνύουν αυτομάτως '+
                    'άσκηση εξουσίας ή πραγματικό έλεγχο.'),

                E('small',
                    'Δεν συμπληρώνονται αυτόματα θητείες, '+
                    'συγγένειες ή θεσμικές αρμοδιότητες.'),

                E('small','SHA-256: '+result.fingerprint),

                B(
                    'Εξαγωγή ιστορικού θεσμικού φακέλου',
                    async()=>{

                        guard(token);

                        if(
                            await h50Hash(payload)
                            !==result.fingerprint
                        )throw Error('Integrity mismatch');

                        h50Download(result);
                    },
                    'h65i-export'
                )
            );

            box.dataset.claimSets=JSON.stringify(
                Object.fromEntries(
                    groups.map(g=>[
                        g.category,
                        g.rows.map(r=>r.id).sort()
                    ])
                )
            );

            box.dataset.fingerprint=result.fingerprint;

            box.dataset.ready='true';

            message.textContent=
                'Ιστορικές καταχωρίσεις: '+ids.size;

        }catch(e){

            if(token===serial&&box.isConnected)
                message.textContent=String(e.message||e);
        }
    }

    box.append(
        B(
            'Ανάκτηση ιστορικού θεσμικού φακέλου',
            capture,
            'h65i-run'
        ),
        message,
        output
    );
}




/* ATLAS 6.0G CAUSAL DESIGN LABORATORY */

function h66Solve(t,shock){

    const {
        metric,unit,treated_group,
        comparison_group,cohort,
        treatment_year,assumptions,rows
    }=t;

    const label=v=>
        typeof v==='string'
        &&v.trim()
        &&v.length<=200;

    const keys=[
        'parallel_trends',
        'no_anticipation',
        'no_spillover',
        'stable_composition',
        'no_concurrent_shocks'
    ];

    const integer=(v,lo,hi)=>
        Number.isSafeInteger(v)
        &&v>=lo&&v<=hi;

    if(
        ![
            metric,unit,treated_group,
            comparison_group,cohort
        ].every(label)
        ||treated_group.trim()===comparison_group.trim()
        ||!integer(treatment_year,1800,2100)
        ||!assumptions
        ||!keys.every(k=>label(assumptions[k]))
        ||!Array.isArray(rows)
        ||rows.length<3||rows.length>100
        ||!Array.isArray(shock)
        ||shock.length!==2
        ||!integer(shock[0],-1e9,1e9)
        ||!integer(shock[1],0,1e9)
    )throw Error('Invalid experiment definition');

    for(let i=0;i<rows.length;i++){

        const r=rows[i];

        if(
            !r
            ||!integer(r.year,1800,2100)
            ||(i&&r.year<=rows[i-1].year)
            ||!integer(r.treated,-1e9,1e9)
            ||!integer(r.comparison,-1e9,1e9)
        )throw Error(
            'Missing, invalid or unordered observation; no imputation'
        );
    }

    const pre=rows.filter(
        r=>r.year<treatment_year
    );

    const post=rows.filter(
        r=>r.year>=treatment_year
    );

    if(pre.length<2||!post.length)
        throw Error(
            'At least two pre-periods and one post-period required'
        );

    const gap=r=>r.treated-r.comparison;

    const ref=pre.at(-1),g0=gap(ref);

    const [drift,width]=shock;

    function fraction(a,b=1){

        a=BigInt(a);
        b=BigInt(b);

        let x=a<0n?-a:a,y=b;

        while(y)[x,y]=[y,x%y];

        a/=x;
        b/=x;

        return b===1n
            ?String(a)
            :a+'/'+b;
    }

    const diagnostic=pre.map((r,i)=>({

        year:r.year,

        gap:gap(r),

        placebo_from_first:gap(r)-gap(pre[0]),

        annual_gap_change:i
            ?fraction(
                gap(r)-gap(pre[i-1]),
                r.year-pre[i-1].year
            )
            :null
    }));

    const contrasts=post.map(r=>{

        const years=r.year-ref.year;

        const counterfactual=
            r.comparison+g0+drift*years;

        const contrast=
            r.treated-counterfactual;

        return {

            year:r.year,

            years_since_reference:years,

            treated:r.treated,

            comparison:r.comparison,

            counterfactual,

            contrast,

            lower:contrast-width*years,

            upper:contrast+width*years
        };
    });

    const avg=k=>fraction(
        contrasts.reduce(
            (s,r)=>s+BigInt(r[k]),0n
        ),
        contrasts.length
    );

    return {

        reference:{
            year:ref.year,
            gap:g0
        },

        coverage:{
            pre:pre.length,
            post:post.length,
            missing:0,
            calendar_gaps:
                rows.at(-1).year-rows[0].year
                +1-rows.length
        },

        pretrend:diagnostic,

        contrasts,

        mean:{
            contrast:avg('contrast'),
            lower:avg('lower'),
            upper:avg('upper')
        },

        identification:'not_established',

        inference:'none'
    };
}


async function h66Experiment(scope,table,shock){

    if(
        scope.world!=='synthetic'
        ||scope.method!=='6.0G'
        ||scope.context?.world!=='historical'
    )throw Error('Synthetic scope required');

    const input={scope,table};

    const run={

        method:'6.0G-comparative-design-v1',

        world:'synthetic',

        input,

        input_sha256:await h50Hash(input),

        parameters:{
            shock,
            seed:null
        },

        result:h66Solve(table,shock),

        estimand:
            'Equal-weight mean of post-period descriptive contrasts relative to a conditional comparison trajectory',

        assumptions:[

            'Two aggregate groups with researcher-declared common outcome, units and cohort definition.',

            'Last observed pre-period is the reference.',

            'Counterfactual equals comparison outcome plus reference gap plus assumed annual differential trend.',

            'Sensitivity range varies the assumed differential trend, not sampling uncertainty.',

            'Pre-period gap changes are descriptive diagnostics and cannot establish parallel trends.',

            'No historical identification, statistical inference or causal verdict.'
        ],

        historical_verification:false,

        automatic_claim_creation:false
    };

    return {
        ...run,
        fingerprint:await h50Hash(run)
    };
}


async function h66Verify(run){

    if(
        run.world!=='synthetic'
        ||run.method!=='6.0G-comparative-design-v1'
        ||h54Json(
            await h66Experiment(
                run.input.scope,
                run.input.table,
                run.parameters.shock
            )
        )!==h54Json(run)
    )throw Error('Experiment integrity mismatch');

    return run;
}


async function h66Save(run){

    await h66Verify(run);

    const db=await h60Open();

    const scopeKey=h54Json(run.input.scope);

    const record={
        fingerprint:run.fingerprint,
        world:'synthetic',
        scopeKey,
        saved_at:new Date().toISOString(),
        run
    };

    const result=await new Promise((resolve,reject)=>{

        const tx=db.transaction('runs','readwrite');

        const store=tx.objectStore('runs');

        let saved=null,problem=null;

        const get=store.get(record.fingerprint);

        get.onsuccess=()=>{

            if(get.result){

                saved={
                    created:false,
                    record:get.result
                };

                return;
            }

            const count=store.index('scopeKey')
                .count(scopeKey);

            count.onsuccess=()=>{

                if(count.result>=20){

                    problem=Error(
                        'Capital archive limit reached'
                    );

                    tx.abort();

                    return;
                }

                store.add(record);

                saved={created:true,record};
            };
        };

        tx.oncomplete=()=>resolve(saved);

        tx.onerror=()=>reject(problem||tx.error);

        tx.onabort=()=>reject(
            problem||tx.error||Error('Archive aborted')
        );
    });

    if(
        result.record.scopeKey!==scopeKey
        ||result.record.world!=='synthetic'
        ||result.record.fingerprint!==run.fingerprint
    )throw Error('Capital archive identity mismatch');

    await h66Verify(result.record.run);

    return result;
}













const h66Cache=new Map();

function h66Panel(host,d,s){

    const base=h50Scope(s);

    const scope={
        world:'synthetic',
        method:'6.0G',
        context:base
    };

    const key=h54Json(scope);

    const box=E('details',null,'h66-panel');

    box.append(
        E('summary','Εργαστήριο συγκριτικής και αιτιώδους ανάλυσης'),
        E('strong','ΣΥΝΘΕΤΙΚΟΣ ΚΟΣΜΟΣ — Comparative Design'),
        E('p',
            'Οι συγκριτικές χρονοσειρές εισάγονται '+
            'από τον ερευνητή. Δεν αποτελούν '+
            'ιστορικά δεδομένα της επιλεγμένης οντότητας.')
    );

    host.append(box);

    if(base.world!=='historical')return;

    const example={"metric": "production index", "unit": "index points", "treated_group": "Συνθετική ομάδα Α", "comparison_group": "Συνθετική ομάδα Β", "cohort": "demo-v1", "treatment_year": 1962, "assumptions": {"parallel_trends": "not established", "no_anticipation": "not established", "no_spillover": "not established", "stable_composition": "not established", "no_concurrent_shocks": "not established"}, "rows": [{"year": 1960, "treated": 100, "comparison": 80}, {"year": 1961, "treated": 110, "comparison": 88}, {"year": 1962, "treated": 130, "comparison": 95}, {"year": 1964, "treated": 160, "comparison": 110}]};

    if(!h66Cache.has(key)){

        if(h66Cache.size>=6)
            h66Cache.delete(
                h66Cache.keys().next().value
            );

        h66Cache.set(key,{
            table:JSON.stringify(example,null,2),
            shock:'[0,2]',
            run:null
        });
    }

    const model=h66Cache.get(key);

    const table=E('textarea');

    table.className='h66-table';

    table.value=model.table;

    table.maxLength=20000;

    table.setAttribute(
        'aria-label','Συνθετικές συγκριτικές χρονοσειρές'
    );

    const shock=E('input');

    shock.className='h66-shock';

    shock.value=model.shock;

    shock.maxLength=200;

    shock.setAttribute(
        'aria-label','Διαφορική τάση και εύρος ευαισθησίας'
    );

    const output=E('div',null,'h66-output');

    const history=E('div',null,'h66-history');

    const message=E('p',null,'h66-message');

    message.setAttribute('role','status');

    let serial=0;

    function guard(token){

        if(
            token!==serial
            ||!box.isConnected
            ||!dialog.open
            ||h54Json(h50Scope(S.get()))!==h54Json(base)
        )throw Error('Experiment context changed');
    }

    function invalidate(){

        serial++;

        model.table=table.value;

        model.shock=shock.value;

        model.run=null;

        output.replaceChildren();

        delete box.dataset.fingerprint;

        delete box.dataset.archived;

        box.dataset.ready='false';
    }

    table.addEventListener('input',invalidate);

    shock.addEventListener('input',invalidate);





    function show(run){

        const t=run.input.table;

        const r=run.result;

        table.value=JSON.stringify(t,null,2);

        shock.value=JSON.stringify(
            run.parameters.shock
        );

        model.table=table.value;

        model.shock=shock.value;

        output.replaceChildren();

        box.dataset.ready='true';

        box.dataset.fingerprint=run.fingerprint;

        box.dataset.inputHash=run.input_sha256;

        box.dataset.result=JSON.stringify(r);

        box.dataset.world='synthetic';

        delete box.dataset.archived;

        function grid(headers,rows){

            const scroll=E('div',null,'h66-scroll');

            const table=E('table');

            const head=E('thead');

            const header=E('tr');

            for(const label of headers){

                const th=E('th',label);

                th.scope='col';

                header.append(th);
            }

            head.append(header);

            table.append(head);

            const body=E('tbody');

            for(const row of rows){

                const tr=E('tr');

                for(const v of row){

                    tr.append(E(
                        'td',
                        v===null?'—':String(v)
                    ));
                }

                body.append(tr);
            }

            table.append(body);

            scroll.append(table);

            return scroll;
        }

        output.append(

            E('strong',
                'Η ΑΙΤΙΩΔΗΣ ΤΑΥΤΟΠΟΙΗΣΗ ΔΕΝ ΕΧΕΙ ΤΕΚΜΗΡΙΩΘΕΙ'),

            E('p',
                t.treated_group+' / '+t.comparison_group),

            E('p',
                t.metric+' · '+t.unit+' · '+t.cohort),

            E('p',
                'Έναρξη παρέμβασης: '+t.treatment_year),

            E('p',
                'Έτος αναφοράς: '+r.reference.year),

            E('p',
                'Πριν: '+r.coverage.pre+
                ' · Μετά: '+r.coverage.post+
                ' · Χρονικά κενά: '+r.coverage.calendar_gaps),

            E('h4',
                'Μέση περιγραφική διαφορά'),

            E('p',
                r.mean.contrast+' '+t.unit),

            E('p',
                'Υπό συνθήκες εύρος ευαισθησίας: '+
                r.mean.lower+' έως '+r.mean.upper),

            E('small',
                'Το εύρος δεν είναι διάστημα εμπιστοσύνης. '+
                'Προκύπτει από υποθετικές μεταβολές '+
                'της διαφορικής τάσης.'),

            E('h4',
                'Διαγνωστικός έλεγχος πριν την παρέμβαση'),

            grid(
                [
                    'Έτος',
                    'Διαφορά ομάδων',
                    'Μεταβολή από πρώτο έτος',
                    'Ετήσια μεταβολή διαφοράς'
                ],
                r.pretrend.map(v=>[
                    v.year,
                    v.gap,
                    v.placebo_from_first,
                    v.annual_gap_change
                ])
            ),

            E('h4',
                'Παρατηρήσεις και υποθετική τροχιά'),

            grid(
                [
                    'Έτος',
                    'Ομάδα Α',
                    'Ομάδα Β',
                    'Υποθετική Α χωρίς παρέμβαση',
                    'Διαφορά',
                    'Κάτω όριο',
                    'Άνω όριο'
                ],
                r.contrasts.map(v=>[
                    v.year,
                    v.treated,
                    v.comparison,
                    v.counterfactual,
                    v.contrast,
                    v.lower,
                    v.upper
                ])
            )
        );

        const assumptions=E('details');

        assumptions.append(E(
            'summary',
            'Υποθέσεις ερευνητικού σχεδιασμού'
        ));

        const labels={

            parallel_trends:
                'Παράλληλες τάσεις',

            no_anticipation:
                'Απουσία προληπτικής αντίδρασης',

            no_spillover:
                'Απουσία επιδράσεων στη συγκριτική ομάδα',

            stable_composition:
                'Σταθερή σύνθεση ομάδων',

            no_concurrent_shocks:
                'Απουσία ταυτόχρονων διαφοροποιημένων μεταβολών'
        };

        for(const [k,label] of Object.entries(labels)){

            assumptions.append(
                E('h4',label),
                E('p',t.assumptions[k])
            );
        }

        output.append(

            assumptions,

            E('small',
                'Οι δηλωμένες υποθέσεις δεν πιστοποιούνται αυτόματα.'),

            E('small',
                'Παρόμοιες προγενέστερες τάσεις δεν αποδεικνύουν '+
                'αιτιώδη ταυτοποίηση.'),

            E('small',
                'Δεν γίνεται παρεμβολή, συμπλήρωση ελλιπών '+
                'παρατηρήσεων ή αυτόματη παραγωγή ιστορικής θεωρίας.'),

            E('small',
                'Οι μεταγενέστερες παρατηρήσεις έχουν ίσο βάρος. '+
                'Δεν χρησιμοποιούνται πληθυσμιακά βάρη.'),

            E('small',
                'Input SHA-256: '+run.input_sha256),

            E('small',
                'Experiment SHA-256: '+run.fingerprint),

            B(
                'Αρχειοθέτηση πειράματος',

                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    const token=serial;

                    guard(token);

                    const saved=await h66Save(run);

                    guard(token);

                    box.dataset.archived='true';

                    message.textContent=saved.created
                        ?'Το πείραμα αποθηκεύτηκε.'
                        :'Υπάρχει ήδη το ίδιο πείραμα.';

                    await refreshHistory();
                },

                'h66-save'
            ),

            B(
                'Εξαγωγή αναπαραγώγιμου πειράματος',

                async()=>{

                    if(model.run!==run)
                        throw Error('Stale experiment');

                    await h66Verify(run);

                    h60Download(run);
                },

                'h66-export'
            )
        );
    }


    async function run(){

        invalidate();

        const token=serial;

        try{

            const result=await h66Experiment(
                scope,
                JSON.parse(table.value),
                JSON.parse(shock.value)
            );

            guard(token);

            model.run=result;

            show(result);

            message.textContent=
                'Ο υπολογισμός ολοκληρώθηκε.';

        }catch(e){

            if(token===serial&&box.isConnected)
                message.textContent=String(e.message||e);
        }
    }

    async function refreshHistory(){

        const token=serial;

        const rows=await h60Catalog(scope);

        guard(token);

        history.replaceChildren();

        const select=E('select');

        select.className='h66-history-select';

        select.setAttribute(
            'aria-label','Συνθετικά συγκριτικά πειράματα'
        );

        for(const r of rows){

            const o=E(
                'option',
                r.saved_at+' · '+r.fingerprint.slice(0,12)
            );

            o.value=r.fingerprint;

            select.append(o);
        }

        history.append(
            E('p','Αποθηκευμένα πειράματα: '+rows.length),
            select,
            B(
                'Επαναφορά πειράματος',
                async()=>{

                    const r=rows.find(
                        v=>v.fingerprint===select.value
                    );

                    if(
                        !r
                        ||r.world!=='synthetic'
                        ||r.scopeKey!==key
                        ||r.fingerprint!==r.run.fingerprint
                    )throw Error('Archive identity mismatch');

                    const token=++serial;

                    const restored=await h66Verify(r.run);

                    guard(token);

                    model.run=restored;

                    show(restored);

                    box.dataset.archived='true';

                    message.textContent=
                        'Το πείραμα επαληθεύτηκε.';
                },
                'h66-load'
            )
        );
    }

    box.append(
        E('h4','Ομάδες σύγκρισης και υποθέσεις'),
        E('p',
            'treated: ομάδα παρέμβασης, '+
            'comparison: ομάδα σύγκρισης, '+
            'treatment_year: πρώτο έτος παρέμβασης.'),
        E('small',
            'Υποστηρίζονται 3–100 πλήρεις χρονολογημένες '+
            'παρατηρήσεις σε κοινό ορισμό και μονάδα.'),
        table,
        E('h4','Παράμετροι [ετήσια διαφορική τάση, εύρος απόκλισης]'),
        shock,
        B(
            'Εκτέλεση συγκριτικού πειράματος',
            run,
            'h66-run'
        ),
        B(
            'Επαναφορά αρχικού παραδείγματος',
            ()=>{
                table.value=JSON.stringify(example,null,2);
                shock.value='[0,2]';
                invalidate();
            }
        ),
        B(
            'Ιστορικό συγκριτικών πειραμάτων',
            refreshHistory,
            'h66-history-button'
        ),
        message,output,history
    );

    if(model.run)show(model.run);
}




/* ATLAS 6.0H INTEGRATED HISTORICAL LABORATORY */

const h67Kinds=[

    [
        '6.0A-node-removal-v1',
        'Δίκτυα',
        '.h60-panel',
        h60Verify
    ],

    [
        '6.0B-residual-concentration-v1',
        'Κεφάλαιο',
        '.h61-panel',
        h61Verify
    ],

    [
        '6.0C-equal-principal-v1',
        'Χρηματοδότηση',
        '.h62-panel',
        h62Verify
    ],

    [
        '6.0D-leontief-v1',
        'Παραγωγή',
        '.h63-panel',
        h63Verify
    ],

    [
        '6.0E-macro-deflation-v1',
        'Μακροοικονομία',
        '.h64-panel',
        h64Verify
    ],

    [
        '6.0F-cohort-mobility-v1',
        'Κινητικότητα',
        '.h65-panel',
        h65Verify
    ],

    [
        '6.0G-comparative-design-v1',
        'Συγκριτική ανάλυση',
        '.h66-panel',
        h66Verify
    ]
];


function h67Scopes(b){

    if(
        b.world!=='historical'
        ||typeof b.id!=='string'
        ||!b.id
    )throw Error('Historical context required');

    const out=[];

    const add=(i,scope)=>out.push({

        method:h67Kinds[i][0],

        scope
    });

    for(const review of ['','accepted']){

        if([
            '',
            'family',
            'ownership',
            'roles',
            'finance',
            'institutions',
            'other'
        ].includes(b.category))

            add(0,{...b,review});

        if(['','ownership'].includes(b.category))

            add(1,{

                world:'historical',

                method:'6.0B',

                id:b.id,

                year:b.year,

                review
            });
    }

    if(['','finance'].includes(b.category))

        add(2,{

            world:'historical',

            method:'6.0C',

            id:b.id,

            year:b.year,

            category:'finance'
        });

    for(let i=3;i<7;i++)

        add(i,{

            world:'synthetic',

            method:'6.0'+String.fromCharCode(65+i),

            context:b
        });

    return out;
}


async function h67Build(b,entries){

    const scopes=h67Scopes(b);

    const seen=new Set(),runs=[];

    if(
        !Array.isArray(entries)
        ||entries.length!==scopes.length
    )throw Error('Incomplete archive catalog');

    for(let i=0;i<scopes.length;i++){

        const {method,scope}=scopes[i];

        const key=h54Json(scope);

        const {rows}=entries[i];

        if(
            entries[i].scopeKey!==key
            ||!Array.isArray(rows)
            ||rows.length>20
        )throw Error('Archive scope mismatch');

        const verify=h67Kinds.find(
            k=>k[0]===method
        )[3];

        for(const row of rows){

            if(
                row.world!=='synthetic'
                ||row.scopeKey!==key
                ||row.run?.method!==method
                ||row.fingerprint!==row.run.fingerprint
                ||!/^[a-f0-9]{64}$/.test(
                    row.fingerprint
                )
                ||seen.has(row.fingerprint)
                ||h54Json(row.run.input.scope)!==key
            )throw Error('Archive identity mismatch');

            await verify(row.run);

            seen.add(row.fingerprint);

            runs.push({

                method,

                fingerprint:row.fingerprint,

                run:row.run
            });
        }
    }

    runs.sort((a,b)=>

        a.fingerprint<b.fingerprint?-1:

        a.fingerprint>b.fingerprint?1:0
    );

    const payload={

        method:'6.0H-catalog-v1',

        world:'synthetic',

        context:b,

        runs,

        counts:Object.fromEntries(

            h67Kinds.map(k=>[

                k[0],

                runs.filter(
                    r=>r.method===k[0]
                ).length
            ])
        ),

        historical_verification:false,

        automatic_claim_creation:false,

        limitations:[

            'Only saved experiments matching the selected context; not a historical evidence export.',

            'Independent reads, not a transactional catalog snapshot.',

            'No aggregation or comparison of incompatible estimands.'
        ]
    };

    return {

        ...payload,

        fingerprint:await h50Hash(payload)
    };
}




function h67Panel(host,d,s){

    const base=h50Scope(s);

    const key=h54Json(base);

    const box=E('details',null,'h67-panel');

    box.open=true;

    box.append(

        E('summary','Ενιαίο ιστορικό εργαστήριο'),

        E('p',

            'Ερευνητικό πλαίσιο: '+

            (d.node?.label||base.id)+

            ' · '+(base.year||'Όλες οι περίοδοι')),

        E('small',

            'Τα ιστορικά δεδομένα και τα συνθετικά '+

            'πειράματα διατηρούνται χωριστά.')
    );

    host.append(box);

    if(base.world!=='historical')return;

    const navigation=E('div',null,'h67-navigation');

    for(const [method,label,selector] of h67Kinds){

        const button=B(

            label,

            ()=>{

                const panel=host.querySelector(
                    selector
                );

                if(!panel)
                    throw Error('Laboratory unavailable');

                ui87Reveal(panel);panel.open=true;

                panel.scrollIntoView({

                    block:'start',

                    behavior:'auto'
                });

                panel.querySelector('summary')?.focus({
                    preventScroll:true
                });
            },

            'h67-navigation-button'
        );

        button.dataset.method=method;

        navigation.append(button);
    }

    navigation.append(B(

        'Θεσμική ιστορία',

        ()=>{

            const panel=host.querySelector(
                '.h65-institution'
            );

            if(!panel)
                throw Error('Institutional module unavailable');

            ui87Reveal(panel);panel.open=true;

            panel.scrollIntoView({block:'start'});

            panel.querySelector('summary')?.focus({
                preventScroll:true
            });
        }
    ));

    const message=E('p',null,'h67-message');

    message.setAttribute('role','status');

    const output=E('div',null,'h67-output');

    let serial=0;

    function guard(token){

        if(

            token!==serial

            ||!box.isConnected

            ||!dialog.open

            ||h54Json(h50Scope(S.get()))!==key

        )throw Error('Laboratory context changed');
    }

    async function capture(){

        const token=++serial;

        output.replaceChildren();

        box.dataset.ready='false';

        delete box.dataset.fingerprint;

        delete box.dataset.counts;

        delete box.dataset.runIds;

        message.textContent=

            'Επαλήθευση αποθηκευμένων πειραμάτων…';

        try{

            const scopes=h67Scopes(base);

            const entries=[];

            for(const item of scopes){

                const rows=await h60Catalog(
                    item.scope
                );

                guard(token);

                entries.push({

                    scopeKey:h54Json(item.scope),

                    rows
                });
            }

            const result=await h67Build(
                base,entries
            );

            guard(token);

            const cards=E('div',null,'h67-cards');

            for(const [method,label] of h67Kinds){

                const card=E('article');

                card.dataset.method=method;

                card.dataset.count=String(
                    result.counts[method]
                );

                card.append(

                    E('strong',

                        String(result.counts[method])),

                    E('span',label)
                );

                cards.append(card);
            }

            output.append(

                E('h4','Επαληθευμένα συνθετικά πειράματα'),

                cards,

                E('p',

                    'Σύνολο: '+result.runs.length)
            );

            if(!result.runs.length){

                output.append(E(

                    'p',

                    'Δεν υπάρχουν αποθηκευμένα πειράματα '+

                    'στο συγκεκριμένο ερευνητικό πλαίσιο.'
                ));
            }

            for(const item of result.runs){

                const row=E('details',null,'h67-run');

                row.dataset.fingerprint=item.fingerprint;

                row.dataset.method=item.method;

                const label=h67Kinds.find(

                    k=>k[0]===item.method

                )[1];

                row.append(

                    E('summary',

                        label+' · '+

                        item.fingerprint.slice(0,12)),

                    E('p','Συνθετικό πείραμα'),

                    E('small',

                        'Μέθοδος: '+item.method),

                    E('small',

                        'Input SHA-256: '+

                        item.run.input_sha256),

                    E('small',

                        'Experiment SHA-256: '+

                        item.fingerprint),

                    E('pre',

                        JSON.stringify(

                            item.run.parameters,

                            null,2
                        ))
                );

                row.append(B(

                    'Εξαγωγή συγκεκριμένου πειράματος',

                    async()=>{

                        guard(token);

                        await h67Kinds.find(

                            k=>k[0]===item.method

                        )[3](item.run);

                        guard(token);

                        h60Download(item.run);
                    }
                ));

                output.append(row);
            }

            output.append(

                E('small',

                    'Ο κατάλογος αφορά το επιλεγμένο '+

                    'πρόσωπο ή οργανισμό, έτος και θεματική. '+

                    'Δεν αποτελεί κατάλογο όλων των '+

                    'πειραμάτων της εφαρμογής.'),

                E('small',

                    'Τα πειράματα διατηρούν τις αυτοτελείς '+

                    'υποθέσεις και μονάδες τους. '+

                    'Δεν υπολογίζεται ενιαία βαθμολογία ισχύος.'),

                E('small',

                    'Δεν δημιουργούνται νέοι ιστορικοί '+

                    'ισχυρισμοί από συνθετικά αποτελέσματα.'),

                E('small',

                    'Catalog SHA-256: '+result.fingerprint),

                B(

                    'Εξαγωγή ενιαίου αναπαραγώγιμου φακέλου',

                    async()=>{

                        guard(token);

                        const check=await h67Build(

                            base,entries
                        );

                        guard(token);

                        if(

                            check.fingerprint

                            !==result.fingerprint

                        )throw Error('Catalog integrity mismatch');

                        h60Download(result);
                    },

                    'h67-export'
                )
            );

            box.dataset.fingerprint=result.fingerprint;

            box.dataset.counts=JSON.stringify(

                result.counts
            );

            box.dataset.runIds=JSON.stringify(

                result.runs.map(r=>r.fingerprint)
            );

            box.dataset.ready='true';

            message.textContent=

                'Επαληθεύτηκαν '+result.runs.length+

                ' αποθηκευμένα πειράματα.';

        }catch(e){

            if(token===serial&&box.isConnected){

                output.replaceChildren();

                message.textContent=String(e.message||e);
            }
        }
    }

    box.append(

        navigation,

        B(

            'Ανάκτηση και επαλήθευση όλων των πειραμάτων',

            capture,

            'h67-refresh'
        ),

        message,

        output
    );
}




/* ATLAS UI RECONSTRUCTION TB-087 */

const ui87Groups=[
    ['records','Καταγραφές'],
    ['compare','Σύγκριση'],
    ['discovery','Ανακάλυψη'],
    ['research','Ερευνητικές εργασίες'],
    ['lab','Πειράματα'],
    ['all','Όλα τα εργαλεία']
];

const ui87Modules=[
    ['compare','compare','.ux04-comparison','Σύγκριση οντοτήτων'],

    ['discovery','analysis','.ux06b-analysis','Συνδυασμένη αναζήτηση'],
    ['discovery','hypotheses','.h51-panel','Υποθέσεις και αντιτεκμήρια'],

    ['research','synthesis','.h50-synthesis','Σύνθεση γνώσης'],
    ['research','plan','.h53-panel','Ερευνητικό σχέδιο'],
    ['research','versions','.h54-panel','Εξαρτήσεις και εκδόσεις'],
    ['research','workflow','.h55-panel','Ολοκληρωμένη έρευνα'],
    ['research','institutions','.h65-institution','Θεσμική ιστορία'],

    ['lab','catalog','.h67-panel','Κατάλογος πειραμάτων'],
    ['lab','network','.h60-panel','Δίκτυα'],
    ['lab','capital','.h61-panel','Συγκέντρωση κεφαλαίου'],
    ['lab','finance','.h62-panel','Χρηματοδότηση'],
    ['lab','production','.h63-panel','Παραγωγή'],
    ['lab','macro','.h64-panel','Μακροοικονομία'],
    ['lab','mobility','.h65-panel','Κοινωνική κινητικότητα'],
    ['lab','causal','.h66-panel','Συγκριτική ανάλυση']
];

const ui87Memory=new Map();
const ui87Controllers=new WeakMap();

function ui87Button(label,cls,fn){

    const b=document.createElement('button');

    b.type='button';
    b.className=cls;
    b.textContent=label;

    b.addEventListener('click',fn);

    return b;
}

function ui87Arrange(host,d,s){

    if(
        ui87Compat()
        ||ui87Controllers.has(host)
    )return;

    const base=h50Scope(s);
    const key=JSON.stringify(base);

    const original=[...host.children];

    const panes=original.map(node=>{

        const match=ui87Modules.find(
            m=>node.matches(m[2])
        );

        return {
            node,
            group:match?.[0]||'records',
            tool:match?.[1]||'',
            label:match?.[3]||''
        };
    });

    const available=ui87Groups.filter(
        ([g])=>g==='all'||panes.some(
            p=>p.group===g
        )
    );

    const nav=document.createElement('nav');

    nav.className='ui87-desk-nav';

    nav.setAttribute(
        'aria-label',
        'Ενότητες ερευνητικού γραφείου'
    );

    const title=document.createElement('h2');

    title.textContent='Γραφείο έρευνας';

    const primary=document.createElement('div');
    primary.className='ui87-primary';

    const secondary=document.createElement('div');
    secondary.className='ui87-secondary';

    const note=document.createElement('p');
    note.className='ui87-task-note';
    note.setAttribute('role','status');

    nav.append(title,primary,secondary,note);
    host.prepend(nav);

    function select(group,tool){

        if(!available.some(x=>x[0]===group))
            group=available[0][0];

        const candidates=panes.filter(
            p=>p.group===group&&p.tool
        );

        if(
            candidates.length
            &&!candidates.some(p=>p.tool===tool)
        )tool=candidates[0].tool;

        if(!candidates.length)tool='';

        if(
            ui87Memory.size>=24
            &&!ui87Memory.has(key)
        )ui87Memory.delete(
            ui87Memory.keys().next().value
        );

        ui87Memory.set(key,{group,tool});

        host.dataset.ui87Group=group;
        host.dataset.ui87Tool=tool;

        for(const p of panes){

            p.node.dataset.ui87Visible=String(
                Number(
                    group==='all'
                    ||(
                        p.group===group
                        &&(!tool||p.tool===tool)
                    )
                )
            );
        }

        for(const b of primary.children)
            b.setAttribute(
                'aria-pressed',
                String(b.dataset.section===group)
            );

        secondary.replaceChildren();

        for(const p of candidates){

            const b=ui87Button(
                p.label,
                'ui87-tool',
                ()=>select(group,p.tool)
            );

            b.dataset.tool=p.tool;

            b.setAttribute(
                'aria-pressed',
                String(p.tool===tool)
            );

            secondary.append(b);
        }

        secondary.hidden=candidates.length<2;

        note.textContent=
            group==='all'
                ?'Πλήρης κατάλογος εργαλείων.'
                :group==='lab'
                ?'Συνθετικά πειράματα — δεν αποτελούν ιστορικά γεγονότα.'
                :group==='records'
                ?'Ιστορικές καταχωρίσεις στο ενεργό πλαίσιο.'
                :'Επίλεξε εργασία χωρίς αλλαγή του ιστορικού πλαισίου.';

        const chosen=panes.find(
            p=>p.tool===tool&&p.group===group
        );

        if(chosen?.node.tagName==='DETAILS')
            chosen.node.open=true;
    }

    for(const [g,label] of available){

        const b=ui87Button(
            label,
            'ui87-task',
            ()=>select(g,'')
        );

        b.dataset.section=g;

        primary.append(b);
    }

    // Preserve access if comparison is embedded in the
    // existing records component rather than a sibling.

    const comparison=host.querySelector(
        '.ux04-comparison'
    );

    if(
        comparison
        &&!panes.some(p=>p.group==='compare')
    ){

        primary.append(ui87Button(
            'Σύγκριση',
            'ui87-compare-shortcut',
            ()=>{

                select('records','');

                for(
                    let p=comparison;
                    p&&p!==host;
                    p=p.parentElement
                ){

                    if(p.tagName==='DETAILS')
                        p.open=true;
                }

                comparison.scrollIntoView({
                    block:'start'
                });
            }
        ));
    }

    const controller={

        reveal(node){

            const p=panes.find(
                p=>p.node===node||p.node.contains(node)
            );

            if(p)select(p.group,p.tool);
        }
    };

    ui87Controllers.set(host,controller);

    const saved=ui87Memory.get(key)||{
        group:'records',
        tool:''
    };

    select(saved.group,saved.tool);
}

function ui87Reveal(node){

    for(
        let p=node.parentElement;
        p;
        p=p.parentElement
    ){

        const c=ui87Controllers.get(p);

        if(c){

            c.reveal(node);

            return;
        }
    }
}





/* ATLAS UI RECONSTRUCTION TB-088 */

const ui88Labels={

    biography:'Βιογραφία',

    roles:'Διοίκηση και αξιώματα',

    family:'Οικογένεια',

    ownership:'Ιδιοκτησία και συμμετοχές',

    finance:'Οικονομικά στοιχεία',

    institutions:'Θεσμικές σχέσεις',

    other:'Λοιπές καταχωρίσεις'
};

const ui88Templates={

    person:{
        label:'Φυσικό πρόσωπο',
        order:[
            'biography','roles','family',
            'ownership','institutions',
            'finance','other'
        ]
    },

    bank:{
        label:'Τραπεζικό προφίλ',
        order:[
            'finance','ownership','roles',
            'institutions','biography',
            'family','other'
        ]
    },

    industrial:{
        label:'Βιομηχανικό προφίλ',
        order:[
            'finance','ownership','roles',
            'institutions','other',
            'biography','family'
        ]
    },

    public:{
        label:'Θεσμικό προφίλ',
        order:[
            'institutions','roles','finance',
            'ownership','biography',
            'family','other'
        ]
    },

    family:{
        label:'Οικογενειακό προφίλ',
        order:[
            'family','biography','ownership',
            'roles','finance',
            'institutions','other'
        ]
    },

    group:{
        label:'Εταιρικός όμιλος',
        order:[
            'ownership','finance','roles',
            'institutions','other',
            'biography','family'
        ]
    },

    generic:{
        label:'Ιστορική οντότητα',
        order:[
            'roles','ownership','finance',
            'institutions','biography',
            'family','other'
        ]
    }
};

const ui88States={

    available:'Διαθέσιμα στοιχεία',

    partial:'Μερική τεκμηρίωση',

    unknown:'Δεν έχει καταγραφεί',

    out_of_scope:'Εκτός ενεργού περιόδου',

    conflicting:'Αντικρουόμενα στοιχεία'
};

const ui88Reviews={

    accepted:'Αποδεκτή καταχώριση',

    unreviewed:'Προς επαλήθευση',

    contested:'Αμφισβητούμενη',

    rejected:'Απορριφθείσα'
};

const ui88Metrics={

    assets:'Σύνολο ενεργητικού',

    equity:'Ίδια κεφάλαια',

    deposits:'Καταθέσεις',

    loans:'Δάνεια',

    capital:'Κεφάλαιο',

    disbursements:'Εκταμιεύσεις',

    liabilities:'Υποχρεώσεις',

    revenue:'Έσοδα'
};


function ui88Compat(){

    try{

        return ui87Compat()

            ||sessionStorage.getItem(
                'atlas.ui88.compat'
            )==='1';

    }catch{

        return ui87Compat();
    }
}


function ui88Model(d,s){

    if(
        !d.node
        ||d.node.id!==s.entity
        ||!d.profile
        ||!Array.isArray(d.rows)
    )return null;

    const p=d.profile;

    const preset=Object.hasOwn(
        ui88Templates,p.preset
    )?p.preset:'generic';

    const template=ui88Templates[preset];

    const modules=template.order.map(k=>{

        const m=p.modules?.[k];

        return {

            key:k,

            label:ui88Labels[k],

            total:Number.isInteger(m?.total)
                ?m.total:null,

            state:m?.state||'unknown'
        };
    });

    const readouts=Array.isArray(p.readouts)
        ?p.readouts.slice(0,4)
        :[];

    return {

        preset,

        template,

        modules,

        readouts,

        total:d.total,

        rows:d.rows
    };
}


async function ui88OpenClaim(s,category,offset,id){

    const before=h54Json(S.get());

    if(
        typeof id!=='string'
        ||!id
        ||!Number.isInteger(offset)
        ||offset<0
    )throw Error('Invalid historical claim location');

    const response=await req({

        mode:'ux02_context',

        id:s.entity,

        year:s.year,

        category,

        offset
    });

    if(
        before!==h54Json(S.get())
        ||!dialog.open
    )return;

    if(
        response.node?.id!==s.entity
        ||!response.rows?.some(r=>r.id===id)
    )throw Error(
        'Η καταχώριση δεν βρίσκεται πλέον στην ίδια θέση.'
    );

    S.restoreClaim({

        page:'entity',

        entity:s.entity,

        facet:category,

        offset

    },id);

    return render();
}


function ui88Profile(d,s){

    const model=ui88Model(d,s);

    if(!model)return;

    const host=body;

    const old=[...host.childNodes];

    const page=E('section',null,'ui88-profile');

    page.dataset.entityId=d.node.id;
    page.dataset.preset=model.preset;
    page.dataset.total=String(model.total);
    page.dataset.year=s.year||'';
    page.dataset.facet=s.facet||'';

    const hero=E('header',null,'ui88-profile-hero');

    const type=model.template.label;

    hero.append(

        E(
            'p',
            'ΙΣΤΟΡΙΚΟΣ ΑΤΛΑΝΤΑΣ / '+type,
            'ui88-eyebrow'
        ),

        E('h1',d.node.label),

        E(
            'p',
            s.year
                ?'Ιστορική προβολή · '+s.year
                :'Όλες οι καταγεγραμμένες περίοδοι',
            'ui88-period'
        )
    );

    if(d.node.kind==='unresolved_name'){

        hero.append(E(

            'small',

            'Η ακριβής ταυτότητα της οντότητας παραμένει προς επαλήθευση.',

            'ui88-warning'
        ));
    }

    if(model.preset!=='person'){

        hero.append(E(
            'small',
            'Ο τύπος παρουσίασης δεν αποτελεί αυτοτελή ιστορική ή νομική ταξινόμηση.'
        ));
    }

    const actions=E('div',null,'ui88-actions');

    actions.append(

        B(
            'Εξερεύνηση σχέσεων',
            ()=>{
                S.mode('canvas');
                return render();
            },
            'ui88-go-canvas'
        ),

        B(
            'Γραφείο έρευνας',
            ()=>{
                S.mode('desk');
                return render();
            },
            'ui88-go-desk'
        ),

        B(
            'Τεκμήρια',
            ()=>{
                const toggle=dialog.querySelector(
                    '.ui87-evidence-toggle'
                );

                if(
                    dialog.dataset.ui87Evidence!=='open'
                    &&toggle
                )toggle.click();

                dialog.querySelector(
                    '.ux01-inspector'
                )?.scrollIntoView({
                    block:'nearest'
                });
            },
            'ui88-go-evidence'
        )
    );

    hero.append(actions);

    page.append(hero);

    if(
        model.readouts.length
        &&['','finance'].includes(s.facet)
    ){

        const overview=E(
            'section',null,'ui88-metrics'
        );

        overview.append(

            E('h2','Οικονομική εικόνα'),

            E(
                'p',
                'Αυτοτελή καταγεγραμμένα μεγέθη. Δεν αποτελούν απαραίτητα κοινό ισολογισμό.',
                'ui88-muted'
            )
        );

        const grid=E('div',null,'ui88-metric-grid');

        for(const m of model.readouts){

            const record=m.record;

            const card=E(
                'article',null,'ui88-metric'
            );

            card.dataset.metric=m.key||'';
            card.dataset.claimId=record?.id||'';

            const valid=

                m.value!==null

                &&m.value!==undefined

                &&record

                &&!record.blocked

                &&m.state!=='conflicting'

                &&m.state!=='unknown';

            card.append(

                E(
                    'h3',
                    ui88Metrics[m.key]||m.key||'Μέτρηση'
                ),

                E(
                    'strong',
                    valid?String(m.value):'Μη διαθέσιμο',
                    'ui88-value'
                ),

                E(
                    'p',
                    record?.scope?.unit
                        ||'Μονάδα μη προσδιορισμένη'
                ),

                E(
                    'small',
                    m.day||'Άγνωστη ημερομηνία'
                ),

                E(
                    'small',
                    ui88States[m.state]||'Μη αξιολογημένο'
                ),

                E(
                    'small',
                    ui88Reviews[record?.decision]
                        ||'Κατάσταση άγνωστη'
                )
            );

            if(!valid){

                card.append(E(

                    'small',

                    'Δεν παρουσιάζεται μη ασφαλής αριθμητική τιμή.'
                ));
            }

            if(
                record?.id
                &&Number.isInteger(m.offset)
                &&typeof m.category==='string'
            ){

                const b=B(

                    'Δες την καταχώριση',

                    ()=>ui88OpenClaim(
                        s,m.category,m.offset,record.id
                    ),

                    'ui88-metric-source'
                );

                b.dataset.claimId=record.id;

                card.append(b);
            }

            grid.append(card);
        }

        overview.append(grid);

        page.append(overview);
    }

    const topics=E(
        'section',null,'ui88-topics'
    );

    topics.append(

        E('h2','Θεματικές ενότητες'),

        E(
            'p',
            'Οι αριθμοί μετρούν καταχωρίσεις και όχι ανεξάρτητες αποδείξεις.',
            'ui88-muted'
        )
    );

    const grid=E('div',null,'ui88-topic-grid');

    function topic(k,label,total,state){

        const b=B(

            '',

            ()=>move({
                facet:k,
                offset:0
            }),

            'ui88-topic'
        );

        b.dataset.facet=k;

        b.setAttribute(

            'aria-pressed',

            String((s.facet||'')===k)
        );

        b.append(

            E('span',label),

            E(
                'strong',
                total===null?'—':String(total)
            ),

            E(
                'small',
                ui88States[state]||state
            )
        );

        return b;
    }

    grid.append(topic(

        '',

        'Όλες οι καταχωρίσεις',

        Number.isInteger(d.claim_total)
            ?d.claim_total
            :null,

        'Συνολική επισκόπηση'
    ));

    for(const m of model.modules){

        grid.append(topic(

            m.key,

            m.label,

            m.total,

            m.state
        ));
    }

    topics.append(grid);

    page.append(topics);

    const records=E(
        'section',null,'ui88-records'
    );

    records.append(

        E(
            'h2',
            s.facet
                ?ui88Labels[s.facet]||'Καταχωρίσεις'
                :'Ιστορικές καταχωρίσεις'
        ),

        E(
            'p',
            model.total+' καταχωρίσεις στο ενεργό εύρος',
            'ui88-muted'
        )
    );

    if(!model.rows.length){

        records.append(E(

            'p',

            'Δεν έχουν καταγραφεί στοιχεία σε αυτό το εύρος. Αυτό δεν αποδεικνύει ιστορική απουσία.',

            'ui88-empty'
        ));
    }

    const rows=model.rows;

    for(const r of rows){

        const article=E(
            'article',null,'ui88-record'
        );

        article.dataset.claimId=r.id;

        if(s.selected===r.id)
            article.dataset.selected='true';

        const metadata=E(
            'div',null,'ui88-record-meta'
        );

        metadata.append(

            E(
                'span',
                r.date||'Άγνωστη ημερομηνία'
            ),

            E(
                'span',
                ui88Labels[r.category]||r.category
            ),

            E(
                'span',
                ui88Reviews[r.decision]
                    ||r.decision
                    ||'Μη αξιολογημένο'
            )
        );

        const text=String(

            r.summary

            ||r.literal

            ||claimText(r)

            ||''
        );

        const title=E(

            'h3',

            r.peer_label||claimText(r)
        );

        article.append(

            metadata,

            title,

            E(
                'p',
                text.length>550
                    ?text.slice(0,550)+'…'
                    :text
            )
        );

        if(r.amount!=null||r.value!=null){

            article.append(E(

                'p',

                'Αναφερόμενο ποσό / τιμή: '+

                (
                    r.amount!=null
                        ?String(r.amount)
                        :String(r.value)
                )+

                ' '+(r.unit||'')
            ));
        }

        article.append(

            E(
                'small',
                r.locator||'Θέση πηγής μη καταγεγραμμένη'
            ),

            B(

                'Επιθεώρηση τεκμηρίου',

                ()=>ui88OpenClaim(
                    s,
                    s.facet||'',
                    Number(s.offset||0),
                    r.id
                ),

                'ui88-record-source'
            )
        );

        records.append(article);
    }

    const pager=E('div',null,'ui88-pager');

    const offset=Number(s.offset||0);

    const prev=B(

        'Προηγούμενη σελίδα',

        ()=>move({
            offset:Math.max(0,offset-25)
        })
    );

    prev.disabled=offset===0;

    const next=B(

        'Επόμενη σελίδα',

        ()=>move({offset:offset+25})
    );

    next.disabled=offset+25>=model.total;

    pager.append(

        prev,

        E(
            'span',
            rows.length
                ?`${offset+1}–${offset+rows.length} / ${model.total}`
                :'0 καταχωρίσεις'
        ),

        next
    );

    records.append(pager);

    page.append(records);

    // Keep every original live control and renderer.
    // No cloned controls, rewritten data or second state.

    const advanced=E(
        'details',null,'ui88-advanced'
    );

    advanced.append(E(

        'summary',

        'Αναλυτικές προβολές και πλήρης φάκελος'
    ));

    const original=E(
        'div',null,'ui88-original-profile'
    );

    original.append(...old);

    advanced.append(original);

    page.append(advanced);

    host.append(page);
}


function ui88Canvas(d,s){

    if(!d.node||d.node.id!==s.entity)return;

    const levels=[

        'Επισκόπηση',

        'Δίκτυο σχέσεων',

        'Πίνακας σχέσεων',

        'Χρονολόγιο',

        'Ιστορικό σύστημα',

        'Δομικές κοινότητες'
    ];

    const intro=E(
        'section',null,'ui88-canvas-intro'
    );

    intro.append(

        E(
            'p',
            'ΕΞΕΡΕΥΝΗΣΗ / '+(levels[s.level]||'Επισκόπηση'),
            'ui88-eyebrow'
        ),

        E('h1',d.node.label),

        E(
            'p',
            s.year||'Όλες οι περίοδοι'
        ),

        E(
            'small',
            'Δομική και χρονική εξερεύνηση πραγματικών καταχωρίσεων. Δεν αποτελεί γεωγραφικό χάρτη.'
        )
    );

    body.prepend(intro);
}


function entity(d,s){

    const result=ui88OriginalEntity(d,s);

    if(
        !ui88Compat()
        &&s.world==='historical'
        &&s.page==='entity'
    ){

        if(s.mode==='profile')
            ui88Profile(d,s);

        if(s.mode==='canvas')
            ui88Canvas(d,s);
    }

    return result;
}


 function ui88OriginalEntity(d,s){

    body.append(

        E('h2',d.node.label),

        E('p',
            d.node.kind+' · '+d.node.namespace,
            'ux01-muted'),

        E('p',
            d.total+
            ' ισχυρισμοί στο φίλτρο · 25 ανά σελίδα. '+
            'Οι αναφορές δεν είναι επαληθευμένα γεγονότα.')
    );

    if(s.mode==='profile'){
        ux02Profile(d,s);
        for(const r of d.rows){

            const card=E(
                'article',null,'ux01-record'
            );

            card.append(

                E('strong',claimText(r)),

                selectButton(r),

                E('small',describe(r))
            );

            body.append(card);
        }

    }else if(s.mode==='canvas'){
        ux03Canvas(d,s);
    }else{

        ux04Desk(d,s);
        const table=E(
            'table',null,'ux01-table'
        );

        const head=E('tr');

        for(const label of [
            'Ημερομηνία','Καταχώριση','Ισχυρισμός'
        ]){

            head.append(E('th',label));
        }

        table.append(head);

        for(const r of d.rows){

            const tr=E('tr');

            const cell=E('td');

            cell.append(selectButton(r));

            tr.append(

                E('td',r.date??'Άγνωστη'),

                E('td',claimText(r)),

                cell
            );

            table.append(tr);
        }

        const wrap=E(
            'div',null,'ux01-scroll'
        );

        wrap.append(table);

        body.append(wrap);
    }

    if(!d.rows.length)
        body.append(E(
            'p',
            'Δεν βρέθηκαν εγγραφές στο φίλτρο. '+
            'Δεν τεκμηριώνεται ιστορική απουσία.'
        ));

    rawQuery.value=d.node.label.slice(0,120);

    rawQuery.disabled=false;
 }

 async function searchRaw(){

    const s=S.get();

    const n=cached?.data?.node;

    if(
        !n||s.page!=='entity'||
        s.world!=='historical'
    )return;

    const token=++rawTicket;

    const phrase=rawQuery.value.trim();

    rawOut.replaceChildren(
        E('p','Αναζήτηση…')
    );

    const d=await req({

        mode:'primary_evidence_discovery',

        id:s.entity,

        q:phrase
    });

    if(
        token!==rawTicket||
        S.get().entity!==s.entity||
        !dialog.open
    )return;

    rawOut.replaceChildren(E(

        'p',

        d.total+
        ' σελίδες · εμφανίζονται έως 25. '+
        'Αναζήτηση κειμένου χωρίς χρονικό φίλτρο.'
    ));

    for(const r of d.rows){

        const b=B(

            'Σελίδα '+r.page+' · '+r.snippet,

            ()=>{

                S.raw({

                    ...r,

                    definition:d.definition,

                    entityLabel:n.label
                });

                return render();
            },

            'ux01-raw-result'
        );

        b.dataset.sha256=r.sha256;

        b.dataset.page=String(r.page);

        rawOut.append(b);
    }
 }

 

/* ATLAS TB150 UX-06A UNIFIED EXPERIENCE */

const ux06Key='atlas.workspace.context.v06';

const ux06Auto='atlas.workspace.autostart.v06';

let ux06HomeMessage=null;

let ux06ResumeButton=null;

function ux06Validate(s){

    const keys=[
        'mode','world','year','page','entity',
        'collection','facet','level','q','kind',
        'selected','raw','offset'
    ];

    const str=(v,n=2000)=>
        typeof v==='string'&&v.length<=n;

    if(
        !s||typeof s!=='object'||Array.isArray(s)
        ||Object.keys(s).length!==keys.length
        ||keys.some(k=>!Object.hasOwn(s,k))
    )throw Error('Invalid saved context');

    if(
        s.world!=='historical'
        ||!['profile','canvas','desk'].includes(s.mode)
        ||!['directory','entity','folder'].includes(s.page)
        ||!str(s.year,4)
        ||(s.year&&!/^\d{4}$/.test(s.year))
        ||!['collection','facet','q','kind'].every(
            k=>str(s[k])
        )
        ||!Number.isInteger(s.level)
        ||s.level<0||s.level>5
        ||!Number.isInteger(s.offset)
        ||s.offset<0||s.offset>1000000
        ||!(s.entity===null||str(s.entity,300))
        ||!(s.selected===null||str(s.selected,300))
    )throw Error('Invalid saved scope');

    if(s.page==='entity'&&!s.entity)
        throw Error('Missing entity');

    if(
        s.selected!==null
        &&(!s.selected||s.page!=='entity'||s.raw!==null)
    )throw Error('Invalid claim selection');

    if(s.raw!==null){

        if(
            !s.raw||typeof s.raw!=='object'
            ||Array.isArray(s.raw)
        )throw Error('Invalid raw selection');

        ux05RawKey(s.raw);
    }

    return s;
}

function ux06Save(){

    const s=S.get();

    if(s.world!=='historical')return;

    try{

        ux06Validate(s);

        localStorage.setItem(

            ux06Key,

            JSON.stringify({

                version:1,

                context:s,

                peer:ux04Peers.get(s.world)||null,

                saved_at:new Date().toISOString()
            })
        );

        if(ux06ResumeButton)
            ux06ResumeButton.disabled=false;

    }catch(e){

        if(status){

            status.textContent+=

                ' Η κατάσταση δεν αποθηκεύτηκε: '+

                String(e.message||e);
        }
    }
}

function ux06Load(){

    const value=localStorage.getItem(ux06Key);

    if(!value)return null;

    const x=JSON.parse(value);

    if(x.version!==1)
        throw Error('Unsupported saved workspace');

    ux06Validate(x.context);

    if(

        x.peer!==null

        &&(
            typeof x.peer!=='string'

            ||!x.peer

            ||x.peer.length>300
        )

    )throw Error('Invalid comparison peer');

    return x;
}

async function ux06Resume(){

    const saved=ux06Load();

    if(!saved)return open();

    const s=clone(saved.context);

    const previous=JSON.stringify(S.get());

    const previousTicket=ticket;

    if(s.page==='entity'){

        const d=await req({

            mode:'ux02_context',

            id:s.entity,

            year:s.year,

            category:s.facet,

            offset:s.offset
        });

        if(d.node.id!==s.entity)
            throw Error('Η οντότητα δεν αντιστοιχεί πλέον.');

        if(

            s.selected

            &&!d.rows.some(r=>r.id===s.selected)

        ){

            throw Error(

                'Ο αποθηκευμένος ισχυρισμός δεν βρίσκεται '+

                'πλέον στο αρχικό εύρος. '+

                'Η αποθηκευμένη κατάσταση δεν διαγράφηκε.'
            );
        }
    }



    if(s.raw){

        const r=s.raw;

        const spec={"mode":"evidence_text_page","digest_key":"sha256","path":[],"sha":"sha256","page":"page","hash":"body_hash","body":"body"};

        const params={

            mode:spec.mode,

            page:String(r.page)
        };

        params[spec.digest_key]=r.sha256;

        const response=await req(params);

        const page=spec.path.reduce(

            (v,k)=>v?.[k],

            response
        );

        if(

            !page

            ||page[spec.sha]!==r.sha256

            ||!/^\d+$/.test(String(page[spec.page]))

            ||Number(page[spec.page])!==r.page

        ){

            throw Error(

                'Το PDF ή η φυσική σελίδα '+

                'δεν έχει την αποθηκευμένη ταυτότητα.'
            );
        }

        if(

            spec.hash

            &&page[spec.hash]!==r.body_hash

        ){

            throw Error(

                'Το αποτύπωμα κειμένου '+

                'του τεκμηρίου έχει αλλάξει.'
            );
        }

        if(spec.body){

            if(typeof page[spec.body]!=='string'){

                throw Error(

                    'Δεν επιστράφηκε το αρχικό κείμενο.'
                );
            }

            const bytes=await crypto.subtle.digest(

                'SHA-256',

                new TextEncoder().encode(

                    page[spec.body]
                )
            );

            const digest=Array.from(

                new Uint8Array(bytes),

                b=>b.toString(16).padStart(2,'0')

            ).join('');

            if(digest!==r.body_hash){

                throw Error(

                    'Αποτυχία ανεξάρτητης '+

                    'επαλήθευσης του κειμένου.'
                );
            }
        }

        if(!spec.hash&&!spec.body){

            throw Error(

                'Απουσία αποτυπώματος κειμένου.'
            );
        }
    }

    if(

        previousTicket!==ticket

        ||previous!==JSON.stringify(S.get())

    ){

        throw Error(

            'Η επαναφορά ακυρώθηκε επειδή '+

            'άλλαξε η ενεργή έρευνα.'
        );
    }

    if(S.get().world!=='historical')
        throw Error('World mismatch');

    S.resume(s);

    if(saved.peer)
        ux04Peers.set(s.world,saved.peer);
    else
        ux04Peers.delete(s.world);

    return open();
}

async function render(){

    const pending=renderCore();

    const current=ticket;

    await pending;

    if(

        current===ticket

        &&dialog?.open

        &&dialog.dataset.ready==='true'

    ){

        ux06Save();
    }
}

function ux06Home(host){

    if(document.querySelector('.ux06-home'))
        return;

    const home=E('section',null,'ux06-home');

    home.setAttribute(
        'aria-label','Atlas · Αρχική σελίδα'
    );

    const eyebrow=E(
        'p','ATLAS OF POWER','ux06-eyebrow'
    );

    const title=E(
        'h1','Ιστορικός άτλαντας'
    );

    const text=E(

        'p',

        'Εξερεύνησε πρόσωπα, οργανισμούς, '+

        'θεσμούς και τις μεταξύ τους ιστορικές σχέσεις.'
    );

    ux06HomeMessage=E(
        'p',null,'ux06-home-message'
    );

    ux06HomeMessage.setAttribute('role','status');

    function launch(fn){

        ux06HomeMessage.textContent='';

        return Promise.resolve()

            .then(fn)

            .catch(e=>{

                ux06HomeMessage.textContent=
                    String(e.message||e);
            });
    }

    const actions=E(
        'div',null,'ux06-actions'
    );

    ux06ResumeButton=B(

        'Συνέχεια τελευταίας έρευνας',

        ()=>launch(ux06Resume),

        'ux06-resume'
    );

    ux06ResumeButton.disabled=true;

    const start=B(

        'Άνοιγμα Atlas',

        ()=>launch(()=>open()),

        'ux06-start'
    );

    actions.append(
        start,
        ux06ResumeButton,

        B(

            'Ερευνητικός φάκελος',

            ()=>launch(()=>{

                S.scope({
                    page:'folder',
                    offset:0
                });

                return open();
            }),

            'ux06-folder'
        )
    );

    const search=E(
        'div',null,'ux06-search'
    );

    const input=E('input');

    input.placeholder='Αναζήτηση ονόματος ή οργανισμού';

    input.setAttribute(
        'aria-label','Αναζήτηση ιστορικής οντότητας'
    );

    function directory(kind='',q=''){

        return launch(()=>{

            S.scope({

                page:'directory',

                entity:null,

                kind,

                q,

                offset:0,

                facet:''
            });

            return open();
        });
    }

    const searchButton=B(

        'Αναζήτηση',

        ()=>directory('',input.value.trim()),

        'ux06-search-button'
    );

    input.addEventListener('keydown',e=>{

        if(e.key==='Enter'){

            e.preventDefault();

            searchButton.click();
        }
    });

    search.append(input,searchButton);

    const grid=E(
        'div',null,'ux06-directory'
    );

    for(const [kind,label,description] of [

        [
            'person',

            'Φυσικά πρόσωπα',

            'Βιογραφίες, συγγένεια, ιδιότητες και συμμετοχές.'
        ],

        [
            'organization',

            'Οργανισμοί',

            'Τράπεζες, επιχειρήσεις και συλλογικοί φορείς.'
        ],

        [
            'government',

            'Δημόσιοι θεσμοί',

            'Κρατικοί οργανισμοί και δημόσιες σχέσεις.'
        ],

        [
            'unresolved_name',

            'Ταυτότητες προς διερεύνηση',

            'Αναφορές χωρίς πιστοποιημένη ταυτοποίηση.'
        ]

    ]){

        const b=B(

            '',

            ()=>directory(kind),

            'ux06-directory-card'
        );

        b.dataset.kind=kind;

        b.append(

            E('strong',label),

            E('span',description)
        );

        grid.append(b);
    }

    const autoLabel=E(
        'label',null,'ux06-auto-label'
    );

    const auto=E('input');

    auto.type='checkbox';

    auto.className='ux06-auto';

    autoLabel.append(

        auto,

        E('span',
            'Αυτόματο άνοιγμα του Atlas στην εκκίνηση')
    );

    let startAutomatically=false;

    try{

        ux06ResumeButton.disabled=
            !localStorage.getItem(ux06Key);

        auto.checked=
            localStorage.getItem(ux06Auto)==='1';

        startAutomatically=auto.checked;

    }catch(e){

        ux06HomeMessage.textContent=

            'Η μόνιμη κατάσταση του browser '+

            'δεν είναι διαθέσιμη.';
    }

    auto.onchange=()=>{

        try{

            localStorage.setItem(

                ux06Auto,

                auto.checked?'1':'0'
            );

        }catch(e){

            auto.checked=false;

            ux06HomeMessage.textContent=

                'Δεν ήταν δυνατή η αποθήκευση '+

                'της προτίμησης εκκίνησης.';
        }
    };

    home.append(

        eyebrow,title,text,

        search,

        grid,

        actions,

        autoLabel,

        ux06HomeMessage
    );

    host.insertAdjacentElement('afterend',home);

    if(startAutomatically){

        setTimeout(

            ()=>launch(ux06Resume),

            0
        );
    }
}


async function renderCore(){

    if(!dialog?.open)return;

    const s=S.get();

    const token=++ticket;

    ++rawTicket;

    dialog.dataset.ready='false';

    dialog.dataset.mode=s.mode;

    dialog.dataset.entityId=s.entity||'';

    for(const b of nav.children)
        b.setAttribute(
            'aria-pressed',
            String(b.dataset.mode===s.mode)
        );

    back.disabled=!S.depth();

    year.value=s.year;

    facet.value=s.facet;

    query.value=s.q;

    kind.value=s.kind;

    bar.textContent=

        'Ιστορικός κόσμος · '+

        labels[s.mode]+' · '+

        (s.year||'Όλες οι χρονολογίες')+' · '+

        (cats[s.facet]||'Όλες οι θεματικές');

    body.replaceChildren(
        E('p','Ανάκτηση…')
    );

    inspector.replaceChildren();

    rawOut.replaceChildren();

    rawQuery.disabled=true;

    status.textContent='';

    try{

        if(s.world!=='historical'){

            body.replaceChildren(E(
                'p',
                'Δεν έχει συνδεθεί συνθετική βάση.'
            ));

            dialog.dataset.ready='true';

            return;
        }

        if(s.page==='folder'){

            await ux05Folder(s,token);

            return;
        }

        const p=s.page==='directory'?

            {
                mode:'search',
                q:s.q,
                kind:s.kind,
                offset:s.offset
            }:

            {
                mode:s.mode==='canvas'?(s.level>=4?'ux03b_context':'ux03_context'):(s.mode==='desk'?'ux04_context':'ux02_context'),
                members:s.mode==='canvas'&&s.level>=4?ux03bMembers(s):'',
                id:s.entity,
                year:s.year,
                category:s.facet,
                offset:s.offset
            };

        const key=JSON.stringify(p);

        const d=cached?.key===key
            ?cached.data
            :await req(p);

        if(token!==ticket||!dialog.open)
            return;

        cached={key,data:d};

        body.replaceChildren();

        if(s.page==='directory'){

            directory(d);

        }else{

            entity(d,s);

            bar.textContent+=' · '+d.node.label;
        }

        if(s.selected)
            bar.textContent+=
                ' · επιλεγμένος ισχυρισμός '+
                s.selected.slice(0,12);

        if(s.raw)
            bar.textContent+=
                ' · επιλεγμένη σελίδα '+s.raw.page;

        inspect(d);

        const step=s.page==='directory'?60:25;

        const prev=B(
            '←',
            ()=>move({
                offset:Math.max(0,s.offset-step)
            })
        );

        const next=B(
            '→',
            ()=>move({offset:s.offset+step})
        );

        prev.disabled=s.offset===0;

        next.disabled=s.offset+step>=d.total;

        body.append(

            prev,

            E('span',
                ' '+(d.total?s.offset+1:0)+
                '–'+Math.min(s.offset+step,d.total)+
                ' / '+d.total+' '),

            next
        );

        if(
            s.raw&&d.node&&
            s.raw.definition?.id===d.node.id
        ){

            inspector.append(B(

                'Κράτησε τεκμήριο',

                async()=>{

            await ux05PinRaw(s);

            try{

                pinRaw(d.node,s.raw,s.raw.definition);

                status.textContent=
                    'Η αναφορά αποθηκεύτηκε στον μόνιμο φάκελο.';

            }catch(e){

                status.textContent=
                    'Η νέα αναφορά αποθηκεύτηκε. '+
                    'Ο παλιός φάκελος δεν ενημερώθηκε: '+
                    String(e.message||e);
            }
        },

                'ux01-pin'
            ));
        }

        dialog.dataset.ready='true';

        dialog.dataset.total=String(d.total);

    }catch(e){

        if(token===ticket){

            body.replaceChildren(
                E('p',String(e.message||e))
            );

            status.textContent=
                'Αποτυχία ανάκτησης';
        }
    }
 }

 function build(){

    dialog=E('dialog',null,'ux01');

    dialog.setAttribute(
        'aria-label',
        'Atlas · ενιαίος χώρος εργασίας'
    );

    const header=E(
        'div',null,'ux01-header'
    );

    nav=E('div',null,'ux01-modes');

    for(const m of modes){

        const b=B(
            labels[m],
            ()=>{
                S.mode(m);
                return render();
            }
        );

        b.dataset.mode=m;

        nav.append(b);
    }

    back=B(
        'Πίσω',
        ()=>{
            S.back();
            return render();
        },
        'ux01-back'
    );

    header.append(

        E('strong','ATLAS / Ιστορικός άτλαντας'),

        nav,

        back,

        B(
            'Κατάλογος',
            ()=>move({
                page:'directory',
                entity:null,
                offset:0
            })
        ),

        B(
            'Φάκελος',()=>move({

            page:'folder',

            offset:0

        }),'ux05-folder-entry'),

        B(
            'Παλαιά εργαλεία',
            ()=>dialog.close(),
            'ux01-close'
        )
    );

    bar=E('p',null,'ux01-context');

    bar.setAttribute(
        'aria-live','polite'
    );

    const controls=E(
        'div',null,'ux01-controls'
    );

    query=E('input');

    query.placeholder='Όνομα ή alias';

    query.setAttribute(
        'aria-label','Αναζήτηση οντότητας'
    );

    kind=options(
        [
            ['','Όλες οι ταυτότητες'],
            ...Object.entries(kinds)
        ],
        'Τύπος οντότητας'
    );

    year=E('input');

    year.placeholder='Έτος (YYYY)';

    year.setAttribute('aria-label','Έτος');

    year.maxLength=4;

    facet=options(
        [
            ['','Όλες οι θεματικές'],
            ...Object.entries(cats)
        ],
        'Θεματική'
    );

    controls.append(

        query,

        kind,

        B(
            'Αναζήτηση',

            ()=>move({
                page:'directory',
                entity:null,
                q:query.value.trim(),
                kind:kind.value,
                offset:0
            }),

            'ux01-search'
        ),

        year,

        facet,

        B(

            'Εφαρμογή φίλτρων',

            ()=>{

                const y=year.value.trim();

                if(y&&!/^[0-9]{4}$/.test(y))
                    throw Error('Χρειάζεται έτος YYYY');

                return move({
                    year:y,
                    facet:facet.value,
                    offset:0
                });
            },

            'ux01-filter'
        )
    );

    body=E(
        'section',null,'ux01-body'
    );

    inspector=E(
        'section',null,'ux01-inspector'
    );

    rawQuery=E('input');

    rawQuery.maxLength=120;

    rawQuery.placeholder='Φράση στα PDF';

    rawQuery.setAttribute(
        'aria-label','Φράση στα PDF'
    );

    rawOut=E(
        'div',null,'ux01-raw-results'
    );

    const raw=E(
        'section',null,'ux01-raw'
    );

    raw.append(

        E('h3','Πρωτογενείς σελίδες'),

        rawQuery,

        B(
            'Αναζήτηση PDF',
            searchRaw,
            'ux01-raw-search'
        ),

        rawOut
    );

    const layout=E(
        'div',null,'ux01-layout'
    );

    const right=E(
        'div',null,'ux01-right'
    );

    right.append(inspector,raw);

    layout.append(body,right);

    status=E('p',null,'ux01-status');

    status.setAttribute('role','status');

    dialog.append(
        header,bar,controls,status,layout
    );

    
        body.tabIndex=-1;

        inspector.tabIndex=-1;

        header.append(

            B(

                'Στα αποτελέσματα',

                ()=>{

                    body.focus({preventScroll:true});

                    body.scrollIntoView({
                        block:'start'
                    });
                },

                'ux06-jump-body'
            ),

            B(

                'Στο τεκμήριο',

                ()=>{

                    inspector.focus({
                        preventScroll:true
                    });

                    inspector.scrollIntoView({
                        block:'start'
                    });
                },

                'ux06-jump-inspector'
            )
        );

        
        nav.setAttribute(

            'role','group'
        );

        nav.setAttribute(

            'aria-label','Τρόπος ιστορικής εξερεύνησης'
        );

        body.setAttribute(

            'aria-label','Ιστορικά αποτελέσματα'
        );

        inspector.setAttribute(

            'aria-label','Επιθεωρητής τεκμηρίων'
        );

        query.addEventListener('keydown',e=>{

            if(e.key==='Enter'){

                e.preventDefault();

                dialog.querySelector(

                    '.ux01-search'

                ).click();
            }
        });

        year.addEventListener('keydown',e=>{

            if(e.key==='Enter'){

                e.preventDefault();

                dialog.querySelector(

                    '.ux01-filter'

                ).click();
            }
        });

        document.body.append(dialog);
        
        

    dialog.addEventListener('close',()=>{

        ticket++;

        rawTicket++;
    });
 }

 function open(n){

    if(!dialog)build();

    if(n&&S.get().entity!==n.id){

        S.scope({
            entity:n.id,
            page:'entity',
            offset:0,
            facet:''
        });

    }else if(n){

        S.scope({page:'entity'});
    }

    if(!dialog.open)
        dialog.showModal();

    return render();
 }

 function entry(host,n){

    host.append(B(

        'Νέος ενιαίος Atlas',

        ()=>open(n),

        'ux01-entry'
    ));
 }

 function init(){

    const host=document.querySelector(
        'main > header'
    );

    if(host&&!host.querySelector('.ux01-entry'))
        entry(host,null);

    if(host)ux06Home(host);
 }

 return {
    open,entry,init,store,state:S.get,

        folderSnapshot:world=>ux05Journal.snapshot(world),

        folderExport:ux05Export,

        folderTestStore:ux05Store
 };

})();

if(document.readyState==='loading')
    document.addEventListener(
        'DOMContentLoaded',
        AGUX.init,
        {once:true}
    );
else AGUX.init();


const AG40=(()=>{

 const KEY='atlas.research.case.v40';

 const GROUPS=[
    {
        id:'overview',
        title:'Ιστορικός φάκελος',
        hint:'Τα βασικά στοιχεία και η ιστορική διαδρομή.',
        tabs:['overview']
    },
    {
        id:'relations',
        title:'Σχέσεις και δίκτυα',
        hint:'Πρόσωπα, οργανισμοί και χρονικές συνδέσεις.',
        tabs:[
            'network','graph','temporal','network-math'
        ]
    },
    {
        id:'economy',
        title:'Κεφάλαιο και οικονομία',
        hint:'Ιδιοκτησία, χρηματοδότηση και οικονομικά μεγέθη.',
        tabs:[
            'ownership','finance','quantitative',
            'capital','financial-cube'
        ]
    },
    {
        id:'evidence',
        title:'Τεκμηρίωση',
        hint:'Πηγές, ταυτότητες και αξιολόγηση ισχυρισμών.',
        tabs:[
            'documents','identity','claims','audit'
        ]
    },
    {
        id:'laboratory',
        title:'Εργαστήριο',
        hint:'Ομάδες οντοτήτων και συνδυαστική ανάλυση.',
        tabs:['historical-system']
    }
 ];

 const empty=()=>({
    question:'',
    a:'',
    b:'',
    layer:'',
    review:'',
    members:[]
 });

 function normalizeState(raw){

    const result=empty();

    if(!raw||typeof raw!=='object')
        return result;

    for(const k of [
        'question','a','b','layer','review'
    ]){

        if(typeof raw[k]==='string')
            result[k]=raw[k].slice(
                0,k==='question'?2000:80
            );
    }

    const unique=new Set();

    for(const m of (
        Array.isArray(raw.members)
        ?raw.members:[]
    )){

        if(
            !m
            ||typeof m.id!=='string'
            ||typeof m.label!=='string'
            ||!m.id
            ||m.id.includes('|')
            ||unique.has(m.id)
        )continue;

        unique.add(m.id);

        result.members.push({
            id:m.id,
            label:m.label,
            kind:String(m.kind||''),
            namespace:String(m.namespace||'')
        });

        if(result.members.length===50)
            break;
    }

    return result;
 }

 let state=empty();
 let storageError=false;

 try{

    state=normalizeState(
        JSON.parse(
            localStorage.getItem(KEY)||'null'
        )
    );

 }catch(e){

    storageError=true;
 }

 let current=null;
 let scheduled=false;
 let installed=false;
 let selectedGroup='overview';
 let classic=false;
 let launching=false;

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)
        e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn,cls=''){

    const b=E('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function S(options){

    const s=E('select');

    for(const [v,t] of options)
        s.append(new Option(t,v));

    return s;
 }

 function save(){

    try{

        localStorage.setItem(
            KEY,JSON.stringify(state)
        );

        storageError=false;

    }catch(e){

        storageError=true;
    }

    for(const status of document.querySelectorAll(
        '.a40-save-status'
    )){

        status.textContent=storageError
            ?'Η μόνιμη αποθήκευση δεν είναι διαθέσιμη.'
            :'Αποθηκεύεται τοπικά στον browser.';
    }
 }

 function add(n){

    if(!n||!n.id)return;

    if(state.members.some(
        m=>m.id===n.id
    ))return;

    if(state.members.length>=50)
        throw Error('Μέγιστο 50 μέλη ανά φάκελο.');

    state.members.push({
        id:n.id,
        label:n.label,
        kind:n.kind||'',
        namespace:n.namespace||''
    });

    save();

    renderMemberLists();
 }

 function remove(id){

    state.members=state.members.filter(
        m=>m.id!==id
    );

    save();

    renderMemberLists();
 }

 function renderMemberLists(){

    for(const box of document.querySelectorAll(
        '.a40-member-list'
    )){

        box.replaceChildren();

        if(!state.members.length){

            box.append(E(
                'p',
                'Πρόσθεσε πρόσωπα ή οργανισμούς από τα ιστορικά προφίλ τους.',
                'a40-muted'
            ));
        }

        for(const m of state.members){

            const line=E(
                'div',null,'a40-member'
            );

            line.dataset.memberId=m.id;

            const identity=E('div');

            identity.append(
                B(m.label,()=>AG30.open(m.id)),
                E('small',
                    m.kind==='person'
                    ?'Φυσικό πρόσωπο'
                    :m.kind==='organization'
                    ?'Οργανισμός'
                    :m.kind)
            );

            const del=B(
                'Αφαίρεση',
                ()=>remove(m.id),
                'a40-remove'
            );

            line.append(identity,del);

            box.append(line);
        }
    }

    for(const e of document.querySelectorAll(
        '.a40-member-count'
    )){

        e.textContent=String(
            state.members.length
        );
    }

    for(const b of document.querySelectorAll(
        '.a40-pin'
    )){

        const exists=state.members.some(
            m=>m.id===b.dataset.entityId
        );

        b.disabled=exists;

        b.textContent=exists
            ?'Στον ερευνητικό φάκελο'
            :'+ Προσθήκη στην έρευνα';
    }

    for(const b of document.querySelectorAll(
        '.a40-run'
    )){

        b.disabled=(
            launching||!state.members.length
        );
    }
 }

 function dateValid(v){

    if(!v)return true;

    if(!/^\d{4}(?:-\d{2}(?:-\d{2})?)?$/.test(v))
        return false;

    const parts=v.split('-').map(Number);

    const y=parts[0];

    if(y<1||y>9999)return false;

    if(parts.length===1)return true;

    const mo=parts[1];

    if(mo<1||mo>12)return false;

    if(parts.length===2)return true;

    const leap=y%4===0&&(
        y%100!==0||y%400===0
    );

    const days=[
        31,leap?29:28,31,30,31,30,
        31,31,30,31,30,31
    ];

    return parts[2]>=1
        &&parts[2]<=days[mo-1];
 }

 function validate(){

    if(!state.members.length)
        throw Error('Δεν υπάρχουν επιλεγμένες οντότητες.');

    if(!dateValid(state.a)||!dateValid(state.b))
        throw Error('Χρησιμοποίησε YYYY, YYYY-MM ή YYYY-MM-DD.');

    if(state.b&&!state.a)
        throw Error('Η σύγκριση απαιτεί πρώτη περίοδο.');
 }

 async function until(fn){

    for(let i=0;i<200;i++){

        const value=fn();

        if(value)return value;

        await new Promise(
            resolve=>setTimeout(resolve,100)
        );
    }

    throw Error(
        'Δεν ήταν δυνατή η φόρτωση του εργαστηρίου.'
    );
 }

 async function launch(){

    if(launching)return;

    validate();

    const definition=JSON.parse(
        JSON.stringify(state)
    );

    const seed=definition.members[0];

    launching=true;

    renderMemberLists();

    try{

        await AG30.open(seed.id);

        const tab=await until(()=>{

            const trail=document.querySelector(
                '.aw31-profile-trail'
            );

            if(
                !trail
                ||trail.dataset.entityId!==seed.id
            )return null;

            return document.querySelector(
                'button[data-atlas-tab="historical-system"]'
            );
        });

        selectedGroup='laboratory';

        applyGroup();

        tab.click();

        const host=await until(()=>{

            const e=document.querySelector(
                '.as38'
            );

            return e
                &&e.dataset.entityId===seed.id
                ?e:null;
        });

        host.dispatchEvent(
            new CustomEvent(
                'atlas40:apply',
                {detail:definition}
            )
        );

    }finally{

        launching=false;

        renderMemberLists();
    }
 }

 function exportDefinition(){

    const payload={
        schema:'atlas-research-case-v40',
        ...state
    };

    const blob=new Blob(
        [JSON.stringify(payload,null,2)],
        {type:'application/json;charset=utf-8'}
    );

    const url=URL.createObjectURL(blob);

    const a=E('a');

    a.href=url;
    a.download='atlas-research-case.json';

    document.body.append(a);

    a.click();

    a.remove();

    setTimeout(
        ()=>URL.revokeObjectURL(url),1000
    );
 }

 function importDefinition(){

    const input=E('input');

    input.type='file';

    input.accept='.json,application/json';

    input.onchange=async()=>{

        try{

            const f=input.files[0];

            if(!f)return;

            if(f.size>1000000)
                throw Error('Υπερβολικά μεγάλο αρχείο.');

            const d=JSON.parse(await f.text());

            if(d.schema!=='atlas-research-case-v40')
                throw Error('Μη υποστηριζόμενος ορισμός.');

            const next=normalizeState(d);

            if(!confirm(
                'Να αντικατασταθεί ο ενεργός ερευνητικός φάκελος;'
            ))return;

            state=next;

            save();

            syncFields();

            renderMemberLists();

        }catch(e){

            err(e);
        }
    };

    input.click();
 }

 function syncFields(){

    for(const field of document.querySelectorAll(
        '[data-a40-field]'
    )){

        const k=field.dataset.a40Field;

        if(k in state)
            field.value=state[k];
    }
 }

 function field(k,element){

    element.dataset.a40Field=k;

    element.value=state[k];

    element.oninput=()=>{

        state[k]=element.value;

        save();

        for(const other of document.querySelectorAll(
            '[data-a40-field="'+k+'"]'
        )){

            if(other!==element)
                other.value=element.value;
        }
    };

    return element;
 }

 function labeled(title,control){

    const label=E(
        'label',null,'a40-field'
    );

    label.append(
        E('span',title),control
    );

    return label;
 }

 function casePanel(home){

    const panel=E(
        'section',null,
        home?'a40-case a40-home':'a40-case a40-profile-case'
    );

    const heading=E(
        'div',null,'a40-case-heading'
    );

    const title=E('div');

    title.append(
        E('small',
            'ATLAS / ΕΡΕΥΝΗΤΙΚΟΣ ΧΩΡΟΣ'),

        E('h2','Η έρευνά μου')
    );

    const counter=E(
        'div',null,'a40-case-counter'
    );

    counter.append(
        E('strong',
            state.members.length,
            'a40-member-count'),

        E('small','οντότητες')
    );

    heading.append(title,counter);

    const question=E('textarea');

    question.rows=3;
    question.maxLength=2000;

    question.placeholder=
        'Ποιο ιστορικό ερώτημα εξετάζεις;';

    const a=E('input'),b=E('input');

    a.placeholder='π.χ. 1964';

    b.placeholder='π.χ. 1974';

    const layer=S([
        ['','Όλα τα είδη σχέσεων'],
        ['family','Οικογένεια'],
        ['ownership','Ιδιοκτησία'],
        ['roles','Θητείες'],
        ['finance','Οικονομικές σχέσεις'],
        ['institutions','Θεσμικές σχέσεις'],
        ['other','Λοιπές σχέσεις']
    ]);

    const review=S([
        ['','Μη απορριφθέντες ισχυρισμοί'],
        ['accepted','Μόνο αποδεκτοί']
    ]);

    const grid=E(
        'div',null,'a40-form-grid'
    );

    grid.append(
        labeled(
            'Περίοδος Α',
            field('a',a)
        ),

        labeled(
            'Περίοδος Β',
            field('b',b)
        ),

        labeled(
            'Είδος σχέσεων',
            field('layer',layer)
        ),

        labeled(
            'Αξιολόγηση',
            field('review',review)
        )
    );

    const controls=E(
        'div',null,'a40-actions'
    );

    controls.append(
        B(
            'Ανάλυση στο εργαστήριο',
            launch,
            'a40-run a40-primary'
        ),

        B(
            'Εξαγωγή φακέλου',
            exportDefinition
        ),

        B(
            'Εισαγωγή φακέλου',
            importDefinition
        )
    );

    panel.append(
        heading,

        labeled(
            'Ερευνητικό ερώτημα',
            field('question',question)
        ),

        E('p',
            'Πρόσθεσε οντότητες καθώς εξερευνάς την ιστορία. '+
            'Η επιλογή τους αποτελεί ερευνητικό ορισμό, όχι αποδεδειγμένη ιστορική ομάδα.',
            'a40-muted'),

        E('div',null,'a40-member-list'),

        grid,

        controls,

        E('small',
            storageError
                ?'Η μόνιμη αποθήκευση δεν είναι διαθέσιμη.'
                :'Αποθηκεύεται τοπικά στον browser.',
            'a40-save-status')
    );

    if(home){
        AG43.notebook(panel);
        AG44.mount(panel);
    }

    return panel;
 }

 function applyGroup(){

    const root=document.querySelector(
        '#atlas-knowledge'
    );

    if(!root)return;

    const useClassic=(
        classic||window.__atlas40Classic===true
    );

    const group=GROUPS.find(
        g=>g.id===selectedGroup
    )||GROUPS[0];

    for(const b of root.querySelectorAll(
        'button[data-atlas-tab]'
    )){

        b.classList.toggle(
            'a40-hidden-tab',
            !useClassic
            &&!group.tabs.includes(
                b.dataset.atlasTab
            )
        );
    }

    for(const b of root.querySelectorAll(
        '[data-a40-group]'
    )){

        b.setAttribute(
            'aria-pressed',
            String(
                b.dataset.a40Group===group.id
            )
        );
    }

    const toggle=root.querySelector(
        '.a40-classic'
    );

    if(toggle){

        const nextLabel=useClassic
            ?'Ομαδοποιημένη προβολή'
            :'Όλα τα εργαλεία';

        if(toggle.textContent!==nextLabel)
            toggle.textContent=nextLabel;
    }

    const hint=root.querySelector(
        '.a40-group-hint'
    );

    if(hint && hint.textContent!==group.hint)
        hint.textContent=group.hint;
 }

 function switchGroup(g){

    selectedGroup=g.id;

    applyGroup();

    for(const tab of g.tabs){

        const b=document.querySelector(
            '#atlas-knowledge button[data-atlas-tab="'+
            tab+'"]'
        );

        if(b){

            b.click();

            break;
        }
    }
 }

 function profile(root,n){

    current={root,n};

    selectedGroup='overview';

    schedule();
 }

 function installProfile(){

    if(!current)return;

    const {root,n}=current;

    const trail=root.querySelector(
        '.aw31-profile-trail'
    );

    if(
        !trail
        ||trail.dataset.entityId!==n.id
        ||root.querySelector('.a40-profile-navigation')
    )return;

    const tabs=[
        ...root.querySelectorAll(
            'button[data-atlas-tab]'
        )
    ];

    if(!tabs.length)return;

    const panel=E(
        'section',null,'a40-profile-navigation'
    );

    panel.dataset.entityId=n.id;

    const top=E(
        'div',null,'a40-profile-actions'
    );

    const pin=B(
        '+ Προσθήκη στην έρευνα',
        ()=>add(n),
        'a40-pin a40-primary'
    );

    pin.dataset.entityId=n.id;

    const caseDetails=E(
        'details',null,'a40-profile-details'
    );

    const summary=E('summary');

    summary.append(
        document.createTextNode(
            'Ερευνητικός φάκελος · '
        ),

        E('span',
            state.members.length,
            'a40-member-count')
    );

    caseDetails.append(
        summary,
        casePanel(false)
    );

    const toggle=B(
        'Όλα τα εργαλεία',
        ()=>{

            classic=!classic;

            applyGroup();
        },
        'a40-classic'
    );

    top.append(
        pin,
        B('Αρχική',()=>view('atlas-start')),
        toggle
    );

    const nav=E(
        'div',null,'a40-task-nav'
    );

    nav.setAttribute(
        'aria-label','Ερευνητικές περιοχές'
    );

    for(const g of GROUPS){

        const b=B(
            g.title,
            ()=>switchGroup(g)
        );

        b.dataset.a40Group=g.id;

        nav.append(b);
    }

    panel.append(
        top,
        caseDetails,
        nav,

        E('p',
            GROUPS[0].hint,
            'a40-group-hint')
    );

    AG41.mount(panel,n);
    AG42.mount(panel,n);
    AGUX.entry(panel,n);
    AG45F.mount(panel,n);
    AG45.mount(panel,n);
    AG45B.mount(panel,n);
    AG45C.mount(panel,n);
    AG45D.mount(panel,n);
    AG45E.mount(panel,n);

    const container=tabs[0].parentElement;

    container.before(panel);

    applyGroup();

    renderMemberLists();
 }

 function installHome(){

    const home=document.querySelector(
        '#atlas-start'
    );

    if(!home||home.querySelector('.a40-home'))
        return;

    const directory=home.querySelector(
        '.aw31-directory'
    );

    if(!directory)return;

    const panel=casePanel(true);

    directory.after(panel);

    renderMemberLists();
 }

 function refresh(){

    installHome();

    installProfile();

    applyGroup();
 }

 function schedule(){

    if(scheduled)return;

    scheduled=true;

    requestAnimationFrame(()=>{

        scheduled=false;

        refresh();
    });
 }

 function init(){

    if(installed)return;

    installed=true;

    document.body.classList.add(
        'atlas-workspace-40'
    );

    document.addEventListener(
        'click',

        e=>{

            const b=e.target.closest(
                'button[data-atlas-tab]'
            );

            if(!b)return;

            const g=GROUPS.find(
                group=>group.tabs.includes(
                    b.dataset.atlasTab
                )
            );

            if(g){

                selectedGroup=g.id;

                applyGroup();
            }
        },

        true
    );

    const observer=new MutationObserver(
        schedule
    );

    observer.observe(
        document.body,
        {
            childList:true,
            subtree:true
        }
    );

    refresh();
 }

 return {
    init,
    profile,
    refresh
 };

})();

const AG30=(()=>{

    let selected='',offset=0,ticket=0;
    let searchText='',searchKind='';

    const labels={
        person:'Φυσικό πρόσωπο',
        organization:'Οργανισμός',
        government:'Κρατικός φορέας',
        event:'Γεγονός',
        unresolved_name:'Αταυτοποίητη ονομασία'
    };

    const get=p=>api(
        'knowledge?'+new URLSearchParams(p)
    );

    function B(t,f,c){
        const b=E('button',t,c);
        b.type='button';
        b.onclick=()=>Promise.resolve()
            .then(f).catch(err);
        return b;
    }

    function nodeLink(n){
        return B(
            n.label+' →',
            ()=>open(n.id),
            'ak-link'
        );
    }

    function kind(n){
        return labels[n.kind]||n.kind;
    }

    async function documents(name){
        await view('network');
        await network('',name);
    }

    async function open(id){
        selected=id;
        offset=0;
        await view('atlas-knowledge');
    }

    function rawDetails(row){

        const details=E('details');

        details.append(
            E('summary','Πλήρη δεδομένα εισαγωγής'),
            E('pre',JSON.stringify(row.raw,null,2))
        );

        return details;
    }

    function record(r){

        const a=E('article',null,'ak-record');

        a.append(
            E('small',
                r.dataset+' · '+r.collection+
                ' · Μη αξιολογημένος ισχυρισμός'
            ),
            nodeLink(r.subject),
            E('strong',r.predicate,'ak-predicate')
        );

        if(r.object){
            a.append(nodeLink(r.object));
        }

        if(r.polarity===-1){
            a.append(
                E('p','Αρνητικός ισχυρισμός','ak-warning')
            );
        }

        const raw=r.raw||{};

        for(const t of [
            raw.date,
            raw.end,
            raw.note,
            raw.description,
            raw.limit
        ]){
            if(t)a.append(E('p',t));
        }

        
        const financialValue=AG305.amount(raw);

        if(financialValue){

            a.append(
                E('strong',financialValue,'ak-value')
            );
        }
        

        if(raw.amount_usd_equivalent!==undefined){
            a.append(
                E('p',
                    raw.amount_usd_equivalent===null?
                    'Ποσό: άγνωστο':
                    'Καταγεγραμμένο ποσό: '+
                    raw.amount_usd_equivalent+
                    ' USD equivalent'
                )
            );
        }

        a.append(
            E('p','Εντοπισμός: '+r.locator),
            rawDetails(r)
        );

        const tools=E('div',null,'actions');

        if(r.pk!=null){
            tools.append(
                B('Πλήρες τεκμήριο Atlas',()=>detail(r.pk))
            );
        }

        if(r.url)tools.append(urlLink(r.url));

        a.append(tools,AG304.claim(r));

        return a;
    }

    function graphEdges(d){

        return d.rows.flatMap(r=>{

            if(!r.object||
               r.record_kind!=='relation'||
               r.polarity!==1||
               r.raw?.graph_eligible===false){

                return [];
            }

            const predicate=AG29.norm(r.predicate);

            if(/\b(not|possible|proposed|alleged|denied|requested)\b/.test(predicate)
                || /δεν |πιθαν|φερομεν|προτεινομ/.test(predicate)){

                return [];
            }

            const out=r.subject.id===d.node.id;

            return [{
                peer:out?r.object:r.subject,
                dir:r.subject.id===r.object.id?
                    'self':out?'out':'in',
                type:r.predicate,
                event:{
                    ...r.raw,
                    subject:r.subject,
                    object:r.object,
                    predicate:r.predicate,
                    status:'reported',
                    source:r.url,
                    pk:r.pk,
                    note:[
                        'Εισαγόμενος μη αξιολογημένος ισχυρισμός.',
                        r.raw?.note
                    ].filter(Boolean).join(' ')
                }
            }];
        });
    }


    function profile(root,d,addPager){

        root.replaceChildren();

        if(!d.node){

            root.append(
                E('p','Η οντότητα δεν υπάρχει στο στιγμιότυπο γνώσης.')
            );

            return;
        }

        const n=d.node;
        AG31.profileTrail(root,n);
        AG40.profile(root,n);
        AG32.mount(root,n);

        const hero=E('section',null,'ak-hero au-hero');

        hero.append(
            E('small','ATLAS / HISTORICAL KNOWLEDGE'),
            E('h2',n.label),
            E('p',kind(n)+' · '+n.namespace),
            E('strong',
                d.total+' εισαγόμενοι ιστορικοί ισχυρισμοί'
            )
        );

        const tools=E('div',null,'actions');

        tools.append(
            B('Αναζήτηση τεκμηρίων',
                ()=>documents(n.label))
        );

        if(n.namespace==='register'){

            tools.append(
                B('Αρχικό προφίλ και ειδικοί γράφοι',
                    ()=>AG.open({
                        id:n.external_id,
                        kind:n.kind,
                        label:n.label
                    }))
            );
        }

        hero.append(tools);
        root.append(hero);

        const alive=()=>
            active==='atlas-knowledge'&&
            root.isConnected&&hero.isConnected;

        let choose;

        choose=AG307.tabs(root,n,[

            [
                'overview','Επισκόπηση',

                panel=>{

                    panel.append(
                        E('h3','Ερευνητική επισκόπηση'),
                        E('p',
                            'Εξερεύνησε τις σχέσεις, τις '+
                            'οικονομικές εγγραφές και την '+
                            'ιστορική τεκμηρίωση της οντότητας.'
                        )
                    );

                    const cards=E(
                        'div',null,'au-overview'
                    );

                    for(const [id,title,description] of [

                        [
                            'network','Ιστορικό δίκτυο',
                            'Συνδέσεις και σύγκριση ιστορικών ετών'
                        ],

                        [
                            'ownership','Ιδιοκτησίες και μέτοχοι',
                            'Μετοχικές συμμετοχές και εταιρικές αλυσίδες'
                        ],

                        [
                            'finance','Οικονομική και θεσμική γνώση',
                            'Ποσά, ισολογισμοί και καταχωρίσεις'
                        ],

                        [
                            'identity','Ιστορικές ταυτότητες',
                            'Εναλλακτικές ονομασίες και αξιολογήσεις'
                        ],

                        [
                            'documents','Ιστορικά τεκμήρια',
                            'Αναφορές και υποψήφιες σχέσεις'
                        ],

                        [
                            'claims','Ιστορικοί ισχυρισμοί',
                            'Όλες οι εισαγμένες εγγραφές της ταυτότητας'
                        ]

                    ]){

                        const card=B(
                            '',()=>choose(id),
                            'au-overview-card'
                        );

                        card.append(
                            E('strong',title),
                            E('span',description),
                            E('small','Εξερεύνηση →')
                        );

                        cards.append(card);
                    }

                    panel.append(cards);

                    AG307.network(panel,n);
                }
            ],

            [
                'network','Δίκτυο',
                panel=>AG307.network(panel,n)
            ],


            [
                'graph','Γράφος',

                panel=>{

                    AG307.network(panel,n,true);

                    const legacy=E(
                        'details',null,'av82-legacy'
                    );

                    legacy.append(
                        E('summary',
                            'Παλαιότερος εξειδικευμένος γράφος '+
                            'τρέχουσας σελίδας')
                    );

                    let mounted=false;

                    legacy.ontoggle=()=>{

                        if(!legacy.open||mounted)return;

                        mounted=true;

                        const edges=graphEdges(d);

                        if(edges.length){

                            const canvas=E('div');

                            legacy.append(canvas);

                            AG.knowledgeGraph(
                                canvas,n,edges,
                                p=>open(p.id),'knowledge'
                            );

                        }else{

                            legacy.append(
                                E('p','Δεν υπάρχουν επιλέξιμες ακμές.')
                            );
                        }

                        addPager(legacy);
                    };

                    panel.append(legacy);
                }
            ],

            [
                'ownership','Ιδιοκτησία',
                panel=>AG306.mount(
                    panel,{id:n.id},alive
                )
            ],

            [
                'finance','Οικονομικά',
                panel=>AG305.mount(
                    panel,n.label,alive
                )
            ],

            [
                'identity','Ταυτότητες',

                panel=>{

                    AG304.identities(panel,n);

                    if(d.candidates.length){

                        const box=E('section',null,'ak-panel');

                        box.append(
                            E('h3','Καταχωρίσεις ίδιας ονομασίας'),
                            E('p',
                                'Χωριστές ιστορικές καταχωρίσεις. '+
                                'Δεν πραγματοποιείται αυτόματη ταύτιση.'
                            )
                        );

                        for(const candidate of d.candidates){

                            const row=E('div',null,'ak-candidate');

                            row.append(
                                nodeLink(candidate),
                                E('small',
                                    kind(candidate)+' · '+
                                    candidate.namespace
                                )
                            );

                            box.append(row);
                        }

                        panel.append(box);
                    }
                }
            ],

            [
                'documents','Τεκμήρια',

                panel=>{

                    AG303.mount(panel,n.label,alive);
                    AG302.mount(panel,n.label,alive);
                }
            ],

            [
                'quantitative','Ποσοτική ανάλυση',
                panel=>AG33.mount(panel,n)
            ],

            [
                'capital','Κεφάλαιο',
                panel=>AG34.mount(panel,n)
            ],

            [
                'financial-cube','Χρονοσειρές',
                panel=>AG35.mount(panel,n)
            ],

            [
                'temporal','Χρονικά δίκτυα',
                panel=>AG36.mount(panel,n)
            ],

            [
                'network-math','Μαθηματικά δικτύων',
                panel=>AG37.mount(panel,n)
            ],

            [
                'historical-system','Ιστορικά συστήματα',
                panel=>AG38.mount(panel,n)
            ],

            [
                'audit','Ερευνητικά κενά',
                panel=>AG309.mount(panel,n)
            ],

            [
                'claims','Ισχυρισμοί',

                panel=>{

                    panel.append(
                        E('h3','Ιστορικοί ισχυρισμοί και πηγές')
                    );

                    for(const r of d.rows){

                        panel.append(record(r));
                    }

                    addPager(panel);
                }
            ]
        ]);
    }

    function pager(root,total,go){

        const tools=E('div',null,'actions');

        const prev=B('← Προηγούμενα',()=>{
            offset=Math.max(0,offset-60);
            return go();
        });

        const next=B('Επόμενα →',()=>{
            offset+=60;
            return go();
        });

        prev.disabled=offset===0;
        next.disabled=offset+60>=total;

        tools.append(
            prev,
            E('span',
                total?
                (offset+1)+'–'+
                Math.min(offset+60,total)+' / '+total:
                '0'
            ),
            next
        );

        root.append(tools);
    }

    async function page(){

        const t=++ticket;
        const root=$('atlas-knowledge');

        const head=E('div',null,'ag-intro');

        head.append(
            E('small','ATLAS / KNOWLEDGE ENGINE 3.0.1'),
            E('h2','Ιστορική γνώση'),
            E('p',
                'Οντότητες, ισχυρισμοί, πηγές και διακριτές ιστορικές ταυτότητες.'
            )
        );

        const body=E('div');
        const status=E('p','Ανάκτηση ευρετηρίου…');

        root.replaceChildren(head,status,body);

        function alive(){
            return active==='atlas-knowledge'&&t===ticket;
        }

        try{

            const stats=await get({mode:'stats'});

            if(!alive())return;

            status.textContent=
                fmt(stats.entities)+' καταχωρίσεις οντοτήτων · '+
                Object.entries(stats.claims).map(
                    ([k,v])=>k+': '+fmt(v)
                ).join(' · ');

            if(selected){

                head.append(B(
                    '← Ευρετήριο ιστορικής γνώσης',
                    ()=>{
                        selected='';
                        offset=0;
                        return page();
                    }
                ));

                const d=await get({
                    mode:'profile',
                    id:selected,
                    offset
                });

                if(!alive())return;

                profile(
                    body,d,
                    panel=>pager(panel,d.total,page)
                );

                return;
            }

            const controls=E('form',null,'ak-search');

            const q=E('input');

            q.value=searchText;
            q.placeholder='Αναζήτηση ιστορικής οντότητας…';

            const type=E('select');

            type.append(
                new Option('Όλες οι οντότητες',''),
                new Option('Πρόσωπα','person'),
                new Option('Οργανισμοί','organization'),
                
        new Option('Κρατικοί φορείς','government'),
        new Option('Χρηματοπιστωτικοί τίτλοι','security'),
        
                new Option('Αταυτοποίητες ονομασίες','unresolved_name')
            );

            type.value=searchKind;

            controls.append(
                q,type,E('button','Αναζήτηση')
            );

            controls.onsubmit=ev=>{
                ev.preventDefault();
                searchText=q.value.trim();
                searchKind=type.value;
                offset=0;
                page().catch(err);
            };

            body.append(controls);

            AG302.directory(body,alive);

            const d=await get({
                mode:'search',
                q:searchText,
                kind:searchKind,
                offset
            });

            if(!alive())return;

            body.append(
                E('p',fmt(d.total)+' καταχωρίσεις')
            );

            const cards=E('div',null,'ag-cards');

            for(const n of d.rows){

                const card=B(
                    '',()=>open(n.id),'ag-card'
                );

                card.append(
                    E('small',kind(n)),
                    E('strong',n.label),
                    E('span',n.namespace,'ak-namespace'),
                    E('span','Ιστορική γνώση →','ag-card-link')
                );

                cards.append(card);
            }

            body.append(cards);
            pager(body,d.total,page);

        }catch(e){

            if(alive()){

                status.textContent=
                    'Η νέα υπηρεσία γνώσης δεν είναι διαθέσιμη: '+
                    e.message+
                    '. Έλεγξε ότι έγινε επανεκκίνηση του Atlas.';
            }
        }
    }

    async function mount(host,n,isCurrent){

        
        
        
        AG306.mount(
            host,
            {
                node:n.id,
                kind:n.kind,
                label:n.label
            },
            isCurrent
        );

        AG305.mount(host,n.label,isCurrent);
        
        AG303.mount(host,n.label,isCurrent);
        

        AG302.mount(host,n.label,isCurrent);
        

        const box=E('section',null,'ak-profile');

        box.append(
            E('small','HISTORICAL KNOWLEDGE ENGINE'),
            E('h3','Ιστορική γνώση και τεκμήρια')
        );

        const status=E('p','Ανάκτηση…');

        box.append(status);

        host.append(box);

        try{

            const d=await get({
                mode:'profile',
                node:n.id,
                kind:n.kind,
                label:n.label
            });

            if(!isCurrent()||!box.isConnected)return;

            status.textContent=
                d.total+' εισαγόμενοι ισχυρισμοί · '+
                d.candidates.length+
                ' πιθανές καταχωρίσεις ίδιας ονομασίας';

            if(d.node){

                box.append(
                    B(
                        'Άνοιγμα ενιαίου ερευνητικού προφίλ →',
                        ()=>open(d.node.id),
                        'ag-primary'
                    )
                );
            }

            box.append(
                B(
                    'Αναζήτηση πρόσθετων τεκμηρίων',
                    ()=>documents(n.label)
                )
            );

            for(const candidate of d.candidates.slice(0,5)){

                const row=E('div',null,'ak-candidate');

                row.append(
                    nodeLink(candidate),
                    E('small',candidate.namespace)
                );

                box.append(row);
            }

        }catch(e){

            if(isCurrent()){
                status.textContent=
                    'Η υπηρεσία γνώσης απαιτεί επανεκκίνηση ή έλεγχο.';
            }
        }
    }

    
        async function browse(kind='',q=''){

            selected='';
            offset=0;
            searchKind=kind;
            searchText=q;

            await view('atlas-knowledge');
        }

        return {mount,page,open,browse};
        

})();

const AG = (() => {
    const labels = {
        person: 'Φυσικό πρόσωπο',
        organization: 'Οργανισμός',
        government: 'Κρατικός φορέας',
        event: 'Γεγονός',
        archive: 'Αρχείο',
        publication: 'Έκδοση',
        unknown: 'Μη ταξινομημένη ονομασία'
    };

    const kind = n => n.kind || 'unknown';
    const group = n => kind(n) === 'person' ? 'people' :
        ['organization','government'].includes(kind(n)) ? 'orgs' : 'other';
    const key = n => JSON.stringify([kind(n),String(n.id),n.label]);
    const valid = n => n && n.id != null && typeof n.label === 'string';
    const sections = {
        people:'atlas-people',
        orgs:'atlas-orgs',
        other:'atlas-other'
    };
    const titles = {
        people:'Φυσικά πρόσωπα',
        orgs:'Οργανισμοί',
        other:'Άλλες οντότητες'
    };
    const states = {};
    for(const g of Object.keys(sections)){
        states[g] = {
            q:'',offset:0,nodes:new Map(),done:false,total:0
        };
    }

    let generation=0, current=null, trail=[];
    const mount=()=>document.getElementById('ag-workspace');
    const baseView=view;

    function B(text,fn,cls){
        const b=E('button',text,cls);
        b.type='button';
        b.onclick=()=>Promise.resolve().then(fn).catch(err);
        return b;
    }

    function S(tag,attrs={},text){
        const el=document.createElementNS(
            'http://www.w3.org/2000/svg',tag
        );
        for(const [k,v] of Object.entries(attrs)){
            el.setAttribute(k,String(v));
        }
        if(text!=null)el.textContent=text;
        return el;
    }

    const query=args=>api('register?'+new URLSearchParams(args));

    function addNode(map,n,g){
        if(!valid(n)||group(n)!==g)return;
        if(!map.has(key(n)))map.set(key(n),n);
    }

    async function directory(g,load=true){
        const t=++generation;
        const s=states[g],r=mount();
        current=null;
        trail=[];

        const intro=E('div',null,'ag-intro');
        intro.append(
            E('small','ATLAS / ΕΥΡΕΤΗΡΙΟ ΟΝΤΟΤΗΤΩΝ'),
            E('h2',titles[g]),
            E('p','Επίλεξε μια οντότητα για να εξερευνήσεις το προφίλ και το δίκτυό της.')
        );

        const form=E('form',null,'ag-search');
        const input=E('input');
        input.value=s.q;
        input.placeholder=g==='people'?'Όνομα ή επώνυμο…':'Ονομασία οργανισμού…';
        form.append(input,E('button','Αναζήτηση'));
        form.onsubmit=e=>{
            e.preventDefault();
            s.q=input.value.trim();
            s.offset=0;
            s.done=false;
            s.nodes.clear();
            directory(g).catch(err);
        };

        const status=E('p',null,'ag-status');
        const cards=E('div',null,'ag-cards');
        const tools=E('div',null,'actions');

        
        r.replaceChildren(intro,form,status,cards,tools);

        AG29.directory(
            r,cards,g,
            p=>open(p,true),
            ()=>t===generation
        );
        

        function render(){
            cards.replaceChildren();
            tools.replaceChildren();

            const nodes=[...s.nodes.values()].sort(
                (a,b)=>a.label.localeCompare(b.label,'el')
            );

            for(const n of nodes){
                const card=B('',()=>open(n),'ag-card');
                card.append(
                    E('small',labels[kind(n)]||kind(n)),
                    E('strong',n.label),
                    E('span',String(n.id),'ag-id'),
                    E('span','Προφίλ και δίκτυο →','ag-card-link')
                );
                cards.append(card);
            }

            status.textContent=
                nodes.length+' οντότητες στη φορτωμένη προβολή · '+
                Math.min(s.offset,s.total)+' / '+s.total+
                ' εγγραφές μητρώου εξετασμένες.'+
                (s.done?'':' Η προβολή δεν είναι ακόμη πλήρης.');

            if(!nodes.length){
                cards.append(E('p','Δεν βρέθηκαν οντότητες στις φορτωμένες εγγραφές.'));
            }

            if(!s.done){
                tools.append(B(
                    'Φόρτωση περισσότερων',
                    ()=>directory(g),
                    'ag-primary'
                ));
            }

            tools.append(B(
                'Αναζήτηση στο αρχείο σχέσεων',
                ()=>goRegister(s.q)
            ));

            tools.append(B(
                'Αναφορές ονομασιών / Pilot',
                async()=>{
                    await view('network');
                    await network('',s.q);
                }
            ));
        }

        render();

        if(!load||s.done)return;
        status.textContent='Ανάκτηση οντοτήτων…';

        const before=s.nodes.size;

        try{
            for(let i=0;i<8;i++){
                const d=await query({q:s.q,offset:s.offset});
                if(t!==generation)return;

                s.total=Number(d.total)||0;
                const rows=d.events||[];

                for(const n of d.identities||[]){
                    addNode(s.nodes,n,g);
                }
                for(const e of rows){
                    addNode(s.nodes,e.subject,g);
                    addNode(s.nodes,e.object,g);
                }

                s.offset+=40;
                s.done=s.offset>=s.total||!rows.length;

                if(s.done||s.nodes.size-before>=24)break;
            }
        }catch(e){
            if(t===generation){
                render();
                status.append(E('span',' Σφάλμα: '+e.message));
            }
            return;
        }

        if(t===generation)render();
    }

    function evidence(e){
        const card=E('article',null,'ag-evidence');

        const status=e.status==='reported'?'Αναφερόμενη':
            e.status==='documented'?'Τεκμηριωμένη στην πηγή':
            e.status||'';

        card.append(
            E('small',[
                e.date||e.year||'Χωρίς χρονολογία',
                status,e.grade,e.evidence_status
            ].filter(Boolean).join(' · ')),
            E('h3',[
                e.subject?.label||e.subject,
                e.action||e.predicate,
                e.object?.label||e.object
            ].filter(Boolean).join(' → '))
        );

        if(e.value!=null){
            card.append(E('strong',e.value+' '+(e.unit||'')));
        }

        for(const text of [
            e.note,e.description,
            e.limit?'Όριο ερμηνείας: '+e.limit:'',
            [e.locator,e.ref,e.archive_ref,e.sourceKind]
                .filter(Boolean).join(' · ')
        ]){
            if(text)card.append(E('p',text));
        }

        const tools=E('div',null,'actions');
        if(e.pk!=null){
            tools.append(B('Πλήρης εγγραφή',()=>detail(e.pk)));
        }
        if(e.source)tools.append(urlLink(e.source));

        card.append(tools);
        return card;
    }

    function typedEdges(n,events){
        return events.flatMap(e=>{
            if(!valid(e.subject)||!valid(e.object))return [];

            const a=key(e.subject),b=key(e.object),k=key(n);
            if(a!==k&&b!==k)return [];

            return [{
                peer:a===k?e.object:e.subject,
                dir:a===b?'self':a===k?'out':'in',
                type:e.action||e.predicate||'Χωρίς τύπο',
                event:e
            }];
        });
    }

    function year(e){
        const m=String(e.date||e.year||'').match(/^\d{4}/);
        return m?Number(m[0]):null;
    }

    function wrap(text,max=22){
        let lines=[],line='';
        for(let word of String(text).split(/\s+/)){
            while(word.length>max){
                if(line){
                    lines.push(line);
                    line='';
                }
                lines.push(word.slice(0,max));
                word=word.slice(max);
            }

            if(line&&line.length+word.length+1>max){
                lines.push(line);
                line=word;
            }else{
                line+=(line?' ':'')+word;
            }
        }
        if(line)lines.push(line);
        return lines.length>3?
            [...lines.slice(0,2),lines[2].slice(0,max-1)+'…']:
            lines;
    }

    function graph(host,center,edges,openPeer,pilot=false){
        const shell=E('section',null,'ag-graph');
        const head=E('div',null,'ag-graph-head');

        head.append(
            E('small','ATLAS / NETWORK EXPLORER'),
            E('h2','Δίκτυο σχέσεων'),
            E('p',pilot?
                
        (pilot==='knowledge'?
            'Εισαγόμενοι ισχυρισμοί χωρίς νέα ιστορική αξιολόγηση.':
            'Ακριβείς ονομασίες Pilot. Δεν αποτελούν ταυτοποιημένες οντότητες.'):
        
                'Άμεσες σχέσεις της επιλεγμένης οντότητας του μητρώου.')
        );

        const controls=E('div',null,'ag-controls');

        const type=E('select');
        type.append(
            new Option('Όλοι οι τύποι',''),
            ...[...new Set(edges.map(e=>e.type))].sort()
                .map(t=>new Option(t,t))
        );

        const dir=E('select');
        dir.append(
            new Option('Κάθε κατεύθυνση',''),
            new Option('Εξερχόμενες','out'),
            new Option('Εισερχόμενες','in'),
            new Option('Αυτοσχέσεις','self')
        );

        const stat=E('select');
        stat.append(
            new Option('Όλες οι καταστάσεις',''),
            new Option('Τεκμηριωμένη στην πηγή','documented'),
            new Option('Αναφερόμενη','reported')
        );

        const from=E('input'),to=E('input');
        from.type=to.type='number';

        for(const [label,el] of [
            ['Τύπος σχέσης',type],
            ['Κατεύθυνση',dir],
            ['Τεκμηρίωση',stat],
            ['Από έτος',from],
            ['Έως έτος',to]
        ]){
            const l=E('label',label);
            l.append(el);
            controls.append(l);
        }

        if(pilot)stat.parentElement.hidden=true;

        const meta=E('p',null,'ag-status');
        const toolbar=E('div',null,'ag-toolbar');
        const stage=E('div',null,'ag-stage');
        const inspector=E('div',null,'ag-inspector');
        const pager=E('div',null,'actions');
        const body=E('div',null,'ag-graph-body');
        const list=E('div',null,'ag-peer-list');
        const alternative=E('details');

        alternative.append(
            E('summary','Κατάλογος συνδεδεμένων οντοτήτων'),
            list
        );

        body.append(stage,inspector);

        shell.append(
            head,controls,meta,toolbar,
            E('p',
                'Μπλε: πρόσωπα · Πράσινο: οργανισμοί · Μωβ: λοιπά · Διακεκομμένη γραμμή: αναφερόμενη σχέση',
                'ag-legend'
            ),
            body,pager,alternative
        );

        host.append(shell);

        let page=0,selected='',zoom=1,panX=0,panY=0;
        let svg=null,canvas=null;

        function transform(){
            if(canvas){
                canvas.setAttribute(
                    'transform',
                    `translate(${600+panX} ${410+panY}) scale(${zoom}) translate(-600 -410)`
                );
            }
        }

        function zoomBy(f){
            zoom=Math.max(.5,Math.min(3,zoom*f));
            transform();
        }

        function reset(){
            zoom=1;
            panX=panY=0;
            transform();
        }

        toolbar.append(
            B('−',()=>zoomBy(1/1.2)),
            B('+',()=>zoomBy(1.2)),
            B('Επαναφορά',reset),
            E('small','Σύρε το φόντο · Ctrl + ροδέλα · Διπλό κλικ για μετάβαση')
        );

        function inspect(g){
            selected=g.id;
            inspector.replaceChildren(
                E('small','ΕΠΙΛΕΓΜΕΝΗ ΣΥΝΔΕΣΗ'),
                E('h3',g.peer.label),
                E('p',g.edges.length+' εγγραφές · '+(labels[kind(g.peer)]||kind(g.peer)))
            );

            if(g.id!==key(center)){
                inspector.append(B(
                    'Άνοιγμα προφίλ και δικτύου →',
                    ()=>openPeer(g.peer),
                    'ag-primary'
                ));
            }

            for(const e of g.edges){
                const card=evidence(e.event);
                card.prepend(E('small',
                    e.dir==='out'?'Εξερχόμενη σχέση →':
                    e.dir==='in'?'Εισερχόμενη σχέση ←':'Αυτοσχέση'
                ));
                inspector.append(card);
            }

            if(svg){
                for(const el of svg.querySelectorAll('[data-ag-peer]')){
                    el.classList.toggle(
                        'ag-selected',
                        el.getAttribute('data-ag-peer')===selected
                    );
                }
            }
        }

        function draw(){
            const filtered=edges.filter(e=>{
                const y=year(e.event);
                return (!type.value||e.type===type.value)&&
                    (!dir.value||e.dir===dir.value)&&
                    (!stat.value||e.event.status===stat.value)&&
                    (!from.value||(y!=null&&y>=+from.value))&&
                    (!to.value||(y!=null&&y<=+to.value));
            });

            const groups=new Map();

            for(const e of filtered){
                const id=key(e.peer);
                if(!groups.has(id)){
                    groups.set(id,{id,peer:e.peer,edges:[]});
                }
                groups.get(id).edges.push(e);
            }

            const all=[...groups.values()].sort(
                (a,b)=>b.edges.length-a.edges.length||
                    a.peer.label.localeCompare(b.peer.label,'el')
            );

            const size=10;
            page=Math.max(0,Math.min(page,Math.ceil(all.length/size)-1));
            const part=all.slice(page*size,(page+1)*size);

            meta.textContent=
                all.length+' συνδεδεμένες οντότητες · '+
                filtered.length+' / '+edges.length+
                ' εγγραφές της φορτωμένης προβολής';

            stage.replaceChildren();
            pager.replaceChildren();
            list.replaceChildren();

            inspector.replaceChildren(
                E('small','ΤΕΚΜΗΡΙΑ ΣΥΝΔΕΣΗΣ'),
                E('h3','Επίλεξε κόμβο ή γραμμή'),
                E('p','Οι σχέσεις και οι πρωτογενείς παραπομπές εμφανίζονται εδώ.')
            );

            svg=S('svg',{
                viewBox:'0 0 1200 820',
                role:'group',
                'aria-label':'Διαδραστικός γράφος σχέσεων'
            });

            const defs=S('defs');

            for(const [id,fill] of [
                ['ag-arrow','#64748b'],
                ['ag-arrow-report','#a16207']
            ]){
                const marker=S('marker',{
                    id,viewBox:'0 0 10 10',
                    refX:9,refY:5,
                    markerWidth:7,markerHeight:7,
                    orient:'auto-start-reverse'
                });
                marker.append(S('path',{d:'M0 0L10 5L0 10z',fill}));
                defs.append(marker);
            }

            svg.append(defs);
            canvas=S('g');
            svg.append(canvas);
            stage.append(svg);

            const cx=600,cy=410,rx=420,ry=290;

            const positions=part.map((g,i)=>{
                const a=-Math.PI/2+2*Math.PI*i/Math.max(part.length,1);
                return {
                    g,
                    x:cx+rx*Math.cos(a),
                    y:cy+ry*Math.sin(a)
                };
            });

            function interactive(el,g,action){
                el.setAttribute('tabindex','0');
                el.setAttribute('role','button');
                el.setAttribute('aria-label',g.peer.label);
                el.setAttribute('data-ag-peer',g.id);

                el.addEventListener('click',ev=>{
                    ev.stopPropagation();
                    action();
                });

                el.addEventListener('keydown',ev=>{
                    if(ev.key==='Enter'||ev.key===' '){
                        ev.preventDefault();
                        action();
                    }
                });
            }

            for(const {g,x,y} of positions){
                const dx=x-cx,dy=y-cy,dist=Math.hypot(dx,dy);
                const ux=dx/dist,uy=dy/dist;

                const trim=(w,h)=>Math.min(
                    w/Math.max(Math.abs(ux),.0001),
                    h/Math.max(Math.abs(uy),.0001)
                );

                const r1=trim(110,52),r2=trim(103,46);
                const x1=cx+ux*r1,y1=cy+uy*r1;
                const x2=x-ux*r2,y2=y-uy*r2;

                const reported=g.edges.every(e=>e.event.status==='reported');
                const out=g.edges.some(e=>e.dir==='out');
                const inc=g.edges.some(e=>e.dir==='in');

                const edge=S('g',{class:'ag-edge'});
                const attrs={
                    x1,y1,x2,y2,
                    class:reported?'ag-line reported':'ag-line'
                };

                const arrow='url(#ag-arrow'+(reported?'-report':'')+')';

                if(out)attrs['marker-end']=arrow;
                if(inc)attrs['marker-start']=arrow;

                edge.append(
                    S('line',attrs),
                    S('line',{x1,y1,x2,y2,class:'ag-hit'})
                );

                const mx=(x1+x2)/2,my=(y1+y2)/2;

                edge.append(
                    S('circle',{cx:mx,cy:my,r:17,class:'ag-count'}),
                    S('text',{
                        x:mx,y:my+5,
                        'text-anchor':'middle',
                        class:'ag-count-text'
                    },g.edges.length),
                    S('title',{},
                        [...new Set(g.edges.map(e=>e.type))].join(' · ')
                    )
                );

                
        if(part.length<=6){
            const types=[...new Set(
                g.edges.map(e=>e.type)
            )];

            const label=String(types[0]||'');

            const short=label.length>24?
                label.slice(0,23)+'…':label;

            edge.append(S('text',{
                x:mx,y:my+33,
                'text-anchor':'middle',
                class:'ag-edge-caption'
            },short+(types.length>1?' +':'')));
        }

        interactive(edge,g,()=>inspect(g));
        
                canvas.append(edge);
            }

            function node(n,x,y,g){
                const el=S('g',{
                    class:'ag-node '+(g?'ag-kind-'+group(n):'ag-center'),
                    transform:`translate(${x} ${y})`
                });

                const w=g?206:220,h=g?92:104;

                el.append(S('rect',{
                    x:-w/2,y:-h/2,width:w,height:h,
                    rx:kind(n)==='person'?28:9,
                    class:'ag-node-box'
                }));

                const lines=wrap(n.label);

                lines.forEach((s,i)=>{
                    el.append(S('text',{
                        x:0,y:-((lines.length-1)*9)+i*18-4,
                        'text-anchor':'middle',
                        class:'ag-node-label'
                    },s));
                });

                el.append(
                    S('text',{
                        x:0,y:h/2-9,
                        'text-anchor':'middle',
                        class:'ag-node-kind'
                    },g?(labels[kind(n)]||kind(n)):'Κεντρική οντότητα'),
                    S('title',{},n.label)
                );

                if(g){
                    interactive(el,g,()=>inspect(g));
                    el.addEventListener('dblclick',ev=>{
                        ev.stopPropagation();
                        if(g.id!==key(center)){
                            Promise.resolve(openPeer(n)).catch(err);
                        }
                    });
                }

                canvas.append(el);
            }

            node(center,cx,cy,null);

            for(const p of positions){
                node(p.g.peer,p.x,p.y,p.g);
            }

            if(!part.length){
                canvas.append(S('text',{
                    x:600,y:600,
                    'text-anchor':'middle',
                    class:'ag-empty'
                },'Δεν υπάρχουν σχέσεις με αυτά τα φίλτρα.'));
            }

            let drag=null;

            svg.addEventListener('pointerdown',ev=>{
                if(ev.target.closest('[data-ag-peer]'))return;

                drag={
                    x:ev.clientX,y:ev.clientY,
                    a:panX,b:panY
                };

                svg.setPointerCapture(ev.pointerId);
            });

            svg.addEventListener('pointermove',ev=>{
                if(!drag)return;

                const rect=svg.getBoundingClientRect();
                const scale=Math.min(
                    rect.width/1200,rect.height/820
                )||1;

                panX=drag.a+(ev.clientX-drag.x)/scale;
                panY=drag.b+(ev.clientY-drag.y)/scale;

                transform();
            });

            for(const name of [
                'pointerup','pointercancel','lostpointercapture'
            ]){
                svg.addEventListener(name,()=>drag=null);
            }

            svg.addEventListener('wheel',ev=>{
                if(ev.ctrlKey){
                    ev.preventDefault();
                    zoomBy(ev.deltaY>0?1/1.1:1.1);
                }
            },{passive:false});

            transform();

            const prev=B('← Προηγούμενοι',()=>{page--;draw()});
            const next=B('Επόμενοι →',()=>{page++;draw()});

            prev.disabled=page===0;
            next.disabled=(page+1)*size>=all.length;

            pager.append(
                prev,
                E('span',all.length?
                    `${page*size+1}–${Math.min((page+1)*size,all.length)} / ${all.length}`:
                    '0'),
                next
            );

            for(const g of part){
                list.append(B(
                    g.peer.label+' · '+g.edges.length+' εγγραφές',
                    ()=>inspect(g)
                ));
            }

            const keep=part.find(g=>g.id===selected);
            if(keep)inspect(keep);
            else selected='';
        }

        for(const el of [type,dir,stat,from,to]){
            el.addEventListener('change',()=>{
                page=0;
                selected='';
                draw();
            });
        }

        draw();
    }

    async function open(n,push=true,focusGraph=false){
        if(!valid(n))return;

        const g=group(n);

        if(push&&current&&key(current)!==key(n)){
            trail.push(current);
        }

        current=n;
        const t=++generation;

        await baseView(sections[g]);
        if(t!==generation)return;

        document.getElementById(sections[g]).append(mount());

        const r=mount();
        const nav=E('div',null,'actions ag-crumb');
        const intro=E('div',null,'ag-intro');
        const status=E('p','Ανάκτηση σχέσεων…','ag-status');
        const content=E('div');

        nav.append(B('← Κατάλογος',()=>directory(g,false)));
        nav.append(B('Εξερεύνηση ευρύτερου δικτύου',()=>AX.open(n),'ag-primary'));

        if(trail.length){
            nav.append(B(
                '← '+trail[trail.length-1].label,
                ()=>open(trail.pop(),false)
            ));
        }

        
        nav.append(B('Pilot · ίδια ονομασία',async()=>{
            await view('network');
            await network(n.label);
        }));

        nav.append(B('Αναφορές σε πηγές',async()=>{
        
            await view('network');
            await network('',n.label);
        }));

        intro.append(
            E('small',labels[kind(n)]||kind(n)),
            E('h2',n.label),
            E('p','Αναγνωριστικό μητρώου: '+n.id)
        );

        
        
        const supplemental=E('div');
        const identity=E('div');
        

        r.replaceChildren(
            nav,intro,identity,status,content,supplemental
        );

        
        AG29.mount(
            identity,n,
            p=>open(p,true,false),
            ()=>t===generation
        );

        
        AG30.mount(
            identity,n,
            ()=>t===generation
        ).catch(err);

        AG24.profile(
        
        
            supplemental,n,
            ()=>t===generation
        ).catch(err);
        

        let events=[],total=0,offset=0;
        let selectedCategory='all';

        async function more(){
            status.textContent='Ανάκτηση σχέσεων…';
            const limit=offset+400;

            try{
                while(offset<limit){
                    const d=await query({node:n.id,offset});
                    if(t!==generation)return;

                    total=Number(d.total)||0;
                    const rows=d.events||[];

                    events.push(...rows);
                    offset+=40;

                    if(offset>=total||!rows.length)break;
                }
            }catch(e){
                if(t===generation){
                    status.textContent='Σφάλμα ανάκτησης: '+e.message;
                }
                return;
            }

            if(t!==generation)return;

            const es=typedEdges(n,events);

            status.textContent=
                events.length+' / '+total+
                ' εγγραφές μητρώου · '+es.length+
                ' ακριβείς αντιστοιχίσεις ταυτότητας.'+
                (offset<total?' Η προβολή είναι μερική.':'');

            content.replaceChildren();

            if(offset<total){
                content.append(B(
                    'Φόρτωση άλλων έως 400 εγγραφών',
                    more,'ag-primary'
                ));
            }

            
        const overview=AG23.mount(content,n,es,{
            loaded:events.length,
            total,
            selected:selectedCategory,
            onSelect:id=>{selectedCategory=id;},
            openPeer:p=>open(p,true,true),
            draw:(host,subset,category)=>{
                
        if(category==='finance'){
            AG27.render(
                host,n,subset,
                p=>open(p,true,true),evidence
            );
        }else if(category==='ownership'){
            AG26.render(
                host,n,subset,
                p=>open(p,true,true),evidence
            );
        }else if(category==='family'&&n.kind==='person'){
        
                    AG25.render(
                        host,n,subset,
                        p=>open(p,true,true),evidence
                    );
                }else{
                    graph(host,n,subset,p=>open(p,true,true));
                }
            }
        });

        if(focusGraph){
            focusGraph=false;
            requestAnimationFrame(()=>{
                if(t===generation){
                    overview.graphSection.scrollIntoView({
                        block:'start'
                    });
                }
            });
        }
        

            const all=E('details',null,'ag-all');
            all.append(E('summary',
                'Όλες οι φορτωμένες εγγραφές προφίλ · '+events.length
            ));

            let rendered=false;

            all.ontoggle=()=>{
                if(all.open&&!rendered){
                    rendered=true;
                    for(const e of events)all.append(evidence(e));
                }
            };

            content.append(all);
        }

        await more();
    }

    view=async function(v){
        await baseView(v);

        if(Object.values(sections).includes(v)){
            document.getElementById(v).append(mount());

            const g=Object.keys(sections).find(k=>sections[k]===v);
            await directory(g,states[g].nodes.size===0);
        }else{
            generation++;
            current=null;
            trail=[];
        }
    };

    function pilotGraph(host,name,rows){
        const center={id:name,label:name,kind:'unknown'};

        const edges=rows.flatMap(r=>{
            const a=String(r.subject||'').trim();
            const b=String(r.object||'').trim();

            if(!a||!b||(a!==name&&b!==name))return [];

            const p=a===name?b:a;

            return [{
                peer:{id:p,label:p,kind:'unknown'},
                dir:a===b?'self':a===name?'out':'in',
                type:r.predicate||'Χωρίς τύπο',
                event:r
            }];
        });

        
        AG24.pilot(
            host,name,rows,
            (target,subset,category)=>{
                
        if(category==='finance'){
            AG27.render(
                target,center,subset,
                p=>AG24.jump(p.label),
                evidence,true
            );
        }else if(category==='ownership'){
            AG26.render(
                target,center,subset,
                p=>AG24.jump(p.label),
                evidence,true
            );
        }else if(category==='family'){
        
                    AG25.render(
                        target,center,subset,
                        p=>AG24.jump(p.label),
                        evidence,true
                    );
                }else{
                    graph(
                        target,center,subset,
                        p=>AG24.jump(p.label),true
                    );
                }
            }
        );
        
    }

    return {
        start:()=>view('atlas-people'),
        open:n=>open(n,false),
        pilotGraph,
        knowledgeGraph:graph
    };
})();

entityGraph=AG.pilotGraph;
/* Startup controlled by Atlas 3.1. */


/* ATLAS GRAPH 2.2 - NETWORK EXPLORER */

const AX = (() => {
    const nodes=new Map();
    const records=new Map();
    const pages=new Set();
    let offset=0,total=null,complete=false,busy=false;
    let skipped=0,problem='',source='',target='';
    let zoom=1,ui=null;

    const K=n=>JSON.stringify([
        n.kind||'unknown',String(n.id),n.label
    ]);

    const valid=n=>n&&n.id!=null&&typeof n.label==='string';

    const labels={
        person:'Πρόσωπο',
        organization:'Οργανισμός',
        government:'Κρατικός φορέας',
        event:'Γεγονός',
        archive:'Αρχείο',
        publication:'Έκδοση'
    };

    const kind=n=>labels[n.kind]||n.kind||'Άλλη οντότητα';

    const fold=x=>String(x||'').normalize('NFD')
        .replace(/[\u0300-\u036f]/g,'').toLowerCase();

    function B(t,f,c){
        const b=E('button',t,c);
        b.type='button';
        b.onclick=()=>Promise.resolve().then(f).catch(err);
        return b;
    }

    function S(t,a={},text){
        const e=document.createElementNS(
            'http://www.w3.org/2000/svg',t
        );
        for(const [k,v] of Object.entries(a)){
            e.setAttribute(k,String(v));
        }
        if(text!=null)e.textContent=text;
        return e;
    }

    function add(n){
        if(valid(n))nodes.set(K(n),n);
    }

    function ingest(rows){
        for(const r of rows){
            if(!valid(r.subject)||!valid(r.object)){
                skipped++;
                continue;
            }

            add(r.subject);
            add(r.object);

            const id=JSON.stringify([
                r.pk,K(r.subject),K(r.object),
                r.action,r.predicate,r.date,r.end,
                r.status,r.source,r.ref,r.locator,
                r.note
            ]);

            records.set(id,r);
        }
    }

    function coverage(){
        return complete?
            'Ολοκληρώθηκε η διαθέσιμη σελιδοποίηση του μητρώου.':
            'Μερικό ευρετήριο: δεν έχουν εξεταστεί όλες οι εγγραφές.';
    }

    function progress(){
        if(!ui)return;

        ui.status.textContent=
            nodes.size+' οντότητες · '+
            records.size+' μοναδικές εγγραφές σχέσεων · '+
            offset+' / '+(total??'…')+
            ' θέσεις μητρώου · '+skipped+
            ' εγγραφές χωρίς έγκυρα άκρα. '+
            coverage()+(problem?' '+problem:'');

        ui.load.disabled=busy||complete;
        ui.load.textContent=busy?'Ανάκτηση…':
            complete?'Το ευρετήριο φορτώθηκε':
            'Φόρτωση επόμενων έως 2.000 εγγραφών';
    }

    async function load(){
        if(busy||complete)return;

        busy=true;
        problem='';
        progress();

        try{
            for(let i=0;i<50;i++){
                const d=await api(
                    'register?'+new URLSearchParams({offset})
                );

                if(!Array.isArray(d.events)){
                    throw Error('Μη αναμενόμενη απόκριση μητρώου.');
                }

                const count=Number(d.total);

                if(!Number.isInteger(count)||count<0){
                    throw Error('Μη έγκυρο πλήθος μητρώου.');
                }

                if(total!==null&&total!==count){
                    throw Error(
                        'Το μητρώο άλλαξε κατά την ανάκτηση. '+
                        'Χρειάζεται επαναφόρτωση ευρετηρίου.'
                    );
                }

                total=count;

                const rows=d.events;

                if(!rows.length){
                    if(offset>=total)complete=true;
                    else throw Error('Πρόωρο τέλος σελιδοποίησης.');
                    break;
                }

                const signature=JSON.stringify(rows);

                if(pages.has(signature)){
                    throw Error('Επαναλαμβανόμενη σελίδα API.');
                }

                pages.add(signature);

                for(const n of d.identities||[])add(n);
                ingest(rows);

                offset+=rows.length;

                if(offset>=total){
                    complete=true;
                    break;
                }

                if(rows.length!==40){
                    throw Error('Μη αναμενόμενο μέγεθος σελίδας.');
                }

                progress();
            }
        }catch(e){
            problem=e.message;
        }finally{
            busy=false;
            progress();

            if(ui){
                ui.a.refresh();
                ui.b.refresh();
            }
        }
    }

    function year(r){
        const m=String(r.date||r.year||'').match(/^\d{4}/);
        return m?Number(m[0]):null;
    }

    function dataset(){
        const adj=new Map();
        const edges=new Map();

        function link(a,b){
            if(!adj.has(a))adj.set(a,new Set());
            adj.get(a).add(b);
        }

        for(const r of records.values()){
            const y=year(r);

            if(ui.statusFilter.value&&
                r.status!==ui.statusFilter.value)continue;

            if(ui.from.value&&
                (y===null||y<+ui.from.value))continue;

            if(ui.to.value&&
                (y===null||y>+ui.to.value))continue;

            if(ui.type.value&&
                !fold(r.action||r.predicate).includes(
                    fold(ui.type.value)
                ))continue;

            const a=K(r.subject),b=K(r.object);

            link(a,b);
            link(b,a);

            const id=pair(a,b);

            if(!edges.has(id)){
                edges.set(id,{a,b,rows:[]});
            }

            edges.get(id).rows.push(r);
        }

        return {adj,edges};
    }

    function pair(a,b){
        return JSON.stringify([a,b].sort());
    }

    function bfs(adj,start,maxDepth=Infinity,cap=Infinity){
        const queue=[start];
        const distance=new Map([[start,0]]);
        const parent=new Map();

        let truncated=false;

        for(let i=0;i<queue.length;i++){
            const a=queue[i];
            const depth=distance.get(a);

            if(depth>=maxDepth)continue;

            for(const b of adj.get(a)||[]){
                if(distance.has(b))continue;

                if(queue.length>=cap){
                    truncated=true;
                    continue;
                }

                distance.set(b,depth+1);
                parent.set(b,a);
                queue.push(b);
            }
        }

        return {queue,distance,parent,truncated};
    }

    function shortest(adj,a,b){
        const search=bfs(adj,a);

        if(!search.distance.has(b))return null;

        const path=[b];

        while(path[0]!==a){
            path.unshift(search.parent.get(path[0]));
        }

        return path;
    }

    function picker(title,get,set){
        const box=E('div',null,'ax-picker');
        const input=E('input');
        const select=E('select');

        input.placeholder='Αναζήτηση ονομασίας…';
        input.setAttribute('aria-label',title);

        function refresh(){
            const q=fold(input.value);
            const current=get();

            const matching=[...nodes.entries()]
                .filter(([id,n])=>
                    fold(n.label+' '+n.id).includes(q)
                )
                .sort((a,b)=>
                    a[1].label.localeCompare(b[1].label,'el')
                );

            const rows=matching.slice(0,100);

            if(current&&nodes.has(current)&&
                !rows.some(([id])=>id===current)){
                rows.unshift([current,nodes.get(current)]);
            }

            select.replaceChildren(
                new Option('Επίλεξε οντότητα',''),
                ...rows.map(([id,n])=>
                    new Option(
                        n.label+' · '+kind(n)+' · '+n.id,id
                    )
                )
            );

            select.value=current;

            count.textContent=
                matching.length+' αποτελέσματα'+
                (matching.length>100?' · εμφανίζονται έως 100':'');
        }

        const count=E('small');
        input.oninput=refresh;
        select.onchange=()=>set(select.value);

        box.append(
            E('strong',title),input,select,count
        );

        return {box,refresh};
    }

    function evidence(r){
        const a=E('article',null,'ag-evidence');

        a.append(
            E('small',[
                r.date||'Χωρίς ημερομηνία',
                r.status==='documented'?
                    'Τεκμηριωμένη στην πηγή':
                    r.status==='reported'?
                    'Αναφερόμενη':r.status
            ].filter(Boolean).join(' · ')),
            E('h3',[
                r.subject.label,
                r.action||r.predicate,
                r.object.label
            ].join(' → '))
        );

        for(const t of [
            r.note,r.description,r.limit,
            [r.sourceKind,r.locator,r.ref]
                .filter(Boolean).join(' · ')
        ]){
            if(t)a.append(E('p',t));
        }

        if(r.pk!=null){
            a.append(B('Πλήρης εγγραφή',()=>detail(r.pk)));
        }

        if(r.source)a.append(urlLink(r.source));

        return a;
    }

    function inspectEdge(g){
        ui.info.replaceChildren(
            E('small','ΤΕΚΜΗΡΙΑ ΣΧΕΣΗΣ'),
            E('h3',
                nodes.get(g.a).label+' / '+
                nodes.get(g.b).label
            ),
            E('p',g.rows.length+' εγγραφές')
        );

        for(const r of g.rows){
            ui.info.append(evidence(r));
        }
    }

    function inspectNode(id,data){
        const n=nodes.get(id);

        ui.info.replaceChildren(
            E('small',kind(n)),
            E('h2',n.label),
            E('p',String(n.id)),
            E('p',(data.adj.get(id)?.size||0)+
                ' γειτονικές οντότητες στο ευρετήριο'),
            B('Άνοιγμα ατομικού προφίλ',()=>AG.open(n)),
            B('Νέο κέντρο δικτύου',()=>{
                source=id;
                ui.a.refresh();
                explore(false);
            },'ag-primary'),
            B('Ορισμός ως προορισμού',()=>{
                target=id;
                ui.b.refresh();
            })
        );

        const neighbours=[...(data.adj.get(id)||[])]
            .filter(x=>x!==id)
            .sort((a,b)=>nodes.get(a).label.localeCompare(
                nodes.get(b).label,'el'
            ));

        const list=E('div',null,'ax-neighbours');

        for(const peer of neighbours){
            const g=data.edges.get(pair(id,peer));

            list.append(B(
                nodes.get(peer).label+' · '+g.rows.length,
                ()=>inspectEdge(g)
            ));
        }

        ui.info.append(list);
    }

    function interactive(e,name,fn){
        e.setAttribute('role','button');
        e.setAttribute('tabindex','0');
        e.setAttribute('aria-label',name);

        e.addEventListener('click',fn);
        e.addEventListener('keydown',ev=>{
            if(ev.key==='Enter'||ev.key===' '){
                ev.preventDefault();
                fn();
            }
        });
    }

    function render(ids,levels,data,isPath){
        ui.stage.replaceChildren();
        ui.info.replaceChildren(
            E('h3','Εξερεύνηση τεκμηρίων'),
            E('p','Επίλεξε έναν κόμβο ή μια σύνδεση.')
        );

        const buckets=new Map();

        for(const id of ids){
            const level=levels.get(id)||0;

            if(!buckets.has(level))buckets.set(level,[]);
            buckets.get(level).push(id);
        }

        const depth=Math.max(0,...buckets.keys());
        const height=Math.max(
            440,...[...buckets.values()].map(a=>a.length*100+100)
        );

        const width=Math.max(820,(depth+1)*320+80);
        const pos=new Map();

        for(const [level,items] of buckets){
            items.forEach((id,i)=>{
                pos.set(id,{
                    x:width/(depth+1)*(level+.5),
                    y:(height-(items.length-1)*100)/2+i*100
                });
            });
        }

        const svg=S('svg',{
            viewBox:`0 0 ${width} ${height}`,
            role:'group',
            'aria-label':'Ιστορικό δίκτυο'
        });

        function applyZoom(){
            svg.style.width=(width*zoom)+'px';
            svg.style.height=(height*zoom)+'px';
        }

        const defs=S('defs');

        const marker=S('marker',{
            id:'ax-arrow',
            viewBox:'0 0 10 10',
            refX:9,refY:5,
            markerWidth:6,markerHeight:6,
            orient:'auto-start-reverse'
        });

        marker.append(S('path',{
            d:'M0 0L10 5L0 10Z',fill:'#64748b'
        }));

        defs.append(marker);
        svg.append(defs);

        for(let i=0;i<=depth;i++){
            svg.append(S('text',{
                x:width/(depth+1)*(i+.5),
                y:30,'text-anchor':'middle',
                class:'ax-column-label'
            },i===0?'ΑΦΕΤΗΡΙΑ':
                isPath&&i===depth?'ΠΡΟΟΡΙΣΜΟΣ':
                'ΒΑΘΜΟΣ '+i));
        }

        const allowed=new Set(ids);

        const pathPairs=new Set(
            ids.slice(1).map((id,i)=>pair(ids[i],id))
        );

        for(const [id,g] of data.edges){
            if(!allowed.has(g.a)||!allowed.has(g.b))continue;
            if(g.a===g.b)continue;
            if(isPath&&!pathPairs.has(id))continue;

            const a=pos.get(g.a),b=pos.get(g.b);

            const dx=b.x-a.x,dy=b.y-a.y;
            const distance=Math.hypot(dx,dy)||1;
            const ux=dx/distance,uy=dy/distance;

            const trim=Math.min(
                110/Math.max(Math.abs(ux),.0001),
                32/Math.max(Math.abs(uy),.0001)
            );

            const x1=a.x+ux*trim,y1=a.y+uy*trim;
            const x2=b.x-ux*trim,y2=b.y-uy*trim;

            const attrs={x1,y1,x2,y2,
                class:g.rows.every(r=>r.status==='reported')?
                    'ax-edge reported':'ax-edge'
            };

            if(g.rows.some(r=>K(r.subject)===g.a)){
                attrs['marker-end']='url(#ax-arrow)';
            }

            if(g.rows.some(r=>K(r.subject)===g.b)){
                attrs['marker-start']='url(#ax-arrow)';
            }

            const edge=S('g',{class:'ax-interactive'});

            edge.append(
                S('line',attrs),
                S('line',{x1,y1,x2,y2,class:'ax-hit'}),
                S('title',{},
                    [...new Set(g.rows.map(
                        r=>r.action||r.predicate
                    ))].join(' · ')
                )
            );

            const mx=(x1+x2)/2,my=(y1+y2)/2;

            edge.append(
                S('circle',{
                    cx:mx,cy:my,r:12,class:'ax-count'
                }),
                S('text',{
                    x:mx,y:my+4,
                    'text-anchor':'middle',
                    class:'ax-count-text'
                },g.rows.length)
            );

            interactive(edge,'Τεκμήρια σύνδεσης',()=>{
                inspectEdge(g);
            });

            svg.append(edge);
        }

        for(const id of ids){
            const n=nodes.get(id),p=pos.get(id);

            const cls=id===source?'center':
                n.kind==='person'?'person':
                ['organization','government'].includes(n.kind)?
                    'organization':'other';

            const g=S('g',{
                transform:`translate(${p.x} ${p.y})`,
                class:'ax-node '+cls
            });

            g.append(S('rect',{
                x:-110,y:-32,width:220,height:64,
                rx:n.kind==='person'?22:8
            }));

            let lines=[],line='';

            for(const word of n.label.split(/\s+/)){
                if(line&&line.length+word.length>25){
                    lines.push(line);
                    line=word;
                }else line+=(line?' ':'')+word;
            }

            if(line)lines.push(line);

            const clipped=lines.length>2||
                lines.slice(0,2).some(x=>x.length>29);

            lines=lines.slice(0,2).map(x=>
                x.length>29?x.slice(0,28)+'…':x
            );

            if(clipped&&lines.length===2&&!lines[1].endsWith('…')){
                lines[1]=lines[1].slice(0,27)+'…';
            }

            lines.forEach((text,i)=>{
                g.append(S('text',{
                    x:0,y:-9+i*16,
                    'text-anchor':'middle',
                    class:'ax-node-label'
                },text));
            });

            g.append(
                S('text',{
                    x:0,y:23,'text-anchor':'middle',
                    class:'ax-node-kind'
                },kind(n)),
                S('title',{},n.label)
            );

            interactive(g,n.label,()=>inspectNode(id,data));

            g.addEventListener('dblclick',()=>{
                source=id;
                ui.a.refresh();
                explore(false);
            });

            svg.append(g);
        }

        ui.stage.append(svg);

        ui.scale=applyZoom;
        applyZoom();
    }

    function explore(pathMode){
        if(!source||!nodes.has(source)){
            ui.result.textContent='Επίλεξε αφετηρία.';
            return;
        }

        if(ui.from.value&&ui.to.value&&
            +ui.from.value>+ui.to.value){
            ui.result.textContent='Μη έγκυρη χρονική περίοδος.';
            return;
        }

        const data=dataset();

        ui.stage.replaceChildren();
        ui.info.replaceChildren();

        if(pathMode){
            if(!target||!nodes.has(target)){
                ui.result.textContent='Επίλεξε προορισμό.';
                return;
            }

            const path=shortest(data.adj,source,target);

            if(!path){
                ui.result.textContent=
                    'Δεν βρέθηκε διαδρομή στις φορτωμένες '+
                    'σχέσεις με τα συγκεκριμένα φίλτρα. '+
                    coverage();

                return;
            }

            ui.result.textContent=
                'Συντομότερη διαδρομή στο φορτωμένο ευρετήριο: '+
                (path.length-1)+' συνδέσεις. '+
                'Τα βέλη δείχνουν την κατεύθυνση των εγγραφών. '+
                'Η διαδρομή δεν αποδεικνύει αιτιότητα ή έλεγχο.';

            render(
                path,
                new Map(path.map((id,i)=>[id,i])),
                data,true
            );
        }else{
            const depth=Number(ui.depth.value);
            const result=bfs(data.adj,source,depth,30);

            ui.result.textContent=
                result.queue.length+' εμφανιζόμενες οντότητες · '+
                depth+' βαθμοί εξερεύνησης. '+
                (result.truncated?
                    'Όριο 30 κόμβων: επίλεξε νέο κέντρο για συνέχεια. ':
                    '')+coverage();

            render(
                result.queue,result.distance,data,false
            );
        }
    }

    async function mount(){
        const root=$('atlas-paths');

        const intro=E('div',null,'ag-intro');

        intro.append(
            E('small','ATLAS / NETWORK EXPLORER 2.2'),
            E('h2','Εργαστήριο ιστορικών δικτύων'),
            E('p',
                'Εξερεύνησε σχέσεις πολλαπλών βαθμών ή '+
                'αναζήτησε διαδρομές μεταξύ δύο οντοτήτων.'
            )
        );

        const status=E('p',null,'ax-status');
        const loadButton=B('Φόρτωση μητρώου',load,'ag-primary');

        const a=picker('Αφετηρία',()=>source,v=>source=v);
        const b=picker('Προορισμός',()=>target,v=>target=v);

        const pickers=E('div',null,'ax-pickers');
        pickers.append(a.box,b.box);

        const depth=E('select');

        for(const n of [1,2,3]){
            depth.append(new Option(n+' βαθμοί',n));
        }

        depth.value='2';

        const statusFilter=E('select');

        statusFilter.append(
            new Option('Όλες οι καταστάσεις',''),
            new Option('Τεκμηριωμένες στην πηγή','documented'),
            new Option('Αναφερόμενες','reported')
        );

        statusFilter.value='documented';

        const from=E('input'),to=E('input'),type=E('input');
        from.type=to.type='number';

        type.placeholder='Δάνειο, διοίκηση, μετοχές…';

        const filters=E('div',null,'ax-filters');

        for(const [label,el] of [
            ['Βάθος',depth],
            ['Τεκμηρίωση',statusFilter],
            ['Από έτος',from],
            ['Έως έτος',to],
            ['Τύπος σχέσης',type]
        ]){
            const l=E('label',label);
            l.append(el);
            filters.append(l);
        }

        const result=E('p',null,'ax-result');
        const stage=E('div',null,'ax-stage');
        const info=E('div',null,'ax-inspector');

        ui={
            status,load:loadButton,a,b,depth,statusFilter,
            from,to,type,result,stage,info,scale:null
        };

        const actions=E('div',null,'actions');

        actions.append(
            B('Εξερεύνηση δικτύου',()=>explore(false),'ag-primary'),
            B('Εύρεση διαδρομής A → B',()=>explore(true),'ag-primary'),
            B('−',()=>{
                zoom=Math.max(.4,zoom/1.2);
                ui.scale?.();
            }),
            B('+',()=>{
                zoom=Math.min(2.5,zoom*1.2);
                ui.scale?.();
            }),
            B('100%',()=>{
                zoom=1;
                ui.scale?.();
            })
        );

        const body=E('div',null,'ax-body');
        body.append(stage,info);

        root.replaceChildren(
            intro,status,loadButton,
            B('Επαναφόρτωση ευρετηρίου',async()=>{
                if(busy)return;
                records.clear();
                pages.clear();
                nodes.clear();
                offset=skipped=0;
                total=null;
                complete=false;
                source=target='';
                stage.replaceChildren();
                info.replaceChildren();
                result.textContent='';
                await load();
            }),
            pickers,filters,actions,result,
            E('p',
                'Μπλε: πρόσωπα · Πράσινο: οργανισμοί · '+
                'Μωβ: λοιπά · Διακεκομμένες: αναφερόμενες σχέσεις. '+
                'Οι αριθμοί στις ακμές μετρούν εγγραφές.',
                'ag-legend'
            ),
            body,
            E('p',
                'Οι ταυτότητες ακολουθούν το υπάρχον μητρώο. '+
                'Δεν συγχωνεύονται διαφορετικά ονόματα ή τύποι. '+
                'Το εργαστήριο δεν περιλαμβάνει ακόμη τις '+
                'αταυτοποίητες ονομασίες του Pilot. '+
                'Η χρονική επιλογή αφορά το έτος έναρξης.'
            )
        );

        a.refresh();
        b.refresh();
        progress();

        if(!offset&&!busy&&!complete)await load();
        if(source)explore(false);
    }

    async function open(n){
        add(n);
        source=K(n);
        await view('atlas-paths');
    }

    function qa(){
        const adj=new Map([
            ['A',new Set(['B'])],
            ['B',new Set(['A','C'])],
            ['C',new Set(['B','D'])],
            ['D',new Set(['C'])],
            ['Z',new Set()]
        ]);

        if(shortest(adj,'A','D').join(',')!=='A,B,C,D')
            throw Error('Path QA failed');

        if(shortest(adj,'A','Z')!==null)
            throw Error('Disconnected QA failed');

        if(shortest(adj,'A','A').length!==1)
            throw Error('Self QA failed');

        if(bfs(adj,'A',2).queue.length!==3)
            throw Error('Depth QA failed');

        if(bfs(adj,'A',3,2).queue.length!==2)
            throw Error('Cap QA failed');

        if(pair('A','B')!==pair('B','A'))
            throw Error('Pair QA failed');

        return true;
    }

    return {open,mount,qa};
})();

const atlasView21=view;

view=async function(v){
    await atlasView21(v);

    if(v==='atlas-paths'){
        await AX.mount();
    }
};

AX.qa();


const atlasView29=view;

view=async function(v){

    await atlasView29(v);

    if(v==='atlas-knowledge'){
        await AG30.page();
    }
};


/* ATLAS ENTITY-FIRST DIRECTORY 3.0.8 */



/* ATLAS HISTORICAL CLASSIFICATION 3.0.8.1 */

const AG3081=(()=>{

    const labels={
        '':'Όλες οι αταυτοποίητες ονομασίες',
        person:'Πιθανά φυσικά πρόσωπα',
        organization:'Πιθανοί οργανισμοί',
        government:'Πιθανοί κρατικοί φορείς',
        metric_or_group:'Οικονομικές κατηγορίες / σύνολα',
        ambiguous:'Αντικρουόμενες ενδείξεις',
        unclassified:'Ανεπαρκής τεκμηρίωση'
    };

    const reasons={
        same_name_typed_record:
            'Ομώνυμη ταξινομημένη καταχώριση',
        explicit_person_field:
            'Ρητό πεδίο φυσικού προσώπου',
        explicit_government_field:
            'Ρητό πεδίο κυβερνητικού φορέα',
        source_scoped_person:
            'Πρόσωπο στο συγκεκριμένο τεκμήριο',
        reported_institutional_equity_endpoint:
            'Καταγεγραμμένη εταιρική συμμετοχή',
        explicit_sector_aggregate:
            'Ρητό κλαδικό οικονομικό σύνολο',
        aggregate_label_hint:
            'Ένδειξη συγκεντρωτικής κατηγορίας στην ονομασία'
    };

    function B(title,fn){

        const b=E('button',title);

        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    function mount(host,form){

        if(host.querySelector('.atx'))return;

        const box=E('details',null,'atx');

        box.append(
            E('summary',
                'Αταυτοποίητες οντότητες — ιστορική ταξινόμηση')
        );

        const body=E('div');
        box.append(body);
        host.append(box);

        let initialized=false;

        box.ontoggle=()=>{

            if(!box.open||initialized)return;

            initialized=true;

            const select=E('select');
            const input=E('input');
            const status=E('p');
            const list=E('div',null,'atx-list');

            for(const [key,title] of Object.entries(labels)){

                select.append(new Option(title,key));
            }

            const current=form.querySelector('select')?.value;

            if(['person','organization','government']
                .includes(current)){

                select.value=current;
            }

            input.placeholder='Αναζήτηση ονομασίας…';

            const controls=E('div',null,'atx-controls');

            controls.append(
                select,input,
                B('Αναζήτηση',()=>{
                    offset=0;
                    return load();
                })
            );

            body.append(
                E('p',
                    'Προτεινόμενοι τύποι βάσει τεκμηρίων. '+
                    'Δεν αποτελούν επιβεβαιωμένες ταξινομήσεις.'),
                controls,status,list
            );

            let offset=0,ticket=0;

            async function load(){

                const t=++ticket;

                status.textContent='Ανάκτηση ταξινόμησης…';

                try{

                    const d=await api(
                        'knowledge?'+new URLSearchParams({
                            mode:'taxonomy',
                            category:select.value,
                            q:input.value,
                            offset
                        })
                    );

                    if(t!==ticket||!box.isConnected)return;

                    status.textContent=
                        d.total+' αποτελέσματα από '+
                        d.unresolved_total+
                        ' αταυτοποίητες καταχωρίσεις';

                    for(const option of select.options){

                        const key=option.value;

                        option.textContent=
                            labels[key]+' · '+
                            (key?(d.counts[key]||0):
                                d.unresolved_total);
                    }

                    list.replaceChildren();

                    for(const r of d.rows){

                        const n=r.node;

                        const card=E('article',null,'atx-row');

                        const title=B(
                            n.label,()=>AG30.open(n.id)
                        );

                        title.classList.add('atx-label');

                        card.append(
                            title,
                            E('small',
                                labels[r.category]+' · '+
                                r.signal_count+' ενδείξεις')
                        );

                        const evidence=E('details');

                        evidence.append(
                            E('summary','Ενδείξεις και τεκμήρια')
                        );

                        for(const s of r.signals){

                            const item=E('div',null,'atx-signal');

                            item.append(
                                E('p',reasons[s.reason]||s.reason),
                                E('small',labels[s.kind]||s.kind)
                            );

                            if(s.pk!=null){

                                item.append(
                                    B('Άνοιγμα τεκμηρίου',
                                        ()=>detail(s.pk))
                                );
                            }

                            if(s.target){

                                item.append(
                                    B('Άλλη καταχώριση →',
                                        ()=>AG30.open(s.target))
                                );
                            }

                            evidence.append(item);
                        }

                        if(!r.signals.length){

                            evidence.append(
                                E('p',
                                    'Δεν υπάρχουν επαρκείς '+
                                    'ενδείξεις για πρόταση τύπου.')
                            );
                        }

                        card.append(evidence);
                        list.append(card);
                    }

                    const tools=E('div',null,'actions');

                    const prev=B('← Προηγούμενες',()=>{

                        offset=Math.max(0,offset-30);
                        return load();
                    });

                    const next=B('Επόμενες →',()=>{

                        offset+=30;
                        return load();
                    });

                    prev.disabled=offset===0;
                    next.disabled=offset+30>=d.total;

                    tools.append(
                        prev,
                        E('span',d.total?
                            (offset+1)+'–'+
                            Math.min(offset+30,d.total)+
                            ' / '+d.total:'0'),
                        next
                    );

                    list.append(tools);

                }catch(e){

                    if(t===ticket){

                        status.textContent=
                            'Αδυναμία ταξινόμησης: '+e.message;
                    }
                }
            }

            select.onchange=()=>{

                offset=0;
                load().catch(err);
            };

            input.onkeydown=e=>{

                if(e.key==='Enter'){

                    e.preventDefault();
                    offset=0;
                    load().catch(err);
                }
            };

            load().catch(err);
        };
    }

    return {mount};

})();

const AG308=(()=>{

    let summary=null;
    let pending=null;

    const categories=[
        ['', 'Όλες οι καταχωρίσεις'],
        ['person','Φυσικά πρόσωπα'],
        ['organization','Οργανισμοί'],
        ['government','Κρατικοί φορείς'],
        ['unresolved_name','Αταυτοποίητες ονομασίες'],
        ['security','Χρηματοπιστωτικοί τίτλοι']
    ];

    function B(title,fn){

        const b=document.createElement('button');

        b.type='button';
        b.textContent=title;

        b.onclick=()=>Promise.resolve()
            .then(fn).catch(err);

        return b;
    }

    async function browse(kind){

        await AG30.browse(kind,'');
    }

    function update(box,form){

        const select=form.querySelector('select');

        for(const b of box.querySelectorAll(
            '[data-atlas-kind]'
        )){

            const kind=b.dataset.atlasKind;

            b.classList.toggle(
                'selected',
                !!select&&select.value===kind
            );

            b.setAttribute(
                'aria-pressed',
                String(!!select&&select.value===kind)
            );
        }
    }

    function counts(){

        if(summary)
            return Promise.resolve(summary);

        if(!pending){

            pending=api('knowledge?mode=directory_summary')
                .then(d=>{
                    summary=d;
                    return d;
                })
                .finally(()=>{
                    pending=null;
                });
        }

        return pending;
    }

    function mount(){

        const root=document.getElementById(
            'atlas-knowledge'
        );

        if(!root)return;

        const form=root.querySelector('.ak-search');

        if(!form)return;

        const old=root.querySelector('.ad308');

        if(old){
            update(old,form);
            return;
        }

        const box=document.createElement('section');

        box.className='ad308';

        const heading=document.createElement('h3');
        heading.textContent='Ευρετήριο ιστορικών οντοτήτων';

        const grid=document.createElement('div');
        grid.className='ad308-grid';

        const info=document.createElement('p');

        info.textContent=
            'Οι κατάλογοι βασίζονται στον καταγεγραμμένο τύπο '+
            'κάθε οντότητας. Οι αταυτοποίητες ονομασίες '+
            'παραμένουν χωριστές.';

        const select=form.querySelector('select');

        for(const [kind,title] of categories){

            if(kind&&select&&
               !Array.from(select.options)
                   .some(x=>x.value===kind)){
                continue;
            }

            const b=B(title,()=>browse(kind));

            b.dataset.atlasKind=kind;

            grid.append(b);
        }

        const legacy=document.createElement('details');

        const label=document.createElement('summary');

        label.textContent='Παλαιότερα ερευνητικά ευρετήρια';

        legacy.append(
            label,
            B('Αρχικός κατάλογος προσώπων',
                ()=>view('atlas-people')),
            B('Αρχικός κατάλογος οργανισμών',
                ()=>view('atlas-orgs')),
            B('Λοιπές οντότητες μητρώου',
                ()=>view('atlas-other'))
        );

        box.append(heading,grid,info,legacy);

        
        form.before(box);
        AG3081.mount(box,form);
        

        update(box,form);

        form.addEventListener(
            'change',()=>update(box,form)
        );

        counts().then(d=>{

            if(!box.isConnected)return;

            for(const b of grid.children){

                const key=b.dataset.atlasKind;

                const title=categories.find(
                    x=>x[0]===key
                )[1];

                const n=key?
                    (d.counts[key]||0):
                    d.total;

                b.textContent=
                    title+' · '+n.toLocaleString('el-GR');
            }

        }).catch(e=>{

            if(box.isConnected){

                info.textContent+=
                    ' Αδυναμία ανάκτησης μετρητών.';
            }
        });
    }

    function init(){

        const root=document.getElementById(
            'atlas-knowledge'
        );

        if(!root)return;

        new MutationObserver(mount).observe(
            root,{
                childList:true,
                subtree:true
            }
        );

        document.addEventListener('click',ev=>{

            const b=ev.target.closest?.(
                'nav button[data-view]'
            );

            if(!b)return;

            const mapping={
                'atlas-people':'person',
                'atlas-orgs':'organization'
            };

            const kind=mapping[b.dataset.view];

            if(!kind)return;

            ev.preventDefault();
            ev.stopImmediatePropagation();

            browse(kind).catch(err);

        },true);

        mount();
    }

    init();

    return {browse,mount};

})();


/* ATLAS UNIFIED WORKSPACE 3.1 */

const AG31=(()=>{

    const recent=[];
    const recentLimit=12;

    let home;
    let recentBox;
    let toolbar;

    const make=(tag,text=null,cls='')=>{

        const node=document.createElement(tag);

        if(text!==null){
            node.textContent=String(text);
        }

        if(cls)node.className=cls;

        return node;
    };

    function B(text,action,cls=''){

        const b=make('button',text,cls);

        b.type='button';

        b.onclick=()=>Promise.resolve()
            .then(action).catch(err);

        return b;
    }

    function searchForm(cls,placeholder){

        const form=make('form',null,cls);

        const input=make('input');

        input.type='search';
        input.placeholder=placeholder;

        input.setAttribute(
            'aria-label',
            'Αναζήτηση ιστορικής οντότητας'
        );

        const submit=make(
            'button','Αναζήτηση'
        );

        submit.type='submit';

        form.append(input,submit);

        form.onsubmit=ev=>{

            ev.preventDefault();

            const q=input.value.trim();

            if(!q){
                input.focus();
                return;
            }

            AG30.browse('',q).catch(err);
        };

        return form;
    }

    function nav(){

        const nav=document.querySelector('aside nav');

        if(!nav)throw new Error('Sidebar unavailable');

        const buttons=new Map(
            Array.from(
                nav.querySelectorAll('button[data-view]')
            ).map(b=>[b.dataset.view,b])
        );

        for(const label of nav.querySelectorAll(
            '.ag-nav-label'
        )){
            label.remove();
        }

        const start=B(
            'Αρχική έρευνα',
            ()=>view('atlas-start')
        );

        start.dataset.view='atlas-start';

        start.classList.add('aw31-start-nav');

        nav.prepend(start);

        const primary=[
            'atlas-people',
            'atlas-orgs',
            'atlas-knowledge',
            'notes'
        ];

        for(const key of primary){

            const b=buttons.get(key);

            if(!b)continue;

            if(key==='atlas-knowledge'){
                b.textContent='Όλες οι οντότητες';
            }

            nav.append(b);
        }

        const groups=[
            [
                'Ερευνητικά εργαλεία',
                [
                    'atlas-paths',
                    'atlas-lab',
                    'atlas-network',
                    'atlas-other',
                    'network',
                    'economic',
                    'period',
                    'history',
                    'register',
                    'claims'
                ]
            ],
            [
                'Τεκμήρια και αρχεία',
                [
                    'search',
                    'collections',
                    'pages',
                    'library',
                    'subjects',
                    'newspapers'
                ]
            ],
            [
                'Διαχείριση',
                ['home','jobs','qa']
            ]
        ];

        const used=new Set(primary);

        const sections=[];

        for(const [title,keys] of groups){

            const section=make(
                'details',null,'aw31-nav-group'
            );

            section.append(
                make('summary',title)
            );

            for(const key of keys){

                const b=buttons.get(key);

                if(b&&!used.has(key)){

                    section.append(b);
                    used.add(key);
                }
            }

            if(section.children.length>1){

                sections.push(section);
                nav.append(section);
            }
        }

        // Preserve any original routes not explicitly grouped.
        const remaining=make(
            'details',null,'aw31-nav-group'
        );

        remaining.append(
            make('summary','Πρόσθετα εργαλεία')
        );

        for(const [key,b] of buttons){

            if(!used.has(key)){

                remaining.append(b);
                used.add(key);
            }
        }

        if(remaining.children.length>1){

            sections.push(remaining);
            nav.append(remaining);
        }

        function revealActive(){

            for(const section of sections){

                if(section.querySelector(
                    'button.active'
                )){
                    section.open=true;
                }
            }
        }

        new MutationObserver(
            revealActive
        ).observe(nav,{
            subtree:true,
            attributes:true,
            attributeFilter:['class']
        });

        nav.dataset.workspaceVersion='3.1';
    }

    function renderRecent(){

        if(!recentBox)return;

        recentBox.replaceChildren();

        if(!recent.length){

            recentBox.append(make(
                'p',
                'Τα προφίλ που ανοίγεις θα εμφανίζονται εδώ.',
                'aw31-muted'
            ));

            return;
        }

        for(const n of recent){

            const b=B(
                '',
                ()=>AG30.open(n.id),
                'aw31-recent-item'
            );

            b.dataset.entityId=n.id;

            b.append(
                make('strong',n.label),
                make('small',n.namespace||n.kind)
            );

            recentBox.append(b);
        }
    }

    function profileTrail(root,n){

        if(!n||!n.id)return;

        const previous=recent.find(
            x=>x.id!==n.id
        );

        const existing=recent.findIndex(
            x=>x.id===n.id
        );

        if(existing>=0){

            recent.splice(existing,1);
        }

        recent.unshift({
            id:n.id,
            label:n.label,
            kind:n.kind,
            namespace:n.namespace
        });

        recent.splice(recentLimit);

        renderRecent();

        const bar=make(
            'div',null,'aw31-profile-trail'
        );

        bar.dataset.entityId=n.id;

        bar.append(
            B(
                '⌂ Αρχική έρευνα',
                ()=>view('atlas-start')
            ),
            make('span','/'),
            B(
                'Όλες οι οντότητες',
                ()=>AG30.browse('','')
            ),
            make('span','/'),
            make('strong',n.label)
        );

        if(previous){

            const back=B(
                '← '+previous.label,
                ()=>AG30.open(previous.id),
                'aw31-previous-profile'
            );

            back.dataset.entityId=previous.id;

            bar.append(back);
        }

        root.append(bar);
    }

    function homePage(){

        home=make(
            'section',null,'view aw31-home'
        );

        home.id='atlas-start';
        home.hidden=true;

        const hero=make(
            'section',null,'aw31-hero'
        );

        hero.append(
            make('small','ATLAS OF POWER · 3.1'),
            make('h2','Από την οντότητα στην ιστορία.'),
            make(
                'p',
                'Εξερεύνησε πρόσωπα, οργανισμούς, σχέσεις '+
                'και οικονομικά δεδομένα μέσα από τα '+
                'ιστορικά τους τεκμήρια.'
            ),
            searchForm(
                'aw31-home-search',
                'Όνομα προσώπου, οργανισμού ή θεσμού…'
            )
        );

        const grid=make(
            'div',null,'aw31-directory'
        );

        const categories=[
            [
                'person',
                'Φυσικά πρόσωπα',
                'Βιογραφίες, θέσεις, συγγένειες και σχέσεις'
            ],
            [
                'organization',
                'Οργανισμοί',
                'Επιχειρήσεις, τράπεζες και θεσμοί'
            ],
            [
                'government',
                'Κρατικοί φορείς',
                'Κυβερνητικοί και δημόσιοι οργανισμοί'
            ],
            [
                '',
                'Όλες οι οντότητες',
                'Πλήρες ευρετήριο και αταυτοποίητες ονομασίες'
            ]
        ];

        for(const [kind,title,description] of categories){

            const card=B(
                '',
                ()=>AG30.browse(kind,''),
                'aw31-directory-card'
            );

            card.dataset.kind=kind;

            const count=make(
                'strong','…','aw31-count'
            );

            card.append(
                count,
                make('h3',title),
                make('p',description),
                make('span','Εξερεύνηση →')
            );

            grid.append(card);
        }

        const recentSection=make(
            'section',null,'aw31-section'
        );

        recentSection.append(
            make('h3','Πρόσφατα προφίλ'),
            make(
                'p',
                'Ιστορικό της τρέχουσας συνεδρίας.',
                'aw31-muted'
            )
        );

        recentBox=make(
            'div',null,'aw31-recent'
        );

        recentSection.append(recentBox);

        const tools=make(
            'section',null,'aw31-section'
        );

        tools.append(
            make('h3','Συνέχισε την έρευνα')
        );

        const toolGrid=make(
            'div',null,'aw31-tool-grid'
        );

        const shortcuts=[
            ['Ερευνητικές σημειώσεις','notes'],
            ['Αναζήτηση τεκμηρίων','search'],
            ['Οικονομικό εργαστήριο','economic'],
            ['Ψηφιακή βιβλιοθήκη','library']
        ];

        for(const [label,route] of shortcuts){

            toolGrid.append(
                B(label,()=>view(route))
            );
        }

        tools.append(toolGrid);

        home.append(
            hero,grid,recentSection,tools,
            make(
                'p',
                'Τα πλήθη αφορούν καταχωρίσεις και όχι '+
                'επαληθευμένες μοναδικές ιστορικές ταυτότητες.',
                'aw31-muted'
            )
        );

        document.querySelector('main').append(home);

        renderRecent();

        api('knowledge?mode=directory_summary')
            .then(d=>{

                for(const card of grid.children){

                    const kind=card.dataset.kind;

                    const count=kind?
                        (d.counts[kind]||0):
                        d.total;

                    card.querySelector(
                        '.aw31-count'
                    ).textContent=count.toLocaleString('el-GR');

                    card.dataset.count=String(count);
                }

                home.dataset.ready='true';

            })
            .catch(e=>{

                home.append(make(
                    'p',
                    'Αδυναμία ανάκτησης μετρητών: '+e.message
                ));
            });
    }

    function init(){

        homePage();
        nav();

        toolbar=make(
            'div',null,'aw31-toolbar'
        );

        toolbar.append(
            searchForm(
                'aw31-global-search',
                'Αναζήτηση οντότητας από παντού…'
            )
        );

        document.querySelector(
            'main header'
        ).after(toolbar);

        view('atlas-start').catch(err);
    }

    return {init,profileTrail};

})();



/* ATLAS 3.2 DOSSIERS AND WORKING SET */

const AG32=(()=>{

 const key='atlas.workset.v32';

 const labels={
    family:'Οικογένεια',
    ownership:'Ιδιοκτησιακές αναφορές',
    roles:'Θέσεις και συμμετοχές',
    finance:'Οικονομικά',
    institutions:'Θεσμικές σχέσεις',
    biography:'Βιογραφικά',
    other:'Λοιποί ισχυρισμοί'
 };

 const states={
    unreviewed:'Μη αξιολογημένος',
    accepted:'Αποδεκτός',
    contested:'Αμφισβητούμενος',
    rejected:'Απορριφθείς'
 };

 let pins=[],storageOK=true,work;

 try{

    const a=JSON.parse(localStorage.getItem(key)||'[]');

    if(Array.isArray(a)){

        pins=a.filter(x=>
            x&&typeof x.id==='string'&&
            typeof x.label==='string'
        ).slice(0,100);
    }

 }catch(e){storageOK=false;}

 const el=(tag,text,cls)=>{

    const e=document.createElement(tag);

    if(text!=null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 const B=(text,fn,cls)=>{

    const b=el('button',text,cls);

    b.type='button';

    b.onclick=()=>Promise.resolve().then(fn).catch(err);

    return b;
 };

 const req=p=>api('knowledge?'+new URLSearchParams(p));

 function save(){

    try{
        localStorage.setItem(key,JSON.stringify(pins));
    }catch(e){storageOK=false;}
 }

 function toggle(n){

    const i=pins.findIndex(x=>x.id===n.id);

    if(i>=0){

        pins.splice(i,1);

    }else{

        if(pins.length>=100)
            throw Error('Μέγιστο 100 καταχωρίσεις.');

        pins.unshift({
            id:n.id,label:n.label,
            kind:n.kind,namespace:n.namespace
        });
    }

    save();

    renderWork();
 }

 function claim(r){

    const card=el('article',null,'d32-claim');

    card.dataset.claimId=r.id;
    card.dataset.category=r.category;

    card.append(
        el('strong',
            r.subject_label+' → '+
            (r.object_label||'Καταγεγραμμένη τιμή')),
        el('small',
            r.predicate+' · '+
            (states[r.decision]||r.decision)+
            (r.polarity===-1?' · Αρνητικός ισχυρισμός':'')),
        el('small',
            [r.date||'Άγνωστη έναρξη',r.end_date,r.status]
            .filter(Boolean).join(' · '))
    );

    if(r.share_percent!=null)
        card.append(el('b','Αναφερόμενο ποσοστό: '+r.share_percent+'%'));

    if(r.value!=null)
        card.append(el('span','Τιμή: '+r.value+' '+(r.unit||'')));

    if(r.amount!=null&&String(r.amount)!==String(r.value))
        card.append(el('span','Ποσό: '+r.amount+' '+(r.unit||'')));

    if(r.summary||r.literal)
        card.append(el('p',r.summary||r.literal));

    card.append(
        el('small',
            r.collection+' · '+
            (r.locator||'Άγνωστος εντοπιστής'))
    );

    const tools=el('div',null,'d32-actions');

    if(r.peer)
        tools.append(B(r.peer_label+' →',()=>AG30.open(r.peer)));

    if(r.pk!=null)
        tools.append(B('Πλήρες τεκμήριο',()=>detail(r.pk)));

    if(typeof r.url==='string'&&/^https?:\/\//i.test(r.url))
        tools.append(urlLink(r.url));

    card.append(tools);

    return card;
 }

 function dossier(panel,n){

    const box=el('section',null,'d32-dossier');

    box.dataset.entityId=n.id;

    const status=el('p','Ανάκτηση φακέλου…','d32-muted');
    const metrics=el('div',null,'d32-metrics');
    const cats=el('div',null,'d32-cats');
    const form=el('div',null,'d32-actions');
    const results=el('div',null,'d32-results');

    const q=el('input');

    q.placeholder='Όνομα, σχέση ή περιγραφή…';
    q.setAttribute('aria-label','Φίλτρο ισχυρισμών');

    const year=el('input');

    year.placeholder='Έτος (προαιρετικό)';
    year.setAttribute('aria-label','Έτος');
    year.inputMode='numeric';

    const review=el('select');

    review.append(new Option('Κάθε αξιολόγηση',''));

    for(const [v,t] of Object.entries(states))
        review.append(new Option(t,v));

    let cat='',offset=0,ticket=0;

    form.append(
        q,year,review,
        B('Φίλτρο',()=>{offset=0;return load();})
    );

    box.append(
        el('h3','Ιστορικός φάκελος'),
        el('p',
            'Όλοι οι εισαγμένοι ισχυρισμοί της συγκεκριμένης καταχώρισης. '+
            'Οι κατηγορίες είναι ερευνητικές, όχι επιβεβαίωση των σχέσεων.',
            'd32-muted'),
        metrics,cats,form,status,results
    );

    const old=el('details',null,'d32-legacy');

    old.append(
        el('summary','Αναλυτικά εργαλεία της επισκόπησης')
    );

    while(panel.firstChild)
        old.append(panel.firstChild);

    panel.append(box,old);

    async function load(){

        const t=++ticket;

        status.textContent='Ανάκτηση…';

        try{

            const d=await req({
                mode:'dossier',
                id:n.id,
                category:cat,
                q:q.value,
                year:year.value.trim(),
                review:review.value,
                offset
            });

            if(t!==ticket||!box.isConnected)return;

            box.dataset.ready='true';
            box.dataset.total=String(d.claim_total);
            box.dataset.filtered=String(d.total);
            box.dataset.category=cat;

            metrics.replaceChildren();

            for(const [v,l] of [
                [d.claim_total,'Ισχυρισμοί'],
                [d.peer_count,'Άλλα αναγνωριστικά'],
                [d.url_count,'Διακριτά URL'],
                [d.dated,'Με γνωστή έναρξη']
            ]){

                const m=el('div');

                m.append(el('b',v),el('small',l));

                metrics.append(m);
            }

            cats.replaceChildren();

            for(const [v,l] of [
                ['','Όλα'],...Object.entries(labels)
            ]){

                const b=B(
                    l+' · '+(v?d.counts[v]:d.claim_total),
                    ()=>{cat=v;offset=0;return load();}
                );

                b.dataset.category=v;

                b.setAttribute('aria-pressed',String(cat===v));

                cats.append(b);
            }

            status.textContent=
                d.total+' ισχυρισμοί στο φίλτρο · 25 ανά σελίδα';

            results.replaceChildren(...d.rows.map(claim));

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return load();
            });

            const next=B('→',()=>{

                offset+=25;

                return load();
            });

            prev.disabled=offset===0;
            next.disabled=offset+25>=d.total;

            const pager=el('div',null,'d32-actions');

            pager.append(
                prev,
                el('span',d.total?
                    (offset+1)+'–'+
                    Math.min(offset+25,d.total)+' / '+d.total:'0'),
                next
            );

            results.append(pager);

        }catch(e){

            if(t===ticket)
                status.textContent='Αδυναμία ανάκτησης: '+e.message;
        }
    }

    review.onchange=()=>{offset=0;load();};

    q.onkeydown=e=>{
        if(e.key==='Enter'){offset=0;load();}
    };

    year.onkeydown=q.onkeydown;

    load();
 }

 function mount(root,n){

    const trail=root.querySelector('.aw31-profile-trail');

    if(!trail)return;

    const pin=B('',()=>{toggle(n);refresh();},'d32-pin');

    const refresh=()=>{

        const saved=pins.some(x=>x.id===n.id);

        pin.textContent=saved?
            '✓ Στον φάκελο εργασίας':
            '＋ Στον φάκελο εργασίας';

        pin.setAttribute('aria-pressed',String(saved));
    };

    refresh();

    trail.append(pin);

    const observe=()=>{

        if(!trail.isConnected||trail.dataset.entityId!==n.id){

            observer.disconnect();

            return;
        }

        const p=Array.from(
            root.querySelectorAll('.au-tab-panel')
        ).find(e=>e.querySelector('.au-overview'));

        if(p&&!p.querySelector('.d32-dossier')){

            observer.disconnect();

            dossier(p,n);
        }
    };

    const observer=new MutationObserver(observe);

    observer.observe(root,{childList:true,subtree:true});

    queueMicrotask(observe);
 }

 function renderWork(){

    if(!work)return;

    work.replaceChildren(
        el('h3','Φάκελος εργασίας'),
        el('p',
            storageOK?
            'Οι καρφιτσωμένες καταχωρίσεις διατηρούνται στον συγκεκριμένο browser.':
            'Η μόνιμη αποθήκευση δεν είναι διαθέσιμη.',
            'd32-muted')
    );

    const list=el('div',null,'d32-pins');

    for(const n of pins){

        const row=el('div',null,'d32-actions');

        row.dataset.entityId=n.id;

        row.append(
            B(n.label,()=>AG30.open(n.id)),
            B('Αφαίρεση',()=>toggle(n))
        );

        list.append(row);
    }

    work.append(list);

    if(pins.length<2){

        work.append(
            el('p',
                'Καρφίτσωσε τουλάχιστον δύο καταχωρίσεις για σύγκριση.',
                'd32-muted')
        );

        return;
    }

    const a=el('select'),b=el('select'),year=el('input');

    const out=el('div',null,'d32-compare-results');

    a.setAttribute('aria-label','Πρώτη καταχώριση');
    b.setAttribute('aria-label','Δεύτερη καταχώριση');

    year.placeholder='Έτος (προαιρετικό)';

    for(const n of pins){

        a.append(new Option(n.label+' · '+n.namespace,n.id));
        b.append(new Option(n.label+' · '+n.namespace,n.id));
    }

    b.selectedIndex=1;

    let offset=0,ticket=0;

    async function compare(){

        const t=++ticket;

        out.dataset.ready='false';

        out.replaceChildren(el('p','Σύγκριση…'));

        if(a.value===b.value){

            out.replaceChildren(
                el('p','Επίλεξε δύο διαφορετικές καταχωρίσεις.')
            );

            return;
        }

        try{

            const d=await req({
                mode:'dossier_compare',
                id:a.value,
                other:b.value,
                year:year.value.trim(),
                offset
            });

            if(t!==ticket||!out.isConnected)return;

            out.dataset.ready='true';
            out.dataset.a=d.a.id;
            out.dataset.b=d.b.id;
            out.dataset.common=String(d.common_total);
            out.dataset.direct=String(d.direct_total);

            out.replaceChildren(
                el('h4',d.a.label+' / '+d.b.label),
                el('p',
                    d.common_total+' κοινές καταχωρίσεις · '+
                    d.direct_total+' άμεσοι ισχυρισμοί'),
                el('p',
                    'Η κοινή αναφορά δεν αποδεικνύει συνεργασία, επιρροή ή κοινή ταυτότητα. '+
                    'Η σύγκριση γίνεται μόνο με τα καταγεγραμμένα αναγνωριστικά.',
                    'd32-muted')
            );

            const direct=el('details');

            direct.append(
                el('summary','Άμεσοι ισχυρισμοί ('+d.direct_total+')')
            );

            direct.append(...d.direct.map(claim));

            if(d.direct_total>d.direct.length){

                direct.append(
                    el('p',
                        'Προβάλλονται οι πρώτοι 10. Οι υπόλοιποι στον ιστορικό φάκελο.')
                );
            }

            out.append(direct);

            for(const r of d.rows){

                const box=el('details',null,'d32-common');

                box.append(
                    el('summary',
                        r.node.label+' · '+r.count_a+' / '+r.count_b),
                    B('Άνοιγμα προφίλ',()=>AG30.open(r.node.id)),
                    el('h4',d.a.label),
                    ...r.a.map(claim),
                    el('h4',d.b.label),
                    ...r.b.map(claim),
                    el('small','Έως τρεις ισχυρισμοί ανά πλευρά.')
                );

                out.append(box);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-20);

                return compare();
            });

            const next=B('→',()=>{

                offset+=20;

                return compare();
            });

            prev.disabled=offset===0;
            next.disabled=offset+20>=d.common_total;

            out.append(prev,next);

        }catch(e){

            if(t===ticket){

                out.replaceChildren(
                    el('p','Αδυναμία σύγκρισης: '+e.message)
                );
            }
        }
    }

    const controls=el('div',null,'d32-actions');

    controls.append(
        a,b,year,
        B('Σύγκριση',()=>{offset=0;return compare();},'d32-compare')
    );

    work.append(controls,out);
 }

 function init(){

    const home=document.querySelector('#atlas-start');

    if(!home)return;

    work=el('section',null,'aw31-section d32-work');

    home.querySelector('.aw31-directory').after(work);

    renderWork();
 }

 return {mount,init};

})();

AG31.init();
AG32.init();


AG40.init();

;


function ui87Compat(){

    try{

        return sessionStorage.getItem(
            'atlas.ui87.compat'
        )==='1';

    }catch{

        return false;
    }
}

;(()=>{

    if(ui87Compat())return;

    function make(tag,text,cls){

        const n=document.createElement(tag);

        if(text)n.textContent=text;

        if(cls)n.className=cls;

        return n;
    }

    function button(text,cls,fn){

        const b=make('button',text,cls);

        b.type='button';

        b.addEventListener('click',fn);

        return b;
    }

    function home(){

        const h=document.querySelector('.ux06-home');

        if(!h)return;

        const person=h.querySelector(
            '.ux06-directory-card[data-kind="person"]'
        );

        const org=h.querySelector(
            '.ux06-directory-card[data-kind="organization"]'
        );

        if(!person||!org)return;

        if(!h.querySelector('.ui87-home-hero')){

            const hero=make(
                'section',null,'ui87-home-hero'
            );

            hero.append(

                make(
                    'p',
                    'ATLAS OF POWER · ΙΣΤΟΡΙΚΟΣ ΑΤΛΑΝΤΑΣ',
                    'ui87-kicker'
                ),

                make(
                    'h1',
                    'Πρόσωπα, οργανισμοί και οι σχέσεις τους'
                ),

                make(
                    'p',
                    'Ξεκίνα από μια οντότητα. Εξερεύνησε τον χρόνο, τις σχέσεις και τα τεκμήριά της.',
                    'ui87-intro'
                )
            );

            const grid=make(
                'div',null,'ui87-home-grid'
            );

            // Move the existing live controls, not copies.

            grid.append(person,org);

            hero.append(grid);

            const search=h.querySelector(
                '.ux06-search'
            );

            if(
                search
                &&!grid.contains(search)
                &&search.querySelector('.ux06-search-button')
            )hero.append(search);

            h.prepend(hero);

            h.classList.add('ui87-home');

            if(h.parentElement?.tagName==='MAIN'){

                const parent=h.parentElement;

                parent.classList.add(
                    'ui87-landing-parent'
                );

                parent.dataset.ui87Legacy='hidden';

                const toggle=button(

                    'Εμφάνιση παλαιού περιβάλλοντος',

                    'ui87-legacy-toggle',

                    ()=>{

                        const show=
                            parent.dataset.ui87Legacy!=='shown';

                        parent.dataset.ui87Legacy=
                            show?'shown':'hidden';

                        toggle.textContent=show
                            ?'Απόκρυψη παλαιού περιβάλλοντος'
                            :'Εμφάνιση παλαιού περιβάλλοντος';

                        toggle.setAttribute(
                            'aria-expanded',
                            String(show)
                        );
                    }
                );

                toggle.setAttribute(
                    'aria-expanded','false'
                );

                hero.append(toggle);
            }
        }

        const parent=h.parentElement;

        if(
            parent?.classList.contains(
                'ui87-landing-parent'
            )
        ){

            for(const child of parent.children){

                if(
                    child!==h
                    &&!child.contains(h)
                    &&child.matches(
                        'section,div,article,nav,aside'
                    )
                    &&!child.querySelector('dialog')
                ){

                    child.dataset.ui87LegacyPart='1';
                }
            }
        }
    }

    const memory=new WeakMap();

    function chrome(){

        const dlg=document.querySelector('.ux01');

        if(!dlg?.open)return;

        const header=dlg.querySelector('.ux01-header');
        const body=dlg.querySelector('.ux01-body');
        const inspector=dlg.querySelector('.ux01-inspector');

        if(!header||!body||!inspector)return;

        const s=AGUX.state();

        dlg.classList.add('ui87-active');

        dlg.dataset.ui87Mode=s.mode;

        const scope=JSON.stringify([
            s.world,
            s.page,
            s.entity,
            s.year,
            s.facet,
            s.collection
        ]);

        const sel=s.selected
            ?'claim:'+s.selected
            :s.raw
            ?'raw:'+JSON.stringify([
                s.raw.sha256,
                s.raw.page,
                s.raw.body_hash
            ])
            :'';

        let m=memory.get(dlg);

        const changed=
            !!m
            &&m.scope===scope
            &&m.sel!==sel
            &&!!sel;

        if(
            !m
            ||m.scope!==scope
            ||m.sel!==sel
        ){

            m={scope,sel,manual:null};

            memory.set(dlg,m);
        }

        if(!inspector.id)
            inspector.id='ui87-evidence-inspector';

        const parent=body.parentElement;

        if(
            parent===inspector.parentElement
            &&parent.children.length===2
        )parent.classList.add('ui87-split');

        let b=header.querySelector(
            '.ui87-evidence-toggle'
        );

        if(!b){

            b=button(

                'Τεκμήρια / αναζήτηση',

                'ui87-evidence-toggle',

                ()=>{

                    const a=memory.get(dlg);

                    if(!a)return;

                    a.manual=
                        dlg.dataset.ui87Evidence!=='open';

                    chrome();

                    if(a.manual&&innerWidth<=900)
                        dlg.querySelector(
                            '.ux01-inspector'
                        )?.scrollIntoView({
                            block:'start'
                        });
                }
            );

            header.append(b);
        }

        const visible=m.manual??Boolean(sel);

        dlg.dataset.ui87Evidence=
            visible?'open':'closed';

        b.setAttribute(
            'aria-controls',
            inspector.id
        );

        b.setAttribute(
            'aria-expanded',
            String(visible)
        );

        const label=visible
            ?'Απόκρυψη τεκμηρίων'
            :'Τεκμήρια / αναζήτηση';

        if(b.textContent!==label)
            b.textContent=label;

        for(
            const mode of dlg.querySelectorAll(
                '.ux01-modes [data-mode]'
            )
        ){

            mode.setAttribute(
                'aria-pressed',
                String(mode.dataset.mode===s.mode)
            );
        }

        if(changed&&visible&&innerWidth<=900){

            requestAnimationFrame(()=>{

                if(inspector.isConnected)
                    inspector.scrollIntoView({
                        block:'start'
                    });
            });
        }
    }

    let queued=false;

    function schedule(){

        if(queued)return;

        queued=true;

        requestAnimationFrame(()=>{

            queued=false;

            home();

            chrome();
        });
    }

    function start(){

        new MutationObserver(schedule).observe(

            document.documentElement,

            {
                subtree:true,
                childList:true,
                attributes:true,
                attributeFilter:[
                    'open',
                    'data-ready',
                    'data-mode'
                ]
            }
        );

        schedule();
    }

    if(document.readyState==='loading')
        document.addEventListener(
            'DOMContentLoaded',
            start,
            {once:true}
        );
    else start();

})();


;


/* ATLAS TB-090 WORKSPACE SHELL */

;(()=>{

    const memory=new WeakMap();

    let queued=false;





    /* WORKSPACE GRID HOTFIX 02 */

    function ensureGrid(d,b,i){

        const grid=b.parentElement;

        const rail=i.closest('.ux01-right');

        const describe=e=>

            e?e.tagName+'.'+e.className:null;

        if(
            !grid?.classList.contains('ux01-layout')
            ||!rail
            ||rail.parentElement!==grid
            ||!d.contains(grid)
            ||rail.contains(b)
        ){

            d.dataset.ui90GridError=JSON.stringify({

                reason:'unexpected production topology',

                bodyParent:describe(grid),

                inspectorParent:
                    describe(i.parentElement),

                rail:describe(rail)
            });

            return null;
        }

        // Use the real production layout.
        // No DOM reparenting or transparent wrappers.

        grid.classList.add('ui90-split');

        rail.classList.add('ui90-rail');

        delete d.dataset.ui90GridError;

        if(!d.dataset.ui90GridTopology){

            d.dataset.ui90GridTopology=JSON.stringify({

                layout:describe(grid),

                rail:describe(rail),

                railChildren:
                    [...rail.children].map(describe),

                layoutChildren:
                    [...grid.children].map(describe),

                nodesMoved:0
            });
        }

        return grid;
    }


    function update(){

        queued=false;

        try{

            if([
                'atlas.ui87.compat',
                'atlas.ui88.compat',
                'atlas.ui90.compat'
            ].some(k=>sessionStorage.getItem(k)==='1'))
                return;

        }catch{}

        const d=document.querySelector('dialog.ux01');

        if(!d)return;

        if(!d.open){

            const m=memory.get(d);

            if(m)m.last=null;

            return;
        }

        const h=d.querySelector('.ux01-header');
        const b=d.querySelector('.ux01-body');
        const i=d.querySelector('.ux01-inspector');
        const t=d.querySelector('.ux01-controls');

        if(!h||!b||!i||!t)return;

        const s=AGUX.state();

        d.classList.add('ui90-shell');

        const p=ensureGrid(d,b,i)
            ||b.parentElement;

        let m=memory.get(d);

        if(!m){

            m={
                page:null,
                last:null,
                filters:true
            };

            memory.set(d,m);
        }

        if(m.page!==s.page){

            m.page=s.page;

            m.filters=s.page!=='entity';
        }

        function sync(){

            d.dataset.ui90Filters=
                m.filters?'open':'closed';

            if(!t.id)t.id='ui90-controls';

            toggle.setAttribute(
                'aria-controls',t.id
            );

            toggle.setAttribute(
                'aria-expanded',
                String(m.filters)
            );

            const label=m.filters
                ?'Απόκρυψη φίλτρων'
                :'Αναζήτηση / φίλτρα';

            if(toggle.textContent!==label)
                toggle.textContent=label;
        }

        let toggle=h.querySelector('.ui90-filters');

        if(!toggle){

            toggle=document.createElement('button');

            toggle.type='button';

            toggle.className='ui90-filters';

            toggle.addEventListener('click',()=>{

                m.filters=!m.filters;

                schedule();
            });

            h.append(toggle);
        }

        sync();

        let more=h.querySelector('.ui90-more');

        const labels=new Set([
            'Παλαιά εργαλεία',
            'Στα αποτελέσματα',
            'Στο τεκμήριο'
        ]);

        const extras=[...h.children].filter(

            e=>e.tagName==='BUTTON'
                &&labels.has(e.textContent.trim())
        );

        if(extras.length){

            if(!more){

                more=document.createElement('details');

                more.className='ui90-more';

                const sum=document.createElement('summary');

                sum.textContent='Περισσότερα';

                const items=document.createElement('div');

                items.className='ui90-menu';

                more.append(sum,items);

                h.append(more);
            }

            // Preserve original nodes and event listeners.

            for(const e of extras)
                more.querySelector('.ui90-menu').append(e);
        }

        const height=Math.ceil(
            h.getBoundingClientRect().height
        );

        if(
            d.style.getPropertyValue('--ui90-header')
            !==height+'px'
        )d.style.setProperty(
            '--ui90-header',height+'px'
        );

        if(d.dataset.ready!=='true')return;

        const key=JSON.stringify([

            s.mode,
            s.world,
            s.page,
            s.entity,
            s.year,
            s.facet,
            s.level,
            s.offset,
            s.q,
            s.kind,
            s.collection
        ]);

        if(m.last!==key){

            d.scrollTop=0;

            b.scrollTop=0;

            if(p.classList.contains('ui90-split'))
                p.scrollTop=0;

            m.last=key;

            d.dataset.ui90Context=key;
        }
    }

    function schedule(){

        if(!queued){

            queued=true;

            requestAnimationFrame(update);
        }
    }

    function start(){

        new MutationObserver(schedule).observe(

            document.documentElement,

            {
                subtree:true,
                childList:true,
                attributes:true,
                attributeFilter:[
                    'open',
                    'data-ready',
                    'data-mode',
                    'data-ui87-evidence'
                ]
            }
        );

        addEventListener(
            'resize',schedule,{passive:true}
        );

        schedule();
    }

    if(document.readyState==='loading')
        document.addEventListener(
            'DOMContentLoaded',start,{once:true}
        );
    else start();

})();

