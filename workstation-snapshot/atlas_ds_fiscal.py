"""Read fiscal observations with their reported units and catalogue anchors."""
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


def seemhn_observation(record):
    collection = 'master:seemhn_fiscal_trade'
    if record['collection'] != collection or record['source'] != (
        'https://www.nbs.rs/en/drugi-nivo-navigacije/publikacije-i-istrazivanja/'
        'seemhn/seemhn-dctf/seemhn-dctf-download/'
    ):
        raise ValueError('Unverified SEEMHN collection or source')
    key = re.fullmatch(r'seemhn_fiscal_trade:(GR[46][A-I]_([AM])):([0-9]{4})(-(0[1-9]|1[0-2]))?',
                       record['source_id'])
    if not key or int(key[3]) != record['year'] or (key[2] == 'M') != bool(key[4]):
        raise ValueError('Invalid SEEMHN period')
    detail = record['detail']
    cell = re.fullmatch(r'(.+?) · (reported_value|numeric_zero|missing_value|qualified_text) · '
                        r'(GR data tables ([AM])![A-Z]{1,3}[1-9][0-9]*)', detail)
    if not cell or cell[4] != key[2]:
        raise ValueError('Invalid SEEMHN status or worksheet locator')
    amount = re.fullmatch(r'(.+?) (in national currency \(thousands\)|1929 +paper drachmas \(thousands\)|'
                          r'LMU drachmas|index|in million inhabitants|% in note-issuing or central bank\x27s total assets)', cell[1])
    if not amount:
        raise ValueError('Unknown SEEMHN unit')
    token, unit = amount.groups()
    value = None
    if cell[2] in ('numeric_zero', 'reported_value'):
        value = decimal_value(token)
        if cell[2] == 'numeric_zero' and value != 0:
            raise ValueError('Inconsistent numeric zero')
    elif not token.startswith('αρχική ένδειξη: '):
        raise ValueError('Missing original SEEMHN annotation')
    return dict(value=value, reported_text=token, status=cell[2], unit=unit,
                year=record['year'], frequency=key[2], period=key[3]+(key[4] or ''),
                metric=key[1], worksheet_cell=cell[3], collection=collection,
                source_id=record['source_id'], source=record['source'], field='detail',
                start_char=0, end_char=len(token), field_sha256=hashlib.sha256(detail.encode()).hexdigest())
