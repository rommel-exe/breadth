#!/usr/bin/env python3
"""Review 25 round 7: mutual-best anchor sweep and report.

Sweeps min shared anchors 1/2/3, df caps 10/20/40, and anchor weight on/off.
Writes docs/review25-anchor-mutual.md|json.  No default rule is changed here.
"""
from __future__ import annotations

import copy
import json
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import event_2b_measure as M  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402
import review25_anchor_sweep as SW  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

OUT_JSON = ROOT / 'docs' / 'review25-anchor-mutual.json'
OUT_MD = ROOT / 'docs' / 'review25-anchor-mutual.md'
CAPS = (10, 20, 40)
MIN_SHARED = (1, 2, 3)
WEIGHTS = (True, False)
LIMITS = SW.LIMITS
TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'


def _card_anchors(cards, accepted_pairs):
    """Map article link to card and card to anchor union from applied edges."""
    link_card = {}
    for ci, card in enumerate(cards):
        for r in card.get('records') or []:
            if r.get('articleLink'):
                link_card[r['articleLink']] = ci
    card_anchors = {}
    for card in cards:
        anchors = set(card.get('anchorShared') or [])
        links = {r.get('articleLink') for r in card.get('records') or []
                 if r.get('articleLink')}
        for p in accepted_pairs or []:
            if p.get('linkA') in links and p.get('linkB') in links:
                anchors.update(x['anchor'] for x in p.get('sharedAnchors') or [])
        card_anchors[card.get('id')] = sorted(anchors)
    return link_card, card_anchors


def _added_rows(variant_cards, base_pair_keys, rec_by_link, last_guard):
    variant_pairs = SW.pair_keys(M.pair_set(variant_cards))
    added_keys = sorted(variant_pairs - base_pair_keys)
    card_of_link = {}
    card_by_link = {}
    for card in variant_cards:
        for r in card.get('records') or []:
            if r.get('articleLink'):
                card_of_link[r['articleLink']] = card.get('id')
                card_by_link[r['articleLink']] = card
    link_card, card_anchors = _card_anchors(
        variant_cards, last_guard.get('acceptedPairs') or [])
    rows = []
    for la, lb in added_keys:
        ra, rb = rec_by_link.get(la) or {}, rec_by_link.get(lb) or {}
        cid = card_of_link.get(la)
        rows.append({
            'pairId': str((la, lb)),
            'linkA': la, 'linkB': lb,
            'titleA': ra.get('title') or '', 'titleB': rb.get('title') or '',
            'outletA': ra.get('outlet') or '', 'outletB': rb.get('outlet') or '',
            'cardId': cid,
            'anchors': card_anchors.get(cid, []),
        })
    return rows


