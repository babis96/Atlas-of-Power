#!/usr/bin/env python3
"""Merge byte-verified historical image artifacts into reference exclusion registry."""
import json,hashlib,zipfile,sys,re
from pathlib import Path
from atlas_05_tb046_ocr_registry import build,norm
IDS=(16103968343,16106120899,16107107356,16106134784,16109306396,16116897074,16118816369)
def main(folder,out):
    d=build();records=[];fail=[]
    for aid in IDS:
        f=Path(folder)/f'{aid}.zip'
        if not f.exists():fail.append(dict(artifact=aid,reason='archive unavailable'));continue
        with zipfile.ZipFile(f) as z:
            names=[n for n in z.namelist() if n.endswith('images.json')]
            assert len(names)==1
            base=Path(names[0]).parent
            for r in json.loads(z.read(names[0]))['pages']:
                path=str(base/r['path']);b=z.read(path)
                sha1,sha256=hashlib.sha1(b).hexdigest(),hashlib.sha256(b).hexdigest()
                assert sha1==r['sha1'] and sha256==r['sha256']
                records.append(dict(artifact=aid,publication=r.get('publication'),file=r['file'],url=r['url'],catalogue=r['catalogue'],sha1=sha1,sha256=sha256,license=r.get('license')))
    d['artifact_images']=records;d['artifact_failures']=fail
    d['hashes']=sorted(set(d['hashes'])|{r[k] for r in records for k in ('sha1','sha256')})
    d['urls']=sorted(set(d['urls'])|{r[k] for r in records for k in ('url','catalogue')})
    d['labels']=sorted(set(d['labels'])|{r[k] for r in records for k in ('file','publication') if r[k]})
    d['known_alias_groups'].append(['Μη Χάνεσαι','Ακρόπολις','Akropolis','Akropolis newspaper'])
    d['alias_evidence']=[dict(group='Μη Χάνεσαι → Ακρόπολις',source='https://olympias.lib.uoi.gr/jspui/handle/123456789/31458?mode=full',scope='Historical publisher/title succession, exclude whole family')]
    d['scope']='Prior 12 manifests plus seven named image archives, byte verified where available; not all earlier images or historical aliases guaranteed. No claim of novel holdout until further source review.'
    Path(out).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print('TB047_REGISTRY',len(records),len({r['sha256'] for r in records}),len(d['hashes']),len(d['urls']),len(d['labels']),len(fail))
if __name__=='__main__':main(*sys.argv[1:])
