import sqlite3, unittest
from engine import *
class Tests(unittest.TestCase):
 def setUp(self):
  self.db=sqlite3.connect(':memory:'); self.db.executescript(SCHEMA)
 def add(self,text,source='a',family='a'):
  ingest(self.db,dict(text=text,source=source,family=family))
 def test_new_person(self):
  self.add('Ο πρόεδρος Νικόλαος Δοκιμάκης.'); g=list(candidates(self.db))[0]; self.assertEqual(g['name_key'],'νικολαοσ δοκιμακησ'); self.assertFalse(g['identity_verified'])
 def test_org(self):
  self.add('Η Τράπεζα της Ελλάδος.'); self.assertEqual(list(candidates(self.db))[0]['kind'],'organization')
 def test_idempotence(self):
  for _ in range(3): self.add('Ο πρόεδρος Νικόλαος Δοκιμάκης.')
  self.assertEqual(len(list(candidates(self.db))[0]['evidence']),1)
 def test_mirror(self):
  for x in ['a','b']: self.add('Ο πρόεδρος Νικόλαος Δοκιμάκης.',x,x)
  self.assertEqual(list(candidates(self.db))[0]['distinct_support_lower_bound'],1)
 def test_cross_source(self):
  self.add('Ο πρόεδρος Νικόλαος Δοκιμάκης.'); self.add('Ο διευθυντής Νικόλαος Δοκιμάκης.','b','b'); self.assertEqual(list(candidates(self.db))[0]['distinct_support_lower_bound'],2)
 def test_offsets(self):
  s='Ο πρόεδρος Νικόλαος Δοκιμάκης.'; self.add(s); e=list(candidates(self.db))[0]['evidence'][0]; self.assertEqual(s[e['start']:e['end']],e['surface'])
if __name__=='__main__': unittest.main()
