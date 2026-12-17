"""Compare the pinned TB064 SQL schema with the database selected by the knowledge provider."""
import argparse
from contextlib import closing
import hashlib
import json
import re
from pathlib import Path
import sqlite3
import zipfile

PIN='6c34cd28f79173c6bb27047324e6386db3265942255af04e42fee160708541a2'


def definition_status(expected, actual):
    if actual is None:
        return 'missing'
    if actual == expected:
        return 'identical'
    # Ignore layout only at unambiguous DDL delimiters. Preserve quoted
    # defaults/identifiers verbatim and defer comments to manual review.
    pattern = r"""'(?:''|[^'])*'|"(?:""|[^"])*"|`(?:``|[^`])*`|\[[^\]]*\]|[ \r\n\t]*([(),])[ \r\n\t]*"""
    def layout(sql):
        return re.sub(pattern, lambda m: m.group(1) or m.group(), sql)
    if all('--' not in sql and '/*' not in sql for sql in (expected, actual)):
        if layout(expected) == layout(actual):
            return 'layout_only'
    return 'requires_review'


def compare(archive,folder):
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=PIN:
            raise ValueError('TB064 archive mismatch')
    with zipfile.ZipFile(archive) as z:
        sql=z.read('atlas_ontology_tb064/schema.sql').decode()
    inventories=json.loads((folder/'precheck.json').read_bytes())['databases']
    names=json.loads((folder/'live-source-routes.json').read_bytes())['checks']['profile']['databases']
    provider,=[(path,db) for path,db in inventories.items() if Path(path).name in names and 'claim' in db['tables']]
    path,db=provider
    runtime_ddl={(kind,name):ddl for kind,name,_,ddl in db['ddl']}
    fields={}
    objects={}
    with closing(sqlite3.connect(':memory:')) as reference:
        reference.executescript(sql)
        for kind,name,ddl in reference.execute("SELECT type,name,sql FROM sqlite_schema WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%'"):
            actual=runtime_ddl.get((kind,name))
            objects[name]={'kind':kind,'definition':definition_status(ddl, actual)}
            if kind=='table':
                actual_cols={col[1]:col for col in db['tables'].get(name,{}).get('columns',[])}
                for col in reference.execute('SELECT * FROM pragma_table_xinfo(?)',(name,)):
                    other=actual_cols.get(col[1])
                    fields[f'{name}.{col[1]}']='missing' if other is None else 'identical' if list(col)==other else 'requires_review'
    return dict(reference_sha256=PIN,provider=path,provider_schema_sha256=db['schema_sha256'],objects=objects,fields=fields)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('archive',type=Path)
    args.add_argument('receipt_dir',type=Path)
    ns=args.parse_args()
    result=compare(ns.archive,ns.receipt_dir)
    (ns.receipt_dir/'tb064-crosswalk.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    from collections import Counter
    print(Counter(result['fields'].values()),Counter(x['definition'] for x in result['objects'].values()))
