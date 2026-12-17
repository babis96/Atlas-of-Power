"""Conservative historical Greek candidate extraction, no name dictionary."""
import re
import unicodedata as ud
from engine import norm

def projection(text):
    out=[]; spans=[]
    for i,c in enumerate(text):
        if ud.combining(c):
            if spans: spans[-1]=(spans[-1][0],i+1)
            continue
        for d in ud.normalize('NFD',c):
            if not ud.combining(d):
                out.append(d); spans.append((i,i+1))
    return ''.join(out),spans

WORD=r'[Α-Ω][α-ω]{2,}'
PERSON=re.compile(r'(?<!\w)(?:κ\.|προεδρος|διευθυντης|υπουργος|βουλευτης|ιατρος)\s+('+WORD+r'\s+'+WORD+r')(?!\w)',re.I)
ORG=re.compile(r'(?<!\w)(?:Τραπεζα|Εταιρεια|Συλλογος|Επιμελητηριον)\s+(?:(?:της|των|του)\s+)?'+WORD+r'(?:\s+'+WORD+r'){0,2}')
PAIR=re.compile(r'(?<!\w)'+WORD+r'\s+'+WORD+r'(?!\w)')

def discover(text):
    projected,spans=projection(text)
    seen=set()
    for kind,pattern,group,rule in [('person',PERSON,1,'title'),('organization',ORG,0,'org_prefix'),('person',PAIR,0,'capitalized_pair')]:
        for m in pattern.finditer(projected):
            a,b=m.span(group)
            start,end=spans[a][0],spans[b-1][1]
            if any(start<y and end>x for x,y in seen): continue
            seen.add((start,end))
            surface=text[start:end]
            yield dict(kind=kind,surface=surface,start=start,end=end,name_key=norm(surface),rule=rule,status='candidate_unresolved',identity_verified=False)
