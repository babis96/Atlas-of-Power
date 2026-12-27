"""Build a source-local, dated view of Greek political economy from Atlas files.

The database and source files are never modified. The generated view is for
the static dashboard. Network access is not required.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlparse

DOCS = Path('docs')
OUT = DOCS / 'greek-capital'
LEGACY = (
    'banking-development-history', 'development-finance-history',
    'historical-finance-maritime-links', 'bank-athens-identity-history',
    'electricity-consolidation-history', 'industry-infrastructure-history',
    'chambers-industry-history', 'shipping-company-history',
    'public-institutions-history', 'historical-industrial-plants',
)
KINDS = {
    'found': 'Ίδρυση', 'listing': 'Εισαγωγή στο χρηματιστήριο',
    'finance': 'Χρηματοδότηση', 'measurement': 'Μέτρηση', 'expansion': 'Επέκταση',
    'agreement': 'Συμφωνία', 'institutional': 'Θεσμική μεταβολή',
    'group': 'Ένταξη σε όμιλο', 'state_control': 'Κρατικός έλεγχος',
    'privatisation': 'Ιδιωτικοποίηση', 'administer': 'Διαχείριση',
    'succession': 'Διαδοχή φορέα', 'merger': 'Συγχώνευση', 'rename': 'Μετονομασία',
    'acquisition': 'Εξαγορά', 'transfer': 'Μεταβίβαση', 'participation': 'Συμμετοχή',
    'recapitalisation': 'Ανακεφαλαιοποίηση', 'capital_increase': 'Αύξηση κεφαλαίου',
    'reorganisation': 'Αναδιοργάνωση', 'resolution': 'Εξυγίανση',
    'commitment': 'Δέσμευση', 'programme': 'Πρόγραμμα χρηματοδότησης',
    'supervision': 'Εποπτεία', 'offer': 'Προσφορά', 'divestment': 'Αποεπένδυση',
    'shareholding': 'Μετοχική συμμετοχή', 'voting_rights': 'Δικαιώματα ψήφου',
    'consortium': 'Μέλος κοινοπραξίας', 'office': 'Δημόσιος ή συλλογικός ρόλος',
    'other': 'Λοιπό',
}
LEGACY_KINDS = {
    'merged_into': 'merger', 'merged_with': 'merger', 'absorbed_by': 'merger',
    'replaced_by': 'succession', 'succeeded_by': 'succession', 'renamed_to': 'rename',
    'acquired': 'acquisition', 'reported_subsidiary': 'participation',
    'reported_financial_support': 'finance', 'reported_support': 'finance',
    'provided_funds_and_staff': 'finance', 'founding_agreement_party_for': 'agreement',
    'supported_special_programmes_of': 'finance', 'established': 'found',
    'managed_loans_granted_by': 'administer', 'collected_payments_on_loans_granted_by': 'administer',
    'signed_acquisition_agreement_with': 'agreement', 'decided_to_acquire_share_of': 'acquisition',
    'assets_liabilities_and_network_transferred_to': 'transfer',
}
LEGACY_RECORD_KINDS = {
    'establishment': 'found', 'formal_establishment': 'found',
    'marine_insurance_establishment': 'found', 'start_operations': 'expansion',
    'rename': 'rename', 'legal_framework': 'institutional',
    'exclusive_electricity_franchise': 'institutional', 'bond_issue': 'finance',
    'acquisition_agreement': 'agreement', 'acquisition_decision': 'agreement',
    'census': 'measurement', 'survey': 'measurement', 'municipalization': 'institutional',
}
# Reviewed source-local identifiers. Similar names alone never establish identity.
# The two historical Banks of Athens deliberately remain distinct.
LEGACY_LINKS = {
    'banking-development-history': {
        'tco': 'tco', 'clc': 'clc', 'edfo': 'edfo', 'idc': 'idc', 'etba': 'etba',
        'piraeus-bank': 'piraeus', 'chios-bank': 'chios', 'agricultural-bank': 'ate',
        'geniki-bank': 'geniki', 'greek-government': 'state', 'bank-of-greece': 'bog',
        'american-mission': 'am',
    },
    'development-finance-history': {
        'piraeus-bank': 'piraeus', 'chios-bank': 'chios', 'ate': 'ate',
        'geniki': 'geniki', 'otp': 'tco', 'ked': 'clc', 'ochoa': 'edfo',
        'ova': 'idc', 'etva': 'etba',
    },
    'historical-finance-maritime-links': {
        'nbg': 'nbg', 'state': 'state', 'canal-original': 'canal',
        'canal-new': 'new_canal', 'bog': 'bog',
    },
    'bank-athens-identity-history': {'nbg': 'nbg', 'eurobank': 'euro', 'bank-athens-1924': 'athens'},
    'electricity-consolidation-history': {
        'ppc-exclusive': 'ppc', 'ppc-acquisition-start': 'ppc', 'ppc-bond': 'ppc',
        'ppc-heap-agreement': 'ppc', 'ppc-interconnection': 'ppc',
        'liptol-acquisition-decision': 'ppc', 'ΔΕΗ': 'ppc',
        'Ηλεκτρική Εταιρεία Αθηνών–Πειραιώς': 'heapp', 'ΛΙΠΤΟΛ Α.Ε.': 'liptol',
    },
    'chambers-industry-history': {
        'sev-origin': 'sev', 'sev-periodical': 'sev', 'sev-rename': 'sev',
        'sev-premises': 'sev', 'sev-assembly': 'sev', 'sev-bulletin': 'sev',
    },
}
SOURCE_TOPICS = {
    'nbg': 'banking', 'alpha': 'banking', 'euro': 'banking', 'piraeus': 'banking',
    'bog': 'central_bank', 'ate2012': 'resolution', 'eu_alpha': 'resolution',
    'piop': 'development', 'ec': 'external_finance', 'hradf': 'infrastructure',
    'h2015': 'ownership', 'h2017': 'ownership', 'h2019': 'ownership',
    'h2021': 'ownership', 'h2023': 'ownership',
    'sev': 'associations', 'ppc': 'energy', 'olp': 'infrastructure',
    'thpa': 'infrastructure', 'growth': 'state', 'bog_history': 'central_bank',
    'zolotas': 'central_bank', 'pm': 'state',
    'bog_book': 'central_bank', 'ugs': 'shipping', 'ugs_pres': 'shipping',
}
LEGACY_TOPICS = {
    'banking-development-history': 'development', 'development-finance-history': 'development',
    'historical-finance-maritime-links': 'shipping', 'bank-athens-identity-history': 'banking',
    'electricity-consolidation-history': 'energy', 'industry-infrastructure-history': 'industry',
    'chambers-industry-history': 'associations', 'shipping-company-history': 'shipping',
    'public-institutions-history': 'state', 'historical-industrial-plants': 'industry',
}
TOPICS = {
    'banking': 'Τράπεζες', 'central_bank': 'Κεντρική τράπεζα', 'development': 'Αναπτυξιακή πίστη',
    'ownership': 'Μετοχική συμμετοχή', 'resolution': 'Εξυγίανση και ενισχύσεις',
    'external_finance': 'Διεθνής χρηματοδότηση', 'infrastructure': 'Υποδομές',
    'shipping': 'Ναυτιλία', 'energy': 'Ενέργεια', 'industry': 'Βιομηχανία',
    'associations': 'Επιμελητήρια και σύνδεσμοι', 'state': 'Δημόσιοι θεσμοί',
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def valid_url(value):
    return isinstance(value, str) and urlparse(value).scheme == 'https' and bool(urlparse(value).netloc)


def canonical_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def build(docs=DOCS):
    root = docs / 'greek-capital'
    seed, holdings = read(root / 'seed.json'), read(root / 'holdings.json')
    roles = read(root / 'roles.json')
    cases = read(root / 'cases.json')
    sources = dict(seed['sources'])
    nodes = {'seed:' + k: v for k, v in seed['entities'].items()}
    events, shares, hashes, rejected = [], [], {}, []
    for path in [root / 'seed.json', root / 'holdings.json', root / 'roles.json', root / 'cases.json'] + [docs / (x + '.json') for x in LEGACY]:
        hashes[str(path.relative_to(docs))] = digest(path.read_bytes())

    def add_event(ident, year, end, subject, kind, target, detail, source, locator, origin, raw_kind=None, topic=None):
        if subject not in nodes or (target is not None and target not in nodes):
            raise ValueError(f'{ident}: unresolved endpoint')
        if source not in sources or not valid_url(sources[source]['url']):
            raise ValueError(f'{ident}: missing source')
        if year is not None and (not isinstance(year, int) or not 1821 <= year <= 2100):
            raise ValueError(f'{ident}: invalid start')
        if end is not None and (not isinstance(end, int) or year is None or end < year):
            raise ValueError(f'{ident}: invalid end')
        events.append(dict(id=ident, year=year, end=end, subject=subject, kind=kind,
                           target=target, detail=detail, source=source, locator=locator,
                           origin=origin, raw_kind=raw_kind, topic=topic or SOURCE_TOPICS.get(source, 'banking')))

    for i, row in enumerate(seed['events']):
        year, subject, kind, target, detail, source, locator, *end = row
        if kind not in KINDS or len(end) > 1:
            raise ValueError('invalid seed event')
        add_event(f'seed:{i}', year, end[0] if end else None, 'seed:' + subject, kind,
                  'seed:' + target if target else None, detail, source, locator, 'selected')

    for i, row in enumerate(roles['rows']):
        start, end, person, institution, title, source, locator = row
        if person not in roles['people']:
            raise ValueError('unknown role holder')
        ident = 'person:' + person
        nodes[ident] = roles['people'][person]
        topic = {'sev': 'associations', 'ugs': 'shipping', 'state': 'state',
                 'pm_office': 'state', 'ecb': 'central_bank'}.get(institution, 'central_bank')
        add_event(f'role:{i}', start, end, ident, 'office', 'seed:' + institution,
                  title + ' · ' + locator, source, locator, 'selected', topic=topic)
        if end is None:
            events[-1]['end_unknown'] = True

    for i, row in enumerate(roles.get('links', [])):
        start, end, person, kind, target, detail, source, locator = row
        if person not in roles['people'] or kind not in KINDS:
            raise ValueError('invalid biographical link')
        topic = 'state' if target in ('parliament', 'supply_ministry', 'liberals1910') else 'shipping'
        add_event(f'role-link:{i}', start, end, 'person:' + person, kind, 'seed:' + target,
                  detail, source, locator, 'selected', topic=topic)

    for name in LEGACY:
        filename = name + '.json'
        data = read(docs / filename)
        local = {}

        def node(key, label=None):
            key = str(key)
            linked = LEGACY_LINKS.get(name, {}).get(key)
            if linked is not None:
                ident = 'seed:' + linked
                if ident not in nodes:
                    raise ValueError(f'{name}: unknown reviewed entity {linked}')
                local.setdefault(key, ident)
                return ident
            ident = 'legacy:' + name + ':' + digest(key.encode())[:20]
            local.setdefault(key, ident)
            if label is not None or ident not in nodes:
                nodes[ident] = str(label or key)
            return ident

        for section in ('organizations', 'records', 'events'):
            for item in data.get(section, []):
                if isinstance(item, dict) and 'id' in item:
                    node(item['id'], item.get('label') or item.get('name') or item.get('organization'))

        def endpoint(key):
            return local.get(str(key)) or node(key)

        def resolve(item):
            refs = item.get('source_refs')
            if refs is None:
                refs = [item.get('source')] if item.get('source') else []
            urls = []
            for ref in refs:
                url = data.get('sources', {}).get(ref, ref)
                if isinstance(url, dict):
                    url = url.get('url')
                if valid_url(url):
                    urls.append(url)
            if len(urls) != len(refs) or not urls:
                return None
            # Keep all cited sources visible in the registry and on the event.
            ids = []
            for url in dict.fromkeys(urls):
                sid = 'legacy-source:' + digest(url.encode())[:20]
                sources.setdefault(sid, dict(label='Πηγή ευρετηρίου · ' + urlparse(url).netloc,
                                             url=url, type='inherited'))
                ids.append(sid)
            return ids

        for section in ('records', 'events', 'relations'):
            for i, item in enumerate(data.get(section, [])):
                if not isinstance(item, dict):
                    continue
                locator = f'{filename}#/{section}/{i}'
                refs = resolve(item)
                if not refs:
                    rejected.append(dict(locator=locator, reason='missing_or_invalid_source'))
                    continue
                year = item.get('year', item.get('start'))
                end = item.get('end')
                if year is not None and (not isinstance(year, int) or not 1821 <= year <= 2100):
                    rejected.append(dict(locator=locator, reason='invalid_year'))
                    continue
                if end is not None and (not isinstance(end, int) or year is None or end < year):
                    rejected.append(dict(locator=locator, reason='invalid_end'))
                    continue
                if section == 'relations':
                    if not item.get('subject') or not item.get('object'):
                        rejected.append(dict(locator=locator, reason='missing_endpoint'))
                        continue
                    subject, target = endpoint(item['subject']), endpoint(item['object'])
                    raw_kind = item.get('predicate', '')
                    kind = LEGACY_KINDS.get(raw_kind, 'other')
                    detail = item.get('note') or raw_kind.replace('_', ' ')
                else:
                    label = item.get('organization') or item.get('name') or item.get('label') or item.get('id')
                    if not label:
                        rejected.append(dict(locator=locator, reason='missing_label'))
                        continue
                    subject = endpoint(item.get('id') or label)
                    target = None
                    raw_kind = item.get('kind') or item.get('event') or ''
                    kind = LEGACY_RECORD_KINDS.get(raw_kind, 'other')
                    detail = item.get('event') or item.get('note') or str(raw_kind)
                ident = f'legacy:{name}:{section}:{i}'
                add_event(ident, year, end, subject, kind, target, detail, refs[0], locator, 'inherited',
                          raw_kind, LEGACY_TOPICS[name])
                events[-1]['additional_sources'] = refs[1:]
                if item.get('not_before') is not None:
                    events[-1]['not_before'] = item['not_before']

    seen = set()
    for year, group, label, percent, source in holdings['rows']:
        if (year, group) in seen or group not in holdings['groups'] or source not in sources:
            raise ValueError('invalid holding key or source')
        if percent is not None and (isinstance(percent, bool) or not isinstance(percent, (float, int))
                                    or not 0 <= percent <= 100):
            raise ValueError('invalid holding percentage')
        seen.add((year, group))
        linked = holdings.get('entity_links', {}).get(group, {}).get(label)
        if linked is not None:
            target = 'seed:' + linked
            if target not in nodes:
                raise ValueError('unknown reviewed holding entity')
        else:
            target = 'holding:' + group + ':' + digest(label.encode())[:16]
            nodes[target] = label
        shares.append(dict(year=year, group=group, label=label, percent=percent, source=source,
                           target=target, status='reported_dash' if percent is None else 'reported'))
        if percent is not None:
            add_event(f'holding:{year}:{group}', year, None, 'seed:hfsf', 'shareholding', target,
                      f'Μετοχική συμμετοχή ΤΧΣ στις 31/12/{year}: {percent:.2f}%.',
                      source, 'HFSF percentage participation / 31 December', 'holding')
            events[-1]['percent'] = percent

    if len({event['id'] for event in events}) != len(events):
        raise ValueError('duplicate event id')
    event_ids = {event['id'] for event in events}
    if len({case['id'] for case in cases}) != len(cases):
        raise ValueError('duplicate case id')
    for case in cases:
        if not case['evidence'] or any(ref not in event_ids for ref in case['evidence']):
            raise ValueError('case references an unknown event: ' + case['id'])
    if any(not valid_url(source['url']) for source in sources.values()):
        raise ValueError('invalid source URL')
    return dict(schema=1, sources=sources, nodes=nodes, kinds=KINDS, topics=TOPICS,
                events=events, cases=cases, holdings=shares, holding_groups=holdings['groups'],
                holdings_note=holdings['note'], source_hashes=hashes, rejected=rejected,
                note='Οι συνδέσεις είναι τεκμηριωμένες δηλώσεις πηγών. Δεν συνάγεται έλεγχος ή συντονισμός από κοινή παρουσία.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail if generated view differs')
    args = parser.parse_args()
    raw = canonical_bytes(build())
    target = OUT / 'view.json'
    if args.check:
        if not target.exists() or target.read_bytes() != raw:
            raise SystemExit('view.json is out of date; run python greek_capital.py')
    else:
        temporary = target.with_suffix('.tmp')
        temporary.write_bytes(raw)
        os.replace(temporary, target)
    view = json.loads(raw)
    print(f"Atlas capital: {len(view['events'])} entries, {len(view['holdings'])} holding observations, "
          f"{len(view['rejected'])} source rows requiring review")


if __name__ == '__main__':
    main()
