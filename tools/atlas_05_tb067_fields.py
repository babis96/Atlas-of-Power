#!/usr/bin/env python3
"""TB067 experimental split fields. Not production OCR or transition certification."""
import argparse,collections,hashlib,json,re,subprocess,unicodedata,os
from pathlib import Path
import cv2,numpy as np
MODELS={'ell':'4fba8a0b461038d51f1c20d043d4f2ac38c4e778f1b90830847f7bd8fa3ba726','grc':'57b735557eeb67503803cf9f99786dd0b62417931352601952a0b1a23b6c4759'}
MONTHS=['ΙΑΝΟΥΑΡΙ','ΦΕΒΡΟΥΑΡΙ','ΜΑΡΤΙ','ΑΠΡΙΛΙ','ΜΑΙ','ΙΟΥΝΙ','ΙΟΥΛΙ','ΑΥΓΟΥΣΤ','ΣΕΠΤΕΜΒΡΙ','ΟΚΤΩΒΡΙ','ΝΟΕΜΒΡΙ','ΔΕΚΕΜΒΡΙ']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fold(s):return ''.join(c for c in unicodedata.normalize('NFD',s.upper()) if unicodedata.category(c)!='Mn')
def run(im,lang,psm,tsv=False,digits=False):
 ok,b=cv2.imencode('.png',im);assert ok
 args=['tesseract','stdin','stdout','-l',lang,'--psm',str(psm)]
 if digits:args+=['-c','tessedit_char_whitelist=0123456789']
 if tsv:args+=['tsv']
 return subprocess.run(args,input=b.tobytes(),capture_output=True,check=True,timeout=30).stdout.decode('utf-8')
