#!/usr/bin/env python3
"""Read-only nationwide census audit. Report discrepancies rather than invent values."""
import sys,json,hashlib,collections,re
from pathlib import Path
from atlas_05_tb047_publication import read,write,digest,A,R,git
E=A/'tb091-national-reference.json'
OUT=Path('/tmp/tb091/report');OUT.mkdir(parents=True,exist_ok=True)
def audit(pdf):
    e=read(E);assert digest(pdf)==e['source']['pdf_sha256'] and Path(pdf).stat().st_size==e['source']['bytes']
    assert all(m+f==t for _,m,f,t in e['regions'])
    assert [sum(x[j] for x in e['regions']) for j in (1,2,3)]==e['national']
    reg=read(R/'collections.json')['collections'];src=read(R/'sources.json')['entries']
    cc=[c for c in reg if c['id'].startswith('elstat_refugees_1923_table_iv_')]
    assert len(cc)==64 and sum(c['count'] for c in cc)==8132
    source_ids=collections.Counter(x['id'] for x in src)
    national=[0,0,0];pages=set();pref=collections.defaultdict(lambda:[0,0,0]);issues=[];totals=[];indicators=set();leaf_count=0;states=collections.Counter();row_count=0;page_totals=collections.defaultdict(lambda:[0,0,0])
    for c in cc:
        p=Path(c.get('origin_path') or ('docs/'+c['path']));d=read(p)
        if git('hash-object',str(p))!=c['blob']:issues.append(dict(collection=c['id'],error='blob_mismatch'))
        if len(d['series'])!=c['count']:issues.append(dict(collection=c['id'],error='collection_count_mismatch'))
        groups=collections.defaultdict(dict);sums=[0,0,0];seenpages=set()
        for x in d['series']:
            a=x['dimensions'];o=x['observations'];ind=x['indicator'];m=a.get('measure');col=a.get('column')
            if ind in indicators:issues.append(dict(collection=c['id'],error='duplicate_indicator',indicator=ind))
            indicators.add(ind)
            if source_ids[c['id']+':'+ind]!=1:issues.append(dict(collection=c['id'],error='missing_or_duplicate_registry_source',indicator=ind))
            if m not in ('Άρρενες','Θήλεις','Σύνολο') or len(o)!=1 or o[0].get('year')!=1923 or type(o[0].get('value')) is not int or o[0]['value']<0 or a.get('level')!='settlement':
                issues.append(dict(collection=c['id'],error='unexpected_series',indicator=ind));continue
            k=('Άρρενες','Θήλεις','Σύνολο').index(m);v=o[0]['value'];pg=a.get('pdf_page')
            if col!=k+1:issues.append(dict(collection=c['id'],error='column_measure_mismatch',indicator=ind,column=col))
            if type(pg) is not int or not 22<=pg<=73:issues.append(dict(collection=c['id'],error='unexpected_page',indicator=ind,page=pg))
            else:pages.add(pg);seenpages.add(pg);page_totals[pg][k]+=v
            # IDs are source-local; pair measures by final numeric suffix, not modern settlement spelling.
            stem,sep,suffix=ind.rpartition(':')
            if not sep or suffix!=str(k+1):issues.append(dict(collection=c['id'],error='indicator_suffix_not_measure',indicator=ind));stem=ind
            group=groups[stem]
            if k in group:issues.append(dict(collection=c['id'],error='duplicate_leaf_measure',indicator=ind))
            group[k]=v
            sums[k]+=v;national[k]+=v;pref[a.get('prefecture','<missing>')][k]+=v;row_count+=1;states[o[0].get('state','<missing>')]+=1
        for key,g in groups.items():
            if 2 not in g or g.get(0,0)+g.get(1,0)!=g.get(2):issues.append(dict(collection=c['id'],error='leaf_arithmetic_or_missing_total',key=key,values=g))
        leaf_count+=len(groups)
        totals.append(dict(collection=c['id'],rows=len(d['series']),leaves=len(groups),totals=sums,pages=sorted(seenpages),sha256=digest(p),delta_male_plus_female_minus_total=sums[0]+sums[1]-sums[2]))
    deltas=[a-b for a,b in zip(national,e['national'])]
    missing_pages=sorted(set(range(22,74))-pages)
    report=dict(schema=1,base=git('rev-parse','HEAD'),source=e['source'],collections=len(cc),observations=row_count,unique_indicators=len(indicators),source_local_leaf_groups=leaf_count,reported_states=dict(states),national=national,reference=e['national'],delta=deltas,missing_pdf_pages=missing_pages,prefecture_totals=dict(pref),page_totals=dict(page_totals),collection_totals=totals,issues=issues,regional_reference=e['regions'],regional_mapping_state='pending verified historic administrative mapping; no inferred group equivalence',status='national_arithmetic_pass_regional_review_pending' if not issues and not any(deltas) and not missing_pages and row_count==8132 else 'discrepancies_require_primary_source_review',policy='Missing sex cells treated as zero for arithmetic checks only; raw data unmodified. National agreement alone does not establish exact geographic completeness or correct toponyms.')
    write(OUT/'national-audit.json',report)
    print('TB091_NATIONAL',json.dumps({k:report[k] for k in ('collections','observations','unique_indicators','source_local_leaf_groups','national','reference','delta','missing_pdf_pages','status')},ensure_ascii=False),'issues',len(issues))
if __name__=='__main__':audit(sys.argv[1])
