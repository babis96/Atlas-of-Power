"""Browser checks included by browser_qa.py and its existing GitHub Actions job."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import unittest

from playwright.sync_api import sync_playwright


class GreekCapitalBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = functools.partial(SimpleHTTPRequestHandler, directory=str(Path('docs').resolve()))
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)
        cls.url = f'http://127.0.0.1:{cls.server.server_port}/greek-capital/index.html'

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.page = self.browser.new_page(viewport={'width': 1280, 'height': 850}, accept_downloads=True)
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.goto(self.url)
        self.page.get_by_text('Τα δεδομένα φορτώθηκαν.').wait_for()

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def test_timeline_and_cases(self):
        self.assertEqual(self.page.locator('#case-list > article').count(), 10)
        self.page.locator('#case-list details summary').first.click()
        self.assertTrue(self.page.locator('#case-list details').first.get_attribute('open') is not None)
        self.page.locator('#next').click()
        self.assertIn('Σελίδα 2', self.page.locator('#event-count').inner_text())
        self.page.locator('#query').fill('εθνικη')
        self.assertIn('Σελίδα 1', self.page.locator('#event-count').inner_text())
        self.assertGreater(self.page.locator('#event-list article').count(), 0)
        self.page.locator('#reset').click()
        self.page.locator('#topic').select_option('shipping')
        self.assertGreater(self.page.locator('#event-list article').count(), 0)

    def test_holdings_and_network(self):
        self.page.locator('#holding-group').select_option('nbg')
        self.assertEqual(self.page.locator('#holding-rows tr').count(), 10)
        self.assertIn('18,39', self.page.locator('#holding-rows tr').first.inner_text())
        self.page.locator('#focus').select_option('person:ugs-00')
        self.assertEqual(self.page.locator('#network-graph svg').count(), 1)
        self.assertIn('Εμπειρίκος', self.page.locator('#network-list').inner_text())

    def test_indicators_and_export(self):
        self.page.locator('#metric-group').select_option('banking')
        self.page.locator('#metric').select_option('FB.AST.NPER.ZS')
        self.assertEqual(self.page.locator('#metric-chart svg').count(), 1)
        with self.page.expect_download() as download:
            self.page.locator('#export-metric').click()
        self.assertEqual(download.value.suggested_filename, 'atlas-greek-capital-indicator.csv')
        self.page.locator('#metric').select_option('FR.INR.LEND')
        self.assertIn('Δεν υπάρχουν', self.page.locator('#metric-chart').inner_text())

    def test_mobile_width(self):
        self.page.set_viewport_size({'width': 320, 'height': 700})
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
