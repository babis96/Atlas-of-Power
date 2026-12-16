from pathlib import Path
from datetime import datetime
from contextlib import closing
import os,sys,re,json,sqlite3,hashlib,base64
import shutil,subprocess,tempfile,time,math
import importlib,importlib.util,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

sys.path.insert(0,str(ROOT))

EXPECTED={
    "atlas_knowledge.py":"e0ed71179f4e2fe87fd518457757adf441274063b3f48fa6247b92f174004a8a",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"37047d208db48e14d80486bc46b699b54700c5065eb86d5c2ff38f6932094f9b",
    "web/index.html":"199e6991aa7049c2204f897dff989744242ccf80389a270b552e48fc0ca463b1",
    "web/style.css":"156d77f7ce6f16068064afea7bb253cb25ab72312c4a779f1487d50bb1774c32"
}

NIBID=(
    "src:18c309cb39f8d52776aa061b7fea6cd2f"
    "610d63b93b784b0a25e7903a928022d"
)

INDEX_DB='atlas_evidence_text_44.sqlite'

EXTENSION='\n\n# ATLAS 4.4A EVIDENCE INDEXING\n\nfrom pathlib import Path\nfrom contextlib import closing\nimport base64,hashlib,json,sqlite3,re,math\n\n_read43_indexing=read\n\nE44_DB=\'atlas_evidence_text_44.sqlite\'\n\nE44_SCHEMA=\'\'\'\nCREATE TABLE pdf(\n    sha256 TEXT PRIMARY KEY,\n    pages INTEGER NOT NULL,\n    parser TEXT NOT NULL\n);\n\nCREATE TABLE pdf_page(\n    sha256 TEXT NOT NULL REFERENCES pdf(sha256),\n    page INTEGER NOT NULL,\n    body TEXT NOT NULL,\n    body_hash TEXT NOT NULL,\n    geometry TEXT NOT NULL,\n    png BLOB NOT NULL,\n    png_hash TEXT NOT NULL,\n    width INTEGER NOT NULL,\n    height INTEGER NOT NULL,\n    PRIMARY KEY(sha256,page)\n);\n\nCREATE VIRTUAL TABLE pdf_fts USING fts5(\n    sha256 UNINDEXED,\n    page UNINDEXED,\n    body,\n    tokenize=\'unicode61 remove_diacritics 2\'\n);\n\nCREATE TABLE meta(\n    key TEXT PRIMARY KEY,\n    value TEXT NOT NULL\n);\n\'\'\'\n\ndef e44_hash(b):\n\n    return hashlib.sha256(b).hexdigest()\n\n\ndef e44_add(c,blob,digest,parser):\n\n    assert e44_hash(blob)==digest\n\n    with parser.open(\n        stream=blob,filetype=\'pdf\'\n    ) as doc:\n\n        assert doc.is_pdf\n        assert not doc.needs_pass\n        assert 1<=doc.page_count<=500\n\n        c.execute(\n            \'INSERT INTO pdf VALUES(?,?,?)\',\n            (\n                digest,\n                doc.page_count,\n                str(parser.VersionBind)\n            )\n        )\n\n        for p in doc:\n\n            body=p.get_text(\n                \'text\',sort=False\n            )\n\n            words=p.get_text(\n                \'words\',sort=False\n            )\n\n            assert len(body)<=500000\n            assert len(words)<=30000\n\n            rect=p.rect\n\n            assert 0<rect.width<100000\n            assert 0<rect.height<100000\n\n            scale=min(\n                1.5,\n                1100/max(\n                    rect.width,\n                    rect.height\n                )\n            )\n\n            matrix=parser.Matrix(\n                scale,scale\n            )\n\n            pix=p.get_pixmap(\n                matrix=matrix,\n                alpha=False,\n                annots=False\n            )\n\n            png=pix.tobytes(\'png\')\n\n            assert pix.width<=1102\n            assert pix.height<=1102\n            assert len(png)<=5*1024*1024\n\n            entries=[]\n\n            for w in words:\n\n                box=list(w[:4])\n\n                assert all(\n                    math.isfinite(x)\n                    for x in box\n                )\n\n                transformed=(\n                    parser.Rect(box)\n                    *p.rotation_matrix\n                    *matrix\n                )\n\n                normalized=[\n                    (transformed.x0-pix.x)/pix.width,\n                    (transformed.y0-pix.y)/pix.height,\n                    (transformed.x1-pix.x)/pix.width,\n                    (transformed.y1-pix.y)/pix.height\n                ]\n\n                assert all(\n                    math.isfinite(x)\n                    for x in normalized\n                )\n\n                entries.append([\n                    *box,\n                    str(w[4]),\n                    *map(int,w[5:8]),\n                    normalized\n                ])\n\n            geometry=json.dumps(\n                dict(\n                    coordinate_space=\n                        \'unrotated_mupdf_points\',\n                    rotation=p.rotation,\n                    cropbox=list(p.cropbox),\n                    mediabox=list(p.mediabox),\n                    rotation_matrix=list(\n                        p.rotation_matrix\n                    ),\n                    render_scale=scale,\n                    words=entries\n                ),\n                ensure_ascii=False,\n                allow_nan=False\n            )\n\n            c.execute(\'\'\'\n                INSERT INTO pdf_page\n                VALUES(?,?,?,?,?,?,?,?,?)\n            \'\'\',(\n                digest,\n                p.number+1,\n                body,\n                e44_hash(body.encode(\'utf-8\')),\n                geometry,\n                png,\n                e44_hash(png),\n                pix.width,\n                pix.height\n            ))\n\n            c.execute(\n                \'INSERT INTO pdf_fts VALUES(?,?,?)\',\n                (\n                    digest,\n                    p.number+1,\n                    body\n                )\n            )\n\n\ndef e44_search(c,p):\n\n    q=p.get(\'q\',\'\').strip()\n\n    if (\n        not 1<=len(q)<=120\n        or not any(\n            x.isalnum() for x in q\n        )\n    ):\n\n        raise ValueError(\n            \'Enter a search phrase\'\n        )\n\n    term=\'"\'+q.replace(\'"\',\'""\')+\'"\'\n\n    offset=max(\n        0,int(p.get(\'offset\',0))\n    )\n\n    total=c.execute(\'\'\'\n        SELECT count(*)\n        FROM pdf_fts\n        WHERE pdf_fts MATCH ?\n    \'\'\',(term,)).fetchone()[0]\n\n    rows=c.execute("""\n        SELECT\n            sha256,page,\n            snippet(\n                pdf_fts,2,\'[\',\']\',\' ... \',24\n            ) AS snippet\n        FROM pdf_fts\n        WHERE pdf_fts MATCH ?\n        ORDER BY\n            bm25(pdf_fts),sha256,page\n        LIMIT 25 OFFSET ?\n    """,(term,offset)).fetchall()\n\n    return dict(\n        total=total,\n        rows=[\n            dict(zip(\n                (\'sha256\',\'page\',\'snippet\'),\n                r\n            ))\n            for r in rows\n        ],\n        query=q,\n        certified=False\n    )\n\n\ndef e44_page(c,p):\n\n    digest=p.get(\'sha256\',\'\')\n\n    page=int(p.get(\'page\',\'0\'))\n\n    if (\n        not re.fullmatch(\n            \'[a-f0-9]{64}\',digest\n        )\n        or not 1<=page<=500\n    ):\n\n        raise ValueError(\n            \'Invalid page request\'\n        )\n\n    c.row_factory=sqlite3.Row\n\n    r=c.execute(\'\'\'\n        SELECT *\n        FROM pdf_page\n        WHERE sha256=? AND page=?\n    \'\'\',(digest,page)).fetchone()\n\n    if r is None:\n\n        raise ValueError(\n            \'Page not indexed\'\n        )\n\n    d=dict(r)\n\n    png=d.pop(\'png\')\n\n    assert e44_hash(png)==d[\'png_hash\']\n\n    assert e44_hash(\n        d[\'body\'].encode(\'utf-8\')\n    )==d[\'body_hash\']\n\n    d[\'png_b64\']=base64.b64encode(\n        png\n    ).decode(\'ascii\')\n\n    d[\'geometry\']=json.loads(\n        d[\'geometry\']\n    )\n\n    d[\'page_count\']=c.execute(\n        \'SELECT pages FROM pdf WHERE sha256=?\',\n        (digest,)\n    ).fetchone()[0]\n\n    d[\'certified\']=False\n\n    return d\n\n\ndef e44_stats(c):\n\n    c.row_factory=sqlite3.Row\n\n    result={\n        \'method\':\'4.4A\',\n\n        \'documents\':[\n            dict(r)\n            for r in c.execute(\n                \'SELECT * FROM pdf ORDER BY sha256\'\n            )\n        ],\n\n        \'metadata\':{\n            r[0]:json.loads(r[1])\n            for r in c.execute(\n                \'SELECT key,value FROM meta\'\n            )\n        },\n\n        \'historical_verification\':False,\n\n        \'certified_spatial_anchors\':0\n    }\n\n    pages=0\n    text_pages=0\n    words=0\n    characters=0\n    image_bytes=0\n\n    for body,geometry,size in c.execute(\'\'\'\n        SELECT body,geometry,length(png)\n        FROM pdf_page\n    \'\'\'):\n\n        pages+=1\n\n        text_pages+=bool(body.strip())\n\n        characters+=len(body)\n\n        image_bytes+=size\n\n        words+=len(\n            json.loads(geometry)[\'words\']\n        )\n\n    result.update(\n\n        page_count=pages,\n\n        text_pages=text_pages,\n\n        no_text_pages=pages-text_pages,\n\n        words=words,\n\n        characters=characters,\n\n        rendered_image_bytes=image_bytes\n    )\n\n    return result\n\n\ndef e44_verify(c):\n\n    assert c.execute(\n        \'PRAGMA integrity_check\'\n    ).fetchone()[0]==\'ok\'\n\n    assert not list(\n        c.execute(\n            \'PRAGMA foreign_key_check\'\n        )\n    )\n\n    for digest,n in c.execute(\n        \'SELECT sha256,pages FROM pdf\'\n    ):\n\n        pages=[\n            x[0]\n            for x in c.execute(\'\'\'\n                SELECT page\n                FROM pdf_page\n                WHERE sha256=?\n                ORDER BY page\n            \'\'\',(digest,))\n        ]\n\n        assert pages==list(range(1,n+1))\n\n    assert c.execute(\n        \'SELECT count(*) FROM pdf_page\'\n    ).fetchone()[0]==c.execute(\n        \'SELECT count(*) FROM pdf_fts\'\n    ).fetchone()[0]\n\n    assert c.execute(\'\'\'\n        SELECT count(*)\n        FROM pdf_page p\n        LEFT JOIN pdf_fts f\n            ON p.sha256=f.sha256\n            AND p.page=f.page\n        WHERE f.sha256 IS NULL\n        OR p.body<>f.body\n    \'\'\').fetchone()[0]==0\n\n    for body,bhash,geometry,png,phash in c.execute(\'\'\'\n        SELECT\n            body,body_hash,geometry,png,png_hash\n        FROM pdf_page\n    \'\'\'):\n\n        assert e44_hash(\n            body.encode(\'utf-8\')\n        )==bhash\n\n        assert e44_hash(png)==phash\n\n        assert png.startswith(\n            b\'\\x89PNG\\r\\n\\x1a\\n\'\n        )\n\n        assert json.loads(geometry)[\n            \'coordinate_space\'\n        ]==\'unrotated_mupdf_points\'\n\n\ndef read(data,p):\n\n    mode=p.get(\'mode\')\n\n    if mode not in (\n        \'evidence_text_stats\',\n        \'evidence_text_search\',\n        \'evidence_text_page\'\n    ):\n\n        return _read43_indexing(data,p)\n\n    import atlas_ownership as ownership\n\n    with closing(\n        ownership.readonly(\n            Path(data)/E44_DB\n        )\n    ) as c:\n\n        if mode==\'evidence_text_stats\':\n\n            return e44_stats(c)\n\n        if mode==\'evidence_text_search\':\n\n            return e44_search(c,p)\n\n        return e44_page(c,p)\n\n'

