"""Resolve field bindings against the Workstation precheck and route receipts."""
import argparse
import json
from pathlib import Path

# Only bind fields whose semantics can be preserved by a read adapter.
FIELDS = {
    'knowledge': {
        'entity': {'canonical.id':'id','canonical.label':'label','canonical.kind':'kind'},
        'entity_origin': {'source_entity.namespace':'namespace','source_entity.external_id':'external_id','source_entity.canonical_id':'entity_id'},
        'alias': {'alias.canonical_id':'entity_id','alias.form':'label','alias.language':'lang'},
        'claim': {'claim.id':'id','claim.subject':'subject','claim.predicate':'predicate','claim.object':'object','claim.literal':'literal','claim.polarity':'polarity'},
        'assessment': {'assessment.claim_id':'claim_id','assessment.knowledge_time':'recorded','assessment.state':'status'},
        'source': {f'source.{field}':field for field in ('id','origin','label')},
        'evidence': {f'evidence.{field}':field for field in ('claim_id','source_id','locator')},
        'import_record': {f'import_record.{field}':field for field in
                          ('claim_id','dataset','collection','pk','record_id','raw','url','record_kind','locator')},
        'event': {f'event.{field}':field for field in ('id','kind','year','claim_id')},
        'money': {f'money.{field}':field for field in ('event_id','measure','amount_minor','currency','basis','claim_id')},
        'participant': {'participant.entity':'entity_id','participant.event':'event_id','participant.role':'role','participant.claim':'claim_id'},
        'observation': {'observation.entity':'entity_id','observation.metric':'metric','observation.valid_year':'year','observation.minor_units':'value_minor','observation.currency':'currency','observation.perimeter':'perimeter','observation.basis':'accounting_basis'},
        'relation': {f'relation.{field}':field for field in ('id','claim_id','start_min','start_max','end_min','end_max')},
    },
    'ownership': {'interest': {'interest.relation_id':'id','interest.kind':'kind',
                               'interest.basis':'basis','interest.basis_points':'bps'}},
    'mentions': {'mention_hit': {'mention.legacy_key':'name_key','mention.source_record_pk':'pk','mention.channel':'channel','mention.excerpt':'excerpt'}},
    'review': {'identity_review': {f'identity_review.{key}':key for key in ('seq','a','b','recorded','decision','rationale')}},
    'anchor': {'pdf_page': {'page.source_sha256':'sha256','page.physical_page':'page','page.text':'body','page.text_sha256':'body_hash','page.image_sha256':'png_hash','page.geometry':'geometry'}},
}
UNRESOLVED = {
    'mention.exact_span':'A legacy excerpt does not specify a start/end in immutable source text.',
    'canonical.world':'The entity table alone does not establish historical/synthetic isolation.',
    'source_unit.origin_group':'Equal content hashes cannot establish independent provenance.',
    'observation.unit_scale':'Metric-specific scale metadata is required to interpret minor units.',
    'alias.valid_interval':'No interval is recorded on the alias row.',
    'review_queue.lease':'An identity_review ledger sequence does not represent a queue lease.',
}


def bind(inventory,routes,live):
    databases=inventory['databases']
    selected={r['path'].split('/')[-1]:r['databases'] for r in routes['requests'] if r['status']==200}
    if live['checks']['anchor']['passed']:
        selected['anchor']=live['checks']['anchor']['databases']
    rows={}
    unresolved=dict(UNRESOLVED)
    for provider,tables in FIELDS.items():
        candidates=selected.get(provider,[])
        for table,bindings in tables.items():
            matches=[(path,db) for path,db in databases.items() if Path(path).name in candidates and table in db['tables']]
            for field,column in bindings.items():
                if len(matches)!=1:
                    unresolved[field]='Missing or ambiguous provider table'
                    continue
                path,db=matches[0]
                columns={r[1]:r for r in db['tables'][table]['columns']}
                if column not in columns:
                    unresolved[field]='Column missing in the observed schema'
                    continue
                rows[field]=dict(database=path,table=table,column=column,declared_type=columns[column][2],
                                 schema_sha256=db['schema_sha256'])
    return dict(bindings=rows,unresolved=unresolved)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('receipt_dir',type=Path)
    folder=args.parse_args().receipt_dir
    report=bind(*(json.loads((folder/name).read_bytes()) for name in
                  ('precheck.json','routes.json','live-source-routes.json')))
    (folder/'field-bindings.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(len(report['bindings']),'bindings;',len(report['unresolved']),'unresolved fields')
