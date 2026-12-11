#!/usr/bin/env python3
"""TB086: normalize source-local Serres leaves and register only after numeric QA."""
import sys
from pathlib import Path
from collections import Counter
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
P=Path('docs/atlas-04/elstat_refugees_1923_table_iv_p67_68_serres_sidirokastro.json')
E=A/'tb086-serres-remainder-reviewed.json'
RIGHTS='ELSTAT factual statistical data with attribution; no reproduced page images'
TERMS='https://www.statistics.gr/en/web/guest/european-statistics-terms'
def counts(c,s,i):
    return len(c['collections']),sum(x['count'] for x in c['collections']),len(s['entries']),len(i['entries'])
def normalize(pdf):
    d=read(E); src=d['source']
    assert digest(pdf)==src['pdf_sha256']=='caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8'
    assert Path(pdf).stat().st_size==41709067
    assert not P.exists()
    c=read(R/'collections.json'); assert len(c['collections'])==329
    existing=set()
    for col in c['collections']:
        p=Path(col.get('origin_path') or ('docs/'+col['path']))
        if not p.name.startswith('elstat_refugees_1923_table_iv_'):continue
        for s in read(p)['series']:
            existing.add(s['indicator'])
            assert not (s['dimensions'].get('prefecture')=='Σερρών' and s['dimensions'].get('province') in ('Σερρών','Σιδηροκάστρου'))
    groups=set();leaves=set();rows=[];excluded=[];subchecks=0;totals={'SER':[0,0,0],'SID':[0,0,0]}
    for g in d['groups']:
        district,kind,num,page,heading,leaf=g[:6]; k=(district,kind,num)
        assert k not in groups and page in (67,68);groups.add(k)
        actual=[sum((r[j] or 0) for r in leaf) for j in (2,3,4)]
        if len(g)==7:
            assert actual==g[6];subchecks+=1
        for col,v in enumerate(actual):totals[district][col]+=v
        province=d['district_names'][district]
        for ri,name,m,f,t in leaf:
            key=(*k,ri);assert key not in leaves;leaves.add(key)
            assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(('Άρρενες','Θήλεις','Σύνολο'),(m,f,t)),1):
                attr=dict(table='IV',pdf_page=page,printed_page=page-21,prefecture='Σερρών',province=province,province_kind='subdistrict',community_number=num,printed_number=num,administrative_heading=heading,administrative_kind=kind,settlement=name,settlement_name_status='provisional_transcription',level='settlement',measure=measure,row_in_community=ri,column=col)
                if v is None:
                    assert (district,num,ri,col)==('SID',3,2,2)
                    excluded.append(dict(attr,raw='—',reason='printed dash; not reported zero'));continue
                assert type(v) is int and v>=0
                ind=f'ELSTAT:REF1923:IV:SER:{district}:{kind}:{num}:{ri}:{col}'
                assert ind not in existing
                s=obs(ind,f'{measure} πρόσφυγες — {name} [προσωρινή ανάγνωση], {province} (1923)','persons',1923,v,str(v),src['url']+f'#page={page}',RIGHTS,TERMS,f'ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}','Source-local historical leaf; all names provisional; printed dash excluded; sex and total measures not additive.',attr)
                s['frequency']='census';rows.append(s)
    assert (len(groups),len(leaves),len(rows),len(excluded),subchecks)==(30,80,239,1,19)
    assert len({x['indicator'] for x in rows})==239
    assert totals=={'SER':[6345,7177,13522],'SID':[1580,1594,3174]}
    prior=read('docs/atlas-04/elstat_refugees_1923_table_iv_p66_67_zichni_nigrita.json')['combined_district_total']
    assert [prior[j]+sum(v[j] for v in totals.values()) for j in range(3)]==[11931,12917,24848]
    write(P,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[67,68],visual_review=src['visual_review'],name_review=d['name_review']),series=rows,excluded=excluded,counts=dict(rows=239,series=239,settlements=80,excluded_cells=1),district_totals=totals,printed_prefecture_total=[11931,12917,24848],scope='Remaining two Serres districts; complete prefecture arithmetic reconciles with prior batch; source-local provisional names.',policy=d['policy']))
    print('TB086_SERRES_LEAF_PASS',len(rows),len(leaves),totals)
def register():
    c,s,i=[read(R/p) for p in ('collections.json','sources.json','research-intake.json')]
    assert counts(c,s,i)==(329,531500,20152,240)
    d=read(P); k=P.stem;rows=d['series'];ref=git('rev-parse','HEAD');blob=git('rev-parse',ref+':'+str(P))
    assert git('hash-object',str(P))==blob and len(rows)==239
    assert k not in {x['id'] for x in c['collections']}
    label='ΕΛΣΤΑΤ — πρόσφυγες 1923: Σέρρες και Σιδηρόκαστρο'
    c['collections'].append(dict(id=k,label=label,path=str(P).removeprefix('docs/'),adapter='external_economics',domain='social',commit=ref,blob=blob,rights=RIGHTS,count=239,unit='observations',origin_path=str(P)))
    s['entries'].extend(dict(id=k+':'+x['indicator'],collection=k,url=x['source'],rights=RIGHTS,terms=TERMS,kind='official_statistical_source') for x in rows);s['counts'][k]=239
    i['entries'].append(dict(id=k.replace('_','-'),title=label,url=rows[0]['source'],domain='social',coverage='1923',scope=d['scope'],status='integrated',rights=RIGHTS,collection=k,provenance={'type':'official_statistical_source','batch':'ATLAS-MASTER-TB-086'},retrieval='Pinned PDF artifact; two assistant visual reads; provisional names',evidence=dict(d['acquisition'],data_commit=ref,rows=239)))
    assert counts(c,s,i)==(330,531739,20391,241)
    assert len({x['id'] for x in s['entries']})==len(s['entries'])
    for p,v in zip(('collections.json','sources.json','research-intake.json'),(c,s,i)):write(R/p,v)
if __name__=='__main__':
    if sys.argv[1]=='normalize':normalize(sys.argv[2])
    elif sys.argv[1]=='register':register()
    else:raise ValueError('unknown mode')
