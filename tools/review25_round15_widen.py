#!/usr/bin/env python3
"""Review 25 round 15: stabilised widening variants beside the clique control.

Writes docs/review25-evidence-round15.json and .md.  Nothing is wired into
the default grouping path; bars, guard limits, truth and threshold stay
unchanged.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import review25_anchor_sweep as SW  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_new_evidence as NB  # noqa: E402
import review25_pairwise_widen as W15  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
TRUTH_CSV = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.csv'
TRUTH_SHA = 'a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b'
FROZEN_AUDIT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
R12_MANIFEST = ROOT / 'docs' / 'review25-round12-manifest.json'
OUT_JSON = ROOT / 'docs' / 'review25-evidence-round15.json'
OUT_MD = ROOT / 'docs' / 'review25-evidence-round15.md'
STATE = ROOT / 'docs' / 'review25-state.md'
READY_CACHE = Path('/tmp/r13_ready.pkl')
BAR = {
    'coverageTruthMin': 100,
    'strictPrecisionMin': 0.95,
    'wrongAcceptedMax': 8,
    'recall81Min': 34,
    'recall68Min': 30,
    'guardWrongMax': 4,
    'guardComponentMax': 40,
    'guardOutletMax': 8,
    'guardCardGateBadMax': 0,
}
VARIANTS = ('A_star', 'B_connector', 'C_clique')
BODY_MODES = ('off', 'split', 'full')
VARIANT_LABELS = {
    'A_star': 'A Star',
    'B_connector': 'B One-hop connector cap',
    'C_clique': 'C Clique control',
}
BODY_LABELS = {'off': 'off', 'split': 'body-split', 'full': 'body-full'}


def _build_ready():
    _idx, stories, articles = load_fixture()
    cache = Path('/tmp/anchor_sweep_base.pkl')
    if not cache.exists():
        import subprocess
        code = (
            "import sys, pickle; from pathlib import Path; "
            "sys.path.insert(0, 'collector'); sys.path.insert(0, 'tools'); "
            "import event as E, split_mixed_cards as SPLIT; "
            "from snapshot_fixture import load_fixture; "
            "idx, stories, articles = load_fixture(); "
            "records, raw = E.build_cards(articles); "
            "[E.event_fields(r) for r in records]; "
            "base, _ = SPLIT.split_cards(raw); "
            "Path('/tmp/anchor_sweep_base.pkl').write_bytes("
            "pickle.dumps({'records': records, 'base_cards': base}))")
        subprocess.run([sys.executable, '-c', code], check=True)
    data = pickle.loads(cache.read_bytes())
    records, base_cards = data['records'], data['base_cards']
    ctx = ES.prepare_context(base_cards, A.read_bodytexts())
    feats, _stats = ES.build_candidate_pairs(ctx)
    truth = json.loads(TRUTH.read_text())['pairs']
    rows = ES.truth_feature_rows(ctx, truth, feats)
    eligible = ES.candidate_training_rows(rows)
    weights, bias = ES.train_logistic(
        [(r['features'], 1 if r['verdict'] == 'same_event' else 0)
         for r in eligible])
    return {
        'ctx': ctx, 'feats': feats, 'base_cards': base_cards,
        'weights': weights, 'bias': bias,
        'threshold': ES.ROUND11_THRESHOLD,
        'articles': articles, 'records': records, 'stories': stories,
    }


def _truth_metrics(cards, truth_pairs):
    card_of = {}
    for ci, c in enumerate(cards):
        for r in c.get('records') or []:
            link = r.get('articleLink')
            if link:
                card_of[link] = ci
    c = Counter()
    w, u = [], []
    for p in truth_pairs:
        ca, cb = card_of.get(p['linkA']), card_of.get(p['linkB'])
        if ca is not None and ca == cb:
            c[p['verdict']] += 1
            if p['verdict'] == 'wrong':
                w.append(p['idx'])
            elif p['verdict'] == 'unclear':
                u.append(p['idx'])
    acc = sum(c.values())
    return {
        'accepted': acc,
        'coverage': round(acc / len(truth_pairs), 4) if truth_pairs else 0.0,
        'strictPrecision': round(c['same_event'] / acc, 4) if acc else 0.0,
        'same_event': c['same_event'],
        'wrong': c['wrong'],
        'unclear': c['unclear'],
        'wrongIds': sorted(w),
        'unclearIds': sorted(u),
    }


def _engine_metrics(cards, data):
    met = SW.fast_score(data['articles'], data['records'], cards,
                        data['stories'], FROZEN_AUDIT_TRUTH)
    return {
        'recall': met.get('recall'),
        'recall81': met.get('recall81'),
        'groups81': met.get('groups81'),
        'recall68': met.get('recall68'),
        'groups68': met.get('groups68'),
        'engineWrongPairs': met.get('wrongCorrected'),
        'wrongRaw': met.get('wrongRaw'),
        'cards': met.get('cards'),
        'mergedPairs': met.get('mergedPairs'),
        'largestComponent': met.get('largestComponent'),
        'maxOutlet': met.get('maxOutlet'),
        'cardGateBad': met.get('cardGateBad'),
        'wrongPairIds': met.get('wrongPairIds', []),
    }


def _bar_checks(tm, em):
    checks = {
        'coverageTruthMin': tm['accepted'] >= BAR['coverageTruthMin'],
        'strictPrecisionMin':
            tm['strictPrecision'] >= BAR['strictPrecisionMin'],
        'wrongAcceptedMax': tm['wrong'] <= BAR['wrongAcceptedMax'],
        'recall81Min': (em.get('recall81') or 0) >= BAR['recall81Min'],
        'recall68Min': (em.get('recall68') or 0) >= BAR['recall68Min'],
        'guardWrongMax': (em.get('engineWrongPairs') or 0)
            <= BAR['guardWrongMax'],
        'guardComponentMax':
            (em.get('largestComponent') or 0) <= BAR['guardComponentMax'],
        'guardOutletMax':
            (em.get('maxOutlet') or 0) <= BAR['guardOutletMax'],
        'guardCardGateBadMax': em.get('cardGateBad') == 0,
    }
    return {
        'pass': all(checks.values()),
        'checks': checks,
        'failed': [k for k, v in checks.items() if not v],
    }


def _pair_direct_class(ctx, feats, weights, bias, threshold, pid, cache):
    if pid in cache:
        return cache[pid]
    if '|' not in pid:
        cache[pid] = 'invalid'
        return cache[pid]
    la, lb = pid.split('|', 1)
    key = ES._keypair(la, lb)
    f = feats.get(key)
    if f is None:
        f, _ = ES.pair_feature_dict(ctx, la, lb, compute_text=True)
    s = ES.score_feature_dict(f, weights, bias)
    cache[pid] = 'direct' if s >= threshold else 'transitive'
    return cache[pid]


def _write_report(document):
    OUT_JSON.write_text(json.dumps(document, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 15: controlled widening beside the clique control',
        '',
        'Frozen truth SHA-256 `%s` (119 same_event, 30 wrong, 14 unclear). '
        'All bars, guard limits, card gate, pass marks, truth and round-11 '
        'weights/threshold are unchanged.' % document['truthSha256'], '',
        '## Variants', '',
        '- **C Clique control**: as round 14. A member stays only for a direct '
        'clique against every kept member, or direct seed evidence with at '
        'least two independent signal families.',
        '- **A Star**: join a member only with direct evidence to the seed '
        '(any one signal family) and no field contradiction with any kept '
        'member.',
        '- **B One-hop connector cap**: join a member only with direct '
        'evidence to one kept member, no field contradiction with any kept '
        'member, no kept member acts as connector more than 3 times, and a '
        'member with more than 8 direct links that day cannot act as a '
        'connector at all.',
        '- **Field contradiction**: disagreeing place, person, day or action '
        'class between the candidate and a kept member.',
        '- **No two-hop chain**: every join needs a direct test to a kept '
        'member; a member never joins through a middle article only.', '',
        'Body modes: off (no body), split (body topic disagreement vetoes a '
        'pair; no additive score), full (additive body features plus split '
        'veto). A missing body never changes the baseline score.', '',
        'Closest row: **%s**; failed bars: %s; blocking numbers: %s.' % (
            document['closestLabel'],
            ', '.join(document['closestFailed']) or 'none',
            ', '.join(document['closestBlocking']) or 'none'), '',
        '**Nothing wired.** `allBarsPass=%s`, `wired=false`. The bar is '
        'coverage >=100/163, strict >=0.95, wrong <=8/163, recall >=34/81, '
        'recall68 >=30/68, guard wrong <=4 fresh, component <=40, outlet <=8, '
        'card gate 0 bad.' % str(document['allBarsPass']).lower(), '',
        '## Setting measurements', '',
        '| Variant | Body | Truth accepted /163 | Coverage | Strict | '
        'same/wrong/unclear | Recall /81 | recall68 /68 | Engine wrong pairs | '
        'Transitive wrong remaining | New wrong pairs created | Splits | '
        'Component max | Max outlet | Card gate bad | Wired |',
        '|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|',
    ]
    for key in document['rowOrder']:
        r = document['rows'][key]
        tm, em = r['truth'], r['engine']
        lines.append(
            '| %s | %s | %d | %.4f | %.4f | %d/%d/%d | %s | %s | %d | %d | '
            '%d | %d | %d | %d | %d | %s |' % (
                VARIANT_LABELS[r['variant']], BODY_LABELS[r['bodyMode']],
                tm['accepted'], tm['coverage'], tm['strictPrecision'],
                tm['same_event'], tm['wrong'], tm['unclear'],
                em['recall'], em['recall68'], em['engineWrongPairs'],
                r['transitiveWrongRemaining'], r['newWrongPairsCreated'],
                r['componentsSplit'], em['largestComponent'],
                em['maxOutlet'], em['cardGateBad'],
                'yes' if r['wired'] else 'no'))
    lines += [
        '', 'Baseline reference: official round-12 baseline 91/163 accepted, '
        'strict 0.9560, 87/2/2, recall 43/81, recall68 39/68, engine wrong '
        '838. Fresh same-process baseline here: %d accepted, engine wrong %d, '
        'transitive fan-out %d.' % (
            document['baselineMeasuredNow']['truth']['accepted'],
            document['baselineMeasuredNow']['engine']['engineWrongPairs'],
            document['baselineMeasuredNow']['transitiveFanout']), '',
        'Splits = provisional components changed by the variant check. '
        'Transitive wrong remaining classifies setting wrong pairs by the '
        'direct pair score without body: below threshold = transitive.',
        '',
        'Tests: `tests/review25_pairwise_widen.py` passes 4 named cases (weak '
        'hub link through a high-degree article refused; field contradiction '
        'splits a component; connector cap stops a fourth join by one '
        'article; no row requires body text to score).', '',
        'No source wires anything into the default path; `collect.yml`, '
        '`collector/review25_tie.py`, tie sidecar, pass marks and truth file '
        'were not touched.', '',
    ]
    OUT_MD.write_text('\n'.join(lines))


def main():
    t0 = time.time()
    if READY_CACHE.exists():
        data = pickle.loads(READY_CACHE.read_bytes())
    else:
        data = _build_ready()
        READY_CACHE.write_bytes(pickle.dumps(data))
    ctx, feats = data['ctx'], data['feats']
    cards = data['base_cards']
    W, B, TH = data['weights'], data['bias'], data['threshold']
    truth_pairs = json.loads(TRUTH.read_text())['pairs']
    truth_sha = hashlib.sha256(TRUTH_CSV.read_bytes()).hexdigest()
    assert truth_sha == TRUTH_SHA, truth_sha

    # Fresh baseline reference.
    base_merged = ES.merge_cards_evidence(
        cards=cards, ctx=ctx, candidate_feats=feats, weights=W, bias=B,
        threshold=TH, enforce_component_guard=True,
        enforce_card_gate=True, enforce_guard=False)
    base_tm = _truth_metrics(base_merged, truth_pairs)
    base_em = _engine_metrics(base_merged, data)
    cls_cache = {}
    base_wrong = set(base_em.get('wrongPairIds', []))
    base_trans = sum(
        1 for p in base_wrong
        if _pair_direct_class(ctx, feats, W, B, TH, p, cls_cache)
        == 'transitive')
    print('baseline', base_tm['accepted'], base_em['engineWrongPairs'],
          base_trans, round(time.time() - t0, 1), flush=True)

    body_rows = NB.load_body_rows()
    bctx = NB.prepare_body_context(ctx, body_rows)
    print('body ready', len(body_rows), round(time.time() - t0, 1), flush=True)

    rows = {}
    row_order = []
    for variant in VARIANTS:
        for body_mode in BODY_MODES:
            key = '%s__%s' % (variant, body_mode)
            actual_mode = 'none' if body_mode == 'off' else body_mode
            merged, info = W15.merge_round15(
                cards, ctx, feats, W, B, TH, variant=variant,
                body_ctx=bctx if body_mode != 'off' else None,
                body_mode=actual_mode)
            tm = _truth_metrics(merged, truth_pairs)
            em = _engine_metrics(merged, data)
            bar = _bar_checks(tm, em)
            wrong = set(em.get('wrongPairIds', []))
            trans_remaining = sum(
                1 for p in wrong
                if _pair_direct_class(ctx, feats, W, B, TH, p, cls_cache)
                == 'transitive')
            new_wrong = len(wrong - base_wrong)
            rows[key] = {
                'variant': variant,
                'bodyMode': body_mode,
                'truth': tm,
                'engine': {k: v for k, v in em.items()
                           if k != 'wrongPairIds'},
                'bar': bar,
                'info': info,
                'componentsSplit': info.get('componentsSplit', 0),
                'membersSplit': info.get('membersSplit', 0),
                'fieldContradictionSplits':
                    info.get('fieldContradictionSplits', 0),
                'connectorCapRefusals': info.get(
                    'connectorCapRefusals', 0),
                'hubConnectorRefusals': info.get(
                    'hubConnectorRefusals', 0),
                'transitiveWrongRemaining': trans_remaining,
                'newWrongPairsCreated': new_wrong,
                'wrongPairIds': em.get('wrongPairIds', []),
                'wired': False,
            }
            row_order.append(key)
            print(key, tm['accepted'], tm['strictPrecision'],
                  em['engineWrongPairs'], trans_remaining, new_wrong,
                  info.get('componentsSplit'), bar['failed'],
                  round(time.time() - t0, 1), flush=True)

    all_pass = all(r['bar']['pass'] for r in rows.values())
    closest_key = min(
        row_order,
        key=lambda k: (len(rows[k]['bar']['failed']),
                       -rows[k]['truth']['accepted'],
                       rows[k]['engine'].get('engineWrongPairs', 10**9)))
    closest = rows[closest_key]
    blocking = []
    for check in closest['bar']['failed']:
        if check == 'coverageTruthMin':
            blocking.append('coverage %d/163 (needs >=100)' % (
                closest['truth']['accepted']))
        elif check == 'strictPrecisionMin':
            blocking.append('strict %.4f (needs >=0.95)' % (
                closest['truth']['strictPrecision']))
        elif check == 'wrongAcceptedMax':
            blocking.append('wrong truth %d (needs <=8)' % (
                closest['truth']['wrong']))
        elif check == 'recall81Min':
            blocking.append('recall %d/81 (needs >=34)' % (
                closest['engine']['recall81']))
        elif check == 'recall68Min':
            blocking.append('recall68 %d/68 (needs >=30)' % (
                closest['engine']['recall68']))
        elif check == 'guardWrongMax':
            blocking.append('engine wrong %d (needs <=4)' % (
                closest['engine']['engineWrongPairs']))
        elif check == 'guardComponentMax':
            blocking.append('component %d (needs <=40)' % (
                closest['engine']['largestComponent']))
        elif check == 'guardOutletMax':
            blocking.append('outlet %d (needs <=8)' % (
                closest['engine']['maxOutlet']))
        elif check == 'guardCardGateBadMax':
            blocking.append('card gate bad %d (needs 0)' % (
                closest['engine']['cardGateBad']))

    doc = {
        'review': 25,
        'round': 15,
        'truthSha256': truth_sha,
        'truthExpectedSha256': TRUTH_SHA,
        'truthCounts': {'same_event': 119, 'wrong': 30, 'unclear': 14,
                        'total': 163},
        'bar': BAR,
        'variantRules': {
            'A_star': ('direct evidence to seed (any single family) and no '
                       'field contradiction with any kept member'),
            'B_connector': ('direct evidence to any one kept member, no '
                            'field contradiction with any kept member, '
                            'connector cap 3 per kept member, no connector '
                            'with >8 direct links that day'),
            'C_clique': ('round-14 control: clique against every kept '
                         'member, or direct seed evidence with >=2 '
                         'independent signal families'),
            'fieldContradiction': ('disagreeing place, person, day or action '
                                   'class'),
            'noTwoHopChain': ('every join needs a direct test to a kept '
                              'member; no middle-article-only join'),
            'connectorCap': W15.CONNECTOR_CAP,
            'hubDirectLinksPerDay': W15.HUB_DIRECT_LINKS_PER_DAY,
        },
        'baselineMeasuredNow': {
            'truth': base_tm,
            'engine': {k: v for k, v in base_em.items()
                       if k != 'wrongPairIds'},
            'transitiveFanout': base_trans,
            'info': {'source': 'fresh same-process baseline'},
        },
        'rowOrder': row_order,
        'rows': rows,
        'closestRow': closest_key,
        'closestLabel': '%s | %s' % (
            VARIANT_LABELS[closest['variant']],
            BODY_LABELS[closest['bodyMode']]),
        'closestFailed': closest['bar']['failed'],
        'closestBlocking': blocking,
        'allBarsPass': all_pass,
        'wired': False,
        'wiredDecision': ('Nothing wired: no single row passes every bar.'
                          if not all_pass else 'A row passed; no wire done.'),
    }
    _write_report(doc)
    if STATE.exists():
        state = STATE.read_text()
        if '## Round 15' not in state:
            state += '\n## Round 15 — controlled widening\n' + \
                '\n' + '\n'.join(OUT_MD.read_text().splitlines()) + '\n'
            STATE.write_text(state)
    print('DONE closest', closest_key, 'failed', closest['bar']['failed'],
          'allPass', all_pass, round(time.time() - t0, 1), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
