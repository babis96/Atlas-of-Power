import unittest
from rdflib import URIRef
from sealit_class_alias_probe import candidate,count
class AliasTests(unittest.TestCase):
    def test_namespace_variant(self):
        self.assertTrue(candidate(URIRef("https://www.sealitproject.eu/ontology#Ship")))
        self.assertFalse(candidate(URIRef("https://example.org/Ship")))
        self.assertFalse(candidate(URIRef("https://www.sealitproject.eu/ontology/Ship_Name")))
    def test_counts_only(self):
        d=count(b"<http://example.org/fixture> a <https://www.sealitproject.eu/ontology#Ship> .")
        self.assertEqual(d,{"https://www.sealitproject.eu/ontology#Ship":1})
        self.assertNotIn("fixture",str(d))
