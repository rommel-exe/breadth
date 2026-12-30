#!/usr/bin/env python3
"""Review 25 attempt: widen the event window by one day only when subject,
action and place agree exactly.  Guarded like the other rules."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA_HOURS = 24
MAX_WRONG = 4
MAX_COMPONENT_RECORDS = 40
MAX_OUTLET_RECORDS = 8
LAST_GUARD = {}


def _valid_action(rec):
    a = rec.get('action') or ''
    return a not in ('', 'none', 'other')


def _subject_key(rec):
    s = rec.get('subject') or {}
    return (s.get('type') or '', s.get('key') or '')


def _place_keys(rec):
    try:
        import sys
        tools = str(ROOT / 'tools')
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import split_mixed_cards as SPLIT
        return tuple(sorted(set(SPLIT.record_place_keys(rec))))
    except Exception:
        p = rec.get('place') or {}
        k = p.get('key') or p.get('text') or ''
        return (k,) if k else ()


def day_window_match(a, b, extra_hours=EXTRA_HOURS):
    import event as E
    if (a.get('pieceType') or 'straight_news') != 'straight_news':
        return False
    if (b.get('pieceType') or 'straight_news') != 'straight_news':
        return False
    sa, sb = _subject_key(a), _subject_key(b)
    if not sa[1] or sa != sb or sa[0] not in ('person', 'organisation', 'team', 'place', 'country'):
        return False
    if sa[1] in getattr(E, 'GENERIC_SUBJECTS', set()) or sa[1] in getattr(E, 'TEMPORAL_NON_ENTITIES', set()):
        return False
    aa, bb = a.get('action') or '', b.get('action') or ''
    if not _valid_action(a) or not _valid_action(b) or aa != bb:
        return False
    pa, pb = _place_keys(a), _place_keys(b)
    if not pa or not pb or pa != pb:
        return False
    if E.hard_veto(a, b) or E.action_veto(a, b):
        return False
    if E.within_event_window(a, b):
        return False
    da, db = E._published_dt(a), E._published_dt(b)
    if not da or not db:
        return False
    hours = E.event_window_hours(a, b) + extra_hours
    return abs((da - db).total_seconds()) / 3600.0 <= hours


def _load_truth():
    import sys
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import review25_missing_field as R25M
    tp = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
    truth, hand_map = {}, set()
    if tp.exists():
        for p in json.loads(tp.read_text()).get('pairs', []):
            if p.get('linkA') and p.get('linkB'):
                key = tuple(sorted((p['linkA'], p['linkB'])))
                truth[key] = p.get('verdict')
                if (p.get('source') != 'review9_full_audit' and p.get('verdict') == 'correct'
                        and p.get('source')):
                    hand_map.add(key)
    return R25M, truth, hand_map


def merge_cards_day_window(cards, enforce_guard=True, extra_hours=EXTRA_HOURS):
    if not cards:
        return cards
    parent = list(range(len(cards)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    candidate_pairs = 0
    accepted_edges = 0
    for i in range(len(cards)):
        ra = [r for r in cards[i].get('records') or [] if r.get('articleLink')]
        for j in range(i + 1, len(cards)):
            rb = [r for r in cards[j].get('records') or [] if r.get('articleLink')]
            matched = False
            for a in ra:
                for b in rb:
                    if (a.get('outlet') or '') == (b.get('outlet') or ''):
                        continue
                    if day_window_match(a, b, extra_hours):
                        candidate_pairs += 1
                        matched = True
            if matched:
                union(i, j)
                accepted_edges += 1
    comps = {}
    for i in range(len(cards)):
        comps.setdefault(find(i), []).append(i)
    if all(len(v) == 1 for v in comps.values()):
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'candidatePairs': 0, 'acceptedEdges': 0,
                           'mergedComponents': 0, 'newWrongPairs': []})
        return cards
    new_cards = []
    for root, members in comps.items():
        if len(members) == 1:
            new_cards.append(cards[members[0]])
            continue
        recs = []
        for m in members:
            recs.extend(cards[m].get('records') or [])
        recs.sort(key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
        raw = '|'.join(sorted(str(r.get('articleLink') or '') for r in recs))
        base = dict(cards[members[0]])
        base['id'] = 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]
        base['records'] = recs
        base['outlets'] = sorted({r.get('outlet') for r in recs if r.get('outlet')})
        base['ownerGroups'] = sorted({r.get('ownerGroup') for r in recs if r.get('ownerGroup')})
        base['articleCount'] = len(recs)
        first = recs[0]
        base['action'] = first.get('action')
        base['subjectKey'] = (first.get('subject') or {}).get('key', '')
        base['subjectType'] = (first.get('subject') or {}).get('type', '')
        titles = [r.get('title') for r in recs if r.get('title')]
        base['headline'] = titles[0] if titles else base.get('headline', '')
        base['day'] = (first.get('day') or {}).get('iso') if isinstance(first.get('day'), dict) else None
        base['place'] = (first.get('place') or {}).get('text')
        try:
            import event as E
            actions = {a['id']: a for a in E.load_actions()}
            direct = [r for r in recs if not r.get('statementOf')]
            base['chip'] = E.pick_chip({'records': direct or recs})
            facts, _ = E.pick_agreed_facts(base, actions)
            base['agreedFacts'] = facts
            base['reasonCode'] = E.reason_code_for_card(base, base['chip'], facts)
        except Exception:
            pass
        new_cards.append(base)
    max_comp = 0
    max_out = 0
    for c in new_cards:
        recs = [r for r in c.get('records') or [] if r.get('articleLink')]
        if not recs:
            continue
        max_comp = max(max_comp, len({r['articleLink'] for r in recs}))
        outs = {}
        for r in recs:
            o = str(r.get('outlet') or '')
            outs[o] = outs.get(o, 0) + 1
        max_out = max(max_out, max(outs.values() or [0]))
    R25M, truth, hand_map = _load_truth()
    before = R25M._wrong_pairs(cards, truth, hand_map)
    after = R25M._wrong_pairs(new_cards, truth, hand_map)
    new_wrong = sorted(after - before)
    ok = (not new_wrong) and len(after) <= MAX_WRONG and max_comp <= MAX_COMPONENT_RECORDS and max_out <= MAX_OUTLET_RECORDS
    LAST_GUARD.clear()
    LAST_GUARD.update({
        'ok': bool(ok), 'candidatePairs': candidate_pairs, 'acceptedEdges': accepted_edges,
        'mergedComponents': sum(1 for v in comps.values() if len(v) > 1),
        'wrongBefore': len(before), 'wrongAfter': len(after), 'newWrongPairs': new_wrong,
        'largestComponent': max_comp, 'maxOutletRecords': max_out,
        'limitWrong': MAX_WRONG, 'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS, 'extraHours': extra_hours,
    })
    if enforce_guard and not ok:
        return cards
    return new_cards
