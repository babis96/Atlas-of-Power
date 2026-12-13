"""Stage 4D full offline browser regression. Requires preinstalled Playwright/Chromium."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent

def verify(page,integrated):
    page.set_content((base/("index.html" if integrated else "stage4-economic.html")).read_text(encoding="utf-8"))
    if integrated:
        page.locator(".stage4-open").first.click()
        root=page.locator("#stage4Host")
    else:
        root=page
    loc=lambda name:root.locator("#"+name)
    loc("snapshot").wait_for()
    count=lambda:loc("records").locator("article").count()
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(name)
    check("all_projection",count()==463)
    loc("query").fill("NIBID-1974-annex8")
    check("portfolio_sectors",count()==11)
    check("sector_details","Εταιρείες: 9" in loc("records").inner_text())
    loc("reset").click()
    loc("snapshot").select_option("1969-12-31")
    loc("category").select_option("board")
    check("roster_1969",count()==40)
    loc("reset").click()
    loc("snapshot").select_option("1971-07-30")
    loc("category").select_option("board")
    check("roster_1971",count()==41)
    loc("reset").click()
    loc("query").fill("YAN-CONS")
    check("named_contract_events",count()==2)
    check("named_contractor","GERSAR" in loc("records").inner_text())
    loc("reset").click()
    loc("query").fill("EV-1")
    check("unknown_contractor","unknown" in loc("records").inner_text())
    loc("reset").click()
    loc("status").select_option("conditional_capital_subscription")
    check("conditional_scenario",count()==4)
    loc("reset").click()
    loc("status").select_option("audited_balance_reported")
    check("balance_observations",count()==45)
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
    print("STAGE4D_FULL_BROWSER_PASS",total)
