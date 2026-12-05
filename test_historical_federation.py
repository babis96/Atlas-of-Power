import tempfile
import unittest
from pathlib import Path
from historical_network_sqlite import export, DEFAULT
from historical_federation import federate, search_collections

class FederationTests(unittest.TestCase):
    def test_real_federation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"history.sqlite"
            export(DEFAULT,out)
            result=federate(out)
            self.assertGreater(result["historical"]["claims"],0)
            self.assertGreater(result["canonical"]["tables"],0)
            self.assertGreater(result["authority"]["economic_or_administrative_candidates"],0)
            self.assertGreater(result["institutional"]["dated_1941_1974"],0)
            self.assertTrue(all(1941<=e["year"]<=1974 for e in result["institutional"]["period_edges"]))
    def test_separate_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"history.sqlite"
            export(DEFAULT,out)
            result=search_collections(out,"βλασης")
            ids={r["id"] for r in result["historical"]}
            self.assertIn("order16445:vlasis",ids)
            self.assertIn("inspector_register:19",ids)
            self.assertIn("no inferred identity links",result["policy"])
            empty=search_collections(out,"zzzz-no-match-98765")
            self.assertTrue(all(not empty[k] for k in ("historical","institutional","authority_candidates")))
            with self.assertRaises(ValueError):
                search_collections(out," ")

if __name__=="__main__":
    unittest.main()
