#!/usr/bin/env python3
"""Review 25 round 14: pairwise verification of merged components.

Union-find builds provisional components from threshold edges.  Before the
merge is committed, each component is verified member by member:

* a member stays if its direct pair test passes against every kept member
  (a clique), or
* it directly passes the component seed with its own independent evidence
  (at least two independent signal families).

Members that survive only through a middle article are split out and their
original base cards are restored.  Component/outlet guard and card gate are
rechecked after the split.  Body modes: none, split (veto only), full
(additive features plus split).
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

import review25_evidence_score as ES  # noqa: E402
import review25_model_shapes as MS  # noqa: E402
import review25_new_evidence as NB  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402

MAX_COMPONENT = ES.MAX_COMPONENT_RECORDS
MAX_OUTLET = ES.MAX_OUTLET_RECORDS
INDEPENDENT_FAMILIES_MIN = 2


def pair_with_body_mode(ctx, feats, la, lb, weights, bias, body_ctx=None,
                        body_mode='none', compute_text=True):
    """Score one article pair under a body mode; return score and details."""
    key = ES._keypair(la, lb)
    base = feats.get(key)
    if base is None:
        if not compute_text:
            return None
        base, _flags = ES.pair_feature_dict(ctx, la, lb, compute_text=True)
    f = dict(base)
    bev = None
    if body_mode in ('split', 'full') and body_ctx is not None:
        bev = NB.body_pair_evidence(ctx, body_ctx, la, lb)
        if bev.get('split'):
            return {
                'score': None,
                'features': f,
                'body': bev,
                'blockedByBodySplit': True,
                'families': set(),
            }
        if body_mode == 'full':
            f = NB.enhanced_feature_dict(f, bev)
    return {
        'score': ES.score_feature_dict(f, weights, bias),
        'features': f,
        'body': bev,
        'blockedByBodySplit': False,
        'families': MS.signal_families(f),
    }


def direct_pair_test(ctx, feats, la, lb, weights, bias, threshold,
                     body_ctx=None, body_mode='none'):
    """Direct pair test used by the pairwise component check.

    The model joins cross-outlet pairs only; non-events/card non-events and
    specific-place conflicts are already excluded from candidate features.
    A body split veto rejects the pair in split/full mode.
    """
    if ctx['outlet'].get(la) == ctx['outlet'].get(lb):
        return False
    if (la in ctx.get('non_event', set())
            or lb in ctx.get('non_event', set())):
        return False
    ca, cb = ctx['link_card'].get(la), ctx['link_card'].get(lb)
    if ca is None or cb is None or ca == cb:
        return False
    if ca in ctx.get('card_ne', set()) or cb in ctx.get('card_ne', set()):
        return False
    res = pair_with_body_mode(ctx, feats, la, lb, weights, bias,
                              body_ctx=body_ctx, body_mode=body_mode,
                              compute_text=True)
    if res is None or res.get('blockedByBodySplit'):
        return False
    return (res.get('score') or 0.0) >= threshold


def summary(window):
    """Independent signal families on a card-pair evidence record."""
    return window.get('families') or set()


def card_edges_for_mode(ctx, cards, feats, weights, bias, threshold,
                        body_ctx=None, body_mode='none'):
    """Best direct article pair for every base-card pair under a body mode."""
    card_of = ctx['link_card']
    ce = {}
    skipped_split = 0
    for (la, lb), d in feats.items():
        ca, cb = card_of.get(la), card_of.get(lb)
        if ca is None or cb is None or ca == cb:
            continue
        key = (ca, cb) if ca < cb else (cb, ca)
        bev = None
        if body_mode in ('split', 'full') and body_ctx is not None:
            bev = NB.body_pair_evidence(ctx, body_ctx, la, lb)
            if bev.get('split'):
                skipped_split += 1
                continue
        f2 = NB.enhanced_feature_dict(d, bev) if (
            body_mode == 'full' and bev is not None) else d
        s = ES.score_feature_dict(f2, weights, bias)
        row = {
            'score': s,
            'la': la,
            'lb': lb,
            'features': f2,
            'families': MS.signal_families(f2),
            'body': bev,
        }
        old = ce.get(key)
        if old is None or s > old['score'] or (
                s == old['score'] and (la, lb) < (old['la'], old['lb'])):
            ce[key] = row
    return ce, {'skippedSplitCardPairs': skipped_split}


def _card_gate_ok(members, base_cards):
    recs = []
    for ci in members:
        recs.extend([r for r in (base_cards[ci].get('records') or [])
                     if r.get('articleLink')])
    cf = SPLIT.card_fields(recs)
    return (SPLIT.actions_compatible(cf['actions'])
            and SPLIT.objects_related(cf['objects'])
            and SPLIT.places_share_chain(cf['places']))


def verify_component(members, ce, threshold, base_cards=None,
                     independent_families_min=INDEPENDENT_FAMILIES_MIN,
                     enforce_card_gate=False):
    """Verify one provisional component of base-card members.

    Returns (kept_members, split_members, stats).  The seed is the member
    with the highest number of passing direct links in this component (tie:
    lowest member id).  A member stays if it passes the direct test against
    every kept member (clique) or directly against the seed with at least
    ``independent_families_min`` independent signal families.
    """
    members = sorted(set(members))
    if len(members) < 2:
        return members, [], {
            'seed': members[0] if members else None,
            'cliqueKept': list(members), 'seedKept': [],
            'split': [], 'seedAttached': [],
        }

    def ck(a, b):
        return (a, b) if a < b else (b, a)

    def passes(a, b):
        row = ce.get(ck(a, b))
        return bool(row and row['score'] >= threshold)

    adj = {m: set() for m in members}
    for i, a in enumerate(members):
        for b in members[i + 1:]:
            if passes(a, b):
                adj[a].add(b)
                adj[b].add(a)
    # The seed is the component's first (lowest-id) base card.  This is a
    # deterministic anchor and prevents a middle hub from becoming the seed.
    seed = members[0]
    order = [seed] + sorted(
        (m for m in members if m != seed),
        key=lambda m: (-len(adj[m]), m))
    kept = [seed]
    clique_kept = [seed]
    seed_attached = []
    split = []
    for m in order[1:]:
        if all(passes(m, k) for k in kept):
            kept.append(m)
            clique_kept.append(m)
            continue
        row = ce.get(ck(m, seed))
        if (row and row['score'] >= threshold
                and len(row.get('families') or ()) >= independent_families_min):
            kept.append(m)
            seed_attached.append(m)
            continue
        split.append(m)
    # Keep card gate at 0 bad after splitting: drop seed-attached members
    # first, then clique tail members, until the kept card is gate-clean.
    if enforce_card_gate and base_cards is not None and len(kept) >= 2:
        while len(kept) >= 2 and not _card_gate_ok(kept, base_cards):
            victim = None
            for m in reversed(kept):
                if m != seed:
                    victim = m
                    break
            if victim is None:
                break
            kept.remove(victim)
            split.append(victim)
            if victim in seed_attached:
                seed_attached.remove(victim)
            if victim in clique_kept:
                clique_kept.remove(victim)
    kept.sort()
    split.sort()
    return kept, split, {
        'seed': seed,
        'cliqueKept': sorted(clique_kept),
        'seedAttached': sorted(seed_attached),
        'split': split,
        'componentSize': len(members),
    }


def _build_pairwise_cards(base_cards, comps, kept_map, split_map,
                          split_stats, prefix='ev_pw'):
    """Commit provisional components after verification."""
    dropped = set()
    new_cards = []
    for root in sorted(comps, key=lambda r: min(comps[r])):
        members = sorted(comps[root])
        if len(members) < 2:
            continue
        kept = kept_map.get(root, members)
        split = split_map.get(root, [])
        if split:
            split_stats['componentsSplit'] += 1
            split_stats['membersSplit'] += len(split)
        if len(kept) >= 2:
            recs = []
            template = None
            for ci in sorted(kept):
                card = base_cards[ci]
                template = template or card
                recs.extend([r for r in (card.get('records') or [])
                             if r.get('articleLink')])
                dropped.add(ci)
            recs.sort(key=lambda r: (str(r.get('published') or ''),
                                     str(r.get('articleLink') or '')))
            nc = SPLIT._write_card(
                template, recs, '%s_%d' % (prefix, len(new_cards) + 1))
            SPLIT._refresh_card(nc)
            new_cards.append(nc)
        # Members split out are restored as their original base cards.
        for ci in split:
            dropped.discard(ci)
    cards = [c for ci, c in enumerate(base_cards) if ci not in dropped]
    cards.extend(new_cards)
    return cards


def merge_round14(cards, ctx, feats, weights, bias, threshold,
                  body_ctx=None, body_mode='none', pairwise=True,
                  enforce_component_guard=True, enforce_card_gate=True):
    """Build edges with union-find, verify components, then commit merge."""
    if not pairwise:
        if body_mode == 'none':
            merged = ES.merge_cards_evidence(
                cards=cards, ctx=ctx, candidate_feats=feats,
                weights=weights, bias=bias, threshold=threshold,
                enforce_component_guard=enforce_component_guard,
                enforce_card_gate=enforce_card_gate, enforce_guard=False)
            info = {'pairwise': False, 'bodyMode': body_mode,
                    'componentsSplit': 0, 'membersSplit': 0,
                    'componentsSplitList': []}
            return merged, info
        # A body setting always uses the pairwise check in round 14.
        pairwise = True
    ce, ce_info = card_edges_for_mode(
        ctx, cards, feats, weights, bias, threshold,
        body_ctx=body_ctx, body_mode=body_mode)
    edges = sorted(
        ((row['score'], ck, row['la'], row['lb'])
         for ck, row in ce.items() if row['score'] >= threshold),
        key=lambda x: (-x[0], x[1]))

    parent = {i: i for i in range(len(cards))}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    comp_links, comp_outlets, comp_records = {}, {}, {}
    for ci, card in enumerate(cards):
        links, seen, recs = [], set(), []
        outs = Counter()
        for rec in card.get('records') or []:
            link = rec.get('articleLink')
            if not link or link in seen:
                continue
            seen.add(link)
            links.append(link)
            recs.append(rec)
            outs[str(rec.get('outlet') or '')] += 1
        comp_links[ci] = set(links)
        comp_outlets[ci] = outs
        comp_records[ci] = recs

    refused_comp = 0
    refused_gate = 0
    accepted = []
    for edge in edges:
        _s, ck, _la, _lb = edge
        ra, rb = find(ck[0]), find(ck[1])
        if ra == rb:
            accepted.append(edge)
            continue
        new_links = comp_links[ra] | comp_links[rb]
        new_outlets = comp_outlets[ra] + comp_outlets[rb]
        max_out = max(new_outlets.values()) if new_outlets else 0
        if enforce_component_guard and (
                len(new_links) > MAX_COMPONENT or max_out > MAX_OUTLET):
            refused_comp += 1
            continue
        new_recs = comp_records[ra] + comp_records[rb]
        if enforce_card_gate:
            cf = SPLIT.card_fields(new_recs)
            if (not SPLIT.actions_compatible(cf['actions'])
                    or not SPLIT.objects_related(cf['objects'])
                    or not SPLIT.places_share_chain(cf['places'])):
                refused_gate += 1
                continue
        parent[rb] = ra
        comp_links[ra] = new_links
        comp_outlets[ra] = new_outlets
        comp_records[ra] = new_recs
        comp_links.pop(rb, None)
        comp_outlets.pop(rb, None)
        comp_records.pop(rb, None)
        accepted.append(edge)

    comps = {}
    for edge in accepted:
        ck = edge[1]
        root = find(ck[0])
        comps.setdefault(root, set()).update(ck)
    # Components of one member stay in comps for deterministic commit; only
    # size >=2 are merged.  Verify every provisional component before commit.
    kept_map, split_map = {}, {}
    split_stats = Counter({'componentsSplit': 0, 'membersSplit': 0})
    split_examples = []
    for root, members in comps.items():
        if len(members) < 2:
            continue
        kept, split, st = verify_component(
            members, ce, threshold, base_cards=cards,
            enforce_card_gate=enforce_card_gate)
        kept_map[root] = kept
        split_map[root] = split
        if split:
            split_stats['componentsSplit'] += 1
            split_stats['membersSplit'] += len(split)
            if len(split_examples) < 20:
                split_examples.append({
                    'componentBaseCards': sorted(members),
                    'seed': st['seed'],
                    'kept': kept,
                    'split': split,
                    'seedAttached': st['seedAttached'],
                })
    # Only the kept members of each root are committed; split members keep
    # their original base cards.  _build_pairwise_cards needs a comps map
    # where split members are not absorbed into another component.
    dropped = set()
    new_cards = []
    for root in sorted(comps, key=lambda r: min(comps[r])):
        members = sorted(comps[root])
        if len(members) < 2:
            continue
        kept = kept_map.get(root, members)
        split = split_map.get(root, [])
        if len(kept) >= 2:
            recs = []
            template = None
            for ci in sorted(kept):
                card = cards[ci]
                template = template or card
                recs.extend([r for r in (card.get('records') or [])
                             if r.get('articleLink')])
                dropped.add(ci)
            recs.sort(key=lambda r: (str(r.get('published') or ''),
                                     str(r.get('articleLink') or '')))
            nc = SPLIT._write_card(
                template, recs, 'ev_pw_%d' % (len(new_cards) + 1))
            SPLIT._refresh_card(nc)
            new_cards.append(nc)
    out_cards = [c for ci, c in enumerate(cards) if ci not in dropped]
    out_cards.extend(new_cards)
    info = {
        'acceptedEdges': len(accepted),
        'mergedComponents': len(new_cards),
        'droppedCards': len(dropped),
        'refusedByComponentGuard': refused_comp,
        'refusedByCardGate': refused_gate,
        'pairwise': True,
        'bodyMode': body_mode,
        'componentsSplit': split_stats['componentsSplit'],
        'membersSplit': split_stats['membersSplit'],
        'componentsSplitList': split_examples,
        'skippedSplitCardPairs': ce_info.get('skippedSplitCardPairs', 0),
        'threshold': threshold,
    }
    return out_cards, info
