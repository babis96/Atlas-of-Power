"""Stage 4C full browser regression. Requires existing Playwright and Chromium.
No downloads, paid services or remote workflow runs.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent

def verify(page, integrated):
    page.set_content((base/("index.html" if integrated else "stage4-economic.html")).read_text(encoding="utf-8"))
    if integrated:
        page.locator(".stage4-open").first.click()
        root=page.locator("#stage4Host")
    else:
        root=page
    loc=lambda name: root.locator("#"+name)
    loc("snapshot").wait_for()
    count=lambda:loc("records").locator("article").count()
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(name)
    check("all_projection",count()==463)
    loc("snapshot").select_option("1964-12-31")
    loc("category").select_option("ownership")
    check("ownership_1964",count()==11)
    check("share_percentage","55%" in loc("records").inner_text())
    loc("reset").click()
    loc("snapshot").select_option("1974-12-31")
    loc("category").select_option("ownership")
    loc("status").select_option("observed_shareholding")
    check("ownership_1974",count()==14)
    loc("reset").click()
    loc("snapshot").select_option("1967-07-14")
    loc("category").select_option("board")
    check("roster_1967",count()==41)
    loc("reset").click()
    loc("snapshot").select_option("1975-04-28")
    loc("category").select_option("board")
    check("roster_1975",count()==47)
    loc("reset").click()
    loc("status").select_option("observed_tenure")
    check("tenures",count()==26)
    loc("query").fill("ζολωτας")
    check("greek_normalization",count()==3)
    loc("reset").click()
    loc("status").select_option("disbursed_as_of")
    loc("query").fill("530 GR")
    check("loan_disbursement",count()==1)
    check("loan_source",loc("records").locator("a[href^='https://']").count()==1)
    loc("reset").click()
    loc("from").fill("1985")
    loc("to").fill("1940")
    check("invalid_range",count()==0 and "Μη έγκυρα" in loc("message").inner_text())
    loc("reset").click()
    check("reset",count()==463)
    check("no_overflow",page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"))
    return checks

if __name__=="__main__":
    total=0
    with sync_playwright() as pw:
        path=os.environ.get("CHROMIUM_PATH")
        browser=pw.chromium.launch(**({"executable_path":path} if path else {}))
        for width in (360,768,1280):
            for integrated in (False,True):
                page=browser.new_page(viewport={"width":width,"height":900})
                errors=[]
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.route("**/*",lambda route:route.abort())
                checks=verify(page,integrated)
                assert not errors,errors
                total+=len(checks)+1
                print(width,integrated,checks)
                page.close()
        browser.close()
    print("STAGE4C_FULL_BROWSER_PASS",total)