JS="\n\n/* ATLAS 4.4A EVIDENCE INDEX */\n\nconst AG44=(()=>{\n\n const E=(tag,text=null,cls='')=>{\n\n    const e=document.createElement(tag);\n\n    if(text!==null)\n        e.textContent=String(text);\n\n    if(cls)e.className=cls;\n\n    return e;\n };\n\n function B(text,fn,cls=''){\n\n    const b=E('button',text,cls);\n\n    b.type='button';\n\n    b.onclick=()=>Promise.resolve()\n        .then(fn).catch(err);\n\n    return b;\n }\n\n const req=p=>api(\n    'knowledge?'+new URLSearchParams(p)\n );\n\n let current=null;\n\n async function open(digest,page){\n\n    if(current?.open)\n        current.close();\n\n    const dialog=E(\n        'dialog',null,'a44-viewer'\n    );\n\n    current=dialog;\n\n    dialog.dataset.ready='false';\n\n    const header=E(\n        'div',null,'a43-header'\n    );\n\n    header.append(\n        E('h2','Ψηφιακή σελίδα πρωτογενούς πηγής'),\n        B('Κλείσιμο',\n            ()=>dialog.close(),\n            'a44-close')\n    );\n\n    const status=E('p','Ανάκτηση σελίδας…');\n\n    const body=E(\n        'div',null,'a44-body'\n    );\n\n    dialog.append(header,status,body);\n\n    dialog.addEventListener('close',()=>{\n\n        dialog.remove();\n\n        if(current===dialog)\n            current=null;\n    });\n\n    document.body.append(dialog);\n\n    dialog.showModal();\n\n    try{\n\n        const d=await req({\n\n            mode:'evidence_text_page',\n\n            sha256:digest,\n\n            page\n        });\n\n        if(!dialog.open)return;\n\n        if(\n            d.sha256!==digest\n            ||d.page!==Number(page)\n        )\n            throw Error('Ασυμφωνία ταυτότητας σελίδας.');\n\n        const bytes=Uint8Array.from(\n            atob(d.png_b64),\n            c=>c.charCodeAt(0)\n        );\n\n        const hash=await crypto.subtle.digest(\n            'SHA-256',bytes\n        );\n\n        const actual=[...new Uint8Array(hash)]\n            .map(x=>x.toString(16).padStart(2,'0'))\n            .join('');\n\n        if(actual!==d.png_hash)\n            throw Error('Αλλοιωμένη εικόνα σελίδας.');\n\n        if(!dialog.open)return;\n\n        const left=E('section');\n\n        const tools=E(\n            'div',null,'a43-tools'\n        );\n\n        const prev=B(\n            '←',\n            ()=>open(digest,d.page-1)\n        );\n\n        const next=B(\n            '→',\n            ()=>open(digest,d.page+1)\n        );\n\n        prev.disabled=d.page===1;\n\n        next.disabled=d.page===d.page_count;\n\n        tools.append(\n            prev,\n            E('strong',\n                `Σελίδα ${d.page} / ${d.page_count}`),\n            next\n        );\n\n        const sheet=E(\n            'div',null,'a44-sheet'\n        );\n\n        const img=E(\n            'canvas',null,'a44-image'\n        );\n\n        img.setAttribute('role','img');\n\n        img.setAttribute(\n            'aria-label',\n            'Αποδοσμένη σελίδα PDF'\n        );\n\n        const bitmap=await createImageBitmap(\n            new Blob(\n                [bytes],\n                {type:'image/png'}\n            )\n        );\n\n        try{\n\n            if(!dialog.open)return;\n\n            if(\n                bitmap.width!==d.width\n                ||bitmap.height!==d.height\n            ){\n\n                throw Error(\n                    'Ασυμφωνία διαστάσεων εικόνας.'\n                );\n            }\n\n            img.width=bitmap.width;\n\n            img.height=bitmap.height;\n\n            const ctx=img.getContext(\n                '2d',{alpha:false}\n            );\n\n            if(!ctx){\n\n                throw Error(\n                    'Canvas renderer unavailable'\n                );\n            }\n\n            ctx.drawImage(bitmap,0,0);\n\n            sheet.append(img);\n\n        }finally{\n\n            bitmap.close();\n        }\n\n        const right=E(\n            'section',null,'a44-text'\n        );\n\n        const word=E('input');\n\n        word.placeholder=\n            'Επισήμανση ακριβούς λέξης';\n\n        word.className='a44-word';\n\n        const result=E('p');\n\n        function highlight(){\n\n            for(const e of sheet.querySelectorAll(\n                '.a44-highlight'\n            ))\n                e.remove();\n\n            const q=word.value.trim()\n                .normalize('NFC')\n                .toLowerCase();\n\n            if(!q){\n\n                result.textContent='';\n                return;\n            }\n\n            let count=0;\n\n            for(const w of d.geometry.words){\n\n                if(\n                    w[4].normalize('NFC')\n                    .toLowerCase()!==q\n                )continue;\n\n                const r=w[8];\n\n                if(\n                    !Array.isArray(r)\n                    ||r.length!==4\n                    ||!r.every(Number.isFinite)\n                )continue;\n\n                const x=Math.max(0,r[0]);\n                const y=Math.max(0,r[1]);\n\n                const x1=Math.min(1,r[2]);\n                const y1=Math.min(1,r[3]);\n\n                if(x1<=x||y1<=y)\n                    continue;\n\n                const box=E(\n                    'span',null,'a44-highlight'\n                );\n\n                box.style.left=(x*100)+'%';\n                box.style.top=(y*100)+'%';\n\n                box.style.width=((x1-x)*100)+'%';\n                box.style.height=((y1-y)*100)+'%';\n\n                box.title=\n                    w[4]+' · '+w.slice(0,4).join(', ');\n\n                sheet.append(box);\n\n                count++;\n            }\n\n            result.textContent=\n                count+' γεωμετρικές αντιστοιχίσεις';\n\n            dialog.dataset.highlights=String(count);\n        }\n\n        word.oninput=highlight;\n\n        left.append(tools,sheet);\n\n        right.append(\n\n            E('h3','Εξαγόμενο κείμενο'),\n\n            E('p',\n                d.geometry.words.length+\n                ' καταχωρίσεις λέξεων'),\n\n            word,result,\n\n            E('pre',\n                d.body.trim()\n                ?d.body\n                :'Δεν υπάρχει εξαγόμενο επίπεδο κειμένου.'),\n\n            E('small',\n                'SHA-256 PDF: '+d.sha256),\n\n            E('small',\n                'SHA-256 κειμένου: '+d.body_hash),\n\n            E('small',\n                'SHA-256 εικόνας: '+d.png_hash),\n\n            E('p',\n                'Οι συντεταγμένες προέρχονται από τον parser. '+\n                'Η επισήμανση δεν αποτελεί πιστοποίηση '+\n                'ιστορικού ισχυρισμού.',\n                'a42-warning')\n        );\n\n        body.append(left,right);\n\n        dialog.dataset.sha256=d.sha256;\n\n        dialog.dataset.page=String(d.page);\n\n        dialog.dataset.imageVerified='true';\n\n        dialog.dataset.ready='true';\n\n        status.textContent=\n            'Η εικόνα αποκωδικοποιήθηκε και ελέγχθηκε.';\n\n    }catch(e){\n\n        if(dialog.open){\n\n            dialog.dataset.error=String(\n                e.message||e\n            );\n\n            status.textContent=\n                'Αδυναμία απόδοσης: '+\n\n                dialog.dataset.error;\n\n            console.error(\n                'Atlas evidence renderer:',\n                e\n            );\n        }\n    }\n }\n\n function mount(host){\n\n    const box=E(\n        'details',null,'a44-index'\n    );\n\n    box.append(\n        E('summary',\n            'Αναζήτηση μέσα στα πρωτογενή αρχεία')\n    );\n\n    const stats=E(\n        'div',null,'a44-stats'\n    );\n\n    const q=E('input');\n\n    q.className='a44-query';\n\n    q.placeholder='Λέξη ή ακριβής φράση';\n\n    q.maxLength=120;\n\n    const output=E(\n        'div',null,'a44-results'\n    );\n\n    let offset=0,ticket=0,loaded=false;\n\n    async function search(){\n\n        const t=++ticket;\n\n        box.dataset.searchReady='false';\n\n        output.replaceChildren(\n            E('p','Αναζήτηση…')\n        );\n\n        try{\n\n            const d=await req({\n\n                mode:'evidence_text_search',\n\n                q:q.value.trim(),\n\n                offset\n            });\n\n            if(t!==ticket||!box.isConnected)\n                return;\n\n            output.replaceChildren(\n                E('h4',\n                    d.total+' σελίδες αποτελεσμάτων')\n            );\n\n            for(const r of d.rows){\n\n                const card=E(\n                    'article',null,'a44-result'\n                );\n\n                card.append(\n\n                    E('strong',\n                        'Φυσική σελίδα '+r.page),\n\n                    E('p',r.snippet),\n\n                    E('small',\n                        'PDF: '+r.sha256),\n\n                    B('Προβολή σελίδας',\n                        ()=>open(\n                            r.sha256,r.page\n                        ),\n                        'a44-result-open')\n                );\n\n                output.append(card);\n            }\n\n            const prev=B('←',()=>{\n\n                offset=Math.max(0,offset-25);\n\n                return search();\n            });\n\n            const next=B('→',()=>{\n\n                offset+=25;\n\n                return search();\n            });\n\n            prev.disabled=offset===0;\n\n            next.disabled=offset+25>=d.total;\n\n            output.append(prev,next);\n\n            box.dataset.searchTotal=String(d.total);\n\n            box.dataset.searchReady='true';\n\n        }catch(e){\n\n            if(t===ticket)\n                output.replaceChildren(\n                    E('p',e.message)\n                );\n        }\n    }\n\n    const controls=E(\n        'div',null,'aq33-controls'\n    );\n\n    controls.append(\n\n        q,\n\n        B(\n            'Αναζήτηση',\n            ()=>{\n                offset=0;\n                return search();\n            },\n            'a44-search'\n        )\n    );\n\n    q.onkeydown=e=>{\n\n        if(e.key==='Enter'){\n\n            offset=0;\n\n            search();\n        }\n    };\n\n    box.append(\n        stats,controls,output\n    );\n\n    host.append(box);\n\n    async function load(){\n\n        try{\n\n            const d=await req({\n                mode:'evidence_text_stats'\n            });\n\n            if(!box.isConnected)return;\n\n            stats.replaceChildren(\n\n                E('p',\n\n                    d.documents.length+\n                    ' PDF · '+d.page_count+\n                    ' σελίδες · '+d.words+\n                    ' εξαγόμενες λέξεις'),\n\n                E('p',\n\n                    d.text_pages+\n                    ' σελίδες με κείμενο · '+\n                    d.no_text_pages+\n                    ' χωρίς εξαγόμενο κείμενο'),\n\n                E('p',\n\n                    'Η αναζήτηση καλύπτει μόνο '+\n                    'τα ήδη αναλυμένα αρχεία.',\n\n                    'a40-muted')\n            );\n\n            for(const r of d.documents){\n\n                const b=B(\n\n                    'Άνοιγμα PDF '+\n\n                    r.sha256.slice(0,12)+\n\n                    ' ('+r.pages+' σελίδες)',\n\n                    ()=>open(r.sha256,1),\n\n                    'a44-first'\n                );\n\n                b.dataset.sha256=r.sha256;\n\n                stats.append(b);\n            }\n\n            loaded=true;\n\n            box.dataset.ready='true';\n\n        }catch(e){\n\n            stats.replaceChildren(\n                E('p',e.message)\n            );\n        }\n    }\n\n    box.addEventListener('toggle',()=>{\n\n        if(box.open&&!loaded)\n            load();\n    });\n }\n\n return {mount,open};\n\n})();\n"

