#!/usr/bin/env python3
"""Retrieve a small, source-specific, rights-reviewed polytonic corpus. No fulltext persisted."""
import hashlib,json,subprocess,urllib.request,urllib.error
from pathlib import Path
from PIL import Image
out=Path("staged/tb031-polytonic");out.mkdir(parents=True,exist_ok=True)
sources=[
 {"id":"efimeris-1791-01-03","title":"Εφημερίς, τεύχος 2, 3 Ιανουαρίου 1791","url":"https://upload.wikimedia.org/wikipedia/commons/c/c7/%CE%95%CF%86%CE%B7%CE%BC%CE%B5%CF%81%CE%AF%CF%82_%CF%84%CE%B5%CF%8D%CF%87%CE%BF%CF%82_2.pdf","catalogue":"https://commons.wikimedia.org/wiki/File:Εφημερίς_τεύχος_2.pdf","rights":"https://creativecommons.org/publicdomain/mark/1.0/","original_provider":"Österreichische Nationalbibliothek (ANNO) via Wikimedia Commons","reference":"https://el.wikisource.org/w/index.php?title=Σελίδα:Εφημερίς_τεύχος_2.pdf/1&oldid=114555","reference_state":"community transcription, explicitly not proofread","kind":"pdf"},
 {"id":"anexartitos-1827-07-29","title":"Ανεξάρτητος Εφημερίς της Ελλάδος, 29 Ιουλίου 1827","url":"https://upload.wikimedia.org/wikipedia/commons/5/5c/A%CE%BD%CE%B5%CE%BE%CE%AC%CF%81%CF%84%CE%B7%CF%84%CE%BF%CF%82_%CE%95%CF%86%CE%B7%CE%BC%CE%B5%CF%81%CE%AF%CF%82_%CF%84%CE%B7%CF%82_%CE%95%CE%BB%CE%BB%CE%AC%CE%B4%CE%BF%CF%82.png","catalogue":"https://commons.wikimedia.org/wiki/File:Aνεξάρτητος_Εφημερίς_της_Ελλάδος.png","rights":"https://creativecommons.org/publicdomain/zero/1.0/","original_provider":"Βιβλιοθήκη της Βουλής via Wikimedia Commons","reference_state":"model transcription required","kind":"png"}]
report=[]
for s in sources:
    a=dict(s)
    try:
        req=urllib.request.Request(s["url"],headers={"User-Agent":"AtlasHistoricalResearch/1.0 (small public-domain OCR QA sample; https://github.com/babis96/Atlas-of-Power)"})
        with urllib.request.urlopen(req,timeout=25) as f:
            a["status"]=f.status;a["content_type"]=f.headers.get("Content-Type","")
            assert f.geturl().startswith("https://upload.wikimedia.org/")
            data=f.read(8*1024*1024+1)
        assert len(data)<=8*1024*1024
        assert data.startswith(b"%PDF-") if s["kind"]=="pdf" else data.startswith(b"\x89PNG\r\n\x1a\n")
        p=out/(s["id"]+"."+s["kind"]);p.write_bytes(data)
        a.update(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),file=p.name)
        if s["kind"]=="pdf":
            subprocess.run(["pdftoppm","-f","1","-l","1","-r","240","-png",str(p),str(out/s["id"])],check=True,timeout=30)
        else:
            with Image.open(p) as im: a["dimensions"]=list(im.size)
    except (urllib.error.URLError,AssertionError,subprocess.SubprocessError,OSError) as exc:
        a["error"]=str(exc)
        report.append(a)
        if isinstance(exc,urllib.error.HTTPError) and exc.code in (401,403,429):break
        continue
    report.append(a)
(out/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("TB031_POLYTONIC",json.dumps([{"id":a["id"],"sha256":a.get("sha256"),"error":a.get("error")} for a in report]))
