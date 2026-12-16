import sqlite3
import unittest
from atlas_industry import integrate,PROJECTS,AUDIT


class IndustryTest(unittest.TestCase):
    def test_subloan_scope(self):
        keys=[(loan,r[0]) for loan,(_,_,rows) in PROJECTS.items() for r in rows]
        self.assertEqual(len(set(keys)),37)
        self.assertIn(('791-GR','A-4 & A-11'),keys)
        self.assertIn(('665-GR','A-7'),keys)
        self.assertIn(('791-GR','A-7'),keys)

    def test_disputed_value(self):
        c=sqlite3.connect(':memory:')
        self.addCleanup(c.close)
        c.row_factory=sqlite3.Row
        c.executescript("""
        CREATE TABLE library_documents(sha256,source);
        CREATE TABLE records(pk,year,source_id,label,detail,source,payload,collection);
        INSERT INTO records VALUES(1,1973,'a','b','c','url#page=37',
          '{"project_key":"665-GR/A-7","loan_id":"665-GR","predicate":"project_actual_gross_fixed_assets","unit":"GRD million","amount":225}','pilot');
        """)
        c.execute('INSERT INTO library_documents VALUES(?,?)',(AUDIT,'url'))
        years={1973:[]}
        integrate(c,years,str)
        cell=years[1973][0]['rows'][1][5]
        self.assertIn('224',cell)
        self.assertIn('225',cell)
        self.assertEqual(years[1973][1]['rows'][13][5],'—')