CSS=r'''

/* ATLAS 4.4A INDEX */

.a44-index{
    margin:16px 0;
    padding:16px;
    background:#f8fafb;
    border:1px solid #dce5eb;
    border-radius:9px;
}

.a44-index summary{
    cursor:pointer;
    font-weight:700;
}

.a44-result{
    display:grid;
    gap:8px;
    padding:14px;
    margin:10px 0;
    background:white;
    border:1px solid #dce5eb;
    border-radius:8px;
    overflow-wrap:anywhere;
}

.a44-viewer{
    width:min(1500px,96vw);
    max-width:96vw;
    max-height:94vh;
    overflow:auto;
    padding:20px;
    box-sizing:border-box;
    background:white;
    color:#193849;
    border:1px solid #cbd9e1;
    border-radius:14px;
}

.a44-viewer::backdrop{
    background:rgba(20,40,52,.65);
}

.a44-body{
    display:grid;
    grid-template-columns:
        minmax(0,1.3fr) minmax(260px,1fr);
    gap:22px;
}

.a44-sheet{
    position:relative;
    margin-top:12px;
    border:1px solid #cbd9e1;
    background:white;
}

.a44-image{
    width:100%;
    height:auto;
    display:block;
}

.a44-highlight{
    position:absolute;
    background:rgba(255,209,45,.4);
    outline:1px solid #c99b16;
    pointer-events:none;
}

.a44-text{
    min-width:0;
    overflow-wrap:anywhere;
}

.a44-text pre{
    white-space:pre-wrap;
    max-height:60vh;
    overflow:auto;
    padding:14px;
    font-size:13px;
    background:#f3f6f8;
}

.a44-text small{
    display:block;
    margin:8px 0;
}

@media(max-width:850px){

    .a44-body{
        grid-template-columns:minmax(0,1fr);
    }
}
'''

