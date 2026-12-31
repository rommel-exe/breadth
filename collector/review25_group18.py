#!/usr/bin/env python3
"""Review 25 round 18: group-level candidate components and coherence.

Flag: BREADTH_EVENT2B_GROUP_MODE (default off).
When on, replace the pairwise join-to-seed decision with:
  1. union-find over records sharing the same day / event window and one of
     headline identity (proper noun + action class), typed subject+action
     pair, or a shared named entity in the headline;
  2. score each component as a set: >=2 outlets, no place, person or action
     class contradiction, not a digest or non-event;
  3. run the round 16 clique split on the kept component.
A card that fails every component stays a single card. Pairwise splitter flag
stays default off on its own; group mode uses its split pass internally.
"""
from __future__ import annotations

import collections
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))

GROUP_ENV = 'BREADTH_EVENT2B_GROUP_MODE'
_ENTITY_STOP = {
    'the', 'a', 'an', 'this', 'that', 'these', 'those', 'news', 'world',
    'australia', 'australian', 'police', 'court', 'government', 'council',
    'christmas', 'xmas', 'live', 'update', 'breaking',
}
LAST_STATS = {}


def get_mode():
    raw = str(os.environ.get(GROUP_ENV) or 'off').strip().lower()
    raw = raw.replace('-', '_')
    if raw in ('', '0', 'false', 'no', 'off', 'none'):
        return 'off'
    if raw in ('on', 'group', 'group_mode', '1', 'true', 'yes'):
        return 'on'
    return 'off'


def _day(rec):
    p = str(rec.get('published') or '')[:10]
    if p:
        return p
    d = rec.get('day')
    if isinstance(d, dict):
        return str(d.get('iso') or '')[:10]
    return str(d or '')[:10]


def _typed_ok(rec, E):
    if not rec.get('groupable'):
        return False
    subj = rec.get('subject') or {}
    key = subj.get('key') or ''
    action = rec.get('action') or ''
    if (not action or action in ('none', 'other', 'copy')
            or action in E.PLACE_GENERIC_ACTIONS):
        return False
    if (not key or key in E.GENERIC_SUBJECTS
            or key in E.TEMPORAL_NON_ENTITIES
            or subj.get('type') not in E.SUBJECT_TYPES):
        return False
    region_only = (subj.get('type') == 'place' and key in E.REGION_ONLY_KEYS) or (
        subj.get('type') == 'country' and key in E.REGION_ONLY_KEYS
        and action not in E.COUNTRY_ACTOR_ACTIONS)
    return not region_only


def _action_class(rec, aliases, R):
    if _typed_ok(rec, __import__('event')):
        act = rec.get('action')
        if act and act not in ('none', 'other'):
            return act
    return R.headline_action(rec)


def _headline_entities(rec, aliases):
    """Named entity keys from the headline (alias scan + capitalised phrases)."""
    import review25_recall17 as R
    title = str(rec.get('title') or '')
    out = set()
    if not title:
        return out
    try:
        for m in aliases.scan(title):
            typ = m.get('type')
            key = m.get('canonical') or m.get('key')
            if typ not in ('person', 'organisation', 'team', 'country', 'place'):
                continue
            key = str(key or '')
            if key and key not in _ENTITY_STOP:
                out.add(str(m.get('surface') or key).lower())
                out.add(key.lower())
    except Exception:
        pass
    subj = R.headline_subject(rec, aliases)
    if subj and subj.get('subjectKey'):
        out.add(subj['subjectKey'])
    for m in re.finditer(r"\b([A-Z][A-Za-z’'.-]+(?:\s+[A-Z][A-Za-z’'.-]+)*)\b", title):
        raw = m.group(1).strip(" .,;:'’\"“”()[]")
        toks = raw.split()
        while toks and toks[0].lower() in R.PROPER_STOP:
            toks.pop(0)
        while toks and toks[-1].lower() in R.PROPER_STOP:
            toks.pop()
        if not toks:
            continue
        key = '_'.join(t.lower().strip(".,'’") for t in toks)
        if key and key not in _ENTITY_STOP:
            out.add(key)
    return out


