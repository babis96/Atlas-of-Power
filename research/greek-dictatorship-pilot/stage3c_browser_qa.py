"""Stage 3C browser QA. Run locally: python stage3c_browser_qa.py
Requires preinstalled Playwright/Chromium. Does not install packages or use network.
"""
from pathlib import Path
import json
import os
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parent
def node(label):
    return json.dumps(["institution",label,""],ensure_ascii=False,separators=(",",":"))

def verify(page, integrated):
    page.set_content((base / ("index.html" if integrated else "stage3-network.html")).read_text(encoding="utf-8"))
    if integrated:
        page.locator(".stage3-open").first.click()
        root=page.locator("#stage3Host")
    else:
        root=page
    loc=lambda name: root.locator("#"+name)
    loc("start").wait_for()
    checks=[]
    def check(name, condition):
        assert condition, name
        checks.append(name)
    count=loc("start").locator("option").count()
    check("all_graph_nodes",count==781)
    loc("startLookup").fill("eca")
    check("lookup_matches",loc("startMatches").locator("option").count()>1)
    loc("startMatches").select_option(node("ECA"))
    check("lookup_selection",loc("start").input_value()==node("ECA"))
    check("lookup_preserves_options",loc("start").locator("option").count()==count)
    loc("end").select_option(node("Ελλάδα"))
    loc("from").fill("1950")
    loc("from").dispatch_event("change")
    loc("to").fill("1950")
    loc("to").dispatch_event("change")
    loc("directed").check()
    loc("routeLabOpen").check()
    loc("routeMode").select_option("common")
    check("common_year_routes",loc("routeAlternatives").locator("details").count()>0)
    check("common_year_label","1950" in loc("routeAlternatives").inner_text())
    check("route_sources",loc("routeAlternatives").locator("a[href^='https://']").count()>0)
    loc("swap").click()
    check("swap_with_lookup_active",loc("start").input_value()==node("Ελλάδα"))
    loc("from").fill("1980")
    loc("from").dispatch_event("change")
    check("invalid_range","Μη έγκυρο" in loc("status").inner_text())
    check("stale_routes_cleared",loc("routeAlternatives").inner_text()=="")
    loc("from").fill("1950")
    loc("from").dispatch_event("change")
    loc("to").fill("1950")
    loc("to").dispatch_event("change")
    loc("routeLabOpen").uncheck()
    check("route_toggle_clears",loc("routeAlternatives").inner_text()=="")
    check("no_document_overflow",page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"))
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
                page.route("**/*",lambda route: route.abort())
                checks=verify(page,integrated)
                assert not errors, errors
                total+=len(checks)+1
                print(width,"integrated" if integrated else "standalone",checks,"no_page_errors")
                page.close()
        browser.close()
    print("STAGE3C_BROWSER_PASS",total)
