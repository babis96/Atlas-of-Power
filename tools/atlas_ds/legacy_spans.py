"""Recover record-field anchors for legacy text hits on a frozen precheck backup."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import unicodedata

from precheck import digest


def locate_in_field(raw, excerpt, key):
    # Legacy offsets are in stripped NFC. Only certify an exact original slice.
    if not excerpt or excerpt not in raw:
        return 'excerpt_absent', []
    offset = raw.index(excerpt)
    if raw.find(excerpt, offset + 1) != -1:
        return 'repeated_excerpt', []
    words = list(re.finditer(r'[^\W_]+', excerpt))
    tokens = [''.join(c for c in unicodedata.normalize('NFD', w.group())
                      if not unicodedata.category(c).startswith('M')).casefold() for w in words]
    target = key.split()
    spans = []
    for i in range(len(words) - len(target) + 1):
        if tokens[i:i + len(target)] == target:
            a, b = offset + words[i].start(), offset + words[i + len(target) - 1].end()
            left = len(raw) - len(raw.lstrip())
            right = len(raw.rstrip())
            if raw[max(left, a - 100):min(right, b + 100)] == excerpt:
                spans.append((a, b))
    if not spans:
        return 'unmatched', []
    return ('exact' if len(spans) == 1 else 'multiple_occurrences'), spans


def original_span(raw, normalized, span):
    if normalized == raw:
        return span
    # Canonically equivalent strings have equal decomposed lengths. Validate
    # each whole piece as well: combining marks can reorder across a boundary.
    start, end = span
    pieces = (normalized[:start], normalized[start:end], normalized[end:])
    widths = [len(unicodedata.normalize('NFD', part)) for part in pieces[:2]]
    targets = {widths[0], sum(widths)}
    boundaries = {0: 0}
    length = 0
    for pos, char in enumerate(raw, 1):
        length += len(unicodedata.normalize('NFD', char))
        if length in targets:
            boundaries[length] = pos
        if length >= sum(widths):
            break
    if targets <= boundaries.keys():
        a, b = boundaries[widths[0]], boundaries[sum(widths)]
        if tuple(unicodedata.normalize('NFC', part) for part in
                 (raw[:a], raw[a:b], raw[b:])) == pieces:
            return a, b
    return None


def locate(raw, excerpt, key):
    normalized = unicodedata.normalize('NFC', raw)
    status, spans = locate_in_field(normalized, excerpt, key)
    original = [original_span(raw, normalized, span) for span in spans]
    if None in original:
        return 'normalization_boundary_unverified', []
    return status, original


def structured_pointers(payload, field, excerpt):
    record = json.loads(payload)
    if not isinstance(record, dict) or field not in record:
        return []
    value = record[field]
    root = '/' + field.replace('~', '~0').replace('/', '~1')
    items = enumerate(value[:20]) if isinstance(value, list) else [(None, value)]
    pointers = []
    for index, item in items:
        path = root if index is None else f'{root}/{index}'
        if isinstance(item, dict):
            member = 'label' if isinstance(item.get('label'), str) and item['label'].strip() else 'name'
            item = item.get(member)
            path += '/' + member
        if isinstance(item, str) and item.strip() == excerpt:
            pointers.append(path)
    return pointers


def audit(folder, output, channel='text'):
    inventory = json.loads((folder / 'precheck.json').read_bytes())['databases']
    def provider(table):
        name, = [name for name, db in inventory.items() if table in db['tables']]
        path = (folder / 'backup' / name).resolve()
        if digest(path) != inventory[name]['backup_sha256']:
            raise ValueError(f'Backup hash differs for {name}')
        return path.as_uri() + '?mode=ro', inventory[name]['backup_sha256']
    mentions, mentions_sha = provider('mention_hit')
    records, records_sha = provider('records')
    counts = Counter()
    with closing(sqlite3.connect(mentions, uri=True)) as db:
        db.execute('ATTACH ? AS catalog', (records,))
        rows = db.execute("""SELECT h.pk,h.name_key,h.kind_hint,h.field,h.excerpt,
            d.collection,r.source_id,r.collection,r.label,r.detail,
            CASE WHEN h.channel='explicit' THEN r.payload END
            FROM mention_hit h JOIN document_ref d ON d.pk=h.pk
            LEFT JOIN catalog.records r ON r.pk=h.pk AND r.label=d.label
            AND r.kind=d.kind AND r.source=d.source AND r.year IS d.year
            WHERE h.channel=? ORDER BY h.pk,h.name_key,h.field,h.kind_hint""", (channel,))
        for pk, key, kind, field, excerpt, collection, sid, actual, label, detail, payload in rows:
            raw = {'label': label, 'detail': detail}.get(field)
            row = dict(pk=pk, name_key=key, kind_hint=kind, field=field, collection=collection,
                       mentions_sha256=mentions_sha, records_sha256=records_sha)
            status, spans = ('source_unverified', [])
            if channel == 'explicit' and collection == actual and isinstance(payload, str):
                try:
                    pointers = structured_pointers(payload, field, excerpt)
                except ValueError:
                    status = 'invalid_json'
                else:
                    status = 'field_value_unmatched'
                    if pointers:
                        row.update(source_id=sid, payload_sha256=hashlib.sha256(payload.encode()).hexdigest())
                        if len(pointers) == 1:
                            status = 'exact_pointer'
                            row['pointer'] = pointers[0]
                        else:
                            status = 'multiple_pointers'
                            row['candidate_pointers'] = pointers
            elif channel == 'text' and collection == actual and isinstance(raw, str):
                status, spans = locate(raw, excerpt, key)
            if spans:
                row.update(source_id=sid, field_sha256=hashlib.sha256(raw.encode()).hexdigest())
                if status == 'exact':
                    row.update(start_char=spans[0][0], end_char=spans[0][1])
                else:
                    row['candidate_spans'] = [dict(start_char=a, end_char=b) for a,b in spans]
            counts[status] += 1
            output.write(json.dumps(dict(row, status=status), ensure_ascii=False) + '\n')
        expected = db.execute("SELECT count(*) FROM mention_hit WHERE channel=?", (channel,)).fetchone()[0]
        if sum(counts.values()) != expected:
            raise ValueError('Unreconciled legacy hit count')
    return counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--channel', choices=['text', 'explicit'], default='text')
    args = parser.parse_args()
    folder = args.folder
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=folder, delete=False) as out:
        temporary = Path(out.name)
    try:
        with temporary.open('w', encoding='utf8') as out:
            counts = audit(folder, out, args.channel)
        name = 'legacy-record-spans.jsonl' if args.channel == 'text' else 'legacy-record-pointers.jsonl'
        os.replace(temporary, folder / name)
        print(dict(counts))
    finally:
        temporary.unlink(missing_ok=True)
