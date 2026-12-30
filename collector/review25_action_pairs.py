#!/usr/bin/env python3
"""Review 25 attempt: add one missing action pair to the stage table.

Post-split guarded test for the blocking cause "action pair not in the table".
One pair is added per run.  All other stage conditions stay: same typed
subject, both straight news, no hard/action veto, same place or both missing,
day within two days, same victim count.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA_STAGE_PAIRS = {('announcement', 'match_result')}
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
        return set(SPLIT.record_place_keys(rec))
    except Exception:
        p = rec.get('place') or {}
        k = p.get('key') or p.get('text') or ''
        return {k} if k else set()


def action_pair_match(a, b, extra_pairs):
    import event as E
    toks = (a.get('action') or '', b.get('action') or '')
    if not all(_valid_action(x) for x in (a, b)) or toks[0] == toks[1]:
        return False
    if tuple(sorted(toks)) not in extra_pairs:
        return False
    if (a.get('pieceType') or 'straight_news') != 'straight_news':
        return False
    if (b.get('pieceType') or 'straight_news') != 'straight_news':
        return False
    sa, sb = _subject_key(a), _subject_key(b)
    if not sa[1] or sa != sb or sa[0] not in ('person', 'organisation', 'team', 'place', 'country'):
        return False
    if sa[1] in getattr(E, 'GENERIC_SUBJECTS', set()) or sa[1] in getattr(E, 'TEMPORAL_NON_ENTITIES', set()):
        return False
    if E.hard_veto(a, b) or E.action_veto(a, b):
        return False
    pa, pb = _place_keys(a), _place_keys(b)
    if pa or pb:
        if pa != pb:
            return False
    da, db = (a.get('day') or {}).get('iso') or '', (b.get('day') or {}).get('iso') or ''
    if not da or not db or E.day_distance(da, db) > 2:
        return False
    if E.victim_profile(a).get('count') != E.victim_profile(b).get('count'):
        return False
    return True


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


def merge_cards_action_pairs(cards, extra_pairs=None, enforce_guard=True):
    if not cards:
        return cards
    extra = set(extra_pairs if extra_pairs is not None else EXTRA_STAGE_PAIRS)
    if not extra:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'candidatePairs': 0, 'acceptedEdges': 0,
                           'mergedComponents': 0, 'newWrongPairs': []})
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

    buckets = {}
    for ci, c in enumerate(cards):
        for r in c.get('records') or []:
            if not r.get('articleLink'):
                continue
            if (r.get('pieceType') or 'straight_news') != 'straight_news':
                continue
            sk = _subject_key(r)
            aa = r.get('action') or ''
            if not sk[1] or not _valid_action(r):
                continue
            buckets.setdefault((sk, aa), []).append((ci, r))
    candidate_pairs = 0
    card_edges = set()
    for pair in sorted(extra):
        a_act, b_act = pair[0], pair[1]
        seen_subj = {sk for (sk, aa) in buckets if aa == a_act}
        for sk in seen_subj:
            la = buckets.get((sk, a_act), [])
            lb = buckets.get((sk, b_act), [])
            if not la or not lb:
                continue
            for ci, a in la:
                for cj, b in lb:
                    if ci == cj:
                        continue
                    if (a.get('outlet') or '') == (b.get('outlet') or ''):
                        continue
                    if action_pair_match(a, b, extra):
                        candidate_pairs += 1
                        card_edges.add(tuple(sorted((ci, cj))))
    accepted_edges = len(card_edges)
    for ci, cj in card_edges:
        union(ci, cj)
    comps = {}
    for i in range(len(cards)):
        comps.setdefault(find(i), []).append(i)
    if all(len(v) == 1 for v in comps.values()):
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'candidatePairs': candidate_pairs,
                           'acceptedEdges': 0, 'mergedComponents': 0,
                           'newWrongPairs': [], 'extraPairs': sorted(extra)})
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
    # Keep the existing card gate: a card must have one action family.
    card_gate_bad = 0
    try:
        import sys
        tools = str(ROOT / 'tools')
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import split_mixed_cards as SPLIT
        for c in new_cards:
            if len(c.get('outlets') or []) < 2:
                continue
            f = SPLIT.card_fields([r for r in c.get('records') or [] if r.get('articleLink')])
            if not SPLIT.actions_compatible(f.get('actions') or []):
                card_gate_bad += 1
    except Exception:
        pass
    ok = ((not new_wrong) and len(after) <= MAX_WRONG and max_comp <= MAX_COMPONENT_RECORDS
          and max_out <= MAX_OUTLET_RECORDS and card_gate_bad == 0)
    LAST_GUARD.clear()
    LAST_GUARD.update({
        'ok': bool(ok), 'candidatePairs': candidate_pairs, 'acceptedEdges': accepted_edges,
        'mergedComponents': sum(1 for v in comps.values() if len(v) > 1),
        'wrongBefore': len(before), 'wrongAfter': len(after), 'newWrongPairs': new_wrong,
        'largestComponent': max_comp, 'maxOutletRecords': max_out,
        'cardGateBadCards': card_gate_bad,
        'limitWrong': MAX_WRONG, 'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS, 'extraPairs': sorted(extra),
    })
    if enforce_guard and not ok:
        return cards
    return new_cards
