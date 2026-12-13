"""Stage 4E integrated and standalone browser regression; no network or installation."""
from pathlib import Path
import os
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
    loc("comparisonCategory").wait_for(state="attached")
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(name)
    count=lambda:loc("records").locator("article").count()
    check("economic_projection",count()==463)
    loc("historicalComparison").locator("details > summary").first.click()
    parts=loc("comparisonResults").locator(":scope > div > article")
    check("three_periods",parts.count()==3)
    for i,expected in enumerate([114,179,154]):
        check("period_"+str(i),str(expected)+" παρατηρήσεις" in parts.nth(i).inner_text())
    check("ambiguous","16 διασυνοριακές/αβέβαιες" in loc("comparisonResults").inner_text())
    loc("comparisonCategory").select_option("ownership")
    check("ownership_filter",all("Ιδιοκτησία" in a.inner_text() or "0 παρατηρήσεις" in a.inner_text() for a in parts.all()))
    loc("comparisonGrade").select_option("official_archive_description")
    check("grade_filter",loc("comparisonResults").locator(":scope > div > article").count()==3)
    loc("comparisonCategory").select_option("")
    loc("comparisonGrade").select_option("")
    loc("query").fill("stage4e-eib")
    check("loan_records",count()==16)
    check("dual_currency","Ίδιο ποσό σύμβασης" in loc("records").inner_text())
    loc("reset").click()
    loc("query").fill("stage4e-nbg")
    check("governors",count()==16)
    check("tenure_precision","Έτη θητείας" in loc("records").inner_text())
    loc("reset").click()
    loc("query").fill("stage4e-fek")
    check("statutes",count()==12)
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
    print("STAGE4E_FULL_BROWSER_PASS",total)
