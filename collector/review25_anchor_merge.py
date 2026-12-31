#!/usr/bin/env python3
"""Review 25 shared rare-anchor merge path, added behind the unchanged guard.

The anchor path is added after the existing hard-field path.  It only joins
cross-outlet articles on different cards when:
  * both places are known and they are equal or in an ancestor chain first,
  * the day is inside today's event window,
  * the articles share at least min_shared rare anchors,
  * at least one shared anchor is a proper-noun anchor (not a number only).
Stored values are never changed.  The unchanged guard can return base cards.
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

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from place_hierarchy import normalize_place_key, place_known, places_conflict  # noqa: E402


def _place_veto(a, b):
    pa = [normalize_place_key(k) for k in SPLIT.record_place_keys(a)
          if place_known(k)]
    pb = [normalize_place_key(k) for k in SPLIT.record_place_keys(b)
          if place_known(k)]
    if not pa or not pb:
        return False
    # Veto only when every known place pair genuinely conflicts (neither
    # ancestor nor equal).  One compatible pair keeps the pair open.
    return all(places_conflict(ka, kb) for ka in pa for kb in pb)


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


def build_documents(cards, bodytext_rows=None):
    recs = []
    for c in cards:
        recs.extend(r for r in c.get('records') or [] if r.get('articleLink'))
    return A.documents_from_records(recs, bodytext_rows)


def merge_cards_anchors(cards, min_shared=A.DEFAULT_MIN_SHARED,
                        df_cap=A.DEFAULT_DF_CAP, enforce_guard=True,
                        anchor_index=None, docs_by_id=None, documents=None):
    if not cards:
        return cards
    if documents is None:
        if docs_by_id is not None:
            documents = list(docs_by_id.values())
        else:
            documents = build_documents(cards)
    if docs_by_id is None:
        docs_by_id = {d['id']: d for d in documents}
    if anchor_index is None:
        anchor_index = A.build_anchor_index(documents, df_cap=df_cap)

    # Map article link to card index and record.
    rec_by_link = {}
    card_of_link = {}
    for ci, card in enumerate(cards):
        for rec in card.get('records') or []:
            link = rec.get('articleLink')
            if link:
                rec_by_link[link] = rec
                card_of_link[link] = ci

    # Collect shared anchors per article pair from rare-anchor postings.
    postings = {}
    for link, entries in anchor_index.items():
        if link not in card_of_link:
            continue
        for e in entries:
            postings.setdefault(e['anchor'], []).append(link)
    pair_shared = {}
    for anchor, links in postings.items():
        # remove duplicate links if any, keep deterministic order
        links = sorted(set(links))
        if len(links) < 2:
            continue
        for i in range(len(links)):
            la = links[i]
            ca = card_of_link[la]
            oa = (rec_by_link.get(la) or {}).get('outlet')
            for j in range(i + 1, len(links)):
                lb = links[j]
                cb = card_of_link[lb]
                if ca == cb:
                    continue
                ob = (rec_by_link.get(lb) or {}).get('outlet')
                if not oa or oa == ob:
                    continue
                key = (la, lb) if la < lb else (lb, la)
                pair_shared.setdefault(key, set()).add(anchor)

    accepted_pairs = []
    for (la, lb), shared in sorted(pair_shared.items()):
        if len(shared) < max(1, int(min_shared)):
            continue
        proper = [x for x in shared if not x.startswith('num:')]
        if not proper:
            continue
        ra, rb = rec_by_link.get(la), rec_by_link.get(lb)
        if not ra or not rb:
            continue
        # Veto rule is applied first.
        if _place_veto(ra, rb):
            continue
        if not E.within_event_window(ra, rb):
            continue
        pa, pb = E._published_dt(ra), E._published_dt(rb)
        if pa and pb and abs((pb - pa).total_seconds()) / 3600.0 > WINDOW_HOURS:
            continue
        # Keep existing hard vetoes such as opinion/live-blog and place/water.
        if E.hard_veto(ra, rb):
            continue
        ca, cb = card_of_link[la], card_of_link[lb]
        # Keep the card gate: two cards may join only if their combined card
        # fields stay compatible (actions, objects, place chain).
        recs_a = [r for r in cards[ca].get('records') or [] if r.get('articleLink')]
        recs_b = [r for r in cards[cb].get('records') or [] if r.get('articleLink')]
        cf = SPLIT.card_fields(recs_a + recs_b)
        if (not SPLIT.actions_compatible(cf['actions'])
                or not SPLIT.objects_related(cf['objects'])
                or not SPLIT.places_share_chain(cf['places'])):
            continue
        shared_entries = []
        ea = A.anchor_entries_to_map(anchor_index.get(la, []))
        eb = A.anchor_entries_to_map(anchor_index.get(lb, []))
        for anchor in sorted(shared):
            shared_entries.append({
                'anchor': anchor,
                'df': ea.get(anchor, {}).get('df', 0),
                'dfB': eb.get(anchor, {}).get('df', 0),
                'fieldSourceA': ea.get(anchor, {}).get('fieldSource', ''),
                'fieldSourceB': eb.get(anchor, {}).get('fieldSource', ''),
            })
        left, right = sorted((ca, cb))
        accepted_pairs.append({
            'cards': [left, right],
            'linkA': la, 'linkB': lb,
            'sharedAnchors': shared_entries,
            'properCount': len(proper),
        })

    if not accepted_pairs:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0,
                           'minSharedAnchors': min_shared, 'dfCap': df_cap})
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

    for p in accepted_pairs:
        ca, cb = p['cards']
        parent.setdefault(ca, ca)
        parent.setdefault(cb, cb)
        union(ca, cb)
    comps = {}
    for ci in list(parent):
        comps.setdefault(find(ci), set()).add(ci)
    dropped = set()
    new_cards = []
    for root, members in sorted(comps.items(), key=lambda kv: min(kv[1])):
        if len(members) < 2:
            continue
        recs = []
        template = None
        tags = []
        for p in accepted_pairs:
            if p['cards'][0] in members and p['cards'][1] in members:
                tags.append(p)
        for ci in sorted(members):
            card = cards[ci]
            template = template or card
            recs.extend([r for r in card.get('records') or []
                         if r.get('articleLink')])
            dropped.add(ci)
        recs.sort(key=lambda r: (str(r.get('published') or ''),
                                 str(r.get('articleLink') or '')))
        new_card = SPLIT._write_card(
            template, recs, 'anchor_%d' % (len(new_cards) + 1))
        SPLIT._refresh_card(new_card)
        anchors = sorted({x['anchor'] for p in tags
                          for x in p['sharedAnchors']})
        new_card['anchorShared'] = anchors
        new_cards.append(new_card)
    if not new_cards:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0,
                           'minSharedAnchors': min_shared, 'dfCap': df_cap})
        return cards
    merged_cards = [c for ci, c in enumerate(cards) if ci not in dropped]
    merged_cards.extend(new_cards)
    largest, max_out = _largest_and_outlet(merged_cards)
    gate_bad = _card_gate_bad(merged_cards)
    if largest > MAX_COMPONENT_RECORDS or max_out > MAX_OUTLET_RECORDS or gate_bad:
        LAST_GUARD.clear()
        LAST_GUARD.update({
            'ok': False, 'minSharedAnchors': min_shared, 'dfCap': df_cap,
            'candidatePairs': len(accepted_pairs),
            'acceptedEdges': len(accepted_pairs),
            'mergedComponents': len(new_cards),
            'wrongBefore': None, 'wrongAfter': None, 'newWrongPairs': None,
            'largestComponent': largest, 'maxOutletRecords': max_out,
            'cardGateBad': gate_bad,
            'limitWrong': MAX_WRONG,
            'limitLargestComponent': MAX_COMPONENT_RECORDS,
            'limitMaxOutletRecords': MAX_OUTLET_RECORDS,
            'acceptedPairs': accepted_pairs,
            'earlyRefuse': 'largestComponent > 40 or maxOutlet > 8 or card gate bad > 0',
        })
        if enforce_guard:
            return cards
        return merged_cards

    R25M, truth, hand_map = _load_truth()
    before = R25M._wrong_pairs(cards, truth, hand_map)
    after = R25M._wrong_pairs(merged_cards, truth, hand_map)
    new_wrong = sorted(after - before)
    ok = (len(after) <= MAX_WRONG and not new_wrong
          and largest <= MAX_COMPONENT_RECORDS
          and max_out <= MAX_OUTLET_RECORDS
          and gate_bad == 0)
    LAST_GUARD.clear()
    LAST_GUARD.update({
        'ok': bool(ok), 'minSharedAnchors': min_shared, 'dfCap': df_cap,
        'candidatePairs': len(accepted_pairs),
        'acceptedEdges': len(accepted_pairs),
        'mergedComponents': len(new_cards),
        'wrongBefore': len(before), 'wrongAfter': len(after),
        'newWrongPairs': new_wrong,
        'largestComponent': largest, 'maxOutletRecords': max_out,
        'cardGateBad': gate_bad,
        'limitWrong': MAX_WRONG,
        'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS,
        'acceptedPairs': accepted_pairs,
    })
    if enforce_guard and not ok:
        return cards
    return merged_cards
