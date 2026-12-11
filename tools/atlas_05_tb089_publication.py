#!/usr/bin/env python3
"""TB089: pinned Chania facts and bounded independent catalogue retrieval."""
import sys,re,hashlib,urllib.request,urllib.parse,time
from pathlib import Path
from bs4 import BeautifulSoup
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
P=Path('docs/atlas-04/elstat_refugees_1923_table_iv_p71_72_chania.json')
N=A/'press_neologos_openarchives_089.json'
REPORT=Path('/tmp/tb089/report');REPORT.mkdir(parents=True,exist_ok=True)
RIGHTS='ELSTAT factual statistical data with attribution; no reproduced page images'
PR='Source-attributed bibliographic facts only; item licences vary; no scans or fulltext copied'
TERMS='https://www.statistics.gr/en/web/guest/european-statistics-terms'
BASE='https://www.openarchives.gr/aggregator-openarchives/edm/uoi/000030-123456789_'
def counts(c,s,i):return len(c['collections']),sum(x['count'] for x in c['collections']),len(s['entries']),len(i['entries'])
def get(url,cap):
    p=urllib.parse.urlsplit(url);assert p.scheme=='https' and p.hostname in ('www.openarchives.gr','amorgoslib.repository.gr','www.searchculture.gr') and not p.username
    time.sleep(.5)
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Atlas-of-Power public historical research/1.0'}),timeout=20) as f:
        assert f.status==200 and urllib.parse.urlsplit(f.geturl()).hostname==p.hostname
        b=f.read(cap+1);assert len(b)<=cap;return b
def normalize(pdf):
    d=read(A/'tb089-chania-staged.json');src=d['source']
    assert digest(pdf)==src['pdf_sha256']=='caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8'
    assert Path(pdf).stat().st_size==41709067 and not P.exists() and not N.exists()
    c,s,i=[read(R/x) for x in ('collections.json','sources.json','research-intake.json')]
    assert counts(c,s,i)==(334,532022,20674,245)
    existing=set()
    for col in c['collections']:
        p=Path(col.get('origin_path') or ('docs/'+col['path']))
        if not p.name.startswith('elstat_refugees_1923_table_iv_'):continue
        for x in read(p)['series']:
            existing.add(x['indicator']);assert x['dimensions'].get('prefecture')!='Χανίων'
    rows=[];excluded=[];leaves=set();groups=set();totals={'APO':[0,0,0],'KIS':[0,0,0],'KYD':[0,0,0],'SEL':[0,0,0]}
    for g in d['groups']:
        dc,kind,num,page,heading,leaf=g[:6];key=(dc,kind,num);assert page in (71,72)
        assert key not in groups;groups.add(key)
        subtotal=[sum((r[j] or 0) for r in leaf) for j in (2,3,4)]
        if len(g)==7:assert subtotal==g[6]
        totals[dc]=[a+b for a,b in zip(totals[dc],subtotal)]
        province=d['district_names'][dc]
        for ri,name,m,f,t in leaf:
            k=(*key,ri);assert k not in leaves;leaves.add(k);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(('Άρρενες','Θήλεις','Σύνολο'),(m,f,t)),1):
                a=dict(table='IV',pdf_page=page,printed_page=page-21,prefecture='Χανίων',province=province,province_kind='province',community_number=num,printed_number=num,administrative_heading=heading,administrative_kind=kind,settlement=name,settlement_name_status='provisional_transcription',level='settlement',measure=measure,row_in_community=ri,column=col)
                if v is None:
                    excluded.append(dict(a,raw='—',reason='printed dash; not reported zero'));continue
                assert type(v) is int and v>=0
                ind=f'ELSTAT:REF1923:IV:CHA:{dc}:{kind}:{num}:{ri}:{col}';assert ind not in existing
                x=obs(ind,f'{measure} πρόσφυγες — {name} [προσωρινή ανάγνωση], {province} (1923)','persons',1923,v,str(v),src['url']+f'#page={page}',RIGHTS,TERMS,f'ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}','Source-local historical leaf; all names provisional; printed dash excluded; sex and total measures not additive.',a)
                x['frequency']='census';rows.append(x)
    assert (len(groups),len(leaves),len(rows),len(excluded))==(50,65,189,6)
    assert len({x['indicator'] for x in rows})==189 and totals=={'APO':[59,67,126],'KIS':[236,258,494],'KYD':[4399,5964,10363],'SEL':[10,17,27]}
    assert [sum(v[j] for v in totals.values()) for j in range(3)]==[4704,6306,11010]
    write(P,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[71,72],visual_review=src['visual_review']),series=rows,excluded=excluded,counts=dict(rows=189,series=189,settlements=65,excluded_cells=6),district_totals=totals,printed_prefecture_total=[4704,6306,11010],scope='Complete Chania prefecture; all names provisional.',policy=d['policy']))
    print('TB089_CHANIA_PASS',189,65)
    candidates=read(A/'tb089-press-candidates.json')['items'];ids={x['id'] for x in candidates};assert len(ids)==len(candidates)==7
    overlap=set()
    for x in s['entries']+i['entries']:
        for m in re.finditer(r'123456789(?:_|/)(\d+)(?:\D|$)',str(x.get('url',''))):overlap.add(m[1])
    for co in c['collections']:
        if co['domain']=='press':
            for m in re.finditer(r'123456789(?:_|/)(\d+)(?:\D|$)',(Path('docs')/co['path']).read_text()):overlap.add(m[1])
    assert not ids&overlap
    items=[];fail=[]
    for x in candidates:
        try:
            assert x['url']==BASE+x['id'] and not x['registry_matches']
            b=get(x['url'],3*1024*1024);soup=BeautifulSoup(b,'html.parser')
            t=' '.join(soup.get_text(' ',strip=True).split())
            assert 'Νεολόγου' in t and re.search(r'τόμος\s*'+str(x['volume'])+r'\b',t,re.I) and re.search(r'\b'+str(x['issue'])+r'\s*ο\s*τεύχος',t,re.I)
            items.append(dict(id=x['id'],url=x['url'],volume=x['volume'],issue=x['issue'],year=None,html_sha256=hashlib.sha256(b).hexdigest(),whole_issue_verified=False,family='Νεολόγου Εβδομαδιαία Επιθεώρησις',fulltext_stored=False,identity_status='source_local_not_canonical'))
        except Exception as e:fail.append(dict(id=x['id'],error=type(e).__name__+': '+str(e)[:200]))
    write(REPORT/'neologos.json',dict(schema=1,items=items,failures=fail,attempted=len(candidates)))
    if items:
        write(N,dict(schema=1,kind='neologos_alternate_catalogue_attestation',rights=PR,whole_issue_count=None,ocr=None,items=items,acquisition=dict(report_sha256=digest(REPORT/'neologos.json'),source='direct OpenArchives HTML',attempted=7,failures=len(fail)),scope='Verified new OpenArchives objects only; unknown dates and canonical issue identity.'))
    print('TB089_NEOLOGOS',len(items),len(fail))
