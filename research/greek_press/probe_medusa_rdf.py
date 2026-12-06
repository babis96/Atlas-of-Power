"""Use official RDF content negotiation; inspect declared digital-resource links only."""
import collections,json,pathlib,urllib.request,urllib.parse,xml.etree.ElementTree as ET,time
BASE='https://www.searchculture.gr/aggregator/edm/medusa/'
RDF='{http://www.w3.org/1999/02/22-rdf-syntax-ns#}'
EDM='{http://www.europeana.eu/schemas/edm/}'
SV='{http://rdfs.org/sioc/services#}'
DCT='{http://purl.org/dc/terms/}'
def inspect_rdf(data):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():raise ValueError('DTD prohibited')
    root=ET.fromstring(data)
    if root.tag!=RDF+'RDF':raise ValueError('not RDF/XML')
    relations=collections.defaultdict(set)
    resources=set()
    for e in root.iter():
        if e.tag==EDM+'WebResource' and e.get(RDF+'about'):
            resources.add(e.get(RDF+'about'))
        if e.tag in (EDM+'hasView',EDM+'isShownBy',EDM+'isShownAt',EDM+'object',EDM+'rights',SV+'has_service',DCT+'conformsTo'):
            value=e.get(RDF+'resource') or (e.text or '').strip()
            if value:relations[e.tag.split('}')[-1]].add(value)
    # Links, not images; no requests to resource URLs.
    allurls=resources.union(*relations.values())
    iiif=sorted(x for x in allurls if 'iiif' in x.casefold() or 'manifest' in x.casefold())
    return {'web_resource_count':len(resources),'web_resources':sorted(resources),'declared_relations':{k:sorted(v) for k,v in sorted(relations.items())},'iiif_or_manifest_link_candidates':iiif}
def query(ident):
    url=BASE+ident
    req=urllib.request.Request(url,headers={'Accept':'application/rdf+xml','User-Agent':'AtlasOfPower metadata research/1.0'})
    with urllib.request.urlopen(req,timeout=25) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname not in ('www.searchculture.gr','searchculture.gr'):raise ValueError('unexpected host')
        data=r.read(8*1024*1024+1)
        if len(data)>8*1024*1024:raise ValueError('response limit')
        return {'source':url,'content_type':r.headers.get('Content-Type'),**inspect_rdf(data)}
def main():
    out=pathlib.Path(__file__).parent/'rdf_013';out.mkdir(exist_ok=True)
    records=[]
    for ident in ['000114-3_713manifest','000114-3_1728manifest','000114-3_1107manifest']:
        try:records.append({'id':ident,'status':'pass',**query(ident)})
        except Exception as e:records.append({'id':ident,'status':'failed','error':type(e).__name__+': '+str(e)[:200]})
        time.sleep(3)
    (out/'summary.json').write_text(json.dumps({'records':records,'note':'Declared metadata links only. Candidates not certified as IIIF endpoints or issue boundaries.'},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
