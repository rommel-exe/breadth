#!/usr/bin/env python3
"""Review 25 round 13: body-text and third-article triad evidence.

Both sources are additive only.  A pair with no usable body keeps exactly the
round-11 score.  A pair that fails alone may join through one third article
from a third outlet; no triad edge is ever used recursively.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

import bodytext as BT  # noqa: E402
import bodytext_fields as BF  # noqa: E402
import digest as D  # noqa: E402
import event as E  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_model_shapes as MS  # noqa: E402
import text_similarity as TS  # noqa: E402
from place_hierarchy import (  # noqa: E402
    normalize_place_key, place_known, places_conflict)

SIDECAR_DIR = ROOT / 'docs' / 'data' / 'bodytext'
PROPER_RE = re.compile(
    r"\b(?:[A-Z][a-zA-Z’'\-]+(?:\s+[A-Z][a-zA-Z’'\-]+){0,3})\b")
PERSON_RE = re.compile(
    r"\b([A-Z][a-z]+(?:[-’'][A-Z]?[a-z]+)*(?:\s+[A-Z][a-z]+(?:[-’'][A-Z]?[a-z]+)*){1,2})\b")
NUM_UNIT_RE = re.compile(
    r'(?P<prefix>\$)?(?P<num>\d+(?:[.,]\d+)?)\s*'
    r'(?P<unit>per\s+cent|percent|%|million|billion|bn|km/h|km|kg|'
    r'people|men|women|children|stores|jobs|years|days|hours|minutes|'
    r'points|goals|runs|wickets|degrees?|c|tonnes|dollars|km2|hectares)\b',
    re.I)
PROPER_STOP = {
    'the', 'a', 'an', 'this', 'that', 'these', 'those', 'he', 'she', 'it',
    'they', 'we', 'i', 'but', 'and', 'or', 'if', 'when', 'while', 'after',
    'before', 'in', 'on', 'at', 'to', 'of', 'for', 'from', 'with', 'by',
    'as', 'is', 'was', 'were', 'are', 'has', 'have', 'had', 'said', 'says',
    'mr', 'mrs', 'ms', 'dr', 'new', 'one', 'two', 'three', 'four', 'five',
}
PERSON_STOP = set(BF.PERSON_STOP) | {
    'the', 'mr', 'mrs', 'ms', 'dr', 'police', 'court', 'council', 'government',
}
ORG_RE = re.compile(
    r'\b([A-Z][A-Za-z&.\'\-]*(?:\s+[A-Z][A-Za-z&.\'\-]*){0,4})\s+'
    r'(?:Ltd|Limited|Pty|Inc|Corp|Corporation|Company|Group|Council|'
    r'Court|Commission|University|Institute|Association|Party|Ministry|'
    r'Fund|Bank)\b')


def load_body_rows(sidecar_dir=None):
    """Load ok body rows from the sidecar with collector/bodytext.py."""
    folder = Path(sidecar_dir) if sidecar_dir else SIDECAR_DIR
    rows = {}
    if not folder.exists():
        return rows
    for path in sorted(folder.glob('*.jsonl.gz')):
        # The sidecar rows use `link` (bodytext.load_jsonl_gz keys by `url`,
        # which these rows do not carry), so read the same sidecar lines with
        # the bodytext module's JSONL gzip format here.
        with gzip.open(path, 'rt', encoding='utf-8') as fh:
            for line in fh:
                if not line.strip():
                    continue
                row = json.loads(line)
                status = row.get('status')
                text = str(row.get('text') or '')
                if status not in (None, 'ok') or not text.strip():
                    continue
                link = row.get('link') or row.get('url')
                if link:
                    row = dict(row)
                    row['link'] = link
                    rows[link] = row
    return rows


def _proper_nouns(text):
    out = set()
    for m in PROPER_RE.finditer(str(text or '')):
        phrase = m.group(0).strip(" .,'\"“”‘’()[]")
        toks = [t.lower().strip(".,'\"“”‘’") for t in phrase.split()]
        if not toks or all(t in PROPER_STOP for t in toks):
            continue
        if len(toks) == 1 and len(toks[0]) < 3:
            continue
        out.add(' '.join(toks))
    return out


def _alias_matcher(aliases):
    """One combined regex for person/organisation surfaces (fast scan)."""
    kinds = ('person', 'organisation', 'team')
    surfaces = [s for s in aliases.surfaces_sorted
                if aliases.surface_type.get(s) in kinds]
    if not surfaces:
        return None, {}
    pat = re.compile(
        r'(?<![A-Za-z0-9])(?:' +
        '|'.join(re.escape(s).replace(r'\ ', r'\s+')
                 for s in surfaces) +
        r')(?![A-Za-z0-9])', re.I)
    lookup = {}
    for s in surfaces:
        key = ' '.join(s.lower().replace('’', "'").split())
        lookup[key] = (aliases.surface_map.get(s),
                       aliases.surface_type.get(s))
    return pat, lookup


def _scan_alias_matches(text, matcher):
    pat, lookup = matcher
    out = set()
    if pat is None:
        return out
    t = str(text or '').replace('’', "'").lower()
    for m in pat.finditer(t):
        key = ' '.join(m.group(0).split())
        canon, typ = lookup.get(key, (None, None))
        if canon:
            out.add((typ, str(canon)))
    return out


def _people_regex(text):
    out = set()
    for m in PERSON_RE.finditer(str(text or '')):
        phrase = m.group(1).strip()
        toks = [x.lower().strip(".,'\"“”‘’") for x in phrase.split()]
        if not toks or any(x in PERSON_STOP for x in toks):
            continue
        if len(toks) >= 2:
            out.add(' '.join(toks))
    return out


def _places(text):
    out = set()
    t = str(text or '')
    for m in D.PLACE_RE.finditer(t):
        key = normalize_place_key(m.group(0))
        if key and key in D.PLACE_PARENT and place_known(key):
            out.add(key)
    return out


def _orgs_regex(text):
    out = set()
    t = str(text or '')
    for m in ORG_RE.finditer(t):
        surface = m.group(0).strip()
        key = normalize_place_key(surface)
        if key and key not in PROPER_STOP:
            out.add(key)
    return out


def _numbers_with_units(text):
    out = set()
    t = str(text or '')
    for m in NUM_UNIT_RE.finditer(t):
        num = m.group('num').replace(',', '.')
        unit = re.sub(r'\s+', '_', m.group('unit').lower())
        if unit in ('%', 'per_cent', 'percent'):
            unit = 'percent'
        if m.group('prefix'):
            out.add(('$' + num, unit))
        else:
            out.add((num, unit))
    return out


def _extract_article_evidence(text, aliases, matcher=None):
    if matcher is None:
        matcher = _alias_matcher(aliases)
    sentences = BF.split_sentences(text)
    topic_text = ' '.join(sentences[:3])
    full_matches = _scan_alias_matches(text, matcher)
    topic_matches = _scan_alias_matches(topic_text, matcher)
    places = _places(text)
    people = {c for typ, c in full_matches if typ == 'person'}
    people |= _people_regex(text)
    orgs = {c for typ, c in full_matches
            if typ in ('organisation', 'team')}
    orgs |= _orgs_regex(text)
    numbers = _numbers_with_units(text)
    proper = _proper_nouns(text)
    topic_people = {c for typ, c in topic_matches if typ == 'person'}
    topic_people |= _people_regex(topic_text)
    return {
        'full_places': places,
        'full_people': people,
        'full_orgs': orgs,
        'full_numbers': numbers,
        'full_proper': proper,
        'topic_places': _places(topic_text),
        'topic_people': topic_people,
        'topic_numbers': _numbers_with_units(topic_text),
        'topic_proper': _proper_nouns(topic_text),
        'topic_text': topic_text,
    }


def prepare_body_context(ctx, body_rows=None, sidecar_dir=None):
    """Extract body evidence and body TF-IDF models for links with a body."""
    rows = body_rows if body_rows is not None else load_body_rows(sidecar_dir)
    aliases = E.load_aliases()
    matcher = _alias_matcher(aliases)
    evidence = {}
    texts = {}
    tokdocs = []
    links = []
    for link, row in rows.items():
        text = str(row.get('text') or '').strip()
        if not text:
            continue
        texts[link] = text
        evidence[link] = _extract_article_evidence(text, aliases, matcher)
        outlet = ctx.get('outlet', {}).get(link)
        outlet_name = ''
        rec = ctx.get('rec_by_link', {}).get(link) or {}
        outlet_name = rec.get('outletName') or ''
        tokdocs.append(TS.normalize_text(text, outlet, outlet_name))
        links.append(link)
    model = TS.TfidfModel(tokdocs) if tokdocs else None
    index = {link: i for i, link in enumerate(links)}
    return {
        'rows': rows,
        'texts': texts,
        'evidence': evidence,
        'model': model,
        'index': index,
        'outlet': dict(ctx.get('outlet') or {}),
    }


def _body_cosine(body_ctx, la, lb):
    if body_ctx is None:
        return 0.0
    model = body_ctx.get('model')
    ia = body_ctx['index'].get(la)
    ib = body_ctx['index'].get(lb)
    if model is None or ia is None or ib is None:
        return 0.0
    na, nb = model.norms[ia], model.norms[ib]
    if na == 0 or nb == 0:
        return 0.0
    va, vb = model.vectors[ia], model.vectors[ib]
    if len(va) > len(vb):
        va, vb = vb, va
    s = sum(w * vb.get(tok, 0.0) for tok, w in va.items()) / (na * nb)
    return round(s, 5)


def body_pair_evidence(ctx, body_ctx, la, lb):
    """Return additive flags, split reason and body cosine for one pair.

    If either side has no body text, every additive flag is false, split is
    None and the cosine is 0: the pair score stays exactly the round-11 score.
    """
    empty = {
        'bothBodies': False,
        'sharedPerson': False,
        'sharedPlace': False,
        'sharedOrg': False,
        'sharedProper': False,
        'sharedNumber': False,
        'bodyCosine': 0.0,
        'split': None,
        'splitReason': '',
    }
    if body_ctx is None:
        return empty
    ea = body_ctx['evidence'].get(la)
    eb = body_ctx['evidence'].get(lb)
    if not ea or not eb:
        return empty
    out = dict(empty)
    out['bothBodies'] = True
    out['sharedPerson'] = bool(ea['full_people'] & eb['full_people'])
    out['sharedPlace'] = bool(ea['full_places'] & eb['full_places'])
    out['sharedOrg'] = bool(ea['full_orgs'] & eb['full_orgs'])
    out['sharedProper'] = bool(ea['full_proper'] & eb['full_proper'])
    out['sharedNumber'] = bool(ea['full_numbers'] & eb['full_numbers'])
    out['bodyCosine'] = _body_cosine(body_ctx, la, lb)
    split = None
    detail = ''
    pa, pb = ea['topic_places'], eb['topic_places']
    if pa and pb and all(places_conflict(x, y)
                         for x in pa for y in pb):
        split = 'topic_place_conflict'
        detail = 'topic places %s vs %s' % (sorted(pa), sorted(pb))
    else:
        ppl_a, ppl_b = ea['topic_people'], eb['topic_people']
        if ppl_a and ppl_b and not (ppl_a & ppl_b):
            split = 'topic_people_differ'
            detail = 'topic people %s vs %s' % (sorted(ppl_a), sorted(ppl_b))
        else:
            na_, nb_ = ea['topic_numbers'], eb['topic_numbers']
            if na_ and nb_ and not (na_ & nb_):
                split = 'topic_numbers_differ'
                detail = 'topic numbers %s vs %s' % (
                    sorted(na_), sorted(nb_))
    out['split'] = split
    out['splitReason'] = detail
    return out


def enhanced_feature_dict(feat, body_ev):
    """Return feature dict with body evidence added; unchanged without body."""
    f2 = dict(feat)
    if not body_ev.get('bothBodies') or body_ev.get('split'):
        return f2
    if body_ev.get('sharedPerson'):
        f2['shared_named_person'] = 1.0
    if body_ev.get('sharedPlace'):
        f2['shared_specific_place'] = 1.0
    if body_ev.get('sharedProper') or body_ev.get('sharedNumber'):
        f2['anchor_repeated'] = 1.0
    if body_ev.get('bodyCosine', 0.0):
        f2['text_similarity'] = max(float(f2.get('text_similarity', 0.0)),
                                    float(body_ev['bodyCosine']))
    return f2


def card_edges_with_body(ctx, cards, feats, weights, bias, threshold,
                         body_ctx=None, use_body=False):
    """Best card-pair score, optionally with additive body evidence."""
    card_of = ctx['link_card']
    ce = {}
    pair_cache = {}
    for (la, lb), d in feats.items():
        ca, cb = card_of.get(la), card_of.get(lb)
        if ca is None or cb is None or ca == cb:
            continue
        bev = body_pair_evidence(ctx, body_ctx, la, lb) if use_body \
            else None
        if use_body and bev.get('split'):
            continue
        f2 = enhanced_feature_dict(d, bev) if use_body else d
        s = ES.score_feature_dict(f2, weights, bias)
        ck = (ca, cb) if ca < cb else (cb, ca)
        old = ce.get(ck)
        if old is None or s > old[0]:
            ce[ck] = (s, la, lb, f2)
            pair_cache[ck] = bev
    return ce, pair_cache


def body_split_links(ctx, base_cards, body_ctx, feats, weights, bias,
                     threshold, use_body=True):
    """Return card pairs whose best body-backed join is blocked by a split."""
    if not use_body or body_ctx is None:
        return set()
    split_pairs = set()
    for (la, lb), d in feats.items():
        ca, cb = ctx['link_card'].get(la), ctx['link_card'].get(lb)
        if ca is None or cb is None or ca == cb:
            continue
        bev = body_pair_evidence(ctx, body_ctx, la, lb)
        if bev.get('split'):
            # Only record it as blocking if the score without the split would
            # clear the threshold (a pair the score would join).
            s = ES.score_feature_dict(d, weights, bias)
            if s >= threshold:
                ck = (ca, cb) if ca < cb else (cb, ca)
                split_pairs.add(ck)
    return split_pairs


def _triad_evidence_sets(ctx, body_ctx=None, use_body=False):
    """Evidence keys per article; one shared key across three articles."""
    out = defaultdict(set)
    for link, masks in ctx['anchor_masks'].items():
        for a in masks:
            out[link].add('anchor:' + a)
    for link, vals in ctx['person_map'].items():
        for v in vals:
            out[link].add('person:' + v)
    for link, vals in ctx['org_map'].items():
        for v in vals:
            out[link].add('org:' + v)
    for link, vals in ctx['place_map'].items():
        for v in vals:
            out[link].add('place:' + v)
    if use_body and body_ctx:
        for link, ev in body_ctx['evidence'].items():
            for v in ev['full_people']:
                out[link].add('body:person:' + v)
            for v in ev['full_orgs']:
                out[link].add('body:org:' + v)
            for v in ev['full_places']:
                out[link].add('body:place:' + v)
            for v in ev['full_proper']:
                out[link].add('body:proper:' + v)
            for num, unit in ev['full_numbers']:
                out[link].add('body:number:%s:%s' % (unit, num))
    return out


def triad_support_map(ctx, body_ctx=None, use_body=False, triads=None):
    """Map card pair -> example triad supporting it.

    A triad uses three distinct articles from three distinct cards/outlets,
    all sharing one evidence key.  The third article must not be a digest or
    non-event.  Triad support is computed on the base articles only and is
    never fed back into another triad (one hop only).
    """
    if body_ctx is None:
        body_ctx = prepare_body_context(ctx, {})
    key_to_links = defaultdict(set)
    sets = _triad_evidence_sets(ctx, body_ctx, use_body)
    non_event = set(ctx.get('non_event') or set())
    card_ne = set(ctx.get('card_ne') or set())
    link_card = ctx['link_card']
    outlet = ctx['outlet']
    for link, keys in sets.items():
        card = link_card.get(link)
        if card is None or link in non_event or card in card_ne:
            continue
        if not outlet.get(link):
            continue
        for k in keys:
            key_to_links[k].add(link)
    support = {}
    triads_by_key = Counter()
    for key, links in key_to_links.items():
        by_card = defaultdict(lambda: defaultdict(list))
        for link in links:
            c = link_card.get(link)
            if c is None:
                continue
            by_card[c][outlet.get(link)].append(link)
        cards_k = sorted(by_card)
        if len(cards_k) < 3:
            continue
        # Outlets available among cards for this key.
        outlets_by_card = {
            c: set(by_card[c]) for c in cards_k}
        all_outlets = set().union(*outlets_by_card.values())
        if len(all_outlets) < 3:
            continue
        triads_by_key[key] = len(cards_k)
        for i in range(len(cards_k)):
            ca = cards_k[i]
            for j in range(i + 1, len(cards_k)):
                cb = cards_k[j]
                ck = (ca, cb)
                if ck in support:
                    continue
                oa_set, ob_set = outlets_by_card[ca], outlets_by_card[cb]
                if not (oa_set | ob_set) or len(oa_set | ob_set) < 2:
                    continue
                other_outlets = set()
                for cc in cards_k:
                    if cc in (ca, cb):
                        continue
                    other_outlets |= outlets_by_card[cc]
                if not other_outlets:
                    continue
                found = None
                for oa in sorted(oa_set):
                    for ob in sorted(ob_set):
                        if oa == ob:
                            continue
                        for oc in sorted(other_outlets):
                            if oc in (oa, ob):
                                continue
                            # Find links with these outlets on the three cards.
                            for cc in cards_k:
                                if cc in (ca, cb):
                                    continue
                                if oc not in outlets_by_card[cc]:
                                    continue
                                la = by_card[ca][oa][0]
                                lb = by_card[cb][ob][0]
                                lc = by_card[cc][oc][0]
                                if len({la, lb, lc}) == 3:
                                    found = {
                                        'key': key, 'outletA': oa,
                                        'outletB': ob, 'outletC': oc,
                                        'linkA': la, 'linkB': lb, 'linkC': lc,
                                        'cardC': cc,
                                    }
                                    break
                            if found:
                                break
                        if found:
                            break
                    if found:
                        break
                if found:
                    support[ck] = found
    return support, {
        'triadKeys': len(key_to_links),
        'keysWithThreeOutlets': sum(
            1 for k, v in key_to_links.items()
            if len({outlet.get(l) for l in v if outlet.get(l)}) >= 3),
        'supportedCardPairs': len(support),
    }


def _build_edges(ce, cards, extra_edges=None):
    edges = []
    for ck, v in ce.items():
        edges.append((v[0], ck, v[1], v[2]))
    if extra_edges:
        edges.extend(extra_edges)
    # Prefer the highest score for duplicate card pairs.
    best = {}
    for e in edges:
        old = best.get(e[1])
        if old is None or e[0] > old[0]:
            best[e[1]] = e
    return sorted(best.values(), key=lambda x: (-x[0], x[1]))


def _cluster_filter_edges(edges, card_of_pair, ctx, weights, bias):
    """Filter edges by card triangle or two independent signal families."""
    adj = defaultdict(set)
    for e in edges:
        ck = e[1]
        adj[ck[0]].add(ck[1])
        adj[ck[1]].add(ck[0])
    chosen = []
    stats = Counter({
        'edges': len(edges), 'triangleSupported': 0,
        'familiesSupported': 0, 'refusedLone': 0,
    })
    for e in edges:
        s, ck, la, lb, f2 = e
        tri = bool(adj[ck[0]] & adj[ck[1]])
        fams = MS.signal_families(f2)
        ok = tri or len(fams) >= 2
        if tri:
            stats['triangleSupported'] += 1
        if len(fams) >= 2:
            stats['familiesSupported'] += 1
        if ok:
            chosen.append((s, ck, la, lb))
        else:
            stats['refusedLone'] += 1
    return chosen, dict(stats)


def merge_round13(ctx, cards, feats, weights, bias, threshold,
                  body_ctx=None, use_body=False, use_triad=False,
                  use_cluster=False):
    """Build edges from pair score plus additive body/triad evidence.

    Returns (merged_cards, info).  All edge sets keep no-body scores exactly
    equal to the baseline and enforce component<=40, outlet<=8 and card gate.
    """
    cards = list(cards)
    ce, pair_cache = card_edges_with_body(
        ctx, cards, feats, weights, bias, threshold,
        body_ctx=body_ctx, use_body=use_body)
    base_edges = []
    for ck, v in ce.items():
        if v[0] >= threshold:
            base_edges.append((v[0], ck, v[1], v[2], v[3]))
    blocked = set()
    if use_body:
        blocked = body_split_links(
            ctx, cards, body_ctx, feats, weights, bias, threshold,
            use_body=True)
        base_edges = [e for e in base_edges if e[1] not in blocked]
    extra = []
    triad_info = {}
    if use_triad:
        support, triad_info = triad_support_map(
            ctx, body_ctx=body_ctx, use_body=use_body)
        triad_examples = []
        for ck, sup in sorted(support.items()):
            if ck in blocked:
                continue
            la, lb = sup['linkA'], sup['linkB']
            # A triad supports a pair that fails alone; if it already clears
            # the threshold the base edge is used and no duplicate is needed.
            old = ce.get(ck)
            if old is not None and old[0] >= threshold:
                continue
            f = feats.get(ES._keypair(la, lb))
            if f is None:
                f, _flags = ES.pair_feature_dict(ctx, la, lb,
                                                 compute_text=True)
            bev = body_pair_evidence(ctx, body_ctx, la, lb) \
                if use_body else None
            if use_body and bev and bev.get('split'):
                continue
            f2 = enhanced_feature_dict(f, bev) if use_body else f
            s = ES.score_feature_dict(f2, weights, bias)
            extra.append((s, ck, la, lb, f2))
            triad_examples.append({
                'cardPair': list(ck), 'score': round(s, 6),
                'key': sup['key'], 'linkA': la, 'linkB': lb,
                'linkC': sup['linkC'], 'outletC': sup['outletC'],
            })
        triad_info['addedEdges'] = len(extra)
        triad_info['examples'] = triad_examples[:10]
    # Combine base and triad edges; each edge needs features for cluster.
    feature_by_ck = {}
    for ck, v in ce.items():
        feature_by_ck[ck] = v[3]
    for e in extra:
        feature_by_ck[e[1]] = e[4]
    all_edges = []
    for s, ck, la, lb, f2 in base_edges + extra:
        all_edges.append((s, ck, la, lb, f2))
    # Deduplicate by card pair keeping highest score.
    best = {}
    for e in all_edges:
        old = best.get(e[1])
        if old is None or e[0] > old[0]:
            best[e[1]] = e
    edges_n = sorted(best.values(), key=lambda x: (-x[0], x[1]))
    cluster_info = {}
    if use_cluster:
        # Triad edges are already supported by a third article; mark them
        # separately so the cluster filter keeps them or checks families.
        triad_cks = {e[1] for e in extra}
        if use_cluster:
            # triangle/two-family check on the combined edge graph
            adj = defaultdict(set)
            for e in edges_n:
                ck = e[1]
                adj[ck[0]].add(ck[1])
                adj[ck[1]].add(ck[0])
            chosen = []
            st = Counter({'edges': len(edges_n),
                          'triangleSupported': 0,
                          'triadSupported': 0,
                          'familiesSupported': 0,
                          'refusedLone': 0})
            for e in edges_n:
                s, ck, la, lb, f2 = e
                tri = bool(adj[ck[0]] & adj[ck[1]])
                fams = MS.signal_families(f2)
                is_triad = ck in triad_cks
                if tri:
                    st['triangleSupported'] += 1
                if is_triad:
                    st['triadSupported'] += 1
                if len(fams) >= 2:
                    st['familiesSupported'] += 1
                if tri or is_triad or len(fams) >= 2:
                    chosen.append((s, ck, la, lb))
                else:
                    st['refusedLone'] += 1
            edges_n = chosen
            cluster_info = dict(st)
    merge_edges = sorted(
        [(e[0], e[1], e[2], e[3]) for e in edges_n],
        key=lambda x: (-x[0], x[1]))
    merged, info = ES._build_merged_cards(
        cards, merge_edges, enforce_component_guard=True,
        enforce_card_gate=True)
    info.update({
        'useBody': use_body,
        'useTriad': use_triad,
        'useCluster': use_cluster,
        'blockedByBodySplit': len(blocked),
        'triad': triad_info,
        'cluster': cluster_info,
        'threshold': threshold,
        'baseEdges': len(base_edges),
        'totalEdgesPassed': len(merge_edges),
    })
    return merged, info
