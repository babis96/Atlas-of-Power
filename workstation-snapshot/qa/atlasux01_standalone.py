from pathlib import Path
from datetime import datetime
import hashlib,json,sys,types
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"d387bf426fd23423590cd0850d57c33accf67c7c809ce5cbf4a0d42f6a8438f8",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"61324c033115244f0fb4dbdfa3a89f59ae6970cdd82a09c7a7bba74410f9b669",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"91df9d8318ff7d0afa4efedc288f555365a15fc7e66391debb288a3ed3b5f0e0"
}

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

EXTENSION=r"""

# ATLAS TB150 UX-01 SHARED CONTEXT

from contextlib import closing
from pathlib import Path

_read45f_ux01=read

def read(data,p):

    if p.get('mode')!='ux01_context':
        return _read45f_ux01(data,p)

    import atlas_ownership as ownership

    data=Path(data)

    with closing(
        ownership.readonly(data/DBNAME)
    ) as c, closing(
        ownership.readonly(
            data/'atlas_review_304.sqlite'
        )
    ) as rc, closing(
        ownership.readonly(data/E42_DB)
    ) as e, closing(
        ownership.readonly(data/E44_DB)
    ) as t:

        for db in (c,rc,e,t):
            db.execute('BEGIN')

        result=dossier_query(
            c,ownership.latest(rc),p
        )

        pages=d45_pages(e,t)

        result['rows']=[
            dict(
                row,
                pages=pages.get(row['id'],[])
            )
            for row in result['rows']
        ]

        return result

"""

JS=r'''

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

  function update(p){

   const n={...s,...clone(p)};

   if(n.world!==s.world)
       throw Error('Use switchWorld');

   if(!modes.includes(n.mode))
       throw Error('Invalid mode');

   if([
       'year','page','entity','collection',
       'facet','level','q','kind','offset'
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
        E('small','Claim ID: '+r.id)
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

 function entity(d,s){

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

        const row=E(
            'div',null,'ux01-metrics'
        );

        for(const [l,v] of [

            ['Σύνολο φακέλου',d.claim_total],

            ['Γείτονες φακέλου',d.peer_count],

            ['URL φακέλου',d.url_count]
        ]){

            row.append(
                E('span',l+': '+v)
            );
        }

        body.append(row);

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

        body.append(

            E('h3',
                'Ομάδες καταχωρίσεων του τρέχοντος δείγματος'),

            E('p',
                'Προσωρινή εξερεύνηση άμεσων καταχωρίσεων, '+
                'όχι πλήρης χωρικός χάρτης ή L0–L5.')
        );

        const groups=new Map();

        for(const r of d.rows){

            const key=r.peer||'';

            if(!groups.has(key))
                groups.set(key,[]);

            groups.get(key).push(r);
        }

        for(const rows of groups.values()){

            const box=E(
                'article',null,'ux01-record'
            );

            box.append(E(
                'strong',
                rows[0].peer_label||
                'Τιμές / χωρίς άλλη οντότητα'
            ));

            for(const r of rows)
                box.append(selectButton(r));

            body.append(box);
        }

    }else{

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

 async function render(){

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

            body.replaceChildren(

                E('h2','Ερευνητικός φάκελος'),

                E('p',
                    'Υπάρχουσες πρωτογενείς αναφορές του browser.')
            );

            for(const r of readList(rawKey).filter(
                r=>r.world==='historical'
            )){

                const b=B(

                    r.entity_label+' · '+r.page,

                    ()=>{

                        S.raw({
                            ...r,
                            definition:r.search_definition,
                            entityLabel:r.entity_label
                        });

                        return render();
                    }
                );

                body.append(b);
            }

            inspect(null);

            dialog.dataset.ready='true';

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
                mode:'ux01_context',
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

                ()=>{

                    pinRaw(
                        d.node,s.raw,s.raw.definition
                    );

                    status.textContent=
                        'Η αναφορά αποθηκεύτηκε '+
                        'στον υπάρχοντα φάκελο.';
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
            'Φάκελος',
            ()=>move({
                page:'folder',
                offset:0
            })
        ),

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
 }

 return {
    open,entry,init,store,state:S.get
 };

})();

if(document.readyState==='loading')
    document.addEventListener(
        'DOMContentLoaded',
        AGUX.init,
        {once:true}
    );
else AGUX.init();

'''

