from pathlib import Path
from datetime import datetime
import hashlib,json,sys,re
import importlib.util,subprocess,shutil

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"
sys.path.insert(0,str(ROOT))

NIBID="src:18c309cb39f8d52776aa061b7fea6cd2f610d63b93b784b0a25e7903a928022d"

CONTRACT_SHA="1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b"

EXPECTED={
    "atlas_knowledge.py":"66330ddb06dbf82b90326eef494ae8b095265d8167f5eddadb873d0820a96ca7",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"77d1e0041b4300478073c9cf4166108f9640d9f41699fab6b2810d3034880291",
    "web/index.html":"0e2d434248152d0af42bf75010b7952c8a9ae3df7c82537d6c44a3ceb5e243f8",
    "web/style.css":"c911a608b6cea11be76b19c5b256420fc15e530e26459850d9cbdadf107e7509"
}

JS=r'''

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

'''

CSS=r'''

/* ATLAS TB150 UX-05 */

.ux05-folder{
    overflow-wrap:anywhere;
}

.ux05-item,.ux05-log,.ux05-archived{
    border:1px solid #d6ded5;
    border-radius:6px;
    padding:13px;
    margin:10px 0;
    background:#fffefa;
}

.ux05-item summary{
    cursor:pointer;
    font-weight:600;
}

.ux05-notes{
    padding:12px;
    margin:12px 0;
    border-left:3px solid #ab763b;
    background:#f4f4ee;
}

.ux05-notes p{
    white-space:pre-wrap;
}

.ux05-note-input{
    display:block;
    width:100%;
    max-width:100%;
    padding:9px;
    font:inherit;
    border:1px solid #52645d;
    background:#fffefa;
    border-radius:5px;
}

.ux05-folder pre{
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    font-size:12px;
}

.ux05-folder button{
    margin:6px 4px 6px 0;
}

.ux05-folder :focus-visible{
    outline:3px solid #ab763b;
    outline-offset:3px;
}

.ux05-item[data-active=false]{
    background:#f4f4ee;
}

'''

def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlasux04_standalone.py'

    baseline=json.loads(

        (ROOT/'qa'/'atlasux04_manifest.json')

        .read_text(encoding='utf-8')
    )

    assert baseline['version']=='TB150-UX04'

    assert baseline['source_hashes']==EXPECTED

    assert baseline['design_contract_sha256']==CONTRACT_SHA

    spec=importlib.util.spec_from_file_location(

        'atlasux04_permanent',path
    )

    old=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(old)

    q03b,chain,q43,q,b03b=old.load_qa()

    return old,q03b,chain,q43,q,b03b,baseline


def protected(q43,manifest):

    for name,digest in manifest[
        'database_hashes'
    ].items():

        assert q43.file_sha(
            ROOT/'data'/name
        )==digest,name


def regression_tests(chain,b03b,baseline):

    q03a,q02,q01,modules,b02,b03a=chain

    tests=q03a.regression_tests(
        q01,modules,b02
    )

    for i,r in enumerate(
        b03a['real_canvas_tests']
    ):

        tests['ux03a_'+str(i)]=dict(
            r['parameters'],
            mode='ux03_context'
        )

    for i,r in enumerate(
        b03b['system_tests']
    ):

        tests['ux03b_'+str(i)]=r['parameters']

    for i,r in enumerate(
        baseline['desk_tests']
    ):

        tests['ux04_'+str(i)]=r['parameters']

    return tests


def replace_regex(s,pattern,replacement):

    s,n=re.subn(
        pattern,
        lambda m:replacement,
        s
    )

    assert n==1,(pattern,n)

    return s


# UX05 ATOMIC NAVIGATION HOTFIX 03
def atomic_store(section,q43):

    a=section.index('function update(p){')

    b=section.index('return {',a)

    update=section[a:b]

    update=q43.once(

        update,

        'function update(p){',

        'function update(p,restoreSelection=false){'
    )

    update=q43.once(

        update,

        'if([',

        'if(!restoreSelection && ['
    )

    section=section[:a]+update+section[b:]

    return q43.once(

        section,

        'claim:id=>update({',

        """restoreClaim:(p,id)=>{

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

        claim:id=>update({"""
    )


