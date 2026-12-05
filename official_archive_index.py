"""Capture official historical-office roster and archive link metadata only."""
import argparse
import datetime
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

GOV="https://www.nis.gr/el/agency/administration/former-admins"
ARCHIVE="https://www.nis.gr/el/historical-archive/6794"
DATE=re.compile(r"(\d{2}\.\d{2}\.\d{4})\s*[-–—]\s*(\d{2}\.\d{2}\.\d{4})")
def iso(value):
    return datetime.datetime.strptime(value,"%d.%m.%Y").date().isoformat()
def parse_roster(body):
    rows=[]
    previous=""
    for line in body.splitlines():
        line=" ".join(line.split())
        if not line:
            continue
        match=DATE.search(line)
        if match:
            start,end=map(iso,match.groups())
            label=line[:match.start()].strip(" :-–—") or previous
            if start<= "1974-12-31" and end >= "1953-01-01":
                if not label or len(label)>150 or not re.search(r"[Α-ω]",label) or start>end:
                    raise ValueError("ambiguous official roster row")
                rows.append({"display_name":label,"start":start,"end":end})
        previous=line
    return rows

def visible(page,url,marker):
    response=page.goto(url,wait_until="domcontentloaded",timeout=30000)
    if not response or response.status!=200 or urlparse(page.url).hostname!="www.nis.gr":
        raise RuntimeError("official page unavailable")
    page.get_by_text(marker,exact=False).first.wait_for(timeout=20000)
    return page.locator("body").inner_text()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(locale="el-GR")
        rows=parse_roster(visible(page,GOV,"Νάτσινα"))
        if not rows:
            raise ValueError("empty official roster")
        roster_review = {"expected_previous_count":8,"observed_count":len(rows),"status":"needs_review","unique_starts":len({r["start"] for r in rows})}
        visible(page,ARCHIVE,"123 έγγραφα")
        hrefs=page.locator("a[href]").evaluate_all("els => els.map(a=>a.href)")
        links=sorted(set(x for x in hrefs if urlparse(x).scheme=="https" and urlparse(x).hostname=="www.nis.gr" and urlparse(x).path.lower().endswith(".pdf")))
        if not links:
            raise ValueError("no official PDF links found")
        browser.close()
    result={"schema":1,"retrieved":datetime.datetime.now(datetime.timezone.utc).isoformat(),
      "governors":{"source":GOV,"scope":"official public office terms overlapping 1953–1974","rows":rows,"review":roster_review},
      "archive":{"source":ARCHIVE,"announced_documents":123,"pdf_link_count":len(links),"pdf_links":links,
                 "scope":"link inventory only, includes possible introductory material or grouped PDFs; no document contents extracted"}}
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"governors":rows,"pdf_link_count":len(links)},ensure_ascii=False))
if __name__=="__main__":
    main()
