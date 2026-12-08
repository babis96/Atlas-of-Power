import cv2,numpy as np,subprocess,hashlib,collections,json,re, pathlib
from concurrent.futures import ThreadPoolExecutor
P=pathlib.Path(__file__).parent
samples=[('658','issue',(508,95,594,141),'658'),('658','year',(1230,472,1281,494),'1888'),('658','day',(1066,473,1083,493),'7'),('659','issue',(511,92,597,137),'659'),('659','year',(1233,469,1286,490),'1888'),('659','day',(1062,469,1091,490),'14')]
hashes={'658':'0138bc4ebadf80385c74a7e3f1185202fa3248982c59b809bc72405281ef831e','659':'2ce40f72b6f09230156f7f6519a2604403e7d560dc01836e13034ed6116dcac9'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def components(im):
 mask=cv2.threshold(im,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
 n,labels,stats,_=cv2.connectedComponentsWithStats(mask,8)
 hs=[int(h) for x,y,w,h,a in stats[1:] if a>=4 and h>=3 and w<3*h]
 if not hs:return []
 H=float(np.median(hs));out=[]
 for i,(x,y,w,h,a) in enumerate(stats[1:],1):
  if w>=3*h and h<=0.45*H:continue
  if h<0.45*H or a<4:continue
  if w>1.3*h:return []
  glyph=np.full((h,w),255,np.uint8);glyph[labels[y:y+h,x:x+w]==i]=0;out.append((int(x),int(y),int(w),int(h),glyph))
 out.sort(key=lambda t:t[0]);return [] if any(a[0]+a[2]>b[0] for a,b in zip(out,out[1:])) else out

def normalize(g, height=48, canvas=80, aspect=True):
 w=max(1,round(g.shape[1]*height/g.shape[0])) if aspect else 32
 w=min(w,canvas-8); im=cv2.resize(g,(w,height),interpolation=cv2.INTER_CUBIC)
 out=np.full((canvas,canvas),255,np.uint8);y=(canvas-height)//2;x=(canvas-w)//2;out[y:y+height,x:x+w]=im
 return out

def tesseract(g, arm):
 configs={'greek_baseline':[(h,l,10) for h in (32,48,64) for l in ('ell','grc')], 'latin_baseline':[(h,'eng',psm) for h in (32,48,64) for psm in (10,13)],'centered_eng':[(h,'eng',psm) for h in (36,48,60) for psm in (10,13)],'centered_ell_grc':[(h,l,10) for h in (36,48,60) for l in ('ell','grc')]}
 votes=[]
 for h,lang,psm in configs[arm]:
  if arm.startswith('centered'):im=normalize(g,h)
  else:
   w=max(1,round(g.shape[1]*h/g.shape[0])); im=cv2.resize(g,(w,h),interpolation=cv2.INTER_NEAREST if arm=='greek_baseline' else cv2.INTER_CUBIC);p=16 if arm=='greek_baseline' else 10;im=cv2.copyMakeBorder(im,p,p,p,p,cv2.BORDER_CONSTANT,value=255)
  ok,b=cv2.imencode('.png',im);assert ok
  v=subprocess.run(['tesseract','stdin','stdout','-l',lang,'--psm',str(psm),'-c','tessedit_char_whitelist=0123456789'],input=b.tobytes(),capture_output=True,check=True,timeout=10).stdout.decode().strip()
  votes.append(v if re.fullmatch('[0-9]',v) else None)
 rank=collections.Counter(v for v in votes if v is not None).most_common();pred=rank[0][0] if rank and rank[0][1]>=4 and (len(rank)==1 or rank[0][1]>rank[1][1]) else None
 return pred,votes

fields=[]
for issue,field,(l,t,r,b),expected in samples:
 f=P/f'hestia-{issue}-p001.png';assert sha(f)==hashes[issue];im=cv2.imread(str(f),0);glyphs=components(im[t:b,l:r]);assert len(glyphs)==len(expected);fields.append((issue,field,expected,glyphs))
# Template training explicitly conditional: other issue only, known calibration labels; no old/new holdout.
# Retain unsupported characters as abstentions; require absolute match and margin fixed before execution.
def template(g, other):
 v=normalize(g,48,80,False).astype(np.float32)/255.;scores={}
 for label,img in other:
  q=normalize(img,48,80,False).astype(np.float32)/255.;d=float(np.mean(abs(v-q)));scores[label]=min(scores.get(label,1.),d)
 rank=sorted(scores.items(),key=lambda x:x[1]);return (rank[0][0] if len(rank)>1 and rank[0][1]<=0.04 and rank[1][1]-rank[0][1]>=0.01 else None),rank
arms=['greek_baseline','latin_baseline','centered_eng','centered_ell_grc','other_issue_template'];tasks=[(issue,field,expected,glyphs,arm) for issue,field,expected,glyphs in fields for arm in arms]
def run(x):
 issue,field,expected,glyphs,arm=x
 other=[(d,g[-1]) for i,f,e,gs in fields if i!=issue for d,g in zip(e,gs)]
 preds=[template(g[-1],other) if arm=='other_issue_template' else tesseract(g[-1],arm) for g in glyphs];value=''.join(v[0] for v in preds) if all(v[0] is not None for v in preds) else None
 return dict(issue=issue,field=field,expected=expected,arm=arm,value=value,glyphs=preds,exact=value==expected,component_count=len(glyphs))
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,tasks))
summary={arm:dict(exact=sum(r['exact'] for r in rows if r['arm']==arm),abstained=sum(r['value'] is None for r in rows if r['arm']==arm),wrong=sum(r['value'] is not None and not r['exact'] for r in rows if r['arm']==arm),total=6) for arm in arms}
models={k:sha(pathlib.Path('/usr/share/tesseract-ocr/5/tessdata')/(k+'.traineddata')) for k in ('ell','grc','eng')}
report=dict(state='conditional_calibration_only_not_release',artifact=16138389107,source_sha256=hashes,engine=subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0],models=models,opencv=cv2.__version__,numpy=np.__version__,production_switch=False,holdout_evaluated=False,template_thresholds={'mean_absolute_error_max':.04,'margin_min':.01},summary=summary,rows=rows)
(P/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False))
