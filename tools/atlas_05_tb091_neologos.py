#!/usr/bin/env python3
"""Finish the pinned 113-object provider catalogue; publish only verified new rows."""
import sys,re,hashlib,time,urllib.request,urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
from atlas_05_tb047_publication import read,write,digest,git,A,R
N=A/'press_neologos_openarchives_091.json'
OUT=Path('/tmp/tb091/report');OUT.mkdir(parents=True,exist_ok=True)
BASE='https://www.openarchives.gr/aggregator-openarchives/edm/uoi/000030-123456789_'
PR='Source-attributed bibliographic facts only; item licences vary; no scans or fulltext copied'
def counts(c,s,i):return len(c['collections']),sum(x['count'] for x in c['collections']),len(s['entries']),len(i['entries'])
def get(u):
    p=urllib.parse.urlsplit(u);assert p.scheme=='https' and p.hostname=='www.openarchives.gr' and not p.username
    time.sleep(.5)
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Atlas-of-Power public historical research/1.0'}),timeout=15) as f:
        assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname==p.hostname
        b=f.read(3*1024*1024+1);assert len(b)<=3*1024*1024;return b
def normalize(manifest,elpis):
    e=read(A/'tb091-national-reference.json');assert digest(manifest)==e['prior']['neologos_sha256'] and digest(elpis)==e['prior']['elpis_sha256']
    r=read(manifest);assert r['listing_complete'] and r['listing_count']==113 and sum(p['items'] for p in r['listing_pages'])==113 and len(r['items'])==40 and not r['failures']
    er=read(elpis);assert len(er['requests'])==3 and not er['files'] and not er['rights'] and not er['independent_holdout']
    write(OUT/'elpis-prior-diagnostic.json',er)
    c,s,i=[read(R/x) for x in ('collections.json','sources.json','research-intake.json')];assert counts(c,s,i)==(338,532417,21069,249)
    old={}
    for col in c['collections']:
        if col['id'].startswith('press_neologos_openarchives_'):
            for x in read(Path('docs')/col['path'])['items']:
                assert x['id'] not in old;old[x['id']]=x
    assert len(old)==75
    discovered={x['id']:x for x in r['discovered']};assert len(discovered)==78
    assert {x['id'] for x in r['items']}<=set(old)
    for k in set(old)&set(discovered):assert (old[k]['volume'],old[k]['issue'])==(discovered[k]['volume'],discovered[k]['issue'])
    candidates=[x for k,x in discovered.items() if k not in old];assert len(candidates)==38
    assert len(set(old)|set(discovered))==113
    ids={x['id'] for x in candidates};overlap=set()
    for x in s['entries']+i['entries']:
        for m in re.finditer(r'123456789(?:_|/)(\d+)(?:\D|$)',str(x.get('url',''))):overlap.add(m[1])
    for co in c['collections']:
        if co['domain']=='press':
            for m in re.finditer(r'123456789(?:_|/)(\d+)(?:\D|$)',(Path('docs')/co['path']).read_text()):overlap.add(m[1])
    assert not ids&overlap and not N.exists()
    items=[];fail=[];consecutive=0
    for x in candidates:
        try:
            assert x['url']==BASE+x['id'] and not x['registry_matches']
            b=get(x['url']);t=' '.join(BeautifulSoup(b,'html.parser').get_text(' ',strip=True).split())
            assert 'Νεολόγου' in t and re.search(r'τόμος\s*'+str(x['volume'])+r'\b',t,re.I) and re.search(r'\b'+str(x['issue'])+r'\s*ο\s*τεύχος',t,re.I)
            items.append(dict(id=x['id'],url=x['url'],volume=x['volume'],issue=x['issue'],year=None,html_sha256=hashlib.sha256(b).hexdigest(),whole_issue_verified=False,family='Νεολόγου Εβδομαδιαία Επιθεώρησις',fulltext_stored=False,identity_status='source_local_not_canonical'));consecutive=0
        except Exception as exc:
            fail.append(dict(id=x['id'],error=type(exc).__name__+': '+str(exc)[:200]));consecutive+=1
            if consecutive>=3:break
    remaining=sorted(ids-{x['id'] for x in items})
    write(OUT/'neologos-final.json',dict(schema=1,listing_count=113,prior=75,items=items,failures=fail,remaining=remaining,verified_total=75+len(items),manifest_sha256=digest(manifest),complete=not remaining,policy='Provider catalogue objects, not canonical issues. No dates inferred.'))
    if items:
        write(N,dict(schema=1,kind='neologos_alternate_catalogue_attestation',rights=PR,whole_issue_count=None,ocr=None,items=items,acquisition=dict(report_sha256=digest(OUT/'neologos-final.json'),source='direct OpenArchives HTML',manifest_artifact=16478665670,manifest_sha256=digest(manifest),attempted=len(items)+len(fail),failures=len(fail)),scope='Final subset of verified provider catalogue objects; unknown dates and canonical issue identity.'))
    print('TB091_NEOLOGOS',len(items),len(remaining))
def register():
    c,s,i=[read(R/x) for x in ('collections.json','sources.json','research-intake.json')];assert counts(c,s,i)==(338,532417,21069,249)
    if not N.exists():return
    ref=git('rev-parse','HEAD');k=N.stem;d=read(N);rows=d['items'];n=len(rows);assert 0<n<=38 and k not in {x['id'] for x in c['collections']}
    blob=git('rev-parse',ref+':'+str(N));assert git('hash-object',str(N))==blob
    label='Νεολόγου Εβδομαδιαία Επιθεώρησις — OpenArchives V';kind='provider_catalogue_attestation'
    c['collections'].append(dict(id=k,label=label,path=str(N).removeprefix('docs/'),adapter='press_neologos_alternate_catalogue',domain='press',commit=ref,blob=blob,rights=PR,count=n,unit='catalogue objects, not verified issues',origin_path=str(N)))
    s['entries'].extend(dict(id=k+':'+x['id'],collection=k,url=x['url'],rights=PR,terms=x['url'],kind=kind) for x in rows);s['counts'][k]=n
    i['entries'].append(dict(id=k.replace('_','-'),title=label,url=rows[0]['url'],domain='press',coverage='dates unresolved',scope=d['scope'],status='integrated',rights=PR,collection=k,provenance={'type':kind,'batch':'ATLAS-MASTER-TB-091'},retrieval='Pinned manifest and direct source confirmation',evidence=dict(d['acquisition'],data_commit=ref,rows=n)))
    assert counts(c,s,i)==(339,532417+n,21069+n,250) and len({x['id'] for x in s['entries']})==len(s['entries'])
    for p,d in zip(('collections.json','sources.json','research-intake.json'),(c,s,i)):write(R/p,d)
if __name__=='__main__':
    if sys.argv[1]=='normalize':normalize(*sys.argv[2:])
    elif sys.argv[1]=='register':register()
    else:raise ValueError('unknown mode')
