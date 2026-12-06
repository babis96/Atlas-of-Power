import unittest
from image_probe_015 import signature,painting,advertised_size
class Checks(unittest.TestCase):
    def test_signature(self):
        self.assertEqual(signature(b'\xff\xd8\xffx'),'jpeg')
        self.assertEqual(signature(b'<html>'),'markup')
        self.assertEqual(signature(b'{"x":1}'),'json')
    def test_painting(self):
        c={'@id':'canvas','images':[{'motivation':'sc:painting','resource':{'@id':'https://medusa.libver.gr/image.jpg','service':{'@id':'https://medusa.libver.gr/service'}}}]}
        self.assertEqual(painting(c)[0]['services'],['https://medusa.libver.gr/service'])
    def test_sizes(self):
        s='https://medusa.libver.gr/service'
        self.assertEqual(advertised_size({'@id':s,'width':4000,'height':5000,'sizes':[{'width':2000,'height':2500}]},s),s+'/full/2000,/0/default.jpg')
        self.assertIsNone(advertised_size({'@id':s,'width':4000,'height':5000},s))
if __name__=='__main__':unittest.main()
