"""Stage 2 full offline browser regression, run in the actual authorized checkout."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
data=json.loads((root/"stage2-evidence-index.json").read_text(encoding="utf-8"))
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True, **({"executable_path":os.environ["CHROMIUM_EXECUTABLE"]} if os.environ.get("CHROMIUM_EXECUTABLE") else {}))
    try:
        for width in (360,768,1280):
            page=browser.new_page(viewport={"width":width,"height":900},offline=True)
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_content((root/"index.html").read_text(encoding="utf-8"),wait_until="load")
            assert page.evaluate("JSON.parse(document.getElementById('data').textContent)")==data
            page.locator('[data-stage="profiles"]').click()
            assert page.locator("#profilePanel").is_visible()
            assert page.locator("#legacyControls").is_hidden()
            page.locator("#profileQuery").fill("Καλαμπόκιας")
            page.locator("#profileDirectory button").first.click()
            page.locator("#profileSource").select_option("https://gslegal.gov.gr/government/kollia-konstantinou-2/")
            assert page.locator("#profileDetail .profile-entry").count()==3
            page.locator('[data-profile-tab="office"]').click()
            assert page.locator("#profileDetail .profile-entry").count()==3
            page.locator('[data-profile-tab="relation"]').click()
            assert page.locator("#profileDetail .profile-entry").count()==0
            page.locator('[data-profile-tab="all"]').click()
            page.locator("#profileDetail .profile-entry button").first.click()
            assert page.locator("#profilePanel").is_hidden()
            assert page.locator("#legacyControls").is_visible()
            assert page.locator("#count").inner_text().startswith("1 / ")
            page.locator("#stageHomeButton").click()
            page.locator('[data-period="1967:1974"]').click()
            assert page.locator("#stagePeriod").input_value()=="1967:1974"
            page.locator("#stageHomeButton").click()
            page.locator('[data-stage="network"]').click()
            assert page.locator("#networkPanel").is_visible()
            page.close()
        assert not errors,errors
    finally:
        browser.close()
print("DICT_STAGE2_BROWSER_PASS",len(data["rows"]),"360,768,1280")
