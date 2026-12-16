
import json,tempfile,unittest,urllib.error
from pathlib import Path
from unittest.mock import patch
import atlas,atlas03
class Atlas03Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=atlas.DATA;atlas.DATA=Path(self.tmp.name);atlas.init()
    def tearDown(self):
        atlas.DATA=self.old;self.tmp.cleanup()
    def test_plan_replay(self):
        with atlas.db() as c:
            atlas03.enqueue_plan(atlas,c);n=c.execute('SELECT count(*) FROM jobs').fetchone()[0]
            atlas03.enqueue_plan(atlas,c);self.assertEqual(n,c.execute('SELECT count(*) FROM jobs').fetchone()[0])
            self.assertEqual(c.execute("SELECT count(*) FROM jobs WHERE kind='frus'").fetchone()[0],18)
    def test_claim_separation_and_pause(self):
        with atlas.db() as c:atlas03.enqueue_plan(atlas,c)
        self.assertIn(atlas03.claim(atlas,False)['kind'],('pilot','manifest','frus'))
        self.assertIn(atlas03.claim(atlas,True)['kind'],('pdf','oai','iiif'))
        with atlas.db() as c:c.execute("UPDATE meta SET value='1' WHERE key='paused'")
        self.assertIsNone(atlas03.claim(atlas,True))
    def test_oai_page(self):
        raw=b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords><record><header><identifier>x</identifier></header><metadata><title>Bank</title><date>1950</date></metadata></record><resumptionToken>next</resumptionToken></ListRecords></OAI-PMH>'
        rows,t=atlas03.oai_rows(raw,'https://aggregator.ekt.gr/x')
        self.assertEqual((len(rows),rows[0]['year'],t),(1,1950,'next'))
        with patch.object(atlas03,'fetch',return_value=(raw,None)):
            p={'key':'venizelosdig','page':1,'token':''};atlas03.oai(atlas,p);atlas03.oai(atlas,p)
        self.assertEqual(atlas.query({'collection':'oai:venizelosdig:0001'})['total'],1)
        with atlas.db() as c:self.assertEqual(c.execute("SELECT count(*) FROM jobs WHERE id='oai:venizelosdig:0002'").fetchone()[0],1)
        self.assertTrue(atlas.verify()['pass'])
    def test_oai_error(self):
        with self.assertRaises(ValueError):atlas03.oai_rows(b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><error code="badResumptionToken"/></OAI-PMH>','x')
        with self.assertRaises(ValueError):atlas03.oai_rows(b'<!DOCTYPE x><x/>','x')
    def test_iiif_versions(self):
        for d in [{'@type':'sc:Manifest','sequences':[{'canvases':[{'@id':'x','@type':'sc:Canvas'}]}]},
                  {'type':'Manifest','items':[{'id':'x','type':'Canvas'}]}]:
            r=atlas03.iiif_rows(json.dumps(d).encode(),'https://medusa.libver.gr/x')
            self.assertEqual(r[0]['status'],'canvas_metadata_not_image')
        with self.assertRaises(ValueError):atlas03.iiif_rows(b'{"type":"Collection"}','x')
    def test_allowlist_retry(self):
        self.assertTrue(atlas03.allowed(atlas03.OAI));self.assertFalse(atlas03.allowed('http://aggregator.ekt.gr/x'))
        self.assertFalse(atlas03.allowed('https://aggregator.ekt.gr@evil.example/x'))
        self.assertFalse(atlas03.allowed('https://evil.example/x'))
        self.assertTrue(atlas03.transient(urllib.error.URLError('timeout')))
        self.assertFalse(atlas03.transient(ValueError('bad data')))
    def test_archive_stats(self):
        self.assertEqual(atlas03.stats(atlas)['worker_slots'],2)