def _non_event_links(records):
    """Digest / non-event links by existing digest detector rules."""
    import digest as D
    docs = []
    seen = set()
    for rec in records:
        link = rec.get('articleLink')
        if not link or link in seen:
            continue
        seen.add(link)
        docs.append({'id': link, 'title': rec.get('title') or '',
                     'summary': rec.get('summary') or '',
                     'outlet': rec.get('outlet') or '',
                     'pieceType': rec.get('pieceType') or '',
                     'section': rec.get('section') or '',
                     'sectionRaw': rec.get('sectionRaw') or '',
                     'body': ''})
    scored, _meta = D.score_documents(docs)
    return {k for k, v in scored.items() if v.get('isNonEvent') or v.get('isDigest')}


def _place_keys(rec, E):
    out = set()
    p = rec.get('place') or {}
    if isinstance(p, dict) and p.get('key'):
        out.add(str(p['key']).lower())
    try:
        out |= {str(x).lower() for x in E.named_localities(rec)}
    except Exception:
        pass
    ft = rec.get('fullText') or {}
    if isinstance(ft, dict):
        out |= {str(x).lower() for x in (ft.get('places') or []) if x}
    return out


def _component_ok(comp, E, aliases, non_event, rec_cache):
    # At least two distinct outlets.
    outlets = {str(r.get('outlet') or '') for r in comp}
    if len(outlets) < 2:
        return False, 'one_outlet'
    # Digest / non-event member rejects the component.
    for r in comp:
        if r.get('articleLink') in non_event:
            return False, 'non_event'
    # Action-class contradiction inside the set (existing compatibility table).
    if str(ROOT / 'tools') not in sys.path:
        sys.path.insert(0, str(ROOT / 'tools'))
    import split_mixed_cards as SPLIT
    actions = set()
    for r in comp:
        a = rec_cache[id(r)]['action']
        if a:
            actions.add(a)
    if actions and not SPLIT.actions_compatible(sorted(actions)):
        return False, 'action_class_contradiction'
    # Place contradiction inside the set.
    places = [rec_cache[id(r)]['places'] for r in comp]
    for i in range(len(comp)):
        pi = places[i]
        if not pi:
            continue
        for j in range(i + 1, len(comp)):
            pj = places[j]
            if pj and all(E.places_conflict(x, y) for x in pi for y in pj):
                return False, 'place_contradiction'
    # Person contradiction inside the set.
    people = [rec_cache[id(r)]['people'] for r in comp]
    for i in range(len(comp)):
        ki = people[i]
        if not ki:
            continue
        for j in range(i + 1, len(comp)):
            kj = people[j]
            if kj and not (ki & kj):
                return False, 'person_contradiction'
    return True, 'kept'


def _group_dict(recs):
    import hashlib
    recs = sorted(recs, key=lambda r: (str(r.get('published') or ''),
                                       str(r.get('articleLink') or '')))
    full = [r for r in recs if r.get('groupable') and r.get('subject')
            and r.get('action') and (r.get('subject') or {}).get('key')]
    if full:
        first = full[0]
        action = first.get('action')
        subj = first.get('subject') or {}
        subject_key = subj.get('key', '')
        subject_type = subj.get('type', '')
    else:
        action = None
        subject_key = ''
        subject_type = ''
    raw = '|'.join(sorted(str(r.get('articleLink')) for r in recs))
    gid = 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]
    return {'id': gid, 'action': action, 'subjectKey': subject_key,
            'subjectType': subject_type, 'records': recs}