def main():
    idx, stories, articles = load_fixture()
    body_rows = A.read_bodytexts()
    cache = Path('/tmp/anchor_sweep_base.pkl')
    if not cache.exists():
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
            "pickle.dumps({'records': records, 'base_cards': base}))"
        )
        subprocess.run([sys.executable, '-c', code], check=True)
    data = pickle.loads(cache.read_bytes())
    records = data['records']
    base_cards = data['base_cards']
    documents = AM.build_documents(base_cards, body_rows)
    docs_by_id = {d['id']: d for d in documents}
    rec_by_link = {r.get('articleLink'): r for r in records}
    for card in base_cards:
        for r in card.get('records') or []:
            if r.get('articleLink'):
                rec_by_link[r['articleLink']] = r

    base_metrics = SW.fast_score(articles, records, base_cards, stories, TRUTH)
    base_pair_keys = SW.pair_keys(M.pair_set(base_cards))
    anchor_index = {cap: A.build_anchor_index(documents, df_cap=cap)
                    for cap in CAPS}

    rows = []
    results = {}
    for cap in CAPS:
        for weight_anchors in WEIGHTS:
            for min_shared in MIN_SHARED:
                variant_cards = AM.merge_cards_anchors(
                    copy.deepcopy(base_cards),
                    min_shared=min_shared, df_cap=cap,
                    enforce_guard=False, anchor_index=anchor_index[cap],
                    docs_by_id=docs_by_id, weight_anchors=weight_anchors)
                last_guard = json.loads(json.dumps(AM.LAST_GUARD, default=str))
                metrics = SW.fast_score(articles, records, variant_cards,
                                        stories, TRUTH)
                failed = []
                if (metrics.get('wrongCorrected') or 0) > LIMITS['wrongCorrected']:
                    failed.append('wrong corrected > 4')
                if (metrics.get('largestComponent') or 0) > LIMITS['largestComponent']:
                    failed.append('largest component > 40')
                if (metrics.get('maxOutlet') or 0) > LIMITS['maxOutlet']:
                    failed.append('max outlet > 8')
                if metrics.get('cardGateBad') != LIMITS['cardGateBad']:
                    failed.append('card gate bad > 0')
                if (last_guard.get('largestComponent') or 0) > LIMITS['largestComponent']:
                    if 'largest component > 40' not in failed:
                        failed.append('largest component > 40')
                if (last_guard.get('maxOutletRecords') or 0) > LIMITS['maxOutlet']:
                    if 'max outlet > 8' not in failed:
                        failed.append('max outlet > 8')
                if (last_guard.get('wrongAfter') or 0) > LIMITS['wrongCorrected']:
                    failed.append('wrong pair guard > 4')
                if last_guard.get('newWrongPairs'):
                    failed.append('new wrong pairs > 0')
                if not last_guard.get('ok'):
                    failed.append('last guard not ok')
                row = {
                    'minSharedAnchors': min_shared,
                    'dfCap': cap,
                    'weightAnchors': bool(weight_anchors),
                    'candidatePairs': last_guard.get('candidatePairs', 0),
                    'mutualEdges': last_guard.get('mutualEdges', 0),
                    'acceptedEdges': last_guard.get('acceptedEdges', 0),
                    'refusedByMergeGuard': last_guard.get(
                        'refusedByMergeGuard', 0),
                    'titleNoContentPairs': last_guard.get(
                        'titleNoContentPairs', 0),
                    'mergedComponents': last_guard.get('mergedComponents', 0),
                    'recall': metrics.get('recall'),
                    'recall81': metrics.get('recall81'),
                    'recall68': metrics.get('recall68'),
                    'groups68': metrics.get('groups68'),
                    'wrongCorrected': metrics.get('wrongCorrected'),
                    'wrongRaw': metrics.get('wrongRaw'),
                    'cards': metrics.get('cards'),
                    'mergedPairs': metrics.get('mergedPairs'),
                    'largestComponent': metrics.get('largestComponent'),
                    'maxOutlet': metrics.get('maxOutlet'),
                    'cardGateBad': metrics.get('cardGateBad'),
                    'guardPass': not failed,
                    'failedLimits': failed,
                }
                rows.append(row)
                results[(min_shared, cap, weight_anchors)] = {
                    'row': row, 'variant_cards': variant_cards,
                    'lastGuard': last_guard,
                }
                print('setting', min_shared, cap, weight_anchors, row,
                      flush=True)

    passing = [r for r in rows if r['guardPass']]

    def rank(r):
        return (r['recall81'] or 0, r['recall68'] or 0,
                -(r['wrongCorrected'] or 0), -(r['largestComponent'] or 0),
                -(r['maxOutlet'] or 0), -(r['cardGateBad'] or 0),
                -r['acceptedEdges'])

    selected = max(passing, key=rank) if passing else None
    selected_key = (selected['minSharedAnchors'], selected['dfCap'],
                    selected['weightAnchors']) if selected else None
    selected_result = results.get(selected_key) if selected_key else None

    added_detail = []
    wrong_appeared = []
    if selected_result:
        added_detail = _added_rows(
            selected_result['variant_cards'], base_pair_keys, rec_by_link,
            selected_result['lastGuard'])
        for key in selected_result['lastGuard'].get('newWrongPairs') or []:
            if isinstance(key, (list, tuple)) and len(key) == 2:
                la, lb = sorted(key)
                added_detail_key = tuple(sorted((la, lb)))
                for p in added_detail:
                    if tuple(sorted((p['linkA'], p['linkB']))) == added_detail_key:
                        p['verdict'] = 'wrong'
                wrong_appeared.append({
                    'pairId': str(added_detail_key),
                    'linkA': la, 'linkB': lb,
                    'titleA': (rec_by_link.get(la) or {}).get('title') or '',
                    'titleB': (rec_by_link.get(lb) or {}).get('title') or '',
                })

    doc = {
        'review': 25, 'round': 7, 'branch': 'review25/best-combo',
        'sweep': rows,
        'baseMetrics': base_metrics,
        'limits': LIMITS,
        'selectedSetting': selected,
        'selectedAddedPairs': added_detail,
        'selectedWrongPairsAppeared': wrong_appeared,
        'selectedLastGuard': (selected_result or {}).get('lastGuard'),
        'anchorSettingConstant': getattr(A, 'ANCHOR_SETTING', None),
        'anchorWired': bool(getattr(A, 'ANCHOR_WIRED', False)),
        'frozenTruthSha256Expected':
            '05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264',
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n')
    lines = ['# Review 25 round 7: mutual-best anchor sweep', '',
             'Base metrics (default path, anchors not wired): '
             + json.dumps(base_metrics), '',
             '| minSh | dfCap | Weight | Accepted edges | Refused by merge guard | Title no-content pairs | Recall /81 | Recall /68 | Wrong corrected | Wrong raw | Cards | mergedPairs | Largest | Max outlet | Card gate bad | Guard | Failed limits |',
             '|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|']
    for r in rows:
        lines.append(
            f"| {r['minSharedAnchors']} | {r['dfCap']} | "
            f"{'on' if r['weightAnchors'] else 'off'} | {r['acceptedEdges']} | "
            f"{r['refusedByMergeGuard']} | {r['titleNoContentPairs']} | "
            f"{r['recall']} | {r['recall68']}/{r['groups68']} | "
            f"{r['wrongCorrected']} | {r['wrongRaw']} | {r['cards']} | "
            f"{r['mergedPairs']} | {r['largestComponent']} | {r['maxOutlet']} | "
            f"{r['cardGateBad']} | {'PASS' if r['guardPass'] else 'FAIL'} | "
            f"{', '.join(r['failedLimits']) or 'none'} |")
    lines += ['', 'Selected setting: '
              + (json.dumps(selected) if selected else 'none'), '',
              'Added pairs under selected setting:', '']
    for r in added_detail:
        lines.append(
            f"- {r['linkA']} ({r['outletA']}) <-> {r['linkB']} "
            f"({r['outletB']}) | anchors: {', '.join(r['anchors'])}")
    if not added_detail:
        lines.append('- none')
    lines += ['', 'Wrong pairs that appeared under selected setting:', '']
    for r in wrong_appeared:
        lines.append(f"- {r['linkA']} <-> {r['linkB']}")
    if not wrong_appeared:
        lines.append('- none')
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print('SELECTED', json.dumps(selected) if selected else 'NONE', flush=True)
    print('added', len(added_detail), 'wrong_appeared', len(wrong_appeared),
          flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
