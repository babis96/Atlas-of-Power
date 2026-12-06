import io, unittest
from medusa_stream_014 import parse_stream
from ocr_medusa_014 import signals
NS='http://www.openarchives.org/OAI/2.0/'
def fixture(token='next',id='oai:searchculture.gr:/medusa/test'):
    return f'<OAI-PMH xmlns="{NS}" xmlns:dc="http://purl.org/dc/elements/1.1/"><ListRecords><record><header><identifier>{id}</identifier></header><metadata><dc:title>Test</dc:title><dc:type>Newspaper</dc:type></metadata></record><resumptionToken>{token}</resumptionToken></ListRecords></OAI-PMH>'.encode()
class Checks(unittest.TestCase):
    def test_stream(self):
        rows,t,n=parse_stream(io.BytesIO(fixture()));self.assertEqual(rows[0]['titles'],['Test']);self.assertEqual(t,'next');self.assertEqual(n,len(fixture()))
    def test_limit(self):
        with self.assertRaises(ValueError):parse_stream(io.BytesIO(fixture()),20)
    def test_host_id(self):
        with self.assertRaises(ValueError):parse_stream(io.BytesIO(fixture(id='wrong')))
    def test_dtd(self):
        with self.assertRaises(ValueError):parse_stream(io.BytesIO(b'<!DOCTYPE x>'+fixture()))
    def test_date(self):
        s=signals('ΗΜΕΡΗΣΙΑ 12 Μαρτίου 1986','ημερησια',1986);self.assertEqual(s['year_consistent_date_candidates'],['1986-03-12']);self.assertTrue(s['front_page_candidate']);self.assertFalse(s['verified_issue_boundary'])
    def test_invalid_date(self):
        self.assertFalse(signals('ΛΑΟΣ 31/02/1996','λαοσ',1996)['front_page_candidate'])
if __name__=='__main__':unittest.main()
