import unittest
from probe_medusa_jsonld import extract,canvas_count
class Checks(unittest.TestCase):
    def test_extract(self):
        srv='https://medusa.libver.gr/iguana/iiif/image/example'
        m='https://medusa.libver.gr/iguana/iiif/3/manifest'
        r,ms,n=extract({'@graph':[{'@id':srv,'@type':'svcs:Service'},{'@id':srv+'/full/full/0/default.jpg','@type':'edm:WebResource','isReferencedBy':m,'has_service':srv}]})
        self.assertEqual(len(r),1);self.assertEqual(ms,[m]);self.assertEqual(n,1);self.assertFalse(r[0]['whole_issue_verified'])
    def test_v2(self):
        self.assertEqual(canvas_count({'@type':'sc:Manifest','sequences':[{'canvases':[{'@type':'sc:Canvas','@id':'c1'}]}]})['canvas_count'],1)
    def test_v3(self):
        self.assertEqual(canvas_count({'type':'Manifest','items':[{'type':'Canvas','id':'c1'}]})['version'],3)
        with self.assertRaises(ValueError):canvas_count({'type':'Manifest','items':[]})
if __name__=='__main__':unittest.main()
