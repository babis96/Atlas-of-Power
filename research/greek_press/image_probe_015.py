"""Use public IIIF painting annotations and advertised image sizes; never evade access gates."""
import csv,hashlib,io,json,pathlib,subprocess,tempfile,time,urllib.request,urllib.error,urllib.parse
from PIL import Image,ImageOps
from ocr_medusa_014 import ITEMS,signals
ROOT=pathlib.Path(__file__).parent
OUT=ROOT/'qa_015'
HOST='medusa.libver.gr'
def allowed(url):
    p=urllib.parse.urlsplit(url)
    return p.scheme=='https' and p.hostname==HOST and not p.username and not p.password
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError('redirect outside public host')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
OPENER=urllib.request.build_opener(Redirect())
def signature(b):
    if b.startswith(b'\xff\xd8\xff'):return 'jpeg'
    if b.startswith(b'\x89PNG\r\n\x1a\n'):return 'png'
    if b.startswith((b'II*\x00',b'MM\x00*')):return 'tiff'
    if b.lstrip().startswith((b'{',b'[')):return 'json'
    if b.lstrip().startswith(b'<'):return 'markup'
    return 'unknown'
def request(url,accept,limit):
    if not allowed(url):raise ValueError('host gate')
    info={'url':url}
    try:
        req=urllib.request.Request(url,headers={'Accept':accept,'User-Agent':'AtlasOfPower licensed OCR research/1.0'})
        with OPENER.open(req,timeout=45) as r:
            info.update(http_status=r.status,content_type=r.headers.get('Content-Type'),final_url=r.geturl())
            data=r.read(limit+1)
        if len(data)>limit:raise ValueError('response byte limit')
        info.update(bytes=len(data),signature=signature(data),sha256=hashlib.sha256(data).hexdigest())
        if info['signature']=='markup':
            sample=data[:65536].lower()
            info['access_gate_detected']=any(k in sample for k in (b'captcha',b'access denied',b'forbidden',b'login',b'sign in',b'cloudflare'))
        return info,data
    except urllib.error.HTTPError as e:
        info.update(http_status=e.code,content_type=e.headers.get('Content-Type'),access_gate_detected=e.code in (401,403,429))
        return info,b''
    except Exception as e:
        info['error']=type(e).__name__+': '+str(e)[:160]
        return info,b''
def load_json(url):
    info,b=request(url,'application/json, application/ld+json',16*1024*1024)
    if info.get('signature')!='json':return info,None
    try:return info,json.loads(b)
    except ValueError:return info,None
def id_of(x):
    return x.get('@id') or x.get('id') if isinstance(x,dict) else x
def painting(c):
    result=[]
    for a in c.get('images',[]):
        if a.get('motivation') not in ('sc:painting','painting'):continue
        r=a.get('resource',{})
        u=id_of(r)
        if not isinstance(u,str) or not allowed(u):continue
        serv=r.get('service',[])
        if isinstance(serv,dict):serv=[serv]
        services=[id_of(s) for s in serv if isinstance(id_of(s),str) and allowed(id_of(s))]
        result.append({'image_url':u,'services':services,'canvas_id':id_of(c),'label':c.get('label')})
    return result
def advertised_size(info,service):
    if not isinstance(info,dict) or not isinstance(info.get('width'),int) or not isinstance(info.get('height'),int):return None
    if id_of(info)!=service:return None
    sizes=[(s['width'],s['height']) for s in info.get('sizes',[]) if isinstance(s,dict) and isinstance(s.get('width'),int) and isinstance(s.get('height'),int) and 0<s['width']<=3000 and 0<s['height']<=6000]
    if not sizes:return None
    w,h=max(sizes)
    return service.rstrip('/')+'/full/'+str(w)+',/0/default.jpg'
