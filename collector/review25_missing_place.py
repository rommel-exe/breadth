#!/usr/bin/env python3
"""Review 25 attempt: missing place is unknown, not a disagreement.

Test exactly one change: merge two straight-news cards when one record has a
place and the other has no place, while typed subject and action agree and the
day is inside one event window.  This extends the missing-field fix shape
without requiring the subject to be rare.  Hard vetoes stay hard.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_SUBJECT_ARTICLES = 10 ** 9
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


def missing_place_match(a, b, allow_compat_actions=False):
    import event as E
    if (a.get('pieceType') or 'straight_news') != 'straight_news':
        return False
    if (b.get('pieceType') or 'straight_news') != 'straight_news':
        return False
    if E.hard_veto(a, b) or E.action_veto(a, b):
        return False
    if not E.within_event_window(a, b):
        return False
    sa, sb = _subject_key(a), _subject_key(b)
    if not sa[1] or sa != sb or sa[0] not in ('person', 'organisation', 'team'):
        return False
    if sa[1] in getattr(E, 'GENERIC_SUBJECTS', set()) or sa[1] in getattr(E, 'TEMPORAL_NON_ENTITIES', set()):
        return False
    aa, bb = a.get('action') or '', b.get('action') or ''
    if not _valid_action(a) or not _valid_action(b):
        return False
    if aa != bb:
        if not allow_compat_actions:
            return False
        if tuple(sorted((aa, bb))) not in E.ACTION_COMPAT_PAIRS:
            return False
    pa, pb = _place_keys(a), _place_keys(b)
    # Exactly one side has a place; the missing side is unknown.
    if bool(pa) == bool(pb):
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


def merge_cards_missing_place(cards, enforce_guard=True, allow_compat_actions=False,
                              max_subject_articles=MAX_SUBJECT_ARTICLES):
    if not cards:
        return cards
    # Count subject articles once across the corpus.
    counts = {}
    for c in cards:
        for r in c.get('records') or []:
            if not r.get('articleLink'):
                continue
            sk = _subject_key(r)
            if sk[1]:
                counts[sk] = counts.get(sk, 0) + 1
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
    card_edges = set()
    # Index by typed subject and action so the test stays fast.
    buckets = {}
    for ci, c in enumerate(cards):
        for r in c.get('records') or []:
            if not r.get('articleLink'):
                continue
            if (r.get('pieceType') or 'straight_news') != 'straight_news':
                continue
            sk = _subject_key(r)
            if not sk[1] or sk[0] not in ('person', 'organisation', 'team'):
                continue
            if counts.get(sk, 0) > max_subject_articles:
                continue
            aa = r.get('action') or ''
            if not _valid_action(r):
                continue
            buckets.setdefault((sk, aa), []).append((ci, r))
    keys = list(buckets)
    pairs = [(k, k) for k in keys]
    if allow_compat_actions:
        by_subject = {}
        for sk, aa in keys:
            by_subject.setdefault(sk, []).append(aa)
        for sk, acts in by_subject.items():
            for x in range(len(acts)):
                for y in range(x + 1, len(acts)):
                    if tuple(sorted((acts[x], acts[y]))) in __import__('event').ACTION_COMPAT_PAIRS:
                        pairs.append(((sk, acts[x]), (sk, acts[y])))
    for ka, kb in pairs:
        la = buckets.get(ka, [])
        lb = buckets.get(kb, [])
        if not la or not lb:
            continue
        if ka == kb:
            for x in range(len(la)):
                ci, a = la[x]
                for y in range(x + 1, len(la)):
                    cj, b = la[y]
                    if ci == cj:
                        continue
                    if (a.get('outlet') or '') == (b.get('outlet') or ''):
                        continue
                    if missing_place_match(a, b, allow_compat_actions):
                        candidate_pairs += 1
                        card_edges.add(tuple(sorted((ci, cj))))
        else:
            for ci, a in la:
                for cj, b in lb:
                    if ci == cj:
                        continue
                    if (a.get('outlet') or '') == (b.get('outlet') or ''):
                        continue
                    if missing_place_match(a, b, allow_compat_actions):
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
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS, 'allowCompatActions': allow_compat_actions,
        'maxSubjectArticles': max_subject_articles,
    })
    if enforce_guard and not ok:
        return cards
    return new_cards
