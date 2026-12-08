import json,sys,hashlib
from pathlib import Path
from PIL import Image
A=Path('docs/atlas-05')
def fp(b):return dict(bytes=len(b),sha1=hashlib.sha1(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def read(p):return json.loads(Path(p).read_bytes())
def main(folder):
 folder=Path(folder); r=read(A/'ocr_reference_exclusion_registry_010.json')
 assert (len(r['artifact_images']),len(r['hashes']),len(r['manifest_sha256']))==(282,621,20)
 assert all(fp((A/n).read_bytes())['sha256']==h for n,h in r['manifest_sha256'].items())
 man=A/'tb067-fields-manifest.json';m=read(man); expected={x['id']:x for x in m['items']}
 report=read(folder/'report.json');good=[x for x in report if x['state']=='retrieved_pending_visual_review']
 assert {x['id'] for x in good}==set(expected) and len(good)==3
 assert any(x['id']=='hestia-520' and x['http']==429 for x in report)
 seen=set(r['hashes']);prior_labels=set(r['labels']);urls=set(r['urls']);images={}
 for x in good:
  z=expected[x['id']];assert x['family']==z['family'] and x['family'] not in prior_labels
  assert x['license']==z['license'] and x['license_url']=={'PDM-1.0':'https://creativecommons.org/publicdomain/mark/1.0/','CC-BY-4.0':'https://creativecommons.org/licenses/by/4.0/'}[z['license']]
  assert x['catalogue'] not in urls and x['url'] not in urls
  f=fp((folder/(x['id']+('.djvu' if x['license']=='PDM-1.0' else '.pdf'))).read_bytes())
  assert f==x['source_fingerprint'] and f['sha256']==z['source_sha256'] and x['actual_pages']==z['pages'] and not {f['sha1'],f['sha256']}&seen
  if x['license']=='PDM-1.0':assert f['sha1']==x['declared_sha1'] and f['bytes']==x['declared_bytes']
  seen.update((f['sha1'],f['sha256']))
  assert {str(p['page']):p['sha256'] for p in x['images']}==z['images']
  for p in x['images']:
   path=folder/p['path']; h=fp(path.read_bytes());assert all(h[k]==p[k] for k in h) and not {h['sha1'],h['sha256']}&seen
   with Image.open(path) as im:dimensions=list(im.size);im.verify()
   seen.update((h['sha1'],h['sha256']));images[(x['id'],p['page'])]=h['sha256']
   r['artifact_images'].append(dict(publication=x['family'],catalogue=x['catalogue'],url=x['url'],path=p['path'],file=p['path'],artifact=16138389107,license=x['license'],license_url=x['license_url'],attribution=x['attribution'],domain='historical',state='acquired_rehashed_first_visual_screening',sha1=h['sha1'],sha256=h['sha256'],source_sha1=f['sha1'],source_sha256=f['sha256'],pdf_page=p['page'] if x['license']=='CC-BY-4.0' else None,djvu_page=p['page'] if x['license']=='PDM-1.0' else None,dimensions=dimensions,reference_kind='Selected page, not issue count or OCR certification',source_fingerprint_status='Independently rehashed',image_fingerprint_status='Independently rehashed'))
   r['labels'].append(p['path'])
  urls.update((x['catalogue'],x['url']));r['labels'].append(x['family'])
 assert len(images)==15
 for x in m['samples']:
  item,page=x['id'].rsplit(':',1);assert images[(item,int(page))]==x['sha256']
 r['hashes']=sorted(seen);r['urls']=sorted(urls);r['labels']=sorted(set(r['labels']));r['manifest_sha256'][man.name]=fp(man.read_bytes())['sha256']
 assert (len(r['artifact_images']),len(r['hashes']),len(r['manifest_sha256']))==(297,657,21)
 r['scope']='282 prior images/crops plus 15 selected pages from three full source items (57 pages); two new historical families; first visual screening only, no automatic OCR certification.'
 (A/'ocr_reference_exclusion_registry_011.json').write_text(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
 print('TB067_REGISTRY_PASS',297,657,21)
if __name__=='__main__':main(sys.argv[1])