CSS=r'''

/* ATLAS TB150 UX-01 */

dialog.ux01{
    position:fixed;
    inset:0;
    margin:0;
    width:100%;
    height:100%;
    max-width:none;
    max-height:none;
    box-sizing:border-box;
    padding:clamp(12px,2vw,28px);
    border:0;
    border-radius:0;
    background:#f4f4ee;
    color:#1d302d;
    overflow:auto;
    font-family:system-ui,sans-serif;
    line-height:1.55;
}

.ux01 *{
    box-sizing:border-box;
    min-width:0;
    overflow-wrap:anywhere;
}

.ux01 h2,.ux01 h3{
    font-family:Georgia,serif;
    color:#1d302d;
    margin:8px 0;
}

.ux01-header,.ux01-controls,.ux01-modes{
    display:flex;
    flex-wrap:wrap;
    gap:8px;
    align-items:center;
}

.ux01-header{
    position:sticky;
    top:0;
    z-index:2;
    background:#f4f4ee;
    border-bottom:1px solid #d6ded5;
    padding:8px 0;
}

.ux01-context{
    background:#fffefa;
    padding:9px 12px;
    border-left:3px solid #185a4c;
}

.ux01 input,.ux01 select,.ux01 button{
    font:inherit;
    color:#1d302d;
    background:#fffefa;
    border:1px solid #52645d;
    border-radius:5px;
    padding:8px 10px;
    max-width:100%;
    min-height:40px;
    white-space:normal;
}

.ux01 button{cursor:pointer}

.ux01 button[aria-pressed=true]{
    background:#185a4c;
    color:white;
    border-color:#185a4c;
}

.ux01 button:disabled{
    opacity:.55;
    cursor:default;
}

.ux01 :focus-visible{
    outline:3px solid #ab763b;
    outline-offset:3px;
}

.ux01-layout{
    display:grid;
    grid-template-columns:
        minmax(0,2fr) minmax(0,1fr);
    gap:16px;
    align-items:start;
}

.ux01-body,.ux01-inspector,.ux01-raw{
    padding:16px;
    background:#fffefa;
    border:1px solid #d6ded5;
    border-radius:8px;
    min-width:0;
}

.ux01-right{
    display:grid;
    gap:12px;
    min-width:0;
}

.ux01-body>.ux01-entity,.ux01-raw-result{
    display:block;
    width:100%;
    text-align:left;
    margin:6px 0;
}

.ux01-record{
    display:grid;
    gap:8px;
    border-top:1px solid #d6ded5;
    padding:12px 0;
    background:none;
    margin:0;
}

.ux01-metrics{
    display:flex;
    gap:12px;
    flex-wrap:wrap;
    padding:10px 0;
    color:#185a4c;
    font-family:Georgia,serif;
}

.ux01 small,.ux01-muted{
    display:block;
    color:#52645d;
    margin:5px 0;
}

.ux01-inspector button,.ux01-raw button{
    margin:4px 0;
}

.ux01-scroll{
    overflow:auto;
    max-width:100%;
}

.ux01-table{
    width:100%;
    border-collapse:collapse;
}

.ux01-table th,.ux01-table td{
    padding:8px;
    text-align:left;
    border-bottom:1px solid #d6ded5;
    vertical-align:top;
}

.ux01 blockquote{
    margin:8px 0;
    padding:10px;
    border-left:2px solid #ab763b;
    background:#f4f4ee;
    white-space:pre-wrap;
}

@media(max-width:768px){

    .ux01-layout{
        grid-template-columns:minmax(0,1fr)
    }

    .ux01-header{position:static}

    .ux01-controls input,.ux01-controls select{
        flex:1 1 140px;
        width:auto;
    }

    .ux01-body,.ux01-inspector,.ux01-raw{
        padding:10px;
    }
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas45f_standalone.py'

    baseline=json.loads(
        (ROOT/'qa'/'atlas45f_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='4.5F'

    assert baseline['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas45f_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q45e,q45d,chain,_=old.load_qa()

    q43,q=old.qa_modules(chain)

    print('PERMANENT 4.5F QA: VERIFIED')

    return old,q45e,q45d,chain,q43,q,baseline


def protected(q43,baseline):

    for name,digest in baseline[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest,name


def regression_tests(q45e,q,baseline):

    tests=q45e.regression_tests(q)

    tests.update(

        evidence_restricted=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='RESTRICTED'
        ),

        evidence_dual=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='RESTRICTED',other='Bank'
        ),

        evidence_nibid=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='NIBID'
        ),

        evidence_national_bank=dict(
            mode='primary_evidence_discovery',
            id=NIBID,q='National Bank'
        )
    )

    for key in (

        'integrated_all_time',

        'integrated_1964',

        'integrated_accepted',

        'integrated_peer'
    ):

        tests[key]=dict(

            mode='integrated_discovery',

            **baseline[key]['manifest']['definition']
        )

    return tests


def context_qa(k,data):

    results=[]

    for year,category in (
        ('',''),
        ('1964','ownership'),
        ('1974','finance')
    ):

        p=dict(
            id=NIBID,
            year=year,
            category=category
        )

        a=k.read(
            data,dict(p,mode='dossier')
        )

        b=k.read(
            data,dict(p,mode='ux01_context')
        )

        reduced=dict(b)

        reduced['rows']=[

            {
                key:value
                for key,value in row.items()
                if key!='pages'
            }

            for row in b['rows']
        ]

        assert a==reduced

        for row in b['rows']:

            for ref in row['pages']:

                assert not ref['certified']

                assert ref['page']>=1

        results.append((p,b))

        print(
            'SHARED CONTEXT / DOSSIER AGREEMENT:',
            year or 'ALL TIME',
            category or 'ALL',
            b['total'],
            'PASS'
        )

    assert results[0][1]['total']==197

    assert results[1][1]['total']>0

    return results


def prepare_browser(modules):

    old,q45e,q45d,chain,q43,q,baseline=modules

    old.prepare_browser(
        q45e,q45d,chain
    )

    previous=q.qa_namespace['run_browser']

    def runux(c):

        previous(c)

        print('=== TB150 UX-01 BROWSER QA ===')

        assert c.ev("""
        (()=>{
            const s=AGUX.store();

            s.scope({
                entity:'a',year:'1964'
            });

            s.claim('claim-a');

            const before=JSON.stringify(s.get());

            for(let i=0;i<60;i++){

                s.mode(
                    ['canvas','desk','profile'][i%3]
                );
            }

            if(JSON.stringify(s.get())!==before)
                return false;

            s.switchWorld('synthetic');

            if(s.get().entity!==null)
                return false;

            s.scope({entity:'synthetic-test'});

            s.switchWorld('historical');

            if(s.get().selected!=='claim-a')
                return false;

            s.scope({year:'1974'});

            if(s.get().selected!==null)
                return false;

            s.back();

            return s.get().selected==='claim-a';
        })()
        """)

        print('60 MODE SWITCHES: PASS')

        print('WORLD STATE ISOLATION CORE: PASS')

        print('NAVIGATION HISTORY CORE: PASS')

        assert c.ev(
            "!!document.querySelector('.ux01-entry')"
        )

        c.ev(
            "(async()=>{await AGUX.open({id:"+
            json.dumps(NIBID)+
            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&document.querySelector('.ux01')"
            ".dataset.entityId==="+
            json.dumps(NIBID),

            'REAL UNIFIED WORKSPACE'
        )

        d=q.get(dict(
            mode='ux01_context',
            id=NIBID
        ))

        assert c.ev(
            "document.querySelectorAll("
            "'.ux01-claim').length"
        )==len(d['rows'])

        q.click(c,'.ux01-claim')

        q.wait(

            c,

            "AGUX.state().selected==="+
            json.dumps(d['rows'][0]['id']),

            'EXACT SHARED CLAIM SELECTION'
        )

        state=c.ev('AGUX.state()')

        for mode in ('canvas','desk','profile'):

            q.click(
                c,
                '.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+
                json.dumps(mode),

                'MODE '+mode
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(state,mode=mode)

            assert d['rows'][0]['id'] in c.ev(
                "document.querySelector("
                "'.ux01-inspector').innerText"
            )

        print('REAL CROSS-MODE SELECTION: PASS')

        c.ev("""
        (()=>{
            document.querySelector(
                '.ux01-controls input[aria-label="Έτος"]'
            ).value='1964';
            return true;
        })()
        """)

        q.click(c,'.ux01-filter')

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().year==='1964'",

            'SHARED HISTORICAL FILTER'
        )

        assert c.ev(
            'AGUX.state().selected'
        ) is None

        print('STALE SELECTION INVALIDATION: PASS')

        q.click(c,'.ux01-back')

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'"
            "&&AGUX.state().selected==="+
            json.dumps(state['selected']),

            'BACK RESTORES CLAIM CONTEXT'
        )

        q.click(c,'.ux01-raw-search')

        q.wait(

            c,

            "!!document.querySelector("
            "'.ux01-raw-result')",

            'REAL RAW PAGE DISCOVERY'
        )

        q.click(c,'.ux01-raw-result')

        q.wait(

            c,

            "!!document.querySelector('.ux01-pin')",

            'RAW PAGE SHARED INSPECTOR'
        )

        rawstate=c.ev('AGUX.state()')

        assert rawstate['selected'] is None

        assert rawstate['raw']

        assert rawstate['raw'][
            'definition'
        ]['id']==NIBID

        for mode in ('desk','canvas','profile'):

            q.click(
                c,
                '.ux01-modes [data-mode='+mode+']'
            )

            q.wait(

                c,

                "document.querySelector('.ux01')"
                "?.dataset.ready==='true'"
                "&&AGUX.state().mode==="+
                json.dumps(mode),

                'RAW CONTEXT '+mode
            )

            assert c.ev(
                'AGUX.state()'
            )==dict(rawstate,mode=mode)

        count=c.ev(
            "JSON.parse(localStorage.getItem("
            "'atlas.rawEvidencePins.v45e')||'[]').length"
        )

        q.click(c,'.ux01-pin')

        q.wait(
            c,
            "document.querySelector('.ux01-status')"
            ".innerText.length>0",
            'SHARED RAW NOTEBOOK WRITE'
        )

        after=c.ev(
            "JSON.parse(localStorage.getItem("
            "'atlas.rawEvidencePins.v45e')||'[]')"
        )

        assert len(after) in (count,count+1)

        assert any(
            x['sha256']==rawstate['raw']['sha256']
            and x['page']==rawstate['raw']['page']
            and not x['claim_created']
            for x in after
        )

        q.click(c,'.ux01-pin')

        assert c.ev(
            "JSON.parse(localStorage.getItem("
            "'atlas.rawEvidencePins.v45e')||'[]').length"
        )==len(after)

        print('SHARED EXISTING RAW NOTEBOOK: PASS')

        print('PIN DEDUPLICATION: PASS')

        q.click(c,'.ux01-close')

        q.wait(

            c,

            "!document.querySelector('.ux01').open",

            'RETURN TO LEGACY WORKSPACE'
        )

        c.ev(
            "(async()=>{await AGUX.open();return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"
            "?.dataset.ready==='true'",

            'REOPEN UNIFIED WORKSPACE'
        )

        assert c.ev(
            'AGUX.state()'
        )['raw']==rawstate['raw']

        print('SESSION CONTEXT RETENTION: PASS')

        q.click(c,'.ux01-close')

        assert not c.errors,c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ],c.responses

        print('TB150 UX-01 BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux


def verify_only():

    import atlas_knowledge as k

    modules=load_qa()

    _,_,_,_,q43,q,baseline=modules

    manifest=json.loads(
        (ROOT/'qa'/'atlasux01_manifest.json')
        .read_text(encoding='utf-8')
    )

    for name,digest in manifest[
        'source_hashes'
    ].items():

        assert sha(
            (ROOT/name).read_bytes()
        )==digest

    protected(q43,baseline)

    for p,result in context_qa(
        k,ROOT/'data'
    ):

        assert q.get(
            dict(p,mode='ux01_context')
        )==result

    prepare_browser(modules)

    q.browser_qa()

    print('STANDALONE UX-01 QA: PASS')


def main():

    print('=== ATLAS TB150 UX-01 ===')

    modules=load_qa()

    old,q45e,q45d,chain,q43,q,baseline=modules

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    protected(q43,baseline)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    tests=regression_tests(
        q45e,q,baseline
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    for key in (
        'integrated_all_time',
        'integrated_1964',
        'integrated_accepted',
        'integrated_peer'
    ):

        assert before[key]==baseline[key]

    print('CERTIFIED 4.5F BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType('atlasux01_candidate')

    k.__file__=str(ROOT/'atlas_knowledge.py')

    exec(
        compile(
            knowledge,
            'atlasux01_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    contexts=context_qa(
        k,ROOT/'data'
    )

    js=originals['web/app.js'].decode(
        'utf-8-sig'
    )

    js=q43.once(

        js,

        'const AG40=(()=>{',

        JS+'\nconst AG40=(()=>{'
    )

    js=q43.once(

        js,

        'AG45F.mount(panel,n);',

        'AGUX.entry(panel,n);\n'
        '    AG45F.mount(panel,n);'
    )

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={

        'atlas_knowledge.py':
            knowledge.encode('utf-8'),

        'web/app.js':
            js.encode('utf-8'),

        'web/style.css':
            css.encode('utf-8')
    }

    backup=ROOT/'graph-v2-backups'/datetime.now().strftime(
        '%Y%m%d-%H%M%S-%f'
    )

    backup.mkdir(parents=True,exist_ok=False)

    for name,blob in originals.items():

        path=backup/name

        path.parent.mkdir(
            parents=True,exist_ok=True
        )

        path.write_bytes(blob)

        assert path.read_bytes()==blob

    print('VERIFIED BACKUP:',backup)

    candidate=backup/'candidateux01.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(
        [node,'--check',str(candidate)],
        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux01_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux01_manifest.json'

    assert not permanent.exists()

    assert not manifest_path.exists()

    written=[]
    qa_written=[]
    stopped=False
    process=None

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        subprocess.run(

            [
                'powershell.exe','-NoProfile',
                '-Command',
                'Stop-Process -Id '+
                str(server['ProcessId'])+
                ' -ErrorAction Stop'
            ],

            check=True,timeout=30
        )

        stopped=True

        q.wait_port_free()

        for name,blob in new.items():

            q.atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print(
                'WRITE PASS:',
                name,len(blob),sha(blob)
            )

        process=q.start_server(
            server['ExecutablePath']
        )

        q.ready(process)

        for name,route in routes.items():

            assert q.fetch(route)==new.get(
                name,originals[name]
            )

        for p,result in contexts:

            assert q.get(
                dict(p,mode='ux01_context')
            )==result

        print('LIVE/OFFLINE CONTEXT MATCH: PASS')

        regression()

        prepare_browser(modules)

        q.browser_qa()

        regression()

        protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==new.get(
                name,blob
            )

        q.atomic_write(
            permanent,
            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report=dict(

            version='TB150-UX01',

            engine_baseline='4.5F',

            design_contract=
                'ATLAS_UI_UX_UNIFIED_DESIGN_TB150.md',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={
                name:sha(
                    (ROOT/name).read_bytes()
                )
                for name in EXPECTED
            },

            database_hashes=
                baseline['database_hashes'],

            shared_context=True,

            coordinated_views=True,

            legacy_workspace_preserved=True,

            synthetic_state_isolation_core=True,

            synthetic_data_connected=False,

            raw_notebook_storage=
                'existing atlas.rawEvidencePins.v45e',

            semantic_canvas_full=False,

            typed_profile_templates_full=False,

            transactional_folder=False,

            context_persistence='session',

            human_ux_validation=False,

            historical_verification=False,

            ux_contract_full_implementation=False
        )

        q.atomic_write(

            manifest_path,

            json.dumps(
                report,
                ensure_ascii=False,
                indent=2
            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT UX-01 QA:',permanent)

        print('TB150 CONTRACT MANIFEST: PASS')

    except BaseException:

        protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(
                'Concurrent source modification'
            )

        if process is not None and process.poll() is None:

            process.terminate()

            process.wait(timeout=20)

        for name in reversed(written):

            q.atomic_write(
                ROOT/name,originals[name]
            )

        for path in qa_written:

            path.unlink()

        if stopped:

            q.wait_port_free()

            restored=q.start_server(
                server['ExecutablePath']
            )

            q.ready(restored)

            assert q.get(
                tests['integrated_all_time']
            )==before['integrated_all_time']

            print('CERTIFIED ATLAS 4.5F RESTORED: PASS')

        raise

    print('TB150 UX-01: CERTIFIED')

    print('SHARED STATE FOUNDATION: ENABLED')

    print('PROFILE / EXPLORATION / DESK: ENABLED')

    print('ENTITY FIRST DIRECTORY: ENABLED')

    print('SHARED HISTORICAL FILTER: ENABLED')

    print('CLAIM AND RAW EVIDENCE SELECTION: ENABLED')

    print('SHARED EVIDENCE INSPECTOR: ENABLED')

    print('NAVIGATION HISTORY: ENABLED')

    print('EXISTING RAW NOTEBOOK: REUSED')

    print('LEGACY SCIENTIFIC ENGINES: PRESERVED')

    print('FULL SEMANTIC CANVAS: PENDING')

    print('FULL TYPED PROFILE TEMPLATES: PENDING')

    print('TRANSACTIONAL RESEARCH FOLDER: PENDING')

    print('HUMAN UX VALIDATION: PENDING')

    print('PROTECTED DATABASE WRITES: 0')

    print('NEW LIBRARIES: 0')

    print('DOWNLOADS: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()