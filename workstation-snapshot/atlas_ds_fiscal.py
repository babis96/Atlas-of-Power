"""Read exact annual Eurostat fiscal observations from Atlas catalogue records."""
import hashlib
import re
from urllib.parse import parse_qs, urlsplit

from atlas_ds_contracts import decimal_value


def eurostat_observation(record):
    collection = 'master:eurostat_fiscal'
    if record['collection'] != collection:
        raise ValueError('Unexpected fiscal collection')
    url = urlsplit(record['source'])
    if (url.scheme, url.netloc, url.path) != (
        'https', 'ec.europa.eu', '/eurostat/api/dissemination/statistics/1.0/data/gov_10dd_edpt1'
    ):
        raise ValueError('Unverified Eurostat dataset')
    query = parse_qs(url.query, keep_blank_values=True)
    if any(len(query.get(field, [])) != 1 or not query[field][0]
           for field in ('geo', 'sector', 'na_item', 'unit', 'freq')):
        raise ValueError('Missing or ambiguous fiscal dimensions')
    metric = query['na_item'][0]
    year = record['year']
    if (query['unit'] != ['PC_GDP'] or query['freq'] != ['A'] or type(year) != int
            or record['source_id'] != f'eurostat_fiscal:gov_10dd_edpt1:{metric}:{year}'):
        raise ValueError('Fiscal series or period mismatch')
    detail = record['detail']
    match = re.fullmatch(r'([+-]?[0-9]+(?:\.[0-9]+)?) % GDP · reported_value', detail)
    if not match:
        raise ValueError('Unrecognized reported value or unit')
    return dict(value=decimal_value(match[1]), unit='PC_GDP', year=year, frequency='A',
                metric=metric, geography=query['geo'][0], sector=query['sector'][0],
                collection=collection, source_id=record['source_id'], source=record['source'],
                field='detail', start_char=match.start(1), end_char=match.end(1),
                field_sha256=hashlib.sha256(detail.encode()).hexdigest())
