"""Pairwise hypotheses only; never merge identities."""
from engine import norm
from difflib import SequenceMatcher

def compare(a,b):
    if a['kind']!=b['kind']:
        return {'status':'incompatible_kind','merge':False}
    x,y=norm(a['surface']),norm(b['surface'])
    exact=x==y
    reversed_name=a['kind']=='person' and x.split()==y.split()[::-1]
    similarity=SequenceMatcher(None,x,y,autojunk=False).ratio()
    conflicts=[]
    for field in ('birth_year','death_year'):
        if a.get(field) is not None and b.get(field) is not None and a[field]!=b[field]:
            conflicts.append(field)
    for person,other in ((a,b),(b,a)):
        year=other.get('active_year')
        if year is not None:
            if person.get('birth_year') is not None and year<person['birth_year']: conflicts.append('before_birth')
            if person.get('death_year') is not None and year>person['death_year']: conflicts.append('after_death')
    status='conflict' if conflicts else 'review' if exact or reversed_name or similarity>=.88 else 'insufficient'
    return dict(status=status,merge=False,exact=exact,reversed_name=reversed_name,similarity=similarity,conflicts=sorted(set(conflicts)))
