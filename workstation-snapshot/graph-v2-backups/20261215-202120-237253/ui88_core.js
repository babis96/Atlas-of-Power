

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