def patch_js(source,q43):

    start=source.index('const AGUX=(()=>{')

    end=source.index('const AG40=(()=>{',start)

    section=source[start:end]
    section=atomic_store(section,q43)

    section=q43.once(

        section,

        ' function inspect(d){',

        JS+'\n function inspect(d){'
    )

    section=replace_regex(

        section,

        r"inspector\.append\(\s*E\('small','Claim ID: '\+r\.id\)\s*\);",

        """inspector.append(

            E('small','Claim ID: '+r.id),

            B(

                'Αποθήκευση ισχυρισμού στον φάκελο',

                ()=>ux05PinClaim(d,r,s),

                'ux05-pin-claim'
            )
        );"""
    )

    section=replace_regex(

        section,

        r"if\(s\.page==='folder'\)\{[\s\S]*?(?=const p=s\.page==='directory'\?)",

        """if(s.page==='folder'){

            await ux05Folder(s,token);

            return;
        }

        """
    )

    section=replace_regex(

        section,

        r"(?<=')\s*,\s*\(\)=>move\(\{\s*page:'folder',\s*offset:0\s*\}\)\s*\)",

        """,()=>move({

            page:'folder',

            offset:0

        }),'ux05-folder-entry')"""
    )

    section=replace_regex(

        section,

        r"\(\)=>\{\s*pinRaw\(\s*d\.node,s\.raw,s\.raw\.definition\s*\);\s*status\.textContent\s*=\s*'Η αναφορά αποθηκεύτηκε '\s*\+\s*'στον υπάρχοντα φάκελο\.';\s*\}",

        """async()=>{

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
        }"""
    )

    section=q43.once(

        section,

        'open,entry,init,store,state:S.get',

        """open,entry,init,store,state:S.get,

        folderSnapshot:world=>ux05Journal.snapshot(world),

        folderExport:ux05Export,

        folderTestStore:ux05Store"""
    )

    return source[:start]+section+source[end:]


