#!/usr/bin/env python3
"""TB084: publish independently validated successful subset of a partial acquisition."""
import re, json, collections, sys
from pathlib import Path
from urllib.parse import urlsplit,unquote
from atlas_05_tb047_publication import read,write,digest,git,A,R
CID='press_olympias_catalogue_084'
P=A/(CID+'.json')
BASE='https://olympias.lib.uoi.gr/jspui/handle/123456789/'
RIGHTS='Source-attributed bibliographic facts only; item licences vary; no scans or fulltext copied'
def counts(c,s,i):return (len(c['collections']),sum(x['count'] for x in c['collections']),len(s['entries']),len(i['entries']))
def ident(u):
    try:
        p=urlsplit(u)
        if p.hostname=='olympias.lib.uoi.gr':
            m=re.search(r'/123456789/(\d+)(?:/|$)',unquote(p.path))
            return m[1] if m else None
    except (ValueError,TypeError):pass
def normalize(root):
    cp=Path(root)/'catalogue.json';ap=Path(root)/'acquisition.json'
    assert digest(cp)=='354831002be1dc72f09bf5a6660db57478248267dcaf901264c72b9e6171f21d'
    assert digest(ap)=='cd88ef2ee4fa3cdabe3a9fe3ca6fd1f8759585e932b01822c024c1b18e2eee1e'
    d,a=read(cp),read(ap)
    reg=read(A/'ocr_reference_exclusion_registry_013.json')
    assert len(reg['hashes'])==710 and digest(A/'ocr_reference_exclusion_registry_013.json')==a['registry_sha256']
    assert len(d['catalogues'])==2 and all(x['pagination_complete'] and sum(p['items'] for p in x['listing_pages'])==len(x['items']) for x in d['catalogues'])
    assert d['failures']==[{'collection':'27693','error':'HTTPError: HTTP Error 500: 500'}]
    items=[x for c in d['catalogues'] for x in c['items']]
    assert len(items)==59==len({x['id'] for x in items})
    assert collections.Counter(x['family'] for x in items)=={'Les Balkans':49,'Εθνικός κήρυξ':10}
    byid={x['id']:x for x in items}
    acq={x['id']:x for x in a['results']}
    assert set(acq)=={'38650','37888','4219','3961'} and len({x['sha256'] for x in acq.values()})==4
    assert sum(x['pages'] for x in acq.values())==256 and sum(x['bytes'] for x in acq.values())==21051669
    assert {x['id'] for x in a['failures']}=={'38727','37727','5391','5032'} and len(a['failures'])==4
    assert sum('diagnostic' in x for x in acq.values())==2
    for x in acq.values():
        assert all(x[k]==byid[x['id']][k] for k in ('family','catalogue','collection','year_as_catalogued','volume_as_catalogued','issue_as_catalogued'))
        assert ident(x['source'])==x['id'] and not x['original_retained']
        assert x['rights_links'] in (['http://creativecommons.org/licenses/by-nc-nd/3.0/us/'],['http://creativecommons.org/licenses/by/4.0/'])
        if 'diagnostic' in x:
            z=x['diagnostic'];assert z['reference']=='catalogue_year_not_visual_ground_truth' and z['expected']==x['year_as_catalogued']
            assert all(y['expected_present'] and z['expected'] in y['year_candidates'] for y in z['arms'].values())
    c,s,i=[read(R/p) for p in ('collections.json','sources.json','research-intake.json')]
    assert counts(c,s,i)==(327,531234,19886,238)
    target=set(byid);overlap={ident(x.get('url','')) for x in s['entries']+i['entries']}&target
    for col in c['collections']:
        if col['domain']=='press':
            overlap.update(set(re.findall(r'olympias\.lib\.uoi\.gr[^"\s]*?/123456789/(\d+)',(Path('docs')/col['path']).read_text()))&target)
    assert not overlap, sorted(overlap)
    rows=[]
    for x in items:
        assert re.fullmatch(r'\d+',x['id']) and x['catalogue']==BASE+x['id'] and x['collection']==BASE+('37724' if x['family']=='Les Balkans' else '27699')
        assert x['whole_issue_verified'] is False and x['fulltext_stored'] is False
        for key in ('year_as_catalogued','volume_as_catalogued'):assert x[key] is None or type(x[key]) is int
        assert x['issue_as_catalogued'] is None or re.fullmatch(r'(?:\d+(?:\s*[-–]\s*\d+)?|[IVX]+(?:\s+triemestre)?)',x['issue_as_catalogued'])
        e=acq.get(x['id']);evidence=None
        if e:
            evidence=dict(run=48684649871,artifact=16473142700,source=e['source'],bytes=e['bytes'],pdf_pages=e['pages'],sha256=e['sha256'],sha1=e['sha1'],rights_links=e['rights_links'])
        rights=('CC BY 4.0 as catalogued' if e['rights_links'][0].endswith('/by/4.0/') else 'CC BY-NC-ND 3.0 US as catalogued') if e else 'Item-specific rights not independently reviewed'
        rows.append(dict(**x,acquisition=evidence,identity_status='source_local_not_canonical',item_rights=rights))
    assert sum(x['year_as_catalogued'] is None for x in rows)==10
    write(P,dict(schema=1,kind='olympias_periodical_catalogue_attestation',rights=RIGHTS,whole_issue_count=None,ocr=None,items=rows,acquisition=dict(run=48684649871,artifact=16473142700,overall_run='failure_partial_acquisition',catalogue_sha256=digest(cp),report_sha256=digest(ap),listing_pages=[p for x in d['catalogues'] for p in x['listing_pages']]),scope='Two complete provider catalogue listings; not verified complete issues; unknown fields retained; no inter-provider identity equivalence asserted.',dedup=dict(exact_provider_matches=0,cross_provider_identity='unresolved'),failures=dict(catalogues=d['failures'],pdfs=a['failures'])))
    (A/'tb084-press-acquisition.json').write_bytes(ap.read_bytes())
    hashes=set();urls=set()
    for x in acq.values():
        hashes.update([x['sha256'],x['sha1']]);urls.update([x['source'],x['catalogue']])
        if 'diagnostic' in x:hashes.update([x['diagnostic']['page_sha256'],x['diagnostic']['crop_sha256']])
    assert len(hashes)==12 and not hashes&set(reg['hashes'])
    assert all(re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',x) for x in hashes)
    reg['hashes']=sorted(set(reg['hashes'])|hashes);reg['urls']=sorted(set(reg['urls'])|urls)
    families=[['Les Balkans','Les Balkans revue mensuelle'],['Εθνικός κήρυξ','Ethnikos Kiryx']]
    reg['labels']=sorted(set(reg['labels'])|{x for g in families for x in g});reg['known_alias_groups'].extend(families)
    reg.setdefault('evaluated_acquisition_manifests',[]).append(dict(path='tb084-press-acquisition.json',report_sha256=digest(ap),run=48684649871,artifact=16473142700,new_hashes=12,scope='Four source PDFs; two catalogue-year OCR diagnostics, no independent holdout; no scans retained'))
    reg['scope']+='; TB084 excludes all four newly acquired PDFs and two diagnostic page/crop pairs and their title families.'
    assert len(reg['hashes'])==722
    write(A/'ocr_reference_exclusion_registry_014.json',reg)
    path=R/'search-core.js';text=path.read_text();marker=' case "press_olympias_catalogue":{'
    assert text.count(marker)==1 and 'case "press_olympias_periodical_catalogue"' not in text
    adapter=""" case "press_olympias_periodical_catalogue":{
  const base="https://olympias.lib.uoi.gr/jspui/handle/123456789/";
  if(d.schema!==1||d.kind!=="olympias_periodical_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid Olympias periodical catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^\\d+$/.test(x.id)||seen.has(x.id)||x.catalogue!==base+x.id||!["Les Balkans","Εθνικός κήρυξ"].includes(x.family)||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||!x.item_rights)throw Error("Invalid Olympias periodical item");
   if(x.collection!==base+(x.family==="Les Balkans"?"37724":"27699")|| (x.year_as_catalogued!==null&&(!Number.isInteger(x.year_as_catalogued)||x.year_as_catalogued<1800||x.year_as_catalogued>1940))||(x.volume_as_catalogued!==null&&(!Number.isInteger(x.volume_as_catalogued)||x.volume_as_catalogued<1))||(x.issue_as_catalogued!==null&&!/^(?:\\d+(?:\\s*[-–]\\s*\\d+)?|[IVX]+(?:\\s+triemestre)?)$/.test(x.issue_as_catalogued)))throw Error("Invalid bibliographic fields");
   const e=x.acquisition;
   if(e!==null&&(!Number.isInteger(e.pdf_pages)||e.pdf_pages<1||!Number.isInteger(e.bytes)||e.bytes<1||! /^[a-f0-9]{64}$/.test(e.sha256)||!e.source.startsWith("https://olympias.lib.uoi.gr/jspui/bitstream/123456789/"+x.id+"/")))throw Error("Invalid acquisition evidence");
   seen.add(x.id);
   add(x.id,x.family+(x.volume_as_catalogued===null?"":" — τόμος "+x.volume_as_catalogued)+(x.issue_as_catalogued===null?"":" — αρ. "+x.issue_as_catalogued),"Καταλογογραφική εγγραφή · "+(x.year_as_catalogued??"άγνωστη χρονολογία")+(e?" · "+e.pdf_pages+" σελίδες PDF (ανάκτηση επιβεβαιωμένη)":" · PDF μη ελεγμένο")+" · Πλήρες φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",x.catalogue,{year:x.year_as_catalogued,rights:c.rights+" · "+x.item_rights,terms:e?.rights_links?.[0]||x.catalogue,attribution:"Πανεπιστήμιο Ιωαννίνων / Ολυμπιάς",status:"olympias_catalogue_attestation",keywords:["εφημερίδα περιοδικό τύπος",x.id,x.collection]});
  }
 }break;
"""
    path.write_text(text.replace(marker,adapter+marker),encoding='utf-8')
    print('TB084_PRESS_NORMALIZED',json.dumps(dict(rows=59,pdfs=4,hashes=722)))
def register():
    c,s,i=[read(R/p) for p in ('collections.json','sources.json','research-intake.json')]
    assert counts(c,s,i)==(328,531441,20093,239)
    data=read(P);rows=data['items'];ref=git('rev-parse','HEAD');blob=git('rev-parse',ref+':'+str(P))
    assert git('hash-object',str(P))==blob and len(rows)==59
    label='Ολυμπιάς — Les Balkans και Εθνικός κήρυξ (κατάλογος)'
    c['collections'].append(dict(id=CID,label=label,path=str(P).removeprefix('docs/'),adapter='press_olympias_periodical_catalogue',domain='press',commit=ref,blob=blob,rights=RIGHTS,count=59,unit='catalogue objects, not verified issues',origin_path=str(P)))
    s['entries'].extend(dict(id=CID+':'+x['id'],collection=CID,url=x['catalogue'],rights=RIGHTS+'; '+x['item_rights'],terms=(x['acquisition']['rights_links'][0] if x['acquisition'] else x['catalogue']),kind='provider_catalogue_attestation') for x in rows)
    s['counts'][CID]=59
    i['entries'].append(dict(id=CID.replace('_','-'),title=label,url=BASE+'37724',domain='press',coverage='1930–1940 and dates unresolved',scope=data['scope'],status='integrated',rights=RIGHTS,collection=CID,provenance={'type':'provider_catalogue_attestation','batch':'ATLAS-MASTER-TB-084'},retrieval='Pinned partial-run artifact; validated successful subset only',evidence=dict(data['acquisition'],data_commit=ref,rows=59)))
    assert counts(c,s,i)==(329,531500,20152,240) and len({x['id'] for x in s['entries']})==len(s['entries'])
    for p,d in zip(('collections.json','sources.json','research-intake.json'),(c,s,i)):write(R/p,d)
if __name__=='__main__':
    if sys.argv[1]=='normalize':normalize(sys.argv[2])
    elif sys.argv[1]=='register':register()
    else:raise ValueError('unknown mode')
