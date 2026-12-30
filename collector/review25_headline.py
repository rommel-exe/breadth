#!/usr/bin/env python3
"""Review 25 exact-headline identity ground, behind a hard guard.

Rule kept: two straight-news records from different outlets with the same
normalised headline are an identity ground, but only when hard fields do not
disagree (same action when both present, no subject/place conflict, same event
window).  This is not a headline-only merge.  Records that share a headline but
disagree on a hard field stay apart.

Normalisation: lowercase, collapse spaces, and strip the outlet's own prefix or
suffix when it is separated by |, -, en dash, em dash or :.

Guard: headline fan-out cap (at most 6 records per exact headline), no chaining
across different headlines, no new wrong pair, wrong <= 4, largest component
<= 40, one outlet <= 8.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_HEADLINE_RECORDS = 6
MAX_WRONG = 4
MAX_COMPONENT_RECORDS = 40
MAX_OUTLET_RECORDS = 8
LAST_GUARD = {}

OUTLET_NAMES = {
    'advertiser': ('The Advertiser',),
    'afr': ('Australian Financial Review',),
    'canberra-times': ('The Canberra Times',),
    'courier-mail': ('The Courier-Mail',),
    'daily-telegraph': ('The Daily Telegraph',),
    'guardian-au': ('Guardian Australia',),
    'herald-sun': ('Herald Sun',),
    'mercury': ('The Mercury',),
    'smh': ('The Sydney Morning Herald',),
    'the-age': ('The Age',),
    'the-australian': ('The Australian',),
    'the-west-australian': ('The West Australian',),
}


def outlet_name_variants(outlet: str) -> set[str]:
    slug = str(outlet or '').replace('-', ' ').strip().lower()
    names = {slug} if slug else set()
    for name in OUTLET_NAMES.get(str(outlet or ''), ()):  # canonical names
        names.add(name.lower())
        if name.startswith('The '):
            names.add(name[4:].lower())
    return {n for n in names if n}


def normalize_headline(title: str, outlet: str = '') -> str:
    s = str(title or '').lower()
    s = re.sub(r'\s+', ' ', s).strip()
    for name in sorted(outlet_name_variants(outlet), key=len, reverse=True):
        n = re.escape(name)
        s = re.sub(r'^\s*' + n + r'\s*(?:\||-|\u2013|\u2014|:)\s*', '', s)
        s = re.sub(r'\s*(?:\||-|\u2013|\u2014|:)\s*' + n + r'\s*$', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def headline_tokens(title: str) -> list[str]:
    return re.findall(r'[a-z0-9]+', str(title or '').lower())


def _place_keys(rec):
    """All effective place keys for a record (stored place plus event fields)."""
    import event as E
    ev = rec.get('_eventFields')
    if not isinstance(ev, dict):
        ev = E.event_fields(rec)
    vals = []
    p = rec.get('place') or {}
    if isinstance(p, dict):
        vals.extend([p.get('key'), p.get('text')])
    vals.extend([ev.get('placeLocality'), ev.get('placeRegion')])
    sub = rec.get('subject') or {}
    if sub.get('type') == 'place':
        vals.append(sub.get('key') or sub.get('surface'))
    out = set()
    for v in vals:
        if v:
            k = E.normalize_place_key(str(v))
            if k:
                out.add(k)
    return out


def hard_fields_agree(a, b):
    """True when two records do not disagree on a hard field."""
    import event as E
    if a.get('pieceType') != 'straight_news' or b.get('pieceType') != 'straight_news':
        return False
    if E.hard_veto(a, b) or E.action_veto(a, b):
        return False
    if not E.within_event_window(a, b):
        return False
    aa, bb = a.get('action') or '', b.get('action') or ''
    if aa in ('none', 'other'):
        aa = ''
    if bb in ('none', 'other'):
        bb = ''
    if aa and bb and aa != bb:
        return False
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    if sa.get('key') and sb.get('key') and (sa.get('type'), sa.get('key')) != (sb.get('type'), sb.get('key')):
        return False
    pa, pb = _place_keys(a), _place_keys(b)
    # A place disagreement is a hard-field disagreement: stay apart.
    if pa and pb and pa != pb:
        return False
    # Each record's own effective places must be one place chain; otherwise
    # joining it would create a mixed-place card.
    try:
        import sys
        tools = str(ROOT / 'tools')
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import split_mixed_cards as SPLIT
        for rec in (a, b):
            if not SPLIT.places_share_chain(sorted(SPLIT.record_place_keys(rec))):
                return False
    except Exception:
        pass
    return True


def _load_truth(truth_path=None):
    import sys
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import review25_missing_field as R25M
    tp = Path(truth_path) if truth_path else ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
    truth = {}
    hand_map = set()
    if tp.exists():
        try:
            for p in json.loads(tp.read_text()).get('pairs', []):
                if p.get('linkA') and p.get('linkB'):
                    key = tuple(sorted((p['linkA'], p['linkB'])))
                    truth[key] = p.get('verdict')
                    if (p.get('source') != 'review9_full_audit' and p.get('verdict') == 'correct'
                            and p.get('source')):
                        hand_map.add(key)
        except Exception:
            truth = {}
    return truth, hand_map


def merge_cards_exact_headline(cards, enforce_guard=True, truth_path=None,
                               max_headline_records=MAX_HEADLINE_RECORDS):
    """Merge cards on an exact normalised headline, guarded and field-checked."""
    if not cards:
        return cards
    # Only cards whose records all share one normalised headline can join.
    card_heads = []
    bucket_cards = {}
    bucket_records = {}
    for i, c in enumerate(cards):
        recs = [r for r in c.get('records') or [] if r.get('articleLink')]
        heads = {normalize_headline(r.get('title') or '', r.get('outlet') or '') for r in recs}
        if not recs or len(heads) != 1:
            card_heads.append('')
            continue
        h = next(iter(heads))
        if not h:
            card_heads.append('')
            continue
        card_heads.append(h)
        bucket_cards.setdefault(h, []).append(i)
        bucket_records.setdefault(h, set()).update(r.get('articleLink') for r in recs)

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

    accepted_edges = 0
    for h, members in bucket_cards.items():
        if len(members) < 2:
            continue
        if len(bucket_records.get(h, ())) > max_headline_records:
            continue
        for x in range(len(members)):
            i = members[x]
            ra = [r for r in cards[i].get('records') or [] if r.get('articleLink')]
            for y in range(x + 1, len(members)):
                j = members[y]
                rb = [r for r in cards[j].get('records') or [] if r.get('articleLink')]
                # Require a cross-outlet pair, and no hard-field disagreement
                # for every cross-card record pair.
                cross_outlet = any((a.get('outlet') or '') != (b.get('outlet') or '')
                                   for a in ra for b in rb)
                if not cross_outlet:
                    continue
                if all(hard_fields_agree(a, b) for a in ra for b in rb):
                    union(i, j)
                    accepted_edges += 1
    comps = {}
    for i in range(len(cards)):
        comps.setdefault(find(i), []).append(i)
    if all(len(v) == 1 for v in comps.values()):
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'mergedComponents': 0, 'acceptedEdges': 0,
                           'newWrongPairs': []})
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
    truth, hand_map = _load_truth(truth_path)
    import sys
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import review25_missing_field as R25M
    before = R25M._wrong_pairs(cards, truth, hand_map)
    after = R25M._wrong_pairs(new_cards, truth, hand_map)
    new_wrong = sorted(after - before)
    ok = (not new_wrong) and len(after) <= MAX_WRONG and max_comp <= MAX_COMPONENT_RECORDS and max_out <= MAX_OUTLET_RECORDS
    LAST_GUARD.clear()
    LAST_GUARD.update({
        'ok': bool(ok), 'mergedComponents': sum(1 for v in comps.values() if len(v) > 1),
        'acceptedEdges': accepted_edges,
        'wrongBefore': len(before), 'wrongAfter': len(after),
        'newWrongPairs': new_wrong, 'largestComponent': max_comp,
        'maxOutletRecords': max_out, 'maxHeadlineRecords': max_headline_records,
        'limitWrong': MAX_WRONG, 'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS,
    })
    if enforce_guard and not ok:
        return cards
    return new_cards
