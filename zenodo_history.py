"""Bounded remote ZIP inspection for the licensed Zenodo record."""
import io,json,re,urllib.request,zipfile
from greek_parliament_import import FILES,blob_sha,parse
RECORD="https://zenodo.org/api/records/7005201"
LIMIT=16*1024*1024
class RangeFile(io.RawIOBase):
    def __init__(self,url):
        self.url=url; self.pos=0; self.used=0
        data,total=self.fetch(0,0)
        self.size=total
    def fetch(self,start,end):
        n=end-start+1
        if n>LIMIT-self.used: raise ValueError("transfer budget exceeded")
        req=urllib.request.Request(self.url,headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity","User-Agent":"Atlas-of-Power/1.0"})
        with urllib.request.urlopen(req,timeout=60) as r:
            if r.status!=206: raise ValueError("HTTP Range unsupported")
            m=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",r.headers.get("Content-Range",""))
            if not m or tuple(map(int,m.groups()[:2]))!=(start,end): raise ValueError("invalid Content-Range")
            data=r.read(n+1)
            if len(data)!=n: raise ValueError("range length mismatch")
            self.used+=n
            return data,int(m[3])
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self,offset,whence=0):
        pos={0:0,1:self.pos,2:self.size}[whence]+offset
        if pos<0: raise ValueError("negative position")
        self.pos=pos
        return pos
    def read(self,n=-1):
        n=min(self.size-self.pos,n if n>=0 else self.size)
        if n<=0:return b""
        data,total=self.fetch(self.pos,self.pos+n-1)
        if total!=self.size: raise ValueError("archive size changed")
        self.pos+=len(data)
        return data

def extract(z):
    result={}
    for name,(sha,fields) in FILES.items():
        matches=[x for x in z.infolist() if x.filename.rsplit("/",1)[-1]==name]
        if len(matches)!=1: raise ValueError("missing or ambiguous member: "+name)
        member=matches[0]
        if member.file_size>4*1024*1024: raise ValueError("member exceeds limit")
        data=z.read(member)
        actual=blob_sha(data)
        rows=len(list(parse(data,fields)))
        result[name]={"sha":actual,"matches_git":actual==sha,"rows":rows}
    return result

def main():
    with urllib.request.urlopen(RECORD,timeout=30) as r: record=json.load(r)
    license=record["metadata"]["license"]["id"]
    if license.lower()!="cc-by-4.0": raise ValueError("unexpected license")
    candidates=[f for f in record["files"] if f["key"].lower().endswith(".zip") and f.get("checksum")=="md5:81b2db432707334f85bd6feb44caac79"]
    if len(candidates)!=1: raise ValueError("archive identity not confirmed")
    url=candidates[0]["links"]["self"]
    if not url.startswith("https://zenodo.org/"): raise ValueError("unexpected archive host")
    with RangeFile(url) as remote,zipfile.ZipFile(remote) as z:
        print(json.dumps({"license":license,"members":extract(z),"bytes_transferred":remote.used},indent=2))
if __name__=="__main__": main()
