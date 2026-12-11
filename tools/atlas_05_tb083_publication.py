#!/usr/bin/env python3
"""TB083: import only the already acquired Olympias factual artifacts, never scans."""
import json, hashlib, re, sys, collections, unicodedata
from pathlib import Path
from urllib.parse import urlsplit, unquote
from atlas_05_tb047_publication import read, write, git, R, A
BASE='https://olympias.lib.uoi.gr/jspui/handle/123456789/'
CID='press_olympias_catalogue_083'
P=A/(CID+'.json')
RIGHTS='Source-attributed bibliographic facts only; item licences vary; no scans or fulltext copied'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s): return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c))
def counts(c,s,i): return (len(c['collections']),sum(x['count'] for x in c['collections']),len(s['entries']),len(i['entries']))
def ident(u):
    try:
        p=urlsplit(u)
        if p.hostname=='olympias.lib.uoi.gr':
            m=re.search(r'/123456789/(\d+)(?:/|$)',unquote(p.path))
            return m[1] if m else None
    except (ValueError,TypeError): pass
def normalize(root):
    root=Path(root)
    cp=root/'catalogue.json';ap=root/'acquisition.json'
    assert sha(cp)=='5ea9b91b5294ee865214f4610535d84c3564781386eb4030df7eca79a92560e2'
    assert sha(ap)=='f6d0823f0ea8d89850cc81220511ca71517126feb35a5d534e13a9ef96897167'
    c,a=read(cp),read(ap)
    reg=read(A/'ocr_reference_exclusion_registry_012.json')
    assert sha(A/'ocr_reference_exclusion_registry_012.json')==a['registry_sha256']
    assert len(reg['hashes'])==672
    items=c['items'];acq=a['results']
    assert len(items)==156==len({x['id'] for x in items})
    assert collections.Counter(x['family'] for x in items)=={'Ραμπαγάς':147,'Νέαι Χώραι':9}
    assert len(c['listing_pages'])==9 and sum(x['items'] for x in c['listing_pages'])==156
    assert len(acq)==14==len({x['sha256'] for x in acq}) and not a['failures']
    assert sum(x['pages'] for x in acq)==129 and sum(x['bytes'] for x in acq)==19240903
    fields=[f for x in acq for f in x['fields']]
    assert len(fields)==4 and {x['id'] for x in acq if x['fields']}=={'39973','39974'}
    for method in ('baseline','preprocessed','consensus'):
        score=dict(exact=sum(f[method]==f['expected'] for f in fields),wrong=sum(bool(f[method]) and f[method]!=f['expected'] for f in fields),abstained=sum(not f[method] for f in fields))
        assert score==a['scores'][method]
    b=read(A/'tb081-rampagas-acquisition.json')
    prev={x['id'].rsplit('-',1)[1]:x for x in b['entries']}
    byid={x['id']:x for x in items}
    assert set(prev)<=set(byid) and not set(prev)&{x['id'] for x in acq}
    acquired={x['id']:x for x in acq};assert set(acquired)<=set(byid)
    assert all(all(x[k]==byid[x['id']][k] for k in ('family','catalogue','issue_as_catalogued','year_as_catalogued')) for x in acq)
    c0,s0,i0=[read(R/p) for p in ('collections.json','sources.json','research-intake.json')]
    assert counts(c0,s0,i0)==(325,530874,19526,236)
    assert not P.exists() and CID not in {x['id'] for x in c0['collections']}
    # Source-local identity: scan all registered press data and registry URLs, including HTTP and bitstream aliases.
    target=set(byid);overlap=set()
    for x in s0['entries']+i0['entries']:
        k=ident(x.get('url',''))
        if k in target: overlap.add(k)
    related=[]
    for col in c0['collections']:
        if col['domain']!='press': continue
        raw=(Path('docs')/col['path']).read_text()
        for k in re.findall(r'olympias\.lib\.uoi\.gr[^"\s]*?/123456789/(\d+)',raw):
            if k in target: overlap.add(k)
        if any(t in norm(raw) for t in ('ραμπαγ','νεαι χωραι','rampag','rambag')): related.append(col['id'])
    assert not overlap, sorted(overlap)
    rows=[]
    for x in items:
        k=x['id'];assert re.fullmatch(r'\d+',k) and x['catalogue']==BASE+k
        assert x['whole_issue_verified'] is False and x['fulltext_stored'] is False
        assert type(x['issue_as_catalogued']) is int and x['issue_as_catalogued']>0
        assert x['year_as_catalogued'] is None or 1800<=x['year_as_catalogued']<=1930
        assert x['collection']==BASE+('32627' if x['family']=='Ραμπαγάς' else '39960')
        evidence=None
        if k in acquired:
            y=acquired[k];assert ident(y['source'])==k and not y['original_retained']
            assert y['rights_links']==['http://creativecommons.org/licenses/by-nc-nd/3.0/us/']
            evidence=dict(run=48681245196,artifact=16470544326,source=y['source'],bytes=y['bytes'],pdf_pages=y['pages'],sha256=y['sha256'],sha1=y['sha1'],rights_links=y['rights_links'])
        elif k in prev:
            y=prev[k];assert ident(y['source'])==k
            evidence=dict(run=b['run'],artifact=b['artifact'],source=y['source'],bytes=y['bytes'],pdf_pages=y['pages'],sha256=y['sha256'],sha1=y['sha1'],rights_links=['https://creativecommons.org/licenses/by-nc-nd/3.0/us/'] if k=='32701' else [])
        rows.append(dict(**x,acquisition=evidence,identity_status='source_local_not_canonical',item_rights='CC BY-NC-ND 3.0 US as catalogued' if evidence and evidence['rights_links'] else 'Item-specific rights not independently reviewed'))
    assert sum(x['year_as_catalogued'] is None for x in rows)==21
    assert sum(x['acquisition'] is not None for x in rows)==17
    write(P,dict(schema=1,kind='olympias_catalogue_attestation',rights=RIGHTS,terms=BASE+'32627',whole_issue_count=None,ocr=None,items=rows,acquisition=dict(run=48681245196,artifact=16470544326,catalogue_sha256=sha(cp),report_sha256=sha(ap),prior_run=b['run'],listing_pages=c['listing_pages']),scope='Provider-local catalogue objects, not verified whole issues. Cross-provider bibliographic equivalence not asserted. Unknown years remain null.',dedup=dict(exact_provider_matches=0,related_existing_collections=related,cross_provider_identity='unresolved')))
    # Preserve the raw factual results (not the PDF bytes or rendered crops).
    (A/'tb083-olympias-acquisition.json').write_bytes(ap.read_bytes())
    hashes=set();urls=set()
    for x in acq:
        hashes.update([x['sha256'],x['sha1']]);urls.update([x['source'],x['catalogue']])
        if x.get('page_sha256'): hashes.add(x['page_sha256'])
        for f in x['fields']: hashes.update([f['crop_sha256'],f['processed_sha256']])
    assert len(hashes)==38 and not hashes&set(reg['hashes'])
    assert all(re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',x) for x in hashes)
    reg['hashes']=sorted(set(reg['hashes'])|hashes)
    reg['urls']=sorted(set(reg['urls'])|urls)
    labels=['Νέαι Χώραι','Neai Chorai','Neai Chorai periodical']
    reg['labels']=sorted(set(reg['labels'])|set(labels))
    reg['known_alias_groups'].append(labels)
    reg.setdefault('evaluated_acquisition_manifests',[]).append(dict(path='tb083-olympias-acquisition.json',report_sha256=sha(ap),run=48681245196,artifact=16470544326,title='Νέαι Χώραι',fields=4,scores=a['scores'],source_only_exclusion='12 additional Rampagas PDFs',new_hashes=38))
    reg['scope']+='; TB082 14 acquired sources and evaluated page/crop hashes excluded, including Neai Chorai family. Only two new-family PDFs received OCR evaluation.'
    assert len(reg['hashes'])==710
    write(A/'ocr_reference_exclusion_registry_013.json',reg)
    # New strict adapter; unknown catalogue date is never filled from filename.
    path=R/'search-core.js';text=path.read_text();marker=' case "press_legacy_catalogue":{'
    assert text.count(marker)==1 and 'case "press_olympias_catalogue"' not in text
    adapter=""" case "press_olympias_catalogue":{
  const base="https://olympias.lib.uoi.gr/jspui/handle/123456789/";
  if(d.schema!==1||d.kind!=="olympias_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid Olympias catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^\\d+$/.test(x.id)||seen.has(x.id)||x.catalogue!==base+x.id||!["Ραμπαγάς","Νέαι Χώραι"].includes(x.family)||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||!Number.isInteger(x.issue_as_catalogued)||x.issue_as_catalogued<1||(x.year_as_catalogued!==null&&(!Number.isInteger(x.year_as_catalogued)||x.year_as_catalogued<1800||x.year_as_catalogued>1930))||!x.item_rights)throw Error("Invalid Olympias item");
   const e=x.acquisition;
   if(e!==null&&(!Number.isInteger(e.pdf_pages)||e.pdf_pages<1||!Number.isInteger(e.bytes)||e.bytes<1||! /^[a-f0-9]{64}$/.test(e.sha256)||!e.source.startsWith("https://olympias.lib.uoi.gr/jspui/bitstream/123456789/"+x.id+"/")))throw Error("Invalid Olympias evidence");
   seen.add(x.id);
   add(x.id,x.family+" — αρ. "+x.issue_as_catalogued,"Καταλογογραφική εγγραφή · "+(x.year_as_catalogued??"άγνωστη χρονολογία")+(e?" · "+e.pdf_pages+" σελίδες PDF (ανάκτηση επιβεβαιωμένη)":" · PDF μη ελεγμένο")+" · Πλήρες φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",x.catalogue,{year:x.year_as_catalogued,rights:c.rights+" · "+x.item_rights,terms:e?.rights_links?.[0]||x.catalogue,attribution:"Πανεπιστήμιο Ιωαννίνων / Ολυμπιάς",status:"olympias_catalogue_attestation",keywords:["εφημερίδα τύπος",x.id,x.collection]});
  }
 }break;
"""
    path.write_text(text.replace(marker,adapter+marker),encoding='utf-8')
    print('TB083_NORMALIZED',json.dumps(dict(rows=len(rows),pdf_evidence=17,new_hashes=38,unresolved_years=21,related_collections=related),ensure_ascii=False))
def register():
    c,s,i=[read(R/p) for p in ('collections.json','sources.json','research-intake.json')]
    assert counts(c,s,i)==(325,530874,19526,236)
    data=read(P);rows=data['items'];ref=git('rev-parse','HEAD');blob=git('rev-parse',ref+':'+str(P))
    assert git('hash-object',str(P))==blob and len(rows)==156
    label='Ολυμπιάς — Ραμπαγάς και Νέαι Χώραι (κατάλογος)'
    c['collections'].append(dict(id=CID,label=label,path=str(P).removeprefix('docs/'),adapter='press_olympias_catalogue',domain='press',commit=ref,blob=blob,rights=RIGHTS,count=156,unit='catalogue objects, not verified issues',origin_path=str(P)))
    s['entries'].extend(dict(id=CID+':'+x['id'],collection=CID,url=x['catalogue'],rights=RIGHTS+'; '+x['item_rights'],terms=(x['acquisition']['rights_links'][0] if x['acquisition'] and x['acquisition']['rights_links'] else x['catalogue']),kind='provider_catalogue_attestation') for x in rows)
    s['counts'][CID]=156
    i['entries'].append(dict(id=CID.replace('_','-'),title=label,url=BASE+'32627',domain='press',coverage='1888–1930 (selected catalogue objects; some dates unresolved)',scope=data['scope'],status='integrated',rights=RIGHTS,collection=CID,provenance={'type':'provider_catalogue_attestation','batch':'ATLAS-MASTER-TB-083'},retrieval='Pinned factual artifact; no new PDF download',evidence=dict(data['acquisition'],data_commit=ref,rows=156)))
    assert counts(c,s,i)==(326,531030,19682,237) and len({x['id'] for x in s['entries']})==len(s['entries'])
    for p,d in zip(('collections.json','sources.json','research-intake.json'),(c,s,i)):write(R/p,d)
if __name__=='__main__':
    if sys.argv[1]=='normalize':normalize(sys.argv[2])
    elif sys.argv[1]=='register':register()
    else:raise ValueError('unknown mode')
