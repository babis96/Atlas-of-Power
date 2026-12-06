import unittest
from native_canvas_015b import select_native
class Checks(unittest.TestCase):
    def test_native_order(self):
        def c(i):return {'@id':'canvas-'+str(i),'images':[{'motivation':'sc:painting','resource':{'@id':'https://medusa.libver.gr/image/'+str(i)}}]}
        d={'@type':'sc:Manifest','sequences':[{'canvases':[c(3),c(1),c(2),c(4)]}]}
        self.assertEqual([x['canvas_id'] for x in select_native(d)],['canvas-3','canvas-1','canvas-2'])
    def test_wrong_version(self):
        with self.assertRaises(ValueError):select_native({'type':'Manifest'})
if __name__=='__main__':unittest.main()
