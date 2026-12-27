"""Refresh or validate the attributed, unfilled Greece capital indicator snapshot.

Run from the repository root. Network access occurs only with --refresh.
"""
import argparse
import concurrent.futures
import datetime as dt
import json
import math
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

OUTPUT = Path('docs/greek-capital/indicators.json')
TERMS = 'https://www.worldbank.org/ext/en/legal/terms-conditions/datasets'
CC = 'https://creativecommons.org/licenses/by/4.0/'
GROUPS = {
    'banking': [
        ('FD.AST.PRVT.GD.ZS', 'Τραπεζική πίστη προς τον ιδιωτικό τομέα / ΑΕΠ'),
        ('FS.AST.PRVT.GD.ZS', 'Πίστη προς τον ιδιωτικό τομέα / ΑΕΠ'),
        ('FB.AST.NPER.ZS', 'Μη εξυπηρετούμενα δάνεια / ακαθάριστα δάνεια'),
        ('FB.BNK.CAPA.ZS', 'Κεφάλαιο τραπεζών / ενεργητικό'),
        ('FB.CBK.BRCH.P5', 'Υποκαταστήματα τραπεζών ανά 100.000 ενήλικες'),
        ('FM.LBL.BMNY.GD.ZS', 'Ευρεία νομισματική κυκλοφορία / ΑΕΠ'),
        ('FR.INR.LEND', 'Επιτόκιο δανεισμού'), ('FR.INR.DPST', 'Επιτόκιο καταθέσεων'),
        ('FR.INR.LNDP', 'Διαφορά επιτοκίων δανείων και καταθέσεων'),
    ],
    'markets': [
        ('CM.MKT.LCAP.GD.ZS', 'Κεφαλαιοποίηση εισηγμένων εγχώριων εταιρειών / ΑΕΠ'),
        ('CM.MKT.TRAD.GD.ZS', 'Αξία συναλλαγών μετοχών / ΑΕΠ'),
        ('CM.MKT.TRNR', 'Κυκλοφοριακή ταχύτητα εγχώριων μετοχών'),
        ('CM.MKT.LDOM.NO', 'Εισηγμένες εγχώριες εταιρείες'),
    ],
    'investment': [
        ('NE.GDI.TOTL.ZS', 'Ακαθάριστος σχηματισμός κεφαλαίου / ΑΕΠ'),
        ('NE.GDI.FTOT.ZS', 'Ακαθάριστος σχηματισμός παγίου κεφαλαίου / ΑΕΠ'),
        ('NE.GDI.TOTL.CD', 'Ακαθάριστος σχηματισμός κεφαλαίου σε τρέχοντα USD'),
        ('NE.GDI.FTOT.CD', 'Σχηματισμός παγίου κεφαλαίου σε τρέχοντα USD'),
        ('NY.GDS.TOTL.ZS', 'Ακαθάριστη εγχώρια αποταμίευση / ΑΕΠ'),
        ('NY.GNS.ICTR.ZS', 'Ακαθάριστη αποταμίευση / ΑΕΠ'),
    ],
    'external': [
        ('BX.KLT.DINV.WD.GD.ZS', 'Άμεσες ξένες επενδύσεις, καθαρές εισροές / ΑΕΠ'),
        ('BX.KLT.DINV.CD.WD', 'Άμεσες ξένες επενδύσεις, καθαρές εισροές σε USD'),
        ('BM.KLT.DINV.WD.GD.ZS', 'Άμεσες ξένες επενδύσεις, καθαρές εκροές / ΑΕΠ'),
        ('BX.PEF.TOTL.CD.WD', 'Επενδύσεις χαρτοφυλακίου σε μετοχές, καθαρές εισροές σε USD'),
    ],
    'state': [
        ('GC.DOD.TOTL.GD.ZS', 'Χρέος κεντρικής κυβέρνησης / ΑΕΠ'),
        ('GC.REV.XGRT.GD.ZS', 'Έσοδα κεντρικής κυβέρνησης χωρίς επιχορηγήσεις / ΑΕΠ'),
        ('GC.XPN.TOTL.GD.ZS', 'Δαπάνες κεντρικής κυβέρνησης / ΑΕΠ'),
        ('GC.NLD.TOTL.GD.ZS', 'Καθαρός δανεισμός ή δανειοδότηση κεντρικής κυβέρνησης / ΑΕΠ'),
    ],
    'sectors': [
        ('NV.IND.MANF.ZS', 'Προστιθέμενη αξία μεταποίησης / ΑΕΠ'),
        ('NV.IND.TOTL.ZS', 'Προστιθέμενη αξία βιομηχανίας / ΑΕΠ'),
        ('NV.AGR.TOTL.ZS', 'Προστιθέμενη αξία γεωργίας / ΑΕΠ'),
        ('NV.SRV.TOTL.ZS', 'Προστιθέμενη αξία υπηρεσιών / ΑΕΠ'),
        ('BX.GSR.TRAN.ZS', 'Μεταφορές / εξαγωγές υπηρεσιών'),
    ],
    'financial_structure': [
        ('GFDD.OI.01', 'Μερίδιο τριών μεγαλύτερων τραπεζών στο ενεργητικό'),
        ('GFDD.OI.06', 'Συγκέντρωση ενεργητικού πέντε τραπεζών'),
        ('GFDD.OI.02', 'Τραπεζικές καταθέσεις / ΑΕΠ'),
        ('GFDD.OI.08', 'Καθαρά δάνεια από μη κατοίκους τραπεζών / ΑΕΠ'),
        ('GFDD.DI.01', 'Πίστη τραπεζών καταθέσεων προς ιδιώτες / ΑΕΠ'),
        ('GFDD.DI.02', 'Ενεργητικό τραπεζών καταθέσεων / ΑΕΠ'),
        ('GFDD.DI.03', 'Ενεργητικό μη τραπεζικών χρηματοπιστωτικών ιδρυμάτων / ΑΕΠ'),
        ('GFDD.DI.06', 'Ενεργητικό κεντρικής τράπεζας / ΑΕΠ'),
        ('GFDD.DI.07', 'Ενεργητικό αμοιβαίων κεφαλαίων / ΑΕΠ'),
        ('GFDD.DI.08', 'Καταθέσεις χρηματοπιστωτικού συστήματος / ΑΕΠ'),
        ('GFDD.SI.01', 'Τραπεζικός δείκτης Z'),
        ('GFDD.SI.02', 'Μη εξυπηρετούμενα / ακαθάριστα τραπεζικά δάνεια'),
        ('GFDD.SI.03', 'Κεφάλαιο τραπεζών / συνολικό ενεργητικό'),
        ('GFDD.SI.04', 'Τραπεζική πίστη / καταθέσεις'),
        ('GFDD.SI.05', 'Εποπτικό κεφάλαιο / σταθμισμένο ενεργητικό'),
        ('GFDD.SI.06', 'Ρευστά στοιχεία / καταθέσεις και βραχυπρόθεσμη χρηματοδότηση'),
        ('GFDD.SI.07', 'Προβλέψεις / μη εξυπηρετούμενα δάνεια'),
        ('GFDD.EI.01', 'Καθαρό επιτοκιακό περιθώριο τραπεζών'),
        ('GFDD.EI.02', 'Διαφορά επιτοκίων χορηγήσεων και καταθέσεων'),
        ('GFDD.EI.03', 'Μη τοκοφόρα έσοδα / συνολικά τραπεζικά έσοδα'),
        ('GFDD.EI.04', 'Γενικά έξοδα τραπεζών / ενεργητικό'),
        ('GFDD.EI.05', 'Απόδοση ενεργητικού τραπεζών μετά φόρων'),
        ('GFDD.EI.06', 'Απόδοση ιδίων κεφαλαίων τραπεζών μετά φόρων'),
        ('GFDD.EI.07', 'Κόστος / έσοδα τραπεζών'),
        ('GFDD.EI.08', 'Πίστωση προς κράτος και δημόσιες επιχειρήσεις / ΑΕΠ'),
    ],
}


