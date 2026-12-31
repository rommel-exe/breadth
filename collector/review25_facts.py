#!/usr/bin/env python3
"""Stored-fact helper shared by the fact truth tool and tests.

The stored card fact shape is the record field when present, else the
body-text field when the record field is empty.  This module only reads the
two extractors; it does not change merge or grouping logic.
"""
from __future__ import annotations

from place_hierarchy import normalize_place_key

FIELDS = ['subject', 'day', 'action', 'place', 'victim_count']


def record_fields(article, row, actions, aliases):
    import bodytext_fields as B
    import event as E

    rec = E.extract_record(article, actions, aliases, None)
    subj = rec.get('subject') or {}
    raw = {
        'subject': (f"{subj.get('type')}:{subj.get('canonical') or subj.get('key')}"
                    if subj and (subj.get('canonical') or subj.get('key')) else None),
        'day': ((rec.get('day') or {}).get('iso') if isinstance(rec.get('day'), dict) else rec.get('day')),
        'action': rec.get('action'),
        'place': (normalize_place_key((rec.get('place') or {}).get('key'))
                  if isinstance(rec.get('place'), dict) and (rec.get('place') or {}).get('key') else None),
        'victim_count': E.victim_profile(rec).get('count'),
    }
    body = B.extract_fields(row, aliases, actions)
    bf = {}
    if body.get('subject') and body['subject'].get('value'):
        v = body['subject']['value']
        bf['subject'] = f"{v.get('type')}:{v.get('key')}"
    if body.get('day') and body['day'].get('value'):
        bf['day'] = body['day']['value']
    if body.get('action') and body['action'].get('value'):
        bf['action'] = body['action']['value']
    if body.get('place') and body['place'].get('value'):
        bf['place'] = normalize_place_key(body['place']['value'].get('key'))
    if body.get('victim_count') and body['victim_count'].get('value') is not None:
        bf['victim_count'] = body['victim_count']['value']
    combined = {k: (raw.get(k) if raw.get(k) not in (None, '') else bf.get(k)) for k in FIELDS}
    return {k: ('none' if v is None else v) for k, v in combined.items()}


def norm_value(field, value):
    if value in (None, 'none', ''):
        return None
    if field == 'place':
        return normalize_place_key(value)
    if field == 'subject':
        return str(value).lower().replace(' ', '_')
    if field == 'victim_count':
        try:
            return int(value)
        except Exception:
            return value
    return value
