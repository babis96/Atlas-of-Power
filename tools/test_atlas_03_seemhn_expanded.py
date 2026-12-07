#!/usr/bin/env python3
"""Independent workbook coverage and cell QA for the expanded historical snapshot."""
import argparse,calendar,hashlib,json,math,re
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook
def check(workbook,expanded,prior):
    d=json.loads(expanded.read_text());old=json.loads(prior.read_text())
    w=load_workbook(workbook,data_only=False,keep_links=False)
    assert hashlib.sha256(workbook.read_bytes()).hexdigest()==d['acquisition']['workbook_sha256']
    assert len(d['series'])==123 and d['index_codes']==100 and not d['unmapped']
    assert set(d['excluded_existing'])=={s['indicator'] for s in old['series']}
    assert not ({s['indicator'] for s in old['series']} & {s['indicator'] for s in d['series']})
    seen=set();counts=Counter()
    for s in d['series']:
        ws=w[s['source_sheet']];idx=w['GR index table']
        assert idx.cell(s['index_row'],5).value.strip()==s['index_code']
        assert ws.cell(4,s['source_column']).value.strip()==s['original_code']
        assert s['unit'] and s['rights'] and s['source']
        for x in s['observations']:
            c=ws[x['source_cell']];key=(ws.title,c.coordinate)
            assert key not in seen;seen.add(key)
            assert c.column==s['source_column'] and c.value==x['raw'] and c.number_format==x['format']
            if type(c.value) in (int,float):assert x['value']==c.value and math.isfinite(x['value'])
            elif c.value is None:assert x['value'] is None and x['state']=='blank_cell'
            elif c.value.strip() in ('.','..'):assert x['value'] is None and x['state']=={'.':'missing_value','..':'not_applicable_or_not_calculated'}[c.value.strip()]
            elif c.value.strip() in ('-','0.0'):assert x['value']==0
            elif c.data_type!='f':assert x['value'] is None
            if s['frequency']=='monthly':
                assert ws[x['source_month_cell']].value==x['raw_month']
                if x['date_basis'].startswith('sequence_inferred'):
                    assert s['indicator'].startswith('GR7') and 77<=c.row<=139
                    assert x['year']==(1944 if c.row<=79 else 1945+(c.row-80)//12)
                if re.fullmatch(r'\d{4}-\d{2}',x['period']):
                    assert calendar.month_name[int(x['period'][-2:])].lower()==x['raw_month'].strip().lower()
            assert ws[x['source_date_cell']].value==x['raw_date']
            counts[x['state']]+=1
    assert len(seen)==18289 and counts==Counter(d['counts']['states'])
    assert d['counts']['non_null']==15534
    assert sum(x['date_basis'].startswith('sequence_inferred') for s in d['series'] for x in s['observations'])==315
    # Every numeric source cell in expanded coded columns must be represented.
    for s in d['series']:
        ws=w[s['source_sheet']]
        for r in range(5,ws.max_row+1):
            c=ws.cell(r,s['source_column'])
            if type(c.value) in (int,float):assert (ws.title,c.coordinate) in seen,(s['indicator'],c.coordinate)
    print(json.dumps({'status':'PASS','rows':len(seen),'states':dict(counts),'series':len(d['series'])}))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('workbook','expanded','prior'):p.add_argument('--'+n,required=True,type=Path)
    a=p.parse_args();check(a.workbook,a.expanded,a.prior)
