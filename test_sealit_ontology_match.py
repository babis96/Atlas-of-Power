import unittest
from sealit_ontology_match import schema,SHIP
class OntologyMatchTests(unittest.TestCase):
    def test_subclass_closure(self):
        raw=b"""@prefix s: <http://www.sealitproject.eu/ontology/> .
        @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
        s:Ship a rdfs:Class . s:Steamship a rdfs:Class; rdfs:subClassOf s:Ship .
        s:Cargo a rdfs:Class; rdfs:subClassOf s:Steamship .
        s:Unrelated a rdfs:Class ."""
        classes,ships=schema(raw)
        self.assertEqual(len(classes),4)
        self.assertEqual(len(ships),3)
        self.assertIn(SHIP,ships)
    def test_missing_class(self):
        with self.assertRaises(ValueError):schema(b"<http://example.org/a> <http://example.org/b> <http://example.org/c> .")
