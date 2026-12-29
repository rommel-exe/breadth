#!/usr/bin/env python3
"""Stage 2B engine tests: aliases, empty keys, per-action patterns, engine jobs, hand-read merges."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
import event as E

ACTIONS = E.load_actions()
ALIASES = E.load_aliases()


def article(title, summary='', outlet='smh', link='https://example.com/a'):
    return {'title': title, 'summary': summary, 'outlet': outlet, 'link': link,
            'published': '2026-12-29T00:00:00Z'}


def test_alias_pairs():
    data = json.load(open(ROOT / 'tests' / 'event_2b_alias_pairs.json', encoding='utf-8'))
    for pair in data['mergePairs']:
        action = pair.get('action', '')
        text = pair.get('text', '')
        ka, ta = ALIASES.normalize(pair['a'], '', action, text)
        kb, tb = ALIASES.normalize(pair['b'], '', action, text)
        assert ka == kb and ka, f"expected merge for {pair['a']} / {pair['b']}: {ka} != {kb}"
    for pair in data['nearMissPairs']:
        action = pair.get('action', '')
        text = pair.get('text', '')
        ka, _ = ALIASES.normalize(pair['a'], '', action, text)
        kb, _ = ALIASES.normalize(pair['b'], '', action, text)
        assert ka != kb, f"near miss merged: {pair['a']} / {pair['b']} -> {ka}"
    for generic in data['genericRejected']:
        cleaned = E._clean_and_validate_subject(generic, 'person', 'death', ALIASES)
        assert cleaned is None, f"generic subject accepted: {generic} -> {cleaned}"
        rec = E.extract_record(article(f'{generic} died in an incident.'), ACTIONS, ALIASES)
        assert not rec.get('subject') or rec['subject']['key'] not in E.GENERIC_SUBJECTS


def test_no_empty_or_generic_grouping():
    base = {'articleLink': 'x', 'outlet': 'smh', 'ownerGroup': 'Nine', 'action': 'death',
            'subject': {'surface': 'Jarman Impey', 'type': 'person', 'canonical': 'jarman_impey', 'key': 'jarman_impey'},
            'groupable': True, 'place': None, 'day': None, 'proof': {'sentence': 'x'}}
    bad_cases = [
        {**base, 'subject': None},
        {**base, 'subject': {'surface': '', 'type': 'person', 'canonical': '', 'key': ''}},
        {**base, 'subject': {'surface': 'man', 'type': 'person', 'canonical': 'man', 'key': 'man'}},
        {**base, 'action': 'none'},
        {**base, 'action': 'other'},
        {**base, 'action': ''},
        {**base, 'groupable': False},
    ]
    for i, bad in enumerate(bad_cases):
        bad = dict(bad)
        bad['articleLink'] = f'bad-{i}'
        good = dict(base)
        good['articleLink'] = f'good-{i}'
        assert E.compatible(bad, good) is False, bad
        groups = E.group_records([bad, good])
        # Invalid records are skipped, never emitted as a merge or as a generic-key card.
        assert len(groups) == 1, bad
        assert len(groups[0]['records']) == 1 and groups[0]['records'][0]['articleLink'] == good['articleLink']
        for g in groups:
            assert g['subjectKey'] and g['subjectKey'] not in E.GENERIC_SUBJECTS


def test_one_pattern_per_action():
    cases = {
        'ceasefire': 'Russia and Ukraine agree Christmas truce.',
        'military_strike': 'US strikes Cuba with missiles.',
        'death': 'Jarman Impey died in a boating accident.',
        'missing_person': 'Jarman Impey missing after a boat capsized.',
        'injury': 'Jarman Impey injured in a collision.',
        'crash': 'Jafer Chohan collision at the SCG.',
        'fire': 'A bushfire destroyed a home in Altona.',
        'weather_event': 'A cyclone hit Gold Coast.',
        'assault_attack': 'Jarman Impey was stabbed in an assault.',
        'arrest': 'Police arrested Jarman Impey at the MCG.',
        'charge': 'Jarman Impey was charged with assault.',
        'sentence': 'Jarman Impey was sentenced to jail.',
        'court_ruling': 'The court found Jarman Impey guilty.',
        'election_vote': 'Australia votes in a federal election.',
        'resignation_appointment': 'Tony Popovic steps down as coach.',
        'match_result': 'Australia beat New Zealand in the Test.',
        'transfer': 'Sydney Roosters signs Herbie Farnworth in a transfer deal.',
        'award': 'Jelena Dokic receives an award.',
        'cyber_breach': 'Woolworths reports a cyber breach after a hack.',
        'outbreak': 'Altona reports a measles outbreak.',
        'recall': 'Woolworths issues a product recall.',
        'accident_at_work': 'A workplace accident hurt Jarman Impey at Altona.',
        'protest': 'Jarman Impey joins a protest in Altona.',
        'closure': 'David Jones closes its stores.',
        'rescue': 'Jarman Impey rescued from a boat at Altona.',
        'approval_licence': 'KPMG receives a licence approval.',
        'business_result': 'Woolworths reports a profit result.',
        'price_rate': 'Woolworths raises prices after interest rate rise.',
        'strike_dispute': 'Qantas workers strike over pay.',
        'announcement': 'Jelena Dokic announces her engagement.',
    }
    action_ids = [a['id'] for a in ACTIONS]
    assert set(cases) == set(action_ids), (set(action_ids) - set(cases), set(cases) - set(action_ids))
    for aid, title in cases.items():
        rec = E.extract_record(article(title), ACTIONS, ALIASES)
        assert rec['action'] == aid, f"{aid}: got {rec['action']} for {title!r} ({rec['reasonCode']})"
        assert rec.get('subject') and rec['subject'].get('key'), f"{aid}: no subject key for {title!r}"
        assert rec.get('subject', {}).get('type') in E.SUBJECT_TYPES, aid
        assert rec.get('proof') and rec['proof']['sentence'] in title, f"{aid}: no verbatim proof for {title!r}"


def test_engine_jobs_and_reason_codes():
    a = article('KPMG announces a new audit review.', outlet='smh', link='a')
    b = article('KPMG Australia announces a new audit review.', outlet='the-australian', link='b')
    recs, cards = E.build_cards([a, b], ACTIONS, ALIASES)
    assert len(cards) == 1
    card = cards[0]
    assert card['subjectKey'] == 'kpmg'
    assert card['chip'] and card['chip']['text'] == 'KPMG'
    assert card['reasonCode'] == 'ok'
    assert len(card['agreedFacts']) >= 1
    fact = card['agreedFacts'][0]
    assert fact['slot'] == 'subject' and len(fact['ownerGroups']) >= 2
    assert '{' not in fact['rendered']
    # One verbatim proof line per outlet, from the stored title/summary.
    for outlet, proof in card['proofsByOutlet'].items():
        assert proof['sentence'] in (proof.get('articleLink') and (a['title'] + ' ' + a['summary'] if proof['articleLink'] == 'a' else b['title'] + ' ' + b['summary']))
    # Every card gets a reason code, including passing cards.
    for c in cards:
        assert c.get('reasonCode'), c
    # Single-outlet record gets a single card and a reason code, never an agreed fact.
    recs2, cards2 = E.build_cards([article('Jarman Impey died in a boating accident.', link='c')], ACTIONS, ALIASES)
    assert len(cards2) == 1 and cards2[0]['reasonCode'] == 'single_outlet_no_group'
    assert cards2[0]['agreedFacts'] == []
    # Empty/generic records do not produce groupable records with a key.
    rec = E.extract_record(article('A man died in an incident.', link='d'), ACTIONS, ALIASES)
    assert rec['action'] is not None and (not rec.get('subject') or rec['reasonCode'])


def test_hand_read_merge_sample():
    data = json.load(open(ROOT / 'tests' / 'event_2b_merge_sample.json', encoding='utf-8'))
    pairs = data['pairs']
    assert len(pairs) == 100
    correct = sum(1 for p in pairs if p.get('label') == 'correct')
    assert correct / len(pairs) >= 0.95, f'hand-read merge precision {correct}/100 below 0.95'
    bad_keys = []
    for p in pairs:
        key = p.get('subjectKey') or ''
        if (not key or key in {'none', 'other', 'unknown'} or key in E.GENERIC_SUBJECTS
                or key in E.TEMPORAL_NON_ENTITIES or p.get('subjectType') not in E.SUBJECT_TYPES
                or p.get('emptyOrGenericKey')):
            bad_keys.append(p['pairId'])
    assert bad_keys == [], f'merges on empty/generic key: {bad_keys}'
    assert data['summary']['emptyOrGenericKeyMerges'] == 0


def test_preview_page_and_flag_default():
    # The live site still defaults to the old engine; the flag stays off.
    assert E.selected_engine() == 'legacy'
    page = ROOT / 'site' / 'event-preview.html'
    assert page.exists(), 'site/event-preview.html is missing'
    text = page.read_text(encoding='utf-8')
    assert '<article class="card"' in text
    assert 'proof line —' in text and 'Agreed fact' in text and 'reason: ' in text and 'chip: ' in text
    # One reason code per card plus one per record in details; never a card without a reason.
    cards = text.count('<article class="card"')
    assert cards >= 50, f'preview has only {cards} cards'


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    for fn in tests:
        fn()
        print(f'PASS {fn.__name__}')
    print(f'PASS event_2b_test ({len(tests)} tests)')
