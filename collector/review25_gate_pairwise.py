#!/usr/bin/env python3
"""Review 25 round 16: pairwise clique splitter on the real gate merge path.

Flag: BREADTH_EVENT2B_PAIRWISE_SPLIT
  off (default)       no change; real gate path is exactly today's path
  clique              split real cards so records are a direct clique
  clique_body_split   clique plus body topic-disagreement veto

The splitter only splits existing cards; it never joins two base cards, so
no middle article or two-hop chain can join cards.  Pair-test results are
cached in /tmp/round16_gate_pair_cache.pkl between runs.
"""
from __future__ import annotations

import hashlib
import json
import os
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

FLAG_ENV = 'BREADTH_EVENT2B_PAIRWISE_SPLIT'
CACHE_PATH = Path('/tmp/round16_gate_pair_cache.pkl')
MODES = ('off', 'clique', 'clique_body_split')

_CACHE = None
_BODY_CTX = None
_ACTIONS_BY_ID = None
_ALIASES = None
LAST_STATS = {}


def get_mode():
    raw = str(os.environ.get(FLAG_ENV) or 'off').strip().lower()
    raw = raw.replace('-', '_')
    if raw in ('', '0', 'false', 'no', 'off', 'none'):
        return 'off'
    if raw in ('clique', 'on', 'true', 'yes', '1'):
        return 'clique'
    if raw in ('clique_body_split', 'body_split', 'body_split_clique',
               'clique_body'):
        return 'clique_body_split'
    return 'off'


def _cache():
    global _CACHE
    if _CACHE is None:
        try:
            if CACHE_PATH.exists():
                _CACHE = pickle.loads(CACHE_PATH.read_bytes())
            else:
                _CACHE = {'direct': {}, 'bodySplit': {}}
        except Exception:
            _CACHE = {'direct': {}, 'bodySplit': {}}
        _CACHE.setdefault('direct', {})
        _CACHE.setdefault('bodySplit', {})
    return _CACHE


def save_cache():
    if _CACHE is None:
        return
    try:
        tmp = CACHE_PATH.with_name(
            CACHE_PATH.name + '.%d.tmp' % os.getpid())
        tmp.write_bytes(pickle.dumps(_CACHE))
        os.replace(tmp, CACHE_PATH)
    except Exception:
        pass


def _outlet_map(articles=None, records=None):
    out = {}
    for r in records or []:
        link = r.get('articleLink')
        if link and r.get('outlet'):
            out[link] = r.get('outlet')
    for a in articles or []:
        link = a.get('link')
        if link and a.get('outlet'):
            out[link] = a.get('outlet')
    return out


def _body_context(articles=None, records=None):
    global _BODY_CTX
    if _BODY_CTX is not None:
        return _BODY_CTX
    import review25_new_evidence as NB
    rows = NB.load_body_rows()
    by_link = {r.get('articleLink'): r for r in records or []
               if r.get('articleLink')}
    ctx = {'outlet': _outlet_map(articles, records),
           'rec_by_link': by_link}
    _BODY_CTX = NB.prepare_body_context(ctx, rows)
    return _BODY_CTX


def _body_split(la, lb, articles=None, records=None):
    if not la or not lb:
        return False
    cache = _cache()['bodySplit']
    key = (la, lb) if la < lb else (lb, la)
    if key in cache:
        return cache[key]
    import review25_new_evidence as NB
    bctx = _body_context(articles, records)
    ev = NB.body_pair_evidence({}, bctx, la, lb)
    res = bool(ev.get('split'))
    cache[key] = res
    return res


def _direct_key(a, b):
    def fp(r):
        ft = r.get('fullText')
        ft_sig = ''
        if ft:
            try:
                ft_sig = hashlib.sha1(
                    json.dumps(ft, sort_keys=True, default=str).encode()
                ).hexdigest()[:12]
            except Exception:
                ft_sig = str(len(str(ft)))
        return (
            str(r.get('action') or ''),
            str((r.get('subject') or {}).get('key') or ''),
            str((r.get('place') or {}).get('key') or ''),
            str((r.get('day') or {}).get('iso') or ''),
            str(r.get('pieceType') or ''),
            int(bool(ft)), ft_sig,
        )
    la, lb = a.get('articleLink'), b.get('articleLink')
    if la and lb:
        pair = (la, lb) if la < lb else (lb, la)
    else:
        pair = (str(la), str(lb))
    return pair + (fp(a), fp(b))


def _direct_pair(a, b, articles=None, records=None, mode='clique'):
    if mode == 'clique_body_split':
        la, lb = a.get('articleLink'), b.get('articleLink')
        if _body_split(la, lb, articles, records):
            return False
    cache = _cache()['direct']
    key = _direct_key(a, b)
    if key in cache:
        return cache[key]
    import event as E
    try:
        ok = bool(E.widened_compatible(a, b, enforce_piece_type=True))
    except Exception:
        ok = False
    cache[key] = ok
    return ok


