"""Use manifest-native canvas order; old RDF URL probes are separate diagnostics."""
import json,pathlib,time,urllib.request,urllib.error
from image_probe_015 import (ROOT,ITEMS,OPENER,allowed,signature,load_json,painting,advertised_size,request,ocr)
OUT=ROOT/'qa_015b'
def prefix_probe(url):
    if not allowed(url):raise ValueError('host gate')
    result={'url':url}
    try:
        req=urllib.request.Request(url,headers={'Accept':'image/jpeg, image/png, image/tiff','User-Agent':'AtlasOfPower licensed OCR research/1.0'})
        with OPENER.open(req,timeout=30) as r:
            data=r.read(4096)
            result.update(http_status=r.status,content_type=r.headers.get('Content-Type'),content_length=r.headers.get('Content-Length'),signature=signature(data),final_url=r.geturl(),sample_bytes=len(data))
            result['access_gate_detected']=result['signature']=='markup' and any(x in data.lower() for x in (b'captcha',b'access denied',b'forbidden',b'login',b'sign in',b'cloudflare'))
    except urllib.error.HTTPError as e:
        result.update(http_status=e.code,content_type=e.headers.get('Content-Type'),access_gate_detected=e.code in (401,403,429))
    except Exception as e:result['error']=type(e).__name__+': '+str(e)[:160]
    return result
def select_native(doc,n=3):
    if doc.get('@type')!='sc:Manifest':raise ValueError('not v2 manifest')
    canvases=[c for seq in doc.get('sequences',[]) for c in seq.get('canvases',[])]
    selected=[]
    for i,c in enumerate(canvases[:n],1):
        ps=painting(c)
        if len(ps)==1:selected.append({'ordinal':i,**ps[0]})
    return selected
def main():
    OUT.mkdir(exist_ok=True)
    s=json.loads((ROOT/'iiif_013/summary.json').read_text())
    output={'old_rdf_probes':[],'native_canvas_samples':[],'manifests':[],'access_gate_stop':False,'verified_issue_boundaries':0,'note':'Independent manifest-native samples; no equivalence to RDF order assumed. No image bytes or full text retained.'}
    def persist():
        (OUT/'summary.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
    for item in s['items']:
        ident=item['item']
        if ident not in ITEMS or output['access_gate_stop']:continue
        meta=ITEMS[ident];url=item['manifest_probes'][0]['url']
        prior=[json.loads(l) for l in (ROOT/'iiif_013'/f'{ident}.jsonl').read_text().splitlines()]
        for row in prior[:3]:
            h=prefix_probe(row['resource_url'])
            output['old_rdf_probes'].append({'item':ident,**h});persist()
            if h.get('access_gate_detected'):output['access_gate_stop']=True;break
            time.sleep(3)
        if output['access_gate_stop']:break
        http,doc=load_json(url)
        output['manifests'].append({'item':ident,'http':http,'range_count':len(doc.get('structures',[])) if doc else None})
        if http.get('access_gate_detected'):output['access_gate_stop']=True;break
        if not doc:continue
        for p in select_native(doc):
            rec={'item':ident,**p,'requests':[],'ocr_status':'not_run','rdf_equivalence_verified':False,'attribution':{'provider':'Δημόσια Κεντρική Βιβλιοθήκη Βέροιας','catalogue_url':'https://www.searchculture.gr/aggregator/edm/medusa/'+ident,'title':meta['title'],'year':meta['year'],'license':'https://creativecommons.org/licenses/by/4.0/','modification':'header OCR; no image or full text retained'}}
            info=None
            if p['services']:
                service=p['services'][0]
                time.sleep(3)
                ih,info=load_json(service.rstrip('/')+'/info.json');rec['info_http']=ih
                rec['info_fields']={k:info[k] for k in ('width','height','profile','sizes') if info and k in info}
                if ih.get('access_gate_detected'):output['access_gate_stop']=True
            if not output['access_gate_stop']:
                size=advertised_size(info,p['services'][0]) if p['services'] else None
                urls=list(dict.fromkeys([u for u in (size,p['image_url']) if u]))
                for u in urls:
                    time.sleep(3)
                    h,data=request(u,'image/jpeg, image/png, image/tiff',32*1024*1024);rec['requests'].append(h)
                    if h.get('access_gate_detected'):output['access_gate_stop']=True;break
                    if h.get('signature')=='markup':break
                    if h.get('signature') in ('jpeg','png','tiff') and h.get('http_status')==200:
                        try:rec.update(ocr(data,meta))
                        except Exception as e:rec.update(ocr_status='failed',ocr_error=type(e).__name__+': '+str(e)[:160])
                        break
            output['native_canvas_samples'].append(rec);persist()
            if output['access_gate_stop']:break
    persist()
    print(json.dumps({'old_url_probes':len(output['old_rdf_probes']),'native_samples':len(output['native_canvas_samples']),'ocr_pass':sum(r['ocr_status']=='pass' for r in output['native_canvas_samples']),'access_gate_stop':output['access_gate_stop']}),flush=True)
if __name__=='__main__':main()
