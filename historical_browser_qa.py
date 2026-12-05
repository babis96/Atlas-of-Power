import functools
import threading
import unittest
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

class HistoricalBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler=functools.partial(SimpleHTTPRequestHandler,directory=str(Path("docs").resolve()))
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),handler)
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.p=sync_playwright().start()
        cls.browser=cls.p.chromium.launch(headless=True)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.p.stop()
        cls.server.shutdown()
        cls.server.server_close()
    def setUp(self):
        self.page=self.browser.new_page(viewport={"width":320,"height":700},is_mobile=True,has_touch=True)
        self.errors=[]
        self.page.on("pageerror",lambda e:self.errors.append(str(e)))
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/military-political-1941-1974.html")
        self.page.wait_for_function("document.querySelectorAll('#rows article').length === 50")
    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors,[])
    def test_mobile_width(self):
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    def test_pagination_reset(self):
        self.page.locator("#more").click()
        self.assertEqual(self.page.locator("#rows article").count(),100)
        self.page.locator("#q").fill("zzzz-no-match-98765")
        self.assertEqual(self.page.locator("#rows article").count(),0)
        self.assertFalse(self.page.locator("#more").is_visible())
        self.page.locator("#q").fill("")
        self.assertEqual(self.page.locator("#rows article").count(),50)
    def test_evidence_and_candidates(self):
        self.page.locator("#q").fill("Γιοβανης")
        self.assertIn("tseva1974:giovanis",self.page.locator("#bio").inner_text())
        self.assertIn("PDF page 39",self.page.locator("#bio").inner_text())
        self.assertIn("καμία αυτόματη συγχώνευση",self.page.locator("main").inner_text())
        self.assertGreater(self.page.locator("#matches article").count(),0)
    def test_filter_liaison(self):
        self.page.locator("#kind").select_option("representative_at")
        self.page.locator("#q").fill("Βλάσης")
        self.assertGreater(self.page.locator("#rows article").count(),0)
        self.assertIn("Εκπροσώπηση",self.page.locator("#rows").inner_text())
        self.page.locator("#status").select_option("documented")
        self.assertEqual(self.page.locator("#rows article").count(),0)

if __name__=="__main__":
    unittest.main()
