"""Offline candidate discovery. Never promotes candidates to canonical entities."""
import argparse, hashlib, json, re, sqlite3, unicodedata
from pathlib import Path

def norm(s):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c)).split())

TOKEN=r'[Α-ΩΆΈΉΊΌΎΏA-Z][α-ωάέήίόύώϊϋΐΰa-z]+'
PATTERNS=[('organization',re.compile(r'(?:Τράπεζα|Εταιρεία|Σύλλογος|Οργανισμός|Bank|Company)\s+(?:(?:των|της|του|of)\s+)?'+TOKEN+r'(?:\s+'+TOKEN+r'){0,3}')),('person',re.compile(r'(?<!\w)(?:κ\.|κ\.κ\.|πρόεδρος|διευθυντής|Mr\.|Dr\.)\s+('+TOKEN+r'\s+'+TOKEN+r')(?!\w)',re.I))]

def extract(text):
    from historical import discover
    seen=set()
    for hit in discover(text):
        key=(hit['kind'],hit['start'],hit['end'])
        if key not in seen:
            seen.add(key)
            yield hit['kind'],hit['surface'],hit['start'],hit['end']
    for kind,pattern in PATTERNS:
        for m in pattern.finditer(text):
            group=1 if kind=='person' else 0
            a,b=m.span(group)
            if any(a<y and b>x for _,x,y in seen): continue
            seen.add((kind,a,b))
            yield kind,m.group(group),a,b

SCHEMA='''CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, source TEXT NOT NULL, family TEXT NOT NULL, digest TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mentions(doc TEXT REFERENCES documents(id), start INTEGER, end INTEGER, kind TEXT, surface TEXT, name_key TEXT, PRIMARY KEY(doc,start,end,kind));
CREATE TABLE IF NOT EXISTS document_dates(doc TEXT PRIMARY KEY REFERENCES documents(id), active_year INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS mention_key ON mentions(kind,name_key);'''

def ingest(db, record):
    body=record['text']; source=record['source']; family=record['family']
    if not source.strip() or not family.strip(): raise ValueError('source and family required')
    digest=hashlib.sha256(body.encode()).hexdigest()
    doc=hashlib.sha256(json.dumps([source,family,digest],ensure_ascii=False).encode()).hexdigest()
    with db:
        db.execute('INSERT OR IGNORE INTO documents VALUES(?,?,?,?,?)',(doc,source,family,digest,body))
        year=record.get('active_year')
        if year is not None:
            if type(year) is not int or not 1<=year<=2100: raise ValueError('invalid active_year')
            previous=db.execute('SELECT active_year FROM document_dates WHERE doc=?',(doc,)).fetchone()
            if previous and previous[0]!=year: raise ValueError('conflicting document year')
            db.execute('INSERT OR IGNORE INTO document_dates VALUES(?,?)',(doc,year))
        db.executemany('INSERT OR IGNORE INTO mentions VALUES(?,?,?,?,?,?)',((doc,a,b,k,s,norm(s)) for k,s,a,b in extract(body)))

def candidates(db):
    rows=db.execute('SELECT m.kind,m.name_key,m.surface,m.doc,m.start,m.end,d.source,d.family,d.digest,t.active_year FROM mentions m JOIN documents d ON d.id=m.doc LEFT JOIN document_dates t ON t.doc=d.id ORDER BY m.kind,m.name_key,m.doc,m.start')
    groups={}
    for k,key,s,doc,a,b,source,family,digest,year in rows:
        g=groups.setdefault((k,key),{'kind':k,'name_key':key,'status':'candidate_unresolved','evidence':[]})
        g['evidence'].append(dict(surface=s,document=doc,start=a,end=b,source=source,family=family,digest=digest,active_year=year))
    for g in groups.values():
        families=set(); digests=set()
        for e in g['evidence']:
            if e['family'] not in families and e['digest'] not in digests:
                families.add(e['family']); digests.add(e['digest'])
        g['distinct_support_lower_bound']=len(families)
        years=sorted({e['active_year'] for e in g['evidence'] if e['active_year'] is not None})
        g['observed_years']=years
        g['temporal_review_required']=g['kind']=='person' and bool(years) and years[-1]-years[0]>100
        g['identity_verified']=False
        yield g

def main():
    p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('database'); p.add_argument('output'); a=p.parse_args()
    db=sqlite3.connect(a.database); db.execute('PRAGMA foreign_keys=ON'); db.executescript(SCHEMA)
    with open(a.input,encoding='utf-8') as f:
        for line in f:
            if line.strip(): ingest(db,json.loads(line))
    with open(a.output,'w',encoding='utf-8') as f:
        for g in candidates(db): f.write(json.dumps(g,ensure_ascii=False)+'\n')
    print(json.dumps({'documents':db.execute('SELECT count(*) FROM documents').fetchone()[0],'mentions':db.execute('SELECT count(*) FROM mentions').fetchone()[0],'candidate_groups':sum(1 for _ in candidates(db))}))
if __name__=='__main__': main()
