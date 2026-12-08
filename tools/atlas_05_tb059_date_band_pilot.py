#!/usr/bin/env python3
"""Experimental date-band recognizer. Never used by production OCR. Frozen same-volume split."""
import argparse,hashlib,io,json,re,subprocess,unicodedata,zipfile
from pathlib import Path
from PIL import Image

def fold(s):return ''.join(c for c in unicodedata.normalize('NFD',s.upper()) if unicodedata.category(c)!='Mn').strip()
def predict(image):
 im=Image.open(io.BytesIO(image)).convert('L');w,h=im.size
 crop=im.crop((int(w*.05),int(h*.365),int(w*.92),int(h*.44)))
 b=io.BytesIO();crop.save(b,format='PNG')
 raw=subprocess.run(['tesseract','stdin','stdout','-l','ell+grc','--psm','6'],input=b.getvalue(),capture_output=True,check=True).stdout.decode()
 dt=it=None
 for line in raw.splitlines():
  s=fold(line)
  d=re.search(r'\b(ΙΑΝΟΥΑΡΙΟΥ|ΦΕΒΡΟΥΑΡΙΟΥ|ΜΑΡΤΙΟΥ|ΑΠΡΙΛΙΟΥ|ΜΑΙΟΥ|ΙΟΥΝΙΟΥ|ΙΟΥΛΙΟΥ|ΑΥΓΟΥΣΤΟΥ|ΣΕΠΤΕΜΒΡΙΟΥ|ΟΚΤΩΒΡΙΟΥ|ΝΟΕΜΒΡΙΟΥ|ΔΕΚΕΜΒΡΙΟΥ)\s+(\d{1,2})\b',s)
  n=re.search(r'ΑΡΙ[ΘΟ]ΜΟΣ\s*\.?\s*(\d{1,3})\b',s)
  if d and n and 1<=int(d[2])<=31:dt,it=d,n;break
 return dict(boundary=True if dt and it else None,printed_date_key=f'{dt[1]} {int(dt[2])}' if dt else None,printed_issue=int(it[1]) if it else None,date_iso=None,raw=raw)
def main():
 p=argparse.ArgumentParser();p.add_argument('zip');p.add_argument('gold');p.add_argument('split',choices=['calibration','holdout']);p.add_argument('output');a=p.parse_args()
 g=json.loads(Path(a.gold).read_text());z=zipfile.ZipFile(a.zip);images={x['pdf_page']:x for x in json.loads(z.read('images.json'))['images']}; rows=[]
 for x in g['boundary_pairs']:
  if x['split']!=a.split:continue
  b=z.read(images[x['right_index']]['path']);assert hashlib.sha256(b).hexdigest()==x['right_sha256']
  y=dict(id=x['id'],**predict(b));rows.append(y);print(y['id'],y['boundary'],y['printed_date_key'],y['printed_issue'])
 Path(a.output).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
