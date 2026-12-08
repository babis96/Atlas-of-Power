#!/usr/bin/env python3
"""Bounded public-domain intake. No OCR before frozen manual references."""
import hashlib,json,urllib.parse,urllib.request,urllib.error,sys,time,subprocess
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
reg=json.loads(Path("docs/atlas-05/ocr_reference_exclusion_registry_006.json").read_text())
seen=set(reg["hashes"])
class Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        old=urllib.parse.urlsplit(req.full_url);new=urllib.parse.urlsplit(newurl)
        if new.scheme!="https" or new.hostname!=old.hostname:raise ValueError("unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
op=urllib.request.build_opener(Safe())
def get(url,cap):
    u=urllib.parse.urlsplit(url);assert u.scheme=="https" and u.hostname in ("commons.wikimedia.org","upload.wikimedia.org")
    with op.open(urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower public research/0.5"}),timeout=40) as f:
        b=f.read(cap+1);assert len(b)<=cap;return b
def h(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),sha1=hashlib.sha1(b).hexdigest())
targets=[
("Νέα Επτάλοφος","EPTALOFOS NEA-1867 JAN MAY.pdf","0127c22af10cffb1f7aac340106461e33ef87d12",79922638,"volume"),
("Βρεττανικός Αστήρ","Brettanikos Astir greek magazine 19 July 1860 p37.jpg","1c7070c7f0a9d6c499308fa24bffb7f629c517a4",682450,"body_only"),
("Νέος Αριστοφάνης","18940819 neos aristofanis o elegxos.jpg",None,None,"fragment_pending_visual_review")]
report=[]
for i,(family,name,known_sha,known_size,kind) in enumerate(targets):
    d=dict(family=family,file=name,kind=kind,state="pending")
    try:
        assert name not in reg["labels"] and family.casefold() not in {x.casefold() for x in reg["labels"]}
        url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(dict(action="query",titles="File:"+name,prop="imageinfo",iiprop="url|size|sha1|extmetadata|mime",format="json",formatversion=2))
        meta=get(url,2000000);p=json.loads(meta)["query"]["pages"][0]["imageinfo"][0];ext=p["extmetadata"]
        lic=ext.get("LicenseShortName",{}).get("value","");usage=ext.get("UsageTerms",{}).get("value","")
        d.update(metadata=h(meta),catalogue=p["descriptionurl"],url=p["url"],license=lic,usage=usage,artist=ext.get("Artist",{}).get("value","")[:500],credit=ext.get("Credit",{}).get("value","")[:500])
        assert lic in ("Public domain","PDM","CC0","CC0 1.0") or usage=="Public domain"
        assert p["mime"] in ("application/pdf","image/jpeg") and 0<p["size"]<=85000000
        assert p["url"] not in reg["urls"]
        if known_size is not None:assert p["size"]==known_size
        b=get(p["url"],85000000);fp=h(b);assert fp["bytes"]==p["size"]
        v=int(fp["sha1"],16);base36=""
        while v:v,k=divmod(v,36);base36="0123456789abcdefghijklmnopqrstuvwxyz"[k]+base36
        assert p["sha1"] in (fp["sha1"],base36,base36.zfill(31))
        if known_sha:assert fp["sha1"]==known_sha
        assert not {fp["sha1"],fp["sha256"]}&seen
        seen.update((fp["sha1"],fp["sha256"]))
        if kind=="volume":
            assert b.startswith(b"%PDF-")
            # retain only limited rendered pages with fingerprints; original source not republished.
            import tempfile
            with tempfile.TemporaryDirectory() as td:
                f=Path(td)/"volume.pdf";f.write_bytes(b)
                info=subprocess.check_output(["pdfinfo",str(f)],text=True)
                assert any(x.split()==["Pages:","202"] for x in info.splitlines())
                subprocess.run(["pdftoppm","-f","1","-l","24","-scale-to","1700","-png",str(f),str(out/"eptalofos")],check=True,timeout=90)
            imgs=[dict(path=x.name,**h(x.read_bytes())) for x in sorted(out.glob("eptalofos-*.png"))]
            assert len(imgs)==24
        else:
            assert b.startswith(b"\xff\xd8")
            f=out/f"sample-{i}.jpg";f.write_bytes(b);imgs=[dict(path=f.name,**fp)]
        d.update(state="retrieved_pending_visual_and_alias_review",source_fingerprint=fp,images=imgs)
    except urllib.error.HTTPError as e:
        d.update(state="http_failure_no_retry",http=e.code);report.append(d)
        if e.code in (401,403,429):break
        continue
    except Exception as e:
        d.update(state="failure_no_retry",error_type=type(e).__name__)
        if kind=="volume":
            for f in out.glob("eptalofos-*.png"):f.unlink()
        else:(out/f"sample-{i}.jpg").unlink(missing_ok=True)
    report.append(d);time.sleep(2)
(out/"images.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("TB058_HISTORICAL_INTAKE",[(x["family"],x["state"],len(x.get("images",[]))) for x in report])
