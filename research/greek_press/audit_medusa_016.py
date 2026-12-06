"""Offline integrity audit for all committed Medusa page indexes."""
import json,pathlib,collections
ROOT=pathlib.Path(__file__).parent
def run():
    seen=set();items=set();manifests=set();total=0
    for name in ('iiif_013','iiif_014'):
        folder=ROOT/name
        for item in json.loads((folder/'summary.json').read_text())['items']:
            if item['status']!='metadata_pass':continue
            ident=item['item']
            manifest=item.get('manifest_url') or item['manifest_probes'][0]['url']
            count=item.get('canvas_count') or item['manifest_probes'][0]['canvas_count']
            assert ident not in items and manifest not in manifests
            items.add(ident);manifests.add(manifest)
            n=0
            with (folder/(ident+'.jsonl')).open() as f:
                for line in f:
                    r=json.loads(line);u=r['resource_url']
                    assert u not in seen and r['whole_issue_verified'] is False
                    seen.add(u);n+=1
            assert n==count==item['resource_count']
            total+=n
    data=json.loads((ROOT/'targeted_probe_009/medusa_metadata.json').read_text())
    ids={r['id'] for r in data['records']}
    assert len(ids)==len(data['records'])
    assert all(r['fulltext_stored'] is False for r in data['records'])
    elig=[r for r in data['records'] if r['press_class']=='newspaper_candidate' and any(x.rstrip('/') in ('http://creativecommons.org/licenses/by/4.0','https://creativecommons.org/licenses/by/4.0') for x in r.get('item_rights',[]))]
    pending=sum(r['id'].rsplit('/',1)[-1] not in items for r in elig)
    result={'unique_page_urls':len(seen),'page_records':total,'manifest_count':len(manifests),'medusa_oai':len(ids),'eligible_newspapers':len(elig),'pending_eligible':pending,'checkpoint_present':bool(data['token']),'whole_issue_count':None}
    out=ROOT/'qa_016';out.mkdir(exist_ok=True)
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':run()
