"""Bounded public metadata probes, no images or OCR downloads."""
import json, pathlib, re, urllib.parse, time
from html.parser import HTMLParser
import probe_regional_009 as old
import probe_press_sources as p
OUT=pathlib.Path(__file__).parent/'regional_012'
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.links=[];self.scripts=[];self.pages=[];self.fields=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        for k in ('href','src','data-manifest','data-iiif-manifest','data-url'):
            v=a.get(k,'')
            if v and ('manifest' in v.lower() or 'iiif' in v.lower()):self.links.append(v)
        if tag=='script' and a.get('src'):self.scripts.append(a['src'])
        if any('pagin' in str(v).lower() for k,v in attrs if k in ('class','id','name','data-page','data-pagination')):
            self.pages.append({k:str(v)[:180] for k,v in attrs if k in ('class','id','name','data-page','data-pagination','href')})
        if tag in ('input','select') and a.get('name'):
            self.fields.append({'name':a['name'],'type':a.get('type',tag)})
def inspect_url(url):
    html=p.fetch(url,4*1024*1024).decode('utf-8','replace')
    parser=Links();parser.feed(html)
    links=set()
    for x in parser.links:
        v=urllib.parse.urljoin(url,x)
        if urllib.parse.urlsplit(v).scheme=='https' and urllib.parse.urlsplit(v).hostname in ('medusa.libver.gr','www.searchculture.gr','searchculture.gr','vikelaia-epapers.heraklion.gr'):
            links.add(v)
    return {'source':url,'declared_manifest_or_iiif_links':sorted(links)[:40],'pagination_markers':parser.pages[:30],'fields':parser.fields[:30],'script_count':len(parser.scripts),'iiif_literal_in_html':bool(re.search(r'iiif',html,re.I))}
def main():
    OUT.mkdir(exist_ok=True);results={}
    for name,url in [('medusa_item','https://www.searchculture.gr/aggregator/edm/medusa/000114-3_713manifest'),('medusa_provider','https://medusa.libver.gr/iguana/www.main.cls?surl=search&p=2cafc322-e6e4-433a-9fcf-b8b0e4d5c7da'),('vikelaia',old.VIK)]:
        try:results[name]=inspect_url(url)
        except Exception as e:results[name]={'status':'failed','error':type(e).__name__+': '+str(e)[:200]}
        time.sleep(3)
    try:results['medusa_resume']=old.medusa()
    except Exception as e:results['medusa_resume']={'status':'failed_or_partial','error':str(e)[:200]}
    p.write(OUT/'summary.json',results);print(json.dumps(results,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