def sha(blob):

    return hashlib.sha256(blob).hexdigest()


def load_qa():

    path=ROOT/'qa'/'atlas43_standalone.py'

    manifest=json.loads(
        (ROOT/'qa'/'atlas43_manifest.json')
        .read_text(encoding='utf-8')
    )

    assert manifest['version']=='4.3.0'

    assert manifest['source_hashes']==EXPECTED

    spec=importlib.util.spec_from_file_location(
        'atlas43_permanent_qa',path
    )

    q43=importlib.util.module_from_spec(spec)

    spec.loader.exec_module(q43)

    q42,q,_=q43.load_qa()

    print('PERMANENT 4.3 QA: VERIFIED')

    return q43,q42,q,manifest


def parser_module():

    vendor=ROOT/'qa'/'vendor_pymupdf_44'

    if vendor.exists():

        sys.path.insert(0,str(vendor))

    try:

        import pymupdf

        print(
            'EXISTING PDF PARSER:',
            pymupdf.VersionBind
        )

        return pymupdf

    except ImportError:

        pass

    assert not vendor.exists(),(
        'Incomplete isolated parser directory'
    )

    vendor.mkdir(parents=True)

    try:

        subprocess.run(
            [
                sys.executable,
                '-m','pip',
                '--isolated',
                '--disable-pip-version-check',
                'install',
                '--index-url',
                'https://pypi.org/simple',
                '--no-input',
                '--no-deps',
                '--only-binary=:all:',
                '--timeout','20',
                '--retries','1',
                '--target',str(vendor),
                'PyMuPDF==1.26.7'
            ],
            check=True,
            timeout=180
        )

    except BaseException:

        shutil.rmtree(
            vendor,ignore_errors=True
        )

        raise

    sys.path.insert(0,str(vendor))

    importlib.invalidate_caches()

    import pymupdf

    assert pymupdf.VersionBind=='1.26.7'

    assert vendor.resolve() in (
        Path(pymupdf.__file__).resolve().parents
    )

    print('ISOLATED PDF PARSER INSTALL: PASS')

    return pymupdf


