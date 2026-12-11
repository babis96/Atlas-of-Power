#!/usr/bin/env python3
"""TB087: source-local statistical rows and verified alternate catalogue."""
import sys,re,hashlib,copy
from pathlib import Path
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
P=Path('docs/atlas-04/elstat_refugees_1923_table_iv_p69_70_trikala_fthiotida.json')
N=A/'press_neologos_openarchives_087.json'
H=A/'tb087-press-recovery.json'
G=A/'ocr_reference_exclusion_registry_015.json'
RIGHTS='ELSTAT factual statistical data with attribution; no reproduced page images'
PR='Source-attributed bibliographic facts only; item licences vary; no scans or fulltext copied'
TERMS='https://www.statistics.gr/en/web/guest/european-statistics-terms'
BASE='https://www.openarchives.gr/aggregator-openarchives/edm/uoi/000030-123456789_'
def counts(c,s,i):return len(c['collections']),sum(x['count'] for x in c['collections']),len(s['entries']),len(i['entries'])
def normalize(pdf,recovery):
    assert digest(pdf)=='caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8' and Path(pdf).stat().st_size==41709067
    assert digest(recovery)=='9eb0d62dd69c67f64b789b693f1d2b6b2fd59c279ddde759d14415b6b2c2baad'
    assert not any(p.exists() for p in (P,N,H,G))
    c,s,i=[read(R/x) for x in ('collections.json','sources.json','research-intake.json')]
    assert counts(c,s,i)==(330,531739,20391,241)
    d=read(A/'tb087-trikala-fthiotida-staged.json');src=d['source']
    existing=set()
    for col in c['collections']:
        p=Path(col.get('origin_path') or ('docs/'+col['path']))
        if not p.name.startswith('elstat_refugees_1923_table_iv_'):continue
        for x in read(p)['series']:
            existing.add(x['indicator'])
            assert x['dimensions'].get('prefecture') not in d['prefecture_names'].values()
    rows=[];excluded=[];leaves=set();groups_seen=set();totals={};pref={'TRI':[0,0,0],'FTH':[0,0,0]}
    for p,dc,province,printed,groups in d['districts']:
        total=[0,0,0]
        for g in groups:
            num,kind,page,heading,leaf=g[:5];key=(p,dc,kind,num)
            assert key not in groups_seen and page in (69,70);groups_seen.add(key)
            subtotal=[sum((r[j] or 0) for r in leaf) for j in (2,3,4)]
            if len(g)==6:assert subtotal==g[5]
            total=[a+b for a,b in zip(total,subtotal)]
            for ri,name,m,f,t in leaf:
                k=(*key,ri);assert k not in leaves;leaves.add(k)
                assert (m or 0)+(f or 0)==t
                for col,(measure,v) in enumerate(zip(('Άρρενες','Θήλεις','Σύνολο'),(m,f,t)),1):
                    a=dict(table='IV',pdf_page=page,printed_page=page-21,prefecture=d['prefecture_names'][p],province=province,province_kind='province',community_number=num,printed_number=num,administrative_heading=heading,administrative_kind=kind,settlement=name,settlement_name_status='provisional_transcription',level='settlement',measure=measure,row_in_community=ri,column=col)
                    if v is None:
                        excluded.append(dict(a,raw='—',reason='printed dash; not reported zero'));continue
                    assert type(v) is int and v>=0
                    ind=f'ELSTAT:REF1923:IV:{p}:{dc}:{kind}:{num}:{ri}:{col}'
                    assert ind not in existing
                    x=obs(ind,f'{measure} πρόσφυγες — {name} [προσωρινή ανάγνωση], {province} (1923)','persons',1923,v,str(v),src['url']+f'#page={page}',RIGHTS,TERMS,f'ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}','Source-local historical leaf; all names provisional; printed dash excluded; sex and total measures not additive.',a)
                    x['frequency']='census';rows.append(x)
        assert total==printed;totals[p+':'+dc]=total
        pref[p]=[a+b for a,b in zip(pref[p],total)]
    assert len(leaves)==43 and len(rows)==127 and len(excluded)==2 and len({x['indicator'] for x in rows})==127
    assert pref=={'TRI':[1619,2005,3624],'FTH':[3162,4354,7516]} and len(totals)==7
    write(P,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[69,70],visual_review=src['visual_review']),series=rows,excluded=excluded,counts=dict(rows=127,series=127,settlements=43,excluded_cells=2),district_totals=totals,prefecture_totals=pref,scope='Two complete prefectures; all names provisional.',policy=d['policy']))
    r=read(recovery);assert r['counts']==dict(pdfs=2,pages=143,catalogue=14,failures=0,independent_ocr_references=0) and r['failures']==[]
    reg=read(A/'ocr_reference_exclusion_registry_014.json');assert len(reg['hashes'])==722 and digest(A/'ocr_reference_exclusion_registry_014.json')==r['registry_sha256']
    h=set()
    for x in r['pdfs']:
        assert x['page_count_match'] and not x['prior_hash_match'] and not x['whole_issue_verified'] and not x['independent_holdout']
        assert re.fullmatch('[a-f0-9]{64}',x['sha256']) and re.fullmatch('[a-f0-9]{40}',x['sha1'])
        h.update((x['sha256'],x['sha1']))
    assert len(h)==4 and not h&set(reg['hashes']) and {x['id'] for x in r['pdfs']}=={'38727','5391'}
    reg['hashes']=sorted(set(reg['hashes'])|h)
    reg['urls']=sorted(set(reg['urls'])|{x['url'] for x in r['pdfs']})
    reg.setdefault('evaluated_acquisition_manifests',[]).append(dict(path=H.name,report_sha256=digest(recovery),run=48689525639,artifact=16474519394,new_hashes=4,scope='Two PDFs, no independent OCR'))
    reg['scope']+='; TB087 excludes recovered PDF hashes; no independent OCR holdout promoted.'
    assert len(reg['hashes'])==726
    H.write_bytes(Path(recovery).read_bytes());write(G,reg)
    staged={x['id']:x for x in read(A/'tb086-neologos-alternate-catalogue.json')['items']}
    ids={x['id'] for x in r['catalogue']};assert len(ids)==14 and ids==set(staged)
    overlap=set()
    for x in s['entries']+i['entries']:
        for m in re.finditer(r'123456789(?:_|/)(\d+)(?:\D|$)',str(x.get('url',''))):overlap.add(m[1])
    for co in c['collections']:
        if co['domain']=='press':
            for m in re.finditer(r'123456789(?:_|/)(\d+)(?:\D|$)',(Path('docs')/co['path']).read_text()):overlap.add(m[1])
    assert not ids&overlap
    items=[]
    for x in r['catalogue']:
        y=staged[x['id']]
        assert x['url']==BASE+x['id']==y['url'] and (x['volume'],x['issue'])==(y['volume'],y['issue'])
        assert x['year'] is None and not x['whole_issue_verified'] and re.fullmatch('[a-f0-9]{64}',x['html_sha256'])
        items.append(dict(x,family='Νεολόγου Εβδομαδιαία Επιθεώρησις',fulltext_stored=False,identity_status='source_local_not_canonical'))
    write(N,dict(schema=1,kind='neologos_alternate_catalogue_attestation',rights=PR,whole_issue_count=None,ocr=None,items=items,acquisition=dict(run=48689525639,artifact=16474519394,report_sha256=digest(recovery)),scope='14 verified OpenArchives records; no inferred year or distinct canonical issue count.'))
    path=R/'search-core.js';text=path.read_text();marker=' case "press_olympias_periodical_catalogue":{'
    assert text.count(marker)==1 and 'case "press_neologos_alternate_catalogue"' not in text
    adapter=""" case "press_neologos_alternate_catalogue":{
  const base="https://www.openarchives.gr/aggregator-openarchives/edm/uoi/000030-123456789_";
  if(d.schema!==1||d.kind!=="neologos_alternate_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count)throw Error("Invalid Neologos catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^\\d+$/.test(x.id)||seen.has(x.id)||x.url!==base+x.id||x.family!=="Νεολόγου Εβδομαδιαία Επιθεώρησις"||!Number.isInteger(x.volume)||x.volume<1||!Number.isInteger(x.issue)||x.issue<1||x.year!==null||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||! /^[a-f0-9]{64}$/.test(x.html_sha256))throw Error("Invalid Neologos item");
   seen.add(x.id);
   add(x.id,x.family+" — τόμος "+x.volume+" — αρ. "+x.issue,"Καταλογογραφική εγγραφή · άγνωστη χρονολογία · Πλήρες φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",x.url,{year:null,rights:c.rights,terms:x.url,attribution:"Πανεπιστήμιο Ιωαννίνων / OpenArchives",status:"provider_catalogue_attestation",keywords:["Νεολόγος εφημερίδα περιοδικό τύπος",x.id]});
  }
 }break;
"""
    path.write_text(text.replace(marker,adapter+marker),encoding='utf-8')
    print('TB087_NORMALIZED',127,14,726)
