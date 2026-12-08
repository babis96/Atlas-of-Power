#!/usr/bin/env python3
"""Experimental issue-start detector: no production changes; no old holdout tuning."""
import argparse,hashlib,json,re,subprocess,unicodedata,os
from pathlib import Path
import cv2,numpy as np
MONTHS=['ΙΑΝΟΥΑΡΙ','ΦΕΒΡΟΥΑΡΙ','ΜΑΡΤΙ','ΑΠΡΙΛΙ','ΜΑΙ','ΙΟΥΝΙ','ΙΟΥΛΙ','ΑΥΓΟΥΣΤ','ΣΕΠΤΕΜΒΡΙ','ΟΚΤΩΒΡΙ','ΝΟΕΜΒΡΙ','ΔΕΚΕΜΒΡΙ']
MODELS={'ell':'4fba8a0b461038d51f1c20d043d4f2ac38c4e778f1b90830847f7bd8fa3ba726','grc':'57b735557eeb67503803cf9f99786dd0b62417931352601952a0b1a23b6c4759'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fold(s):return ''.join(c for c in unicodedata.normalize('NFD',s.upper()) if unicodedata.category(c)!='Mn')
def bands(im):
 h,w=im.shape; top=im[:int(h*.64),:]; mask=cv2.threshold(top,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
 horizontal=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((1,max(20,int(w*.23))),np.uint8))
 rows=np.where(np.count_nonzero(horizontal,axis=1)>w*.22)[0];runs=[]
 for y in rows:
  if runs and y<=runs[-1][-1]+2:runs[-1].append(int(y))
  else:runs.append([int(y)])
 out=[]
 for a,b in zip(runs,runs[1:]):
  if .005*h<=b[0]-a[-1]<=.09*h:out.append((max(0,a[-1]+1),min(len(top),b[0]),'paired_rules'))
 for a in runs:
  for lo,hi in [(a[0]-int(h*.035),a[0]),(a[-1]+1,a[-1]+int(h*.035))]:
   if hi-lo>5:out.append((max(0,lo),min(len(top),hi),'adjacent_rule'))
 clean=cv2.subtract(mask,horizontal);counts=np.count_nonzero(clean,axis=1);idx=np.where(counts>max(3,int(w*.012)))[0];line=[]
 for y in idx:
  if line and y<=line[-1][-1]+max(2,int(h*.003)):line[-1].append(int(y))
  else:line.append([int(y)])
 for z in line:
  a,b=z[0],z[-1]+1
  if .004*h<=b-a<=.04*h:out.append((max(0,a-3),min(len(top),b+3),'projection'))
 result=[];seen=set()
 for a,b,k in out:
  if b-a<6 or (a,b) in seen:continue
  seen.add((a,b));result.append((a,b,k))
 return result[:22]
def parse(raw):
 s=fold(raw); year=re.search(r'\b(18\d{2}|19\d{2})\b',s)
 m=re.search(r'\b('+'|'.join(MONTHS)+r')[Α-Ω]*\b',s)
 issue=re.search(r'(?:ΑΡΙΘΜ\.?|ΑΡΙΘ\.?|ΦΥΛΛΑΔΙΟΝ|ΦΥΛΛΟΝ|ΤΕΥΧΟΣ)\s*[:.]?\s*(\d{1,4}|[Α-Ω])(?:[΄’\'.]|\b)',s)
 if not(year and m and issue):return None
 before=s[:m.start()];after=s[m.end():]; day=re.search(r'\b([1-9]|[12]\d|3[01])\s*[,.-]?\s*$',before)
 if not day:day=re.match(r'\s*([1-9]|[12]\d|3[01])\b(?!\d)',after)
 token=issue[1]; n=int(token) if token.isdigit() else {'Α':1,'Β':2,'Γ':3,'Δ':4,'Ε':5,'Ζ':7,'Η':8,'Θ':9}.get(token)
 if not n:return None
 return dict(year=int(year[1]),month=MONTHS.index(m[1])+1,day=int(day[1]) if day else None,issue=n,calendar='unspecified',normalized_date=None)
def predict(p):
 im=cv2.imread(str(p),cv2.IMREAD_GRAYSCALE);assert im is not None
 out=[]
 for a,b,kind in bands(im):
  crop=im[a:b,:];crop=cv2.resize(crop,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC);crop=cv2.copyMakeBorder(crop,12,12,12,12,cv2.BORDER_CONSTANT,value=255)
  ok,img=cv2.imencode('.png',crop);assert ok
  raw=subprocess.run(['tesseract','stdin','stdout','-l','ell+grc','--psm','7'],input=img.tobytes(),capture_output=True,check=True,timeout=20).stdout.decode('utf-8')
  y=parse(raw)
  if y:out.append(dict(prediction=y,band=[a,b],kind=kind))
 unique={json.dumps(x['prediction'],sort_keys=True):x for x in out}
 return dict(prediction=next(iter(unique.values()))['prediction'] if len(unique)==1 else None,candidates=list(unique.values()),bands=len(bands(im)))
def main():
 p=argparse.ArgumentParser();p.add_argument('djvu',type=Path);p.add_argument('agri',type=Path);p.add_argument('manifest',type=Path);p.add_argument('output',type=Path);p.add_argument('--calibration-only',action='store_true');a=p.parse_args()
 engine=subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0];tess=Path('/usr/share/tesseract-ocr/5/tessdata');os.environ['TESSDATA_PREFIX']=str(tess)
 models={k:sha(tess/(k+'.traineddata')) for k in MODELS};assert models==MODELS and cv2.__version__=='4.13.0'
 if not a.calibration_only:assert engine=='tesseract 5.3.4'
 refs=json.loads(a.manifest.read_text());mh=sha(a.manifest);rows=[]
 for x in refs['samples']:
  if a.calibration_only and x['split']!='calibration':continue
  p=(a.djvu if x['artifact']==16136731308 else a.agri)/x['path'];assert sha(p)==x['sha256'];pred=predict(p);rows.append(dict(**x,**pred))
 def metrics(rr):
  pos=[x for x in rr if x['issue_start']];neg=[x for x in rr if not x['issue_start']];tp=sum(x['prediction'] is not None for x in pos);fp=sum(x['prediction'] is not None for x in neg)
  def exact(x):return x['prediction'] is not None and all(x['prediction'][k]==x['reference'][k] for k in ['year','month','day','issue'])
  return dict(samples=len(rr),positive=len(pos),negative=len(neg),tp=tp,fp=fp,fn=len(pos)-tp,negative_abstentions=len(neg)-fp,precision=tp/(tp+fp) if tp+fp else None,recall=tp/len(pos) if pos else None,coverage=(tp+fp)/len(rr) if rr else None,abstention=1-(tp+fp)/len(rr) if rr else None,month_precision_exact=sum(exact(x) for x in pos if x['reference']['day'] is None),month_precision_total=sum(x['reference']['day'] is None for x in pos),day_precision_exact=sum(exact(x) for x in pos if x['reference']['day'] is not None),day_precision_total=sum(x['reference']['day'] is not None for x in pos))
 report=dict(state='experimental_issue_start_only',engine=engine,models=models,opencv=cv2.__version__,manifest_sha256=mh,production_switch=False,transition_metrics=None,rows=rows,summary={s:metrics([x for x in rows if x['split']==s]) for s in sorted({x['split'] for x in rows})});assert sha(a.manifest)==mh
 a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report['summary']))
if __name__=='__main__':main()
