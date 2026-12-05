"""Probe public official pages in an ordinary Chromium session; no bypass or bulk download."""
import json
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,TimeoutError

URLS={
    "former_governors":"https://www.nis.gr/el/agency/administration/former-admins",
    "archive":"https://www.nis.gr/el/historical-archive",
    "release":"https://www.nis.gr/el/historical-archive/6794",
}

def main():
    report={}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for key,url in URLS.items():
            page=browser.new_page(locale="el-GR")
            try:
                response=page.goto(url,wait_until="domcontentloaded",timeout=30000)
                try:
                    page.locator("body").wait_for(timeout=10000)
                    page.wait_for_function(
                        "() => document.body.innerText.trim().length > 250",timeout=10000)
                except TimeoutError:
                    pass
                body=page.locator("body").inner_text(timeout=5000)
                pdfs=page.locator("a[href]").evaluate_all(
                    "els => els.map(a=>a.href).filter(x=>/\\.pdf(?:[?#]|$)/i.test(x))")
                links=sorted(set(x for x in pdfs if urlparse(x).hostname=="www.nis.gr"))
                report[key]={"http_status":response.status if response else None,
                    "final_host":urlparse(page.url).hostname,
                    "body_length":len(body),
                    "javascript_placeholder":"doesn't work properly without JavaScript" in body,
                    "natsinas_visible":"Νάτσινα" in body,
                    "archive_release_visible":"123 έγγραφα" in body,
                    "pdf_link_count":len(links)}
            except Exception as e:
                report[key]={"status":"unavailable","error_type":type(e).__name__}
            finally:
                page.close()
        browser.close()
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