def register():
    c,s,i=[read(R/x) for x in ('collections.json','sources.json','research-intake.json')];assert counts(c,s,i)==(330,531739,20391,241)
    ref=git('rev-parse','HEAD')
    for p,n,label,domain,adapter,rights in [(P,127,'ΕΛΣΤΑΤ — πρόσφυγες 1923: Τρίκαλα και Φθιώτιδα–Φωκίδα','social','external_economics',RIGHTS),(N,14,'Νεολόγου Εβδομαδιαία Επιθεώρησις — OpenArchives','press','press_neologos_alternate_catalogue',PR)]:
        k=p.stem;d=read(p);rows=d['series'] if p==P else d['items'];assert len(rows)==n and k not in {x['id'] for x in c['collections']}
        blob=git('rev-parse',ref+':'+str(p));assert git('hash-object',str(p))==blob
        kind='official_statistical_source' if p==P else 'provider_catalogue_attestation'
        c['collections'].append(dict(id=k,label=label,path=str(p).removeprefix('docs/'),adapter=adapter,domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit='observations' if p==P else 'catalogue objects, not verified issues',origin_path=str(p)))
        for x in rows:
            ident=x['indicator'] if p==P else x['id'];url=x['source'] if p==P else x['url'];terms=TERMS if p==P else url
            s['entries'].append(dict(id=k+':'+ident,collection=k,url=url,rights=rights,terms=terms,kind=kind))
        s['counts'][k]=n
        i['entries'].append(dict(id=k.replace('_','-'),title=label,url=rows[0]['source'] if p==P else rows[0]['url'],domain=domain,coverage='1923' if p==P else 'dates unresolved',scope=d['scope'],status='integrated',rights=rights,collection=k,provenance={'type':kind,'batch':'ATLAS-MASTER-TB-087'},retrieval='Pinned artifacts and source verification',evidence=dict(d['acquisition'],data_commit=ref,rows=n)))
    assert counts(c,s,i)==(332,531880,20532,243)
    assert len({x['id'] for x in s['entries']})==len(s['entries'])
    for p,d in zip(('collections.json','sources.json','research-intake.json'),(c,s,i)):write(R/p,d)
if __name__=='__main__':
    if sys.argv[1]=='normalize':normalize(*sys.argv[2:])
    elif sys.argv[1]=='register':register()
    else:raise ValueError('unknown mode')
