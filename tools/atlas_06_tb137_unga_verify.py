"""Read the pinned unvotes RDX2 archive; fail closed on any layout change.
Only the four known columns are decoded. No R code is executed.
"""
from pathlib import Path
import bz2
import struct
import json
import hashlib
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=ROOT/"research/unga/tb137-un_votes.rda"
DATA=ROOT/"docs/atlas-06/tb137-unga-greece-votes.json"
AUDIT=ROOT/"docs/atlas-06/tb137-unga-vote-audit.json"

def read():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="10eaa7bbd26fcc95e52b37c1486eac17eb707860"
    assert len(raw)==262083
    buf=bz2.decompress(raw)
    assert len(buf)==33378470 and buf[:7]==b"RDX2\nX\n"
    p=19
    def integer():
        nonlocal p
        x=struct.unpack_from(">i",buf,p)[0];p+=4;return x
    def typ(t):
        x=integer()
        assert x&255==t,(p-4,x,t)
        return x
    def char():
        nonlocal p
        typ(9);n=integer()
        if n==-1:return None
        assert 0<=n<=1000
        x=buf[p:p+n];p+=n
        return x.decode("latin-1")
    typ(2);typ(1);assert char()=="un_votes"
    typ(19);assert integer()==4
    typ(14);n=integer();assert n==870109
    ids=struct.unpack_from(">"+str(n)+"d",buf,p);p+=8*n
    assert all(v.is_integer() for v in ids)
    typ(16);assert integer()==n
    greek_name={i for i in range(n) if char()=="Greece"}
    typ(16);assert integer()==n
    country=Counter();greek=[]
    for i in range(n):
        code=char();country[code]+=1
        if code=="GR":greek.append(i)
    assert set(greek)==greek_name
    typ(13);assert integer()==n
    votes=struct.unpack_from(">"+str(n)+"i",buf,p);p+=4*n
    typ(2);typ(1);assert char()=="levels"
    typ(16);assert integer()==3
    levels=[char() for _ in range(3)]
    assert levels==["yes","abstain","no"] and set(votes)=={1,2,3}
    return [[int(ids[i]),levels[votes[i]-1]] for i in greek],{
        "rows":n,"distinct_rcids":len(set(ids)),
        "country_codes_including_missing":len(country),
        "missing_country_code":country[None],
        "vote_counts":dict(Counter(levels[v-1] for v in votes)),
        "country_counts":dict(country),
    }


def read_roll_calls():
    from datetime import date,timedelta
    raw=(ROOT/"research/unga/tb137-un_roll_calls.rda").read_bytes()
    assert len(raw)==212577
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="e2333b97696fe2f45538e2aba0688b3af6e1cf18"
    buf=bz2.decompress(raw)
    assert len(buf)==1683452 and buf[:7]==b"RDX2\nX\n"
    p=19
    def integer():
        nonlocal p
        x=struct.unpack_from(">i",buf,p)[0];p+=4;return x
    def typ(t):
        x=integer()
        assert x&255==t,(p-4,x,t)
        return x
    def char():
        nonlocal p
        typ(9);n=integer()
        if n==-1:return None
        assert 0<=n<=1000
        x=buf[p:p+n];p+=n
        return x.decode("latin-1")
    typ(2);typ(1);assert char()=="un_roll_calls"
    typ(19);assert integer()==9
    typ(13);n=integer();assert n==6203
    ids=struct.unpack_from(">"+str(n)+"i",buf,p);p+=4*n
    typ(14);assert integer()==n;p+=8*n
    typ(13);assert integer()==n;p+=4*n
    typ(14);assert integer()==n
    dates=struct.unpack_from(">"+str(n)+"d",buf,p);p+=8*n
    typ(2);typ(1);assert char()=="class"
    typ(16);assert integer()==1 and char()=="Date"
    typ(254)
    typ(16);assert integer()==n
    unres=[char() for _ in range(n)]
    assert all(v.is_integer() for v in dates)
    rows=[[i,(date(1970,1,1)+timedelta(days=int(d))).isoformat(),u] for i,d,u in zip(ids,dates,unres)]
    assert len(set(ids))==n
    return rows

def main():
    rows,summary=read()
    doc=json.loads(DATA.read_text());a=json.loads(AUDIT.read_text())["archive"]
    assert doc["rows"]==rows and doc["count"]==len(rows)==6081
    assert len({r[0] for r in rows})==len(rows)
    assert dict(Counter(r[1] for r in rows))==a["greek_vote_counts"]
    for k in ("rows","distinct_rcids","country_codes_including_missing","missing_country_code","vote_counts"):
        assert summary[k]==a[k],k
    assert summary["country_counts"]=={x["code"]:x["count"] for x in a["country_counts"]}
    rolls=read_roll_calls()
    rdoc=json.loads((ROOT/"docs/atlas-06/tb137-unga-roll-calls.json").read_text())
    jdoc=json.loads((ROOT/"docs/atlas-06/tb137-unga-greece-index.json").read_text())
    assert rdoc["rows"]==rolls and rdoc["count"]==6203
    lookup={r[0]:r[1:] for r in rolls}
    assert len(lookup)==6203 and all(i in lookup for i,v in rows)
    assert jdoc["rows"]==[[i,v,*lookup[i]] for i,v in rows]
    print("TB137_UNGA_BINARY_REPLAY_PASS 870109 6081 6203")
if __name__=="__main__":main()
