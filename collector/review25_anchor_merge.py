#!/usr/bin/env python3
"""Review 25 shared rare-anchor merge path, round 7 mutual-best shape.

The anchor path joins cross-outlet articles on different cards when:
  * both places are known and they are equal or in an ancestor chain first,
  * the day is inside today's event window,
  * existing hard vetoes do not fire,
  * both action classes are known and the action pair table says compatible,
  * the articles share at least min_shared rare anchors,
  * at least one shared anchor is a proper-noun anchor (not a number only).

Round 7 changes the shape of the matching:
  * score each candidate pair by the sum of 1/df over shared anchors
    (or unweighted count when weight_anchors is False),
  * a pair is an edge only when both articles are each other's unique
    highest-scoring candidate in the day window (mutual best),
  * one article takes at most one anchor edge; union-find applies edges one by
    one and refuses an edge that would push a component over 40 records or
    over 8 records from one outlet.

Stored values are never changed.  The unchanged final guard can return base
cards.  No anchor setting is wired unless it passes that guard.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import re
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
import digest as D  # noqa: E402
import event as E  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from place_hierarchy import normalize_place_key, place_known, places_conflict, PLACE_PARENT  # noqa: E402

TITLE_STOP_WORDS = {
    'the', 'and', 'for', 'with', 'from', 'after', 'before', 'into', 'over',
    'under', 'near', 'across', 'between', 'among', 'during', 'while', 'when',
    'where', 'who', 'what', 'why', 'how', 'that', 'this', 'these', 'those',
    'its', 'his', 'her', 'their', 'our', 'are', 'was', 'were', 'been', 'being',
    'has', 'have', 'had', 'not', 'but', 'new', 'old', 'one', 'two', 'three',
    'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'more', 'most',
    'than', 'then', 'about', 'out', 'off', 'up', 'down', 'say', 'says', 'said',
}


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


SPECIFIC_BROAD_PLACES = {
    'africa', 'asia', 'europe', 'north_america', 'south_america',
    'oceania', 'antarctica', 'caribbean', 'middle_east', 'sea',
}


def _specific_places(rec):
    """Known country/region/city keys, excluding broad continent parents."""
    out = []
    for k in SPLIT.record_place_keys(rec):
        key = normalize_place_key(k)
        if not key or key in SPECIFIC_BROAD_PLACES:
            continue
        if key in PLACE_PARENT and place_known(key):
            out.append(key)
    return sorted(set(out))


def _specific_place_conflict(a, b):
    """True when both sides name specific places and every pair conflicts."""
    pa, pb = _specific_places(a), _specific_places(b)
    if not pa or not pb:
        return False
    return all(places_conflict(ka, kb) for ka in pa for kb in pb)


def _known_action(rec):
    v = rec.get('action')
    if isinstance(v, dict):
        v = v.get('key') or v.get('value') or v.get('id')
    s = str(v or '').strip().lower()
    if s in ('', 'none', 'other', 'unknown'):
        return ''
    return s


def _actions_ok(a, b):
    aa, bb = _known_action(a), _known_action(b)
    if not aa or not bb or aa == bb:
        return True
    return SPLIT.actions_compatible([aa, bb])


def _content_words(text):
    return {w for w in re.findall(r'[a-z0-9]+', str(text or '').lower())
            if len(w) >= 3 and w not in TITLE_STOP_WORDS}


def _title_overlap(a, b):
    wa, wb = _content_words(a.get('title')), _content_words(b.get('title'))
    return sorted(wa & wb)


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


def _score_shared(shared, ea, eb, weight_anchors):
    total = 0.0
    for anchor in shared:
        if weight_anchors:
            df = int(ea.get(anchor, {}).get('df')
                     or eb.get(anchor, {}).get('df') or 1)
            total += 1.0 / max(1, df)
        else:
            total += 1.0
    return round(total, 9)


def _stable_wrong_pairs(R25M, cards, truth, hand_map):
    """Wrong pairs with deterministic, strict place matching for guard checks.

    The review checker's _place_chain returns a set, so its first element
    depends on hash seed.  A conflicting place pair can then be labelled
    wrong under some runs and unlabelled under others.  The guard uses strict
    conflict matching so it never passes a merge that can add a wrong pair.
    """
    import event2b_review10_checker as C
    orig = C._places_match
    def stable_places(a, b):
        if not places_conflict(a, b):
            return ['match']
        return []
    C._places_match = stable_places
    try:
        return R25M._wrong_pairs(cards, truth, hand_map)
    finally:
        C._places_match = orig


def merge_cards_anchors(cards, min_shared=A.DEFAULT_MIN_SHARED,
                        df_cap=A.DEFAULT_DF_CAP, enforce_guard=True,
                        anchor_index=None, docs_by_id=None, documents=None,
                        weight_anchors=True, exclude_digests=True,
                        digest_map=None, digest_medians=None,
                        specific_place_veto=True, prominence_chars=300,
                        subject_mode='off'):
    if not cards:
        return cards
    cards = copy.deepcopy(cards)
    if documents is None:
        if docs_by_id is not None:
            documents = list(docs_by_id.values())
        else:
            # Default path uses title plus stored body text.
            documents = build_documents(cards, A.read_bodytexts())
    if docs_by_id is None:
        docs_by_id = {d['id']: d for d in documents}
    if anchor_index is None:
        if subject_mode and subject_mode != 'off':
            anchor_index = A.build_subject_anchor_index(
                documents, df_cap=df_cap, mode=subject_mode)
        else:
            anchor_docs = A.documents_with_prominence(documents,
                                                       prominence_chars)
            anchor_index = A.build_anchor_index(anchor_docs, df_cap=df_cap)
    if exclude_digests:
        if digest_map is None:
            digest_map, _dmeta = D.score_documents(
                documents, medians=digest_medians)
        digest_links = {k for k, v in digest_map.items()
                        if (v.get('isNonEvent', v.get('isDigest'))
                            if isinstance(v, dict) else bool(v))}
    else:
        digest_links = set()

    # Map article link to card index and record.
    rec_by_link = {}
    card_of_link = {}
    for ci, card in enumerate(cards):
        for rec in card.get('records') or []:
            link = rec.get('articleLink')
            if link:
                rec_by_link[link] = rec
                card_of_link[link] = ci

    # A card that already holds a non-event article must not take an anchor
    # edge either: the non-event article would ride along into the merge.
    non_event_cards = {card_of_link[l] for l in digest_links
                       if l in card_of_link}
    if exclude_digests and non_event_cards:
        veto_counts_nonevent = len(non_event_cards)
    else:
        veto_counts_nonevent = 0

    # Collect shared anchors per article pair from rare-anchor postings.
    postings = {}
    for link, entries in anchor_index.items():
        if link not in card_of_link:
            continue
        for e in entries:
            postings.setdefault(e['anchor'], []).append(link)
    pair_shared = {}
    for anchor, links in postings.items():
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

    # Build eligible candidate pairs after all fixed vetoes and thresholds.
    candidates = []
    veto_counts = Counter()
    needed = max(1, int(min_shared))
    for (la, lb), shared in sorted(pair_shared.items()):
        if len(shared) < needed:
            veto_counts['too_few_shared_anchors'] += 1
            continue
        proper = [x for x in shared if not x.startswith('num:')]
        if not proper:
            veto_counts['no_proper_anchor'] += 1
            continue
        ra, rb = rec_by_link.get(la), rec_by_link.get(lb)
        if not ra or not rb:
            continue
        if exclude_digests and (card_of_link.get(la) in non_event_cards
                                or card_of_link.get(lb) in non_event_cards):
            veto_counts['digest_join'] += 1
            veto_counts['non_event_join'] += 1
            continue
        # Place veto is applied first, before the day window and other checks.
        if _place_veto(ra, rb):
            veto_counts['place_veto'] += 1
            continue
        if specific_place_veto and _specific_place_conflict(ra, rb):
            veto_counts['specific_place_veto'] += 1
            continue
        if not E.within_event_window(ra, rb):
            veto_counts['day_window'] += 1
            continue
        pa, pb = E._published_dt(ra), E._published_dt(rb)
        if pa and pb and abs((pb - pa).total_seconds()) / 3600.0 > WINDOW_HOURS:
            veto_counts['day_window'] += 1
            continue
        if E.hard_veto(ra, rb):
            veto_counts['hard_veto'] += 1
            continue
        if not _actions_ok(ra, rb):
            veto_counts['action_incompatible'] += 1
            continue
        ea = A.anchor_entries_to_map(anchor_index.get(la, []))
        eb = A.anchor_entries_to_map(anchor_index.get(lb, []))
        score = _score_shared(shared, ea, eb, weight_anchors)
        shared_entries = []
        for anchor in sorted(shared):
            shared_entries.append({
                'anchor': anchor,
                'df': ea.get(anchor, {}).get('df', 0),
                'dfB': eb.get(anchor, {}).get('df', 0),
                'fieldSourceA': ea.get(anchor, {}).get('fieldSource', ''),
                'fieldSourceB': eb.get(anchor, {}).get('fieldSource', ''),
            })
        ca, cb = card_of_link[la], card_of_link[lb]
        left, right = sorted((ca, cb))
        candidates.append({
            'cards': [left, right],
            'linkA': la, 'linkB': lb,
            'outletA': ra.get('outlet'), 'outletB': rb.get('outlet'),
            'titleA': ra.get('title') or '', 'titleB': rb.get('title') or '',
            'sharedAnchors': shared_entries,
            'properCount': len(proper),
            'score': score,
            'titleOverlapWords': _title_overlap(ra, rb),
            'noTitleContentOverlap': not bool(_title_overlap(ra, rb)),
        })

    # Mutual best: each article picks its unique highest-scoring candidate;
    # an edge exists only when both endpoints pick the same candidate and no
    # article takes more than one anchor edge.
    by_link = {}
    for cand in candidates:
        by_link.setdefault(cand['linkA'], []).append(cand)
        by_link.setdefault(cand['linkB'], []).append(cand)
    best_for = {}
    for link, cands in by_link.items():
        cands.sort(key=lambda c: (-c['score'], c['linkA'], c['linkB']))
        if len(cands) > 1 and abs(cands[0]['score'] - cands[1]['score']) < 1e-9:
            best_for[link] = None  # tie: no single highest-scoring partner
        else:
            best_for[link] = cands[0]
    mutual_edges = []
    for cand in candidates:
        if (best_for.get(cand['linkA']) is cand
                and best_for.get(cand['linkB']) is cand):
            mutual_edges.append(cand)
    mutual_edges.sort(key=lambda c: (-c['score'], c['linkA'], c['linkB']))

    # Union-find applied edge by edge.  Refuse an edge that would push a
    # component over the record limit or outlet limit.  One article takes at
    # most one edge because mutual edges already give every link one choice.
    parent = {i: i for i in range(len(cards))}
    comp_links = {}
    comp_outlets = {}
    comp_records = {}
    for ci, card in enumerate(cards):
        links = []
        seen = set()
        outlets = Counter()
        recs = []
        for rec in card.get('records') or []:
            link = rec.get('articleLink')
            if not link or link in seen:
                continue
            seen.add(link)
            links.append(link)
            recs.append(rec)
            outlets[str(rec.get('outlet') or '')] += 1
        comp_links[ci] = set(links)
        comp_outlets[ci] = outlets
        comp_records[ci] = recs

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    accepted_pairs = []
    refused_by_merge_guard = 0
    refused_by_component_guard = 0
    refused_by_card_gate = 0
    merge_guard_refusals = []
    for edge in mutual_edges:
        ca, cb = edge['cards']
        ra, rb = find(ca), find(cb)
        if ra == rb:
            accepted_pairs.append(edge)
            continue
        new_links = comp_links[ra] | comp_links[rb]
        new_outlets = comp_outlets[ra] + comp_outlets[rb]
        max_out = max(new_outlets.values()) if new_outlets else 0
        if len(new_links) > MAX_COMPONENT_RECORDS or max_out > MAX_OUTLET_RECORDS:
            refused_by_merge_guard += 1
            refused_by_component_guard += 1
            merge_guard_refusals.append({
                'linkA': edge['linkA'], 'linkB': edge['linkB'],
                'reason': 'component_or_outlet_limit',
                'componentRecords': len(new_links),
                'componentMaxOutlet': max_out,
                'outlet': str(edge.get('outletA') or edge.get('outletB') or ''),
            })
            continue
        # Apply the existing card gate as the edge is applied, not only after.
        new_recs = comp_records[ra] + comp_records[rb]
        cf = SPLIT.card_fields(new_recs)
        if (not SPLIT.actions_compatible(cf['actions'])
                or not SPLIT.objects_related(cf['objects'])
                or not SPLIT.places_share_chain(cf['places'])):
            refused_by_merge_guard += 1
            refused_by_card_gate += 1
            merge_guard_refusals.append({
                'linkA': edge['linkA'], 'linkB': edge['linkB'],
                'reason': 'card_gate',
                'componentRecords': len(new_links),
                'componentMaxOutlet': max_out,
                'outlet': str(edge.get('outletA') or edge.get('outletB') or ''),
            })
            continue
        parent[rb] = ra
        comp_links[ra] = new_links
        comp_outlets[ra] = new_outlets
        comp_records[ra] = new_recs
        comp_links.pop(rb, None)
        comp_outlets.pop(rb, None)
        comp_records.pop(rb, None)
        accepted_pairs.append(edge)

    # Build merged cards from the union-find components touched by edges.
    comps = {}
    for edge in accepted_pairs:
        ca, cb = edge['cards']
        root = find(ca)
        comps.setdefault(root, set()).update(edge['cards'])
    dropped = set()
    new_cards = []
    for root, members in sorted(comps.items(), key=lambda kv: min(kv[1])):
        if len(members) < 2:
            continue
        recs = []
        template = None
        tags = []
        for edge in accepted_pairs:
            if edge['cards'][0] in members and edge['cards'][1] in members:
                tags.append(edge)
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

    merged_cards = [c for ci, c in enumerate(cards) if ci not in dropped]
    merged_cards.extend(new_cards)
    largest, max_out = _largest_and_outlet(merged_cards)
    gate_bad = _card_gate_bad(merged_cards)
    title_no_overlap = sum(1 for p in accepted_pairs
                           if p.get('noTitleContentOverlap'))

    base_info = {
        'minSharedAnchors': min_shared,
        'dfCap': df_cap,
        'weightAnchors': bool(weight_anchors),
        'excludeDigests': bool(exclude_digests),
        'digestArticleCount': len(digest_links),
        'nonEventArticleCount': len(digest_links),
        'nonEventJoinVetoCount': veto_counts.get('non_event_join', 0),
        'specificPlaceVeto': bool(specific_place_veto),
        'prominenceChars': int(prominence_chars or 0),
        'subjectMode': subject_mode or 'off',
        'specificPlaceVetoCount': veto_counts.get('specific_place_veto', 0),
        'digestJoinVetoCount': veto_counts.get('digest_join', 0),
        'candidatePairs': len(candidates),
        'mutualEdges': len(mutual_edges),
        'acceptedEdges': len(accepted_pairs),
        'refusedByMergeGuard': refused_by_merge_guard,
        'refusedByComponentGuard': refused_by_component_guard,
        'refusedByCardGate': refused_by_card_gate,
        'mergedComponents': len(new_cards),
        'largestComponent': largest,
        'maxOutletRecords': max_out,
        'cardGateBad': gate_bad,
        'titleNoContentPairs': title_no_overlap,
        'limitWrong': MAX_WRONG,
        'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS,
        'vetoCounts': dict(veto_counts),
        'mergeGuardRefusals': merge_guard_refusals,
        'acceptedPairs': accepted_pairs,
    }
    if not accepted_pairs:
        LAST_GUARD.clear()
        LAST_GUARD.update(base_info)
        LAST_GUARD.update({
            'ok': gate_bad == 0 and largest <= MAX_COMPONENT_RECORDS
                  and max_out <= MAX_OUTLET_RECORDS,
            'wrongBefore': None, 'wrongAfter': None, 'newWrongPairs': [],
        })
        return cards

    # Final unchanged guard: wrong pair limit, new wrong pairs, card gate.
    R25M, truth, hand_map = _load_truth()
    before = _stable_wrong_pairs(R25M, cards, truth, hand_map)
    after = _stable_wrong_pairs(R25M, merged_cards, truth, hand_map)
    new_wrong = sorted(after - before)
    ok = (len(after) <= MAX_WRONG and not new_wrong
          and largest <= MAX_COMPONENT_RECORDS
          and max_out <= MAX_OUTLET_RECORDS
          and gate_bad == 0)
    LAST_GUARD.clear()
    LAST_GUARD.update(base_info)
    LAST_GUARD.update({
        'ok': bool(ok),
        'wrongBefore': len(before), 'wrongAfter': len(after),
        'newWrongPairs': new_wrong,
    })
    if enforce_guard and not ok:
        return cards
    return merged_cards
