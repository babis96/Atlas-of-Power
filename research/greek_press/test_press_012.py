import pathlib,tempfile,unittest,zipfile
from decode_parliament_012 import inspect
from regional_012 import Links
class Tests(unittest.TestCase):
    def test_shared(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'x.xlsx'
            ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('xl/sharedStrings.xml',f'<sst xmlns="{ns}"><si><t>Title</t></si><si><r><t>News</t></r><r><t>paper</t></r></si></sst>')
                z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="{ns}"><sheetData><row><c r="A1" t="s"><v>0</v></c></row><row><c r="A2" t="s"><v>1</v></c><c r="B2"><v>7</v></c></row></sheetData></worksheet>')
            r=inspect(p,pathlib.Path(d)/'s.sqlite');self.assertEqual(r['shared_strings'],2);self.assertEqual(r['decoded_total_rows'],2);self.assertEqual(r['sheets'][0]['first_row_headers'],{'A':'Title'});self.assertEqual(r['sheets'][0]['column_nonempty_counts'],{'A':2,'B':1})
    def test_links(self):
        p=Links();p.feed('<a href="/iiif/manifest.json">View</a><div class="pagination"></div><input name="page">')
        self.assertEqual(p.links,['/iiif/manifest.json']);self.assertEqual(len(p.pages),1);self.assertEqual(p.fields[0]['name'],'page')
if __name__=='__main__':unittest.main()
