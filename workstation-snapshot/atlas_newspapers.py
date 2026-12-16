"""Local research index. Input JSONL fields: id, issue_uri, item_iiif_url, text, mean_ocr."""
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
import atlas

KEY='press_europeana_greek_issues_094'
SOURCE='https://huggingface.co/datasets/biglam/europeana_newspapers'
ARCHIVE='https://download.europeana.eu/newspapers/fulltext/edm/9200300.zip'


def verified(text,meta):
    return bool(text and text.strip() and len(text)==meta['ocr_characters'] and
                hashlib.sha256(text.encode()).hexdigest()==meta['ocr_sha256'])


def build(root,input_path):
    src=sqlite3.connect((root/'atlas.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    sha=src.execute('SELECT object_sha FROM collections WHERE id=?',('master:'+KEY,)).fetchone()[0]
    raw=(root/'objects'/sha[:2]/sha).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('catalogue hash')
    items=json.loads(raw)['items']
    wanted={p['id']:(i,p) for i in items for p in i['pages']}
    tmp=root/'newspapers.build.sqlite'
    c=sqlite3.connect(tmp)
    try:
        c.executescript("""
        DROP TABLE IF EXISTS pages;
        DROP TABLE IF EXISTS words;
        DROP TABLE IF EXISTS snapshot;
        CREATE TABLE snapshot(sha TEXT);
        CREATE TABLE pages(id INTEGER PRIMARY KEY,issue TEXT,n INTEGER,stamp TEXT,year INTEGER,
          title TEXT,body TEXT,source TEXT,image TEXT,sha TEXT,confidence REAL,UNIQUE(issue,n));
        CREATE VIRTUAL TABLE words USING fts5(body);
        """)
        c.execute('INSERT INTO snapshot VALUES(?)',(sha,))
        with open(input_path,encoding='utf8') as f:
            for line in f:
                pid,url,image,text,conf=json.loads(line)
                if pid not in wanted:continue
                item,meta=wanted[pid]
                if url!=item['url'] or not verified(text,meta):continue
                page=int(pid.rsplit('$',1)[1])
                stamp=item['date_as_catalogued']
                image=(image or '').replace('http://','https://')
                rid=c.execute('INSERT INTO pages(issue,n,stamp,year,title,body,source,image,sha,confidence) VALUES(?,?,?,?,?,?,?,?,?,?)',
                  (item['id'],page,stamp,int(stamp[:4]),item['title_el'],text,pid,image,meta['ocr_sha256'],conf)).lastrowid
                c.execute('INSERT INTO words(rowid,body) VALUES(?,?)',(rid,atlas.fold(text)))
        c.execute('CREATE INDEX by_stamp ON pages(year,stamp,issue,n)')
        n=c.execute('SELECT count(*) FROM pages').fetchone()[0]
        print('expected',len(wanted),'verified',n,flush=True)
        if n!=sum(bool(p['ocr_sha256']) for i,p in wanted.values()):raise ValueError('incomplete')
        c.commit()
    finally:
        src.close()
        c.close()
    tmp.replace(root/'newspapers.sqlite')


if __name__=='__main__':build(atlas.DATA,sys.argv[1])

def browse(c,root,p):
    path=root/'newspapers.sqlite'
    if not path.exists():raise ValueError('Δεν έχει δημιουργηθεί ευρετήριο Τύπου')
    c.execute('ATTACH DATABASE ? AS news',(str(path),))
    if not c.execute("SELECT 1 FROM news.snapshot JOIN collections ON sha=object_sha WHERE id=?",('master:'+KEY,)).fetchone():
        raise ValueError('Ο κατάλογος άλλαξε. Χρειάζεται επανέλεγχος.')
    if p.get('id'):
        row=c.execute('SELECT id,issue,n,stamp,title,body,sha,confidence FROM news.pages WHERE id=?',(int(p['id']),)).fetchone()
        if not row:raise ValueError('Άγνωστη σελίδα')
        d=dict(row)
        d['pages']=[dict(x) for x in c.execute('SELECT n,id FROM news.pages WHERE issue=? ORDER BY n',(row['issue'],))]
        r=c.execute('SELECT pk,source FROM records WHERE collection=? AND source_id=?',('master:'+KEY,KEY+':'+row['issue'])).fetchone()
        d.update(pk=r['pk'],url=r['source'],dataset=SOURCE)
        if (root/'press.sqlite').exists():
            c.execute('ATTACH DATABASE ? AS edm',(str(root/'press.sqlite'),))
            o=c.execute('SELECT image,body FROM edm.ocr WHERE issue=? AND n=? AND expected=?',(row['issue'],row['n'],row['sha'])).fetchone()
            if o:
                d.update(archive=ARCHIVE,original=o['body'],sameLetters=''.join(o['body'].split())==''.join(row['body'].split()))
                if o['image'].startswith('https://iiif.onb.ac.at/'):d['scan']=o['image']
        from atlas_press_history import readings
        d['stories']=[s for s in readings(c,issue=d['issue']) if any(r['id']==d['id'] for r in s['paperPages'])]
        return d
    offset=max(0,int(p.get('offset',0)))
    q=atlas.fold(p.get('q','').strip()[:150])
    terms=re.findall(r'[^\W_]+',q)
    if q and not terms:raise ValueError('Χρειάζεται λέξη ή αριθμός')
    clauses=[]
    args=[]
    for field in ('year','title'):
        if p.get(field):
            clauses.append('p.'+field+'=?')
            args.append(p[field])
    join=''
    excerpt='substr(p.body,1,190)'
    if terms:
        join=' JOIN news.words w ON w.rowid=p.id'
        clauses.append('w.body MATCH ?')
        args.append(' AND '.join('"'+term+'"*' for term in terms))
        excerpt="snippet(words,0,'[',']','…',30)"
    sql=' FROM news.pages p'+join+(' WHERE '+' AND '.join(clauses) if clauses else '')
    total,issues=c.execute('SELECT count(*),count(distinct p.issue)'+sql,args).fetchone()
    rows=c.execute('SELECT p.id,p.title,p.n,p.stamp,'+excerpt+' excerpt'+sql+' ORDER BY p.stamp,p.issue,p.n LIMIT 25 OFFSET ?',args+[offset])
    return dict(rows=[dict(r) for r in rows],total=total,issues=issues,
        years=[r[0] for r in c.execute('SELECT DISTINCT year FROM news.pages ORDER BY year')],
        titles=[r[0] for r in c.execute('SELECT DISTINCT title FROM news.pages ORDER BY title')])
