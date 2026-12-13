"""Stage 1 full offline browser regression. Run from repository checkout with existing Playwright/Chromium."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
data=json.loads((root/"tb024-evidence-index.json").read_text(encoding="utf-8"))
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True, **({"executable_path":os.environ["CHROMIUM_EXECUTABLE"]} if os.environ.get("CHROMIUM_EXECUTABLE") else {}))
    try:
        for width in (360, 768, 1280):
            page=browser.new_page(viewport={"width":width,"height":900},offline=True)
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_content((root/"index.html").read_text(encoding="utf-8"),wait_until="load")
            assert page.evaluate("JSON.parse(document.getElementById('data').textContent)")==data
            assert page.locator("#metrics strong").first.inner_text()==str(len(data["rows"]))
            assert page.locator("#stageHome").is_visible()
            assert page.locator("#stageWorkspace").is_hidden()
            assert page.locator("#stageTiles button").count()==8
            assert page.locator("#stagePeriods button").count()==5
            for key, target in [("profiles","#reviewPanel"),("network","#networkPanel"),("institutions","#tb24LawPanel"),("economy","#tb24LawPanel"),("timeline","#results"),("sources","#results"),("international","#results"),("analysis","#reviewPanel")]:
                page.locator('[data-stage="'+key+'"]').click()
                assert page.locator("#stageWorkspace").is_visible()
                assert page.locator(target).is_visible()
                page.locator("#stageHomeButton").click()
                assert page.locator("#stageHome").is_visible()
            page.locator('[data-period="1967:1974"]').click()
            assert page.locator("#stagePeriod").input_value()=="1967:1974"
            assert page.locator('[data-view="timeline"]').get_attribute("aria-pressed")=="true"
            assert page.locator("#results article").count()>0
            assert page.evaluate("Array.from(document.querySelectorAll('#results article .meta')).every(e=>/^(196[7-9]|197[0-4])/.test(e.textContent))")
            page.locator("#stageHomeButton").click()
            page.locator("#stageQuery").fill("dict024-005")
            page.locator("#stageQuery").press("Enter")
            assert page.locator("#count").inner_text().startswith("1 / ")
            assert "dict024-005" in page.locator("#results").inner_text()
            page.locator("#stageHomeButton").click()
            page.locator("#stageEsas").click()
            assert page.locator("#watchSelect option").count()==11
            page.locator("#watchSelect").select_option("Αναστάσιος Σούλης")
            assert "Σούλης" in page.locator("#reviewResults").inner_text()
            page.close()
        assert not errors,errors
    finally:
        browser.close()
print("DICT_STAGE1_BROWSER_PASS",len(data["rows"]),"360,768,1280")
