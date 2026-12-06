import pathlib, sqlite3, tempfile, unittest, json
import durable_ekt as d
import harvest_ekt as h
def row(i,t):
    return {'id':'oai:searchculture.gr:/venizelosdig/'+str(i),'dataset':'venizelosdig','deleted':False,'types':[t],'titles':['sample'],'metadata_license':'CC0-1.0'}
class Durable(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'venizelosdig'
            db=sqlite3.connect(':memory:');h.init(db)
            h.store(db,'venizelosdig',[row(1,'Εφημερίδα'),row(2,'http://semantics.gr/authorities/ekt-item-types/apokomma'),row(3,'Letter')],'abc')
            a=d.export(db,p,'venizelosdig',1)
            self.assertEqual(a['metadata_count'],3);self.assertEqual(a['classification_counts']['newspaper_candidate'],1);self.assertEqual(a['classification_counts']['press_clipping_candidate'],1)
            db2=sqlite3.connect(':memory:');d.restore(db2,p,'venizelosdig')
            self.assertEqual(db2.execute('SELECT token FROM progress').fetchone()[0],'abc')
            h.store(db2,'venizelosdig',[row(1,'Εφημερίδα'),{'id':row(2,'')['id'],'deleted':True}], '')
            b=d.export(db2,p,'venizelosdig',1)
            self.assertEqual(b['metadata_count'],2);self.assertTrue(b['done'])
            self.assertEqual(d.canonical(row(1,'')),'venizelosdig/1')
    def test_classification(self):
        self.assertEqual(d.classify(row(1,'Απόκομμα εφημερίδας, περιοδικού')),'press_clipping_candidate')
        self.assertEqual(d.classify(row(1,'Letter')),'non_press_or_unclassified')
        self.assertEqual(d.classify(row(1,'http://semantics.gr/authorities/ekt-item-types/efhmerida')),'newspaper_candidate')
    def test_extra_types(self):
        self.assertEqual(d.classify(row(1,'http://semantics.gr/authorities/ekt-item-types/apokomma246')),'press_clipping_candidate')
        self.assertEqual(d.classify(row(1,'http://semantics.gr/authorities/ekt-item-types/Newspaper-part')),'other_press_candidate')
        self.assertEqual(d.classify(row(1,'Periodical')),'other_press_candidate')
if __name__=='__main__': unittest.main()
