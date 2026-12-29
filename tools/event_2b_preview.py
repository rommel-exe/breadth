#!/usr/bin/env python3
"""Build site/event-preview.html from the Stage 2B event engine on newest live data.

This preview does not touch docs/ or the live site. Every card shows its chip, each
outlet's own verbatim proof line, agreed facts and a reason code.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
import event as E
from event_2b_measure import load_live


def esc(x):
    return html.escape(str(x if x is not None else ''))


def render(articles, idx, out_path):
    records, cards = E.build_cards(articles)
    summary = E.summarise(records, cards)
    cards_sorted = sorted(cards, key=lambda c: (c.get('day') or '', c['action'], c['subjectKey'], c['id']))
    parts = []
    parts.append('''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Stage 2B event preview</title>
<style>
:root{color-scheme:light dark;--bg:#f6f7f9;--card:#fff;--ink:#17202a;--muted:#5b6672;--line:#d9dee5;--accent:#0b5fff;--ok:#0a7a3d;--warn:#9a5b00}
@media(prefers-color-scheme:dark){:root{--bg:#11151b;--card:#1a2029;--ink:#e9eef5;--muted:#9aa7b5;--line:#2c3542;--accent:#7fa8ff;--ok:#6dd58f;--warn:#f0b45a}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{max-width:1180px;margin:0 auto;padding:22px 16px 8px}h1{font-size:1.45rem;margin:0 0 6px}p.lead{margin:0 0 10px;color:var(--muted)}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.stat{border:1px solid var(--line);background:var(--card);padding:6px 10px;border-radius:999px;font-size:12.5px}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 4px}input,select{padding:8px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);font:inherit}input{min-width:240px}
main{max-width:1180px;margin:0 auto;padding:8px 16px 40px;display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:14px}
article.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:8px;min-width:0}
.card h2{font-size:1rem;line-height:1.3;margin:0}.meta{font-size:12px;color:var(--muted);word-break:break-word}.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.chip{display:inline-block;font-size:12.5px;font-weight:650;padding:3px 9px;border-radius:999px;background:color-mix(in srgb,var(--accent) 16%,transparent);border:1px solid color-mix(in srgb,var(--accent) 45%,transparent);color:var(--ink)}
.reason{display:inline-block;font:12px ui-monospace,SFMono-Regular,Menlo,monospace;padding:3px 7px;border-radius:6px;border:1px solid var(--line);color:var(--muted)}
.reason.ok{color:var(--ok);border-color:color-mix(in srgb,var(--ok) 45%,transparent)}
.action{font:12px ui-monospace,monospace;padding:3px 7px;border-radius:6px;background:var(--bg);border:1px solid var(--line)}
.facts{margin:0;padding-left:18px}.facts li{margin:2px 0}.label{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:4px 0 2px}
.proof{border-left:3px solid var(--line);padding:2px 0 2px 9px;margin:4px 0;font-size:13.5px}.proof .outlet{font-size:11.5px;color:var(--muted);display:block}
.missing{font-size:12.5px;color:var(--warn)}
details{margin-top:auto;font-size:12.5px;color:var(--muted)}summary{cursor:pointer}.records{margin:6px 0 0;padding-left:18px}.records li{margin:3px 0;word-break:break-word}
.hidden{display:none!important}
</style></head><body>''')
    parts.append('<header><h1>Stage 2B event preview</h1>')
    parts.append(f'<p class="lead">New engine beside the old one. Snapshot <code>{esc(idx.get("updated"))}</code>. The live site still uses the old engine; this page is read-only.</p>')
    parts.append('<div class="stats">')
    for label, value in [
        ('articles', len(records)), ('full records', f"{summary['fullRecords']} ({summary['fullRecordRate']*100:.1f}%)"),
        ('cards', len(cards)), ('multi-outlet cards', summary['cardsWithTwoOutlets']),
        ('with chip', summary['cardsWithChip']), ('one agreed fact', summary['cardsWithOneFact']),
        ('two agreed facts', summary['cardsWithTwoFacts']),
    ]:
        parts.append(f'<span class="stat">{esc(label)}: <strong>{esc(value)}</strong></span>')
    parts.append('</div>')
    action_options = ''.join(f'<option value="{esc(a)}">{esc(a)}</option>' for a in sorted({c['action'] for c in cards}))
    parts.append('<div class="controls"><input id="q" type="search" placeholder="Filter cards by chip, headline, outlet, proof, fact or reason..." aria-label="Filter cards">'
                 f'<select id="act" aria-label="Filter by action"><option value="">All actions</option>{action_options}</select>'
                 '<select id="kind" aria-label="Filter by outlets"><option value="">All cards</option><option value="multi">Multi-outlet</option><option value="single">Single-outlet</option></select>'
                 '<span id="count" class="meta"></span></div></header><main id="cards">')
    for c in cards_sorted:
        chip = c.get('chip')
        chip_html = f'<span class="chip">chip: {esc(chip["text"])}</span> <span class="meta">({esc(chip["type"])} · key {esc(chip["canonical"])})</span>' if chip else '<span class="missing">no chip</span>'
        reason = c.get('reasonCode') or 'no_reason'
        reason_cls = 'reason ok' if reason == 'ok' else 'reason'
        facts = c.get('agreedFacts') or []
        facts_html = '<ul class="facts">' + ''.join(
            f'<li>{esc(f["rendered"])} <span class="meta">[{esc(f["slot"])}; owner groups: {esc(", ".join(f["ownerGroups"]))}]</span></li>' for f in facts
        ) + '</ul>' if facts else f'<div class="missing">No agreed fact. Reason code: {esc(reason)}</div>'
        # One proof line per outlet in the card, verbatim from that outlet's own article.
        by_outlet = {}
        for r in c.get('records') or []:
            out = r.get('outlet') or 'unknown'
            proof = r.get('proof') or {}
            if out not in by_outlet or (not by_outlet[out].get('sentence') and proof.get('sentence')):
                by_outlet[out] = {
                    'sentence': proof.get('sentence'),
                    'proofMissing': bool(r.get('proofMissing') or proof.get('proofMissing')),
                    'headline': r.get('title'),
                    'ownerGroup': r.get('ownerGroup'),
                    'articleLink': r.get('articleLink'),
                    'reasonCode': r.get('reasonCode'),
                }
        proof_html = []
        for out in sorted(by_outlet):
            info = by_outlet[out]
            if info.get('sentence'):
                proof_html.append(f'<div class="proof"><span class="outlet">proof line — {esc(out)} ({esc(info.get("ownerGroup"))})</span>{esc(info["sentence"])}</div>')
            else:
                proof_html.append(f'<div class="proof"><span class="outlet">proof_missing — {esc(out)} ({esc(info.get("ownerGroup"))})</span><span class="missing">No verbatim proof sentence; outlet kept in merge with headline: {esc(info.get("headline") or "(no headline)")}</span></div>')
        records_html = ''.join(
            f'<li>{esc(r.get("outlet"))} · {esc(r.get("title"))} — <a href="{esc(r.get("articleLink"))}">{esc(r.get("articleLink"))}</a> [record reason: {esc(r.get("reasonCode") or "ok")}]</li>'
            for r in sorted(c.get('records') or [], key=lambda x: (x.get('outlet') or '', x.get('articleLink') or ''))
        )
        search_blob = ' '.join([
            c['action'], c.get('subjectKey') or '', chip['text'] if chip else '', reason, c.get('headline') or '',
            ' '.join(f['rendered'] for f in facts), ' '.join(v.get('sentence') or '' for v in by_outlet.values()),
            ' '.join(sorted(c.get('outlets') or [])),
        ]).lower()
        kind = 'multi' if len(c.get('outlets') or []) >= 2 else 'single'
        parts.append(
            f'<article class="card" data-action="{esc(c["action"])}" data-kind="{kind}" data-search="{esc(search_blob)}">'
            f'<div class="row"><span class="action">{esc(c["action"])}</span><span class="{reason_cls}">reason: {esc(reason)}</span></div>'
            f'<h2>{esc(c.get("headline") or "(no headline)")}</h2>'
            f'<div class="row">{chip_html}</div>'
            f'<div class="meta">subject type: {esc(c.get("subjectType"))} · subject key: {esc(c.get("subjectKey"))} · outlets: {esc(", ".join(c.get("outlets") or []))} · owner groups: {esc(", ".join(c.get("ownerGroups") or []))} · day: {esc(c.get("day") or "—")}</div>'
            f'<div><div class="label">Agreed fact{"s" if len(facts) != 1 else ""}</div>{facts_html}</div>'
            f'<div><div class="label">Each outlet\'s own proof line</div>{"".join(proof_html) or "<span class=missing>No member proof line.</span>"}</div>'
            f'<details><summary>Records and links ({len(c.get("records") or [])})</summary><ul class="records">{records_html}</ul></details>'
            '</article>'
        )
    parts.append('</main><script>')
    parts.append('''
const q=document.getElementById('q'),act=document.getElementById('act'),kind=document.getElementById('kind'),count=document.getElementById('count');
const cards=[...document.querySelectorAll('article.card')];
function apply(){const term=(q.value||'').toLowerCase().trim(),a=act.value,k=kind.value;let n=0;
 for(const c of cards){const ok=(!term||c.dataset.search.includes(term))&&(!a||c.dataset.action===a)&&(!k||c.dataset.kind===k);c.classList.toggle('hidden',!ok);if(ok)n++;}
 count.textContent=n+' of '+cards.length+' cards shown';}
q.addEventListener('input',apply);act.addEventListener('change',apply);kind.addEventListener('change',apply);apply();
''')
    parts.append('</script></body></html>')
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text('\n'.join(parts) + '\n', encoding='utf-8')
    print(f'wrote {out_path} with {len(cards)} cards from live {idx.get("updated")}')
    return len(cards)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default='')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--out', default=str(ROOT / 'site' / 'event-preview.html'))
    args = ap.parse_args()
    if args.data_dir:
        cache_dir = args.data_dir
    else:
        cache_dir = '/tmp/live2' if Path('/tmp/live2/index.json').exists() else '/tmp/live_2b'
    idx, _stories, articles = load_live(cache_dir, args.fetch)
    render(articles, idx, Path(args.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
