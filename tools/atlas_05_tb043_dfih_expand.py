#!/usr/bin/env python3
"""Collect next bounded DFIH batch, preserving primary evidence and independent parser agreement."""
import json,sys,time,datetime,hashlib
from pathlib import Path
from urllib.parse import urlparse
from atlas_05_tb041_dfih_audit import get,parse_person,independent,key,digest
def main(audit,out):
    raw=Path(audit).read_bytes()
    assert digest(raw)=="96a0c08bfe77b04e66bb3853f5549ca4d3a44a80ef20b4c075b26b39aa3662a1"
    a=json.loads(raw);assert len(a["pages"])==48 and len(a["rows"])==258 and not a["failures"] and not a["stopped_for_access"]
    prior=json.loads(Path("docs/atlas-05/dfih_greek_dated_links.json").read_text())
    second=json.loads(Path("docs/atlas-05/dfih_greek_dated_links_002.json").read_text())
    assert len(second["rows"])==258 and {key(x) for x in second["rows"]}=={key(x) for x in a["rows"]}
    prior["rows"].extend(second["rows"])
    known={x["person_id"] for x in prior["rows"]};assert len(known)==112 and len({key(x) for x in prior["rows"]})==729
    catalog=json.loads(Path("docs/atlas-05/dfih_greek_financial_links.json").read_text())
    ids={x["target_id"] for x in catalog["rows"] if x["kind"]=="person_catalogue_role"}
    pending=sorted(ids-known);assert len(pending)==119 and pending==a["remaining"]
    pages=[];rows=[];fail=[];stopped=False
    for pid in pending[:60]:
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
    d=dict(schema=1,rights="https://dfih.fr/use",prior_batch_sha256=digest(Path(audit).read_bytes()),requested=pending[:60],pages=pages,rows=rows,failures=fail,stopped_for_access=stopped,remaining=sorted(set(pending)-{p["person_id"] for p in pages}),policy="Displayed catalogue interval only; two parser agreement; no inferred ownership or continuous tenure")
    Path(out).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("TB043_DFIH",len(pages),len(rows),len(fail),len(d["remaining"]))
    assert rows and not fail
if __name__=="__main__":main(*sys.argv[1:])
