#!/usr/bin/env python3
"""Stage 2B engine tests: aliases, empty keys, per-action patterns, engine jobs, hand-read merges."""
from __future__ import annotations

import json
import os
import sys
import tempfile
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
        'arrest': 'Jarman Impey was arrested at the MCG.',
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
    proof_checked = 0
    for aid, title in cases.items():
        # Headline alone is not a proof line.
        rec_title = E.extract_record(article(title), ACTIONS, ALIASES)
        assert rec_title['action'] == aid, f"{aid}: got {rec_title['action']} for {title!r} ({rec_title['reasonCode']})"
        assert rec_title.get('subject') and rec_title['subject'].get('key'), f"{aid}: no subject key for {title!r}"
        assert rec_title.get('subject', {}).get('type') in E.SUBJECT_TYPES, aid
        assert not rec_title.get('proof'), f"{aid}: headline used as proof for {title!r}"
        summary = title.rstrip('.') + ', according to a statement.'
        rec = E.extract_record(article(title, summary=summary), ACTIONS, ALIASES)
        assert rec['action'] == aid, f"{aid}: got {rec['action']} for {title!r} ({rec['reasonCode']})"
        assert rec.get('subject') and rec['subject'].get('key'), f"{aid}: no subject key for {title!r}"
        assert rec.get('subject', {}).get('type') in E.SUBJECT_TYPES, aid
        surface = (rec.get('subject') or {}).get('surface') or ''
        if not surface or surface.lower() not in summary.lower():
            # The extractor found no clean subject surface in this synthetic sentence.
            continue
        assert rec.get('proof') and rec['proof']['sentence'] != title, f"{aid}: no non-headline proof for {title!r}"
        assert rec['proof']['sentence'] in summary, f"{aid}: proof is not verbatim summary text"
        proof_checked += 1
    assert proof_checked >= 20, f'only {proof_checked} action proofs checked'


def test_engine_jobs_and_reason_codes():
    a = article('KPMG announces a new audit review.', summary='KPMG announces a new audit review today.', outlet='smh', link='a')
    b = article('KPMG Australia announces a new audit review.', summary='KPMG Australia announces a new audit review today.', outlet='the-australian', link='b')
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
    # One verbatim proof line per outlet, from the summary and not the headline.
    for outlet, proof in card['proofsByOutlet'].items():
        art = a if proof['articleLink'] == 'a' else b
        assert proof['sentence'] in art['summary']
        assert proof['sentence'] != art['title']
    # Every card gets a reason code, including passing cards.
    for c in cards:
        assert c.get('reasonCode'), c
    # Single-outlet record gets a single card and a reason code, never an agreed fact.
    recs2, cards2 = E.build_cards([article('Jarman Impey died in a boating accident.',
                                           summary='Jarman Impey died in a boating accident, police said.',
                                           link='c')], ACTIONS, ALIASES)
    assert len(cards2) == 1 and cards2[0]['reasonCode'] == 'single_outlet_no_group'
    assert cards2[0]['agreedFacts'] == []
    # Empty/generic records do not produce groupable records with a key.
    rec = E.extract_record(article('A man died in an incident.', link='d'), ACTIONS, ALIASES)
    assert rec['action'] is not None and (not rec.get('subject') or rec['reasonCode'])


def test_no_copy_or_place_generic_multi_cards():
    # Two outlets with the same headline but no typed subject/action must stay apart.
    title = 'Weather report for Moreland'
    a = article(title, summary='A weather summary without a typed event.', outlet='smh', link='copy-a')
    b = article(title, summary='A weather summary without a typed event.', outlet='the-age', link='copy-b')
    records, cards = E.build_cards([a, b], require_proof=False)
    assert all(not str(c.get('subjectKey') or '').startswith('copy:') for c in cards)
    assert not any(len(c.get('outlets') or []) >= 2 for c in cards)
    # Place-generic subjects never make a multi-outlet card.
    weather = [
        article('Weather report for Moreland', summary='Weather report for Moreland today.', outlet='smh', link='w1'),
        article('Weather report for Mooneey Valley', summary='Weather report for Mooneey Valley today.', outlet='the-age', link='w2'),
    ]
    recs_w, cards_w = E.build_cards(weather, require_proof=False)
    assert all(r['reasonCode'] == 'place_generic_subject' and not r['groupable'] for r in recs_w)
    assert not any(len(c.get('outlets') or []) >= 2 for c in cards_w)
    court = [
        article('Everybody appearing at Hobart Magistrates Court, Monday', summary='Everybody appearing at Hobart Magistrates Court, Monday.', outlet='smh', link='c1'),
        article('Everybody appearing at Hobart Magistrates Court, Tuesday', summary='Everybody appearing at Hobart Magistrates Court, Tuesday.', outlet='the-age', link='c2'),
    ]
    recs_c, cards_c = E.build_cards(court, require_proof=False)
    assert all(not r['groupable'] for r in recs_c)
    assert not any(len(c.get('outlets') or []) >= 2 for c in cards_c)


