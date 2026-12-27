import unittest,threading,functools
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler=functools.partial(SimpleHTTPRequestHandler,directory=str(Path("docs").resolve()))
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),handler)
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.p=sync_playwright().start()
        cls.browser=cls.p.chromium.launch(headless=True)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.p.stop();cls.server.shutdown();cls.server.server_close()
    def setUp(self):
        self.page=self.browser.new_page(viewport={"width":360,"height":800})
        self.errors=[]
        self.page.on("pageerror",lambda e:self.errors.append(str(e)))
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/index.html")
        self.page.wait_for_function("document.querySelectorAll('#institution-rows tr').length > 0")
    def tearDown(self):
        self.assertEqual(self.errors,[])
        self.page.close()
    def test_mobile_width(self):
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    def test_snapshot(self):
        self.page.locator("#snapshot").select_option("0")
        self.assertIn("ελληνικά QID",self.page.locator("#target-label").inner_text())
        self.assertNotIn("100.000",self.page.locator("#target-label").inner_text())
        self.assertEqual(self.page.locator("#target").count(),0)
    def test_relationship_filter(self):
        self.page.locator("#category").select_option("economic")
        self.assertIn("17 ακμές",self.page.locator("#results").inner_text())
    def test_institution_filter(self):
        self.page.locator("#institution-search").fill("πρωθυπουργος")
        self.assertEqual(self.page.locator("#institution-rows tr").count(),1)
    def test_history(self):
        self.page.locator("#history-source").select_option("congress_terms")
        self.assertIn("42.749",self.page.locator("#history-summary").inner_text())
    def test_quality(self):
        self.assertEqual(self.page.locator("#quality-rows tr").count(),3)
        self.assertIn("OK",self.page.locator("#quality-cards").inner_text())
    def test_desktop(self):
        self.page.set_viewport_size({"width":1280,"height":900})
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    def test_chart_filter_toggle(self):
        tiles=self.page.locator("#relation-overview button")
        self.assertEqual(tiles.count(),3)
        tile=tiles.filter(has_text="Οικονομικές")
        tile.click()
        self.assertEqual(self.page.locator("#category").input_value(),"economic")
        self.assertEqual(tile.get_attribute("aria-pressed"),"true")
        self.assertIn("17 ακμές",self.page.locator("#results").inner_text())
        tile.click()
        self.assertEqual(self.page.locator("#category").input_value(),"all")
    def test_chart_snapshot(self):
        self.page.locator("#snapshot").select_option("0")
        self.assertIn("4 ακμές",self.page.locator("#relation-overview button").filter(has_text="Θεσμικές").inner_text())
    def test_history_invalid_range(self):
        self.page.locator("#history-start").fill("2027")
        self.page.locator("#history-start").press("Tab")
        self.assertIn("έγκυρο διάστημα",self.page.locator("#history-summary").inner_text())
        self.page.locator("#history-reset").click()
        self.assertIn("280 στο διάστημα",self.page.locator("#history-summary").inner_text())
    def test_mobile_navigation(self):
        self.page.set_viewport_size({"width":320,"height":700})
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.page.locator('nav a[href="#quality"]').click()
        self.assertTrue(self.page.url.endswith("#quality"))
    def test_no_script_collisions(self):
        self.assertEqual(self.errors,[])
        self.assertGreater(self.page.locator("#history-bars tr").count(),0)
        self.assertGreater(self.page.locator("#relation-overview button").count(),0)
    def test_source_coverage(self):
        self.assertEqual(self.page.locator("#source-cards article").count(),2)
        self.assertIn("CC0",self.page.locator("#source-cards").inner_text())
        self.assertIn("42.749 θητείες",self.page.locator("#source-status").inner_text())
    def test_period_selection(self):
        self.assertEqual(self.page.locator("#period-buttons button").count(),7)
        self.page.locator("#period-buttons button").filter(has_text="1821–1843").click()
        self.assertEqual(self.page.locator("#history-start").input_value(),"1821")
        self.assertEqual(self.page.locator("#history-end").input_value(),"1843")
        self.assertIn("3 στο διάστημα",self.page.locator("#history-summary").inner_text())
    def test_source_period_status(self):
        self.assertIn("534 χωρίς έγκυρη ημερομηνία",self.page.locator("#period-status").inner_text())
        self.assertIn("1 εκτός περιόδων",self.page.locator("#period-status").inner_text())
    def test_context_historical(self):
        self.assertEqual(self.page.locator("#context-rows tr").count(),79)
        self.assertIn("79 διαθέσιμες",self.page.locator("#context-status").inner_text())
    def test_context_period(self):
        self.page.locator("#context-period").select_option("1821-2025")
        self.assertEqual(self.page.locator("#context-rows tr").count(),203)
        self.assertIn("2 έτη χωρίς τιμή",self.page.locator("#context-status").inner_text())
    def test_context_invalid(self):
        self.page.locator("#context-start").fill("2026")
        self.page.locator("#context-start").press("Tab")
        self.assertEqual(self.page.locator("#context-rows tr").count(),0)
        self.assertIn("έγκυρο διάστημα",self.page.locator("#context-status").inner_text())
    def test_economy_historical(self):
        self.assertEqual(self.page.locator("#economy-rows tr").count(),67)
        self.assertIn("2011",self.page.locator("#economy-unit").inner_text())
    def test_economy_population(self):
        self.page.locator("#economy-indicator").select_option("population_thousands")
        self.assertEqual(self.page.locator("#economy-rows tr").count(),79)
        self.page.locator("#economy-period").select_option("1821-2022")
        self.assertEqual(self.page.locator("#economy-rows tr").count(),202)
    def test_economy_missing(self):
        self.page.locator("#economy-period").select_option("1821-2022")
        self.assertIn("12 έτη χωρίς τιμή",self.page.locator("#economy-status").inner_text())
    def test_economy_invalid(self):
        self.page.locator("#economy-start").fill("2023")
        self.page.locator("#economy-start").press("Tab")
        self.assertEqual(self.page.locator("#economy-rows tr").count(),0)
    def test_wdi_investment(self):
        self.page.wait_for_function("document.querySelectorAll('#wdi-rows tr').length === 66")
        self.assertIn("66 διαθέσιμες",self.page.locator("#wdi-status").inner_text())
        self.assertIn("τρέχοντα",self.page.locator("#wdi-unit").inner_text().lower())
    def test_wdi_manufacturing(self):
        self.page.wait_for_function("document.querySelectorAll('#wdi-rows tr').length === 66")
        self.page.locator("#wdi-series").select_option("NV.IND.MANF.ZS")
        self.assertEqual(self.page.locator("#wdi-rows tr").count(),31)
        self.assertIn("36 έτη χωρίς τιμή",self.page.locator("#wdi-status").inner_text())
    def test_wdi_credit_range(self):
        self.page.wait_for_function("document.querySelectorAll('#wdi-rows tr').length === 66")
        self.page.locator("#wdi-series").select_option("FS.AST.PRVT.GD.ZS")
        self.page.locator("#wdi-start").fill("2024")
        self.page.locator("#wdi-start").press("Tab")
        self.assertEqual(self.page.locator("#wdi-rows tr").count(),1)
        self.assertIn("48,54",self.page.locator("#wdi-rows").inner_text())
    def test_wdi_invalid(self):
        self.page.wait_for_function("document.querySelectorAll('#wdi-rows tr').length === 66")
        self.page.locator("#wdi-start").fill("1959")
        self.page.locator("#wdi-start").press("Tab")
        self.assertIn("έγκυρο διάστημα",self.page.locator("#wdi-status").inner_text())
        self.assertEqual(self.page.locator("#wdi-rows tr").count(),0)
    def test_constitution_count(self):
        self.page.wait_for_function("document.querySelectorAll('#constitution-rows tr').length === 24")
        self.assertIn("24 τεκμήρια",self.page.locator("#constitution-status").inner_text())
    def test_constitution_nineteenth(self):
        self.page.wait_for_function("document.querySelectorAll('#constitution-rows tr').length === 24")
        self.page.locator("#constitution-period").select_option("1821-1899")
        self.assertEqual(self.page.locator("#constitution-rows tr").count(),13)
        self.page.locator("#constitution-kind").select_option("local")
        self.assertEqual(self.page.locator("#constitution-rows tr").count(),6)
    def test_constitution_dictatorship(self):
        self.page.wait_for_function("document.querySelectorAll('#constitution-rows tr').length === 24")
        self.page.locator("#constitution-kind").select_option("dictatorship_text")
        self.assertEqual(self.page.locator("#constitution-rows tr").count(),2)
        self.assertIn("1968",self.page.locator("#constitution-rows").inner_text())
        self.assertIn("1973",self.page.locator("#constitution-rows").inner_text())
    def test_banking_explorer(self):
        self.page.wait_for_function("document.querySelectorAll('#banking-rows tr').length === 14")
        self.page.locator("#banking-kind").select_option("merged_into")
        self.assertEqual(self.page.locator("#banking-rows tr").count(),3)
        self.page.locator("#banking-kind").select_option("")
        self.page.locator("#banking-search").fill("National Mortgage")
        self.assertEqual(self.page.locator("#banking-rows tr").count(),1)
        self.assertEqual(self.page.locator("#banking-rows a").get_attribute("href"),"https://archives.piop.gr/Default.aspx?id=965&lang=2&nt=18")
    def test_helexpo_collection(self):
        self.page.wait_for_function("document.querySelector('#archive-status').textContent.includes('1644')")
        self.page.locator("#archive-collection").select_option("helexpo-metadata.json")
        self.page.wait_for_function("document.querySelector('#archive-status').textContent.includes('11255')")
        self.assertEqual(self.page.locator("#archive-rows tr").count(),30)
        self.page.locator("#archive-more").click()
        self.assertEqual(self.page.locator("#archive-rows tr").count(),60)
        self.page.locator("#archive-search").fill("zzzz-no-match-98765")
        self.assertEqual(self.page.locator("#archive-rows tr").count(),0)
    def test_corporate_neighbors(self):
        self.page.wait_for_function("document.querySelector('#corp-status').textContent.includes('4156')")
        self.page.locator("#corp-nodes button").first.click()
        self.assertNotEqual(self.page.locator("#corp-selected").inner_text(),"Επίλεξε οργανισμό")
        self.assertGreater(self.page.locator("#corp-kind option").count(),1)
        self.page.locator("#corp-search").fill("zzzz-no-match-98765")
        self.assertEqual(self.page.locator("#corp-nodes button").count(),0)
    def test_sealit_explorer(self):
        self.page.locator("#sea-load").click()
        self.page.wait_for_function("document.querySelector('#sea-status').textContent.includes('8036')")
        self.assertEqual(self.page.locator("#sea-rows tr").count(),30)
        self.page.locator("#sea-kind").select_option("http://www.sealit.gr/ontology/sealit#has_ownership_phase")
        self.assertIn("405",self.page.locator("#sea-status").inner_text())
        self.page.locator("#sea-more").click()
        self.assertEqual(self.page.locator("#sea-rows tr").count(),60)
        self.page.locator("#sea-search").fill("zzzz-no-match-98765")
        self.assertEqual(self.page.locator("#sea-rows tr").count(),0)
    def test_corporate_geography(self):
        import json
        d=json.loads(Path("docs/ekt-corporate/geography.json").read_text())
        record=next(r for r in d["records"] if r["value"] and r["kind"]=="literal")
        value=record["value"]
        self.page.wait_for_function("document.querySelector('#corp-status').textContent.includes('4156')")
        self.page.locator("#corp-search").fill(value)
        self.assertGreater(self.page.locator("#corp-nodes button").count(),0)
        self.page.locator("#corp-nodes button").first.click()
        self.assertTrue(self.page.locator("#corp-geography").inner_text())
from greek_capital_browser_qa import GreekCapitalBrowserTests
from test_greek_capital import CapitalTests
if __name__=="__main__": unittest.main()
