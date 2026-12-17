"""Exercise installed profile and evidence routes with live, read-only SQLite access."""
import argparse
import base64
import hashlib
from http.server import HTTPServer
import json
import os
from pathlib import Path
import sqlite3
import sys
import threading
import time
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import build_opener, ProxyHandler


def run(root,receipt):
    root=root.resolve()
    data=root/'data'
    original=sqlite3.connect
    touched=set()
    def readonly(db,*args,**kwargs):
        name=os.fspath(db)
        if name.startswith('file:'):
            from urllib.request import url2pathname
            parts=urlsplit(name)
            if parts.netloc or parse_qs(parts.query).get('mode',['ro'])!=['ro']:
                raise ValueError('Expected local read-only database')
            name=url2pathname(parts.path)
        path=Path(name).resolve(strict=True)
        if not path.is_relative_to(data):
            raise ValueError('Database outside installed data root')
        touched.add(path.name)
        kwargs['uri']=True
        connection=original(path.as_uri()+'?mode=ro',*args,**kwargs)
        connection.execute('PRAGMA query_only=ON')
        return connection
    sqlite3.connect=readonly
    sys.path.insert(0,str(root))
    os.environ['ATLAS_DATA']=str(data)
    import atlas
    import atlas_knowledge as k
    from contextlib import closing
    with closing(readonly(data/k.DBNAME)) as c:
        entity,label=c.execute('SELECT e.id,e.label FROM entity e JOIN entity_origin o ON o.entity_id=e.id '
                               "WHERE o.name_key<>'' AND EXISTS(SELECT 1 FROM claim WHERE subject=e.id) "
                               'ORDER BY o.name_key,e.id LIMIT 1').fetchone()
    with closing(readonly(data/k.E44_DB)) as c:
        sha,page,text_hash,image_hash=c.execute(
            'SELECT sha256,page,body_hash,png_hash FROM pdf_page WHERE length(body)>0 '
            'AND page BETWEEN 1 AND 500 ORDER BY length(png),sha256,page LIMIT 1').fetchone()
    server=HTTPServer(('127.0.0.1',0),atlas.Handler)
    start=time.time()
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    opener=build_opener(ProxyHandler({}))
    result=dict(mode='temporary installed handler; live data; read-only connections',
                pid=os.getpid(),port=server.server_port,started=start,checks={})
    try:
        for name,query in [('entity',dict(mode='search',q=label)),('profile',dict(mode='profile',id=entity)),
                           ('anchor',dict(mode='evidence_text_page',sha256=sha,page=page))]:
            touched.clear()
            with opener.open(f'http://127.0.0.1:{server.server_port}/api/knowledge?'+urlencode(query),timeout=120) as reply:
                raw=reply.read()
                obj=json.loads(raw)
                if name=='entity':
                    passed=any(row['id']==entity and row['label']==label for row in obj['rows'])
                elif name=='profile':
                    passed=obj.get('node',{}).get('id')==entity and obj.get('total',0)>0
                else:
                    passed=(obj['sha256']==sha and obj['page']==page and
                            hashlib.sha256(obj['body'].encode()).hexdigest()==obj['body_hash']==text_hash and
                            hashlib.sha256(base64.b64decode(obj['png_b64'],validate=True)).hexdigest()==obj['png_hash']==image_hash)
                result['checks'][name]=dict(status=reply.status,passed=passed,databases=sorted(touched),
                    response_sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
                if not passed:
                    raise ValueError(name+' identity or content mismatch')
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
        sqlite3.connect=original
        receipt.write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result['checks']))


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('workstation',type=Path)
    args.add_argument('receipt',type=Path)
    ns=args.parse_args()
    run(ns.workstation,ns.receipt)
