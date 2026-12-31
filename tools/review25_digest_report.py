#!/usr/bin/env python3
"""Review 25 round 8: digest detector report and baseline audit impact."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import digest as D  # noqa: E402
import event2b_review10_verify as V  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

OUT_JSON = ROOT / 'docs' / 'review25-digests.json'
OUT_MD = ROOT / 'docs' / 'review25-digests.md'


def audit_impact(digest_links, stories):
    pairs = json.loads(
        (ROOT / 'docs' / 'event-2b-audit-411-scored.json').read_text())['rowsDetail']
    hit_pairs = [p for p in pairs
                 if p.get('linkA') in digest_links or p.get('linkB') in digest_links]
    audit_rows = V.SCORE.parse_audit(
        (ROOT / 'docs' / 'event-2a-audit.md').read_text())
    for row in audit_rows:
        st = next((x for x in stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if st:
            for o in st.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    _truth, eg = V.SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads(
        (ROOT / 'docs' / 'event-2b-group-labels.json').read_text())['groups']}
    groups = [g for g in eg.values() if len(g['links']) >= 2]
    grows = [(n, g) for n, g in enumerate(groups, 1)
             if labels.get(n, {}).get('label') == 'news'
             and n not in (11, 14, 24)]
    hit_groups = [(n, g) for n, g in grows
                  if any(link in digest_links for link in g['links'])]
    total_link_slots = sum(len(g['links']) for _n, g in grows)
    digest_link_slots = sum(1 for _n, g in grows for link in g['links']
                            if link in digest_links)
    return {
        'auditPairs411Total': len(pairs),
        'auditPairs411WithDigest': len(hit_pairs),
        'auditPairs411WithDigestWrong': sum(
            1 for p in hit_pairs if p.get('verdict') == 'wrong'),
        'auditGroups81Total': len(grows),
        'auditGroups81WithDigest': len(hit_groups),
        'auditGroupLinkSlotsTotal': total_link_slots,
        'auditGroupLinkSlotsDigest': digest_link_slots,
        'auditPairRowsWithDigest': [
            {'linkA': p.get('linkA'), 'linkB': p.get('linkB'),
             'titleA': p.get('titleA'), 'titleB': p.get('titleB'),
             'verdict': p.get('verdict')}
            for p in hit_pairs],
        'auditGroupNumbersWithDigest': [n for n, _g in hit_groups],
    }


def main():
    _idx, stories, articles = load_fixture()
    bodies = A.read_bodytexts()
    documents = A.documents_from_articles(articles, bodies)
    scored, meta = D.score_documents(documents)
    counts = D.counts_by_outlet(scored, documents)
    digest_links = {k for k, v in scored.items() if v.get('isDigest')}
    impact = audit_impact(digest_links, stories)
    digests = sorted(
        (v for v in scored.values() if v.get('isDigest')),
        key=lambda v: (v['outlet'], v['title'], v['id']))
    doc = {
        'review': 25, 'round': 8,
        'title': 'Review 25 round 8 digest detector',
        'scoring': {
            'title_marker': 4,
            'many_anchors': 2,
            'many_actions_places': 2,
            'body_list': 2,
            'threshold': 6,
            'rule': 'title marker required and score >= 6',
        },
        'meta': meta,
        'countsByOutlet': counts,
        'auditImpactBaseline': impact,
        'digests': digests,
        'allArticles': list(scored.values()),
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 8: digest articles', '',
        'Detector: `collector/digest.py` (standard library only).', '',
        'Score: title marker 4; many proper-noun anchors vs outlet median 2; '
        'many action classes and >1 place key 2; body list (>=3 named starts, '
        '>=4 paragraphs) 2. A digest needs a title marker and score >= 6, so a '
        'title word alone is not enough.', '',
        f"Total articles: {meta['totalArticles']}; detected digests: "
        f"**{meta['digestCount']}**.", '',
        '## Baseline audit impact before any anchor change', '',
        f"- 411 audit pairs involving a digest article: "
        f"**{impact['auditPairs411WithDigest']}** "
        f"({impact['auditPairs411WithDigestWrong']} with verdict wrong).",
        f"- 81 audit groups involving a digest article: "
        f"**{impact['auditGroups81WithDigest']}** "
        f"(group numbers: {impact['auditGroupNumbersWithDigest']}).",
        f"- Digest links in 81-group link slots: "
        f"**{impact['auditGroupLinkSlotsDigest']} / "
        f"{impact['auditGroupLinkSlotsTotal']}**.", '',
        '## Digest counts by outlet', '',
        '| Outlet | Digests | Articles | Share |',
        '|---|---:|---:|---:|',
    ]
    for outlet, row in counts.items():
        lines.append(f"| {outlet} | {row['digests']} | {row['articles']} | "
                     f"{row['share']} |")
    lines += ['', '## Digest list', '',
              '| Outlet | Score | Reasons | URL / title |',
              '|---|---:|---|---|']
    for v in digests:
        lines.append(
            f"| {v['outlet']} | {v['score']} | {'; '.join(v['reasons'])} | "
            f"{v['id']} — {v['title']} |")
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print('DIGESTS', meta['digestCount'], 'pairs', impact['auditPairs411WithDigest'],
          'groups', impact['auditGroups81WithDigest'],
          'linkSlots', impact['auditGroupLinkSlotsDigest'],
          '/', impact['auditGroupLinkSlotsTotal'])
    for outlet, row in counts.items():
        print(' ', outlet, row['digests'], '/', row['articles'])


if __name__ == '__main__':
    raise SystemExit(main())
