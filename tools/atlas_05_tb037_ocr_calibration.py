#!/usr/bin/env python3
"""TB037 calibration only: fixed v2 segmentation, grayscale/Otsu/adaptive and DAWG ablation.
No independent holdout references are read. No text corrections or accent removal."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from atlas_05_tb033_line_segmentation import threshold,metrics,selftest
from atlas_05_tb034_line_core_v2 import core_bands

def variants(im):
    gray=np.array(im.convert("L").resize((im.width*2,im.height*2),Image.Resampling.LANCZOS))
    return {"adaptive":threshold(im),"gray":255-gray,
            "otsu":cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]}

def recognize(mask,lang,dawg):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"line.png"
        Image.fromarray(255-np.pad(mask,((12,12),(12,12)))).save(p)
        cmd=["tesseract",str(p),"stdout","-l",lang,"--psm","7"]
        if not dawg:cmd+=["-c","load_system_dawg=0","-c","load_freq_dawg=0"]
        return subprocess.check_output(cmd,stderr=subprocess.DEVNULL,text=True,timeout=45)

def main(directory,out):
    selftest()
    r=json.loads(Path("docs/atlas-05/tb032-review.json").read_text())
    base=next(x for x in r["polytonic"]["refs"] if x["id"]=="1791-next-two-lines")
    refs=[base,dict(base,id="1791-following-two-lines",box=[38,1735,858,1844],
        reference="διὰ τοῦτο ϗ πρέπει νὰ συγκινωνηθῇ μὲ ὅλον ὁποῦ αὐτὴ ἡ συμμαχία κατὰ τά-",manual_cut=53)]
    rows=[]
    for ref in refs:
        paths=list(Path(directory).rglob(ref["file"]));assert len(paths)==1
        p=paths[0];assert hashlib.sha256(p.read_bytes()).hexdigest()==ref["sha256"]
        with Image.open(p) as im:vs=variants(im.crop(ref["box"]))
        bs=core_bands(vs["adaptive"])
        assert bs and all(v.shape==vs["adaptive"].shape for v in vs.values())
        for method,mask in vs.items():
            for lang in ("grc","ell+grc"):
                for dawg in (True,False):
                    pred=" ".join(recognize(mask[a:b],lang,dawg) for a,b in bs)
                    rows.append(dict(id=ref["id"],method=method,lang=lang,dawg=dawg,bands=bs,metrics=metrics(ref["reference"],pred)))
    assert len(rows)==24
    groups={}
    for row in rows:
        key=(row["method"],row["lang"],row["dawg"]);m=row["metrics"]
        g=groups.setdefault(key,dict(chars=0,words=0,edits=0,word_edits=0))
        for k in g:g[k]+=m[k]
    aggregate=[dict(method=k[0],lang=k[1],dawg=k[2],**v,cer=v["edits"]/v["chars"],wer=v["word_edits"]/v["words"]) for k,v in groups.items()]
    result=dict(state="calibration_only",scope="Two previously examined 1791 crops, same publication; no 1825/1827/1832/1896 holdout used; strict NFC",rows=rows,aggregate=aggregate)
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("TB037_OCR_CALIBRATION",json.dumps(result))
if __name__=="__main__":main(*sys.argv[1:])
