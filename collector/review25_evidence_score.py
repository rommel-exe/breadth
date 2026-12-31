#!/usr/bin/env python3
"""Review 25 round 11: one evidence score for cross-outlet merges.

The score is a linear model over pair features:
  anchor_headline, anchor_lede_subject, anchor_repeated,
  text_similarity, shared_specific_place, shared_named_person,
  shared_organisation, day_gap_days, action_same, action_compatible,
  action_incompatible, action_unknown.

Hard vetoes are separate and never scored:
  * non-event flag on either article/card (digest detector), and
  * specific place conflict (all known specific place pairs conflict).

The module is not wired into the default grouping path.  Round 11 trains and
reports the rule; wiring is allowed only if the fixed bar passes on the whole
truth set and on the held-out parity half.  Standard library only.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import digest as D  # noqa: E402
import event as E  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
import text_similarity as TS  # noqa: E402
from place_hierarchy import (  # noqa: E402
    PLACE_PARENT, normalize_place_key, places_conflict)

FEATURE_NAMES = [
    'anchor_headline', 'anchor_lede_subject', 'anchor_repeated',
    'text_similarity', 'shared_specific_place', 'shared_named_person',
    'shared_organisation', 'day_gap_days', 'action_same',
    'action_compatible', 'action_incompatible', 'action_unknown',
]

TEXT_FLOOR = 0.10
WINDOW_HOURS = 72.0
MAX_COMPONENT_RECORDS = 40
MAX_OUTLET_RECORDS = 8
MAX_WRONG = 4
EVIDENCE_SCORE_WIRED = False

# Round 11 all-truth fit.  These constants are not read by the default
# grouping path because the fixed bar did not pass (see
# docs/review25-evidence-round11.json).  Wiring stays off.
ROUND11_WEIGHTS = {
    'anchor_headline': 0.855478,
    'anchor_lede_subject': 0.908834,
    'anchor_repeated': 0.846292,
    'text_similarity': 1.13201,
    'shared_specific_place': 0.572806,
    'shared_named_person': 0.908168,
    'shared_organisation': -1.988724,
    'day_gap_days': 0.157491,
    'action_same': 0.458525,
    'action_compatible': -0.514536,
    'action_incompatible': 0.0,
    'action_unknown': -0.398223,
}
ROUND11_BIAS = 0.638882
ROUND11_THRESHOLD = 1.792251243959037
LAST_GUARD = {}


def feature_vector(feat):
    """Return the numeric feature vector in FEATURE_NAMES order."""
    return [float(feat.get(name, 0.0) or 0.0) for name in FEATURE_NAMES]


def feature_dict(vec):
    return {name: float(vec[i]) for i, name in enumerate(FEATURE_NAMES)}


def score_feature_dict(feat, weights, bias=0.0):
    return bias + sum(float(weights.get(name, 0.0)) * float(feat.get(name, 0.0) or 0.0)
                     for name in FEATURE_NAMES)


def train_logistic(rows, l2=0.05, lr=1.0, steps=8000):
    """Train a deterministic L2 logistic model on feature-dict rows.

    rows: list of (feature_dict, label) with label 1 for same_event and
    0 for wrong/unclear.  Returns (weights_dict, bias) on the raw feature
    scale.
    """
    if not rows:
        return {name: 0.0 for name in FEATURE_NAMES}, 0.0
    xs = [feature_vector(f) for f, _y in rows]
    ys = [float(y) for _f, y in rows]
    n = len(xs)
    d = len(FEATURE_NAMES)
    mu = [sum(x[k] for x in xs) / n for k in range(d)]
    sd = [max(1e-6, (sum((x[k] - mu[k]) ** 2 for x in xs) / n) ** 0.5)
          for k in range(d)]
    zs = [[(x[k] - mu[k]) / sd[k] for k in range(d)] for x in xs]
    w = [0.0] * d
    b = 0.0
    for _t in range(steps):
        gw = [0.0] * d
        gb = 0.0
        for z, y in zip(zs, ys):
            val = sum(wi * zi for wi, zi in zip(w, z)) + b
            p = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, val))))
            err = p - y
            for k in range(d):
                gw[k] += err * z[k]
            gb += err
        for k in range(d):
            w[k] -= lr * (gw[k] / n + l2 * w[k])
        b -= lr * gb / n
    wr = [w[k] / sd[k] for k in range(d)]
    br = b - sum(w[k] * mu[k] / sd[k] for k in range(d))
    return dict(zip(FEATURE_NAMES, wr)), float(br)


def _specific_place_conflict_lists(pa, pb):
    pa = list(pa or [])
    pb = list(pb or [])
    if not pa or not pb:
        return False
    return all(places_conflict(x, y) for x in pa for y in pb)


def _shared_specific_place(pa, pb):
    pa = list(pa or [])
    pb = list(pb or [])
    if not pa or not pb:
        return 0
    return 1 if any(not places_conflict(x, y) for x in pa for y in pb) else 0


def _action_compatibility(aa, bb):
    """Return one of same/compatible/incompatible/unknown."""
    if not aa or not bb:
        return 'unknown'
    if aa == bb:
        return 'same'
    if SPLIT.actions_compatible([aa, bb]):
        return 'compatible'
    return 'incompatible'


def prepare_context(cards, bodytext_rows=None):
    """Build the index maps and text models used by pair features."""
    cards = list(cards or [])
    records = []
    for c in cards:
        for r in c.get('records') or []:
            if r.get('articleLink'):
                records.append(r)
    for r in records:
        E.event_fields(r)
    if bodytext_rows is None:
        bodytext_rows = A.read_bodytexts()
    docs = AM.build_documents(cards, bodytext_rows)
    docs_by_id = {d['id']: d for d in docs}
    rec_by_link = {r['articleLink']: r for r in records}
    digest_map, _meta = D.score_documents(docs)
    non_event = set()
    for link, v in digest_map.items():
        if (v.get('isNonEvent', v.get('isDigest'))
                if isinstance(v, dict) else bool(v)):
            non_event.add(link)
    link_card = {}
    outlet = {}
    published = {}
    action_map = {}
    for ci, card in enumerate(cards):
        for r in card.get('records') or []:
            link = r.get('articleLink')
            if not link:
                continue
            link_card[link] = ci
            outlet[link] = r.get('outlet')
            published[link] = E._published_dt(r)
            action_map[link] = AM._known_action(r)
    card_ne = {link_card[l] for l in non_event if l in link_card}

    full_index = A.build_anchor_index(docs, df_cap=10 ** 9)
    anchor_masks = {}
    for d in docs:
        link = d['id']
        ctx_a = A._subject_context(d)
        masks = {}
        for entry in full_index.get(link, []):
            anchor = entry['anchor']
            comps = A.subject_prominence_components(d, anchor, ctx_a)
            bit = ((1 if comps['headline'] else 0)
                   | (2 if comps['lede_head'] else 0)
                   | (4 if comps['repeated'] else 0))
            if bit:
                masks[anchor] = bit
        anchor_masks[link] = masks

    person_map = {}
    org_map = {}
    place_map = {}
    for link, r in rec_by_link.items():
        person_map[link] = sorted(set(E.named_person_keys(r)))
        orgs = {k for typ, k in E.record_entities(r)
                if typ in ('organisation', 'team')}
        org_map[link] = sorted(orgs)
        place_map[link] = sorted(set(AM._specific_places(r)))

    models = {}
    for kind in ('combined', 'title', 'summary'):
        tokdocs = []
        for d in docs:
            if kind == 'title':
                text = d.get('title') or ''
            elif kind == 'summary':
                text = d.get('summary') or ''
            else:
                text = ((d.get('title') or '') + ' '
                        + (d.get('summary') or ''))
            tokdocs.append(TS.normalize_text(
                text, d.get('outlet'), d.get('outletName')))
        models[kind] = TS.TfidfModel(tokdocs)

    return {
        'cards': cards,
        'records': records,
        'rec_by_link': rec_by_link,
        'docs': docs,
        'docs_by_id': docs_by_id,
        'doc_index': {d['id']: i for i, d in enumerate(docs)},
        'digest_map': digest_map,
        'non_event': non_event,
        'card_ne': card_ne,
        'link_card': link_card,
        'outlet': outlet,
        'published': published,
        'action_map': action_map,
        'anchor_masks': anchor_masks,
        'person_map': person_map,
        'org_map': org_map,
        'place_map': place_map,
        'models': models,
    }


def pair_text_similarity(ctx, la, lb):
    ia = ctx['doc_index'].get(la)
    ib = ctx['doc_index'].get(lb)
    if ia is None or ib is None:
        return 0.0
    sim = 0.0
    for kind in ('title', 'summary', 'combined'):
        mod = ctx['models'][kind]
        na, nb = mod.norms[ia], mod.norms[ib]
        if na == 0 or nb == 0:
            continue
        va, vb = mod.vectors[ia], mod.vectors[ib]
        if len(va) > len(vb):
            va, vb = vb, va
        s = sum(w * vb.get(tok, 0.0) for tok, w in va.items()) / (na * nb)
        if s > sim:
            sim = s
    return round(sim, 5)


def pair_feature_dict(ctx, la, lb, compute_text=True):
    """Compute the feature dict and hard-veto flags for one article pair."""
    feat = {name: 0.0 for name in FEATURE_NAMES}
    ma = ctx['anchor_masks'].get(la, {})
    mb = ctx['anchor_masks'].get(lb, {})
    shared = set(ma) & set(mb)
    for anchor in shared:
        both = ma.get(anchor, 0) & mb.get(anchor, 0)
        if both & 1:
            feat['anchor_headline'] = 1.0
        if both & 2:
            feat['anchor_lede_subject'] = 1.0
        if both & 4:
            feat['anchor_repeated'] = 1.0
    pa = ctx['place_map'].get(la, [])
    pb = ctx['place_map'].get(lb, [])
    feat['shared_specific_place'] = float(_shared_specific_place(pa, pb))
    conflict = _specific_place_conflict_lists(pa, pb)
    persons_a = set(ctx['person_map'].get(la, []))
    persons_b = set(ctx['person_map'].get(lb, []))
    feat['shared_named_person'] = 1.0 if (persons_a & persons_b) else 0.0
    orgs_a = set(ctx['org_map'].get(la, []))
    orgs_b = set(ctx['org_map'].get(lb, []))
    feat['shared_organisation'] = 1.0 if (orgs_a & orgs_b) else 0.0
    feat['text_similarity'] = (pair_text_similarity(ctx, la, lb)
                               if compute_text else 0.0)
    pua = ctx['published'].get(la)
    pub = ctx['published'].get(lb)
    if pua is not None and pub is not None:
        feat['day_gap_days'] = round(
            abs((pub - pua).total_seconds()) / 86400.0, 5)
    act = _action_compatibility(ctx['action_map'].get(la, ''),
                                ctx['action_map'].get(lb, ''))
    feat['action_' + act] = 1.0
    non_event = (la in ctx['non_event'] or lb in ctx['non_event']
                 or ctx['link_card'].get(la) in ctx['card_ne']
                 or ctx['link_card'].get(lb) in ctx['card_ne'])
    return feat, {'nonEvent': bool(non_event),
                  'specificPlaceConflict': bool(conflict)}


def _eligible_pair(ctx, la, lb, check_place=False):
    if la == lb:
        return False
    ca = ctx['link_card'].get(la)
    cb = ctx['link_card'].get(lb)
    if ca is None or cb is None or ca == cb:
        return False
    if ca in ctx['card_ne'] or cb in ctx['card_ne']:
        return False
    if ctx['outlet'].get(la) == ctx['outlet'].get(lb):
        return False
    pa, pb = ctx['published'].get(la), ctx['published'].get(lb)
    if pa is None or pb is None:
        return False
    if abs((pb - pa).total_seconds()) > WINDOW_HOURS * 3600.0:
        return False
    if check_place:
        if _specific_place_conflict_lists(
                ctx['place_map'].get(la, []), ctx['place_map'].get(lb, [])):
            return False
    return True


def _keypair(a, b):
    return (a, b) if a < b else (b, a)


def build_candidate_pairs(ctx, text_floor=TEXT_FLOOR):
    """Build sparse cross-outlet candidate pairs and their feature dicts.

    Candidate pairs are cross-outlet article pairs from different base cards,
    within 72 hours, with neither card non-event and with no specific place
    conflict, that share an anchor/person/organisation/place feature or have
    text similarity at or above text_floor.  Pairs with no content feature
    cannot pass the fitted threshold; the report checks that bound.
    """
    feats = {}
    stats = Counter()

    def add_pair(la, lb, feat_name):
        key = _keypair(la, lb)
        d = feats.get(key)
        if d is None:
            d = {name: 0.0 for name in FEATURE_NAMES}
            feats[key] = d
        d[feat_name] = 1.0

    # Anchor subject prominence postings (both articles must have the anchor
    # in the same subject component).
    post = defaultdict(list)
    for link, masks in ctx['anchor_masks'].items():
        for anchor, bits in masks.items():
            for bit, name in ((1, 'anchor_headline'),
                              (2, 'anchor_lede_subject'),
                              (4, 'anchor_repeated')):
                if bits & bit:
                    post[(anchor, bit)].append(link)
    for (anchor, bit), links in post.items():
        links = sorted(set(links))
        name = {1: 'anchor_headline', 2: 'anchor_lede_subject',
                4: 'anchor_repeated'}[bit]
        for i in range(len(links)):
            for j in range(i + 1, len(links)):
                la, lb = links[i], links[j]
                if _eligible_pair(ctx, la, lb, check_place=True):
                    add_pair(la, lb, name)
    stats['afterAnchorPairs'] = len(feats)

    for key_name, feat_name in (('person_map', 'shared_named_person'),
                                ('org_map', 'shared_organisation')):
        post = defaultdict(list)
        for link, vals in ctx[key_name].items():
            for val in vals:
                post[val].append(link)
        for _val, links in post.items():
            links = sorted(set(links))
            for i in range(len(links)):
                for j in range(i + 1, len(links)):
                    la, lb = links[i], links[j]
                    if _eligible_pair(ctx, la, lb, check_place=True):
                        add_pair(la, lb, feat_name)
        stats['after' + key_name] = len(feats)

    # Place postings use the ancestor chain so compatible places in the same
    # hierarchy meet; specific conflicts are vetoed later.
    post = defaultdict(list)
    for link, vals in ctx['place_map'].items():
        chain = set()
        for val in vals:
            k = normalize_place_key(val)
            seen = set()
            while k and k not in seen:
                chain.add(k)
                seen.add(k)
                k = PLACE_PARENT.get(k, '')
        for ck in chain:
            post[ck].append(link)
    for _ck, links in post.items():
        links = sorted(set(links))
        for i in range(len(links)):
            for j in range(i + 1, len(links)):
                la, lb = links[i], links[j]
                if _eligible_pair(ctx, la, lb, check_place=False):
                    add_pair(la, lb, 'shared_specific_place')
    stats['afterPlacePairs'] = len(feats)

    # Full text-similarity scan for cross-outlet pairs inside 72 hours.
    entries = []
    for link in [r['articleLink'] for r in ctx['records']]:
        idx = ctx['doc_index'].get(link)
        pub = ctx['published'].get(link)
        card = ctx['link_card'].get(link)
        out = ctx['outlet'].get(link)
        if idx is None or pub is None or card is None:
            continue
        if card in ctx['card_ne']:
            continue
        entries.append((pub, link, idx, card, out))
    entries.sort(key=lambda x: x[0])
    vecs = []
    for kind in ('title', 'summary', 'combined'):
        mod = ctx['models'][kind]
        vecs.append((mod.vectors, mod.norms))
    added_text = 0
    scanned = 0
    for i in range(len(entries)):
        pa, la, ia, ca, oa = entries[i]
        for j in range(i + 1, len(entries)):
            pb, lb, ib, cb, ob = entries[j]
            if (pb - pa).total_seconds() > WINDOW_HOURS * 3600.0:
                break
            if ca == cb or oa == ob:
                continue
            scanned += 1
            key = _keypair(la, lb)
            sim = 0.0
            for vectors, norms in vecs:
                na, nb = norms[ia], norms[ib]
                if na == 0 or nb == 0:
                    continue
                va, vb = vectors[ia], vectors[ib]
                if len(va) > len(vb):
                    va, vb = vb, va
                s = sum(w * vb.get(tok, 0.0)
                        for tok, w in va.items()) / (na * nb)
                if s > sim:
                    sim = s
            if key in feats:
                feats[key]['text_similarity'] = max(
                    feats[key]['text_similarity'], round(sim, 5))
            elif sim >= text_floor:
                if _specific_place_conflict_lists(
                        ctx['place_map'].get(la, []),
                        ctx['place_map'].get(lb, [])):
                    continue
                d = {name: 0.0 for name in FEATURE_NAMES}
                d['text_similarity'] = round(sim, 5)
                feats[key] = d
                added_text += 1
    stats['textScanPairs'] = scanned
    stats['textOnlyPairsAdded'] = added_text
    stats['beforeFinalVetoPairs'] = len(feats)

    out = {}
    for key, d in feats.items():
        la, lb = key
        if _specific_place_conflict_lists(
                ctx['place_map'].get(la, []), ctx['place_map'].get(lb, [])):
            continue
        pa, pb = ctx['published'][la], ctx['published'][lb]
        d['day_gap_days'] = round(abs((pb - pa).total_seconds()) / 86400.0, 5)
        act = _action_compatibility(ctx['action_map'].get(la, ''),
                                    ctx['action_map'].get(lb, ''))
        d['action_' + act] = 1.0
        out[key] = d
    stats['candidatePairs'] = len(out)
    return out, dict(stats)


def truth_feature_rows(ctx, truth_pairs, candidate_feats=None):
    """Return enriched truth rows with pair features and veto flags."""
    candidate_feats = candidate_feats or {}
    rows = []
    for p in truth_pairs:
        la, lb = p['linkA'], p['linkB']
        key = _keypair(la, lb)
        f = candidate_feats.get(key)
        if f is None:
            f, flags = pair_feature_dict(ctx, la, lb, compute_text=True)
        else:
            flags = {'nonEvent': False, 'specificPlaceConflict': False}
        row = dict(p)
        row['features'] = dict(f)
        row['nonEventVeto'] = bool(flags.get('nonEvent'))
        row['specificPlaceConflictVeto'] = bool(
            flags.get('specificPlaceConflict'))
        row['cardNEVeto'] = bool(
            ctx['link_card'].get(la) in ctx['card_ne']
            or ctx['link_card'].get(lb) in ctx['card_ne'])
        row['crossOutlet'] = (p.get('outletA') != p.get('outletB'))
        row['hardVeto'] = bool(row['nonEventVeto'] or row['cardNEVeto']
                               or row['specificPlaceConflictVeto'])
        rows.append(row)
    return rows


def candidate_training_rows(rows):
    """Truth rows eligible as direct cross-outlet candidate edges."""
    return [r for r in rows
            if not r['hardVeto'] and r['crossOutlet']]


def card_edge_scores(ctx, candidate_feats, weights, bias):
    """Best scoring article pair for every card pair."""
    ce = {}
    card_of = ctx['link_card']
    for (la, lb), d in candidate_feats.items():
        ca, cb = card_of.get(la), card_of.get(lb)
        if ca is None or cb is None or ca == cb:
            continue
        ck = (ca, cb) if ca < cb else (cb, ca)
        s = score_feature_dict(d, weights, bias)
        old = ce.get(ck)
        if old is None or s > old[0]:
            ce[ck] = (s, la, lb)
    return ce


def _build_merged_cards(base_cards, edges, enforce_component_guard=True,
                        enforce_card_gate=True):
    parent = {i: i for i in range(len(base_cards))}
    comp_links = {}
    comp_outlets = {}
    comp_records = {}
    for ci, card in enumerate(base_cards):
        links = []
        seen = set()
        outs = Counter()
        recs = []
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

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    accepted = []
    refused_comp = 0
    refused_gate = 0
    for edge in edges:
        _s, ck, la, lb = edge
        ra, rb = find(ck[0]), find(ck[1])
        if ra == rb:
            accepted.append(edge)
            continue
        new_links = comp_links[ra] | comp_links[rb]
        new_outlets = comp_outlets[ra] + comp_outlets[rb]
        max_out = max(new_outlets.values()) if new_outlets else 0
        if enforce_component_guard and (
                len(new_links) > MAX_COMPONENT_RECORDS
                or max_out > MAX_OUTLET_RECORDS):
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
    dropped = set()
    new_cards = []
    for _root, members in sorted(comps.items(), key=lambda kv: min(kv[1])):
        if len(members) < 2:
            continue
        recs = []
        template = None
        for ci in sorted(members):
            card = base_cards[ci]
            template = template or card
            recs.extend([r for r in card.get('records') or []
                         if r.get('articleLink')])
            dropped.add(ci)
        recs.sort(key=lambda r: (str(r.get('published') or ''),
                                 str(r.get('articleLink') or '')))
        new_card = SPLIT._write_card(
            template, recs, 'ev_%d' % (len(new_cards) + 1))
        SPLIT._refresh_card(new_card)
        new_cards.append(new_card)
    cards = [c for ci, c in enumerate(base_cards) if ci not in dropped]
    cards.extend(new_cards)
    info = {
        'acceptedEdges': len(accepted),
        'mergedComponents': len(new_cards),
        'droppedCards': len(dropped),
        'refusedByComponentGuard': refused_comp,
        'refusedByCardGate': refused_gate,
    }
    return cards, info


def merge_cards_evidence(cards=None, ctx=None, candidate_feats=None,
                         weights=None, bias=None, threshold=None,
                         enforce_component_guard=True,
                         enforce_card_gate=True, enforce_guard=False,
                         truth_path=None):
    """Join base cards whose best cross-outlet pair score is >= threshold."""
    if weights is None:
        weights = ROUND11_WEIGHTS
    if bias is None:
        bias = ROUND11_BIAS
    if threshold is None:
        threshold = ROUND11_THRESHOLD
    if ctx is None:
        ctx = prepare_context(cards or [])
    if candidate_feats is None:
        candidate_feats, _stats = build_candidate_pairs(ctx)
    ce = card_edge_scores(ctx, candidate_feats, weights, bias)
    edges = sorted(
        ((v[0], k, v[1], v[2]) for k, v in ce.items()
         if threshold is not None and v[0] >= threshold),
        key=lambda x: (-x[0], x[1]))
    merged, info = _build_merged_cards(
        ctx['cards'], edges,
        enforce_component_guard=enforce_component_guard,
        enforce_card_gate=enforce_card_gate)
    info.update({'threshold': threshold, 'candidatePairs': len(candidate_feats),
                 'cardPairsScored': len(ce),
                 'cardPairsAboveThreshold': len(edges)})
    if enforce_guard:
        # Same final guard shape as the anchor path: wrong pair count <= 4,
        # no new wrong pairs, component <= 40, outlet <= 8, card gate 0 bad.
        try:
            truth_file = Path(truth_path) if truth_path else (
                ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json')
            import review25_missing_field as R25M
            truth = {}
            hand = set()
            for p in json.loads(truth_file.read_text()).get('pairs', []):
                if p.get('linkA') and p.get('linkB'):
                    key = tuple(sorted((p['linkA'], p['linkB'])))
                    truth[key] = p.get('verdict')
                    if (p.get('source') != 'review9_full_audit'
                            and p.get('verdict') == 'correct'
                            and p.get('source')):
                        hand.add(key)
            before = AM._stable_wrong_pairs(
                R25M, ctx['cards'], truth, hand)
            after = AM._stable_wrong_pairs(R25M, merged, truth, hand)
            new_wrong = sorted(after - before)
            largest, max_out = AM._largest_and_outlet(merged)
            gate_bad = AM._card_gate_bad(merged)
            ok = (len(after) <= MAX_WRONG and not new_wrong
                  and largest <= MAX_COMPONENT_RECORDS
                  and max_out <= MAX_OUTLET_RECORDS
                  and gate_bad == 0)
            info.update({
                'wrongBefore': len(before), 'wrongAfter': len(after),
                'newWrongPairs': len(new_wrong),
                'largestComponent': largest, 'maxOutletRecords': max_out,
                'cardGateBad': gate_bad, 'ok': bool(ok),
            })
            if not ok:
                merged = ctx['cards']
        except Exception as exc:
            info.update({'ok': False, 'guardError': str(exc)})
    else:
        largest, max_out = AM._largest_and_outlet(merged)
        info.update({
            'ok': True,
            'largestComponent': largest,
            'maxOutletRecords': max_out,
            'cardGateBad': AM._card_gate_bad(merged),
        })
    LAST_GUARD.clear()
    LAST_GUARD.update(info)
    return merged
