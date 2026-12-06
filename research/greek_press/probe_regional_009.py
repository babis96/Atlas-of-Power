"""Official CC0 metadata probe for Medusa; workbook and portal structure only elsewhere."""
import json, pathlib, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
import harvest_ekt as h
import probe_press_sources as p
from audit_ekt import classify
OUT=pathlib.Path(__file__).resolve().parent/'targeted_probe_009'
MEDUSA='medusa'
SC='https://www.searchculture.gr/aggregator/edm/'
CKAN='https://data-admin.ekt.gr/api/3/action/package_show?id=medusa'
VIK='https://vikelaia-epapers.heraklion.gr/'+urllib.parse.quote('εφημερίδες')+'/'
def catalogue():
    # Download the separately published spreadsheet only if it is really XLSX and bounded.
    # Record structure only; do not redistribute catalogue pending source-specific rights review.
    req=urllib.request.Request(p.CATALOG,headers={'User-Agent':'AtlasOfPower metadata research/1.0'})
    with urllib.request.urlopen(req,timeout=30) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname!='library.parliament.gr':raise ValueError('unexpected host')
        info={'content_type':r.headers.get('Content-Type'),'content_length':r.headers.get('Content-Length')}
        head=r.read(8);info['signature_hex']=head.hex()
        if not head.startswith(b'PK\x03\x04'): return {'status':'not_xlsx',**info}
        limit=64*1024*1024
        if info['content_length'] and int(info['content_length'])>limit:return {'status':'too_large',**info}
        body=head+r.read(limit-len(head)+1)
        if len(body)>limit:return {'status':'too_large',**info}
        return {'status':'structure_verified',**info,**p.workbook_structure(body)}
def medusa():
    # Set name is a candidate based on the published provider URI. The actual OAI response
    # must confirm it by returning only matching provider identifiers.
    f=OUT/'medusa_metadata.json'
    state=json.loads(f.read_text()) if f.exists() else {'schema_version':1,'dataset':MEDUSA,'records':[],'token':'','done':False}
    rows={r['id']:r for r in state['records']}
    before=len(rows); pages=0; seen=set()
    for _ in range(3):
        if state['done']:break
        token=state['token']
        q={'verb':'ListRecords','resumptionToken':token} if token else {'verb':'ListRecords','metadataPrefix':'edm','set':MEDUSA}
        if token in seen:raise ValueError('repeat token')
        seen.add(token)
        data=p.fetch(h.BASE+'?'+urllib.parse.urlencode(q))
        records,nt=h.parse_page(data,MEDUSA)
        if nt and nt in seen:raise ValueError('repeat next token')
        for r in records:
            prefix='oai:searchculture.gr:/medusa/'
            if not r['id'].startswith(prefix):raise ValueError('unexpected provider')
            if r['deleted']:rows.pop(r['id'],None);continue
            r['source_url']=SC+'medusa/'+r['id'][len(prefix):]
            r['press_class']=classify(r)
            r['whole_issue_verified']=False
            r['fulltext_stored']=False
            rows[r['id']]=r
        state.update(records=sorted(rows.values(),key=lambda x:x['id']),token=nt,done=not nt)
        p.write(f,state);pages+=1
        if not nt:break
        time.sleep(3)
    from collections import Counter
    return {'status':'live_pass','stored_records':len(rows),'net_added':len(rows)-before,'pages':pages,'done':state['done'],'classes':dict(Counter(r['press_class'] for r in rows.values()))}
def ckan():
    d=json.loads(p.fetch(CKAN,2*1024*1024))
    if not d.get('success'):return {'status':'not_found'}
    r=d['result']
    return {'status':'found','name':r.get('name'),'license':r.get('license_id'),'resources':[{'name':x.get('name'),'url':x.get('url')} for x in r.get('resources',[])]}
def vikelaia():
    data=p.fetch(VIK,4*1024*1024).decode('utf-8','replace')
    # No article text or image retrieval, just detect the public catalogue structure.
    import re
    return {'status':'catalogue_page_retrieved','table_count':len(re.findall(r'<table\b',data,re.I)),'form_count':len(re.findall(r'<form\b',data,re.I)),'observed_issue_fields':all(x in data for x in ['Αριθμός Τεύχους','Ημερομηνία Έκδοσης'])}
def main():
    OUT.mkdir(exist_ok=True)
    results={}
    for name,fn in [('parliament_catalogue',catalogue),('medusa_ckan',ckan),('medusa_oai',medusa),('vikelaia_catalogue',vikelaia)]:
        try:results[name]=fn()
        except Exception as e:results[name]={'status':'failed_or_partial','error':type(e).__name__+': '+str(e)[:250]}
        p.write(OUT/'summary.json',results)
        print(name,json.dumps(results[name],ensure_ascii=False),flush=True)
if __name__=='__main__':main()
