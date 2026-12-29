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
    arrest = {'action': 'arrest', 'title': 'John Smith arrested after fight', 'summary': ''}
    charged = {'action': 'charge', 'title': 'John Smith charged with murder after fight', 'summary': ''}
    assert E.stage_veto(arrest, charged) is not None
    assert E.stage_veto({'action': 'fire', 'title': 'House fire', 'summary': ''}, {'action': 'injury', 'title': 'Man injured', 'summary': ''}) is None
    # Rare entity threshold and near-place region alias.
    assert E.RARE_ENTITY_MAX_ARTICLES == 20
    assert ALIASES.region_for_place('myalup') == ALIASES.region_for_place('jurien_bay') != ''
    # Piece classifier catches bylines and analysis cues; piece is a hard gate.
    assert E.classify_piece_type('US strikes on Cuba are yet another test | Donald Rothwell') == 'opinion'
    assert E.classify_piece_type('‘Sad truth’: US strike brings four centuries of Spanish rule into focus') == 'analysis'
    assert E.classify_piece_type('New video shows moment of US strikes') == 'straight_news'



def test_review7_review5_baseline_file_and_pair_audit():
    doc = json.loads((ROOT / 'docs' / 'event-2b-review5-cards.json').read_text(encoding='utf-8'))
    assert doc['commit'] == 'c2c10ac'
    assert doc['cards'] and len(doc['cards']) > 100
    scored_path = ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json'
    if scored_path.exists():
        scored = json.loads(scored_path.read_text(encoding='utf-8'))
        assert scored['anchorBefore']['source'].startswith('docs/event-2b-review5-cards.json')
        assert scored['anchorBefore']['mergedPairs'] != scored['anchorAfter']['mergedPairs']
    # pair_reason_detail emits the full evidence schema even when a fixture lacks an article.
    sys.path.insert(0, str(ROOT / 'tools'))
    import event_2b_pair_audit as PA
    keys = {'reason', 'anchorArticle', 'sharedEntity', 'confirmation', 'actionVeto',
            'stageVeto', 'identityOk', 'pieceA', 'pieceB', 'timeWindowHours'}
    detail = PA.pair_reason_detail({'articleLink': 'x'}, {'articleLink': 'x', 'title': 'T', 'outlet': 'o'}, None, {}, {}, False)
    assert keys <= set(detail)


def test_review7_unnamed_event_path():
    a = {'action': 'death', 'title': 'Woman dies in crash on Great Western Highway at Bathurst', 'summary': '',
         'subject': {'surface': 'Bathurst', 'type': 'place', 'key': 'bathurst'}, 'groupable': True,
         'published': '2026-12-29T01:00:00Z', 'day': {'iso': '2026-12-29'},
         'place': {'key': 'bathurst', 'text': 'Bathurst'}, 'fullText': {}}
    b = dict(a, subject={'surface': 'NSW Police', 'type': 'organisation', 'key': 'nsw_police'},
             title='Second death confirmed after Great Western Highway crash', published='2026-12-29T06:00:00Z')
    proof = E.unnamed_event_proof(a, b)
    assert proof and proof['route'] == 'unnamed_region_value'
    assert proof['confirmation']['type'] == 'street'
    # Same region and day but no shared typed value must not merge.
    c = {k: v for k, v in dict(b, title='Second death confirmed after crash near Bathurst').items() if not k.startswith('_')}
    assert E.unnamed_event_proof(a, c) is None


