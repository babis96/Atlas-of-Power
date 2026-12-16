"""Audit every registered source blob using one read-only inventory snapshot."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
from contextlib import closing


def audit(data):
    data=data.resolve(strict=True)
    root=(data/'objects').resolve(strict=True)
    counts=Counter(dict(seen=0,success=0,skipped=0,failed=0,blocked=0))
    manifest=[]
    started=time.perf_counter()
    verified_bytes=0
    with closing(sqlite3.connect((data/'atlas.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('BEGIN')
        for digest,expected,relative in db.execute('SELECT sha256,bytes,path FROM objects ORDER BY sha256'):
            counts['seen']+=1
            status,reason='success',None
            try:
                path=(data/relative).resolve()
                if not re.fullmatch('[a-f0-9]{64}',digest) or not path.is_relative_to(root):
                    status,reason='blocked','invalid_locator'
                elif not path.is_file():
                    status,reason='failed','unavailable_object'
                elif path.stat().st_size!=expected:
                    status,reason='failed','size_mismatch'
                else:
                    with path.open('rb') as stream:
                        actual=hashlib.file_digest(stream,'sha256').hexdigest()
                    if actual!=digest:
                        status,reason='failed','hash_mismatch'
                    else:
                        verified_bytes+=expected
            except OSError:
                status,reason='blocked','read_error'
            counts[status]+=1
            manifest.append(dict(sha256=digest,expected_bytes=expected,status=status,reason=reason))
    if counts['seen']!=sum(counts[k] for k in ('success','skipped','failed','blocked')):
        raise RuntimeError('Unreconciled source inventory')
    return dict(counts=dict(counts),seconds=time.perf_counter()-started,verified_bytes=verified_bytes,
                inventory_sha256=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest(),
                objects=manifest)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('data',type=Path)
    args.add_argument('receipt',type=Path)
    ns=args.parse_args()
    result=audit(ns.data)
    with ns.receipt.open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2)
    print(result['counts'],result['verified_bytes'],round(result['seconds'],2))
    raise SystemExit(int(bool(result['counts']['failed'] or result['counts']['blocked'])))
