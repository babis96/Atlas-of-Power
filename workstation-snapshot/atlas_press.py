"""Import selected newspaper pages from Europeana's public page-level EDM ZIP."""
import hashlib,html,json,re,sqlite3,struct,sys,urllib.request,zlib,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import atlas

URL='https://download.europeana.eu/newspapers/fulltext/edm/9200300.zip'
TOTAL=124094779192
ETAG='"1ce4a00f38-58426ac33dddc"'


def page(raw,entry):
    pos,size,length,crc,issue,n,date,expected=entry
    if len(raw)!=length or zlib.crc32(raw)!=crc:raise ValueError('CRC')
    if ('/9200300/'+issue+'/').encode() not in raw:raise ValueError('issue')
    match=re.search(rb'<rdf:value[^>]*>(.*?)</rdf:value>',raw,re.S)
    if not match:raise ValueError('no text')
    text=html.unescape(match[1].decode())
    img=re.search(rb'<!ENTITY img\s+"(http[s]?://iiif.onb.ac.at/images/ANNO/[^"]+)"',raw)
    link=img[1].decode().replace('http://','https://') if img else ''
    digest=hashlib.sha256(text.encode()).hexdigest()
    return issue,n,date,text,atlas.fold(text),digest,expected,link,pos,crc


def fetch(entries):
    start=entries[0][0]
    end=entries[-1][0]+entries[-1][1]+94
    if not 0<=start<end<TOTAL or end-start>10000000:raise ValueError('range')
    req=urllib.request.Request(URL,headers={'Range':f'bytes={start}-{end}','If-Match':ETAG})
    for i in range(3):
        try:
            with urllib.request.urlopen(req,timeout=30) as f:
                if f.status!=206 or f.headers.get('Content-Range')!=f'bytes {start}-{end}/{TOTAL}':
                    raise ValueError('unexpected HTTP range')
                b=f.read(end-start+1)
            break
        except OSError:
            if i==2:raise
            time.sleep(2**i)
    pages=[]
    for entry in entries:
        pos,size,length,crc,issue,n,date,expected=entry
        off=pos-start
        if b[off:off+4]!=b'PK\x03\x04' or length>16000000:raise ValueError('header')
        l,e=struct.unpack_from('<HH',b,off+26)
        if b[off+30:off+30+l]!=f'9200300/{issue}/{n}.xml'.encode():raise ValueError('filename')
        offset=off+30+l+e
        raw=zlib.decompressobj(-15).decompress(b[offset:offset+size],length+1)
        pages.append(page(raw,entry))
    return pages


def run(index):
    rows=json.loads(Path(index).read_text())
    c=sqlite3.connect(atlas.DATA/'press.sqlite',timeout=30)
    c.execute("""CREATE TABLE IF NOT EXISTS ocr(issue TEXT,n INTEGER,date TEXT,body TEXT,folded TEXT,
        sha TEXT,expected TEXT,image TEXT,offset INTEGER,crc INTEGER,PRIMARY KEY(issue,n))""")
    done=set(c.execute('SELECT issue,n FROM ocr'))
    groups=[]
    for entry in rows:
        pos,size,length,crc,issue,n,date,expected=entry
        if date<'1821' or (issue,n) in done:continue
        if not groups or groups[-1][0][4]!=issue:groups.append([])
        groups[-1].append(entry)
    groups.sort(key=lambda g:g[0][6])
    print(len(groups),'issues',flush=True)
    def safe(g):
        try:return fetch(g)
        except Exception as exc:return str(exc)
    with ThreadPoolExecutor(3) as pool:
        for i,result in enumerate(pool.map(safe,groups)):
            if isinstance(result,str):
                print(groups[i][0][4],result,flush=True)
                if i>=4 and not c.execute('SELECT 1 FROM ocr LIMIT 1').fetchone():break
                continue
            with c:c.executemany('INSERT OR IGNORE INTO ocr VALUES(?,?,?,?,?,?,?,?,?,?)',result)
            if i%50==0:print(i,groups[i][0][6],flush=True)
    print(c.execute('SELECT count(*),sum(sha=expected) FROM ocr').fetchone())
    c.close()


if __name__=='__main__':run(sys.argv[1])
