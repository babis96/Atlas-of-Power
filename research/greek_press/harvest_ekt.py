"""Metadata-only EKT OAI-PMH harvester. No image/PDF retrieval."""
import argparse, json, sqlite3, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
BASE = 'https://aggregator.ekt.gr/aggregator-oai/request'
NS = {'o':'http://www.openarchives.org/OAI/2.0/', 'dc':'http://purl.org/dc/elements/1.1/', 'dct':'http://purl.org/dc/terms/', 'edm':'http://www.europeana.eu/schemas/edm/'}
RDF = '{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource'

def parse_page(data, dataset):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper(): raise ValueError('DTD prohibited')
    root = ET.fromstring(data)
    if root.tag != '{'+NS['o']+'}OAI-PMH': raise ValueError('unexpected root')
    errors = root.findall('o:error', NS)
    if errors: raise ValueError('OAI error: '+str([x.get('code') for x in errors]))
    listing = root.find('o:ListRecords', NS)
    if listing is None: raise ValueError('missing ListRecords')
    rows = []
    for rec in listing.findall('o:record', NS):
        head = rec.find('o:header', NS)
        if head is None: raise ValueError('missing header')
        ident = head.findtext('o:identifier', namespaces=NS)
        if not ident: raise ValueError('missing identifier')
        if head.get('status') == 'deleted':
            rows.append({'id':ident,'deleted':True}); continue
        meta = rec.find('o:metadata', NS)
        if meta is None: raise ValueError('missing metadata')
        def vals(*paths):
            return list(dict.fromkeys(v for p in paths for x in meta.findall(p, NS) if (v := ((x.text or '').strip() or x.get(RDF))) ))
        titles = vals('.//dc:title','.//dct:title')
        types = vals('.//dc:type','.//dct:type')
        labels = ' '.join(types).casefold()
        candidate = any(k in labels for k in ('newspaper','press clipping','εφημερ','απόκομμα τύπου','αποκόμμα'))
        rows.append({'id':ident,'deleted':False,'dataset':dataset,'titles':titles,'types':types,'dates':vals('.//dc:date','.//dct:issued','.//dct:created'),'source_links':vals('.//edm:isShownAt'),'item_rights':vals('.//edm:rights'),'press_candidate':candidate,'metadata_license':'CC0-1.0','source_url':'https://data-admin.ekt.gr/dataset/'+({'dig_ASKI':'dig-aski'}.get(dataset,dataset.lower()))})
    token = listing.findtext('o:resumptionToken', default='', namespaces=NS).strip()
    return rows, token

def init(db):
    db.execute('CREATE TABLE IF NOT EXISTS metadata (dataset TEXT, id TEXT, body TEXT, PRIMARY KEY(dataset,id))')
    db.execute('CREATE TABLE IF NOT EXISTS progress (dataset TEXT PRIMARY KEY, token TEXT NOT NULL, done INTEGER NOT NULL)')

def store(db,dataset,rows,token):
    with db:
        for row in rows:
            if row['deleted']: db.execute('DELETE FROM metadata WHERE dataset=? AND id=?',(dataset,row['id']))
            else: db.execute('INSERT OR REPLACE INTO metadata VALUES (?,?,?)',(dataset,row['id'],json.dumps(row,ensure_ascii=False)))
        db.execute('INSERT OR REPLACE INTO progress VALUES (?,?,?)',(dataset,token,int(not token)))

def harvest(db, dataset, max_pages, delay):
    if dataset not in {'venizelosdig', 'ELIA', 'EDIK', 'KEINE', 'DigEpiroticStud', 'dig_ASKI', 'Palaiofaliro', 'ASKIrep'}: raise ValueError('only documented endpoints approved')
    state=db.execute('SELECT token,done FROM progress WHERE dataset=?',(dataset,)).fetchone()
    if state and state[1]: return 0
    token=state[0] if state else ''
    seen=set(); pages=0
    for _ in range(max_pages):
        query={'verb':'ListRecords','resumptionToken':token} if token else {'verb':'ListRecords','metadataPrefix':'edm','set':dataset}
        if token in seen: raise ValueError('repeated token')
        seen.add(token)
        req=urllib.request.Request(BASE+'?'+urllib.parse.urlencode(query),headers={'User-Agent':'AtlasOfPower metadata research/1.0','Accept':'application/xml'})
        with urllib.request.urlopen(req,timeout=45) as response:
            if urllib.parse.urlsplit(response.geturl()).hostname != 'aggregator.ekt.gr': raise ValueError('unexpected redirect')
            data=response.read(32*1024*1024+1)
        if len(data)>32*1024*1024: raise ValueError('page too large')
        rows,next_token=parse_page(data,dataset)
        if next_token and next_token in seen: raise ValueError('repeated next token')
        store(db,dataset,rows,next_token); pages+=1; token=next_token
        if not token: break
        time.sleep(max(delay,2))
    return pages

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--dataset',default='venizelosdig'); p.add_argument('--max-pages',type=int,default=5); p.add_argument('--delay',type=float,default=2); p.add_argument('--metadata-rights-reviewed',action='store_true'); a=p.parse_args()
    if not a.metadata_rights_reviewed or not 1<=a.max_pages<=100: p.error('rights review and max-pages 1..100 required')
    with sqlite3.connect(a.db) as db:
        init(db); pages=harvest(db,a.dataset,a.max_pages,a.delay)
        rows=[json.loads(r[0]) for r in db.execute('SELECT body FROM metadata WHERE dataset=?',(a.dataset,))]
        print(json.dumps({'pages_this_run':pages,'metadata_records':len(rows),'press_candidates':sum(r['press_candidate'] for r in rows)}))
if __name__=='__main__': main()