def synthetic_qa(k,parser):

    with parser.open() as doc:

        page=doc.new_page()

        page.insert_text(
            (50,50),
            'National Bank of Greece'
        )

        page.set_rotation(90)

        doc.new_page()

        blob=doc.tobytes()

    with closing(
        sqlite3.connect(':memory:')
    ) as c:

        c.execute('PRAGMA foreign_keys=ON')

        c.executescript(k.E44_SCHEMA)

        digest=sha(blob)

        k.e44_add(
            c,blob,digest,parser
        )

        k.e44_verify(c)

        assert k.e44_search(
            c,{'q':'National Bank'}
        )['total']==1

        assert k.e44_search(
            c,{'q':'nonexistent'}
        )['total']==0

        d=k.e44_page(c,{
            'sha256':digest,
            'page':'1'
        })

        assert d['geometry']['rotation']==90

        assert d['geometry']['words'][0][4]=='National'

        bounds=d['geometry']['words'][0][8]

        assert (
            0<=bounds[0]<bounds[2]<=1
            and 0<=bounds[1]<bounds[3]<=1
        )

        assert sha(
            base64.b64decode(
                d['png_b64']
            )
        )==d['png_hash']

        assert not d['certified']

        empty=k.e44_page(c,{
            'sha256':digest,
            'page':'2'
        })

        assert not empty['body'].strip()

        assert not empty['geometry']['words']

        try:

            k.e44_page(c,{
                'sha256':digest,
                'page':'3'
            })

        except ValueError:

            pass

        else:

            raise AssertionError(
                'Out-of-range page accepted'
            )

    print('PDF EXTRACTION AND GEOMETRY CORE: PASS')


