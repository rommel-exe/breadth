#!/usr/bin/env python3
"""Review 25 round 15: controlled widening of the pairwise check.

Variants beside the round-14 clique control:
  C_clique   clique as round 14 (direct clique, or seed with >=2 families)
  A_star     direct evidence to the seed (any one family) and no field
             contradiction with any kept member
  B_connector one-hop direct evidence to any kept member, no field
             contradiction with any kept member, each kept member may act
             as connector at most 3 times, and a member with more than 8
             direct links that day cannot act as a connector at all

A member never joins through a middle article/chained path: every join needs
a direct pair test to a kept member (or seed for the star).  Field
contradiction means disagreeing place, person, day or action class.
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
import review25_pairwise_check as PW  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402

MAX_COMPONENT = ES.MAX_COMPONENT_RECORDS
MAX_OUTLET = ES.MAX_OUTLET_RECORDS
CONNECTOR_CAP = 3
HUB_DIRECT_LINKS_PER_DAY = 8


def card_field_sets(cards, ctx):
    """Field sets for each base card: place, person, day and action class."""
    fields = []
    for card in cards:
        recs = [r for r in (card.get('records') or [])
                if r.get('articleLink')]
        links = [r['articleLink'] for r in recs]
        places = set()
        persons = set()
        days = set()
        actions = set()
        for link in links:
            places.update(ctx.get('place_map', {}).get(link, []))
            persons.update(ctx.get('person_map', {}).get(link, []))
        for rec in recs:
            pub = str(rec.get('published') or '')
            if len(pub) >= 10:
                days.add(pub[:10])
        cf = SPLIT.card_fields(recs)
        actions.update(str(a) for a in (cf.get('actions') or []) if a)
        for rec in recs:
            act = str(rec.get('action') or '').strip()
            if act:
                actions.add(act)
        fields.append({
            'places': places,
            'persons': persons,
            'days': days,
            'actions': actions,
        })
    return fields


def field_contradiction_reasons(ci, cj, fields):
    """Return disagreement reasons for place, person, day or action class."""
    if ci == cj:
        return []
    fa, fb = fields[ci], fields[cj]
    reasons = []
    pa, pb = fa['places'], fb['places']
    if pa and pb:
        if (ES._specific_place_conflict_lists(sorted(pa), sorted(pb))
                or not SPLIT.places_share_chain(sorted(pa | pb))):
            reasons.append('place')
    ppla, pplb = fa['persons'], fb['persons']
    if ppla and pplb and ppla.isdisjoint(pplb):
        reasons.append('person')
    da, db = fa['days'], fb['days']
    if da and db and da.isdisjoint(db):
        reasons.append('day')
    aa, ab = fa['actions'], fb['actions']
    if aa and ab and not SPLIT.actions_compatible(sorted(aa | ab)):
        reasons.append('action')
    return reasons


def direct_link_day_stats(cards, fields, ce, threshold):
    """Flag cards with more than 8 direct links on one publication day."""
    day_links = Counter()
    all_links = Counter()
    for (a, b), row in ce.items():
        if (row.get('score') or 0.0) < threshold:
            continue
        all_links[a] += 1
        all_links[b] += 1
        common = fields[a]['days'] & fields[b]['days']
        if common:
            for d in common:
                day_links[(a, d)] += 1
                day_links[(b, d)] += 1
        else:
            # A link with no shared publication day still counts on each
            # card's own day for the hub cap.
            for d in fields[a]['days']:
                day_links[(a, d)] += 1
            for d in fields[b]['days']:
                day_links[(b, d)] += 1
    max_day = {}
    for ci in range(len(cards)):
        vals = [v for (c, _d), v in day_links.items() if c == ci]
        max_day[ci] = max(vals) if vals else 0
    hubs = {ci for ci, v in max_day.items()
            if v > HUB_DIRECT_LINKS_PER_DAY}
    return hubs, max_day, dict(all_links)


def _direct_row(a, b, ce, threshold):
    ck = (a, b) if a < b else (b, a)
    row = ce.get(ck)
    if not row or (row.get('score') or 0.0) < threshold:
        return None
    if not (row.get('families') or ()):
        return None
    return row


def _gate_clean(members, base_cards):
    return PW._card_gate_ok(members, base_cards)


def verify_component_widened(members, ce, threshold, fields, hub_flags,
                             base_cards, variant, enforce_card_gate=True):
    """Verify one provisional component with variant A, B or C."""
    members = sorted(set(members))
    if len(members) < 2:
        return members, [], {
            'seed': members[0] if members else None,
            'variant': variant, 'split': [], 'connectorUsed': {},
            'fieldContradictionSplits': 0, 'connectorCapRefusals': 0,
            'hubConnectorRefusals': 0,
        }
    if variant == 'C_clique':
        kept, split, st = PW.verify_component(
            members, ce, threshold, base_cards=base_cards,
            enforce_card_gate=enforce_card_gate)
        st = dict(st)
        st.update({
            'variant': variant,
            'connectorUsed': {},
            'fieldContradictionSplits': 0,
            'connectorCapRefusals': 0,
            'hubConnectorRefusals': 0,
        })
        return kept, split, st

    def direct_ok(a, b):
        return _direct_row(a, b, ce, threshold) is not None

    def contradiction(a, b):
        return field_contradiction_reasons(a, b, fields)

    seed = members[0]
    order = [seed] + sorted(
        (m for m in members if m != seed),
        key=lambda m: (-max(
            [len(ce.get((m, k) if m < k else (k, m), {}).get('families')
                  or ()) for k in members if k != m] or [0]), m))
    kept = [seed]
    split = []
    st = {
        'seed': seed,
        'variant': variant,
        'fieldContradictionSplits': 0,
        'connectorCapRefusals': 0,
        'hubConnectorRefusals': 0,
    }
    connector_used = {seed: 0}
    connector_cap = {m: (0 if m in hub_flags else CONNECTOR_CAP)
                     for m in members}
    for m in order[1:]:
        # Field contradiction with every kept member is mandatory in A/B.
        bad = []
        for k in kept:
            bad.extend(contradiction(m, k))
        if bad:
            split.append(m)
            st['fieldContradictionSplits'] += 1
            continue
        if variant == 'A_star':
            if direct_ok(m, seed):
                kept.append(m)
                connector_used[m] = 0
            else:
                split.append(m)
            continue
        if variant == 'B_connector':
            candidates = []
            for k in kept:
                row = _direct_row(m, k, ce, threshold)
                if row is None:
                    continue
                if connector_used.get(k, 0) >= connector_cap.get(k, 0):
                    if k in hub_flags:
                        st['hubConnectorRefusals'] += 1
                    else:
                        st['connectorCapRefusals'] += 1
                    continue
                candidates.append((-(row.get('score') or 0.0), k))
            if candidates:
                candidates.sort()
                chosen = candidates[0][1]
                kept.append(m)
                connector_used[chosen] = connector_used.get(chosen, 0) + 1
                connector_used[m] = 0
            else:
                split.append(m)
            continue
        raise ValueError('unknown variant %r' % variant)

    # Recheck card gate after splitting; drop non-seed tail until clean.
    if enforce_card_gate and len(kept) >= 2:
        while len(kept) >= 2 and not _gate_clean(kept, base_cards):
            victim = None
            for m in reversed(kept):
                if m != seed:
                    victim = m
                    break
            if victim is None:
                break
            kept.remove(victim)
            split.append(victim)
    kept.sort()
    split.sort()
    st['split'] = split
    st['connectorUsed'] = {str(k): v for k, v in connector_used.items()
                           if v}
    return kept, split, st


def merge_round15(cards, ctx, feats, weights, bias, threshold,
                  variant='C_clique', body_ctx=None, body_mode='none',
                  enforce_component_guard=True, enforce_card_gate=True):
    """Build edges with union-find, widen/verify components, then commit."""
    ce, ce_info = PW.card_edges_for_mode(
        ctx, cards, feats, weights, bias, threshold,
        body_ctx=body_ctx, body_mode=body_mode)
    fields = card_field_sets(cards, ctx)
    hub_flags, max_day, all_links = direct_link_day_stats(
        cards, fields, ce, threshold)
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

    split_stats = Counter({
        'componentsSplit': 0, 'membersSplit': 0,
        'fieldContradictionSplits': 0, 'connectorCapRefusals': 0,
        'hubConnectorRefusals': 0,
    })
    dropped = set()
    new_cards = []
    split_examples = []
    for root in sorted(comps, key=lambda r: min(comps[r])):
        members = sorted(comps[root])
        if len(members) < 2:
            continue
        kept, split, st = verify_component_widened(
            members, ce, threshold, fields, hub_flags, cards,
            variant, enforce_card_gate=enforce_card_gate)
        if split:
            split_stats['componentsSplit'] += 1
            split_stats['membersSplit'] += len(split)
            split_stats['fieldContradictionSplits'] += int(
                st.get('fieldContradictionSplits', 0))
            split_stats['connectorCapRefusals'] += int(
                st.get('connectorCapRefusals', 0))
            split_stats['hubConnectorRefusals'] += int(
                st.get('hubConnectorRefusals', 0))
            if len(split_examples) < 20:
                split_examples.append({
                    'componentBaseCards': members,
                    'seed': st.get('seed'),
                    'kept': kept, 'split': split,
                    'connectorUsed': st.get('connectorUsed', {}),
                    'fieldContradictionSplits':
                        st.get('fieldContradictionSplits', 0),
                    'connectorCapRefusals':
                        st.get('connectorCapRefusals', 0),
                    'hubConnectorRefusals':
                        st.get('hubConnectorRefusals', 0),
                })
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
                template, recs, 'ev_w15_%d' % (len(new_cards) + 1))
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
        'variant': variant,
        'bodyMode': body_mode,
        'componentsSplit': split_stats['componentsSplit'],
        'membersSplit': split_stats['membersSplit'],
        'fieldContradictionSplits':
            split_stats['fieldContradictionSplits'],
        'connectorCapRefusals': split_stats['connectorCapRefusals'],
        'hubConnectorRefusals': split_stats['hubConnectorRefusals'],
        'hubCards': len(hub_flags),
        'componentsSplitList': split_examples,
        'skippedSplitCardPairs': ce_info.get('skippedSplitCardPairs', 0),
        'threshold': threshold,
    }
    return out_cards, info
