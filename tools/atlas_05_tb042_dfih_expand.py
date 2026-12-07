#!/usr/bin/env python3
"""Collect next bounded DFIH batch, preserving primary evidence and independent parser agreement."""
import json,sys,time,datetime,hashlib
from pathlib import Path
from urllib.parse import urlparse
from atlas_05_tb041_dfih_audit import get,parse_person,independent,key,digest
def main(audit,out):
    raw=Path(audit).read_bytes()
    assert digest(raw)=="50fd89f5f137a40153d6be3a271941e174997c319b5320fc8c27c82912bb4249"
    a=json.loads(raw);assert a["audit_gate"] and len(a["pages"])==64 and not a["failures"]
    prior=json.loads(Path("docs/atlas-05/dfih_greek_dated_links.json").read_text())
    known={x["person_id"] for x in prior["rows"]};assert len(known)==64 and known=={p["person_id"] for p in a["pages"]}
    catalog=json.loads(Path("docs/atlas-05/dfih_greek_financial_links.json").read_text())
    ids={x["target_id"] for x in catalog["rows"] if x["kind"]=="person_catalogue_role"}
    pending=sorted(ids-known);assert len(pending)==167
    pages=[];rows=[];fail=[];stopped=False
    for pid in pending[:48]:
        try:
            url=f"https://dfih.fr/persons/{pid}";r=get(url);assert urlparse(r.url).netloc=="dfih.fr" and urlparse(r.url).path==f"/persons/{pid}"
            raw=r.content
            ks,ev,bad=independent(pid,raw);rr,bad2=parse_person(pid,raw.decode("utf-8"))
            assert not bad and not bad2 and ks=={key(x) for x in rr} and len(rr)==len(ks) and rr
            pages.append(dict(person_id=pid,url=url,retrieved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),page_sha256=digest(raw),evidence=ev,count=len(rr)))
            rows.extend(rr)
        except PermissionError as e:fail.append(dict(person_id=pid,error=str(e)));stopped=True;break
        except Exception as e:fail.append(dict(person_id=pid,error=repr(e)))
        time.sleep(1.5)
    assert len({key(x) for x in rows})==len(rows) and not ({key(x) for x in rows}&{key(x) for x in prior["rows"]})
    d=dict(schema=1,rights="https://dfih.fr/use",prior_audit_sha256=digest(Path(audit).read_bytes()),requested=pending[:48],pages=pages,rows=rows,failures=fail,stopped_for_access=stopped,remaining=sorted(set(pending)-{p["person_id"] for p in pages}),policy="Displayed catalogue interval only; two parser agreement; no inferred ownership or continuous tenure")
    Path(out).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("TB042_DFIH",len(pages),len(rows),len(fail),len(d["remaining"]))
    assert rows and not fail
if __name__=="__main__":main(*sys.argv[1:])
