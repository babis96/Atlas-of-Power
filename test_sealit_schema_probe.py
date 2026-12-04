import unittest
from sealit_schema_probe import class_counts
class SchemaProbeTests(unittest.TestCase):
    def test_allowed_and_unknown_classes(self):
        raw=b"""@prefix s: <http://www.sealitproject.eu/ontology/> .
        <http://example.org/graph> {<http://example.org/vessel> a s:Ship .
        <http://example.org/person> a <http://example.org/PrivateClass> .}"""
        c,n=class_counts(raw)
        self.assertEqual(c,{"http://www.sealitproject.eu/ontology/Ship":1})
        self.assertEqual(n,1)
        self.assertNotIn("PrivateClass",str(c))
        self.assertNotIn("example.org",str(c))
    def test_dedup_quads(self):
        raw=b"""@prefix s: <http://www.sealitproject.eu/ontology/> .
        <http://example.org/a> {<http://example.org/vessel> a s:Ship .}
        <http://example.org/b> {<http://example.org/vessel> a s:Ship .}"""
        self.assertEqual(class_counts(raw)[0],{"http://www.sealitproject.eu/ontology/Ship":1})
