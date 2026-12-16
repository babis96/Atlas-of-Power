"""Exercise the actual backed-up HTTP handler and trace database selection per GET."""
import argparse
import hashlib
from http.server import HTTPServer
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler


def run(receipt):
    evidence=json.loads((receipt/'precheck.json').read_bytes())
    if evidence.get('backup_status')!='PASS':
        raise ValueError('Verified backup required')
    source=receipt/'backup'/'data'
    stage=receipt/'route-stage'
    if stage.exists():
        raise FileExistsError('Staging directory already used')
    shutil.copytree(source,stage)
    os.environ['ATLAS_DATA']=str(stage)
    sys.path.insert(0,str(receipt/'code'))
    import atlas
    if atlas.DATA.resolve()!=stage.resolve():
        raise RuntimeError('Workstation selected an unexpected data directory')
    opened=[]
    def audit(event,args):
        if event=='sqlite3.connect':
            opened.append(str(args[0]).split('?')[0].replace(chr(92),'/').split('/')[-1])
    sys.addaudithook(audit)
    server=HTTPServer(('127.0.0.1',0),atlas.Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    opener=build_opener(ProxyHandler({}))
    result=dict(mode='isolated Workstation handler, restored data',pid=os.getpid(),port=server.server_port,requests=[])
    try:
        for path in ('/api/knowledge','/api/mentions','/api/review','/api/ownership'):
            opened.clear()
            started=time.perf_counter()
            try:
                reply=opener.open(f'http://127.0.0.1:{server.server_port}'+path,timeout=120)
            except HTTPError as exc:
                reply=exc
            with reply:
                raw=reply.read()
                body=json.loads(raw)
                result['requests'].append(dict(path=path,status=reply.status,bytes=len(raw),
                    elapsed_ms=round((time.perf_counter()-started)*1000),sha256=hashlib.sha256(raw).hexdigest(),
                    fields=sorted(body) if isinstance(body,dict) else [],databases=sorted(set(opened))))
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
        (receipt/'routes.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    for row in result['requests']:
        print(row['path'],row['status'],row['databases'])
    return all(r['status']==200 and r['databases'] and 'error' not in r['fields'] for r in result['requests'])


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('receipt',type=Path)
    raise SystemExit(0 if run(args.parse_args().receipt.resolve()) else 1)
