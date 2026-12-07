#!/usr/bin/env python3
"""Read Tesseract TSV literally, never interpret OCR quotation marks as CSV syntax."""
import math,subprocess,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
HEADER="level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
def parse(raw):
    lines=raw.splitlines()
    if not lines or lines[0].rstrip("\r")!=HEADER:raise ValueError("unexpected TSV header")
    words=[]
    for i,line in enumerate(lines[1:],2):
        if not line:continue
        fields=line.split("\t",11)
        if len(fields)!=12:raise ValueError(f"invalid TSV row {i}")
        level,page,block,par,ln,word,x,y,w,h=map(int,fields[:10])
        conf=float(fields[10]);t=fields[11]
        if not math.isfinite(conf) or any(ord(c)<32 for c in t):raise ValueError(f"invalid TSV confidence/text {i}")
        if level!=5 or not t.strip():continue
        if w<=0 or h<=0 or x<0 or y<0 or not 0<=conf<=100:raise ValueError(f"invalid word box {i}")
        words.append(dict(text=t,left=x,top=y,width=w,height=h,confidence=conf))
    return words
def tsv(mask,lang,psm):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"crop.png";im=Image.fromarray(255-np.pad(mask,((12,12),(12,12))));im.save(p)
        out=subprocess.check_output(["tesseract",str(p),"stdout","-l",lang,"--psm",str(psm),"tsv"],stderr=subprocess.DEVNULL,text=True,timeout=60)
        words=parse(out)
        return " ".join(w["text"] for w in words),words,im.width,im.height
def selftest():
    rows=['5\t1\t1\t1\t1\t1\t4\t2\t9\t8\t95.2\t"','5\t1\t1\t1\t1\t2\t16\t2\t40\t8\t93.5\tἌνθρωπος','5\t1\t1\t1\t1\t3\t59\t2\t8\t8\t91.0\t"']
    a=parse(HEADER+"\n"+"\n".join(rows))
    assert [w["text"] for w in a]==['"','Ἄνθρωπος','"']
    for broken in ("5\t1","5\t1\t1\t1\t1\t1\t4\t2\t9\t8\tNaN\tα","5\t1\t1\t1\t1\t1\t4\t2\t9\t8\t95\tα\tβ"):
        try:parse(HEADER+"\n"+broken)
        except ValueError:pass
        else:raise AssertionError("invalid input accepted")
if __name__=="__main__":
    selftest();print("TB044_TSV_LITERAL_FIXTURES_PASS")
