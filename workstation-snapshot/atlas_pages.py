"""Build with pypdfium2 and Pillow. Serving needs only SQLite."""
import hashlib
import io
import re
import sqlite3
from pathlib import Path


def build(root):
    import pypdfium2 as pdf
    src=sqlite3.connect((root/'atlas.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    tmp=root/'pages.build.sqlite'
    dst=sqlite3.connect(tmp)
    try:
        dst.executescript("""
        DROP TABLE IF EXISTS pages;
        CREATE TABLE pages(sha TEXT,n INTEGER,body TEXT,image BLOB,PRIMARY KEY(sha,n));
        """)
        for sha, in src.execute('SELECT DISTINCT sha256 FROM library_documents'):
            raw=(root/'objects'/sha[:2]/sha).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=sha:
                raise ValueError('PDF checksum mismatch')
            doc=pdf.PdfDocument(raw)
            for i,page in enumerate(doc,1):
                tp=page.get_textpage()
                text=tp.get_text_bounded().replace('\r\n','\n').strip()
                out=io.BytesIO()
                bitmap=page.render(scale=min(2.5,2200/max(page.get_size())))
                bitmap.to_pil().convert('RGB').save(out,format='JPEG',quality=87)
                dst.execute('INSERT INTO pages VALUES(?,?,?,?)',(sha,i,text,out.getvalue()))
                bitmap.close()
                tp.close()
                page.close()
            print(sha[:8],len(doc),flush=True)
            doc.close()
        dst.commit()
    finally:
        dst.close()
        src.close()
    tmp.replace(root/'pages.sqlite')


def read(c,root,p,image=False):
    path=root/'pages.sqlite'
    if not path.exists():
        raise ValueError('Χρειάζεται εξαγωγή σελίδων PDF.')
    c.execute('ATTACH DATABASE ? AS pdf',(str(path),))
    docs=[dict(r) for r in c.execute("""SELECT l.id,l.source,l.title,l.rights,l.sha256,count(p.n) pages
        FROM library_documents l LEFT JOIN pdf.pages p ON p.sha=l.sha256 GROUP BY l.id ORDER BY l.id""")]
    doc=next((x for x in docs if x['id']==p.get('id')),None)
    page=int(p.get('page') or 0)
    if image or page:
        if not doc or not 1<=page<=doc['pages']:
            raise ValueError('Άγνωστη σελίδα')
        key=doc['sha256'],page
        if image:
            return c.execute('SELECT image FROM pdf.pages WHERE sha=? AND n=?',key).fetchone()[0]
        body=c.execute('SELECT body FROM pdf.pages WHERE sha=? AND n=?',key).fetchone()[0]
        refs=[dict(r) for r in c.execute("""SELECT pk,year,label,detail,source,source_id FROM records
            WHERE collection='pilot' AND source=? ORDER BY year,pk""",(doc['source']+'#page='+str(page),))]
        return dict(doc=doc,page=page,body=body,refs=refs)
    q=p.get('q','').strip()[:150]
    yr=int(p.get('year') or 0)
    hits=[]
    for d in docs:
        if p.get('id') and d!=doc:
            continue
        for n,text in c.execute('SELECT n,body FROM pdf.pages WHERE sha=? ORDER BY n',(d['sha256'],)):
            if yr and not re.search(r'(?<!\d)'+str(yr)+r'(?!\d)',text):
                continue
            flat=' '.join(text.split())
            start=flat.casefold().find(q.casefold())
            if start>=0:
                hits.append(dict(id=d['id'],page=n,excerpt=flat[max(0,start-85):start+180],short=len(text)<50))
    return dict(docs=docs,hits=hits)


if __name__=='__main__':
    import atlas
    build(atlas.DATA)