def build_index(k,q43,parser,data,candidate):

    started=time.perf_counter()

    with closing(
        q43.readonly(
            data/'atlas_evidence_42.sqlite'
        )
    ) as evidence:

        versions=evidence.execute('''
            SELECT DISTINCT sha256,bytes,path
            FROM version
            ORDER BY sha256
        ''').fetchall()

        assert len(versions)==2

        with closing(
            sqlite3.connect(candidate)
        ) as c:

            c.execute('PRAGMA foreign_keys=ON')

            c.executescript(k.E44_SCHEMA)

            managed=(
                data/'evidence42'/'objects'
            ).resolve()

            for digest,size,path in versions:

                file=(ROOT/path).resolve()

                assert file.parent==managed

                assert file.name==digest+'.pdf'

                assert 0<size<=30*1024*1024

                blob=file.read_bytes()

                assert len(blob)==size

                assert sha(blob)==digest

                k.e44_add(
                    c,blob,digest,parser
                )

                n=c.execute(
                    'SELECT pages FROM pdf WHERE sha256=?',
                    (digest,)
                ).fetchone()[0]

                print(
                    'REAL PDF PARSED:',
                    digest,n,'pages'
                )

                image_bytes=c.execute(
                    'SELECT sum(length(png)) FROM pdf_page'
                ).fetchone()[0]

                assert image_bytes<=150*1024*1024

            page_counts=dict(
                c.execute(
                    'SELECT sha256,pages FROM pdf'
                )
            )

            linked={}

            for cid,page,digest,state in evidence.execute('''
                SELECT
                    a.claim_id,
                    a.physical_page,
                    v.sha256,
                    a.state
                FROM anchor a
                JOIN version v
                    ON v.document_id=a.document_id
            '''):

                if state=='conflicting_page_references':

                    result='conflicting'

                elif page is None:

                    result='unknown_page'

                elif 1<=page<=page_counts[digest]:

                    result='page_exists'

                else:

                    result='page_out_of_range'

                linked.setdefault(
                    cid,set()
                ).add(result)

            coverage={}

            for statuses in linked.values():

                label=(
                    next(iter(statuses))
                    if len(statuses)==1
                    else 'version_disagreement'
                )

                coverage[label]=coverage.get(
                    label,0
                )+1

            metadata={

                'anchor_page_coverage':coverage,

                'linked_claims':len(linked),

                'source_versions':[
                    dict(
                        sha256=digest,
                        bytes=size,
                        path=path
                    )
                    for digest,size,path in versions
                ],

                'evidence_index_sha256':
                    q43.file_sha(
                        data/'atlas_evidence_42.sqlite'
                    ),

                'ocr_performed':False,

                'reading_order_verified':False,

                'geometry_certified':False
            }

            c.executemany(
                'INSERT INTO meta VALUES(?,?)',
                [
                    (
                        key,
                        json.dumps(
                            val,ensure_ascii=False
                        )
                    )
                    for key,val in metadata.items()
                ]
            )

            c.commit()

            k.e44_verify(c)

            stats=k.e44_stats(c)

            assert stats['page_count']>0

            assert stats['metadata'][
                'linked_claims'
            ]==125

            assert sum(
                coverage.values()
            )==125

            assert len(
                stats['documents']
            )==2

            print(
                'REAL PDF INDEX:',
                json.dumps(
                    stats,ensure_ascii=False
                )
            )

            print(
                'REAL PAGE REFERENCE COVERAGE:',
                json.dumps(coverage)
            )

            sample=None

            for body, in c.execute(
                'SELECT body FROM pdf_page'
            ):

                for term in re.findall(
                    r'[^\W_]{4,}',body
                )[:20]:

                    found=k.e44_search(
                        c,{'q':term}
                    )

                    if found['total']:

                        sample=term
                        break

                if sample:
                    break

            if sample:

                timings=[]

                for _ in range(10):

                    t=time.perf_counter()

                    d=k.e44_search(
                        c,{'q':sample}
                    )

                    timings.append(
                        (time.perf_counter()-t)*1000
                    )

                    assert d['total']>0

                print(
                    'REAL FULLTEXT QUERY:',
                    sample,d['total']
                )

                print(
                    'MEAN LOCAL SEARCH MS:',
                    round(
                        sum(timings)/len(timings),
                        3
                    )
                )

            else:

                print(
                    'TEXT LIMITATION: '
                    'NO SEARCHABLE TEXT FOUND'
                )

    print(
        'INDEX BUILD SECONDS:',
        round(
            time.perf_counter()-started,3
        )
    )

    return stats,sample


