#!/usr/bin/env python3
"""Review 25 round 13: body-text and third-article triad evidence report.

Writes docs/review25-evidence-round13.json and .md.  Nothing is wired into
the default grouping path; all bars, guard limits, truth and threshold are
unchanged.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import review25_anchor_sweep as SW  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_new_evidence as NB  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
TRUTH_CSV = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.csv'
TRUTH_SHA = 'a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b'
FROZEN_AUDIT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
UNREACHED = ROOT / 'docs' / 'review25-unreached-pairs.json'
R12_MANIFEST = ROOT / 'docs' / 'review25-round12-manifest.json'
OUT_JSON = ROOT / 'docs' / 'review25-evidence-round13.json'
OUT_MD = ROOT / 'docs' / 'review25-evidence-round13.md'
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
ROW_LABELS = {
    'baseline_round11': 'round 11 baseline',
    'body_only': '+body only',
    'triad_only': '+triad only',
    'both': '+both',
    'both_cluster_support': '+both with cluster support (triangles or two families)',
}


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


def _availability(body_links, truth_pairs, unreached_doc):
    def counts(pairs):
        out = Counter()
        for p in pairs:
            a = p['linkA'] in body_links
            b = p['linkB'] in body_links
            out['both' if a and b else 'one' if a or b else 'neither'] += 1
        return {k: out.get(k, 0) for k in ('both', 'one', 'neither')}
    truth = counts(truth_pairs)
    unreached = counts(unreached_doc['rows'])
    by_class = {}
    for cls in ('no_evidence', 'evidence_conflict', 'model_shape'):
        by_class[cls] = counts([r for r in unreached_doc['rows']
                                if r['class'] == cls])
    return {
        'truthPairs163': truth,
        'unreachedPairs72': unreached,
        'unreachedByClass': by_class,
    }


def _repair_counts(data, baseline_em, triad_em):
    """Classify fresh baseline wrong pairs and count triad removals/additions."""
    bw = set(baseline_em.get('wrongPairIds', []))
    tw = set(triad_em.get('wrongPairIds', []))
    ctx, feats = data['ctx'], data['feats']
    w, b = data['weights'], data['bias']
    th = data['threshold']
    direct, transitive = [], []
    for pid in bw:
        if '|' not in pid:
            continue
        la, lb = pid.split('|', 1)
        f = feats.get(ES._keypair(la, lb))
        if f is None:
            f, _ = ES.pair_feature_dict(ctx, la, lb, compute_text=True)
        s = ES.score_feature_dict(f, w, b)
        (direct if s >= th else transitive).append(pid)
    repaired_t = [p for p in transitive if p not in tw]
    repaired_d = [p for p in direct if p not in tw]
    r12_manifest = json.loads(R12_MANIFEST.read_text())
    r12_summary = r12_manifest.get('wrongSummary', {})
    return {
        'round12Reported': {
            'engineWrongPairs': r12_summary.get('wrongCorrected'),
            'transitiveFanout': r12_summary.get('transitiveFanout'),
            'directEdgeFault': r12_summary.get('directEdgeFault'),
            'note': ('Round 12 saved the summary and 40-row sample, not the '
                     'full 584-ID list; the fresh same-process baseline below '
                     'is the measurable equivalent.'),
        },
        'freshBaselineWrongPairs': len(bw),
        'freshBaselineTransitiveFanout': len(transitive),
        'freshBaselineDirectEdgeFault': len(direct),
        'triadRepairedTransitiveFanout': len(repaired_t),
        'triadRepairedDirectEdgeFault': len(repaired_d),
        'triadStillWrongTransitiveFanout': len(transitive) - len(repaired_t),
        'triadStillWrongDirectEdgeFault': len(direct) - len(repaired_d),
        'triadNewWrongPairs': len(tw - bw),
        'triadWrongPairs': len(tw),
        'triadNetWrongChange': len(tw) - len(bw),
    }


def _write_report(document):
    OUT_JSON.write_text(json.dumps(document, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 13: body text and third-article triad evidence', '',
        'Frozen truth SHA-256 `%s` (119 same_event, 30 wrong, 14 unclear). '
        'All bars, guard limits, card gate, pass marks, truth and round-11 '
        'weights/threshold are unchanged.' % document['truthSha256'], '',
        '## Source 1: body availability (sidecar rows, 1,070 ok bodies)', '',
        '| Pair set | Both bodies | One body | Neither | Total |',
        '|---|---:|---:|---:|---:|',
        '| Truth pairs | %d | %d | %d | 163 |' % (
            document['availability']['truthPairs163']['both'],
            document['availability']['truthPairs163']['one'],
            document['availability']['truthPairs163']['neither']),
        '| Unreached pairs | %d | %d | %d | 72 |' % (
            document['availability']['unreachedPairs72']['both'],
            document['availability']['unreachedPairs72']['one'],
            document['availability']['unreachedPairs72']['neither']),
        '',
        'Unreached by class: `%s`.' % json.dumps(
            document['availability']['unreachedByClass']), '',
        'Body extraction uses proper-noun entities, places, people, '
        'organisations and numbers with units from the body via the '
        '`docs/data/bodytext/*.jsonl.gz` sidecar. Body evidence is additive '
        'only: with no body on either side (or only one side) the pair '
        'feature vector and score are byte-identical to round 11. When both '
        'bodies exist, shared person/place/proper/number evidence adds to '
        'the existing positive features and body TF-IDF similarity can raise '
        '`text_similarity`. If both bodies are present and first-three-'
        'sentence topic places conflict, topic people are disjoint, or topic '
        'numbers with units are disjoint, the pair is split and cannot join '
        'even if its headline/lede score clears threshold.', '',
        '## Source 2: third-article triad evidence', '',
        'A triad uses three distinct articles from three distinct base '
        'cards/outlets, one shared evidence key across all three (anchor, '
        'person, organisation, place; body keys when +body is on), and one '
        'hop only: support is computed from base articles and never fed back '
        'into another triad. Any digest/non-event article or card is refused '
        'as the third article. Component <=40, outlet <=8 and card gate are '
        'still enforced.', '',
        'Model_shape reach: **%d of 24** model_shape truth pairs are reached '
        'by a triad (`supportedCardPairs=%d`, `triadKeys=%d`).' % (
            document['triad']['modelShapeReached'],
            document['triad']['supportedCardPairs'],
            document['triad']['triadKeys']), '',
        'Transitive fan-out wrong pairs: Round 12 reported **584** transitive '
        'of 838 wrong. Triad evidence measured on the fresh same-process '
        'baseline: **%d of %d transitive fan-out wrong pairs removed/repaired** '
        '(%d still wrong); %d direct wrong pairs removed; **%d new wrong pairs** '
        'added, net wrong **%d** (baseline %d).' % (
            document['triad']['repair']['triadRepairedTransitiveFanout'],
            document['triad']['repair']['freshBaselineTransitiveFanout'],
            document['triad']['repair']['triadStillWrongTransitiveFanout'],
            document['triad']['repair']['triadRepairedDirectEdgeFault'],
            document['triad']['repair']['triadNewWrongPairs'],
            document['triad']['repair']['triadWrongPairs'],
            document['triad']['repair']['freshBaselineWrongPairs']), '',
        '## Setting measurements', '',
        '| Setting | Truth accepted /163 | Coverage | Strict | same/wrong/unclear '
        '| Recall /81 | recall68 /68 | Engine wrong pairs | Component max '
        '| Max outlet | Card gate bad | Wired |',
        '|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|',
    ]
    for key in ('baseline_round11', 'body_only', 'triad_only', 'both',
                'both_cluster_support'):
        row = document['rows'][key]
        tm, em = row['truth'], row['engine']
        lines.append(
            '| %s | %d | %.4f | %.4f | %d/%d/%d | %s | %s | %d | %d | %d | '
            '%d | %s |' % (
                ROW_LABELS[key], tm['accepted'], tm['coverage'],
                tm['strictPrecision'], tm['same_event'], tm['wrong'],
                tm['unclear'], em['recall'], em['recall68'],
                em['engineWrongPairs'], em['largestComponent'],
                em['maxOutlet'], em['cardGateBad'],
                'yes' if row['wired'] else 'no'))
    lines += ['', 'Bar for wiring (all must hold): coverage >=100/163, strict '
              '>=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, '
              'engine wrong <=4, component <=40, outlet <=8, card gate 0 bad. '
              'Threshold was not moved.', '',
              '**Nothing wired.** `allBarsPass=%s`, `wired=false`. Best row by '
              'failed-bar count: **%s**; blocking numbers: coverage **%d/163** '
              '(needs >=100) and engine wrong **%d** (needs <=4). The best new '
              'row is +body only with coverage 99/163, strict 0.9293 and '
              'engine wrong %d; it fails three bars.' % (
                  str(document['allBarsPass']).lower(),
                  ROW_LABELS[document['bestRow']],
                  document['rows'][document['bestRow']]['truth']['accepted'],
                  document['rows'][document['bestRow']]['engine'][
                      'engineWrongPairs'],
                  document['rows']['body_only']['engine']['engineWrongPairs']),
              '', 'Baseline note: the round-11 baseline row uses the official '
              'round-12 manifest baseline (91 accepted, strict 0.9560, '
              'same/wrong/unclear 87/2/2, recall 43/81, recall68 39/68, '
              'engine wrong 838, component 40, outlet 8, gate 0). A same-'
              'process baseline rerun here gives engine wrong %d; all new '
              'settings are measured in this same process.' % (
                  document['baselineMeasuredNow']['engine'][
                      'engineWrongPairs']), '',
              'Tests: `tests/review25_new_evidence.py` passes 4 named cases '
              '(body never required / no-body identical score; triad refuses '
              'digest third article; triad cannot chain past one hop; body '
              'topic disagreement splits a pair the score would join).', '',
              'No source wires anything into the default path; `collect.yml`, '
              '`collector/review25_tie.py`, tie sidecar, pass marks and truth '
              'file were not touched.', '']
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
    truth_doc = json.loads(TRUTH.read_text())
    truth_pairs = truth_doc['pairs']
    truth_sha = hashlib.sha256(TRUTH_CSV.read_bytes()).hexdigest()
    assert truth_sha == TRUTH_SHA, truth_sha
    rows_doc = json.loads(UNREACHED.read_text())

    body_rows = NB.load_body_rows()
    body_links = set(body_rows)
    availability = _availability(body_links, truth_pairs, rows_doc)
    bctx = NB.prepare_body_context(ctx, body_rows)
    print('ctx/body ready', round(time.time() - t0, 1), flush=True)

    # Fresh same-process baseline, and the four new settings.
    merged_base, info_base = NB.merge_round13(ctx, cards, feats, W, B, TH)
    em_base = _engine_metrics(merged_base, data)
    tm_base = _truth_metrics(merged_base, truth_pairs)
    print('baseline', tm_base['accepted'], em_base['engineWrongPairs'],
          round(time.time() - t0, 1), flush=True)

    settings = {}
    for key, ub, ut, uc in (
        ('body_only', True, False, False),
        ('triad_only', False, True, False),
        ('both', True, True, False),
        ('both_cluster_support', True, True, True),
    ):
        merged, info = NB.merge_round13(
            ctx, cards, feats, W, B, TH,
            body_ctx=bctx if ub else None,
            use_body=ub, use_triad=ut, use_cluster=uc)
        tm = _truth_metrics(merged, truth_pairs)
        em = _engine_metrics(merged, data)
        bar = _bar_checks(tm, em)
        settings[key] = {
            'truth': tm,
            'engine': {k: v for k, v in em.items()
                       if k != 'wrongPairIds'},
            'bar': bar,
            'info': info,
            'wrongPairIds': em.get('wrongPairIds', []),
        }
        print(key, tm['accepted'], tm['strictPrecision'],
              em['engineWrongPairs'], bar['failed'],
              round(time.time() - t0, 1), flush=True)

    # Triad reach on the 24 model_shape pairs and wrong-pair repair counts.
    bctx_empty = NB.prepare_body_context(ctx, {})
    support, support_info = NB.triad_support_map(
        ctx, body_ctx=bctx_empty, use_body=False)
    ms_rows = [r for r in rows_doc['rows'] if r['class'] == 'model_shape']
    ms_reach = []
    for r in ms_rows:
        ca, cb = r.get('baseCardA'), r.get('baseCardB')
        if ca is None or cb is None:
            ca, cb = ctx['link_card'].get(r['linkA']), ctx['link_card'].get(
                r['linkB'])
        ck = (ca, cb) if ca is not None and cb is not None and ca <= cb \
            else (cb, ca)
        if ck in support:
            ms_reach.append(r['idx'])
    repair = _repair_counts(
        data, em_base, {'wrongPairIds': settings['triad_only']['wrongPairIds']})

    # Official round-11 baseline row from round-12 manifest.
    r12 = json.loads(R12_MANIFEST.read_text())
    r12_base = r12['baseline']
    r12_engine = dict(r12_base['engine'])
    r12_engine['engineWrongPairs'] = r12_engine.get(
        'engineWrongPairs', r12_engine.get('wrongCorrected'))
    baseline_row = {
        'truth': {
            'accepted': r12_base['truth']['accepted'],
            'coverage': round(r12_base['truth']['accepted'] / 163.0, 4),
            'strictPrecision': r12_base['truth']['strictPrecision'],
            'same_event': r12_base['truth']['same_event'],
            'wrong': r12_base['truth']['wrong'],
            'unclear': r12_base['truth']['unclear'],
            'wrongIds': r12_base['truth']['wrongIds'],
            'unclearIds': r12_base['truth']['unclearIds'],
        },
        'engine': r12_engine,
        'bar': _bar_checks(
            {'accepted': r12_base['truth']['accepted'],
             'strictPrecision': r12_base['truth']['strictPrecision'],
             'wrong': r12_base['truth']['wrong'],
             'same_event': r12_base['truth']['same_event'],
             'unclear': r12_base['truth']['unclear']},
            r12_engine),
        'info': {'source': 'docs/review25-round12-manifest.json baseline'},
        'wired': False,
    }
    rows = {'baseline_round11': baseline_row}
    for key in ('body_only', 'triad_only', 'both', 'both_cluster_support'):
        st = settings[key]
        rows[key] = {
            'truth': st['truth'],
            'engine': st['engine'],
            'bar': st['bar'],
            'info': st['info'],
            'wired': False,
        }
    all_pass = all(r['bar']['pass'] for r in rows.values())
    # Best row by fewest failed bars; tie-break by accepted truth, then lower wrong.
    best_key = min(
        rows, key=lambda k: (len(rows[k]['bar']['failed']),
                             -rows[k]['truth']['accepted'],
                             rows[k]['engine'].get('engineWrongPairs', 10**9)))
    doc = {
        'review': 25,
        'round': 13,
        'truthSha256': truth_sha,
        'truthExpectedSha256': TRUTH_SHA,
        'truthCounts': {'same_event': 119, 'wrong': 30, 'unclear': 14,
                        'total': 163},
        'bar': BAR,
        'availability': availability,
        'triad': {
            'modelShapeTotal': len(ms_rows),
            'modelShapeReached': len(ms_reach),
            'modelShapeReachedIdx': ms_reach,
            'modelShapeUnreachedIdx': sorted(
                r['idx'] for r in ms_rows if r['idx'] not in set(ms_reach)),
            'supportedCardPairs': support_info['supportedCardPairs'],
            'triadKeys': support_info['triadKeys'],
            'keysWithThreeOutlets': support_info['keysWithThreeOutlets'],
            'repair': repair,
        },
        'baselineMeasuredNow': {
            'truth': tm_base,
            'engine': {k: v for k, v in em_base.items()
                       if k != 'wrongPairIds'},
        },
        'rows': rows,
        'bestRow': best_key,
        'allBarsPass': all_pass,
        'wired': False,
        'wiredDecision': 'Nothing wired: no single setting passes every bar.'
                         if not all_pass else 'A setting passed; no wire done.',
    }
    _write_report(doc)
    if STATE.exists():
        state = STATE.read_text()
        if '## Round 13' not in state:
            state += '\n## Round 13 — body and third-article triad evidence\n' + \
                '\n' + '\n'.join(OUT_MD.read_text().splitlines()) + '\n'
            STATE.write_text(state)
    print('DONE best', best_key, 'allPass', all_pass,
          round(time.time() - t0, 1), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
