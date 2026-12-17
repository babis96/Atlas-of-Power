"""Evidence-backed knowledge hypotheses; never canonical identity merges."""
from engine import candidates
from resolution import compare

def hypotheses(db, max_bucket=256, metrics=None):
    if max_bucket<2: raise ValueError('max_bucket must be at least 2')
    metrics={} if metrics is None else metrics
    metrics.update(skipped_buckets=0, compared_pairs=0)
    groups=list(candidates(db))
    index={}
    for g in groups:
        for token in set(g['name_key'].split()):
            index.setdefault((g['kind'],token),[]).append(g)
    seen=set()
    for bucket in index.values():
        if len(bucket)>max_bucket:
            metrics['skipped_buckets']+=1
            continue
        for i,a in enumerate(bucket):
            for b in bucket[i+1:]:
                pair=tuple(sorted((a['name_key'],b['name_key'])))
                key=(a['kind'],pair)
                if key in seen: continue
                seen.add(key)
                metrics['compared_pairs']+=1
                result=compare(dict(kind=a['kind'],surface=a['name_key']),dict(kind=b['kind'],surface=b['name_key']))
                if result['status']!='review': continue
                years=sorted(set(a['observed_years']+b['observed_years']))
                yield dict(kind=a['kind'],keys=pair,comparison=result,observed_years=years,
                    temporal_review_required=a['kind']=='person' and bool(years) and years[-1]-years[0]>100,
                    evidence=a['evidence']+b['evidence'],identity_verified=False)