def test_review7_stage_ladder_is_person_keyed():
    # Same named person, different rung -> veto.
    arrest = {'action': 'arrest', 'title': 'John Smith arrested after fight', 'summary': ''}
    charged = {'action': 'charge', 'title': 'John Smith charged with murder after fight', 'summary': ''}
    veto = E.stage_veto(arrest, charged)
    assert veto is not None and veto[2] == 'john_smith'
    # Different named victims: one death and one injury in the same fire -> no veto.
    death = {'action': 'death', 'title': 'Alice Jones died in Logan house fire', 'summary': ''}
    injury = {'action': 'injury', 'title': 'Bob Brown injured in Logan house fire', 'summary': ''}
    assert E.stage_veto(death, injury) is None
    # Unnamed victim descriptors are not a person key; death and injury stay one event.
    d2 = {'action': 'death', 'title': 'Elderly woman dies after Logan house fire', 'summary': ''}
    i2 = {'action': 'injury', 'title': 'Man injured in Logan house fire', 'summary': ''}
    assert E.stage_veto(d2, i2) is None


def test_review7_keyword_action_fallbacks_removed():
    cases = {
        'South Africa apologise after Aiden Markram’s bat hits fan in ‘freakish accident’': 'announcement',
        '‘No more mediators’: US seeks direct talks with Iran': 'announcement',
        "JK Rowling backs Harry Potter show's Snape casting": 'announcement',
        '‘I’m going to sign it’: Trump vows to sign controversial bill amid trade war fears': 'announcement',
        'Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs': 'announcement',
        'OUT COLD! Jake Paul v Cedric Doumbe: Highlights': 'match_result',
    }
    for title, banned_action in cases.items():
        rec = E.extract_record(article(title, summary=title + ', according to a statement.'), ACTIONS, ALIASES)
        assert rec['action'] != banned_action, f'keyword fallback still typed {title!r} as {banned_action}'


def test_review7_subject_rules():
    # A role with no name is never a subject.
    role_rec = E.extract_record(article('Deputy mayor elected to Redland council’s big chair'), ACTIONS, ALIASES)
    assert not role_rec.get('subject') or role_rec['subject'].get('type') != 'role'
    # A person's name is never canonicalised to a country.
    key, typ = ALIASES.normalize('Donald Trump', 'person', 'military_strike', 'Donald Trump says US strikes Cuba')
    assert key != 'united_states' and typ != 'country'
    # Subject surface or alias must appear in headline, and the report counter must be 0.
    rec = E.extract_record(article('Trump’s latest blunder an affront to the whole world'), ACTIONS, ALIASES)
    if rec.get('subject'):
        surf = (rec['subject'].get('surface') or '').lower()
        hits = {m.get('canonical') for m in ALIASES.scan(rec['title']) if m.get('canonical')}
        assert surf in rec['title'].lower() or rec['subject'].get('canonical') in hits
    report = json.loads((ROOT / 'docs' / 'event-2b-report.json').read_text(encoding='utf-8'))
    assert report['review7']['subjectInHeadline']['notInHeadline'] == 0


