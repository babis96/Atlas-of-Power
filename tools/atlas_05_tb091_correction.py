#!/usr/bin/env python3
"""Restore only directly re-read Kilkis total cells; preserve all clipped cells."""
import sys,copy,collections
from pathlib import Path
from atlas_05_tb047_publication import read,write,digest,git,A,R
P=Path('docs/atlas-04/elstat_refugees_1923_table_iv_p38_40_kilkis.json')
E=A/'tb091-kilkis-review.json'
OUT=Path('/tmp/tb091-correction');OUT.mkdir(parents=True,exist_ok=True)
def norm(pdf):
    e=read(E);assert digest(pdf)==e['source']['pdf_sha256'] and Path(pdf).stat().st_size==e['source']['bytes']
    assert git('hash-object',str(P))==e['kilkis']['original_blob']
    d=read(P);assert len(d['series'])==224 and len(d['excluded'])==112
    g=collections.defaultdict(dict)
    for x in d['series']:
        a=x['dimensions'];key=(a['community_number'],a['row_in_community']);col=a['column']
        assert col in (1,2) and col not in g[key]
        g[key][col]=x
    assert len(g)==112 and all(set(x)=={1,2} for x in g.values())
    rows=[];verified=set()
    for x in e['kilkis']['groups']:
        no,page=x['community'],x['page'];assert page in (39,40)
        for ri,v in enumerate(x['totals'],1):
            key=(no,ri);assert key not in verified;verified.add(key)
            m,f=g[key][1],g[key][2];a=m['dimensions']
            assert a['pdf_page']==f['dimensions']['pdf_page']==page and a['settlement']==f['dimensions']['settlement']
            assert m['observations'][0]['value']+f['observations'][0]['value']==v
            y=copy.deepcopy(m);stem=m['indicator'].rsplit(':',1)[0]
            y['indicator']=stem+':3';y['title']=y['title'].replace('Άρρενες πρόσφυγες','Σύνολο πρόσφυγες',1)
            y['scope']='Settlement leaf; historical spelling provisional; alternative measures not additive; total visually re-read from printed cell.'
            y['dimensions'].update(measure='Σύνολο',column=3,total_visual_review='second_assistant_visual_read')
            y['observations'][0].update(value=v,raw=str(v),state='reported_value',attributes=copy.deepcopy(y['dimensions']))
            rows.append(y)
    assert len(rows)==97 and sum(x['observations'][0]['value'] for x in rows)==18431
    excluded=[]
    for x in d['excluded']:
        if x['pdf_page']==38:excluded.append(x)
        else:
            assert any(q['dimensions']['community_number']==x['community_number'] and q['dimensions']['settlement']==x['settlement'] and q['dimensions']['pdf_page']==x['pdf_page'] for q in rows)
    assert len(excluded)==15 and all(k[0] in (1,2) for k in set(g)-verified)
    d['series'].extend(rows);d['excluded']=excluded
    d['counts'].update(rows=321,series=321,excluded_cells=15)
    d['visual_review_tb091']=dict(source=E.name,source_sha256=digest(E),new_reported_totals=97,new_total_sum=18431,remaining_clipped_cells=15)
    d['policy']='Historical spelling provisional. Sex columns retained. Totals for pages 39–40 visually re-read and reconciled; page 38 totals withheld. No computed totals asserted as observed.'
    assert len({x['indicator'] for x in d['series']})==321
    write(P,d);print('TB091_KILKIS_REVIEW_PASS',97,18431)
def register():
    c,s,i=[read(R/x) for x in ('collections.json','sources.json','research-intake.json')]
    assert (len(c['collections']),sum(x['count'] for x in c['collections']),len(s['entries']),len(i['entries']))==(339,532455,21107,250)
    d=read(P);k=P.stem;ref=git('rev-parse','HEAD');blob=git('rev-parse',ref+':'+str(P));assert git('hash-object',str(P))==blob
    co=next(x for x in c['collections'] if x['id']==k);assert co['count']==224;co.update(count=321,commit=ref,blob=blob)
    ids={x['id'] for x in s['entries']};rows=[x for x in d['series'] if x['dimensions']['column']==3];assert len(rows)==97
    for x in rows:
        ident=k+':'+x['indicator'];assert ident not in ids
        s['entries'].append(dict(id=ident,collection=k,url=x['source'],rights=x['rights'],terms=x['terms'],kind='official_statistical_source'));ids.add(ident)
    s['counts'][k]=321
    it=next(x for x in i['entries'] if x.get('collection')==k);it['scope']=d['policy'];it['evidence'].update(rows=321,data_commit=ref,visual_review_tb091=d['visual_review_tb091'])
    assert len(s['entries'])==len(ids)==21204 and sum(x['count'] for x in c['collections'])==532552
    for p,v in zip(('collections.json','sources.json','research-intake.json'),(c,s,i)):write(R/p,v)
def audit():
    e=read(E);p=read(A/'tb091-national-audit.json');assert p['national']==[351312,435108,765853] and p['observations']==8132 and len(p['issues'])==118
    c=read(R/'collections.json')['collections'];cc=[x for x in c if x['id'].startswith('elstat_refugees_1923_table_iv_')]
    assert len(cc)==64 and sum(x['count'] for x in cc)==8229
    pref=collections.defaultdict(lambda:[0,0,0]);ids=set();groups=collections.defaultdict(dict)
    for co in cc:
        path=Path(co.get('origin_path') or ('docs/'+co['path']));assert git('hash-object',str(path))==co['blob']
        d=read(path);assert len(d['series'])==co['count']
        for x in d['series']:
            a=x['dimensions'];ind=x['indicator'];assert ind not in ids;ids.add(ind)
            k=('Άρρενες','Θήλεις','Σύνολο').index(a['measure']);v=x['observations'][0]['value']
            pref[a['prefecture']][k]+=v;key=(co['id'],ind.rsplit(':',1)[0]);assert k not in groups[key];groups[key][k]=v
    expected={name:[m,f,t] for name,m,f,t in e['prefecture_reference']['rows']};assert set(pref)==set(expected) and len(expected)==33
    delta={k:[a-b for a,b in zip(pref[k],expected[k])] for k in expected}
    bad={k:v for k,v in delta.items() if any(v)}
    sums=[sum(v[j] for v in pref.values()) for j in range(3)]
    missing=[dict(collection=k[0],leaf=k[1],values=v) for k,v in groups.items() if 2 not in v or v.get(0,0)+v.get(1,0)!=v.get(2)]
    assert len(ids)==8229 and sums==[351312,435108,784284] and len(missing)==21
    assert bad=={'Λαρίσης':[-1,1,0],'Θεσσαλονίκης':[0,0,-2067],'Αιτωλίας και Ακαρνανίας':[0,-11,-80]}
    write(OUT/'national-after-review.json',dict(schema=1,observations=len(ids),unique_indicators=len(ids),collections=64,national=sums,reference=[351313,435118,786431],delta=[-1,-10,-2147],prefectures=dict(pref),reference_prefectures=expected,discrepant_prefectures=bad,unresolved_leaf_cells=missing,arithmetic_only_completion=dict(national=[351312,435119,786431],delta=[-1,1,0],not_indexed=True,reason='21 withheld cells, one remaining sex discrepancy'),status='partial_direct_visual_repair_not_full_national_certification'))
    print('TB091_CORRECTION_PASS',len(ids),sums,'unresolved',len(missing))
if __name__=='__main__':
    if sys.argv[1]=='normalize':norm(sys.argv[2])
    elif sys.argv[1]=='register':register()
    elif sys.argv[1]=='audit':audit()
    else:raise ValueError('unknown mode')
