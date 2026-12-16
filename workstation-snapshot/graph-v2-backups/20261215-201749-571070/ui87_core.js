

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


/* ATLAS UI CHROME */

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

