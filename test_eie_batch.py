import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import eie_batch as b

class Robots:
    def can_fetch(self, agent, url): return True
    def crawl_delay(self, agent): return 5

class BatchTests(unittest.TestCase):
    def test_resume_and_skip(self):
        entries=[{"title":str(i),"url":b.ROOT+str(i)+"/","review_status":"not_reviewed","graph_source_key":None} for i in range(4)]
        entries[0]["graph_source_key"]="existing"
        catalogue={"entries":entries}
        state={"entries":{}}
        calls=[]
        delays=[]
        def fetch(url):
            calls.append(url)
            return b"fixture"
        with tempfile.TemporaryDirectory() as tmp, patch.object(b,"EXPECTED",4):
            path=Path(tmp)/"state.json"
            b.process(catalogue,state,path,Robots(),fetch,delays.append,limit=1)
            import json
            state=json.loads(path.read_text())
            b.process(catalogue,state,path,Robots(),fetch,delays.append,limit=2)
            self.assertEqual(calls,[e["url"] for e in entries[1:]])
            self.assertEqual(delays,[5,5,5])
            self.assertEqual(len(state["entries"]),3)
            self.assertEqual(list(b.pending(catalogue,state)),[])
    def test_invalid_rate(self):
        with self.assertRaises(ValueError):
            b.process({}, {}, Path("unused"), Robots(), limit=1, delay=1)
    def test_throttle_stops(self):
        import urllib.error
        entry={"title":"test","url":b.ROOT+"test/","review_status":"not_reviewed"}
        def fetch(url): raise urllib.error.HTTPError(url,429,"rate",{},None)
        with patch.object(b,"EXPECTED",1):
            state={"entries":{}}
            b.process({"entries":[entry]},state,Path("unused"),Robots(),fetch,lambda _:None)
            self.assertEqual(state["entries"],{})

if __name__=="__main__": unittest.main()
