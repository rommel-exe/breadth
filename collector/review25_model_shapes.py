#!/usr/bin/env python3
"""Review 25 round 12: alternative model shapes on the round-11 score.

Two shapes are implemented here, both candidate-only and not wired into the
default grouping path:

* cluster support: an edge above the threshold needs either a third base
  card that forms a triangle with both endpoints, or two independent signal
  families (anchor, text, person, place) agreeing on the same edge.
* group-level scoring: build permissive candidate groups with union-find,
  then recursively score and keep or split whole groups, checking specific
  place conflicts across every member pair and the component/outlet/card
  gate limits.

Standard library only.
"""
from __future__ import annotations

import math
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

import review25_evidence_score as ES  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402

TEXT_FAMILY_FLOOR = 0.25
PERMISSIVE_FLOOR = 1.0
GROUP_SUPPORT_BONUS = 0.20
MAX_COMPONENT = ES.MAX_COMPONENT_RECORDS
MAX_OUTLET = ES.MAX_OUTLET_RECORDS


def signal_families(feat):
    """Return the independent content signal families active on one edge."""
    fam = set()
    if any(float(feat.get(k, 0.0) or 0.0)
           for k in ('anchor_headline', 'anchor_lede_subject',
                     'anchor_repeated')):
        fam.add('anchor')
    if float(feat.get('text_similarity', 0.0) or 0.0) >= TEXT_FAMILY_FLOOR:
        fam.add('text')
    if float(feat.get('shared_named_person', 0.0) or 0.0):
        fam.add('person')
    if float(feat.get('shared_specific_place', 0.0) or 0.0):
        fam.add('place')
    return fam


def _base_structure(cards):
    links, outlets, recs = {}, {}, {}
    for ci, card in enumerate(cards):
        seen = set()
        ls, rs = [], []
        outs = Counter()
        for rec in card.get('records') or []:
            link = rec.get('articleLink')
            if not link or link in seen:
                continue
            seen.add(link)
            ls.append(link)
            rs.append(rec)
            outs[str(rec.get('outlet') or '')] += 1
        links[ci] = set(ls)
        recs[ci] = rs
        outlets[ci] = outs
    return links, outlets, recs


def _edge_feature(feats, la, lb):
    return feats.get(ES._keypair(la, lb), {})


def cluster_support_merge(cards, ctx, feats, weights, bias, threshold,
                          mode='triangles_or_families',
                          text_family_floor=TEXT_FAMILY_FLOOR):
    """Join cards only with cluster support or two agreeing signal families.

    mode:
      triangles_only          only a third base card forming a triangle
      triangles_or_families   triangle OR two signal families
      families_only           two signal families (diagnostic)
    """
    ce = ES.card_edge_scores(ctx, feats, weights, bias)
    edges = sorted(
        ((v[0], k, v[1], v[2]) for k, v in ce.items()
         if threshold is not None and v[0] >= threshold),
        key=lambda x: (-x[0], x[1]))
    adj = defaultdict(set)
    for _s, ck, _la, _lb in edges:
        adj[ck[0]].add(ck[1])
        adj[ck[1]].add(ck[0])
    chosen = []
    stats = Counter({
        'thresholdEdges': len(edges),
        'trianglesSupported': 0,
        'familiesSupported': 0,
        'bothSupported': 0,
        'refusedLone': 0,
    })
    for edge in edges:
        s, ck, la, lb = edge
        tri = bool(adj[ck[0]] & adj[ck[1]])
        fam = signal_families(_edge_feature(feats, la, lb))
        fam_ok = len(fam) >= 2
        if mode == 'triangles_only':
            ok = tri
        elif mode == 'families_only':
            ok = fam_ok
        else:
            ok = tri or fam_ok
        if tri:
            stats['trianglesSupported'] += 1
        if fam_ok:
            stats['familiesSupported'] += 1
        if tri and fam_ok:
            stats['bothSupported'] += 1
        if ok:
            chosen.append(edge)
        else:
            stats['refusedLone'] += 1
    merged, info = ES._build_merged_cards(
        cards, chosen, enforce_component_guard=True,
        enforce_card_gate=True)
    info.update({'mode': mode, 'clusterSupport': dict(stats),
                 'threshold': threshold})
    return merged, info


