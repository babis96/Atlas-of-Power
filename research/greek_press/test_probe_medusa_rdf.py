import unittest
from probe_medusa_rdf import inspect_rdf
class Checks(unittest.TestCase):
    def test_links(self):
        xml=b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:edm="http://www.europeana.eu/schemas/edm/"><edm:WebResource rdf:about="https://example.org/page.jpg"/><edm:Aggregation><edm:hasView rdf:resource="https://example.org/iiif/manifest"/></edm:Aggregation></rdf:RDF>'
        r=inspect_rdf(xml)
        self.assertEqual(r['web_resource_count'],1)
        self.assertEqual(r['iiif_or_manifest_link_candidates'],['https://example.org/iiif/manifest'])
    def test_reject(self):
        with self.assertRaises(ValueError):inspect_rdf(b'<html/>')
        with self.assertRaises(ValueError):inspect_rdf(b'<!DOCTYPE test><test/>')
if __name__=='__main__':unittest.main()