def prepare_browser(q43,q42,q,stats,sample):

    q43.prepare_browser(q42,q)

    previous=q.qa_namespace['run_browser']

    def run44(c):

        previous(c)

        print(
            '=== ATLAS 4.4A INDEX BROWSER QA ==='
        )

        q.wait(
            c,
            "!!document.querySelector('.a44-index')",
            'FULLTEXT WORKSPACE'
        )

        q.click(c,'.a44-index > summary')

        q.wait(
            c,
            "document.querySelector('.a44-index')"
            "?.dataset.ready==='true'",
            'REAL INDEX STATISTICS'
        )

        assert c.ev(
            "document.querySelectorAll("
            "'.a44-first').length"
        )==len(stats['documents'])

        if sample:

            c.ev(
                "document.querySelector("
                "'.a44-query').value="+
                json.dumps(sample)
            )

            q.click(c,'.a44-search')

            expected=q.get({
                'mode':'evidence_text_search',
                'q':sample
            })

            q.wait(
                c,
                "document.querySelector('.a44-index')"
                "?.dataset.searchReady==='true'"
                "&&Number(document.querySelector("
                "'.a44-index').dataset.searchTotal)==="+
                str(expected['total']),
                'REAL FULLTEXT SEARCH RESULTS'
            )

            q.click(
                c,'.a44-result-open'
            )

        else:

            q.click(c,'.a44-first')

        try:

            q.wait(
                c,
                "!!document.querySelector("
                "'.a44-viewer[data-ready=true]')",
                'RENDERED PRIMARY SOURCE PAGE'
            )

        except Exception:

            print(
                'VIEWER FAILURE DETAILS:',
                c.ev(
                    "JSON.stringify({"
                    "viewer:document.querySelector("
                    "'.a44-viewer')?.innerText,"
                    "error:document.querySelector("
                    "'.a44-viewer')?.dataset.error,"
                    "notice:document.querySelector("
                    "'#notice')?.innerText"
                    "})"
                )
            )

            print(
                'BROWSER ERRORS:',
                json.dumps(c.errors,default=str)
            )

            print(
                'API RESPONSES:',
                json.dumps(c.responses,default=str)
            )

            raise

        digest=c.ev(
            "document.querySelector("
            "'.a44-viewer').dataset.sha256"
        )

        page=c.ev(
            "document.querySelector("
            "'.a44-viewer').dataset.page"
        )

        d=q.get({
            'mode':'evidence_text_page',
            'sha256':digest,
            'page':page
        })

        assert c.ev(
            "document.querySelector("
            "'.a44-image').width"
        )==d['width']

        assert c.ev(
            "document.querySelector("
            "'.a44-image').height"
        )==d['height']

        assert c.ev(
            "document.querySelector("
            "'.a44-viewer').dataset.imageVerified"
        )=='true'

        print('ACTUAL IMAGE DECODE: PASS')

        print('BROWSER IMAGE HASH: PASS')

        parser=parser_module()

        png=base64.b64decode(
            d['png_b64'],
            validate=True
        )

        assert sha(png)==d['png_hash']

        pix=parser.Pixmap(png)

        assert pix.width==d['width']

        assert pix.height==d['height']

        assert pix.n==3

        assert not pix.alpha

        samples=pix.samples

        expected=bytearray(
            b'\xff'
        )*(pix.width*pix.height*4)

        expected[0::4]=samples[0::3]

        expected[1::4]=samples[1::3]

        expected[2::4]=samples[2::3]

        expected_pixel_hash=sha(expected)

        browser_pixel_hash=c.ev("""
            (async()=>{

                const canvas=document.querySelector(
                    '.a44-image'
                );

                const ctx=canvas.getContext('2d');

                const pixels=ctx.getImageData(
                    0,0,
                    canvas.width,
                    canvas.height
                ).data;

                const digest=await crypto.subtle.digest(
                    'SHA-256',pixels
                );

                return [...new Uint8Array(digest)]

                    .map(
                        x=>x.toString(16).padStart(2,'0')
                    )

                    .join('');

            })()
        """)

        assert (
            browser_pixel_hash==expected_pixel_hash
        ),(
            'Decoded Canvas pixels differ from source PNG',
            expected_pixel_hash,
            browser_pixel_hash
        )

        print(
            'REAL BROWSER PIXEL SHA256:',
            browser_pixel_hash
        )

        print(
            'EXACT SOURCE PNG TO CANVAS PIXEL MATCH: PASS'
        )

        screenshot=c.call(
            'Page.captureScreenshot',
            {'format':'png'}
        )

        screenshot_path=ROOT/'runtime-logs'/(
            'atlas44_actual_evidence_'+
            datetime.now().strftime(
                '%Y%m%d_%H%M%S_%f'
            )+'.png'
        )

        screenshot_path.write_bytes(
            base64.b64decode(screenshot['data'])
        )

        print(
            'ACTUAL EVIDENCE VIEWER SCREENSHOT:',
            screenshot_path
        )


        assert not d['certified']

        candidates=[
            w for w in d['geometry']['words']
            if w[4].strip()
            and w[8][0]<1
            and w[8][1]<1
            and w[8][2]>0
            and w[8][3]>0
            and w[8][2]>w[8][0]
            and w[8][3]>w[8][1]
        ]

        if candidates:

            word=candidates[0][4]

            c.ev(
                "(()=>{const e=document.querySelector("
                "'.a44-word');e.value="+
                json.dumps(word)+
                ";e.dispatchEvent(new Event('input'));"
                "return true})()"
            )

            assert c.ev(
                "document.querySelectorAll("
                "'.a44-highlight').length"
            )>0

            print('REAL WORD GEOMETRY OVERLAY: PASS')

        else:

            print(
                'WORD OVERLAY: '
                'NO ELIGIBLE WORDS ON TEST PAGE'
            )

        q.click(c,'.a44-close')

        q.wait(
            c,
            "!document.querySelector('.a44-viewer')",
            'INDEX VIEWER CLOSE'
        )

        assert not c.errors

        assert not [
            x for x in c.responses
            if x['status']>=400
        ]

        print('ATLAS 4.4A BROWSER QA: PASS')

    q.qa_namespace['run_browser']=run44


def verify_only():

    import atlas_knowledge as k

    q43,q42,q,manifest=load_qa()

    with closing(
        q43.readonly(ROOT/'data'/INDEX_DB)
    ) as c:

        k.e44_verify(c)

        stats=k.e44_stats(c)

    assert q.get({
        'mode':'evidence_text_stats'
    })==stats

    prepare_browser(
        q43,q42,q,stats,None
    )

    q.browser_qa()

    print('STANDALONE ATLAS 4.4A QA: PASS')