def get_json(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'AtlasOfPower-CapitalResearch/1.0'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def fetch_one(task):
    group, code, label = task
    source = '32' if code.startswith('GFDD.') else '2'
    base = 'https://api.worldbank.org/v2/'
    meta = get_json(f'{base}indicator/{code}?format=json&source={source}')
    if not isinstance(meta, list) or not meta[1] or len(meta[1]) != 1:
        raise ValueError(f'{code}: invalid metadata')
    metadata = meta[1][0]
    response = get_json(f'{base}country/GRC/indicator/{code}?format=json&per_page=1000&source={source}')
    if not isinstance(response, list) or response[0]['pages'] != 1:
        raise ValueError(f'{code}: incomplete response')
    observations = []
    for row in response[1] or []:
        if row.get('countryiso3code') != 'GRC' or row['indicator']['id'] != code:
            raise ValueError(f'{code}: unexpected country or indicator')
        observations.append([int(row['date']), row['value']])
    observations.sort()
    return {
        'code': code, 'label_el': label, 'group': group, 'name_en': metadata['name'].strip(),
        'database': metadata['source']['value'], 'source_id': source,
        'provider': metadata.get('sourceOrganization', '').strip(),
        'metadata_url': f'https://databank.worldbank.org/metadataglossary/{"global-financial-development" if source == "32" else "world-development-indicators"}/series/{code}',
        'api_url': f'{base}country/GRC/indicator/{code}?format=json&per_page=1000&source={source}',
        'upstream_updated': response[0].get('lastupdated'), 'observations': observations,
    }


def validate(snapshot):
    if snapshot['country'] != 'GRC' or snapshot['schema'] != 1:
        raise ValueError('invalid snapshot header')
    expected = {code for group in GROUPS.values() for code, _ in group}
    actual = [s['code'] for s in snapshot['series']]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError('indicator inventory mismatch')
    for series in snapshot['series']:
        previous = 0
        for year, value in series['observations']:
            if not isinstance(year, int) or not previous < year <= 2100:
                raise ValueError(f"{series['code']}: invalid year")
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
                raise ValueError(f"{series['code']}: invalid value")
            previous = year
        if not series['api_url'].startswith('https://api.worldbank.org/'):
            raise ValueError('invalid source URL')
    return True


def refresh():
    tasks = [(group, code, label) for group, values in GROUPS.items() for code, label in values]
    if len({code for _, code, _ in tasks}) != len(tasks):
        raise ValueError('duplicate indicator')
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        series = list(pool.map(fetch_one, tasks))
    snapshot = {
        'schema': 1, 'country': 'GRC', 'retrieved_utc': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
        'attribution': 'The World Bank: World Development Indicators and Global Financial Development: see each series provider.',
        'license': CC, 'terms': TERMS,
        'note': 'Published aggregates only. Missing observations remain null. Source definitions and coverage vary.',
        'series': series,
    }
    validate(snapshot)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix('.tmp')
    temporary.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n', encoding='utf-8')
    os.replace(temporary, OUTPUT)
    return snapshot


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    data = refresh() if args.refresh else json.loads(OUTPUT.read_text(encoding='utf-8'))
    validate(data)
    print(f"Validated {len(data['series'])} series, {sum(v is not None for s in data['series'] for _, v in s['observations'])} observations")
