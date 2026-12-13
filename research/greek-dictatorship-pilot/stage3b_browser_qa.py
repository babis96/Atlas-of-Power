"""Run with Python Playwright and an installed Chromium on an authorized checkout."""
from pathlib import Path
import os, re, json
from playwright.sync_api import sync_playwright
html=Path(__file__).with_name("index.html").read_text(encoding="utf-8")
rows=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])["rows"]
errors=[]
checks=[]
with sync_playwright() as p:
    path=os.getenv("CHROMIUM_PATH")
    browser=p.chromium.launch(**({"executable_path":path} if path else {}))
    for width in (360,768,1280):
        page=browser.new_page(viewport={"width":width,"height":900})
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_content(html)
        def ck(name,value):
            assert value,(width,name)
            checks.append((width,name))
        ck("data",page.evaluate("JSON.parse(document.getElementById('data').textContent).rows.length")==len(rows))
        page.locator(".stage3-open").first.click()
        host=page.locator("#stage3Host")
        ck("live",page.locator("#stage3Live").is_visible())
        ck("graph",host.locator("#plot svg").count()==1)
        host.locator("#analysisOpen").check()
        ck("centrality",host.locator("#analysisResults table").count()==2)
        ck("periods",host.locator("#analysisResults table").last.locator("tr").count()==6)
        host.locator("#metric").select_option("betweenness")
        ck("sort",host.locator("#analysisResults table").first.locator("tr").count()>1)
        host.locator("#analysisResults details").first.locator("summary").click()
        ck("community",host.locator("#analysisResults details").first.get_attribute("open") is not None)
        host.locator("#from").fill("1980")
        host.locator("#to").fill("1970")
        host.locator("#run").click()
        ck("invalid_clear",host.locator("#analysisResults").inner_text()=="")
        host.locator("#from").fill("1940")
        host.locator("#to").fill("1985")
        host.locator("#run").click()
        ck("restored",host.locator("#analysisResults table").count()==2)
        page.locator("#stage3Back").click()
        ck("back",page.locator("#stageHome").is_visible())
        page.locator(".stage3-open").first.click()
        ck("reopen",host.locator("#analysisResults table").count()==2)
        page.close()
    browser.close()
assert not errors,errors
print(json.dumps({"pass":len(checks),"checks":checks,"page_errors":errors},ensure_ascii=False))
