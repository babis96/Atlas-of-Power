"""Stream large official Medusa OAI pages, keeping only CC0 catalogue metadata."""
import argparse,collections,json,pathlib,time,urllib.request,urllib.parse,xml.etree.ElementTree as ET,resource
import harvest_ekt as h
import probe_press_sources as p
from audit_ekt import classify
ROOT=pathlib.Path(__file__).parent
STATE=ROOT/'targeted_probe_009/medusa_metadata.json'
PREFIX='oai:searchculture.gr:/medusa/'
O='{'+h.NS['o']+'}'
class Limited:
    def __init__(self,source,limit=256*1024*1024):
        self.source=source;self.limit=limit;self.size=0;self.tail=b'';self.start=time.monotonic()
    def read(self,n=65536):
        if time.monotonic()-self.start>180:raise ValueError('page time limit')
        b=self.source.read(min(n if n>=0 else 65536,65536))
        self.size+=len(b)
        if self.size>self.limit:raise ValueError('page byte limit')
        s=(self.tail+b).upper()
        if b'<!DOCTYPE' in s or b'<!ENTITY' in s:raise ValueError('DTD prohibited')
        self.tail=s[-16:]
        return b
def parse_stream(source,limit=256*1024*1024):
    reader=Limited(source,limit);stack=[];rows=[];token='';listing=False;ids=set()
    for event,e in ET.iterparse(reader,events=('start','end')):
        if event=='start':
            if not stack and e.tag!=O+'OAI-PMH':raise ValueError('unexpected root')
            stack.append(e);continue
        parent=stack[-2] if len(stack)>1 else None
        if e.tag==O+'error':raise ValueError('OAI error: '+str(e.get('code')))
        if e.tag==O+'record' and parent is not None and parent.tag==O+'ListRecords':
            # Reuse the established per-record extraction, not the entire huge page.
            r=ET.Element(O+'OAI-PMH');l=ET.SubElement(r,O+'ListRecords');l.append(e)
            records,_=h.parse_page(ET.tostring(r),'medusa')
            if len(records)!=1:raise ValueError('invalid record')
            row=records[0];ident=row['id']
            if not ident.startswith(PREFIX) or ident in ids:raise ValueError('unexpected or duplicate identifier')
            ids.add(ident);rows.append(row);parent.remove(e);e.clear()
        elif e.tag==O+'resumptionToken' and parent is not None and parent.tag==O+'ListRecords':
            token=(e.text or '').strip()
        elif e.tag==O+'ListRecords':listing=True
        stack.pop()
    if not listing:raise ValueError('missing ListRecords')
    return rows,token,reader.size
def query(token):
    q={'verb':'ListRecords','resumptionToken':token} if token else {'verb':'ListRecords','metadataPrefix':'edm','set':'medusa'}
    req=urllib.request.Request(h.BASE+'?'+urllib.parse.urlencode(q),headers={'User-Agent':'AtlasOfPower metadata research/1.0','Accept':'application/xml'})
    with urllib.request.urlopen(req,timeout=60) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname!='aggregator.ekt.gr':raise ValueError('unexpected redirect')
        if int(r.headers.get('Content-Length') or 0)>256*1024*1024:raise ValueError('page exceeds byte gate')
        return parse_stream(r)
def run(max_pages):
    state=json.loads(STATE.read_text());rows={r['id']:r for r in state['records']}
    assert len(rows)==len(state['records']) and state['dataset']=='medusa'
    before=len(rows);seen=set();sizes=[];error=None;original=set(rows)
    for _ in range(max_pages):
        if state['done']:break
        token=state['token']
        try:
            if token in seen:raise ValueError('repeat token')
            seen.add(token);new,nt,size=query(token)
            if nt and nt in seen:raise ValueError('repeat next token')
            for r in new:
                if r['deleted']:rows.pop(r['id'],None);continue
                r.update(source_url='https://www.searchculture.gr/aggregator/edm/medusa/'+r['id'][len(PREFIX):],press_class=classify(r),whole_issue_verified=False,fulltext_stored=False)
                rows[r['id']]=r
            state.update(records=sorted(rows.values(),key=lambda x:x['id']),token=nt,done=not nt)
            p.write(STATE,state);sizes.append(size)
        except Exception as e:
            error=type(e).__name__+': '+str(e)[:200];break
        if nt:time.sleep(3)
    result={'before':before,'current':len(rows),'net_added':len(rows)-before,'new_ids':len(set(rows)-original),'removed_ids':len(original-set(rows)),'pages':len(sizes),'response_bytes':sizes,'done':state['done'],'checkpoint_present':bool(state['token']),'classes':dict(collections.Counter(r['press_class'] for r in rows.values())),'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'error':error}
    out=ROOT/'qa_014';out.mkdir(exist_ok=True);p.write(out/'oai_summary.json',result)
    print(json.dumps(result,ensure_ascii=False),flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument('--pages',type=int,default=5);v=a.parse_args()
    if not 1<=v.pages<=20:a.error('1..20 pages')
    run(v.pages)
if __name__=='__main__':main()