def _card_places(card, ctx):
    out = set()
    for rec in card.get('records') or []:
        link = rec.get('articleLink')
        if link:
            out.update(ctx['place_map'].get(link, []))
    return sorted(out)


def _cards_conflict(ca, cb, ctx):
    """Return conflict reason for two base cards, or None."""
    pa = _card_places(ca, ctx)
    pb = _card_places(cb, ctx)
    if ES._specific_place_conflict_lists(pa, pb):
        return 'specific_place_conflict'
    recs = list(ca.get('records') or []) + list(cb.get('records') or [])
    cf = SPLIT.card_fields(recs)
    if not SPLIT.actions_compatible(cf['actions']):
        return 'action_conflict'
    if not SPLIT.objects_related(cf['objects']):
        return 'object_conflict'
    if not SPLIT.places_share_chain(cf['places']):
        return 'place_chain_conflict'
    return None


def _group_guard_reason(members, cards, links, outlets, recs):
    all_links = set()
    out_count = Counter()
    all_recs = []
    for ci in members:
        all_links |= links[ci]
        out_count += outlets[ci]
        all_recs.extend(recs[ci])
    if len(all_links) > MAX_COMPONENT:
        return 'component_guard:%d>%d' % (len(all_links), MAX_COMPONENT)
    max_out = max(out_count.values()) if out_count else 0
    if max_out > MAX_OUTLET:
        return 'outlet_guard:%d>%d' % (max_out, MAX_OUTLET)
    cf = SPLIT.card_fields(all_recs)
    if (not SPLIT.actions_compatible(cf['actions'])
            or not SPLIT.objects_related(cf['objects'])
            or not SPLIT.places_share_chain(cf['places'])):
        return 'card_gate'
    return None


def _components(members, edge_map):
    adj = defaultdict(set)
    for ck in edge_map:
        a, b = ck
        if a in members and b in members:
            adj[a].add(b)
            adj[b].add(a)
    seen = set()
    comps = []
    for start in sorted(members):
        if start in seen:
            continue
        q = [start]
        seen.add(start)
        comp = []
        while q:
            cur = q.pop()
            comp.append(cur)
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        comps.append(sorted(comp))
    return comps


def _path_edges(a, b, edge_map, members):
    adj = defaultdict(dict)
    for ck in edge_map:
        x, y = ck
        if x in members and y in members:
            adj[x][y] = ck
            adj[y][x] = ck
    q = deque([a])
    prev = {a: None}
    while q:
        cur = q.popleft()
        if cur == b:
            break
        for nxt, ck in adj[cur].items():
            if nxt not in prev:
                prev[nxt] = (cur, ck)
                q.append(nxt)
    if b not in prev:
        return []
    out = []
    cur = b
    while prev[cur] is not None:
        parent, ck = prev[cur]
        out.append(ck)
        cur = parent
    return out


def _merge_accepted_groups(cards, groups):
    """Create merged cards for accepted groups and keep other cards."""
    dropped = set()
    new_cards = []
    for group in groups:
        if len(group) < 2:
            continue
        recs = []
        template = cards[group[0]]
        for ci in sorted(group):
            card = cards[ci]
            recs.extend([r for r in card.get('records') or []
                         if r.get('articleLink')])
            dropped.add(ci)
        recs.sort(key=lambda r: (str(r.get('published') or ''),
                                 str(r.get('articleLink') or '')))
        new_card = SPLIT._write_card(
            template, recs, 'r12_%d' % (len(new_cards) + 1))
        SPLIT._refresh_card(new_card)
        new_cards.append(new_card)
    out = [c for ci, c in enumerate(cards) if ci not in dropped]
    out.extend(new_cards)
    return out


