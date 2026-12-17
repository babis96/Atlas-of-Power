import unittest
from model_artifacts import resolve, FILE
class ArtifactTests(unittest.TestCase):
    def test_pinned(self):
        info = {"sha":"a"*40,"siblings":[{"rfilename":FILE,"lfs":{"sha256":"b"*64,"size":123}}]}
        urls = []
        def fetch(url):
            urls.append(url)
            return info
        result = resolve(fetch)
        self.assertIn("/revision/"+"a"*40,urls[1])
        self.assertEqual(result["sha256"],"b"*64)
        self.assertIn("/resolve/"+"a"*40,result["url"])
        info["gated"] = True
        with self.assertRaises(ValueError): resolve(fetch)
