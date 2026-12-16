"""Freeze a reproducible candidate-review sample from the certified Eleni extraction."""
import argparse
from collections import Counter
import gzip
import hashlib
import heapq
import io
import json
from pathlib import Path
import subprocess

PIN='72ce8903e7c3a1e523781f995db2e6ad77d7579f'
SEED='atlas-ds-tb018-v1'
ROOT=Path(__file__).resolve().parents[2]


def blob(path):
    return subprocess.check_output(['git','-c','safe.directory='+ROOT.as_posix(),'-C',str(ROOT),
                                   'show',PIN+':population-discovery/eleni/ner-v1/'+path])


def freeze(decade,quota):
    report=json.loads(blob(f'{decade}/report.json'))
    packed=blob(f'{decade}/mentions.jsonl.gz')
    if hashlib.sha256(packed).hexdigest()!=report['output_sha256'] or len(packed)!=report['output_bytes']:
        raise ValueError(f'{decade}: extraction artifact mismatch')
    counts=Counter()
    bins={}
    seen=set()
    with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:
        for line in stream:
            row=json.loads(line)
            key=row['id']
            if key in seen or not (0<=row['start']<row['end']):
                raise ValueError(f'{decade}: duplicate ID or invalid span')
            seen.add(key)
            kind=row['category']
            counts[kind]+=1
            family={'person_mention':'person','organization_mention':'organization'}[row['kind']]
            heap=bins.setdefault(family,[])
            rank=int.from_bytes(hashlib.sha256(f'{SEED}|{decade}|{key}'.encode()).digest(),'big')
            witness=(key,row['source_line_sha256'],row['start'],row['end'])
            heapq.heappush(heap,(-rank,witness))
            if len(heap)>quota:
                heapq.heappop(heap)
    if dict(counts)!=report['counts'] or len(seen)!=report['mentions']:
        raise ValueError(f'{decade}: reported counts differ from archive')
    strata={}
    for family,heap in bins.items():
        eligible=counts['person'] if family=='person' else len(seen)-counts['person']
        strata[family]=dict(eligible=eligible,drawn=len(heap),probability=len(heap)/eligible,
                            witnesses=[v for _,v in sorted(heap,reverse=True)])
    return dict(artifact=report['output_sha256'],source_sha256_expected=report['source_sha256'],
                counts=dict(counts),citation=report['citation'],strata=strata)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('receipt',type=Path)
    opt=args.parse_args()
    decades={str(d):freeze(d,10) for d in range(1860,1970,10)}
    result=dict(pin=PIN,seed=SEED,decades=decades,human_labels=0,
                scope='legacy candidate mentions; raw-line correspondence and zero-candidate population unverified')
    payload=json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2).encode()
    with opt.receipt.open('xb') as f:
        f.write(payload)
    print(sum(sum(d['counts'].values()) for d in decades.values()),'candidates;',
          sum(s['drawn'] for d in decades.values() for s in d['strata'].values()),'selected;',hashlib.sha256(payload).hexdigest())