def group_score_merge(cards, ctx, feats, weights, bias, threshold,
                      permissive_floor=PERMISSIVE_FLOOR,
                      support_bonus=GROUP_SUPPORT_BONUS):
    """Build permissive groups, then keep or split whole groups.

    Candidate groups are built with union-find over permissive edges in
    descending score order.  A merge that would create a specific place
    conflict or violate the component/outlet/card gate limits is refused at
    the group boundary; conflict and guard splits are counted.  Each candidate
    group is then scored as a whole (mean internal edge score plus a small
    support bonus for multiple internal edges).  A group is kept only when
    its group score is at least the threshold and it has at least two internal
    edges OR two independent signal families.  A failing group is split by
    removing its weakest internal edges until it separates, then each subgroup
    is scored again.  A bad edge is not accepted just because its own pairwise
    score clears the line, and a group with one weak edge is not thrown away
    when its remaining evidence passes as a group.
    """
    ce = ES.card_edge_scores(ctx, feats, weights, bias)
    perm_edges = {
        ck: (v[0], v[1], v[2])
        for ck, v in ce.items()
        if threshold is not None and v[0] >= permissive_floor
    }
    links, outlets, recs = _base_structure(cards)
    # Precompute per-card consistency fields so group checks are fast.
    card_places_set = {i: set(_card_places(cards[i], ctx))
                       for i in range(len(cards))}
    card_cf = {i: SPLIT.card_fields(recs[i]) for i in range(len(cards))}
    card_actions = {i: set(card_cf[i]['actions']) for i in range(len(cards))}
    card_objects = {i: set(card_cf[i]['objects']) for i in range(len(cards))}
    card_places = {i: set(card_cf[i]['places']) for i in range(len(cards))}

    def cards_conflict_fast(a, b):
        if ES._specific_place_conflict_lists(card_places_set[a],
                                             card_places_set[b]):
            return 'specific_place_conflict'
        if not SPLIT.actions_compatible(
                sorted(card_actions[a] | card_actions[b])):
            return 'action_conflict'
        if not SPLIT.objects_related(
                sorted(card_objects[a] | card_objects[b])):
            return 'object_conflict'
        if not SPLIT.places_share_chain(
                sorted(card_places[a] | card_places[b])):
            return 'place_chain_conflict'
        return None

    def groups_conflict_fast(ma, mb):
        for x in ma:
            for y in mb:
                if cards_conflict_fast(x, y):
                    return True
        return False

    stats = Counter({
        'permissiveEdges': len(perm_edges),
        'candidateGroups': 0,
        'groupsWithConflict': 0,
        'splitByConflict': 0,
        'splitByScore': 0,
        'splitByGuard': 0,
        'refusedByConflictAtGroup': 0,
        'refusedByGuardAtGroup': 0,
        'keptGroups': 0,
        'singletonsFromSplit': 0,
    })
    parent = {i: i for i in range(len(cards))}
    members = {i: {i} for i in range(len(cards))}
    comp_links = {i: set(links[i]) for i in range(len(cards))}
    comp_outlets = {i: Counter(outlets[i]) for i in range(len(cards))}
    comp_recs = {i: list(recs[i]) for i in range(len(cards))}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    # Refused edges stay out of the group graph; edges inside a group are
    # collected afterwards from the original permissive edge map.
    refused_edges = set()
    for ck, (score, _la, _lb) in sorted(
            perm_edges.items(), key=lambda kv: (-kv[1][0], kv[0])):
        a, b = ck
        ra, rb = find(a), find(b)
        if ra == rb:
            continue
        new_members = members[ra] | members[rb]
        if groups_conflict_fast(members[ra], members[rb]):
            refused_edges.add(ck)
            stats['groupsWithConflict'] += 1
            stats['splitByConflict'] += 1
            stats['refusedByConflictAtGroup'] += 1
            continue
        # Guard check before joining two candidate groups.
        new_links = comp_links[ra] | comp_links[rb]
        new_outlets = comp_outlets[ra] + comp_outlets[rb]
        max_out = max(new_outlets.values()) if new_outlets else 0
        new_actions = set().union(*(card_actions[i] for i in new_members))
        new_objects = set().union(*(card_objects[i] for i in new_members))
        new_places = set().union(*(card_places[i] for i in new_members))
        guard_bad = (len(new_links) > MAX_COMPONENT
                     or max_out > MAX_OUTLET
                     or not SPLIT.actions_compatible(sorted(new_actions))
                     or not SPLIT.objects_related(sorted(new_objects))
                     or not SPLIT.places_share_chain(sorted(new_places)))
        if guard_bad:
            refused_edges.add(ck)
            stats['splitByGuard'] += 1
            stats['refusedByGuardAtGroup'] += 1
            continue
        parent[rb] = ra
        members[ra] = new_members
        comp_links[ra] = new_links
        comp_outlets[ra] = new_outlets
        members.pop(rb, None)
        comp_links.pop(rb, None)
        comp_outlets.pop(rb, None)
        comp_recs.pop(rb, None)

    # All permissive edges that are not explicitly refused and have both ends
    # in one candidate group are internal support edges for that group.
    groups_by_root = {r: sorted(m) for r, m in members.items() if len(m) >= 2}
    member_of = {}
    for root, m in groups_by_root.items():
        for ci in m:
            member_of[ci] = root
    internal_by_root = defaultdict(dict)
    for ck, edge in perm_edges.items():
        if ck in refused_edges:
            continue
        a, b = ck
        ra = member_of.get(a)
        if ra is not None and ra == member_of.get(b):
            internal_by_root[ra][ck] = edge

    accepted_groups = []

    def score_subgroup(members_list, edge_map):
        if len(members_list) < 2:
            stats['singletonsFromSplit'] += 1
            return
        member_set = set(members_list)
        # Defensive conflict check across every pair in this subgroup.
        conflict = False
        for i in range(len(members_list)):
            for j in range(i + 1, len(members_list)):
                if cards_conflict_fast(members_list[i],
                                       members_list[j]):
                    conflict = True
                    break
            if conflict:
                break
        if conflict:
            stats['groupsWithConflict'] += 1
            stats['splitByConflict'] += 1
            working = dict(edge_map)
            path = []
            # Remove weakest internal edge until the conflict separates.
            while working:
                conflict_pair = None
                for i in range(len(members_list)):
                    for j in range(i + 1, len(members_list)):
                        a, b = members_list[i], members_list[j]
                        if cards_conflict_fast(a, b):
                            conflict_pair = (a, b)
                            break
                    if conflict_pair:
                        break
                if not conflict_pair:
                    break
                a, b = conflict_pair
                path = _path_edges(a, b, working, member_set)
                if not path:
                    break
                cut = min(path, key=lambda ck: (working[ck][0], ck))
                working.pop(cut, None)
                comps = _components(member_set, working)
                if len(comps) > 1:
                    for sub in comps:
                        score_subgroup(sub, working)
                    return
            stats['singletonsFromSplit'] += 1
            return
        internal = [(ck, edge_map[ck]) for ck in edge_map
                    if ck[0] in member_set and ck[1] in member_set]
        if not internal:
            stats['singletonsFromSplit'] += 1
            return
        support = len(internal)
        mean_score = sum(e[0] for _ck, e in internal) / support
        fams = set()
        for _ck, e in internal:
            fams |= signal_families(_edge_feature(feats, e[1], e[2]))
        group_score = mean_score + support_bonus * min(
            3, max(0, support - 1))
        if group_score >= threshold and (support >= 2 or len(fams) >= 2):
            accepted_groups.append(sorted(member_set))
            stats['keptGroups'] += 1
            return
        stats['splitByScore'] += 1
        working = dict(edge_map)
        weakest = sorted(internal, key=lambda x: (x[1][0], x[0]))
        comps = _components(member_set, working)
        while len(comps) == 1 and weakest:
            ck, _e = weakest.pop(0)
            working.pop(ck, None)
            comps = _components(member_set, working)
        if len(comps) == 1:
            stats['singletonsFromSplit'] += 1
            return
        for sub in comps:
            score_subgroup(sub, working)

    for root in sorted(groups_by_root):
        stats['candidateGroups'] += 1
        score_subgroup(groups_by_root[root], internal_by_root.get(root, {}))

    merged = _merge_accepted_groups(cards, accepted_groups)
    info = {
        'keptGroups': len(accepted_groups),
        'keptGroupSizes': [len(g) for g in accepted_groups],
        'permissiveThreshold': permissive_floor,
        'supportBonus': support_bonus,
        'groupScoring': dict(stats),
        'threshold': threshold,
    }
    return merged, info
