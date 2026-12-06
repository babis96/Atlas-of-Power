"""Continue Medusa from its saved OAI checkpoint; inspect public Vikelaia form only."""
import json, pathlib, re, urllib.parse
from html.parser import HTMLParser
import probe_regional_009 as old
import probe_press_sources as p
OUT=pathlib.Path(__file__).resolve().parent/'regional_010'
class Form(HTMLParser):
    def __init__(self):
        super().__init__();self.forms=[];self.form=None;self.links=[];self.table=0;self.headers=[];self.in_th=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='form':
            action=urllib.parse.urljoin(old.VIK,a.get('action') or old.VIK)
            self.form={'method':a.get('method','get').lower(),'action':action.split('?')[0],'fields':[]};self.forms.append(self.form)
        if self.form is not None and tag in ('input','select','button') and a.get('name'):
            self.form['fields'].append({'name':a['name'],'type':a.get('type',tag)})
        if tag=='table':self.table+=1
        if tag=='th':self.in_th=True
        if tag=='a' and a.get('href') and ('next' in (a.get('rel') or '').split() or 'next' in (a.get('class') or '').lower()):
            url=urllib.parse.urljoin(old.VIK,a['href'])
            if urllib.parse.urlsplit(url).hostname==urllib.parse.urlsplit(old.VIK).hostname:self.links.append(url)
    def handle_endtag(self,tag):
        if tag=='form':self.form=None
        if tag=='th':self.in_th=False
    def handle_data(self,data):
        if self.in_th and data.strip():self.headers.append(data.strip()[:120])
def main():
    OUT.mkdir(exist_ok=True)
    results={}
    try:
        f=Form();f.feed(p.fetch(old.VIK,4*1024*1024).decode('utf-8','replace'))
        results['vikelaia']={'status':'form_inspected','forms':f.forms,'table_count':f.table,'headers':f.headers[:50],'next_link_count':len(f.links),'records_imported':0,'rights':'bulk reuse not confirmed; no automated enumeration'}
    except Exception as e:results['vikelaia']={'status':'failed','error':str(e)[:200]}
    try:results['medusa']=old.medusa()
    except Exception as e:results['medusa']={'status':'failed_or_partial','error':str(e)[:200]}
    p.write(OUT/'summary.json',results);print(json.dumps(results,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
