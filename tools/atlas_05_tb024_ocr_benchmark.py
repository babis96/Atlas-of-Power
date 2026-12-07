#!/usr/bin/env python3
"""Compare fixed, visually transcribed metadata regions; no article OCR persisted."""
import argparse,hashlib,json,subprocess,tempfile,unicodedata
from pathlib import Path
from PIL import Image,ImageOps

def norm(s):return ' '.join(unicodedata.normalize('NFC',s).upper().split())
def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        new=[i]
        for j,y in enumerate(b,1):new.append(min(new[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=new
    return row[-1]
def otsu(im):
    hist=im.histogram();n=sum(hist);total=sum(i*v for i,v in enumerate(hist));count=sm=0;best=-1;t=128
    for i,v in enumerate(hist):
        count+=v;sm+=i*v
        if not count or count==n:continue
        var=count*(n-count)*(sm/count-(total-sm)/(n-count))**2
        if var>best:best=var;t=i
    return im.point(lambda v:255 if v>t else 0)
def run(directory,refs):
    d=Path(directory);manifest=json.loads((d/'manifest.json').read_text());samples={(x['item'],x['ordinal']):x for x in manifest['samples'] if x.get('file')}
    result=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'region.png'
        for ref in refs:
            x=samples[(ref['item'],ref['ordinal'])];data=d/x['file'];assert hashlib.sha256(data.read_bytes()).hexdigest()==ref['image_sha256']==x['http']['sha256']
            with Image.open(data) as image:
                region=image.crop(ref['box']).convert('L')
            high=ImageOps.autocontrast(region,cutoff=1)
            if high.height<100:high=high.resize((high.width*2,high.height*2),Image.Resampling.LANCZOS)
            variants={'raw_psm11':(region,11),'raw_psm7':(region,7),'contrast_scale_psm7':(ImageOps.expand(high,border=12,fill=255),7),'otsu_scale_psm7':(ImageOps.expand(otsu(high),border=12,fill=255),7),'ell_raw_psm11':(region,11),'ell_raw_psm7':(region,7),'ell_raw_psm13':(region,13)}
            expected=norm(ref['reference']);scores={}
            for name,(im,psm) in variants.items():
                im.save(p)
                q=subprocess.run(['tesseract',str(p),'stdout','-l','ell' if name.startswith('ell_') else 'ell+eng','--psm',str(psm)],capture_output=True,text=True,timeout=30,check=True)
                actual=norm(q.stdout);ed=distance(expected,actual)
                scores[name]={'text':actual,'edits':ed,'reference_chars':len(expected),'exact':ed==0}
            result.append({**ref,'scores':scores})
    agg={}
    for name in result[0]['scores']:
        v=[r['scores'][name] for r in result];n=sum(s['reference_chars'] for s in v);ed=sum(s['edits'] for s in v)
        agg[name]={'edits':ed,'reference_chars':n,'cer':ed/n,'exact_regions':sum(s['exact'] for s in v),'regions':len(v)}
    return {'scope':'Six preselected factual metadata crops, two visually identified front pages; not held-out or body text OCR; visually transcribed by model, not human reviewed','tesseract':subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0],'regions':result,'aggregate':agg}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('references');p.add_argument('out');a=p.parse_args()
    refs=json.loads(Path(a.references).read_text());d=run(a.directory,refs['regions'] if isinstance(refs,dict) else refs)
    Path(a.out).write_text(json.dumps(d,ensure_ascii=False,indent=2));print(json.dumps(d['aggregate'],indent=2))
