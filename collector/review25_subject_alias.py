#!/usr/bin/env python3
"""Review 25 subject-aliasing merge rule, behind the unchanged guard.

Only subject comparison changes.  Action and place must both be present and
agree, the day must be inside the event window, and other vetoes stay.  Stored
fields are never changed.  The matched alias tag is written to subjectAlias on
the merged card and to LAST_GUARD.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_WRONG = 4
MAX_COMPONENT_RECORDS = 40
MAX_OUTLET_RECORDS = 8
WINDOW_HOURS = 72.0
LAST_GUARD = {}

if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
import subject_alias as SA  # noqa: E402

ACTION_COMPAT = set(E.ACTION_COMPAT_PAIRS) | set(E.STAGE_AFTERMATH_PAIRS)


def _valid_action(rec):
    a = rec.get('action') or ''
    return a not in ('', 'none', 'other')


def _subject_present(rec):
    s = rec.get('subject') or {}
    return bool(s.get('key'))


def can_alias_merge(a, b, headlines=None, group_counts=None):
    """Return {'merge': bool, 'tag': str, ...} for one record pair."""
    out = {'merge': False, 'tag': '', 'reason': '', 'alias': None}
    if not a or not b:
        return out
    if ((a.get('pieceType') or 'straight_news') != 'straight_news'
            or (b.get('pieceType') or 'straight_news') != 'straight_news'):
        out['reason'] = 'not_straight_news'
        return out
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    if not sa.get('key') or not sb.get('key'):
        out['reason'] = 'subject_missing'
        return out
    if (sa.get('type'), sa.get('key')) == (sb.get('type'), sb.get('key')):
        out['reason'] = 'same_stored_subject'
        return out
    if not _valid_action(a) or not _valid_action(b):
        out['reason'] = 'action_missing'
        return out
    aa, bb = a.get('action'), b.get('action')
    if aa != bb and tuple(sorted((aa, bb))) not in ACTION_COMPAT:
        out['reason'] = 'action_disagree'
        return out
    pa = sorted(set(SPLIT.record_place_keys(a)))
    pb = sorted(set(SPLIT.record_place_keys(b)))
    if not pa or not pb:
        out['reason'] = 'place_missing'
        return out
    if not SPLIT.places_share_chain(sorted(set(pa) | set(pb))):
        out['reason'] = 'place_disagree'
        return out
    if not E.within_event_window(a, b):
        out['reason'] = 'day_outside_window'
        return out
    if E.action_veto(a, b):
        out['reason'] = 'action_veto'
        return out
    if E.hard_veto(a, b):
        out['reason'] = 'hard_veto'
        return out
    alias = SA.subject_alias_match(sa, sb, headlines=headlines,
                                  group_counts=group_counts)
    out['alias'] = alias
    if not alias.get('match'):
        out['reason'] = alias.get('reason') or 'no_alias_match'
        return out
    out.update(merge=True, tag=alias.get('tag') or '',
               reason=alias.get('reason') or 'alias_match')
    return out


def _load_truth():
    import review25_missing_field as R25M
    tp = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
    truth, hand_map = {}, set()
    if tp.exists():
        for p in json.loads(tp.read_text()).get('pairs', []):
            if p.get('linkA') and p.get('linkB'):
                key = tuple(sorted((p['linkA'], p['linkB'])))
                truth[key] = p.get('verdict')
                if (p.get('source') != 'review9_full_audit'
                        and p.get('verdict') == 'correct' and p.get('source')):
                    hand_map.add(key)
    return R25M, truth, hand_map


def _card_gate_bad(cards):
    bad = 0
    for card in cards:
        recs = [r for r in card.get('records') or [] if r.get('articleLink')]
        if len({str(r.get('outlet') or '') for r in recs}) < 2:
            continue
        cf = SPLIT.card_fields(recs)
        if (not SPLIT.actions_compatible(cf['actions'])
                or not SPLIT.objects_related(cf['objects'])
                or not SPLIT.places_share_chain(cf['places'])):
            bad += 1
    return bad


def _largest_and_outlet(cards):
    largest = 0
    max_out = 0
    for c in cards:
        recs = [r for r in c.get('records') or [] if r.get('articleLink')]
        if not recs:
            continue
        outs = Counter(str(r.get('outlet') or '') for r in recs)
        if len(outs) < 2:
            continue
        largest = max(largest, len({r['articleLink'] for r in recs}))
        max_out = max(max_out, max(outs.values()))
    return largest, max_out


def merge_cards_subject_alias(cards, enforce_guard=True):
    if not cards:
        return cards
    rows = []
    for ci, card in enumerate(cards):
        recs = sorted(
            [r for r in card.get('records') or [] if r.get('articleLink')],
            key=lambda r: (str(r.get('published') or ''),
                           str(r.get('articleLink') or '')))
        if not recs:
            continue
        rows.append({
            'cardIndex': ci,
            'rep': recs[0],
            'records': recs,
            'outlet': recs[0].get('outlet'),
            'published': E._published_dt(recs[0]),
            'headlines': [str(r.get('title') or '') for r in recs
                          if r.get('title')],
        })
    if len(rows) < 2:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0})
        return cards

    # Fan-out cap: count how many current cards (groups) contain each
    # normalised subject string.  More than 3 groups rejects that alias ground.
    group_counts = {}
    for row in rows:
        keys = set()
        for rec in row['records']:
            if _subject_present(rec):
                keys.add(SA.subject_key(rec.get('subject')))
        for key in keys:
            group_counts[key] = group_counts.get(key, 0) + 1

    # Index rows by normalised stored subject string so the scan only checks
    # plausible alias pairs, not every card pair in the 72h window.
    for ri, row in enumerate(rows):
        row['rowIndex'] = ri
        rep = row['rep']
        row['subjectKey'] = (SA.subject_key(rep.get('subject'))
                             if _subject_present(rep) else '')
        row['isRole'] = (SA.is_role_subject(rep.get('subject'))
                         if _subject_present(rep) else False)
        row['repSubjectKey'] = (rep.get('subject') or {}).get('key')
    key_rows = {}
    for row in rows:
        if row['subjectKey']:
            key_rows.setdefault(row['subjectKey'], []).append(row)
    keys = sorted(key_rows)
    token_index = {}
    for k in keys:
        for t in set(k.split()):
            token_index.setdefault(t, []).append(k)
    role_keys = {r['subjectKey'] for r in rows
                 if r.get('subjectKey') and r.get('isRole')}
    candidate_keys = set()
    for k in keys:
        others = set()
        for t in set(k.split()):
            others.update(token_index.get(t, []))
        for o in others:
            candidate_keys.add((k, o) if k <= o else (o, k))
        if k in role_keys:
            for o in keys:
                candidate_keys.add((k, o) if k <= o else (o, k))

    accepted = []
    seen = set()
    for k1, k2 in sorted(candidate_keys):
        for a in key_rows[k1]:
            for b in key_rows[k2]:
                if a['rowIndex'] >= b['rowIndex']:
                    continue
                pa, pb = a['published'], b['published']
                if not pa or not pb:
                    continue
                if abs((pb - pa).total_seconds()) / 3600.0 > WINDOW_HOURS:
                    continue
                if a['outlet'] == b['outlet']:
                    continue
                rep_a, rep_b = a['rep'], b['rep']
                if (a['repSubjectKey'], (rep_a.get('subject') or {}).get('type')) == \
                        (b['repSubjectKey'], (rep_b.get('subject') or {}).get('type')):
                    continue
                if not E.within_event_window(rep_a, rep_b):
                    continue
                if E.merge_predicate(rep_a, rep_b).get('decision') == 'merge':
                    continue
                headlines = a['headlines'] + b['headlines']
                dec = can_alias_merge(rep_a, rep_b, headlines=headlines,
                                      group_counts=group_counts)
                if not dec.get('merge'):
                    continue
                left, right = sorted((a['cardIndex'], b['cardIndex']))
                key = (left, right)
                if key in seen:
                    continue
                seen.add(key)
                accepted.append((dec, a, b))
    if not accepted:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0})
        return cards

    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for _dec, a, b in accepted:
        parent.setdefault(a['cardIndex'], a['cardIndex'])
        parent.setdefault(b['cardIndex'], b['cardIndex'])
        union(a['cardIndex'], b['cardIndex'])
    comps = {}
    for ci in list(parent):
        comps.setdefault(find(ci), set()).add(ci)
    dropped = set()
    new_cards = []
    accepted_tags = []
    for root, members in sorted(comps.items(), key=lambda kv: min(kv[1])):
        if len(members) < 2:
            continue
        recs = []
        template = None
        tags = []
        for _dec, a, b in accepted:
            if a['cardIndex'] in members and b['cardIndex'] in members:
                tags.append(_dec.get('tag') or '')
                accepted_tags.append({
                    'cardA': a['cardIndex'], 'cardB': b['cardIndex'],
                    'linkA': a['rep'].get('articleLink'),
                    'linkB': b['rep'].get('articleLink'),
                    'subjectA': (a['rep'].get('subject') or {}).get('key'),
                    'subjectB': (b['rep'].get('subject') or {}).get('key'),
                    'tag': _dec.get('tag') or '',
                })
        for ci in sorted(members):
            card = cards[ci]
            template = template or card
            recs.extend([r for r in card.get('records') or []
                         if r.get('articleLink')])
            dropped.add(ci)
        recs.sort(key=lambda r: (str(r.get('published') or ''),
                                 str(r.get('articleLink') or '')))
        new_card = SPLIT._write_card(
            template, recs, 'alias_%d' % (len(new_cards) + 1))
        SPLIT._refresh_card(new_card)
        tag_text = ' | '.join(sorted({t for t in tags if t}))
        if tag_text:
            new_card['subjectAlias'] = tag_text
        new_cards.append(new_card)
    if not new_cards:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0})
        return cards
    merged_cards = [c for ci, c in enumerate(cards) if ci not in dropped]
    merged_cards.extend(new_cards)

    R25M, truth, hand_map = _load_truth()
    before = R25M._wrong_pairs(cards, truth, hand_map)
    after = R25M._wrong_pairs(merged_cards, truth, hand_map)
    new_wrong = sorted(after - before)
    largest, max_out = _largest_and_outlet(merged_cards)
    gate_bad = _card_gate_bad(merged_cards)
    ok = (len(after) <= MAX_WRONG and not new_wrong
          and largest <= MAX_COMPONENT_RECORDS
          and max_out <= MAX_OUTLET_RECORDS
          and gate_bad == 0)
    LAST_GUARD.clear()
    LAST_GUARD.update({
        'ok': bool(ok), 'candidatePairs': len(accepted),
        'acceptedEdges': len(accepted), 'mergedComponents': len(new_cards),
        'wrongBefore': len(before), 'wrongAfter': len(after),
        'newWrongPairs': new_wrong,
        'largestComponent': largest, 'maxOutletRecords': max_out,
        'cardGateBad': gate_bad,
        'limitWrong': MAX_WRONG,
        'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS,
        'acceptedTags': accepted_tags,
    })
    if enforce_guard and not ok:
        return cards
    return merged_cards