def test_fact_level_proof_and_anchor_assignment():
    # Every agreed fact carries one verbatim sentence and link; outlets stay on the card.
    a = article('KPMG announces a new audit review.', summary='KPMG announces a new audit review today.', outlet='smh', link='pa')
    b = article('KPMG Australia announces a new audit review.', summary='', outlet='the-australian', link='pb')
    recs, cards = E.build_cards([a, b], ACTIONS, ALIASES)
    assert len(cards) == 1 and len(cards[0]['outlets']) == 2
    facts = cards[0]['agreedFacts']
    assert facts
    for f in facts:
        assert f['proof']['sentence'] and f['proof']['articleLink'] in ('pa', 'pb')
        assert f['proof']['sentence'] != a['title']
    # With no verbatim sentence, both outlets stay on the card and no unproved fact is emitted.
    a2 = article('KPMG announces a new audit review.', summary='', outlet='smh', link='pc')
    b2 = article('KPMG Australia announces a new audit review.', summary='', outlet='the-australian', link='pd')
    recs2, cards2 = E.build_cards([a2, b2], ACTIONS, ALIASES)
    assert len(cards2) == 1 and len(cards2[0]['outlets']) == 2
    assert cards2[0]['agreedFacts'] == []
    # Anchor assignment has no chain: A matches B, B matches C, A does not match C.
    base = {'articleLink': 'a', 'outlet': 'smh', 'ownerGroup': 'Nine', 'action': 'death',
            'subject': {'surface': 'Jarman Impey', 'type': 'person', 'key': 'jarman_impey'},
            'groupable': True, 'place': None, 'day': {'iso': '2026-12-27', 'source': 'published'},
            'pieceType': 'straight_news', 'fullText': {}}
    A = {**base, 'articleLink': 'a', 'published': '2026-12-27T01:00:00Z', 'place': {'key': 'altona', 'text': 'Altona'}}
    B = {**base, 'articleLink': 'b', 'outlet': 'the-australian', 'ownerGroup': 'News Corp',
         'published': '2026-12-28T01:00:00Z', 'day': {'iso': '2026-12-28', 'source': 'published'}, 'place': None}
    C = {**base, 'articleLink': 'c', 'outlet': 'the-age', 'published': '2026-12-29T01:00:00Z',
         'day': {'iso': '2026-12-29', 'source': 'published'}, 'place': {'key': 'daylesford', 'text': 'Daylesford'}}
    assert E.compatible(A, B) and E.compatible(B, C) and not E.compatible(A, C)
    groups = E.group_records([A, B, C], anchor=True)
    multi = [sorted(r['articleLink'] for r in g['records']) for g in groups if len(g['records']) > 1]
    assert multi == [['a', 'b']]


def test_event2b_serving_refused_while_gate_fails():
    report = json.loads((ROOT / 'docs' / 'event-2b-report.json').read_text(encoding='utf-8'))
    assert report['gate']['passed'] is False
    old = os.environ.get(E.ENGINE_FLAG_ENV)
    os.environ[E.ENGINE_FLAG_ENV] = 'event2b'
    try:
        try:
            E.selected_engine()
            raise AssertionError('event2b must be refused while the gate fails')
        except RuntimeError as exc:
            assert 'refused' in str(exc)
    finally:
        if old is None:
            os.environ.pop(E.ENGINE_FLAG_ENV, None)
        else:
            os.environ[E.ENGINE_FLAG_ENV] = old
    # Preview render also refuses before writing anything.
    sys.path.insert(0, str(ROOT / 'tools'))
    import event_2b_preview
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / 'preview.html'
        try:
            event_2b_preview.render([], {'updated': 'x'}, out)
            raise AssertionError('preview must refuse while the gate fails')
        except RuntimeError as exc:
            assert 'refused' in str(exc)
        assert not out.exists()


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


def test_review6_identity_stage_piece_and_region_rules():
    # Action is a veto only, not an identity key.
    assert ('death', 'transfer') in E.ACTION_VETO_PAIRS
    a = {'action': 'death', 'title': 'Man died', 'summary': '', 'subject': {'key': 'x', 'type': 'person'}}
    b = {'action': 'transfer', 'title': 'Player signs', 'summary': '', 'subject': {'key': 'x', 'type': 'person'}}
    assert E.action_veto(a, b) == ('death', 'transfer')
    assert E.action_veto({'action': 'fire'}, {'action': 'injury'}) is None
    # Stage ladder: arrested and charged cannot share a card.
    arrest = {'action': 'arrest', 'title': 'Man arrested after fight', 'summary': ''}
    charged = {'action': 'charge', 'title': 'Man charged with murder after fight', 'summary': ''}
    assert E.stage_veto(arrest, charged) is not None
    assert E.stage_veto({'action': 'fire', 'title': 'House fire', 'summary': ''}, {'action': 'injury', 'title': 'Man injured', 'summary': ''}) is None
    # Rare entity threshold and near-place region alias.
    assert E.RARE_ENTITY_MAX_ARTICLES == 20
    assert ALIASES.region_for_place('myalup') == ALIASES.region_for_place('jurien_bay') != ''
    # Piece classifier catches bylines and analysis cues; piece is a hard gate.
    assert E.classify_piece_type('US strikes on Cuba are yet another test | Donald Rothwell') == 'opinion'
    assert E.classify_piece_type('‘Sad truth’: US strike brings four centuries of Spanish rule into focus') == 'analysis'
    assert E.classify_piece_type('New video shows moment of US strikes') == 'straight_news'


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
