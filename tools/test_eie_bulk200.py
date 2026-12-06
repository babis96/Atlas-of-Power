import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
import eie_bulk200 as m

class BulkTests(unittest.TestCase):
    def test_extract_candidates_not_certified(self):
        html="<article><h1>Δοκιμή Βουλευτής</h1><p>Ο Δοκιμή Βουλευτής εξελέγη βουλευτής το 1952 και το 1956. "+"Δημόσια ιστορική πληροφορία. "*8+"</p></article>"
        result=m.extract(html,"Δοκιμή Βουλευτής")
        self.assertTrue(result)
        self.assertEqual(result[0]["years"],["1952","1956"])
        self.assertTrue(all(x["status"]=="needs_review" for x in result))
        self.assertIn("sentence_index",result[0])
    def test_wrong_identity(self):
        with self.assertRaises(ValueError):
            m.extract("<article>"+"Άλλο πρόσωπο "*50+"</article>","Δοκιμή Βουλευτής")
    def test_atomic_save(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"state.json"
            m.save(p,{"batch":["x"]})
            self.assertEqual(json.loads(p.read_text()),{"batch":["x"]})
            self.assertFalse(p.with_suffix(".tmp").exists())
    def test_external_redirect_denied(self):
        with self.assertRaises(ValueError):
            m.SameHostRedirect().redirect_request(None,None,302,"",{},"https://example.org")
    def test_robots_failure_preserves_batch(self):
        with tempfile.TemporaryDirectory() as d:
            cat=Path(d)/"catalogue.json"; state=Path(d)/"checkpoint.json"
            url="https://"+m.HOST+"/example/"
            cat.write_text(json.dumps({"entries":[{"url":url,"title":"Test","review_status":"not_reviewed"}]}))
            with patch("sys.argv",["eie_bulk200","--catalogue",str(cat),"--checkpoint",str(state),"--terms-reviewed"]), patch.object(m,"fetch",side_effect=OSError("test network denial")) as f:
                self.assertEqual(m.main(),2)
                self.assertEqual(f.call_count,1)
            saved=json.loads(state.read_text())
            self.assertEqual(saved["batch"],[url])
            self.assertEqual(saved["records"],{})
            self.assertEqual(saved["blocker"]["stage"],"robots")

    def test_theme_fallback_and_bibliography_boundary(self):
        html="<main><h1>Δοκιμή Βουλευτής</h1><div>1900-1980</div><p>Ο Δοκιμή Βουλευτής εξελέγη το 1952. "+"Ιστορική πληροφορία. "*12+"</p><h2>Βιβλιογραφία</h2><p>Βουλευτές 1999</p></main>"
        result=m.extract(html,"Δοκιμή Βουλευτής")
        self.assertTrue(result)
        self.assertIn("1952",result[0]["years"])
        self.assertFalse(any("1999" in x["years"] for x in result))
    def test_fallback_requires_matching_title_and_boundary(self):
        html="<main><h1>Δοκιμή Βουλευτής</h1><p>"+"Ιστορική πληροφορία 1952. "*30+"</p></main>"
        with self.assertRaises(ValueError):
            m.extract(html,"Δοκιμή Βουλευτής")

    def test_exact_heading_after_malformed_navigation(self):
        html="<nav><div>Navigation<h1>Δοκιμή Βουλευτής</h1><h1></h1><p>Ο Δοκιμή Βουλευτής εξελέγη το 1952. "+"Δημόσια ιστορική πληροφορία. "*12+"</p><p><strong>Βιβλιογραφία</strong></p><p>Βουλευτές 1999</p></div>"
        result=m.extract(html,"Δοκιμή Βουλευτής")
        self.assertIn("1952",result[0]["years"])
        self.assertFalse(any("1999" in x["years"] for x in result))
    def test_visible_restriction_rejected(self):
        html="<h1>Δοκιμή Βουλευτής</h1><p>Access denied. "+"Δημόσια ιστορική πληροφορία 1952. "*10+"</p><p>Βιβλιογραφία</p>"
        with self.assertRaisesRegex(ValueError,"visible access restriction"):
            m.extract(html,"Δοκιμή Βουλευτής")

if __name__=="__main__": unittest.main()
