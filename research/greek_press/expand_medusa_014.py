"""Bounded newspaper-only IIIF metadata expansion from actual OAI identifiers."""
import json,pathlib,time,collections
from probe_medusa_jsonld import extract,get_json,canvas_count,BASE
ROOT=pathlib.Path(__file__).parent
OUT=ROOT/'iiif_014'
def main():
    OUT.mkdir(exist_ok=True)
    state=json.loads((ROOT/'targeted_probe_009/medusa_metadata.json').read_text())
    existing=json.loads((ROOT/'iiif_013/summary.json').read_text())
    seen={r['item'] for r in existing['items']}
    summary=OUT/'summary.json'
    results=json.loads(summary.read_text())['items'] if summary.exists() else []
    seen.update(r['item'] for r in results if r['status']=='metadata_pass')
    eligible=[r for r in state['records'] if r['press_class']=='newspaper_candidate' and any(x.rstrip('/') in ('http://creativecommons.org/licenses/by/4.0','https://creativecommons.org/licenses/by/4.0') for x in r.get('item_rights',[])) and r['id'].rsplit('/',1)[-1] not in seen]
    # One request at a time; stop after ten items. Never fetch images here.
    for r in eligible[:10]:
        ident=r['id'].rsplit('/',1)[-1]
        entry={'item':ident,'title':r['titles'],'dates':r['dates'],'rights':r['item_rights'],'source_url':BASE+ident+'/json'}
        try:
            rows,manifests,matched=extract(get_json(entry['source_url'],{'www.searchculture.gr','searchculture.gr'}))
            if not rows or len(manifests)!=1 or matched!=len(rows):raise ValueError('incomplete page metadata')
            time.sleep(3)
            m=manifests[0]
            info=canvas_count(get_json(m,{'medusa.libver.gr'}))
            if info['canvas_count']!=len(rows):raise ValueError('canvas count mismatch')
            for x in rows:x.update(provider_item=ident,item_rights=r['item_rights'],attribution='Δημόσια Κεντρική Βιβλιοθήκη Βέροιας')
            (OUT/(ident+'.jsonl')).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
            entry.update(status='metadata_pass',resource_count=len(rows),services_matched=matched,manifest_url=m,**info)
        except Exception as e:entry.update(status='failed',error=type(e).__name__+': '+str(e)[:180])
        results=[x for x in results if x['item']!=ident]+[entry]
        summary.write_text(json.dumps({'items':results,'eligible_at_start':len(eligible),'note':'Metadata and manifest canvas counts only; no issues or scans inferred.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        time.sleep(3)
    if not summary.exists():summary.write_text(json.dumps({'items':results,'eligible_at_start':len(eligible)},ensure_ascii=False))
    print(json.dumps({'attempts':len(results),'successful':sum(x['status']=='metadata_pass' for x in results),'pages':sum(x.get('resource_count',0) for x in results)},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
