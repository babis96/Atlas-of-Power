"""Replay the exact pinned UNGA archives into source-local matrices.
No R code execution. No mapping between historical and modern countries.
"""
from pathlib import Path
import bz2
import struct
import json
import hashlib
from collections import Counter
import atlas_06_tb137_unga_verify as prior
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/"docs/atlas-06"
def read_json(p):return json.loads(p.read_text(encoding="utf-8"))
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
class XDR:
    def __init__(self,path,sha,size):
        raw=path.read_bytes()
        assert blob(raw)==sha
        self.buf=bz2.decompress(raw)
        assert len(self.buf)==size and self.buf[:7]==b"RDX2\nX\n"
        self.p=19
    def integer(self):
        x=struct.unpack_from(">i",self.buf,self.p)[0];self.p+=4;return x
    def typ(self,t):
        x=self.integer();assert x&255==t,(self.p-4,x,t);return x
    def char(self):
        flags=self.typ(9);n=self.integer()
        if n==-1:return None
        assert 0<=n<=1000
        x=self.buf[self.p:self.p+n];self.p+=n
        return x.decode("latin-1" if flags&32768 else "utf-8")
    def vec(self,t,n=None):
        self.typ(t);k=self.integer()
        if n is not None:assert k==n
        if t==16:return [self.char() for _ in range(k)]
        fmt="d" if t==14 else "i"
        v=struct.unpack_from(">"+str(k)+fmt,self.buf,self.p);self.p+=struct.calcsize(">"+str(k)+fmt);return v
    def start(self,name,cols):
        self.typ(2);self.typ(1);assert self.char()==name
        self.typ(19);assert self.integer()==cols
    def levels(self):
        self.typ(2);self.typ(1);assert self.char()=="levels"
        return self.vec(16)
def main():
    m=read_json(DOC/"tb138-unga-manifest.json")
    roll=prior.read_roll_calls()
    index={r[0]:i for i,r in enumerate(roll)}
    assert len(index)==6203
    x=XDR(ROOT/"research/unga/tb137-un_votes.rda",m["vote_blob"],33378470)
    x.start("un_votes",4)
    ids=x.vec(14);n=len(ids);assert n==870109
    names=x.vec(16,n);codes=x.vec(16,n);votes=x.vec(13,n)
    assert x.levels()==["yes","abstain","no"]
    entities={}
    for i,name,code,v in zip(ids,names,codes,votes):
        assert i.is_integer() and v in (1,2,3) and i in index
        key=(code,name)
        if key not in entities:entities[key]=bytearray(b"0"*6203)
        cells=entities[key]
        j=index[i];assert cells[j]==48
        cells[j]=48+v
    seen=set();counts=Counter()
    for part in m["shards"]:
        path=DOC/part["file"];assert blob(path.read_bytes())==part["blob"]
        d=read_json(path);assert len(d["entities"])==part["entities"]
        count=0
        for e in d["entities"]:
            key=(e["code"],e["name"]);assert key not in seen;seen.add(key)
            expected=entities[key].decode("ascii");assert e["votes"]==expected
            actual=len(expected)-expected.count("0")
            assert actual==e["count"];count+=actual
            counts.update(expected)
        assert count==part["count"]
    assert seen==set(entities) and len(seen)==m["entities"]==200
    assert sum(counts[str(v)] for v in (1,2,3))==m["source_rows"]==n
    assert [counts[str(v)] for v in (1,2,3)]==[693664,110897,65548]
    t=XDR(ROOT/"research/unga/tb138-un_roll_call_issues.rda",m["topic_blob"],103928)
    t.start("un_roll_call_issues",3)
    ids=t.vec(13);codes=t.vec(16,len(ids));values=t.vec(13,len(ids));levels=t.levels()
    rows=[[i,c,levels[v-1]] for i,c,v in zip(ids,codes,values)]
    p=DOC/m["topics_file"];assert blob(p.read_bytes())==m["topics_json_blob"]
    d=read_json(p)
    assert d["rows"]==rows and len(rows)==m["topic_rows"]==5745
    assert len({(i,c) for i,c,_ in rows})==len(rows) and all(i in index for i,c,_ in rows)
    print("TB138_UNGA_MATRIX_REPLAY_PASS 870109 200 6203 5745")
if __name__=="__main__":main()