def _gate_clean(recs):
    import split_mixed_cards as SPLIT
    cf = SPLIT.card_fields(recs)
    return (SPLIT.actions_compatible(cf['actions'])
            and SPLIT.objects_related(cf['objects'])
            and SPLIT.places_share_chain(cf['places']))


def _make_card(recs, template, name):
    import event as E
    global _ACTIONS_BY_ID, _ALIASES
    if _ACTIONS_BY_ID is None:
        _ACTIONS_BY_ID = {a['id']: a for a in E.load_actions()}
    if _ALIASES is None:
        _ALIASES = E.load_aliases()
    recs = sorted(recs, key=lambda r: (str(r.get('published') or ''),
                                       str(r.get('articleLink') or '')))
    full = [r for r in recs if r.get('groupable')
            and r.get('subject') and r.get('action')
            and (r.get('subject') or {}).get('key')]
    first = full[0] if full else recs[0]
    action = first.get('action') if full else None
    subj = first.get('subject') or {}
    raw = '|'.join(sorted(str(r.get('articleLink')) for r in recs))
    gid = 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]
    g = {
        'id': gid,
        'action': action,
        'subjectKey': subj.get('key', '') if full else '',
        'subjectType': subj.get('type', '') if full else '',
        'records': recs,
    }
    E._fill_group_proofs(g, _ACTIONS_BY_ID, _ALIASES)
    chip = E.pick_chip(g)
    facts, proofs = E.pick_agreed_facts(g, _ACTIONS_BY_ID)
    reason = E.reason_code_for_card(g, chip, facts)
    titles = [r.get('title') for r in recs if r.get('title')]
    headline = titles[0] if titles else ''
    card = dict(template)
    card.update({
        'id': gid,
        'action': g['action'],
        'subjectKey': g['subjectKey'],
        'subjectType': g['subjectType'],
        'headline': headline,
        'chip': chip,
        'agreedFacts': facts,
        'proofsByOutlet': proofs,
        'proofMissingOutlets': sorted(
            o for o, p in proofs.items() if p.get('proofMissing')),
        'hiddenProofMissing': [],
        'reasonCode': reason,
        'records': recs,
        'outlets': sorted({r.get('outlet') for r in recs if r.get('outlet')}),
        'ownerGroups': sorted({
            r.get('ownerGroup') for r in recs if r.get('ownerGroup')}),
        'articleCount': len(recs),
        'day': (recs[0].get('day') or {}).get('iso'),
        'place': (recs[0].get('place') or {}).get('text'),
    })
    return card


def split_cards(cards, articles=None, records=None, mode=None):
    """Split each real card into a direct clique plus split-out members."""
    if mode is None:
        mode = get_mode()
    if mode == 'off':
        return cards, {'mode': 'off', 'cardsSplit': 0, 'membersSplit': 0}
    out = []
    cards_split = 0
    members_split = 0
    for card in cards:
        recs = sorted(
            [r for r in card.get('records') or [] if r.get('articleLink')],
            key=lambda r: (str(r.get('published') or ''),
                           str(r.get('articleLink') or '')))
        if len(recs) < 2:
            out.append(card)
            continue
        kept = [recs[0]]
        split = []
        for rec in recs[1:]:
            if all(_direct_pair(rec, k, articles, records, mode)
                   for k in kept):
                kept.append(rec)
            else:
                split.append(rec)
        # Keep card gate 0 bad after the split (and repair any mixed
        # multi-outlet card already present on the path).
        def _multi_outlet(recs_):
            return len({str(r.get('outlet') or '')
                        for r in recs_ if r.get('articleLink')}) >= 2
        while (len(kept) >= 2 and _multi_outlet(kept)
               and not _gate_clean(kept)):
            split.append(kept.pop())
        if not split:
            out.append(card)
            continue
        cards_split += 1
        members_split += len(split)
        if len(kept) == 1:
            out.append(_make_card(kept, card, 'kept'))
        else:
            out.append(_make_card(kept, card, 'kept'))
        for rec in split:
            out.append(_make_card([rec], card, 'split'))
    return out, {'mode': mode, 'cardsSplit': cards_split,
                 'membersSplit': members_split}


def apply_flag(cards, records=None, articles=None):
    """Apply the flag-controlled splitter to real gate cards."""
    mode = get_mode()
    if mode == 'off':
        LAST_STATS.clear()
        LAST_STATS.update({'mode': 'off', 'cardsSplit': 0,
                           'membersSplit': 0})
        return cards
    out, stats = split_cards(cards, articles=articles, records=records,
                             mode=mode)
    save_cache()
    LAST_STATS.clear()
    LAST_STATS.update(stats)
    LAST_STATS['cachePath'] = str(CACHE_PATH)
    return out
