"""Offline audit of committed OAI metadata; never downloads content."""
import collections, hashlib, json, pathlib, unicodedata, urllib.parse
ROOT=pathlib.Path(__file__).resolve().parent
def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c)).replace('ς','σ')
def classify(row):
    types=[fold(x) for x in row.get('types',[])]
    codes={x.rsplit('/',1)[-1] for x in types if x.startswith('http')}
    if codes & {'apokomma','apokomma246'} or any('αποκομμ' in x or 'press clipping' in x for x in types): return 'clipping'
    if 'newspaper-part' in codes: return 'newspaper_part'
    if any('επισημη εκδοση' in x or 'official publication' in x for x in types): return 'official_publication_review'
    if 'periodical' in codes or any(x in ('περιοδικο','periodical') for x in types): return 'periodical'
    if 'efhmerida' in codes or any(x in ('εφημεριδα','εφημεριδεσ','newspaper','newspapers') for x in types): return 'newspaper_candidate'
    if row.get('press_class') in ('other_press_candidate','newspaper_candidate','press_clipping_candidate'): return 'other_press_review'
    return 'non_press_or_unclassified'
def key_from_url(url):
    p=urllib.parse.urlsplit(url)
    prefix='/aggregator/edm/'
    if p.hostname!='www.searchculture.gr' or not p.path.startswith(prefix): return None
    parts=p.path[len(prefix):].split('/')
    if len(parts)!=2 or not all(parts): return None
    return '/'.join(parts)
def run(root=ROOT):
    allkeys={}; summaries={}; total=collections.Counter(); classes=collections.Counter()
    press=[]; dup=[]
    for directory in sorted((root/'ekt_metadata').iterdir()):
        if not directory.is_dir(): continue
        state=json.loads((directory/'checkpoint.json').read_text())
        ds=directory.name; assert state['dataset']==ds
        old=collections.Counter(); new=collections.Counter(); ids=set()
        for path in sorted(directory.glob('*.jsonl')):
            for line in path.read_text().splitlines():
                r=json.loads(line); ident=r['id']
                assert ident not in ids and r['dataset']==ds and not r['deleted']
                assert r['metadata_license']=='CC0-1.0' and r['fulltext_stored'] is False
                assert hashlib.sha256(ident.encode()).hexdigest()[:2]==path.stem
                assert ident.startswith('oai:searchculture.gr:/')
                key=ident[len('oai:searchculture.gr:/'):]
                assert key==r['canonical_provider_key']
                ids.add(ident); old[r['press_class']]+=1
                category=classify(r); new[category]+=1
                if key in allkeys: dup.append({'key':key,'datasets':[allkeys[key],ds]})
                else: allkeys[key]=ds
                if category!='non_press_or_unclassified':
                    press.append({'provider_key':key,'dataset':ds,'category':category,'titles':r['titles'],'dates':r['dates'],'types':r['types'],'item_rights':r['item_rights'],'source_links':r['source_links'],'whole_issue_verified':False})
        assert len(ids)==state['metadata_count'] and dict(old)==state['classification_counts']
        total.update(old); classes.update(new)
        summaries[ds]={'count':len(ids),'classes':dict(new),'done':state['done'],'checkpoint_consistent':bool(state['token'])!=bool(state['done'])}
        assert summaries[ds]['checkpoint_consistent']
    legacy=[]
    for name in ['searchculture_verified_objects_005.json','ekt_live_press_sample_005.json']:
        for r in json.loads((root/name).read_text())['records']:
            k=key_from_url(r['source_url'])
            if k in allkeys: legacy.append({'key':k,'legacy_id':r['id']})
    result={'schema_version':1,'dataset_summaries':summaries,'raw_oai_count':sum(total.values()),'unique_exact_oai_keys':len(allkeys),'cross_set_exact_duplicates':dup,'legacy_exact_overlaps':legacy,'old_classes':dict(total),'refined_classes':dict(classes),'candidate_index_count':len(press),'whole_issue_count':None,'graph_edges_added':0,'scope':'Exact provider keys only; no title-based merges or cross-provider issue identity claims'}
    out=root/'qa_008';out.mkdir(exist_ok=True)
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (out/'press_candidates.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in sorted(press,key=lambda r:r['provider_key'])))
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__': run()
