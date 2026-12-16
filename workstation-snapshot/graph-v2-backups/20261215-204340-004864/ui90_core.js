

/* ATLAS TB-090 WORKSPACE SHELL */

;(()=>{

    const memory=new WeakMap();

    let queued=false;



    /* WORKSPACE GRID HOTFIX 01 */

    function ensureGrid(d,b,i){

        let common=b.parentElement;

        while(common&&!common.contains(i))
            common=common.parentElement;

        const describe=e=>

            e?e.tagName+'.'+e.className:null;

        const fail=reason=>{

            d.dataset.ui90GridError=JSON.stringify({

                reason,

                bodyParent:describe(b.parentElement),

                inspectorParent:describe(i.parentElement),

                common:describe(common)
            });

            return null;
        };

        if(
            !common
            ||!d.contains(common)
            ||b.contains(i)
            ||i.contains(b)
        )return fail('unexpected nesting');

        function branch(node){

            let n=node;

            const wrappers=[];

            while(n.parentElement!==common){

                const p=n.parentElement;

                if(
                    !p
                    ||p.children.length!==1
                    ||p.children[0]!==n
                    ||[...p.childNodes].some(
                        x=>x.nodeType===3
                            &&x.textContent.trim()
                    )
                )return null;

                wrappers.push(p);

                n=p;
            }

            return {
                node:n,
                wrappers
            };
        }

        const a=branch(b);
        const z=branch(i);

        if(
            !a||!z||a.node===z.node
        )return fail('nontransparent branch');

        let grid=common;

        if(
            common===d
            ||common.children.length!==2
        ){

            if(
                a.node.nextElementSibling!==z.node
                &&z.node.nextElementSibling!==a.node
            )return fail('nonadjacent branches');

            grid=document.createElement('div');

            grid.className='ui90-split';

            const first=
                a.node.nextElementSibling===z.node
                    ?a.node:z.node;

            common.insertBefore(grid,first);

            // Move original live elements.
            // No cloning and no listener replacement.

            grid.append(a.node,z.node);
        }

        grid.classList.add('ui90-split');

        for(const w of [
            ...a.wrappers,
            ...z.wrappers
        ]){

            w.classList.add('ui90-transparent');
        }

        delete d.dataset.ui90GridError;

        if(!d.dataset.ui90GridTopology){

            d.dataset.ui90GridTopology=JSON.stringify({

                originalCommon:describe(common),

                originalBodyWrappers:
                    a.wrappers.map(describe),

                originalInspectorWrappers:
                    z.wrappers.map(describe),

                wrapped:grid!==common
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

