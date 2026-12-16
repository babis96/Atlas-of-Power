import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'workstation-snapshot'))
from atlas_ds_export import SourceGrant,export_objects


class ExportTest(unittest.TestCase):
    def test_allowed_and_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            data=b'public fixture'
            digest=hashlib.sha256(data).hexdigest()
            obj=root/'objects'/digest[:2]/digest
            obj.parent.mkdir(parents=True)
            obj.write_bytes(data)
            output=root/'case.zip'
            good=SourceGrant(digest,'redistribute','fixture attribution','fixture permission')
            for bad,error in [(SourceGrant('../file','redistribute','x','y'),ValueError),
                              (SourceGrant(digest,'local_only','x','y'),PermissionError)]:
                with self.assertRaises(error):
                    export_objects(root,[good,bad],output)
                self.assertFalse(output.exists())
            export_objects(root,[good],output)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.read('objects/'+digest),data)
            with self.assertRaises(FileExistsError):
                export_objects(root,[good],output)
            obj.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                export_objects(root,[good],root/'changed.zip')
            self.assertFalse((root/'changed.zip').exists())
