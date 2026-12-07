#!/usr/bin/env python3
"""Offline review of every remaining Clio series; no external access.
Publisher variables are recorded as short factual unit labels, not copied prose.
Old-edition rights and current DataCite rights are intentionally separate."""
import argparse,hashlib,json,math,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
DONE={'UEALPE','HOPFWK','VQDCQU','BFYMIJ'}
MINERALS={'SPBP7D','GI7D06','LKWIXZ','RA3SLU','ZGRJQY','OX6FCP','RV5NJG','EXA3CI'}
UNITS={'SPBP7D':'thousand metric tons','GI7D06':'thousand metric tons','LKWIXZ':'metric tons (publisher label; scale needs primary comparison)','RA3SLU':'thousand metric tons','ZGRJQY':'thousand metric tons','OX6FCP':'metric tons','RV5NJG':'thousand metric tons','EXA3CI':'metric tons (publisher label; scale needs primary comparison)','YXFPRL':'percent of GDP','SO62N5':'cattle per capita','LZ0Y36':'share of population (0–1)'}
OLD_CC0={'LZ0Y36':{'version':'1.0','url':'https://datasets.iisg.amsterdam/dataset.xhtml%3Bjsessionid%3D628012136ca8b69429973c750c77?fileAccess=Public&fileSortField=name&fileSortOrder=desc&fileTag=&persistentId=hdl%3A10622%2FLZ0Y36&q=&version=','evidence':'Indexed original IISH record explicitly says CC0 1.0; handle and V1 match original compact citation'}}
class Plain(HTMLParser):
    def __init__(self):super().__init__();self.text=[]
    def handle_data(self,d):
        if d.strip():self.text.append(d.strip())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def main():
    a=argparse.ArgumentParser();a.add_argument('base',type=Path);a.add_argument('out',type=Path);args=a.parse_args()
    base=args.base;report=load(base/'bulk/report.json');country=load(base/'cells/cells.json')
    wide=country['Data Clio Infra Format'];long=country['Data Long Format'];result=[]
    for key,rec in report.items():
        if key in DONE:continue
        f=base/'bulk'/(key+'.xlsx');assert sha(f)==rec['compact_sha256']
        page=base/'bulk'/(key+'-page.html');assert sha(page)==rec['page_sha256']
        parser=Plain();parser.feed(page.read_text(errors='replace'));text=' '.join(parser.text)
        if key in MINERALS:
            phrase=UNITS[key].split(' (')[0]
            assert phrase in text,(key,phrase)
        wb=load_workbook(f,read_only=True,data_only=True)
        for ws in wb:ws.reset_dimensions()
        rows=list(wb['Data Clio Infra Format'].values);h=rows[0];rr=[(i,r) for i,r in enumerate(rows[1:],2) if r[0]==300 and r[1]=='Greece'];assert len(rr)==1
        ri,row=rr[0];vals={}
        for i,(y,v) in enumerate(zip(h,row)):
            if i>=2 and y is not None and 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v):vals[int(y)]=(get_column_letter(i+1)+str(ri),v)
        cl={}
        for r in wb['Data Long Format'].values:
            if len(r)>=4 and r[0]==300 and r[1]=='Greece' and isinstance(r[2],(int,float)) and 1821<=r[2]<=1959 and isinstance(r[3],(int,float)):
                assert int(r[2]) not in cl;cl[int(r[2])]=r[3]
        cit=[r[1] for r in wb['Metadata'].values if len(r)>1 and r[0]=='Text Citation'];assert len(cit)==1 and rec['handle'] in cit[0]
        wb.close()
        ag=[r for r in wide[1:] if r[0]==300 and r[2]==rec['name']];assert len(ag)==1
        ag={int(y):v for y,v in zip(wide[0][3:],ag[0][3:]) if 1821<=int(y)<=1959 and isinstance(v,(int,float)) and math.isfinite(v)}
        al={int(r[-2]):r[-1] for r in long[1:] if r[0]==300 and r[2]==rec['name'] and isinstance(r[-2],(int,float)) and 1821<=r[-2]<=1959 and isinstance(r[-1],(int,float))}
        assert len(vals)==rec['expected_rows'] and vals.keys()==cl.keys()==ag.keys()==al.keys()
        assert all(all(math.isclose(v,w,rel_tol=1e-6,abs_tol=1e-9) for w in (cl[y],ag[y],al[y])) for y,(cell,v) in vals.items())
        # Independent direct XML reading, without openpyxl numerical interpretation.
        with zipfile.ZipFile(f) as z:
            root=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
            raw={c.attrib['r']:c.find('{*}v').text for c in root.findall('.//{*}sheetData/{*}row/{*}c') if c.find('{*}v') is not None}
        assert all(float(raw[cell])==v for cell,v in vals.values())
        meta=None
        if rec.get('metadata_sha256'):
            mf=base/'bulk'/(key+'-datacite.json');assert sha(mf)==rec['metadata_sha256']
            if len(rec.get('matches',[]))==1:
                m=rec['matches'][0];meta={'doi':m['doi'],'version':m['version'],'cc0':any(x.get('rightsIdentifier')=='cc0-1.0' for x in m['rightsList']),'sha256':rec['metadata_sha256']}
        nums=[v for cell,v in vals.values()];zero=sum(v==0 for v in nums)
        risks=[]
        if zero:risks.append('raw zero not evidence of absence; source meaning unresolved')
        if key in MINERALS:risks.append('BGS primary statistics may carry third-party reuse constraints; review original source and attribution')
        if key in {'LKWIXZ','EXA3CI'}:risks.append('publisher unit label needs primary scale check')
        if key not in OLD_CC0:risks.append('exact original IISH version license not verified')
        if key not in UNITS:risks.append('unit definition and scaling not yet independently reviewed')
        result.append({'key':key,'name':rec['name'],'handle':rec['handle'],'rows':len(vals),'zeros':zero,'negative':sum(v<0 for v in nums),'positive':sum(v>0 for v in nums),'first_year':min(vals),'last_year':max(vals),'minimum':min(nums),'maximum':max(nums),'publisher_unit_review':UNITS.get(key),'current_metadata':meta,'original_license':OLD_CC0.get(key),'source':rec['compact_url'],'source_sha256':rec['compact_sha256'],'page':rec['page'],'risks':risks,'publication_state':'reviewed_for_urbanization_import' if key=='LZ0Y36' else 'staged_not_searchable'})
    assert len(result)==63 and sum(x['rows'] for x in result)==3799
    mineral=[x for x in result if x['key'] in MINERALS]
    assert len(mineral)==8 and sum(x['rows'] for x in mineral)==971 and sum(x['zeros'] for x in mineral)==692
    assert sum(x['rows'] for x in result if x['current_metadata'] and x['current_metadata']['cc0'])==3096
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps({'schema':1,'bulk_artifact':16045221844,'country_artifact':16041669909,'source_terms':'https://www.bgs.ac.uk/mineralsuk/statistics/world-mineral-statistics/bgs-mineral-statistics-terms-and-conditions-ipr/','series':result},ensure_ascii=False,indent=2,allow_nan=False))
    print('TB016_AUDIT',json.dumps({'series':len(result),'cells':sum(x['rows'] for x in result),'mineral_rows':sum(x['rows'] for x in mineral),'mineral_zeros':sum(x['zeros'] for x in mineral),'cc0_candidate_rows':3096,'original_license_reviewed':sum(bool(x['original_license']) for x in result),'mineral':mineral},ensure_ascii=False))
if __name__=='__main__':main()
