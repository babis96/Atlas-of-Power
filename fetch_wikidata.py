import json,re,urllib.request,urllib.parse
Q='''SELECT ?p ?pLabel ?s ?e WHERE {
?pos rdfs:label "Prime Minister of Greece"@en .
?p p:P39 ?st . ?st ps:P39 ?pos ; pq:P580 ?s . OPTIONAL{?st pq:P582 ?e}
SERVICE wikibase:label {bd:serviceParam wikibase:language "el,en".} } ORDER BY ?s'''
req=urllib.request.Request('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(Q),
 headers={'User-Agent':'Atlas-of-Power/1.0 (github.com/babis96/Atlas-of-Power)','Accept':'application/sparql-results+json'})
rows=json.load(urllib.request.urlopen(req,timeout=90))['results']['bindings']
ok=lambda d:bool(d) and re.match(r'\d{4}-\d\d-\d\d',d)
recs=[];seen=set()
for r in rows:
    s=r['s']['value'][:10]; e=r.get('e',{}).get('value','')[:10]
    if not ok(s) or s>='1989-01-01' or (s,r['p']['value']) in seen: continue
    seen.add((s,r['p']['value']))
    recs.append({'start':s,'label':'Κυβέρνηση: '+r['pLabel']['value']+(' (έως '+e+')' if ok(e) else ''),
      'source':r['p']['value'].replace('http://','https://').replace('/entity/','/wiki/')})
assert recs,'το Wikidata δεν γύρισε αποτελέσματα'
json.dump({'sources':{},'records':recs},open('docs/wikidata-governments.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('Wikidata:',len(recs),'πρωθυπουργικές θητείες πριν το 1989')
