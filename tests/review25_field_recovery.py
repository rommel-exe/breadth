#!/usr/bin/env python3
"""Fixture test: body-text-only subject, action, place and day.

Two outlets carry the same headline text with no subject, action or place.
The stored sidecar text is the only source of those fields.  Recovery fills
the missing record fields, and the existing card builder makes one card.
No pair rule is added: the test passes only the sidecar rows explicitly.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import bodytext_fields as B  # noqa: E402
import bodytext_recovery as R  # noqa: E402
import event as E  # noqa: E402

ACTIONS = E.load_actions()
ALIASES = E.load_aliases()


def main():
    body = ('Premier Roger Cook announced a new hospital in Perth. '
            'The hospital plan was confirmed on October 3, 2026.')
    row = {
        'link': 'https://example.test/recovery/a',
        'outlet': 'smh',
        'title': 'Overnight hospital development in the region',
        'text': body,
        'published': '2026-10-03T00:00:00Z',
        'status': 'ok',
        'reason': 'ok',
        'textKind': 'body',
    }
    # The extractor finds subject, action, place and day only in the body.
    ex = B.extract_fields(row, ALIASES, ACTIONS)
    assert ex['subject']['value']['key'] == 'premier_roger_cook', ex
    assert ex['action']['value'] == 'announcement', ex
    assert ex['place']['value']['key'] == 'perth', ex
    assert ex['day']['value'] == '2026-10-03', ex
    assert 'Perth' not in row['title'] and 'Cook' not in row['title']

    articles = []
    rows = {}
    for i, (link, outlet, title, rowname) in enumerate([
        ('https://example.test/recovery/a', 'smh',
         'Overnight hospital development in the region', 'rowA'),
        ('https://example.test/recovery/b', 'guardian-au',
         'Regional hospital development moves ahead', 'rowB'),
    ], 1):
        article = {'link': link, 'outlet': outlet, 'title': title,
                   'summary': '', 'published': '2026-10-03T00:00:00Z'}
        articles.append(article)
        rows[link] = dict(row, link=link, outlet=outlet, title=title,
                          text=(body if i == 1 else
                                'Premier Roger Cook announced a new hospital in Perth. '
                                'The hospital plan was confirmed on October 3, 2026.'))

    # Headline-only extraction has no subject, action or place for either card.
    base = {}
    for art in articles:
        rec = E.extract_record(art, ACTIONS, ALIASES)
        base[art['link']] = rec
        assert not rec.get('subject'), rec
        assert not rec.get('action'), rec
        assert not rec.get('place'), rec

    # Recovery fills those fields from sidecar text only.
    rec_a, ev_a = R.recover_fields(base[articles[0]['link']], rows[articles[0]['link']],
                                   ALIASES, ACTIONS)
    assert rec_a['subject']['key'] == 'premier_roger_cook'
    assert rec_a['action'] == 'announcement'
    assert rec_a['place']['key'] == 'perth'
    assert rec_a['day']['iso'] == '2026-10-03'
    for field in ('subject', 'action', 'place', 'day'):
        assert ev_a[field]['sidecarField'] == 'text'
        assert ev_a[field]['extractor'] == f'bodytext_fields.{field}'
        assert ev_a[field]['sourceOutlet'] == 'smh'
        assert ev_a[field]['weak'] is False

    # The existing card builder merges the two outlets when rows are passed in.
    records, cards = E.build_cards(articles, bodytext_rows=rows)
    assert len(cards) == 1, [(c.get('headline'), len(c.get('records') or [])) for c in cards]
    card = cards[0]
    assert set(card['outlets']) == {'smh', 'guardian-au'}, card['outlets']
    assert card['action'] == 'announcement', card['action']
    assert card['subjectKey'] == 'premier_roger_cook', card['subjectKey']
    assert all(r.get('place', {}).get('key') == 'perth' for r in card['records'])

    # Weak standfirst rows do not supply fields unless explicitly allowed.
    weak_row = dict(row, text='The Premier announced a hospital plan.', textKind='standfirst')
    weak_rec, weak_ev = R.recover_fields(base[articles[0]['link']], weak_row,
                                         ALIASES, ACTIONS)
    assert weak_rec.get('action') is None and not weak_ev
    print('REVIEW25_FIELD_RECOVERY_PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
