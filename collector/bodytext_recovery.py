#!/usr/bin/env python3
"""Recover missing record fields from the stored article body-text sidecar.

This module is data recovery, not a pair rule.  It reads sidecar rows
(``text``, ``textKind``, ``reason``, ``status``), runs the existing typed
extractors in ``bodytext_fields.py``, and fills only fields that a record does
not already hold from its headline/summary.  It never invents a value when the
text does not state it.  Calls are opt-in: callers decide whether recovered
fields are used for reporting or for card building.
"""
from __future__ import annotations

import copy
from pathlib import Path

try:
    from . import bodytext_fields as B
    from . import event as E
except ImportError:  # direct import with collector/ on sys.path
    import bodytext_fields as B
    import event as E

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SIDECAR = B.DEFAULT_SIDECAR
FIELDS = ('subject', 'action', 'place', 'day')


def load_rows(path=None) -> dict:
    """Load sidecar rows keyed by article link."""
    return B.load_sidecar(path)


def sidecar_meta(row: dict) -> dict:
    """Describe the sidecar fields that supplied the text."""
    row = row or {}
    text = str(row.get('text') or '')
    return {
        'present': bool(row),
        'sidecarField': 'text',
        'status': row.get('status'),
        'reason': row.get('reason'),
        'textKind': row.get('textKind'),
        'textChars': len(text),
        'weak': B.is_weak(row) if row else None,
    }


def extract_row_fields(row: dict, aliases=None, actions=None, allow_weak=False) -> dict:
    """Return extracted fields for one sidecar row, or {} when unusable.

    A row is usable only when its status is ok (or absent for older rows) and
    its text is not a standfirst-only row unless ``allow_weak`` is true.
    """
    if not row:
        return {}
    status = row.get('status')
    if status not in (None, 'ok'):
        return {}
    text = str(row.get('text') or '')
    if not text.strip():
        return {}
    if B.is_weak(row) and not allow_weak:
        return {}
    aliases = aliases or E.load_aliases()
    actions = actions or E.load_actions()
    return B.extract_fields(row, aliases, actions)


def field_value(field: str, value):
    """Canonical serialisable value for one extracted field."""
    if value is None:
        return None
    if field == 'subject':
        return {'type': value.get('type'), 'key': value.get('key'),
                'surface': value.get('surface')}
    if field == 'place':
        return {'key': value.get('key'), 'surface': value.get('surface'),
                'type': value.get('type', 'place')}
    return value


def recover_fields(record: dict, row: dict, aliases=None, actions=None,
                   allow_weak=False):
    """Return (new_record, evidence) filling only missing fields from body text.

    ``evidence`` is keyed by field name.  Each entry records the value, the
    sidecar field (``text``), the extractor field, the source outlet and the
    weak flag.  The input record is not changed.
    """
    new_record = copy.deepcopy(record)
    evidence = {}
    extracted = extract_row_fields(row, aliases=aliases, actions=actions,
                                   allow_weak=allow_weak)
    if not extracted:
        return new_record, evidence
    meta = sidecar_meta(row)
    for field in FIELDS:
        if new_record.get(field):
            continue
        item = extracted.get(field)
        if not item:
            continue
        value = field_value(field, item.get('value'))
        if value in (None, '', []):
            continue
        if field == 'subject':
            v = item['value']
            new_record['subject'] = {
                'type': v.get('type'), 'key': v.get('key'),
                'surface': v.get('surface'), 'canonical': v.get('key'),
                'source': 'bodytext',
            }
        elif field == 'action':
            new_record['action'] = item['value']
            new_record['patternId'] = new_record.get('patternId') or 'bodytext'
        elif field == 'place':
            v = item['value']
            new_record['place'] = {
                'text': v.get('surface'), 'key': v.get('key'),
                'type': v.get('type', 'place'), 'source': 'bodytext',
            }
        elif field == 'day':
            new_record['day'] = {'iso': item['value'], 'source': 'bodytext'}
        sources = new_record.setdefault('fieldSources', {})
        sources[field] = 'bodytext'
        evidence[field] = {
            'value': value,
            'sourceOutlet': (row or {}).get('outlet'),
            'sidecarField': 'text',
            'extractor': f'bodytext_fields.{field}',
            'sentence': item.get('sentence'),
            'weak': bool(item.get('weak')),
            'sidecar': meta,
        }
    return new_record, evidence
