import json,glob,sqlite3,os
ev=[]
def add(date,text,src,group,note=''):
    if date and text: ev.append([str(date)[:10],text,src or '',group,note or ''])
db=sqlite3.connect('file:data/atlas.sqlite?mode=ro',uri=True)
q="""select n.kind,n.name,n.role,n.starts,n.ends,r.source_url from greek_history_normalized n
join greek_history_records r using(blob_sha,row_number) where n.kind!='parliamentary_activity'"""
for kind,name,role,a,b,url in db.execute(q):
    t=('Κυβέρνηση: '+name) if kind=='government' else name+' — '+(role or '')
    add(a,t+(f' (έως {b[:10]})' if b else ''),url,'Πολιτική')
for f in sorted(glob.glob('docs/*.json')):
    d=json.load(open(f,encoding='utf-8'))
    if not isinstance(d,dict): continue
    src=d.get('sources') if isinstance(d.get('sources'),dict) else {}
    def url(x):
        k=x.get('source') or (x.get('source_refs') or x.get('sources') or [''])[0]
        v=src.get(k,k)
        return v.get('url','') if isinstance(v,dict) else v
    names={x['id']:x.get('label') or x.get('name') or x['id'] for key in ('records','organizations','nodes','entities','people') for x in d.get(key,[]) if isinstance(x,dict) and 'id' in x}
    group=os.path.basename(f)[:-5]
    for key in ('records','events','additional_events','relations','claims'):
        for x in d.get(key,[]):
            if not isinstance(x,dict): continue
            date=x.get('year') or x.get('start')
            if 'subject' in x:
                t=' '.join(str(names.get(x.get(k),x.get(k,''))) for k in ('subject','predicate','object'))
            else:
                t=' · '.join(str(x[k]) for k in ('institution','organization','port','label','name','event') if x.get(k))
                t=' · '.join(str(names.get(p,p)) for p in t.split(' · '))
            add(date,t,url(x),group,x.get('note') or x.get('status'))
GR={'listed_member':'μέλος (κατάλογος):','candidate_for_party':'υποψηφιότητα με:','elected_to':'εκλογή στη:',
'cabinet_appointment':'διορισμός στην','cabinet_role':'θέση στην','office_observed':'καταγράφεται στο:',
'merged_with':'συγχωνεύθηκε με','merged_into':'συγχωνεύθηκε στην/στον','replaced_by':'αντικαταστάθηκε από',
'succeeded_by':'διαδέχθηκε από','renamed_to':'μετονομάστηκε σε','reported_financial_support':'φέρεται να στήριξε οικονομικά'}
for e in ev:
    for k,v in GR.items(): e[1]=e[1].replace(' '+k+' ',' '+v+' ')
ev=sorted({tuple(e) for e in ev})
json.dump(ev,open('events.json','w',encoding='utf-8'),ensure_ascii=False)
page='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Χρονολόγιο</title>
<style>:root{color-scheme:light dark}body{font:16px sans-serif;margin:12px;overflow-wrap:anywhere}input,select{font:inherit;width:100%;box-sizing:border-box;margin:4px 0;padding:8px}p{border-bottom:1px solid #8884;padding-bottom:8px}small{opacity:.7}</style>
<input id="y" placeholder="Έτος, π.χ. 1954 ή 195"><input id="s" placeholder="Αναζήτηση"><select id="g"><option value="">Όλες οι πηγές</option></select><div id="c"></div><div id="k"></div><b id="n"></b><div id="o"></div>
<script>const E=__DATA__;
const h=t=>String(t).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
[...new Set(E.map(e=>e[3]))].forEach(v=>g.add(new Option(v)));
function r(){const q=s.value.toLowerCase(),L=E.filter(e=>e[0].startsWith(y.value)&&e[1].toLowerCase().includes(q)&&(!g.value||e[3]==g.value));
n.textContent=L.length+' εγγραφές'+(L.length>300?' (οι πρώτες 300)':'');
o.innerHTML=L.slice(0,300).map(e=>'<p><b>'+h(e[0])+'</b> '+h(e[1])+'<br><small>'+h(e[3])+' '+h(e[4])+(/^https?:/.test(e[2])?' <a href="'+h(e[2])+'">πηγή</a>':'')+'</small></p>').join('')}
const D={};E.forEach(e=>{const d=e[0].slice(0,3);if(+d>=182)D[d]=(D[d]||0)+1});
let t='<details><summary>Κάλυψη ανά δεκαετία</summary>';
for(let d=182;d<=202;d++)t+='<div data-d="'+d+'">'+d+'0: '+(D[d]?D[d]+' εγγραφές':'<b>κενό</b>')+'</div>';
k.innerHTML=t+'</details>';
k.onclick=x=>{const d=x.target.closest('[data-d]');if(d){y.value=d.dataset.d;go()}};
function go(){r();const v=y.value;c.innerHTML='';if(v.length!=4)return;
const G=E.filter(e=>e[1].startsWith('Κυβέρνηση: ')&&e[0].slice(0,4)<=v&&((e[1].match(/έως (\\d{4})/)||[])[1]||e[0].slice(0,4))>=v);
c.innerHTML='<p><b>Κυβερνήσεις το '+h(v)+':</b><br>'+(G.length?G.map(e=>h(e[1].slice(12))).join('<br>'):'δεν υπάρχουν στα δεδομένα')+'</p>'}
y.oninput=go;s.oninput=g.onchange=r;r()</script>'''
out=os.path.expanduser('~/storage/downloads/chronologio.html')
open(out,'w',encoding='utf-8').write(page.replace('__DATA__',json.dumps(ev,ensure_ascii=False).replace('<','\\u003c')))
print('Έτοιμο:',len(ev),'εγγραφές ->',out)
