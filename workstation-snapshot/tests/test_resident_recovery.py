import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestResidentRecovery(unittest.TestCase):
    def test_exit_after_record_commit(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, ATLAS_DATA=tmp)
            setup = """
import atlas, atlas_resident_worker as worker, json
from pathlib import Path
import os
atlas.init()
path = atlas.DATA/'test-series.json'
path.write_text(json.dumps([{'pages':1,'total':1,'lastupdated':'2026-01-01'},[
    {'indicator':{'id':'TEST','value':'Fixture'},'countryiso3code':'GRC',
     'date':'2000','value':1}]]))
insert = atlas.insert_records
def interrupt(*args):
    insert(*args)
    os._exit(17)
atlas.insert_records = interrupt
worker.import_series(path)
"""
            result = subprocess.run([sys.executable,'-B','-c',setup],cwd=root,env=env)
            self.assertEqual(result.returncode,17)
            recover = """
import atlas, atlas_history, atlas_resident_worker as worker
assert (atlas.DATA/'resident-chronology.pending').exists()
assert not worker.import_series(atlas.DATA/'test-series.json')
atlas_history.build(atlas.DATA)
with atlas.db() as c:
    atlas_history.attach(c,atlas.DATA)
    assert c.execute('SELECT count(*) FROM hist.entries').fetchone()[0]==1
    assert c.execute('SELECT count(*) FROM records').fetchone()[0]==1
"""
            subprocess.run([sys.executable,'-B','-c',recover],cwd=root,env=env,check=True)
