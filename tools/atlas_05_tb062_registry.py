import json,sys,hashlib
from pathlib import Path
from PIL import Image
A=Path('docs/atlas-05')
def fp(b):return {'bytes':len(b),'sha1':hashlib.sha1(b).hexdigest(),'sha256':hashlib.sha256(b).hexdigest()}
def read(p):return json.loads(Path(p).read_bytes())
def main(folder):
    folder=Path(folder); r=read(A/'ocr_reference_exclusion_registry_008.json')
    assert (len(r['artifact_images']),len(r['hashes']),len(r['manifest_sha256']))==(259,567,18)
    assert all(fp((A/n).read_bytes())['sha256']==h for n,h in r['manifest_sha256'].items())
    man=A/'tb062-ocr-frozen-split.json'; labels=read(man); d=read(folder/'report.json')
    assert len(d)==3 and {x['id'] for x in d}=={'ellinomnimon-1','ellinomnimon-2','pandora-265'}
    seen=set(r['hashes']); family=set(); images={}; prior_labels=set(r['labels']); prior_urls=set(r['urls']); batch_urls=set()
    for x in d:
        assert x['state']=='retrieved_original_and_selected_pages_pending_visual_review' and x['license']=='PDM-1.0' and x['license_url']=='https://creativecommons.org/publicdomain/mark/1.0/'
        assert x['family'] not in prior_labels and not {x['catalogue'],x['url']}&(prior_urls|batch_urls)
        batch_urls.update((x['catalogue'],x['url']))
        f=fp((folder/(x['id']+'.djvu')).read_bytes());assert f==x['source_fingerprint'] and f['sha1']==x['declared_sha1'] and f['bytes']==x['declared_bytes']
        assert not {f['sha1'],f['sha256']}&seen
        seen.update((f['sha1'],f['sha256']));family.add(x['family'])
        assert x['actual_pages']==x['pages'] and [p['page'] for p in x['images']]==sorted({1,2,3,x['pages']//2,x['pages']-1,x['pages']})
        for p in x['images']:
            b=(folder/p['path']).read_bytes();h=fp(b)
            assert all(h[k]==p[k] for k in h) and not {h['sha1'],h['sha256']}&seen
            with Image.open(folder/p['path']) as im:assert list(im.size)==p['dimensions'];im.verify()
            seen.update((h['sha1'],h['sha256']));images[(x['id'],p['page'])]=h['sha256']
            r['artifact_images'].append(dict(publication=x['family'],catalogue=x['catalogue'],url=x['url'],path=p['path'],file=p['path'],artifact=16136731308,license='Public domain',license_url=x['license_url'],attribution=x['attribution'],domain='historical',state='acquired_rehashed_first_visual_screening',sha1=h['sha1'],sha256=h['sha256'],source_sha1=f['sha1'],source_sha256=f['sha256'],pdf_page=None,djvu_page=p['page'],dimensions=p['dimensions'],reference_kind='Selected DjVu page, not issue count or OCR certification',source_fingerprint_status='Independently rehashed original DjVu',image_fingerprint_status='Independently rehashed'))
            r['labels'].append(p['path'])
        r['urls'].extend((x['catalogue'],x['url']));r['labels'].append(x['family'])
    for s in labels['issue_starts']:assert images[(s['id'],s['page'])]==s['image_sha256']
    for p in labels['boundary_pairs']:
        assert images[(p['left_item'],p['left_page'])]==p['left_sha256'] and images[(p['right_item'],p['right_page'])]==p['right_sha256']
    assert len(images)==18 and len(family)==2
    r['hashes']=sorted(seen);r['urls']=sorted(set(r['urls']));r['labels']=sorted(set(r['labels']));r['manifest_sha256'][man.name]=fp(man.read_bytes())['sha256']
    assert (len(r['artifact_images']),len(r['hashes']),len(r['manifest_sha256']))==(277,609,19)
    r['scope']='259 prior images/crops plus 18 selected DjVu pages; three complete original DjVu documents 152 pages; 277 images/crops, 609 hashes, 19 manifests. First visual labels only; no production OCR, no issue count extrapolation.'
    (A/'ocr_reference_exclusion_registry_009.json').write_text(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
    print('TB062_REGISTRY_PASS',277,609,19)
if __name__=='__main__':main(sys.argv[1])
