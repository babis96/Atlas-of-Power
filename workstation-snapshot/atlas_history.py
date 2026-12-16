"""Derived chronology. Rebuild locally with python atlas_history.py."""
import datetime
import json
import re
import sqlite3

DATE = re.compile(r'(?<!\d)(?:([12]\d{3})-(\d{1,2})-(\d{1,2})|(\d{1,2})[./](\d{1,2})[./]([12]\d{3}))(?!\d)')
GREECE = re.compile(r'\b(?:Greece|Greeks?|Grecian|Hellenic|Athens|Thessaloniki|Salonika|Piraeus|Crete|Aegean)\b',re.I)


def references(text):
    seen=set()
    for m in DATE.finditer(text):
        y,mo,d,a,b,z=m.groups()
        try:
            date=datetime.date(int(y or z),int(mo or b),int(d or a))
        except ValueError:
            continue
        if date not in seen:
            seen.add(date)
            yield date,text[max(0,m.start()-85):m.end()+100]


def passages(text):
    end=0
    for m in GREECE.finditer(text):
        if m.start()<end:
            continue
        start=max(0,m.start()-160)
        end=min(len(text),m.end()+285)
        yield m.start(),text[start:end]


def build(root):
    path=root/'chronology.sqlite'
    tmp=root/'chronology.build.sqlite'
    src=sqlite3.connect((root/'atlas.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    dst=sqlite3.connect(tmp)
    try:
        dst.executescript("""
        DROP TABLE IF EXISTS entries;
        CREATE TABLE entries(pk INTEGER,yr INTEGER,kind TEXT,category TEXT,stamp TEXT,excerpt TEXT,pos INTEGER);
        """)
        src.execute('BEGIN')
        dst.execute('DROP TABLE IF EXISTS snapshot')
        dst.execute('CREATE TABLE snapshot(id TEXT,updated TEXT,object_sha TEXT,actual INTEGER)')
        dst.executemany('INSERT INTO snapshot VALUES(?,?,?,?)',src.execute('SELECT id,updated,object_sha,actual FROM collections'))
        put='INSERT INTO entries VALUES(?,?,?,?,?,?,?)'
        for pk,yr,k,c in src.execute('SELECT pk,year,kind,collection FROM records NOT INDEXED'):
            dst.execute(put,(pk,yr,k,'base',None,None,None))
            if c.startswith('frus:'):
                text=src.execute('SELECT detail FROM records WHERE pk=?',(pk,)).fetchone()[0]
                for pos,excerpt in passages(text):
                    dst.execute(put,(pk,yr,k,'frus',None,excerpt,pos))
            elif yr is None and k in ('press','archive_metadata'):
                text,raw=src.execute('SELECT detail,payload FROM records WHERE pk=?',(pk,)).fetchone()
                if k=='archive_metadata':
                    fields=json.loads(raw).get('fields') or {}
                    text=' | '.join(str(v) for key in ('date','description') for v in fields.get(key,[]))
                catalog=re.match(r'Χρονολογία καταλόγου \(όχι ημερομηνία σελίδας\): (\d{4})\b',text)
                if catalog:
                    dst.execute(put,(pk,int(catalog[1]),k,'catalog',None,text[:100],None))
                    continue
                dates=list(references(text))
                for date,excerpt in dates:
                    dst.execute(put,(pk,date.year,k,'multiple' if len(dates)>1 else 'mention',str(date),excerpt,None))
        dst.execute('CREATE INDEX by_year ON entries(yr,category,kind,pk)')
        dst.execute('CREATE INDEX by_category ON entries(category,yr,kind,pk)')
        print(dst.execute('SELECT category,count(*),count(distinct pk) FROM entries GROUP BY category').fetchall(),flush=True)
        dst.commit()
    finally:
        dst.close()
        src.close()
    tmp.replace(path)


if __name__=='__main__':
    import atlas
    build(atlas.DATA)


def attach(c,root):
    path=root/'chronology.sqlite'
    if not path.exists():
        raise ValueError('Δημιούργησε ευρετήριο με python atlas_history.py')
    c.execute('ATTACH DATABASE ? AS hist',(str(path),))
    c.execute('BEGIN')
    if list(c.execute('SELECT * FROM hist.snapshot ORDER BY id')) != list(c.execute(
            'SELECT id,updated,object_sha,actual FROM collections ORDER BY id')):
        raise ValueError('Οι συλλογές άλλαξαν. Εκτέλεσε python atlas_history.py')


def browse(c,root,p):
    attach(c,root)
    year=int(p.get('year') or 1967) or None
    category=p.get('category','base')
    kind=p.get('kind','')
    offset=max(0,int(p.get('offset',0)))
    counts=[dict(r) for r in c.execute("""SELECT category,kind,count(*) n
        FROM hist.entries WHERE yr IS ? GROUP BY category,kind""",(year,))]
    years=[dict(r) for r in c.execute("""SELECT yr,count(*) n FROM hist.entries
        WHERE category=? GROUP BY yr ORDER BY yr DESC""",(category,))]
    clause=' AND e.kind=?' if kind else ''
    args=[year,category]+([kind] if kind else [])+[offset]
    rows=c.execute("""SELECT e.*,r.label,r.collection,r.source,r.end_year,r.status,
         substr(r.detail,1,650) detail FROM hist.entries e CROSS JOIN records r ON r.pk=e.pk
         WHERE e.yr IS ? AND e.category=?"""+clause+"""
         ORDER BY e.kind,e.pk LIMIT 31 OFFSET ?""",args)
    result=[dict(r) for r in rows]
    return dict(counts=counts,years=years,rows=result[:30],more=len(result)>30)