def prepare_browser(old,q03b,chain,q):

    old.prepare_browser(q03b,chain,q)

    previous=q.qa_namespace['run_browser']

    def runux05(c):

        previous(c)

        print('=== TB150 UX-05 BROWSER QA ===')

        assert c.ev("""
        (async()=>{

            const db=AGUX.folderTestStore(
                'atlas.ux05.qa.'+crypto.randomUUID()
            );

            const item={world:'historical',test:true};

            const w='historical';

            await Promise.all([
                db.pin(w,'a',item),
                db.pin(w,'a',item)
            ]);

            let s=await db.snapshot(w);

            if(s.events.length!==1)return false;

            await db.note(w,'a','first');
            await db.note(w,'a','second');

            s=await db.snapshot(w);

            if(s.pins[0].notes[1].previous!==2)
                return false;

            await db.active(w,'a',false);

            await db.pin(w,'a',item,true);

            s=await db.snapshot(w);

            if(s.pins[0].active||s.events.length!==4)
                return false;

            await db.active(w,'a',true);

            if(!(await db.snapshot(w)).pins[0].active)
                return false;

            if((await db.snapshot('synthetic')).pins.length)
                return false;

            try{

                await db.pin('synthetic','a',item);

                return false;

            }catch(e){

                if(e.message!=='World mismatch')
                    throw e;
            }

            return true;
        })()
        """)

        print('TRANSACTIONAL CONCURRENT DEDUP: PASS')
        print('NOTE REVISION CHAIN: PASS')
        print('ARCHIVE AND RESTORE: PASS')
        print('IMPORT DOES NOT RESURRECT ARCHIVED PINS: PASS')
        print('WORLD STORAGE ISOLATION: PASS')

        c.ev(

            "(async()=>{await AGUX.open({id:"+

            json.dumps(NIBID)+

            "});return true})()"
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'",

            'RESEARCH FOLDER ENTITY'
        )

        q.click(
            c,'.ux01-modes [data-mode=profile]'
        )

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().mode==='profile'",

            'PROFILE FOR CLAIM PIN'
        )

        q.click(c,'.ux01-claim')

        q.wait(

            c,

            "!!document.querySelector('.ux05-pin-claim')",

            'CLAIM PIN CONTROL'
        )

        selected=c.ev('AGUX.state().selected')

        assert selected

        q.click(c,'.ux05-pin-claim')

        q.wait(

            c,

            "document.querySelector('.ux01-status')"

            ".innerText.includes('αποθηκεύτηκε')",

            'TRANSACTIONAL CLAIM PIN'
        )

        c.ev("""

            (async()=>{

                const before=await AGUX.folderSnapshot(
                    'historical'
                );

                const b=document.querySelector(
                    '.ux05-pin-claim'
                );

                b.click();

                return before.events.length;
            })()

        """)

        q.click(c,'.ux05-folder-entry')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.ux05-folder')",

            'PERSISTENT RESEARCH FOLDER'
        )

        snapshot=c.ev(

            "AGUX.folderSnapshot('historical')"
        )

        pins=[

            p for p in snapshot['pins']

            if p['item']['kind']=='claim'

            and p['item']['record']['id']==selected
        ]

        assert len(pins)==1

        assert pins[0]['active']

        assert any(

            p['item']['kind']=='raw'

            for p in snapshot['pins']
        )

        assert len([

            e for e in snapshot['events']

            if e['op']=='pin'

            and e['key']==pins[0]['key']

        ])==1

        print('REAL CLAIM AND RAW EVIDENCE FOLDER: PASS')

        assert c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.ux05-item[data-kind=claim]'
                );

                e.open=true;

                e.querySelector(
                    '.ux05-note-input'
                ).value='QA researcher note revision 1';

                e.querySelector(
                    '.ux05-note-save'
                ).click();

                return true;
            })()

        """)

        q.wait(

            c,

            "document.querySelector("

            "'.ux05-item[data-kind=claim]')"

            "?.dataset.notes==='1'",

            'REAL FIRST NOTE'
        )

        c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.ux05-item[data-kind=claim]'
                );

                e.open=true;

                e.querySelector(
                    '.ux05-note-input'
                ).value='QA researcher note revision 2';

                e.querySelector(
                    '.ux05-note-save'
                ).click();

                return true;
            })()

        """)

        q.wait(

            c,

            "document.querySelector("

            "'.ux05-item[data-kind=claim]')"

            "?.dataset.notes==='2'",

            'REAL SECOND NOTE'
        )

        c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.ux05-item[data-kind=claim]'
                );

                e.open=true;

                e.querySelector(
                    '.ux05-remove'
                ).click();

                return true;
            })()

        """)

        q.wait(

            c,

            "!!document.querySelector("

            "'.ux05-item[data-kind=claim][data-active=false]')",

            'ARCHIVED REAL CLAIM'
        )

        c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.ux05-item[data-kind=claim]'
                );

                e.closest('.ux05-archived').open=true;

                e.open=true;

                e.querySelector(
                    '.ux05-restore'
                ).click();

                return true;
            })()

        """)

        q.wait(

            c,

            "!!document.querySelector("

            "'.ux05-item[data-kind=claim][data-active=true]')",

            'RESTORED REAL CLAIM'
        )

        assert c.ev("""

            (async()=>{

                const x=await AGUX.folderExport('historical');

                const bytes=new TextEncoder().encode(
                    JSON.stringify(x.payload)
                );

                const digest=await crypto.subtle.digest(
                    'SHA-256',bytes
                );

                const hex=Array.from(
                    new Uint8Array(digest),
                    v=>v.toString(16).padStart(2,'0')
                ).join('');

                return x.sha256===hex
                    &&x.payload.folder.events.length>0;
            })()

        """)

        print('HASHED RESEARCH EXPORT: PASS')

        snapshot=c.ev(
            "AGUX.folderSnapshot('historical')"
        )

        c.ev("""

            (()=>{

                const e=document.querySelector(
                    '.ux05-item[data-kind=claim]'
                );

                e.open=true;

                e.querySelector(
                    '.ux05-reopen'
                ).click();

                return true;
            })()

        """)

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&AGUX.state().selected==="

            +json.dumps(selected),

            'REOPEN EXACT SAVED CLAIM'
        )

        assert selected in c.ev(

            "document.querySelector("

            "'.ux01-inspector').innerText"
        )

        q.click(c,'.ux01-back')

        q.wait(

            c,

            "document.querySelector('.ux01')"

            "?.dataset.ready==='true'"

            "&&!!document.querySelector('.ux05-folder')",

            'BACK TO RESEARCH FOLDER'
        )

        assert c.ev(

            "AGUX.folderSnapshot('historical')"

        )==snapshot

        print('NAVIGATION DOES NOT UNDO FOLDER WRITES: PASS')

        c.call(

            'Page.navigate',

            {'url':q.BASE+'?ux05reload=1'}
        )

        q.wait(

            c,

            "document.readyState==='complete'"

            "&&typeof AGUX!=='undefined'",

            'RELOAD PERSISTENT FOLDER'
        )

        assert c.ev(

            "AGUX.folderSnapshot('historical')"

        )==snapshot

        print('FOLDER PERSISTENCE AFTER RELOAD: PASS')

        assert not c.errors,c.errors

        assert not [

            x for x in c.responses

            if x['status']>=400

        ],c.responses

        print('TB150 UX-05 BROWSER QA: PASS')

    q.qa_namespace['run_browser']=runux05


def verify_only():

    old,q03b,chain,q43,q,b03b,baseline=load_qa()

    manifest=json.loads(

        (ROOT/'qa'/'atlasux05_manifest.json')

        .read_text(encoding='utf-8')
    )

    for name,digest in manifest['source_hashes'].items():

        assert sha((ROOT/name).read_bytes())==digest

    protected(q43,manifest)

    prepare_browser(old,q03b,chain,q)

    q.browser_qa()

    print('STANDALONE UX-05 QA: PASS')


