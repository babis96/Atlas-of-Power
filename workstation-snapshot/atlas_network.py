"""Read-only exploration of statements and independent text matches."""
import json
import re
from collections import Counter


def explore(c, fold, p):
    name = p.get('name', '').strip()
    query = fold(p.get('q', '').strip() or name)
    offset = max(0, int(p.get('offset', 0)))
    counts = Counter()
    timeline = []
    sources = set()
    for pk, kind, raw, url, year in c.execute("""
        SELECT pk,kind,payload,source,year FROM records
        WHERE collection='pilot' AND kind IN ('relation','financial_observation')
        ORDER BY year IS NULL,year,pk"""):
        x = json.loads(raw)
        labels = {str(x.get(k) or '').strip() for k in ('subject','object')} - {''}
        counts.update(labels)
        if name not in labels:
            continue
        if url:
            sources.add(url)
        event = {k:x.get(k) for k in ('subject','predicate','object','date','grade',
                 'evidence_status','limit','archive_ref','value','unit')}
        event.update(pk=pk, kind=kind, source=url, year=year,
                     description=x.get('evidence') or x.get('summary') or '')
        timeline.append(event)
    names = [(k,n) for k,n in counts.most_common() if query in fold(k)]
    docs = []
    if sources:
        for row in c.execute("""SELECT pk,collection,label,year,source FROM records
                WHERE kind='document' AND (collection='pilot' OR collection LIKE 'frus:%')
                ORDER BY year,pk"""):
            if row['source'] in sources:
                docs.append(dict(row))
    hits = []
    words = re.findall(r'\w+', query)
    if words and len(query)>=3 and len(query)<=500:
        phrase = '"'+' '.join(words)+'"'
        hits = [dict(r) for r in c.execute("""
            SELECT r.pk,r.collection,r.label,r.year,r.source,
                   snippet(search_index,0,'[',']','…',32) excerpt
            FROM search_index JOIN records r ON r.pk=search_index.rowid
            WHERE search_index MATCH ? AND (r.collection!='pilot' OR r.kind='document')
            ORDER BY search_index.rowid LIMIT 26 OFFSET ?""",(phrase,offset))]
    return dict(names=names,total=len(counts),timeline=timeline,docs=docs,
                hits=hits[:25],more=len(hits)>25,urls=len(sources))
