"""Bounded source discovery: official catalogue and OAI metadata only.
No scans, article text, credentials, or access-control workarounds."""
import argparse, io, json, pathlib, re, time, unicodedata, urllib.request, urllib.parse, xml.etree.ElementTree as ET, zipfile
from collections import Counter
NS={'o':'http://www.openarchives.org/OAI/2.0/','dc':'http://purl.org/dc/elements/1.1/'}
X='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
OAI='https://digitalcollections.nlg.gr/nlg-repo/oai-pmh'
CATALOG='https://library.parliament.gr/Portals/1046/doc/digitalmicrofilms092025.xlsx'
def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c)).replace('ς','σ')
def fetch(url, limit=16*1024*1024):
    req=urllib.request.Request(url,headers={'User-Agent':'AtlasOfPower metadata research/1.0','Accept':'application/xml, application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, text/html'})
    with urllib.request.urlopen(req,timeout=25) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname != urllib.parse.urlsplit(url).hostname: raise ValueError('cross-host redirect')
        b=r.read(limit+1)
        if len(b)>limit: raise ValueError('response exceeds limit')
        return b
def xml(data):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper(): raise ValueError('DTD prohibited')
    return ET.fromstring(data)
def oai(data):
    r=xml(data)
    if r.tag!='{'+NS['o']+'}OAI-PMH': raise ValueError('not OAI-PMH XML')
    errors=r.findall('o:error',NS)
    if errors: raise ValueError('OAI: '+','.join(e.get('code','?') for e in errors))
    return r
def list_sets(root):
    return [{'set':s.findtext('o:setSpec',namespaces=NS),'name':s.findtext('o:setName',namespaces=NS)} for s in root.findall('o:ListSets/o:set',NS)]
def press_set(name):
    s=fold(name or '')
    return any(x in s for x in ('newspaper','εφημεριδ','εφημερισ','newspapers')) and not any(x in s for x in ('government gazette','κυβερνησεωσ'))
def workbook_structure(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(z.infolist())>1000 or sum(i.file_size for i in z.infolist())>64*1024*1024: raise ValueError('workbook expansion limit')
        w=xml(z.read('xl/workbook.xml'))
        sheets=[e.get('name') for e in w.findall('.//{'+X+'}sheet')]
        out=[]
        for name in sorted(n for n in z.namelist() if re.fullmatch(r'xl/worksheets/sheet[0-9]+\.xml',n)):
            s=xml(z.read(name))
            rows=s.findall('.//{'+X+'}sheetData/{'+X+'}row')
            out.append({'file':name,'nonempty_rows':sum(any(c.find('{'+X+'}v') is not None or c.find('{'+X+'}is') is not None for c in r) for r in rows)})
        return {'sheet_names':sheets,'sheets':out,'file_bytes':len(data)}
def records(root, set_spec):
    out=[]
    for r in root.findall('o:ListRecords/o:record',NS):
        h=r.find('o:header',NS)
        if h is None: raise ValueError('missing header')
        ident=h.findtext('o:identifier',namespaces=NS)
        if not ident: raise ValueError('missing identifier')
        if h.get('status')=='deleted': out.append({'id':ident,'deleted':True});continue
        m=r.find('o:metadata',NS)
        if m is None: raise ValueError('missing metadata')
        def val(key): return list(dict.fromkeys(x.text.strip() for x in m.findall('.//dc:'+key,NS) if x.text and x.text.strip()))
        # No dc:description or full text retained.
        out.append({'id':ident,'deleted':False,'set':set_spec,'titles':val('title'),'dates':val('date'),'types':val('type'),'identifiers':val('identifier'),'rights':val('rights'),'metadata_license':'CC0-1.0','source_url':'https://digitalcollections.nlg.gr/nlg-repo/dl/el/open-data.html','whole_issue_verified':False})
    t=root.findtext('o:ListRecords/o:resumptionToken',default='',namespaces=NS).strip()
    return out,t
def write(p,obj):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(p)
def query(q): return oai(fetch(OAI+'?'+urllib.parse.urlencode(q)))
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--pages',type=int,default=3);a=p.parse_args()
    if not 1<=a.pages<=10:p.error('bounded pages 1..10')
    a.out.mkdir(parents=True,exist_ok=True)
    results={}
    try: results['parliament_xlsx']={'status':'retrieved_structure_only',**workbook_structure(fetch(CATALOG)), 'source':CATALOG}
    except Exception as e: results['parliament_xlsx']={'status':'failed','error':str(e)[:250],'source':CATALOG}
    try:
        # Metadata interface of the digital collections platform, not assumed to be efimeris.
        sets=[];token='';seen=set()
        for _ in range(3):
            q={'verb':'ListSets','resumptionToken':token} if token else {'verb':'ListSets'}
            r=query(q);sets.extend(list_sets(r));token=r.findtext('o:ListSets/o:resumptionToken',default='',namespaces=NS).strip()
            if not token:break
            if token in seen: raise ValueError('repeated ListSets token')
            seen.add(token);time.sleep(3)
        results['nlg']={'status':'ListSets_pass','endpoint':OAI,'sets':sets,'set_listing_complete':not token}
        for s in [x for x in sets if x['set'] and press_set(x['name'])][:3]:
            spec=s['set'];key=__import__('hashlib').sha256(spec.encode()).hexdigest()[:16]
            path=a.out/('nlg_'+key+'.json')
            state=json.loads(path.read_text()) if path.exists() else {'set':spec,'records':[],'token':'','done':False}
            rows={x['id']:x for x in state['records']}
            for _ in range(a.pages):
                if state['done']:break
                t=state['token']
                q={'verb':'ListRecords','resumptionToken':t} if t else {'verb':'ListRecords','metadataPrefix':'oai_dc','set':spec}
                time.sleep(3);new,nt=records(query(q),spec)
                if nt and nt==t:raise ValueError('repeated record token')
                for r in new:
                    if r['deleted']:rows.pop(r['id'],None)
                    else:rows[r['id']]=r
                state.update(records=sorted(rows.values(),key=lambda x:x['id']),token=nt,done=not nt)
                write(path,state)
            results['nlg'].setdefault('press_set_samples',[]).append({'set':spec,'records':len(rows),'done':state['done']})
    except Exception as e: results.setdefault('nlg',{}).update(status='failed_or_partial',error=str(e)[:250])
    write(a.out/'summary.json',results)
    print(json.dumps(results,ensure_ascii=False))
if __name__=='__main__':main()
