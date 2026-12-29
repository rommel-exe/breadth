"""Frozen fixture determinism, piece type mismatch block and full-text veto test."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
from snapshot_fixture import load_fixture


def run_once():
    idx, stories, articles = load_fixture()
    records, cards = E.build_cards(articles)
    out = {
        'updated': idx.get('updated'),
        'cards': len(cards),
        'multi': sum(1 for c in cards if len(c.get('outlets') or []) >= 2),
        'oneFact': sum(1 for c in cards if c.get('agreedFacts')),
        'twoFact': sum(1 for c in cards if len(c.get('agreedFacts') or []) >= 2),
        'articlesMulti': sum(len(c.get('records') or []) for c in cards if len(c.get('outlets') or []) >= 2),
        'ids': sorted(c['id'] for c in cards),
        'pieces': {p: sum(1 for r in records if r.get('pieceType') == p) for p in E.PIECE_TYPES},
    }
    return out, records, cards


def main():
    a, records, cards = run_once()
    b, _, _ = run_once()
    assert a == b, 'two runs on the frozen fixture must produce identical digits'
    assert a['updated'] == '2026-12-29T07:32:30Z'
    assert a['multi'] >= 1 and a['oneFact'] >= 1, a
    # Every agreed fact carries one verbatim sentence and link; outlets stay on cards.
    assert all((f.get('proof') or {}).get('sentence') and (f.get('proof') or {}).get('articleLink')
               for c in cards for f in (c.get('agreedFacts') or [])), 'agreed fact without verbatim proof'
    assert not any(str(c.get('subjectKey') or '').startswith('copy:') for c in cards), 'copy subject key remains'
    assert not any(len(c.get('outlets') or []) >= 2 and c.get('action') in E.PLACE_GENERIC_ACTIONS for c in cards), 'place-generic multi card remains'
    assert sum(len(c.get('records') or []) for c in cards) == len(records), 'proof rule must not hide outlets'
    # Piece type must match before a merge.
    base = {'articleLink': 'a', 'outlet': 'smh', 'ownerGroup': 'Nine', 'action': 'death',
            'subject': {'surface': 'Stability Witness', 'type': 'person', 'key': 'stability_witness'},
            'groupable': True, 'place': None, 'day': {'iso': '2026-12-29', 'source': 'published'}, 'pieceType': 'straight_news', 'fullText': {}}
    other = {**base, 'articleLink': 'b', 'outlet': 'the-australian', 'ownerGroup': 'News Corp'}
    assert E.compatible(base, other) is True
    assert E.compatible({**base, 'pieceType': 'opinion'}, other) is False
    assert E.compatible(base, {**other, 'pieceType': 'analysis'}) is False
    # Fetched full text is confirm-only: a conflict vetoes; a match never widens.
    with_conflict = {**other, 'fullText': {'number': {'value': '14'}, 'day': None}}
    base_ft = {**base, 'fullText': {'number': {'value': '15'}, 'day': None}}
    assert E.compatible(base_ft, with_conflict) is False
    same_ft = {**other, 'fullText': {'number': {'value': '15'}, 'day': None}}
    assert E.compatible(base_ft, same_ft) is True
    one_missing = {**other, 'fullText': {}}
    assert E.compatible(base_ft, one_missing) is True
    # Full-text widening: a fetched place confirms a same-subject/action pair
    # whose summary record place disagrees; no confirm without the shared key.
    a_place = {**base, 'place': {'key': 'cuba', 'text': 'Cuba'}, 'fullText': {'places': []}}
    b_place = {**other, 'place': {'key': 'miami', 'text': 'Miami'}, 'fullText': {'places': ['cuba']}}
    assert E.widened_compatible(a_place, b_place) is True
    c_place = {**b_place, 'action': 'fire'}
    assert E.widened_compatible(a_place, c_place) is False
    # Every record carries the fields; values come from title/summary.
    assert all('pieceType' in r and 'fullText' in r for r in records)
    print('PASS event_2b_fixture_stability:', json.dumps({k: v for k, v in a.items() if k not in ('ids',)}, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