def main():

    print(
        '=== ATLAS 4.4A EVIDENCE INDEXING ==='
    )

    import atlas_knowledge as oldk

    q43,q42,q,manifest=load_qa()

    server=q.server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,name

        originals[name]=blob

        print('BASELINE PASS:',name)

    routes={

        'web/app.js':'/app.js',

        'web/index.html':'/',

        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert q.fetch(route)==originals[name]

    data=ROOT/'data'

    protected={

        data/name:digest

        for name,digest in manifest[
            'protected_databases'
        ].items()
    }

    def check_protected():

        for path,digest in protected.items():

            assert q43.file_sha(path)==digest,path.name

    check_protected()

    with closing(
        q43.readonly(data/oldk.E42_DB)
    ) as c:

        q42.verify_versions(c)

    tests=dict(q.TESTS)

    tests.update(

        ontology={
            'mode':'ontology_projection',
            'id':NIBID
        },

        evidence_stats={
            'mode':'evidence_stats'
        },

        evidence_index={
            'mode':'evidence_index',
            'id':NIBID
        }
    )

    before={
        name:q.get(p)
        for name,p in tests.items()
    }

    assert before['stats']['entities']==8402

    assert sum(
        before['stats']['claims'].values()
    )==16287

    assert before['evidence_stats'][
        'counts'
    ]['version']==2

    print('CERTIFIED 4.3 BASELINE: PASS')

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas44_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(
        compile(
            knowledge,
            'atlas44_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    parser=parser_module()

    synthetic_qa(k,parser)

    index=data/INDEX_DB

    assert not index.exists()

    candidate=data/(
        'atlas44_candidate_'+
        datetime.now().strftime(
            '%Y%m%d_%H%M%S_%f'
        )+'.sqlite'
    )

    permanent=ROOT/'qa'/'atlas44_standalone.py'

    manifest_path=ROOT/'qa'/'atlas44_manifest.json'

    assert not permanent.exists()
    assert not manifest_path.exists()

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

    print('VERIFIED APPLICATION BACKUP:',backup)

    written=[]
    qa_written=[]
    installed=False
    stopped=False
    process=None

    def regression():

        for name,p in tests.items():

            assert q.get(p)==before[name],name

            print('ENGINE REGRESSION PASS:',name)

    try:

        stats,sample=build_index(
            k,q43,parser,data,candidate
        )

        with closing(
            q43.readonly(candidate)
        ) as c:

            k.e44_verify(c)

            assert k.e44_stats(c)==stats

        index_hash=q43.file_sha(candidate)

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

            'if(home)AG43.notebook(panel);',

            'if(home){\n'
            '        AG43.notebook(panel);\n'
            '        AG44.mount(panel);\n'
            '    }'
        )

        js=q43.once(

            js,

            '                    version.append(viewer);',

            """                    version.append(viewer);

                    if(r.physical_page){

                        version.append(B(

                            'Αναλυμένη εικόνα σελίδας',

                            ()=>AG44.open(
                                v.sha256,
                                r.physical_page
                            )
                        ));
                    }"""
        )

        html=q43.once(

            originals['web/index.html']
            .decode('utf-8-sig'),

            'Research workstation / Evidence Laboratory 4.3',

            'Research workstation / Evidence Index 4.4A'
        )

        css=originals[
            'web/style.css'
        ].decode('utf-8-sig')+CSS

        new={

            'atlas_knowledge.py':
                knowledge.encode('utf-8'),

            'web/app.js':
                js.encode('utf-8'),

            'web/index.html':
                html.encode('utf-8'),

            'web/style.css':
                css.encode('utf-8')
        }

        check=backup/'candidate44.js'

        check.write_bytes(new['web/app.js'])

        node=shutil.which('node')

        assert node

        subprocess.run(
            [node,'--check',str(check)],
            check=True
        )

        check.unlink()

        print('COMPLETE JAVASCRIPT SYNTAX: PASS')

        check_protected()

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
            check=True,
            timeout=30
        )

        stopped=True

        q.wait_port_free()

        assert not index.exists()

        os.replace(candidate,index)

        installed=True

        assert q43.file_sha(index)==index_hash

        print('ATOMIC FULLTEXT INDEX INSTALL: PASS')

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

            assert q.fetch(route)==new[name]

        assert q.get({
            'mode':'evidence_text_stats'
        })==stats

        print('LIVE/OFFLINE INDEX STATISTICS: PASS')

        for doc in stats['documents']:

            params={
                'mode':'evidence_text_page',
                'sha256':doc['sha256'],
                'page':'1'
            }

            assert q.get(params)==k.read(
                data,params
            )

        print('LIVE/OFFLINE PAGE CONTENT: PASS')

        regression()

        prepare_browser(
            q43,q42,q,stats,sample
        )

        q.browser_qa()

        regression()

        check_protected()

        assert q43.file_sha(index)==index_hash

        with closing(
            q43.readonly(index)
        ) as c:

            k.e44_verify(c)

        with closing(
            q43.readonly(data/oldk.E42_DB)
        ) as c:

            q42.verify_versions(c)

        for name,blob in new.items():

            assert (ROOT/name).read_bytes()==blob

        assert (
            ROOT/'atlas.py'
        ).read_bytes()==originals['atlas.py']

        q.atomic_write(
            permanent,
            Path(__file__).read_bytes()
        )

        qa_written.append(permanent)

        report={

            'version':'4.4A',

            'index_database':INDEX_DB,

            'index_sha256':index_hash,

            'stats':stats,

            'parser':str(parser.VersionBind),

            'source_hashes':{

                name:sha(
                    (ROOT/name).read_bytes()
                )

                for name in EXPECTED
            },

            'protected_databases':{

                path.name:digest

                for path,digest in protected.items()
            },

            'certified_spatial_anchors':0,

            'historical_verification':False,

            'ocr_performed':False
        }

        q.atomic_write(
            manifest_path,
            json.dumps(
                report,
                ensure_ascii=False,
                indent=2
            ).encode('utf-8')
        )

        qa_written.append(manifest_path)

        print('PERMANENT 4.4A QA:',permanent)

        print('PERMANENT INDEX MANIFEST: PASS')

    except BaseException:

        check_protected()

        if installed:

            assert q43.file_sha(index)==index_hash,(
                'Rollback refused: index changed'
            )

        if any(
            (ROOT/name).read_bytes()!=new[name]
            for name in written
        ):

            raise RuntimeError(
                'Rollback refused: concurrent source change'
            )

        if (
            process is not None
            and process.poll() is None
        ):

            process.terminate()

            process.wait(timeout=20)

        for name in reversed(written):

            q.atomic_write(
                ROOT/name,originals[name]
            )

        if installed:

            index.unlink()

        for path in qa_written:

            path.unlink()

        if stopped:

            q.wait_port_free()

            restored=q.start_server(
                server['ExecutablePath']
            )

            q.ready(restored)

            assert q.get(
                tests['integrated']
            )==before['integrated']

            print('CERTIFIED ATLAS 4.3 RESTORED: PASS')

        raise

    finally:

        if candidate.exists():

            candidate.unlink()

    print('ATLAS 4.4A: CERTIFIED')

    print('REAL INDEXED PAGES:',stats['page_count'])

    print('TEXT PAGES:',stats['text_pages'])

    print('NO TEXT PAGES:',stats['no_text_pages'])

    print('EXTRACTED WORDS:',stats['words'])

    print('FULLTEXT FTS5 SEARCH: ENABLED')

    print('VERSION-BOUND PAGE INDEX: ENABLED')

    print('GEOMETRIC WORD EXTRACTION: ENABLED')

    print('RASTER PAGE DELIVERY: ENABLED')

    print('WORD LOCATION OVERLAY: ENABLED')

    print('PROTECTED DATABASE WRITES: 0')

    print('CERTIFIED SPATIAL ANCHORS: 0')

    print('OCR: NOT PERFORMED')

    print('ADDITIONAL SOURCE DOWNLOADS: 0')

    print('PAID API CALLS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()