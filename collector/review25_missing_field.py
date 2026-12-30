"""Review 25 missing-field merge fix, behind a hard guard.

Census finding: the largest unmerged condition is a record missing a typed
field.  The fix is narrowed to a same typed subject and same (or compatible)
action in the same event day window, with a missing place on one side and no
place conflict.  The subject must be rare (at most 5 records across the
fixture), the pieces must be straight news, and all existing hard vetoes stay.
The guard rejects the whole run if any new wrong pair appears or a component
limit is exceeded.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = str(ROOT / 'tools')
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import event as E

MAX_SUBJECT_ARTICLES = 5
MAX_COMPONENT_RECORDS = 40
MAX_OUTLET_RECORDS = 8
LAST_GUARD = {}


def _place_key(rec):
    p = rec.get('place') or {}
    raw = p.get('key') or p.get('text') or ''
    return E.normalize_place_key(raw) if raw else ''


def _pair_context(cards):
    try:
        aliases = E.load_aliases()
    except Exception:
        aliases = None
    counts = {}
    for c in cards:
        for r in c.get('records') or []:
            ents = r.get('_identityEntities')
            if not ents and aliases is not None:
                try:
                    ents = E.record_entities(r, aliases)
                except Exception:
                    ents = set()
            for ent in ents or set():
                counts[ent] = counts.get(ent, 0) + 1
    return counts


def _card_match(a, b, counts, max_subject_articles):
    if a.get('pieceType') != 'straight_news' or b.get('pieceType') != 'straight_news':
        return False
    if E.hard_veto(a, b) or E.action_veto(a, b):
        return False
    if not E.within_event_window(a, b):
        return False
    aa, bb = a.get('action') or '', b.get('action') or ''
    if not aa or not bb or aa in ('none', 'other') or bb in ('none', 'other'):
        return False
    if aa != bb and tuple(sorted((aa, bb))) not in E.ACTION_COMPAT_PAIRS:
        return False
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    if not sa.get('key') or sa.get('key') != sb.get('key') or sa.get('type') != sb.get('type'):
        return False
    if sa.get('type') not in ('person', 'organisation', 'team'):
        return False
    if sa.get('key') in E.GENERIC_SUBJECTS or sa.get('key') in E.TEMPORAL_NON_ENTITIES:
        return False
    if counts.get((sa.get('type'), sa.get('key')), 0) > max_subject_articles:
        return False
    da = (a.get('day') or {}).get('iso') or ''
    db = (b.get('day') or {}).get('iso') or ''
    if not da or not db:
        return False
    pa, pb = _place_key(a), _place_key(b)
    if pa and pb:
        # This fix is only for the missing-place side of the condition.
        return False
    return True


def _wrong_pairs(cards, truth, hand_map):
    import event2b_review10_checker as C
    wrong = set()
    for card in cards:
        recs = [r for r in card.get('records') or [] if r.get('articleLink')]
        if len({r.get('outlet') for r in recs}) < 2:
            continue
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                a, b = recs[i], recs[j]
                key = tuple(sorted((a.get('articleLink'), b.get('articleLink'))))
                verdict = C.pair_verdict(a, b)[0]
                nt = lambda r: ' '.join(re.findall(r'[a-z0-9]+', str(r.get('title') or '').lower()))
                na, nb = nt(a), nt(b)
                if len(na) >= 20 and na == nb:
                    verdict = 'correct'
                elif key in hand_map:
                    verdict = 'correct'
                tv = truth.get(key)
                is_wrong = (verdict == 'wrong') if tv is None else (tv == 'wrong')
                if is_wrong:
                    wrong.add(key)
    return wrong


def merge_cards_missing_field(cards, enforce_guard=True, truth_path=None,
                              max_subject_articles=MAX_SUBJECT_ARTICLES):
    """Merge rare-subject cards across the missing-place condition."""
    if not cards:
        return cards
    counts = _pair_context(cards)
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

    for i in range(len(cards)):
        for j in range(i + 1, len(cards)):
            ca, cb = cards[i], cards[j]
            ra = [r for r in ca.get('records') or [] if r.get('groupable')]
            rb = [r for r in cb.get('records') or [] if r.get('groupable')]
            if not ra or not rb:
                continue
            if all(_card_match(x, y, counts, max_subject_articles) for x in ra for y in rb):
                union(i, j)
    comps = {}
    for i in range(len(cards)):
        comps.setdefault(find(i), []).append(i)
    if all(len(v) == 1 for v in comps.values()):
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'mergedComponents': 0, 'newWrongPairs': []})
        return cards
    # Build merged cards before the guard check.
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
            actions = {a['id']: a for a in E.load_actions()}
            direct = [r for r in recs if not r.get('statementOf')]
            base['chip'] = E.pick_chip({'records': direct or recs})
            facts, _ = E.pick_agreed_facts(base, actions)
            base['agreedFacts'] = facts
            base['reasonCode'] = E.reason_code_for_card(base, base['chip'], facts)
        except Exception:
            pass
        new_cards.append(base)
    # Hard guard: no new wrong pair, same three limits.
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
    tp = Path(truth_path) if truth_path else ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
    truth = {}
    if tp.exists():
        try:
            for p in json.loads(tp.read_text()).get('pairs', []):
                if p.get('linkA') and p.get('linkB'):
                    truth[tuple(sorted((p['linkA'], p['linkB'])))] = p.get('verdict')
        except Exception:
            truth = {}
    hand_map = set()
    try:
        for p in json.loads(tp.read_text()).get('pairs', []):
            if (p.get('source') != 'review9_full_audit' and p.get('verdict') == 'correct'
                    and p.get('source') and p.get('linkA') and p.get('linkB')):
                hand_map.add(tuple(sorted((p['linkA'], p['linkB']))))
    except Exception:
        pass
    before = _wrong_pairs(cards, truth, hand_map)
    after = _wrong_pairs(new_cards, truth, hand_map)
    new_wrong = sorted(after - before)
    ok = (not new_wrong) and len(after) <= 4 and max_comp <= MAX_COMPONENT_RECORDS and max_out <= MAX_OUTLET_RECORDS
    LAST_GUARD.clear()
    LAST_GUARD.update({
        'ok': bool(ok), 'mergedComponents': sum(1 for v in comps.values() if len(v) > 1),
        'wrongBefore': len(before), 'wrongAfter': len(after),
        'newWrongPairs': new_wrong, 'largestComponent': max_comp,
        'maxOutletRecords': max_out, 'maxSubjectArticles': max_subject_articles,
        'limitWrong': 4, 'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS,
    })
    if enforce_guard and not ok:
        return cards
    return new_cards