def main():

    print('=== ATLAS TB150 UX-05 RESEARCH FOLDER ===')

    old,q03b,chain,q43,q,b03b,baseline=load_qa()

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

        chain,b03b,baseline
    )

    before={

        name:q.get(p)

        for name,p in tests.items()
    }

    for i,r in enumerate(
        baseline['desk_tests']
    ):

        d=before['ux04_'+str(i)]

        digest=(

            d['desk']['fingerprint']

            if 'desk' in d

            else d['fingerprint']
        )

        assert digest==r['fingerprint']

    print('CERTIFIED UX-04 BASELINE: PASS')

    js=patch_js(

        originals['web/app.js'].decode('utf-8-sig'),

        q43
    )

    css=originals[
        'web/style.css'
    ].decode('utf-8-sig')+CSS

    new={

        'web/app.js':js.encode('utf-8'),

        'web/style.css':css.encode('utf-8')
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

    candidate=backup/'candidateux05.js'

    candidate.write_bytes(new['web/app.js'])

    node=shutil.which('node')

    assert node

    subprocess.run(

        [node,'--check',str(candidate)],

        check=True
    )

    candidate.unlink()

    print('COMPLETE JAVASCRIPT SYNTAX: PASS')

    permanent=ROOT/'qa'/'atlasux05_standalone.py'

    manifest_path=ROOT/'qa'/'atlasux05_manifest.json'

    assert not permanent.exists()
    assert not manifest_path.exists()

    written=[]
    qa_written=[]

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        protected(q43,baseline)

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert q.server_identity()==server

        for name,blob in new.items():

            q.atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print(

                'WRITE PASS:',

                name,len(blob),sha(blob)
            )

        # Only static files change. The existing server
        # reads them from disk on each request.

        for name,route in routes.items():

            assert q.fetch(route)==new.get(

                name,originals[name]
            )

        assert q.server_identity()==server

        print('STATIC LIVE UPDATE: PASS')

        print('SERVER RESTART REQUIRED: NO')

        regression()

        prepare_browser(old,q03b,chain,q)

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

            version='TB150-UX05',

            engine_baseline='4.5F',

            design_contract_sha256=CONTRACT_SHA,

            source_hashes={

                name:sha((ROOT/name).read_bytes())

                for name in EXPECTED
            },

            database_hashes=baseline['database_hashes'],

            folder_storage='IndexedDB',

            transactional_folder=True,

            append_only_journal=True,

            claim_pins=True,

            raw_pins=True,

            legacy_raw_import=True,

            legacy_storage_preserved=True,

            revision_history=True,

            archive_restore=True,

            world_scoped_storage=True,

            persistent_after_reload=True,

            hashed_reference_export=True,

            complete_source_bytes_export=False,

            evidence_graph_full=False,

            historical_verification=False,

            human_ux_validation=False,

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

        print('PERMANENT UX-05 QA:',permanent)

        print('RESEARCH FOLDER MANIFEST: PASS')

    except BaseException:

        protected(q43,baseline)

        for name in written:

            assert (ROOT/name).read_bytes()==new[name],(

                'Concurrent source modification'
            )

        for name in reversed(written):

            q.atomic_write(

                ROOT/name,originals[name]
            )

        for path in qa_written:

            path.unlink()

        for name,route in routes.items():

            assert q.fetch(route)==originals[name]

        print('CERTIFIED UX-04 RESTORED: PASS')

        raise

    print('TB150 UX-05: CERTIFIED')

    print('TRANSACTIONAL INDEXEDDB FOLDER: ENABLED')
    print('PERSISTENT CLAIM PINS: ENABLED')
    print('PERSISTENT RAW EVIDENCE PINS: ENABLED')
    print('EXISTING RAW NOTEBOOK MIGRATION: ENABLED')
    print('APPEND-ONLY RESEARCH JOURNAL: ENABLED')
    print('RESEARCH NOTE REVISIONS: ENABLED')
    print('ARCHIVE / RESTORE: ENABLED')
    print('WORLD-SCOPED STORAGE: ENABLED')
    print('EXACT CLAIM CONTEXT RESTORATION: ENABLED')
    print('HASHED RESEARCH REFERENCE EXPORT: ENABLED')
    print('PERSISTENCE AFTER RELOAD: ENABLED')
    print('NAVIGATION DOES NOT UNDO PINS: ENABLED')
    print('AUTOMATIC CLAIM CREATION: DISABLED')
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