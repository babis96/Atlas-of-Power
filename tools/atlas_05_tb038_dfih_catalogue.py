#!/usr/bin/env python3
"""Public catalogue links and documented role labels; no inferred ownership or tenure."""
import hashlib,json,re,sys,time,urllib.request,urllib.error
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from bs4 import BeautifulSoup
IDS=(2256,2391,2397,2616,3034,10107,468)
def parse(html,issuer,kind):
    soup=BeautifulSoup(html,"html.parser")
    result=[]
    seen=set()
    pattern=re.compile(r"^/(persons|securities)/(\d+)/?$")
    for a in soup.select("a[href]"):
        href=urlsplit(urljoin(f"https://dfih.fr/issuers/{issuer}/{kind}",a["href"]))
        if href.hostname!="dfih.fr":continue
        match=pattern.fullmatch(href.path)
        if not match or match[1]!=kind:continue
        ident=int(match[2]);name=a.get_text(" ",strip=True)
        if not name:continue
        row=a.find_parent("tr")
        if kind=="persons":
            cell=a.find_parent(["td","th"])
            label=cell.get_text(" ",strip=True) if cell is not None else name
            role=label[len(name):].strip(" ,;:-") if label.startswith(name) else ""
            if not role:
                # A separate cell may carry role text, but only if explicitly labelled.
                rolecell=row.select_one("[data-role], .role, .roles") if row is not None else None
                role=rolecell.get_text(" ",strip=True) if rolecell else ""
            key=(ident,name,role)
            record=dict(issuer=issuer,person_id=ident,name=name,role_label=role or None,scope="Yearbook catalogue mention; exact dates not established; not ownership")
        else:
            key=(ident,name)
            record=dict(issuer=issuer,security_id=ident,display_label=name,scope="Catalogue-listed instrument; no holder or price inferred")
        if key in seen:continue
        seen.add(key);result.append(dict(record,url=f"https://dfih.fr/{kind}/{ident}"))
    return result
def main(out):
    rows=[];fail=[];acquisition=[];stopped=False
    for issuer in IDS:
        for kind in ("persons","securities"):
            url=f"https://dfih.fr/issuers/{issuer}/{kind}"
            try:
                req=urllib.request.Request(url,headers={"User-Agent":"AtlasOfPower research/0.5 (bounded public catalogue)"})
                with urllib.request.urlopen(req,timeout=20) as f:
                    if f.status!=200 or f.headers.get_content_type()!="text/html" or f.geturl()!=url:raise ValueError("unexpected response")
                    b=f.read(4*1024*1024+1)
                if len(b)>4*1024*1024:raise ValueError("size limit")
                result=parse(b,issuer,kind)
                acquisition.append(dict(issuer=issuer,kind=kind,url=url,sha256=hashlib.sha256(b).hexdigest(),count=len(result),link_examples=[a["href"] for a in BeautifulSoup(b,"html.parser").select("a[href]") if kind in a["href"]][:5]))
                rows.extend(dict(r,source=url) for r in result)
            except urllib.error.HTTPError as e:
                fail.append(dict(issuer=issuer,kind=kind,status=e.code,error=str(e)))
                if e.code in (401,403,429):stopped=True;break
            except Exception as e:fail.append(dict(issuer=issuer,kind=kind,error=str(e)))
            time.sleep(2)
        if stopped:break
    result=dict(state="staged_not_indexed",rights="https://dfih.fr/use",rows=rows,acquisition=acquisition,failures=fail,stopped_for_access=stopped)
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("TB038_DFIH_CATALOGUE",json.dumps(dict(acquisition=acquisition,failures=fail,persons=sum("person_id" in x for x in rows),roles=sum(bool(x.get("role_label")) for x in rows),securities=sum("security_id" in x for x in rows))))
    if stopped or fail or not rows:raise SystemExit("Incomplete acquisition")
if __name__=="__main__":main(sys.argv[1])
