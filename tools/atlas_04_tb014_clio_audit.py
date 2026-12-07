#!/usr/bin/env python3
"""Stage all remaining Clio indicators. No publication from title match alone."""
import argparse,hashlib,io,json,math,re,time,urllib.request,urllib.parse,urllib.error
from pathlib import Path
from html.parser import HTMLParser
from openpyxl import load_workbook
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.downloads=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            h=dict(attrs).get('href')
            if h:
                self.links.append(h)
                if '_Compact.xlsx' in h and dict(attrs).get('title','').startswith('Download only for countries'):self.downloads.append(h)
class Denied(Exception):pass
def get(url,limit=25000000):
    req=urllib.request.Request(url,headers={'User-Agent':'Atlas-of-Power research metadata audit'})
    try:
        with urllib.request.urlopen(req,timeout=20) as f:raw=f.read(limit+1)
    except urllib.error.HTTPError as e:
        if e.code in (401,403,429):raise Denied(str(e))
        raise
    if len(raw)>limit:raise ValueError('size limit')
    return raw
def hash_(raw):return hashlib.sha256(raw).hexdigest()
def dump(path,d):path.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False))
def main():
    a=argparse.ArgumentParser();a.add_argument('cells',type=Path);a.add_argument('output',type=Path);a.add_argument('--limit',type=int,default=18);a.add_argument('--offset',type=int,default=0);a.add_argument('--archived-pages',type=Path);args=a.parse_args()
    d=json.loads(args.cells.read_text());wide=d['Data Clio Infra Format'];long=d['Data Long Format'];out=args.output;out.mkdir(parents=True,exist_ok=True)
    links={r[0]:r[1] for r in d['XML Citations'][1:]}
    exclude={'Height','Book Titles per Capita','Average Years of Education'}
    candidates=[]
    for row in wide[1:]:
        assert row[0]==300 and row[1]=='Greece'
        name=row[2]
        vals={int(y):v for y,v in zip(wide[0][3:],row[3:]) if 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v)}
        if not vals or name in exclude:continue
        handle='10622/'+links[name].rsplit('_',1)[-1].split('.')[0]
        citations=[r[1] for r in d['Text Citations'][1:] if handle.lower() in r[1].lower()]
        assert len(citations)==1
        candidates.append((name,handle,citations[0],vals))
    assert len(candidates)==67 and sum(len(x[3]) for x in candidates)==4339
    # Prioritize production and labour, then all other series in stable order.
    candidates.sort(key=lambda x:(0 if x[0].endswith(' Production') else 1 if 'Labour Disputes' in x[0] else 2,x[0]))
    dump(out/'inventory.json',[{'name':n,'handle':h,'citation':c,'rows':len(v),'years':sorted(v)} for n,h,c,v in candidates])
    home='https://clio-infra.eu/'
    if args.archived_pages:
        archived=json.loads((args.archived_pages/'report.json').read_text())
    else:
        hraw=get(home,3000000);parser=Links();parser.feed(hraw.decode('utf-8',errors='replace'))
        landing=[urllib.parse.urljoin(home,x) for x in parser.links if '/Indicators/' in urllib.parse.urljoin(home,x)]
    result={}
    for name,handle,citation,expected in candidates[args.offset:args.offset+args.limit]:
        key=handle.split('/')[-1];rec={'name':name,'handle':handle,'citation':citation,'expected_rows':len(expected),'state':'review_required'}
        try:
            slug=re.sub('[^A-Za-z0-9]','',name).casefold()
            if args.archived_pages:
                page=archived[key]['page'];raw=(args.archived_pages/(key+'-page.html')).read_bytes();assert hash_(raw)==archived[key]['page_sha256']
            else:
                pages=[u for u in set(landing) if re.sub('[^A-Za-z0-9]','',u.rsplit('/',1)[-1].removesuffix('.html')).casefold()==slug]
                if len(pages)!=1:raise ValueError('publisher landing link missing or ambiguous')
                page=pages[0];raw=get(page,3000000)
            (out/(key+'-page.html')).write_bytes(raw)
            rec.update(page=page,page_sha256=hash_(raw))
            parser=Links();parser.feed(raw.decode('utf-8',errors='replace'))
            urls=sorted(set(urllib.parse.urljoin(page,x) for x in parser.downloads))
            if len(urls)!=1:raise ValueError('compact link missing or ambiguous')
            url=urls[0];raw=get(url);file=out/(key+'.xlsx');file.write_bytes(raw)
            rec.update(compact_url=url,compact_sha256=hash_(raw))
            wb=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
            for ws in wb:ws.reset_dimensions()
            rows=list(wb['Data Clio Infra Format'].values);header=rows[0]
            rr=[(i,r) for i,r in enumerate(rows[1:],2) if r[0]==300 and str(r[1]).casefold()=='greece']
            assert len(rr)==1
            rownum,row=rr[0]
            from openpyxl.utils import get_column_letter
            got={int(y):{'value':v,'cell':get_column_letter(i+1)+str(rownum)} for i,(y,v) in enumerate(zip(header,row)) if i>=2 and y is not None and 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v)}
            compactlong={}
            for r in wb['Data Long Format'].values:
                if len(r)>=4 and r[0]==300 and str(r[1]).casefold()=='greece' and isinstance(r[2],(int,float)) and 1821<=r[2]<=1959 and isinstance(r[3],(int,float)):
                    assert int(r[2]) not in compactlong;compactlong[int(r[2])]=r[3]
            agglong={int(r[-2]):r[-1] for r in long[1:] if r[0]==300 and r[2]==name and isinstance(r[-2],(int,float)) and 1821<=r[-2]<=1959 and isinstance(r[-1],(int,float))}
            cit=[r[1] for r in wb['Metadata'].values if len(r)>1 and r[0]=='Text Citation'];assert len(cit)==1 and handle.lower() in cit[0].lower()
            wb.close()
            rec['compact_citation']=cit[0]
            rec['reconciled']=got.keys()==expected.keys()==compactlong.keys()==agglong.keys() and all(all(math.isclose(x['value'],v,rel_tol=1e-6,abs_tol=1e-9) for v in (expected[y],compactlong[y],agglong[y])) for y,x in got.items())
            rec['compact_rows']=len(got);rec['exact_rows']=sum(x['value']==expected.get(y) for y,x in got.items())
            # DataCite public metadata; no request to a denied Dataverse endpoint.
            query='titles.title:"'+name+'" AND publisher:DataverseNL'
            murl='https://api.datacite.org/dois?'+urllib.parse.urlencode({'query':query,'page[size]':50})
            raw=get(murl,5000000);(out/(key+'-datacite.json')).write_bytes(raw)
            rec.update(metadata_url=murl,metadata_sha256=hash_(raw))
            matches=[]
            for item in json.loads(raw)['data']:
                a=item['attributes']
                if not any(t['title'].casefold()==name.casefold() for t in a.get('titles',[])):continue
                surnames=[c.get('familyName') or c.get('name','').split(',')[0] for c in a.get('creators',[])]
                if not surnames or not all(s and s.casefold() in citation.casefold() for s in surnames):continue
                matches.append({k:a.get(k) for k in ['doi','titles','creators','rightsList','version','publisher','url','identifiers','relatedIdentifiers','descriptions']})
            rec['matches']=matches
            rec['cc0_candidate']=len(matches)==1 and any(x.get('rightsIdentifier')=='cc0-1.0' for x in matches[0].get('rightsList',[]))
            rec['state']='candidate_reconciled' if rec['reconciled'] and rec['cc0_candidate'] else 'manual_review'
        except Denied as e:
            rec['error']=str(e);rec['state']='access_denied_stop';result[key]=rec;break
        except Exception as e:rec['error']=str(e)[:300]
        result[key]=rec
        dump(out/'report.json',result)
        print('INDICATOR',json.dumps({k:v for k,v in rec.items() if k!='matches'},ensure_ascii=False),flush=True)
        time.sleep(0.35)
    dump(out/'report.json',result)
    print('SUMMARY',json.dumps({'inventory':len(candidates),'inventory_rows':sum(len(v) for n,h,c,v in candidates),'attempted':len(result),'reconciled':sum(bool(x.get('reconciled')) for x in result.values()),'cc0_candidates':sum(bool(x.get('cc0_candidate')) for x in result.values()),'ready_review_rows':sum(x['expected_rows'] for x in result.values() if x['state']=='candidate_reconciled')}))
if __name__=='__main__':main()