def form_groups(records, enforce_piece_type=True, include_all=True,
                anchor=True, aliases=None):
    import event as E
    import review25_gate_pairwise as G16
    import review25_recall17 as R
    aliases = aliases or E._default_aliases()
    recall_mode = R.get_mode()
    headline_on = recall_mode in ('any_headline', 'any_headline_body')
    # Participant set: normal typed records; with round17 headline fallback on,
    # records with missing typed subject/action and valid headline identity.
    eligible = {}
    for rec in records:
        if _typed_ok(rec, E):
            eligible[id(rec)] = 'typed'
        elif headline_on and R.fallback_info(rec, aliases):
            eligible[id(rec)] = 'headline'
    # Per-record cached attributes for signals and component scoring.
    rec_cache = {}
    for rec in records:
        info = R.fallback_info(rec, aliases) if id(rec) in eligible else None
        hs = R.headline_subject(rec, aliases)
        headline_key = hs.get('subjectKey') if hs else None
        if info and not headline_key:
            headline_key = info.get('subjectKey')
        action = _action_class(rec, aliases, R)
        rec_cache[id(rec)] = {
            'action': action,
            'headlineKey': headline_key,
            'entities': _headline_entities(rec, aliases),
            'places': _place_keys(rec, E),
            'people': E.named_person_keys(rec, aliases),
        }
    # Build signal buckets.
    buckets = collections.defaultdict(list)
    for rec in records:
        rid = id(rec)
        if rid not in eligible:
            continue
        subj = rec.get('subject') or {}
        act = rec.get('action') or ''
        if eligible[rid] == 'typed':
            buckets[('t', str(subj.get('type') or ''), str(subj.get('key') or ''),
                     act)].append(rec)
        cc = rec_cache[rid]
        if cc['headlineKey'] and cc['action']:
            buckets[('h', cc['headlineKey'], cc['action'])].append(rec)
        for ent in cc['entities']:
            buckets[('e', ent)].append(rec)
    # Union-find over record indices.
    rec_list = [r for r in records if id(r) in eligible]
    pos = {id(r): i for i, r in enumerate(rec_list)}
    parent = list(range(len(rec_list)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    def piece_ok(a, b):
        if not enforce_piece_type:
            return True
        pa, pb = a.get('pieceType'), b.get('pieceType')
        return not (pa and pb and pa != pb)

    def time_ok(a, b):
        da, db = _day(a), _day(b)
        if da and db and da == db:
            return True
        if da and db and abs(E.day_distance(da, db)) <= 2:
            try:
                return bool(E.within_event_window(a, b))
            except Exception:
                return False
        if not da or not db:
            return True
        return False

    for bucket in buckets.values():
        if len(bucket) < 2:
            continue
        # Compare within the bucket; time check is cheap and buckets are small.
        for i in range(len(bucket)):
            a = bucket[i]
            ia = pos[id(a)]
            for j in range(i + 1, len(bucket)):
                b = bucket[j]
                if not piece_ok(a, b):
                    continue
                if not time_ok(a, b):
                    continue
                union(ia, pos[id(b)])
    # Components.
    comps = collections.defaultdict(list)
    for r in rec_list:
        comps[find(pos[id(r)])].append(r)
    non_event = _non_event_links(records) if any(
        len(c) > 1 for c in comps.values()) else set()
    stats = collections.Counter()
    stats['eligible'] = len(rec_list)
    stats['components'] = len(comps)
    stats['keptComponents'] = 0
    stats['failedComponents'] = 0
    stats['splitComponents'] = 0
    stats['splitMembers'] = 0
    groups = []
    used = set()
    for comp in comps.values():
        if len(comp) == 1:
            groups.append(_group_dict(comp))
            used.add(id(comp[0]))
            stats['single'] += 1
            continue
        ok, reason = _component_ok(comp, E, aliases, non_event, rec_cache)
        stats['reject_' + reason] += 1
        if not ok:
            stats['failedComponents'] += 1
            for r in comp:
                groups.append(_group_dict([r]))
                used.add(id(r))
            continue
        stats['keptComponents'] += 1
        # Round 16 clique split on the kept component. Splitter is on inside
        # group mode for the split pass even when its own flag is off.
        split_mode = G16.get_mode()
        if split_mode == 'off':
            split_mode = 'clique'
        temp = [{'id': 'g18_' + str(len(groups)), 'records': list(comp),
                 'outlets': sorted({r.get('outlet') for r in comp
                                    if r.get('outlet')})}]
        split_cards, split_stats = G16.split_cards(
            temp, mode=split_mode)
        if split_stats.get('cardsSplit'):
            stats['splitComponents'] += 1
            stats['splitMembers'] += split_stats.get('membersSplit', 0)
        for card in split_cards:
            recs = card.get('records') or []
            groups.append(_group_dict(recs))
            for r in recs:
                used.add(id(r))
    # Any remaining records (non eligible or include_all) stay single cards.
    if include_all:
        for rec in records:
            if id(rec) not in used:
                groups.append(_group_dict([rec]))
    for g in groups:
        g['records'].sort(key=lambda r: (str(r.get('published') or ''),
                                         str(r.get('articleLink') or '')))
    groups.sort(key=lambda x: (
        str((x['records'][0].get('published') or '') if x['records'] else ''),
        str(x.get('action') or ''), str(x.get('subjectKey') or '')))
    LAST_STATS.clear()
    LAST_STATS.update({'mode': 'on', 'recallMode': recall_mode,
                       **dict(stats)})
    return groups