def lines(im):
 h,w=im.shape; out=[]
 for a,b in [(0,int(.30*h)),(int(.85*h),h)]:
  crop=im[a:b,:];crop=cv2.resize(crop,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
  # Long printed rules are separated from word recognition, without modifying original.
  mask=cv2.threshold(crop,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
  rules=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((1,max(30,int(crop.shape[1]*.45))),np.uint8))
  clean=crop.copy();clean[rules>0]=255
  groups={}
  for line in run(clean,'ell+grc',11,tsv=True).splitlines()[1:]:
   t=line.split('\t',11)
   if len(t)!=12 or t[0]!='5' or not t[11].strip():continue
   x,y,ww,hh=map(int,t[6:10])
   if ww<2 or hh<2:continue
   groups.setdefault(tuple(t[1:5]),[]).append({'text':t[11],'box':[x//2,a+y//2,(x+ww+1)//2,a+(y+hh+1)//2]})
  out.extend(sorted(v,key=lambda z:z['box'][0]) for v in groups.values())
 return out
def digits(im,t,lo,hi):
 x,y,z,t2=t['box'];h,w=im.shape
 crop=im[max(0,y-2):min(h,t2+2),max(0,x-2):min(w,z+2)]
 crop=cv2.resize(crop,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
 crop=cv2.copyMakeBorder(crop,15,15,15,15,cv2.BORDER_CONSTANT,value=255)
 raw=[]
 for l in ['ell','grc']:
  for psm in [7,8,13]:
   s=run(crop,l,psm,digits=True).strip()
   if re.fullmatch(r'\d{1,4}',s) and lo<=int(s)<=hi:raw.append(int(s))
 count=collections.Counter(raw);rank=count.most_common()
 value=None
 if rank and rank[0][1]>=3 and (len(rank)==1 or rank[0][1]>rank[1][1]):value=rank[0][0]
 # Baseline accepted only if all digit-only readings agree with it, or none available.
 base=t['text'].strip('.,:;—-')
 if value is None and re.fullmatch(r'\d{1,4}',base) and lo<=int(base)<=hi and (not raw or all(v==int(base) for v in raw)):value=int(base)
 return dict(value=value,box=t['box'],readings=raw)
def predict(im):
 issue=[];date=[];ls=lines(im)
 for line in ls:
  for i,t in enumerate(line):
   s=fold(t['text'])
   if re.fullmatch(r'(?:[\'’]?[Α]ΡΙΘ[ΜΟ]?[Σ]?|ΦΥΛΛ?Α?Δ?Ι?Ο?Ν?|ΤΕΥΧΟΣ)[.:]*',s) and i+1<len(line):
    issue.append(digits(im,line[i+1],1,9999))
   m=next((k+1 for k,v in enumerate(MONTHS) if re.fullmatch(v+r'[Α-Ω]*[.,]?',s)),None)
   if not m or i+1>=len(line):continue
   yy=digits(im,line[i+1],1800,1999)
   # A preceding number may be a day, but never invent one from month precision.
   dd=None;status='absent'
   if i>0:
    prev=line[i-1];p=fold(prev['text'])
    if not re.fullmatch(r'[-—–.,:;]+',p) and not re.search(r'ΦΥΛ|ΤΕΥΧ|ΑΡΙΘ',p) and not (i>1 and re.search(r'ΦΥΛ|ΤΕΥΧ|ΑΡΙΘ',fold(line[i-2]['text']))):
     d=digits(im,prev,1,31);dd=d['value'];status='reported' if dd is not None else 'unreadable'
   date.append(dict(month=m,year=yy['value'],day=dd,day_status=status,box=t['box'],year_box=yy['box'],year_readings=yy['readings']))
 def unique(items,keys):
  good=[x for x in items if all(x[k] is not None for k in keys)]
  u={tuple(x[k] for k in keys):x for x in good}
  return next(iter(u.values())) if len(u)==1 else None
 i=unique(issue,['value']);d=unique(date,['month','year','day_status'])
 result=None
 if i and d and d['day_status']!='unreadable':result=dict(issue=i['value'],year=d['year'],month=d['month'],day=d['day'],calendar='unspecified',normalized_date=None)
 return dict(issue_candidates=issue,date_candidates=date,issue=i,date=d,prediction=result)
def inside(box,region):
 x,y,z,t=box; a,b,c,d=region
 return a<=(x+z)/2<=c and b<=(y+t)/2<=d
def main():
 p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('manifest',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 engine=subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0];tess=Path('/usr/share/tesseract-ocr/5/tessdata');os.environ['TESSDATA_PREFIX']=str(tess)
 models={k:sha(tess/(k+'.traineddata')) for k in MODELS}
 assert engine=='tesseract 5.3.4' and models==MODELS and cv2.__version__=='4.13.0'
 mh=sha(a.manifest);man=json.loads(a.manifest.read_text());rows=[]
 for x in man['samples']:
  f=a.folder/x['path'];assert sha(f)==x['sha256']
  im=cv2.imread(str(f),cv2.IMREAD_GRAYSCALE);assert im is not None
  y=predict(im);row=dict(**x,**y)
  if x['reference']:
   ref=x['reference'];region=x['regions'];ic=y['issue_candidates'];dc=y['date_candidates']
   row['geometry']={'issue_region_hit':any(inside(z['box'],region['issue']) for z in ic),'date_region_hit':any(inside(z['box'],region['date']) for z in dc)}
   row['fields']={'issue':bool(y['issue'] and y['issue']['value']==ref['issue']),'month':bool(y['date'] and y['date']['month']==ref['month']),'year':bool(y['date'] and y['date']['year']==ref['year']),'day':bool(y['date'] and y['date']['day']==ref['day'] and y['date']['day_status']==('absent' if ref['day'] is None else 'reported'))}
  rows.append(row)
 def metrics(rr):
  pos=[x for x in rr if x['issue_start']];neg=[x for x in rr if not x['issue_start']]
  tp=sum(x['prediction'] is not None for x in pos);fp=sum(x['prediction'] is not None for x in neg)
  return dict(samples=len(rr),positive=len(pos),negative=len(neg),tp=tp,fp=fp,precision=tp/(tp+fp) if tp+fp else None,recall=tp/len(pos),coverage=(tp+fp)/len(rr),abstention=1-(tp+fp)/len(rr),field_exact={k:sum(x['fields'][k] for x in pos) for k in ('issue','year','month','day')},geometry_hits={k:sum(x['geometry'][k] for x in pos) for k in ('issue_region_hit','date_region_hit')},full_exact=sum(all(x['fields'].values()) and x['prediction'] is not None for x in pos))
 assert sha(a.manifest)==mh and len(rows)==9
 report=dict(state='experimental_split_fields_not_release',engine=engine,models=models,opencv=cv2.__version__,manifest_sha256=mh,production_switch=False,transition_metrics=None,rows=rows,summary={s:metrics([x for x in rows if x['split']==s]) for s in ('calibration','holdout')})
 a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('TB067_FIELDS',json.dumps(report['summary']))
if __name__=='__main__':main()
