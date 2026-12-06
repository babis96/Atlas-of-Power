import unittest, tempfile, pathlib, zipfile
from stream_parliament_010 import inspect
from regional_010 import Form
class Checks(unittest.TestCase):
    def test_stream(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'x.xlsx'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheets><sheet name="Sample"/></sheets></workbook>')
                z.writestr('xl/worksheets/sheet1.xml','<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1"><v>5</v></c></row><row r="2"><c r="A2"/></row></sheetData></worksheet>')
            r=inspect(p);self.assertEqual(r['total_nonempty_rows'],1);self.assertEqual(r['sheets'][0]['rows'],2)
    def test_form(self):
        p=Form();p.feed('<form action="/search" method="get"><input name="title"><input name="csrf" type="hidden" value="secret"></form><table><th>Title</th></table>')
        self.assertEqual(p.forms[0]['fields'][0]['name'],'title');self.assertNotIn('secret',str(p.forms));self.assertEqual(p.headers,['Title'])
if __name__=='__main__':unittest.main()
