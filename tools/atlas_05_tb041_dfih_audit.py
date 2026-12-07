#!/usr/bin/env python3
"""TB041: auditable public-source revalidation, with fail-closed batch expansion."""
import json,sys,hashlib,time,re,datetime
from pathlib import Path
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
# Reuse tested bounded HTTP client and original parser.
# Legacy collector initializes its output directory on import; isolate that side effect.
sys.path.insert(0,str(Path(__file__).resolve().parent))
_saved=sys.argv[:]
try:
    sys.argv=["legacy","dfih","/tmp/tb041-legacy-scratch"]
    from atlas_05_tb040_acquire import get,parse_person
finally:
    sys.argv=_saved
def digest(b):return hashlib.sha256(b).hexdigest()
def key(x):return (x["person_id"],x["issuer_id"],x["start"],x["end"],x["role"])
def independent(pid,raw):
    soup=BeautifulSoup(raw.decode("utf-8"),"html.parser")
    result=[];evidence=[];unparsed=[]
    for li in soup.find_all("li"):
        t=" ".join(li.get_text(" ",strip=True).split())
        if not t.startswith("From "):continue
        anchors=[a for a in li.find_all("a",href=True) if urlparse(urljoin(f"https://dfih.fr/persons/{pid}",a["href"])).netloc=="dfih.fr" and re.fullmatch(r"/issuers/[0-9]+/?",urlparse(urljoin(f"https://dfih.fr/persons/{pid}",a["href"])).path)]
        m=re.fullmatch(r"From (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})\s*,\s*(.+?) of (.+)",t)
        if not m or len(anchors)!=1:unparsed.append(t);continue
        start,end,role,label=m.groups()
        a=anchors[0];u=urljoin(f"https://dfih.fr/persons/{pid}",a["href"])
        if " ".join(a.get_text(" ",strip=True).split())!=label:unparsed.append(t);continue
        assert datetime.date.fromisoformat(start)<=datetime.date.fromisoformat(end)
        issuer=int(urlparse(u).path.rstrip("/").split("/")[-1])
        result.append((pid,issuer,start,end,role))
        evidence.append(dict(issuer_id=issuer,visible_text=t,href=a["href"],fragment_sha256=digest(str(li).encode("utf-8"))))
    assert len(set(result))==len(result)
    return set(result),evidence,unparsed
def write(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def main(prior,out):
    old=Path(prior).read_bytes()
    assert digest(old)=="65f99017ba3ae4d11132e30e1968150cba8aebf4f4d462bbcc76451ef23a7404"
    a=json.loads(old);assert len(a["rows"])==250 and len(a["pages"])==32 and not a["failures"]
    ids=[55776]+[p["person_id"] for p in a["pages"] if p["person_id"]!=55776];assert len(set(ids))==32
    oldkeys={pid:{key(r) for r in a["rows"] if r["person_id"]==pid} for pid in ids}
    results=[];fail=[];fresh=[];stopped=False
    def retrieve(pid,phase):
        url=f"https://dfih.fr/persons/{pid}";r=get(url)
        assert urlparse(r.url).netloc=="dfih.fr" and urlparse(r.url).path==f"/persons/{pid}"
        raw=r.content
        ks,evidence,unparsed=independent(pid,raw);rows,bad=parse_person(pid,raw.decode("utf-8"))
        assert not unparsed and not bad and ks=={key(x) for x in rows} and len(rows)==len(ks) and rows
        return rows,ks,dict(person_id=pid,phase=phase,url=url,retrieved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),page_sha256=digest(raw),evidence=evidence,count=len(ks))
    for pid in ids:
        try:
            rows,ks,meta=retrieve(pid,"audit")
            meta.update(match=ks==oldkeys[pid],added=[list(k) for k in sorted(ks-oldkeys[pid])],missing=[list(k) for k in sorted(oldkeys[pid]-ks)])
            results.append(meta)
        except PermissionError as e:fail.append(dict(person_id=pid,error=str(e)));stopped=True;break
        except Exception as e:fail.append(dict(person_id=pid,error=repr(e)))
        time.sleep(1.5)
    gate=len(results)==32 and not fail and all(r["match"] for r in results)
    remaining=a["remaining"];assert len(remaining)==199
    if gate:
        for pid in remaining[:32]:
            try:
                rows,ks,meta=retrieve(pid,"expansion")
                fresh.extend(rows);results.append(meta)
            except PermissionError as e:fail.append(dict(person_id=pid,error=str(e)));stopped=True;break
            except Exception as e:fail.append(dict(person_id=pid,error=repr(e)))
            time.sleep(1.5)
    write(out,dict(schema=1,rights="https://dfih.fr/use",prior_sha256=digest(old),audit_gate=gate,pages=results,failures=fail,stopped_for_access=stopped,additional_rows=fresh,policy="Visible source fragments, not inferred dates or ownership; no publication"))
    print("TB041_DFIH_AUDIT",json.dumps(dict(gate=gate,audited=sum(r["phase"]=="audit" for r in results),new_pages=sum(r["phase"]=="expansion" for r in results),new_rows=len(fresh),failures=len(fail),stopped=stopped)))
    assert gate
if __name__=="__main__":main(*sys.argv[1:])