def register():
    c,s,i=[read(R/x) for x in ('collections.json','sources.json','research-intake.json')];assert counts(c,s,i)==(334,532022,20674,245)
    ref=git('rev-parse','HEAD')
    for p,n,label,domain,adapter,rights in [(P,189,'ΕΛΣΤΑΤ — πρόσφυγες 1923: Χανιά','social','external_economics',RIGHTS)]+([(N,len(read(N)['items']),'Νεολόγου Εβδομαδιαία Επιθεώρησις — OpenArchives III','press','press_neologos_alternate_catalogue',PR)] if N.exists() else []):
        k=p.stem;d=read(p);rows=d['series'] if p==P else d['items'];assert len(rows)==n and k not in {x['id'] for x in c['collections']}
        blob=git('rev-parse',ref+':'+str(p));assert git('hash-object',str(p))==blob
        kind='official_statistical_source' if p==P else 'provider_catalogue_attestation'
        c['collections'].append(dict(id=k,label=label,path=str(p).removeprefix('docs/'),adapter=adapter,domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit='observations' if p==P else 'catalogue objects, not verified issues',origin_path=str(p)))
        for x in rows:
            ident=x['indicator'] if p==P else x['id'];url=x['source'] if p==P else x['url'];terms=TERMS if p==P else url
            s['entries'].append(dict(id=k+':'+ident,collection=k,url=url,rights=rights,terms=terms,kind=kind))
        s['counts'][k]=n
        i['entries'].append(dict(id=k.replace('_','-'),title=label,url=rows[0]['source'] if p==P else rows[0]['url'],domain=domain,coverage='1923' if p==P else 'dates unresolved',scope=d['scope'],status='integrated',rights=rights,collection=k,provenance={'type':kind,'batch':'ATLAS-MASTER-TB-089'},retrieval='Pinned artifacts and source verification',evidence=dict(d['acquisition'],data_commit=ref,rows=n)))
    n=len(read(N)['items']) if N.exists() else 0
    assert counts(c,s,i)==(335+bool(n),532211+n,20863+n,246+bool(n))
    assert len({x['id'] for x in s['entries']})==len(s['entries'])
    for p,d in zip(('collections.json','sources.json','research-intake.json'),(c,s,i)):write(R/p,d)
if __name__=='__main__':
    if sys.argv[1]=='normalize':normalize(*sys.argv[2:])
    elif sys.argv[1]=='register':register()
    else:raise ValueError('unknown mode')
