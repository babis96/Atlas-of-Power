"""Run on authorized checkout with installed Python Playwright and Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, os
base=Path(__file__).parent
checks=[]; errors=[]
with sync_playwright() as p:
    path=os.getenv("CHROMIUM_PATH")
    b=p.chromium.launch(**({"executable_path":path} if path else {}))
    for w in (360,768,1280):
        page=b.new_page(viewport={"width":w,"height":900})
        page.on("pageerror",lambda e: errors.append(str(e)))
        def ck(name,v):
            assert v,(w,name)
            checks.append([w,name])
        page.set_content((base/"stage4-economic.html").read_text(encoding="utf-8"))
        def count(): return page.locator("#records article").count()
        ck("all_rows",count()==31)
        ck("all_sources",page.locator("#records article a").count()==31)
        ck("no_horizontal_overflow",page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.locator("#category").select_option("board"); ck("board",count()==3)
        page.locator("#reset").click(); page.locator("#status").select_option("approval"); ck("approval",count()==4)
        ck("amount_units",page.locator("#records").inner_text().count("USD")==4)
        page.locator("#reset").click(); page.locator("#grade").select_option("official_catalogue"); ck("grade",count()==10)
        page.locator("#reset").click(); page.locator("#from").fill("1975"); ck("post1975",count()==18)
        page.locator("#reset").click(); page.locator("#from").fill("1950"); page.locator("#to").fill("1950"); ck("interval_overlap",count()==2)
        page.locator("#reset").click(); page.locator("#query").fill("ΧΑΡΤΟΠΟΙΙΑ"); ck("greek_normalization",count()==1)
        page.locator("#query").fill("ZZZNONEXISTENT"); ck("empty",count()==0)
        page.locator("#reset").click(); page.locator("#counts button").filter(has_text="Ιδιοκτησία").click(); ck("category_button",count()==4)
        page.locator("#reset").click(); page.locator("#from").fill("1986"); ck("invalid_range",count()==0 and "Μη έγκυρα" in page.locator("#message").inner_text())
        page.locator("#reset").click(); ck("reset",count()==31)
        page.set_content((base/"index.html").read_text(encoding="utf-8"))
        page.locator(".stage4-open").first.click()
        host=page.locator("#stage4Host")
        ck("integrated_rows",host.locator("#records article").count()>=31)
        page.locator("#stage4Back").click()
        ck("back",page.locator("#stageHome").is_visible())
        page.locator(".stage3-open").first.click()
        graph=page.locator("#stage3Host")
        graph.locator("#analysisOpen").check()
        ck("graph",graph.locator("#plot svg").count()==1)
        ck("analytics",graph.locator("#analysisResults table").count()==2)
        page.close()
    b.close()
assert not errors,errors
print(json.dumps({"passed":len(checks),"checks":checks,"page_errors":errors},ensure_ascii=False))
