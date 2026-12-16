"""Source-scoped historical claims and dated registers."""
from urllib.parse import unquote
import hashlib
import json
from functools import lru_cache

ACTIONS = {
    'cabinet_appointment':'Διορισμός', 'cabinet_resignation':'Παραίτηση',
    'cabinet_substitution':'Αναπλήρωση', 'cabinet_departure':'Αποχώρηση',
    'cabinet_role':'Κυβερνητικός ρόλος', 'elected_to':'Εκλογή',
    'candidate_for_party':'Υποψηφιότητα', 'listed_member':'Μνεία σε κατάλογο μελών',
    'member_of':'Μέλος', 'minister_of':'Υπουργός', 'deputy_minister_of':'Υφυπουργός',
    'committee_member_of':'Συμμετοχή σε επιτροπή', 'president_of':'Πρόεδρος',
    'leader_of':'Ηγεσία', 'representative_at':'Εκπροσώπηση',
    'reported_member':'Αναφερόμενο μέλος', 'served_in':'Υπηρεσία',
    'reported_leadership_member':'Αναφερόμενο μέλος ηγεσίας',
    'office_observed':'Καταγραφή αξιώματος', 'director_of':'Διεύθυνση',
    'secretary_of':'Γραμματέας', 'cofounder_of':'Συνιδρυτής',
}


@lru_cache(maxsize=2)
def load(root,sha):
    raw=(root/'objects'/sha[:2]/sha).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError('Ασυμφωνία αρχείου ιστορικών σχέσεων')
    data=json.loads(raw)
    nodes={n['id']:{k:n[k] for k in ('id','label','kind')} for n in data['nodes']}
    if len(nodes)!=len(data['nodes']):
        raise ValueError('Διπλό αναγνωριστικό')
    return nodes,data['claims'],data['sources']


def register(c,root,fold,p):
    c.execute('BEGIN')
    row=c.execute("SELECT object_sha FROM collections WHERE id='master:history'").fetchone()
    if not row:
        raise ValueError('Λείπει η συλλογή master:history')
    nodes,claims,sources=load(root,row[0])
    key=p.get('node','')
    query=fold(p.get('q','').strip())
    year=int(p.get('year') or 0)
    status=p.get('status','')
    if key and key not in nodes:
        raise ValueError('Άγνωστο αναγνωριστικό')
    events=[]
    matches=dict(nodes) if query and not (key or year or status) else {}
    for pk,sid,label,url,yr in c.execute("""SELECT pk,source_id,label,source,year
            FROM records WHERE collection='master:history' ORDER BY pk"""):
        a=claims[int(sid.split(':')[1])]
        s,o=nodes[a['subject']],nodes[a['object']]
        if label!=s['label']+' — '+o['label']:
            raise ValueError('Ασυμφωνία αναγνωριστικών')
        if year and year!=(yr or -1) or status and a['status']!=status:
            continue
        if key and key not in (s['id'],o['id']):
            continue
        if query and query not in fold(label+' '+str(a.get('note') or '')):
            continue
        for n in (s,o):
            matches[n['id']]=n
        src=sources[a['source']]
        if unquote(src.get('url') or '')!=unquote(url):
            raise ValueError('Ασυμφωνία πηγής')
        events.append(dict(pk=pk,subject=s,object=o,action=ACTIONS.get(a['predicate'],a['predicate']),
            predicate=a['predicate'],date=a.get('event_date') or a.get('start'),end=a.get('end'),
            status=a['status'],note=a.get('note'),locator=a.get('source_locator'),
            source=url,sourceKind=src.get('kind'),ref=sid))
    events.sort(key=lambda e:(str(e['date'] or '9999'),e['action'],e['pk']))
    offset=max(0,int(p.get('offset',0)))
    return dict(total=len(events),node=nodes.get(key),events=events[offset:offset+40],
                identities=[n for n in matches.values() if query and query in fold(n['label'])][:50],
                urls=len({e['source'] for e in events if e['source']}))