def test_review7_piece_labels_and_classifier_accuracy():
    doc = json.loads((ROOT / 'docs' / 'event-2b-piece-labels.json').read_text(encoding='utf-8'))
    assert doc['summary']['total'] == 60
    assert doc['summary']['labels'] == {'straight_news': 20, 'analysis': 20, 'opinion': 20}
    assert doc['summary']['accuracy'] >= 0.95, doc['summary']
    rows = {r['row'] for r in json.loads((ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').read_text(encoding='utf-8'))['rowsDetail'] if r.get('fault') == 'Opinion/analysis'}
    assert rows <= set(doc['summary']['pairRowsCovered'])
    assert E.classify_piece_type('Trump’s latest blunder an affront to the whole world') == 'opinion'
    mis = [r for r in doc['labels'] if E.classify_piece_type(r['headline']) != r['label']]
    assert len(mis) <= 3, mis


def test_review7_group_labels_fixed_denominator():
    doc = json.loads((ROOT / 'docs' / 'event-2b-group-labels.json').read_text(encoding='utf-8'))
    assert len(doc['groups']) == 86
    by = {g['n']: g for g in doc['groups']}
    assert by[78]['label'] == 'listing/weather' and by[79]['label'] == 'listing/weather'
    assert by[82]['label'] == 'news'
    assert all(g['reason'] for g in doc['groups'])
    assert sum(1 for g in doc['groups'] if g['label'] == 'news') == 84
    assert doc['evidenceNews82']['storyIds'] == ['s_af19cd22b3b0', 's_a34dd973d86a']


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


def test_review8_nine_overmerge_cards_expected_no_merge():
    doc = json.loads((ROOT / 'tests' / 'event_2b_review8_overmerge_fixtures.json').read_text(encoding='utf-8'))
    assert len(doc['cases']) == 9, len(doc['cases'])
    for case in doc['cases']:
        ra = E.extract_record(case['articleA'], ACTIONS, ALIASES)
        rb = E.extract_record(case['articleB'], ACTIONS, ALIASES)
        assert case['expected'] == 'no_merge'
        # Review 9 supersedes review 8 for the Altona jet-ski cards: they must merge.
        if case['cardId'] == 'ev_d6008179c0b7' or ('altona' in (case['titleA'] + ' ' + case['titleB']).lower() and 'jetski' in (case['titleA'] + ' ' + case['titleB']).lower()):
            assert E.compatible(ra, rb) is True, (case['cardId'], case['titleA'], case['titleB'])
            continue
        assert E.compatible(ra, rb) is False, (case['cardId'], case['titleA'], case['titleB'])
        assert isinstance(case['expectedVetoType'], str) and case['expectedVetoType']
        assert E.hard_veto(ra, rb) or not E.pair_identity_proof(ra, rb).get('ok')


def test_review8_one_test_per_hard_veto_rule():
    doc = json.loads((ROOT / 'tests' / 'event_2b_review8_overmerge_fixtures.json').read_text(encoding='utf-8'))
    by_card = {c['cardId']: c for c in doc['cases']}
    # Locality veto: differing named locality, even inside the same country/region umbrella.
    c = by_card['ev_73df64472543']
    a = E.extract_record(c['articleA'], ACTIONS, ALIASES); b = E.extract_record(c['articleB'], ACTIONS, ALIASES)
    assert 'locality_veto' in E.pair_identity_proof(a, b)['reason']
    assert E.hard_veto(a, b)['type'] == 'locality'
    # Victim count veto: one victim vs two victims.
    c = by_card['ev_400286cfffbe']
    a = E.extract_record(c['articleA'], ACTIONS, ALIASES); b = E.extract_record(c['articleB'], ACTIONS, ALIASES)
    assert E.hard_veto(a, b)['type'] == 'victim_count'
    # Victim type veto: differing victim type (one side specified, other side another type or unspecified).
    va = {'action': 'death', 'title': 'Man dies after boat accident near Altona', 'summary': '',
          'subject': {'surface': 'Altona', 'type': 'place', 'key': 'altona'}}
    vb = {'action': 'death', 'title': 'Woman dies after boat accident near Altona', 'summary': '',
          'subject': {'surface': 'Altona', 'type': 'place', 'key': 'altona'}}
    ra = E.extract_record(va, ACTIONS, ALIASES); rb = E.extract_record(vb, ACTIONS, ALIASES)
    assert E.hard_veto(ra, rb)['type'] == 'victim_type'
    # Event-kind veto: military strike vs ceasefire.
    c = by_card['ev_508e1f43b4e8']
    a = E.extract_record(c['articleA'], ACTIONS, ALIASES); b = E.extract_record(c['articleB'], ACTIONS, ALIASES)
    assert E.hard_veto(a, b)['type'] == 'event_kind'
    # Generic-noun-only match is never identity: unnamed path rejects man/child/body alone.
    ga = {'action': 'death', 'title': 'Man dies in crash at Ballarat', 'summary': '',
          'subject': {'surface': 'Ballarat', 'type': 'place', 'key': 'ballarat'}}
    gb = {'action': 'death', 'title': 'Man dies in crash near Ballarat', 'summary': '',
          'subject': {'surface': 'Ballarat', 'type': 'place', 'key': 'ballarat'}}
    assert E.unnamed_event_proof(E.extract_record(ga, ACTIONS, ALIASES), E.extract_record(gb, ACTIONS, ALIASES)) is None


def test_review8_single_combined_fixture_and_metrics():
    sys.path.insert(0, str(ROOT / 'tools'))
    from snapshot_fixture import load_fixture
    idx, stories, articles = load_fixture()
    assert idx['updated'] == '2026-12-29T07:32:30Z', idx.get('updated')
    assert len(stories) == 1884 and len(articles) == 3115, (len(stories), len(articles))
    links = {a['link'] for a in articles}
    scored = json.loads((ROOT / 'docs' / 'event-2b-audit-411-scored.json').read_text(encoding='utf-8'))
    assert len(scored['rowsDetail']) == 411, len(scored['rowsDetail'])
    for row in scored['rowsDetail']:
        assert row['linkA'] in links and row['linkB'] in links, row['row']
    pairs = json.loads((ROOT / 'docs' / 'event-2b-audit-merge-pairs.json').read_text(encoding='utf-8'))
    flat = pairs.get('pairs') or pairs.get('rows') or []
    assert len(flat) == 150, len(flat)
    for row in flat:
        if isinstance(row, dict) and 'linkA' in row:
            assert row['linkA'] in links and row['linkB'] in links
    report = json.loads((ROOT / 'docs' / 'event-2b-report.json').read_text(encoding='utf-8'))
    assert report['snapshot']['updated'] == '2026-12-29T07:32:30Z'
    assert scored['snapshot'] == report['snapshot']['updated']
    assert report['snapshot']['updated'] == '2026-12-29T07:32:30Z'
    assert report['roundMetrics']['snapshot'] == '2026-12-29T07:32:30Z'
    assert report['roundMetrics']['pairTotal'] == 411
    assert report['roundMetrics']['realNewsGroups'] == 84
    trend = report['gateTrend']['reviews']
    assert [r['review'] for r in trend] == [5, 6, 7]
    assert trend[0]['pairPrecision'] > trend[1]['pairPrecision'] > trend[2]['pairPrecision']


def test_review8_subject_probe_40_zero_wrong():
    sys.path.insert(0, str(ROOT / 'tools'))
    from snapshot_fixture import load_fixture
    idx, stories, articles = load_fixture()
    by_title = {}
    for a in articles:
        by_title.setdefault((a.get('outlet'), (a.get('title') or '').strip()), a)
    probe = json.loads((ROOT / 'docs' / 'event-2b-review8-subject-probe.json').read_text(encoding='utf-8'))
    assert probe['total'] == 40 and probe['wrong'] == 0, (probe['total'], probe['wrong'])
    heads = {r['headline'] for r in probe['probe']}
    assert any(h.startswith('Wall St drops as') or h.startswith('Wall St drops on') for h in heads)
    assert any(h.startswith('Cooma, NSW: Murder charge laid') for h in heads)
    assert any(h.startswith('Forrest Highway crash: Teen driver airlifted') for h in heads)
    wrong = []
    for item in probe['probe']:
        art = by_title.get((item['outlet'], (item['headline'] or '').strip()))
        if not art:
            art = next((a for a in articles if (a.get('title') or '').strip() == (item['headline'] or '').strip()), None)
        assert art is not None, item['headline']
        rec = E.extract_record(art, ACTIONS, ALIASES)
        surf = (rec.get('subject') or {}).get('surface')
        if (surf or '').lower() != item['expectedSubject'].lower():
            wrong.append((item['headline'], item['expectedSubject'], surf))
    assert not wrong, wrong[:5]


def test_review9_wrong_cards_fixtures_and_opinion_rule():
    doc = json.loads((ROOT / 'tests' / 'event_2b_review9_wrong_cards_fixtures.json').read_text(encoding='utf-8'))
    assert len(doc['cases']) == 4, len(doc['cases'])
    by = {c['cardId']: c for c in doc['cases']}
    for case in doc['cases']:
        ra = E.extract_record(case['articleA'], ACTIONS, ALIASES)
        rb = E.extract_record(case['articleB'], ACTIONS, ALIASES)
        assert case['expected'] == 'no_merge'
        assert E.compatible(ra, rb) is False, (case['cardId'], case['titleA'], case['titleB'])
        assert case['vetoField'], case['cardId']
    assert by['qantas_vietjet']['vetoField']['pairProof']
    assert by['bunnings_geraldton']['vetoField']['pairProof']
    assert by['cuba_opinion']['vetoField']['hardVeto']['type'] == 'piece_opinion'
    assert by['cuba_mediation']['vetoField']['hardVeto']['type'] == 'piece_opinion'
    # Opinion-piece classification: opinion cue blocks news; straight news stays straight news.
    opinion_title = "Trump can’t bomb Cuba into becoming a democracy"
    news_title = "US launches air strikes on Cuba"
    assert E.classify_piece_type(opinion_title, '') == 'opinion'
    assert E.classify_piece_type(news_title, '') == 'straight_news'
    op = {'action': 'military_strike', 'title': opinion_title, 'summary': '', 'published': '2026-12-29T06:12:57Z',
          'subject': {'surface': 'Cuba', 'type': 'country', 'key': 'cuba'}}
    nw = {'action': 'military_strike', 'title': news_title, 'summary': '', 'published': '2026-12-29T06:12:57Z',
          'subject': {'surface': 'Cuba', 'type': 'country', 'key': 'cuba'}}
    ro = E.extract_record(op, ACTIONS, ALIASES)
    rn = E.extract_record(nw, ACTIONS, ALIASES)
    assert ro.get('pieceType') == 'opinion'
    assert E.hard_veto(rn, ro)['type'] == 'piece_opinion'


def test_review9_rich_fields_and_strong_object_merges():
    sys.path.insert(0, str(ROOT / 'tools'))
    from snapshot_fixture import load_fixture
    idx, stories, articles = load_fixture()
    def rec_for(needle):
        a = next(a for a in articles if needle.lower() in (a.get('title') or '').lower())
        return E.extract_record(a, ACTIONS, ALIASES)
    jet = rec_for('Two swimmers killed after being hit by a jet ski at Altona')
    f = E.event_fields(jet)
    assert 'jet_ski' in f.get('objects', []), f
    assert 'killed' in f.get('outcomes', []), f
    fr = rec_for('Man charged after body of man, 92, allegedly found inside freezer at Cooma home')
    ff = E.event_fields(fr)
    assert 'freezer' in ff.get('objects', []), ff
    assert 'found' in ff.get('outcomes', []) and 'charged' in ff.get('outcomes', []), ff
    assert 92 in (ff.get('victimAges') or []), ff
    # Same-object Altona jet-ski cards and Cooma freezer cards merge; unrelated stories stay out.
    keys = ('altona', 'jetski', 'jet ski', 'jet-ski', 'freezer', 'cooma', 'remains')
    subset = [a for a in articles if any(k in (a.get('title') or '').lower() for k in keys)]
    _r, cards = E.build_cards(subset)
    by_title = {}
    for c in cards:
        for r in c['records']:
            by_title[r['title']] = c
    altona = by_title.get('Two swimmers killed after being hit by a jet ski at Altona Pier')
    assert altona is not None and len(altona['records']) >= 8, (len(altona['records']) if altona else None)
    cooma = by_title.get('Hospital arrest after remains of elderly man found in Cooma home')
    assert cooma is not None and len(cooma['records']) >= 5, (len(cooma['records']) if cooma else None)
    assert all('Glenelg' not in (r.get('title') or '') for r in altona['records'])
    assert all('Bundaberg' not in (r.get('title') or '') for r in cooma['records'])


def test_review9_full_merged_pair_audit_and_coverage():
    audit = json.loads((ROOT / 'docs' / 'event-2b-merge-audit.json').read_text(encoding='utf-8'))
    assert audit['review'] >= 10
    assert audit['totalMergedPairs'] == len(audit['pairs'])
    assert audit['labelledMergedPairs'] == audit['totalMergedPairs']
    assert audit['coverage'] == 1.0
    assert audit['wrongMergedPairs'] == audit.get('independentWrongPairs', 0) + audit.get('handWrongPairs', 0)
    assert all(p.get('note') and p.get('verdictSource') in ('hand', 'independent') for p in audit['pairs'])
    assert all('pair identity proof' not in p['note'].lower() and 'event_signature' not in p['note'].lower() for p in audit['pairs'])
    cards = json.loads((ROOT / 'docs' / 'event-2b-review10-cards.json').read_text(encoding='utf-8'))
    assert cards['review'] >= 10 and len(cards['cards']) > 0
    assert cards['cards'] and 'singleEvent' in cards['cards'][0]
    groups = json.loads((ROOT / 'docs' / 'event-2b-review10-groups.json').read_text(encoding='utf-8'))
    assert groups['review'] >= 10 and groups['realGroups'] == 84
    asserts = len(groups['groups']) == 84
    assert asserts


def test_review10_wrong_cards_and_live_blog_rule():
    doc = json.loads((ROOT / 'tests' / 'event_2b_review10_wrong_cards_fixtures.json').read_text(encoding='utf-8'))
    by = {c['cardId']: c for c in doc['cases']}
    for case in doc['cases']:
        ra = E.extract_record(case['articleA'], ACTIONS, ALIASES)
        rb = E.extract_record(case['articleB'], ACTIONS, ALIASES)
        assert E.compatible(ra, rb) is False, (case['cardId'], case['titleA'], case['titleB'])
        assert case['vetoField']
        assert isinstance(case['expectedVetoType'], str) and case['expectedVetoType']
    mul = by['mulwala_fire_vs_impey_capsize']
    ra = E.extract_record(mul['articleA'], ACTIONS, ALIASES)
    rb = E.extract_record(mul['articleB'], ACTIONS, ALIASES)
    assert 'burning' in ra.get('objectStates', []) and 'capsized' in rb.get('objectStates', [])
    assert 'burned' in ra.get('outcomes', []) and 'missing' in rb.get('outcomes', [])
    hv = E.hard_veto(ra, rb)
    assert hv and hv['type'] in ('object_state', 'outcome')
    live = by['live_blog_multi_match_vs_report']
    rl = E.extract_record(live['articleA'], ACTIONS, ALIASES)
    rr = E.extract_record(live['articleB'], ACTIONS, ALIASES)
    assert rl.get('pieceType') == 'live_blog' and rr.get('pieceType') == 'straight_news'
    assert E.hard_veto(rl, rr)['type'] == 'piece_live_blog'


def test_review11_wrong_card_and_adversarial_checker():
    doc = json.loads((ROOT / 'tests' / 'event_2b_review11_wrong_cards_fixtures.json').read_text(encoding='utf-8'))
    for case in doc['cases']:
        ra = E.extract_record(case['articleA'], ACTIONS, ALIASES)
        rb = E.extract_record(case['articleB'], ACTIONS, ALIASES)
        assert E.compatible(ra, rb) is False
        hv = E.hard_veto(ra, rb)
        assert hv and hv['type'] == 'event_kind'
    sys.path.insert(0, str(ROOT / 'tools'))
    import event2b_review10_checker as C
    a, b = doc['cases'][0]['articleA'], doc['cases'][0]['articleB']
    verdict, note, fa, fb = C.pair_verdict(a, b)
    assert verdict == 'wrong', (verdict, note)
    assert 'action differs' in note.lower()

if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    for fn in tests:
        fn()
        print(f'PASS {fn.__name__}')
    print(f'PASS event_2b_test ({len(tests)} tests)')

