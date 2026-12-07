#!/usr/bin/env python3
"""Collect next bounded DFIH batch, preserving primary evidence and independent parser agreement."""
import json,sys,time,datetime,hashlib
from pathlib import Path
from urllib.parse import urlparse
from atlas_05_tb041_dfih_audit import get,parse_person,independent,key,digest
def main(audit,out):
    raw=Path(audit).read_bytes()
    assert digest(raw)=="96182a231403a17d0f904775365b852a0e140373898508937593547993358dd8"
    a=json.loads(raw);assert len(a["pages"])==60 and len(a["rows"])==287 and not a["failures"] and not a["stopped_for_access"]
    prior=json.loads(Path("docs/atlas-05/dfih_greek_dated_links.json").read_text())
    second=json.loads(Path("docs/atlas-05/dfih_greek_dated_links_002.json").read_text())
    third=json.loads(Path("docs/atlas-05/dfih_greek_dated_links_003.json").read_text())
    assert len(second["rows"])==258 and len(third["rows"])==287 and {key(x) for x in third["rows"]}=={key(x) for x in a["rows"]}
    prior["rows"].extend(third["rows"])
    prior["rows"].extend(second["rows"])
    known={x["person_id"] for x in prior["rows"]};assert len(known)==172 and len({key(x) for x in prior["rows"]})==1016
    catalog=json.loads(Path("docs/atlas-05/dfih_greek_financial_links.json").read_text())
    ids={x["target_id"] for x in catalog["rows"] if x["kind"]=="person_catalogue_role"}
    pending=sorted(ids-known);assert len(pending)==59 and pending==a["remaining"]
    pages=[];rows=[];fail=[];stopped=False
    for pid in pending:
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
    d=dict(schema=1,rights="https://dfih.fr/use",prior_batch_sha256=digest(Path(audit).read_bytes()),requested=pending,pages=pages,rows=rows,failures=fail,stopped_for_access=stopped,remaining=sorted(set(pending)-{p["person_id"] for p in pages}),policy="Displayed catalogue interval only; two parser agreement; no inferred ownership or continuous tenure")
    Path(out).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("TB044_DFIH",len(pages),len(rows),len(fail),len(d["remaining"]))
    assert rows and not fail and len(pages)==59 and not d['remaining']
if __name__=="__main__":main(*sys.argv[1:])
