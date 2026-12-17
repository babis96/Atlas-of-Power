import json
import unittest
from search_institutions import COLLECTION, search

class SearchTests(unittest.TestCase):
    def test_accentless_search_preserves_record_and_provenance(self):
        data = json.loads(COLLECTION.read_text(encoding="utf-8"))
        results = search(data, "  ΕΘΝΙΚΗ   ΤΡΑΠΕΖΑ  ")
        row = next(item for item in results if item["id"] == "nbg-foundation")
        self.assertEqual(row["institution"], "Εθνική Τράπεζα")
        self.assertEqual(row["year"], 1841)
        self.assertEqual(row["sources"], [data["sources"][k] for k in row["source_refs"]])
        self.assertEqual(search(data, "Ανύπαρκτο δοκιμαστικό ίδρυμα"), [])
