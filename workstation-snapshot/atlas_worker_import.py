"""Import the verified NLG budget catalogue from Atlas Worker. Metadata only."""
import hashlib, html, json, re, sys
from pathlib import Path
import atlas, atlas_history

CID = 'worker:nlg:2104346'
BASE = 'https://digitalcollections.nlg.gr/nlg-repo/dl/el/'
REPORT = atlas.ROOT/'qa'/'worker-nlg-catalogue.json'
LINK = re.compile(r'<a href="/nlg-repo/dl/el/browse/(\d+)">([^<]+)</a>')
FIELDS = re.compile(r'<span [^>]*>([^<]+)</span>\s*<p>(.*?)</p>', re.S)


def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>', '', s)).split())


def parse(report, cache):
    rows, objects = {}, []
    candidates = {x['id']: x for x in report['candidates']}
    if [p['start'] for p in report['pages']] != list(range(0,100,20)):
        raise ValueError('Unexpected pagination')
    for page in report['pages']:
        sha = page['sha256']
        if not re.fullmatch('[a-f0-9]{64}', sha) or not page['url'].startswith(BASE+'search.html?'):
            raise ValueError('Unexpected source')
        raw = (cache/(sha+'.json')).read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError('Page checksum mismatch')
        objects.append((raw,page['url']))
        body = raw.decode('utf8')
        links = list(LINK.finditer(body))
        if len(links) != page['count']:
            raise ValueError(('page', page['start'],len(links)))
        for i,m in enumerate(links):
            key,title = m[1],clean(m[2])
            block = body[m.end():links[i+1].start() if i+1<len(links) else None]
            fields = {clean(k):clean(v) for k,v in FIELDS.findall(block)}
            ref = fields.get('Χρονολογία αναφοράς','')
            pub = fields.get('Χρονολογία έκδοσης','')
            dates = re.findall(r'\b[12]\d{3}\b',ref)
            if key in rows or not title or fields.get('Τίτλος') != title:
                raise ValueError((key,title,fields.get('Τίτλος')))
            url = BASE+'browse/'+key
            if key in candidates:
                x = candidates[key]
                if (url,title,ref,pub) != (x['url'],x['title'],x['reference_date'] or '',x['publication_date'] or ''):
                    raise ValueError((key,title,ref,pub,x))
            rows[key] = dict(id=key,kind='budget_catalogue',label=title,
                detail=' · '.join(k+' — '+v for k,v in fields.items() if k!='Τίτλος'),
                year=int(dates[0]) if dates else None,end=int(dates[-1]) if dates else None,
                source=url,rights=report['terms'],status='metadata_only',
                payload=dict(fields=fields,page=page,worker_candidate=key in candidates))
    if len(rows)!=report['observed'] or len(rows)!=99 or not candidates.keys()<=rows.keys() or len(candidates)!=report['new_count']:
        raise ValueError('Catalogue reconciliation failed')
    return list(rows.values()),objects


def run(cache):
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    rows,objects = parse(report,cache)
    for data,url in objects:
        atlas.put_object(data,url)
    sha = atlas.put_object(raw, 'urn:atlas:worker:nlg:2104346')
    with atlas.db() as c:
        c.execute('BEGIN IMMEDIATE')
        existing = c.execute('SELECT object_sha,actual FROM collections WHERE id=?',(CID,)).fetchone()
        if existing:
            if tuple(existing)!=(sha,len(rows)):
                raise ValueError('Existing snapshot differs. Review before replacement.')
            print('Already indexed')
            return
        for row in rows:
            if c.execute('SELECT 1 FROM search_index JOIN records ON records.pk=search_index.rowid WHERE search_index MATCH ? AND source=?',(row['id'],row['source'])).fetchone():
                raise ValueError('Already present '+row['source'])
        atlas.collection(c,CID,'Εθνική Βιβλιοθήκη · Κρατικοί προϋπολογισμοί','fiscal',
                         len(rows),report['terms'],objects[0][1],dict(pages=report['pages'],metadata_only=True))
        for r in rows:
            pk=c.execute('INSERT INTO records(collection,source_id,kind,label,detail,year,end_year,source,rights,status,payload) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                (CID,r['id'],r['kind'],r['label'],r['detail'],r['year'],r['end'],r['source'],r['rights'],r['status'],atlas.dumps(r['payload']))).lastrowid
            c.execute('INSERT INTO search_index(rowid,text) VALUES(?,?)',(pk,atlas.fold(' '.join(r[k] for k in ('label','detail','id','kind','source','status'))),))
        c.execute("UPDATE collections SET status='indexed',actual=?,object_sha=?,updated=? WHERE id=?",(len(rows),sha,atlas.now(),CID))
    print('Indexed',len(rows),flush=True)
    atlas_history.build(atlas.DATA)


if __name__=='__main__':
    run(Path(sys.argv[1]))
