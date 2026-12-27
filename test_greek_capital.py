"""Offline checks for the Greek political-economy view and its source snapshots."""
import copy
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

import greek_capital as capital
import greek_capital_indicators as indicators

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / 'docs'
DATA = DOCS / 'greek-capital'


def load(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


class CapitalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.view = capital.build(DOCS)
        cls.by_id = {e['id']: e for e in cls.view['events']}

    def test_generated_view_is_reproducible(self):
        self.assertEqual(capital.canonical_bytes(self.view), (DATA / 'view.json').read_bytes())

    def test_source_hashes(self):
        for name, expected in self.view['source_hashes'].items():
            self.assertEqual(hashlib.sha256((DOCS / name).read_bytes()).hexdigest(), expected, name)

    def test_every_event_has_source_endpoints_and_valid_kind(self):
        self.assertEqual(len(self.by_id), len(self.view['events']))
        for e in self.view['events']:
            with self.subTest(id=e['id']):
                self.assertIn(e['subject'], self.view['nodes'])
                if e['target'] is not None:
                    self.assertIn(e['target'], self.view['nodes'])
                self.assertIn(e['kind'], self.view['kinds'])
                self.assertIn(e['topic'], self.view['topics'])
                self.assertTrue(capital.valid_url(self.view['sources'][e['source']]['url']))
                self.assertTrue(e['locator'])
                for source in e.get('additional_sources', []):
                    self.assertIn(source, self.view['sources'])
                if e['end'] is not None:
                    self.assertLessEqual(e['year'], e['end'])

    def test_holding_observations_and_missing_values(self):
        h = load('holdings.json')
        self.assertEqual(len(h['rows']), 44)
        rows = {(y, g): (label, pct, source) for y, g, label, pct, source in h['rows']}
        self.assertEqual(rows[2014, 'alpha'][1], 66.24)
        self.assertEqual(rows[2023, 'nbg'][1], 18.39)
        self.assertEqual(rows[2023, 'piraeus'][1], 27)
        self.assertIsNone(rows[2023, 'alpha'][1])
        self.assertIsNone(rows[2023, 'euro'][1])
        self.assertIsNone(rows[2020, 'attica'][1])
        self.assertNotIn('holding:2023:alpha', self.by_id)
        self.assertEqual(self.by_id['holding:2023:nbg']['target'], 'seed:nbg')
        self.assertEqual(self.by_id['holding:2023:piraeus']['target'], 'seed:piraeus_holding')

    def test_historical_identities_are_not_conflated(self):
        ancient = capital.digest(b'bank-athens-1893')[:20]
        self.assertIn('legacy:bank-athens-identity-history:' + ancient, self.view['nodes'])
        self.assertEqual(self.by_id['legacy:bank-athens-identity-history:relations:0']['target'], 'seed:nbg')
        self.assertEqual(self.by_id['legacy:bank-athens-identity-history:relations:3']['target'], 'seed:euro')

    def test_distinct_ownership_and_voting_rights(self):
        vote = [e for e in self.view['events'] if e['kind'] == 'voting_rights']
        self.assertEqual(len(vote), 2)
        self.assertTrue(all(e['target'] == 'seed:ppa' for e in vote))
        self.assertTrue(all(e['source'] == 'olp' for e in vote))
        self.assertEqual(self.by_id['holding:2023:nbg']['kind'], 'shareholding')

    def test_public_roles_connect_to_documented_person(self):
        rows = [e for e in self.view['events'] if e['subject'] == 'person:ugs-00']
        self.assertTrue(any(e['target'] == 'seed:ugs' and e['kind'] == 'office' for e in rows))
        self.assertTrue(any(e['target'] == 'seed:parliament' for e in rows))
        self.assertTrue(any(e['target'] == 'seed:national_economy_bank' for e in rows))
        self.assertTrue(any(e['year'] is None for e in rows))
        self.assertTrue(any(e['subject'] == 'person:papademos' and e['target'] == 'seed:bog'
                            for e in self.view['events']))

    def test_cases_reference_existing_evidence(self):
        self.assertEqual(len(self.view['cases']), 10)
        for case in self.view['cases']:
            with self.subTest(case=case['id']):
                self.assertTrue(case['evidence'])
                self.assertTrue(set(case['evidence']).issubset(self.by_id))

    def test_dashboard_anchors_and_local_assets(self):
        class Page(HTMLParser):
            def __init__(self):
                super().__init__()
                self.ids, self.anchors, self.assets = [], [], []

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if 'id' in attrs:
                    self.ids.append(attrs['id'])
                href = attrs.get('href', '')
                if href.startswith('#'):
                    self.anchors.append(href[1:])
                if tag == 'script' and attrs.get('src'):
                    self.assets.append(attrs['src'])
                if tag == 'link' and attrs.get('rel') == 'stylesheet':
                    self.assets.append(href)

        page = Page()
        page.feed((DATA / 'index.html').read_text(encoding='utf-8'))
        self.assertEqual(len(page.ids), len(set(page.ids)))
        self.assertTrue(set(page.anchors).issubset(page.ids))
        for asset in page.assets:
            self.assertTrue((DATA / asset).is_file(), asset)

    def test_source_urls_and_no_rejected_rows(self):
        self.assertEqual(self.view['rejected'], [])
        for s in self.view['sources'].values():
            self.assertTrue(capital.valid_url(s['url']))
        self.assertFalse(capital.valid_url('http://example.org'))
        self.assertFalse(capital.valid_url('javascript:alert(1)'))

    def test_indicator_inventory_and_missingness(self):
        data = load('indicators.json')
        self.assertTrue(indicators.validate(data))
        self.assertEqual(len(data['series']), 57)
        self.assertEqual(sum(v is not None for s in data['series'] for _, v in s['observations']), 1842)
        self.assertTrue(any(not any(v is not None for _, v in s['observations']) for s in data['series']))

    def test_indicator_validation_rejects_bad_values(self):
        data = copy.deepcopy(load('indicators.json'))
        data['series'][0]['observations'][0][1] = float('nan')
        with self.assertRaises(ValueError):
            indicators.validate(data)

    def test_indicator_validation_rejects_duplicate_years_and_codes(self):
        data = copy.deepcopy(load('indicators.json'))
        data['series'][0]['observations'].append(data['series'][0]['observations'][0])
        with self.assertRaises(ValueError):
            indicators.validate(data)
        data = copy.deepcopy(load('indicators.json'))
        data['series'][1]['code'] = data['series'][0]['code']
        with self.assertRaises(ValueError):
            indicators.validate(data)


if __name__ == '__main__':
    unittest.main()
