import tempfile
import unittest
from pathlib import Path
from historical_network_sqlite import export, DEFAULT
from historical_federation import federate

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
if __name__=="__main__":
    unittest.main()
