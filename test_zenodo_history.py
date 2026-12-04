import io,zipfile,unittest
from unittest.mock import patch
import zenodo_history as z
from greek_parliament_import import blob_sha
class ZenodoTests(unittest.TestCase):
    def test_extract(self):
        data=b"name\nFixture\n"
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as archive: archive.writestr("folder/fixture.csv",data)
        with patch.object(z,"FILES",{"fixture.csv":(blob_sha(data),("name",))}),zipfile.ZipFile(buf) as archive:
            self.assertEqual(z.extract(archive)["fixture.csv"]["rows"],1)
            self.assertTrue(z.extract(archive)["fixture.csv"]["matches_git"])
    def test_missing(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w"): pass
        with zipfile.ZipFile(buf) as archive:
            with self.assertRaises(ValueError): z.extract(archive)
