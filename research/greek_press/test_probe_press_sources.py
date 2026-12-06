import unittest
from probe_press_sources import press_set, oai, records
class Probe(unittest.TestCase):
    def test_press(self):
        self.assertTrue(press_set('Εφημερίδες'));self.assertTrue(press_set('Newspapers'));self.assertFalse(press_set('Photographs'));self.assertFalse(press_set('Εφημερίς της Κυβερνήσεως'))
    def test_xml(self):
        with self.assertRaises(ValueError):oai(b'<html/>')
        with self.assertRaises(ValueError):oai(b'<!DOCTYPE test><test/>')
    def test_record(self):
        d=b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/" xmlns:dc="http://purl.org/dc/elements/1.1/"><ListRecords><record><header><identifier>x</identifier></header><metadata><dc:title>Test</dc:title><dc:description>DO NOT STORE</dc:description></metadata></record><resumptionToken>next</resumptionToken></ListRecords></OAI-PMH>'
        r,t=records(oai(d),'press');self.assertEqual(t,'next');self.assertEqual(r[0]['titles'],['Test']);self.assertNotIn('DO NOT STORE',str(r))
if __name__=='__main__':unittest.main()