def ocr(data,meta):
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)/'header.png'
        with Image.open(io.BytesIO(data)) as im:
            w,h=im.size
            if w*h>100_000_000:raise ValueError('pixel gate')
            im.load()
            top=ImageOps.autocontrast(im.crop((0,0,w,max(1,h//3))).convert('L'))
            top.thumbnail((2800,2800));top.save(path)
        proc=subprocess.run(['tesseract',str(path),'stdout','-l','ell+eng','--psm','11','tsv'],capture_output=True,text=True,timeout=60,check=True)
        words=[];conf=[]
        for r in csv.DictReader(io.StringIO(proc.stdout),delimiter='\t'):
            if r.get('text','').strip() and float(r.get('conf','-1'))>=0:words.append(r['text']);conf.append(float(r['conf']))
        return {'ocr_status':'pass','image_dimensions':[w,h],'recognized_words':len(words),'mean_word_confidence':round(sum(conf)/len(conf),2) if conf else None,**signals(' '.join(words),meta['masthead'],meta['year'])}
def main():
    OUT.mkdir(exist_ok=True)
    records=[];manifests=[];blocked=False
    s=json.loads((ROOT/'iiif_013/summary.json').read_text())
    for item in s['items']:
        ident=item['item']
        if ident not in ITEMS or blocked:continue
        meta=ITEMS[ident];url=item['manifest_probes'][0]['url']
        http,doc=load_json(url)
        m={'item':ident,'http':http,'canvas_count':0,'structure_count':0}
        if not doc or doc.get('@type')!='sc:Manifest':manifests.append(m);continue
        canvases=[c for seq in doc.get('sequences',[]) for c in seq.get('canvases',[])]
        m.update(canvas_count=len(canvases),structure_count=len(doc.get('structures',[])),painting_canvas_count=sum(bool(painting(c)) for c in canvases))
        manifests.append(m)
        prior=[json.loads(l) for l in (ROOT/'iiif_013'/f'{ident}.jsonl').read_text().splitlines()]
        for i,old in enumerate(prior[:3],1):
            if blocked:break
            matches=[p for c in canvases for p in painting(c) if p['image_url']==old['resource_url'] or set(p['services'])&set(old['service_urls'])]
            rec={'item':ident,'sample':i,'original_url':old['resource_url'],'matching_paintings':len(matches),'attribution':{'provider':'Δημόσια Κεντρική Βιβλιοθήκη Βέροιας','catalogue_url':'https://www.searchculture.gr/aggregator/edm/medusa/'+ident,'title':meta['title'],'year':meta['year'],'license':'https://creativecommons.org/licenses/by/4.0/','modification':'header OCR; no images or text retained'},'requests':[],'ocr_status':'not_run'}
            if len(matches)==1:
                p=matches[0];rec['painting']=p
                for service in p['services'][:1]:
                    time.sleep(3)
                    ih,info=load_json(service.rstrip('/')+'/info.json');rec['info_http']=ih
                    rec['info_fields']={k:info[k] for k in ('width','height','profile','sizes') if info and k in info}
                    if ih.get('access_gate_detected'):blocked=True;break
                else:
                    info=None if not p['services'] else info
                if not blocked:
                    candidates=[p['image_url']]
                    # Only use a size actually advertised in info.json, before full-image request.
                    size=advertised_size(info,p['services'][0]) if p['services'] else None
                    if size and size!=candidates[0]:candidates.insert(0,size)
                    for image in candidates[:2]:
                        time.sleep(3)
                        h,data=request(image,'image/jpeg, image/png, image/tiff',32*1024*1024);rec['requests'].append(h)
                        if h.get('access_gate_detected') or h.get('signature')=='markup':
                            blocked=bool(h.get('access_gate_detected'));break
                        if h.get('signature') in ('jpeg','png','tiff') and h.get('http_status')==200:
                            try:rec.update(ocr(data,meta))
                            except Exception as e:rec.update(ocr_status='failed',ocr_error=type(e).__name__+': '+str(e)[:160])
                            break
            records.append(rec)
            (OUT/'image_ocr.json').write_text(json.dumps({'manifests':manifests,'samples':records,'access_gate_stop':blocked,'verified_issue_boundaries':0},ensure_ascii=False,indent=2)+'\n')
    (OUT/'image_ocr.json').write_text(json.dumps({'manifests':manifests,'samples':records,'access_gate_stop':blocked,'verified_issue_boundaries':0},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'attempted':len(records),'ocr_pass':sum(r['ocr_status']=='pass' for r in records),'front_candidates':sum(r.get('front_page_candidate',False) for r in records),'access_gate_stop':blocked}),flush=True)
if __name__=='__main__':main()
