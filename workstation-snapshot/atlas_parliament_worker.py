"""Import official full-volume OCR files from the Parliament's fiscal collection."""
import hashlib
import json
import re
import sqlite3
import time
from urllib.request import urlopen
import uuid

import atlas

ROOT = atlas.DATA/'worker-downloads'
API = 'https://digitallibrary.parliament.gr/records/api/core'
SENATE = '20210e4f-d505-4cac-872a-31593a1eb109'


def load_json(url):
    with urlopen(url,timeout=25) as response:
        return json.load(response)


def norm(title):
    return ' '.join(re.findall(r'\w+',atlas.fold(title)))


def acquire(item,nlg_id):
    ident = str(uuid.UUID(item['uuid']))
    bundles = load_json(f'{API}/items/{ident}/bundles')['_embedded']['bundles']
    original, = [b for b in bundles if b['name']=='ORIGINAL']
    bid = str(uuid.UUID(original['uuid']))
    listing = load_json(f'{API}/bundles/{bid}/bitstreams?size=100')
    if listing['page']['totalElements']!=1:
        raise ValueError('Multipart volume requires review')
    bit, = listing['_embedded']['bitstreams']
    if not bit['name'].lower().endswith('.txt') or not 100 < bit['sizeBytes'] <= 20_000_000:
        raise ValueError('Expected official full-volume OCR text')
    url = f"{API}/bitstreams/{uuid.UUID(bit['uuid'])}/content"
    with urlopen(url,timeout=60) as response:
        raw = response.read(bit['sizeBytes']+1)
    if len(raw)!=bit['sizeBytes'] or bit['checkSum']['checkSumAlgorithm']!='MD5' or hashlib.md5(raw).hexdigest()!=bit['checkSum']['value'].lower():
        raise ValueError('Official checksum mismatch')
    body = raw.decode('utf-8-sig').strip()
    if not re.search('[Α-Ωα-ω]',body) or body.startswith('<'):
        raise ValueError('Invalid Greek OCR')
    sha = atlas.put_object(raw,url)
    cid = 'worker:parliament:'+ident+':'+sha
    meta = item['metadata']
    year = atlas.as_year(meta.get('dcterms.created.from',[{'value':''}])[0]['value'])
    rights = ' · '.join(v['value'] for v in meta.get('dc.rights',[]))
    title = item['name']
    provenance = dict(item=item,bitstream=bit,nlg_id=nlg_id,sha256=sha)
    with atlas.db() as c:
        indexed = c.execute("SELECT 1 FROM collections WHERE id=? AND status='indexed'",(cid,)).fetchone()
    if not indexed:
        # Split on whitespace for search. These are text sections, not printed pages.
        words = re.findall(r'\S+\s*',body)
        rows = [dict(id=str(n//1200+1),kind='fiscal_ocr',label=title,detail=''.join(words[n:n+1200]),
                     source=url,year=year,rights=rights,status='source_ocr',payload=dict(nlg_id=nlg_id,sha256=sha))
                for n in range(0,len(words),1200)]
        marker = atlas.DATA/'resident-chronology.pending'
        marker.touch()
        with atlas.db() as c:
            atlas.collection(c,cid,title,'fiscal',len(rows),rights,url,provenance)
        atlas.insert_records(cid,rows,sha,len(rows))
        marker.touch()
    if nlg_id:
        with atlas.db() as c:
            row = c.execute('SELECT pk,payload FROM records WHERE collection=? AND source_id=?',('worker:nlg:2104346',nlg_id)).fetchone()
            payload = json.loads(row['payload'])
            payload['full_text'] = dict(collection=cid,source=url,sha256=sha,format='text/plain')
            c.execute('UPDATE records SET payload=? WHERE pk=?',(atlas.dumps(payload),row['pk']))
    return sha,url


def step():
    catalog = json.loads((ROOT/'parliament-catalogue.json').read_bytes())['_embedded']['searchResult']
    items = [r['_embedded']['indexableObject'] for r in catalog['_embedded']['objects']]
    if len(items)!=catalog['page']['totalElements']:
        raise ValueError('Incomplete Parliament catalogue')
    ids = {}
    with atlas.db() as c:
        for key,title in c.execute('SELECT source_id,label FROM records WHERE collection=?',('worker:nlg:2104346',)):
            ids.setdefault(norm(title),[]).append(key)
    db = sqlite3.connect(ROOT/'queue.sqlite',timeout=30)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS parliament(id TEXT PRIMARY KEY,state TEXT,due REAL,error TEXT,sha TEXT)')
        for item in sorted(items,key=lambda i:i['uuid']!=SENATE):
            ident = item['uuid']
            now = time.time()
            with db:
                db.execute("INSERT OR IGNORE INTO parliament VALUES(?,'pending',0,NULL,NULL)",(ident,))
                if not db.execute("UPDATE parliament SET state='active',due=? WHERE id=? AND state!='done' AND due<=?",(now+3600,ident,now)).rowcount:
                    continue
            key = norm(item['name'])
            matches = ids.get(key,[])
            nlg = '2104901' if ident==SENATE else matches[0] if len(matches)==1 and sum(norm(i['name'])==key for i in items)==1 else None
            try:
                sha,url = acquire(item,nlg)
                with db:
                    if nlg:
                        path = atlas.DATA/'objects'/sha[:2]/sha
                        db.execute("UPDATE jobs SET state='done',error=NULL,path=?,source=?,sha256=?,pages=NULL WHERE id=?",(str(path),url,sha,nlg))
                    db.execute("UPDATE parliament SET state='done',error=NULL,sha=? WHERE id=?",(sha,ident))
            except Exception as exc:
                with db:
                    db.execute("UPDATE parliament SET state='retry',due=?,error=? WHERE id=?",(now+86400,str(exc)[:300],ident))
                raise
            return ident,nlg
    finally:
        db.close()
