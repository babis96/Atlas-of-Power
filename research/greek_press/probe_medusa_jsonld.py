"""Use official JSON-LD export, then probe only declared IIIF manifest links.
No image retrieval. Preserve each declared resource as a page candidate, never a newspaper issue."""
import json, pathlib, urllib.parse, urllib.request, time, collections
BASE='https://www.searchculture.gr/aggregator/edm/medusa/'
ITEMS=('000114-3_713manifest','000114-3_1728manifest','000114-3_1107manifest')
def host(url):return urllib.parse.urlsplit(url).hostname
def get_json(url, allowed):
    if urllib.parse.urlsplit(url).scheme!='https' or host(url) not in allowed:raise ValueError('host gate')
    req=urllib.request.Request(url,headers={'Accept':'application/json, application/ld+json','User-Agent':'AtlasOfPower metadata research/1.0'})
    with urllib.request.urlopen(req,timeout=25) as r:
        if host(r.geturl()) not in allowed:raise ValueError('redirect gate')
        data=r.read(16*1024*1024+1)
        if len(data)>16*1024*1024:raise ValueError('response limit')
    return json.loads(data)
def values(x):
    if x is None:return []
    if not isinstance(x,list):x=[x]
    return [v if isinstance(v,str) else v.get('@id') for v in x if isinstance(v,(str,dict))]
def extract(doc):
    graph=doc.get('@graph')
    if not isinstance(graph,list):raise ValueError('missing graph')
    resources={};services=set()
    for n in graph:
        types=values(n.get('@type'));uid=n.get('@id')
        if not isinstance(uid,str) or host(uid)!='medusa.libver.gr':continue
        if 'svcs:Service' in types:services.add(uid)
        if 'edm:WebResource' not in types:continue
        manifests=[x for x in values(n.get('isReferencedBy')) if x and host(x)=='medusa.libver.gr' and urllib.parse.urlsplit(x).path.endswith('/manifest')]
        srv=[x for x in values(n.get('has_service')) if x and host(x)=='medusa.libver.gr']
        if not manifests or not srv:continue
        if uid in resources:raise ValueError('duplicate web resource')
        resources[uid]={'resource_url':uid,'manifest_urls':sorted(set(manifests)),'service_urls':sorted(set(srv)),'kind':'declared_page_resource','whole_issue_verified':False}
    rows=sorted(resources.values(),key=lambda x:x['resource_url'])
    return rows,sorted({m for r in rows for m in r['manifest_urls']}),sum(all(s in services for s in r['service_urls']) for r in rows)
def canvas_count(doc):
    if doc.get('type')=='Manifest' and isinstance(doc.get('items'),list):
        items=doc['items']
        if not items or not all(isinstance(x,dict) and x.get('type')=='Canvas' and x.get('id') for x in items):raise ValueError('invalid v3 canvases')
        ids=[x['id'] for x in items];version=3
    elif doc.get('@type')=='sc:Manifest' and isinstance(doc.get('sequences'),list):
        items=[x for s in doc['sequences'] for x in s.get('canvases',[])]
        if not items or not all(x.get('@type')=='sc:Canvas' and x.get('@id') for x in items):raise ValueError('invalid v2 canvases')
        ids=[x['@id'] for x in items];version=2
    else:raise ValueError('not IIIF presentation manifest')
    if len(set(ids))!=len(ids):raise ValueError('duplicate canvas IDs')
    return {'version':version,'canvas_count':len(ids),'issue_count':None}
def main():
    out=pathlib.Path(__file__).parent/'iiif_013';out.mkdir(exist_ok=True)
    state=[]
    for ident in ITEMS:
        url=BASE+ident+'/json'
        try:
            rows,manifests,service_matches=extract(get_json(url,{'www.searchculture.gr','searchculture.gr'}))
            if not rows:raise ValueError('no declared page resources')
            rec={'item':ident,'source_url':url,'status':'metadata_pass','resource_count':len(rows),'services_matched':service_matches,'manifest_probes':[]}
            (out/(ident+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
            for m in manifests[:3]:
                try:rec['manifest_probes'].append({'url':m,'status':'live_pass',**canvas_count(get_json(m,{'medusa.libver.gr'}))})
                except Exception as e:rec['manifest_probes'].append({'url':m,'status':'unavailable','error':type(e).__name__+': '+str(e)[:200]})
                time.sleep(3)
            state.append(rec)
        except Exception as e:state.append({'item':ident,'status':'failed','error':str(e)[:200]})
        (out/'summary.json').write_text(json.dumps({'items':state,'note':'Resources and canvases are not newspaper issues; CC BY item rights must be retained for reuse.'},ensure_ascii=False,indent=2)+'\n')
        time.sleep(3)
if __name__=='__main__':main()
