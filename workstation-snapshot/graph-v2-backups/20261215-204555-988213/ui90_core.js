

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

