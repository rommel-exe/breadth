#!/usr/bin/env python3
"""Backfill per-day body-text sidecar files for an audit date window.

Reads a date range and a link list (JSON list, {'articles': [...]}, or a
date -> list map), skips links already in any sidecar file, and fetches the
rest with collector/bodytext.py.  One docs/data/bodytext/<date>.jsonl.gz file
is written per publication date with the live sidecar schema:
link, outlet, status, httpStatus, title, text, textChars, textKind, reason.

The run is resumable: links already present in any sidecar file are skipped
without a fetch.  Each fetch is written atomically to its day file before the
next link starts.  A total fetch cap and a wall-clock cap stop the run cleanly
and leave the remaining links for the next run.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402

DEFAULT_OUT_DIR = B.DEFAULT_OUT_DIR
DEFAULT_MAX_FETCHES = 300
DEFAULT_MAX_SECONDS = 210.0
DEFAULT_TIME_MARGIN = 15.0
NEWS_CORP = ('advertiser', 'courier-mail', 'daily-telegraph', 'herald-sun',
             'mercury', 'the-australian')
DEFAULT_SKIP_OUTLETS = {
    **{o: 'permanently_unknown_news_corp_403' for o in NEWS_CORP},
    'afr': 'permanently_unknown_afr_paywall',
}
TEXT_KINDS = ('full', 'standfirst', 'none')


def read_json(path: str | Path):
    path = Path(path)
    if path.suffix == '.gz':
        with gzip.open(path, 'rt', encoding='utf-8') as handle:
            return json.load(handle)
    return json.loads(path.read_text(encoding='utf-8'))


def load_links(path: str | Path, start: str, end: str) -> list[dict]:
    """Load articles from a link-list file and filter to [start, end]."""
    doc = read_json(path)
    items = []
    if isinstance(doc, dict) and 'articles' in doc:
        items = doc.get('articles') or []
    elif isinstance(doc, list):
        items = doc
    elif isinstance(doc, dict):
        for date_key, value in doc.items():
            if isinstance(value, dict):
                value = value.get('articles') or []
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        item = dict(item)
                        item.setdefault('date', date_key)
                        items.append(item)
                    else:
                        items.append({'link': str(item), 'date': date_key})
    out = []
    for item in items:
        if isinstance(item, str):
            item = {'link': item}
        if not isinstance(item, dict):
            continue
        link = str(item.get('link') or item.get('url') or '').strip()
        if not link:
            continue
        date = str(item.get('published') or item.get('date') or '')[:10]
        if not date or date < start or date > end:
            continue
        out.append({
            'link': link,
            'outlet': item.get('outlet'),
            'title': item.get('title') or '',
            'date': date,
        })
    return out


def load_sidecar_rows(directory: str | Path) -> dict[str, dict]:
    """Merge every sidecar file in the directory keyed by link or url."""
    rows: dict[str, dict] = {}
    folder = Path(directory)
    if not folder.exists():
        return rows
    for path in sorted(folder.glob('*.jsonl.gz')):
        with gzip.open(path, 'rt', encoding='utf-8') as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                link = row.get('link') or row.get('url')
                if not link:
                    continue
                if not row.get('link'):
                    row = dict(row, link=link)
                rows[str(link)] = row
    return rows


def write_day_rows(out_dir: str | Path, day: str, new_rows: list[dict],
                   existing_rows: dict[str, dict] | None = None) -> int:
    """Merge rows into docs/data/bodytext/<day>.jsonl.gz atomically."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f'{day}.jsonl.gz'
    rows = dict(existing_rows) if existing_rows is not None else load_sidecar_rows(out_dir)
    for row in new_rows:
        rows[str(row['link'])] = row
    ordered = [rows[key] for key in sorted(rows)]
    fd, tmp_name = tempfile.mkstemp(dir=str(out_dir), prefix='.bodytext-', suffix='.gz')
    os.close(fd)
    try:
        with gzip.open(tmp_name, 'wt', encoding='utf-8') as handle:
            for row in ordered:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    return len(ordered)


def to_sidecar_row(record: dict, article: dict) -> dict:
    """Convert a BodyTextFetcher record to the live sidecar schema."""
    status = str(record.get('status') or 'error')
    text = str(record.get('text') or '') if status == 'ok' else ''
    chars = len(text) if status == 'ok' else 0
    if status == 'ok':
        kind = 'full' if chars >= 250 else ('standfirst' if chars > 0 else 'none')
        reason = 'ok'
    else:
        kind = 'none'
        reason = str(record.get('error') or status)
    return {
        'link': str(record.get('url') or article.get('link') or ''),
        'outlet': article.get('outlet') or record.get('outlet'),
        'status': status,
        'httpStatus': record.get('http_status'),
        'title': article.get('title') or '',
        'text': text,
        'textChars': chars,
        'textKind': kind,
        'reason': reason,
    }


def _summarize_rows(rows: list[dict] | dict[str, dict], links_by_link: dict[str, dict],
                    start: str, end: str, attempted_links: set[str]) -> dict:
    if not isinstance(rows, dict):
        rows = {row.get('link') or row.get('url'): row for row in rows}
    dates = sorted({a['date'] for a in links_by_link.values() if start <= a['date'] <= end})
    blank_day = lambda d: {
        'date': d, 'links': 0, 'sidecarRows': 0, 'full': 0, 'standfirst': 0, 'none': 0,
        'ok': 0, 'blocked_bot': 0, 'paywall': 0, 'empty': 0, 'error': 0,
        'not_attempted': 0, 'attemptedThisRun': 0, 'reasons': {},
    }
    per_day = {d: blank_day(d) for d in dates}
    by_outlet = collections.defaultdict(lambda: {
        'total': 0, 'full': 0, 'standfirst': 0, 'none': 0, 'reasons': collections.Counter(),
    })
    by_reason = collections.Counter()
    for article in links_by_link.values():
        d = article['date']
        if d in per_day:
            per_day[d]['links'] += 1
    for link, row in rows.items():
        article = links_by_link.get(link)
        if not article or not (start <= article['date'] <= end):
            continue
        d = article['date']
        day = per_day.setdefault(d, blank_day(d))
        status = str(row.get('status') or 'error')
        kind = str(row.get('textKind') or '').lower()
        if not kind:
            text = str(row.get('text') or '').strip()
            kind = ('full' if len(text) >= 250 else 'standfirst' if text else 'none') if status == 'ok' else 'none'
        if kind not in TEXT_KINDS:
            kind = 'full' if status == 'ok' and str(row.get('text') or '') else ('standfirst' if status == 'ok' else 'none')
        reason = str(row.get('reason') or status)
        day['sidecarRows'] += 1
        day[kind] += 1
        if status in day:
            day[status] += 1
        day['reasons'][reason] = day['reasons'].get(reason, 0) + 1
        if link in attempted_links:
            day['attemptedThisRun'] += 1
        outlet = str(row.get('outlet') or article.get('outlet') or 'unknown')
        by_outlet[outlet]['total'] += 1
        by_outlet[outlet][kind] += 1
        by_outlet[outlet]['reasons'][reason] += 1
        by_reason[reason] += 1
    return {
        'perDay': [per_day[d] for d in sorted(per_day)],
        'byOutlet': {o: {**v, 'reasons': dict(sorted(v['reasons'].items()))}
                     for o, v in sorted(by_outlet.items())},
        'byReason': dict(sorted(by_reason.items())),
    }


def _read_day_file(path: Path) -> dict[str, dict]:
    rows = {}
    if not path.exists():
        return rows
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            link = row.get('link') or row.get('url')
            if link:
                row = dict(row, link=link)
                rows[str(link)] = row
    return rows


def run_backfill(links: list[dict], start: str, end: str, out_dir: str | Path, fetcher,
                 max_fetches: int = DEFAULT_MAX_FETCHES,
                 max_seconds: float = DEFAULT_MAX_SECONDS,
                 skip_outlets: dict[str, str] | None = None,
                 clock=time.monotonic,
                 time_margin: float = DEFAULT_TIME_MARGIN,
                 report_prefix: str | None = None) -> dict:
    """Run one resumable backfill pass and return/write the report."""
    if skip_outlets is None:
        skip_outlets = DEFAULT_SKIP_OUTLETS
    out_dir = Path(out_dir)
    started = clock()
    existing = load_sidecar_rows(out_dir)
    existing_links = set(existing)

    in_range = [a for a in links if start <= a['date'] <= end and a.get('link')]
    unique_links: list[dict] = []
    seen = set()
    duplicate_links = 0
    for article in in_range:
        link = article['link']
        if link in seen:
            duplicate_links += 1
            continue
        seen.add(link)
        unique_links.append(article)

    by_link = {a['link']: a for a in unique_links}
    already_existing = [a for a in unique_links if a['link'] in existing_links]
    known_skipped = []
    eligible = []
    for article in unique_links:
        if article['link'] in existing_links:
            continue
        outlet = str(article.get('outlet') or '')
        if outlet in (skip_outlets or {}):
            known_skipped.append(article)
            continue
        eligible.append(article)

    known_counts = collections.Counter()
    for article in known_skipped:
        outlet = str(article.get('outlet') or 'unknown')
        known_counts[f'{outlet}:{skip_outlets[outlet]}'] += 1

    attempted_links: set[str] = set()
    attempted_rows: list[dict] = []
    day_cache: dict[str, dict[str, dict]] = {}
    stopped_reason = 'completed'
    fetches_done = 0
    deadline = started + max(0.0, float(max_seconds) - float(time_margin))
    cap = max(0, int(max_fetches))

    for article in eligible:
        if fetches_done >= cap:
            stopped_reason = 'max_fetches'
            break
        if clock() >= deadline:
            stopped_reason = 'max_seconds'
            break
        day = article['date']
        if day not in day_cache:
            day_cache[day] = _read_day_file(out_dir / f'{day}.jsonl.gz')
        try:
            record = fetcher.fetch(article['link'], outlet=article.get('outlet'))
        except Exception as exc:  # never die with nothing written
            record = B.make_record(article['link'], 'error', error=str(exc),
                                   outlet=article.get('outlet'))
        row = to_sidecar_row(record, article)
        if row['status'] == 'not_attempted' and row['reason'] == 'run_time_budget':
            stopped_reason = 'max_seconds'
            break
        attempted_links.add(article['link'])
        attempted_rows.append(row)
        fetches_done += 1
        day_cache[day][row['link']] = row
        write_day_rows(out_dir, day, [row], day_cache[day])

    elapsed = round(clock() - started, 3)
    if stopped_reason == 'completed' and fetches_done >= cap and len(eligible) > fetches_done:
        stopped_reason = 'max_fetches'
    if stopped_reason == 'completed' and clock() >= deadline and len(eligible) > fetches_done:
        stopped_reason = 'max_seconds'
    unattempted = max(0, len(eligible) - fetches_done)

    rows_after = load_sidecar_rows(out_dir)
    summary = _summarize_rows(rows_after, by_link, start, end, attempted_links)
    attempted_summary = _summarize_rows(
        {r['link']: r for r in attempted_rows}, by_link, start, end, attempted_links)
    reported_known = collections.defaultdict(dict)
    for key, count in known_counts.items():
        outlet, reason = key.split(':', 1)
        reported_known[outlet][reason] = count
    report = {
        'tool': 'tools/bodytext_backfill.py',
        'sidecarFiles': [p.name for p in sorted(out_dir.glob('*.jsonl.gz'))],
        'start': start,
        'end': end,
        'auditDates': sorted({a['date'] for a in unique_links}),
        'inputLinks': len(in_range),
        'uniqueLinks': len(unique_links),
        'duplicateInputLinks': duplicate_links,
        'cap': {
            'maxFetchesPerRun': cap,
            'maxSecondsPerRun': float(max_seconds),
            'timeMarginSeconds': float(time_margin),
            'fetchesAttempted': fetches_done,
            'elapsedSeconds': elapsed,
            'stoppedReason': stopped_reason,
            'remainingEligible': unattempted,
        },
        'skipped': {
            'alreadyInSidecar': len(already_existing),
            'knownPermanentlyBlocked': len(known_skipped),
            'knownPermanentlyBlockedByOutletReason':
                {o: dict(sorted(v.items())) for o, v in sorted(reported_known.items())},
        },
        'thisRun': {
            'fetchesAttempted': fetches_done,
            'rowsWritten': len(attempted_rows),
            'byStatus': dict(collections.Counter(r['status'] for r in attempted_rows)),
            'byTextKind': dict(collections.Counter(r['textKind'] for r in attempted_rows)),
            'byReason': dict(collections.Counter(r['reason'] for r in attempted_rows)),
            'perDay': attempted_summary['perDay'],
            'byOutlet': attempted_summary['byOutlet'],
        },
        'coverageAfterRun': {
            'sidecarRowsInAuditWindow': len(by_link) - sum(
                1 for a in unique_links if a['link'] not in rows_after),
            'perDay': summary['perDay'],
            'byOutlet': summary['byOutlet'],
            'byReason': summary['byReason'],
            'full': sum(d['full'] for d in summary['perDay']),
            'standfirst': sum(d['standfirst'] for d in summary['perDay']),
            'none': sum(d['none'] for d in summary['perDay']),
        },
    }
    empty_links = []
    for article in unique_links:
        link = article['link']
        row = rows_after.get(link)
        outlet = article.get('outlet') or 'unknown'
        if row and row.get('status') == 'ok' and str(row.get('text') or '').strip():
            continue
        if row:
            reason = str(row.get('reason') or row.get('status') or 'no_text')
            status = row.get('status')
            http_status = row.get('httpStatus')
            source = 'fetched'
        elif outlet in (skip_outlets or {}):
            reason = skip_outlets[outlet]
            status = 'not_attempted'
            http_status = None
            source = 'permanently_blocked_skipped'
        else:
            reason = 'not_attempted'
            status = 'not_attempted'
            http_status = None
            source = 'not_attempted'
        empty_links.append({
            'link': link, 'outlet': outlet, 'date': article['date'],
            'reason': reason, 'status': status, 'httpStatus': http_status,
            'source': source,
        })
    report['emptyLinkCount'] = len(empty_links)
    report['emptyLinks'] = empty_links
    if report_prefix:
        prefix = Path(report_prefix)
        prefix.parent.mkdir(parents=True, exist_ok=True)
        json_path = Path(str(prefix) + '.json')
        if json_path.exists():
            try:
                prior = json.loads(json_path.read_text())
            except Exception:
                prior = {}
            if prior.get('start') == start and prior.get('end') == end:
                runs = list(prior.get('runs') or [])
                if not runs and prior.get('cap'):
                    runs.append({
                        'run': 1, 'cap': prior.get('cap'),
                        'thisRun': {k: (prior.get('thisRun') or {}).get(k) for k in
                                    ('fetchesAttempted', 'rowsWritten', 'byStatus', 'byTextKind', 'byReason')},
                    })
                runs.append({
                    'run': len(runs) + 1, 'cap': report['cap'],
                    'thisRun': {k: report['thisRun'][k] for k in
                                ('fetchesAttempted', 'rowsWritten', 'byStatus', 'byTextKind', 'byReason')},
                })
                report['runs'] = runs
                report['allRunsFetchesAttempted'] = sum(
                    int((r.get('cap') or {}).get('fetchesAttempted') or 0) for r in runs)
                report['allRunsRowsWritten'] = sum(
                    int((r.get('thisRun') or {}).get('rowsWritten') or 0) for r in runs)
            else:
                report['runs'] = [{
                    'run': 1, 'cap': report['cap'],
                    'thisRun': {k: report['thisRun'][k] for k in
                                ('fetchesAttempted', 'rowsWritten', 'byStatus', 'byTextKind', 'byReason')},
                }]
                report['allRunsFetchesAttempted'] = fetches_done
                report['allRunsRowsWritten'] = len(attempted_rows)
        else:
            report['runs'] = [{
                'run': 1, 'cap': report['cap'],
                'thisRun': {k: report['thisRun'][k] for k in
                            ('fetchesAttempted', 'rowsWritten', 'byStatus', 'byTextKind', 'byReason')},
            }]
            report['allRunsFetchesAttempted'] = fetches_done
            report['allRunsRowsWritten'] = len(attempted_rows)
        json_path.write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n')
        write_markdown_report(report, Path(str(prefix) + '.md'))
    return report


def write_markdown_report(report: dict, path: Path) -> None:
    cap = report['cap']
    lines = [
        '# Review 25 body-text backfill',
        '',
        f"Date range: {report['start']} to {report['end']}. Audit dates: "
        f"{report['auditDates'][0]} to {report['auditDates'][-1]} "
        f"({len(report['auditDates'])} days). Input links: {report['inputLinks']} "
        f"(unique {report['uniqueLinks']}).",
        '',
        f"**Cap per run:** max **{cap['maxFetchesPerRun']}** fetches and "
        f"**{cap['maxSecondsPerRun']:.0f}** seconds. **All runs fetches attempted: "
        f"{report.get('allRunsFetchesAttempted', cap['fetchesAttempted'])}**; "
        f"rows written: **{report.get('allRunsRowsWritten', report['thisRun']['rowsWritten'])}**. "
        f"This run: {cap['fetchesAttempted']} fetches, {cap['elapsedSeconds']}s, "
        f"stopped `{cap['stoppedReason']}`, remaining eligible {cap['remainingEligible']}.",
        '',
        'Resumable rule: skip every link already in any sidecar file. Links from '
        'News Corp outlets and AFR are recorded as permanently unknown and are not '
        'fetched this round.',
        '',
        '## Run counts',
        '',
        f"- Already in sidecar (skipped, no fetch): {report['skipped']['alreadyInSidecar']}",
        f"- Known permanently blocked (skipped, no fetch): {report['skipped']['knownPermanentlyBlocked']}",
        f"- Fetches attempted this run: {report['thisRun']['fetchesAttempted']}",
        f"- Rows written this run: {report['thisRun']['rowsWritten']}",
        f"- This run statuses: {report['thisRun']['byStatus']}",
        f"- This run textKind: {report['thisRun']['byTextKind']}",
        f"- This run reasons: {report['thisRun']['byReason']}",
        f"- Files in sidecar directory: {len(report.get('sidecarFiles') or []) if report.get('sidecarFiles') else 'all per-day files'}",
        f"- All runs fetches attempted: {report.get('allRunsFetchesAttempted', cap['fetchesAttempted'])}; rows written: {report.get('allRunsRowsWritten', report['thisRun']['rowsWritten'])}",
        '',
        '## Runs',
        '',
        '| Run | Fetches | Stop | Elapsed s | Rows | Status | textKind |',
        '|---:|---:|---|---:|---:|---|---|',
    ]
    for item in report.get('runs') or []:
        item_cap = item.get('cap') or {}
        item_run = item.get('thisRun') or {}
        lines.append(
            f"| {item.get('run')} | {item_cap.get('fetchesAttempted', 0)} | "
            f"{item_cap.get('stoppedReason')} | {item_cap.get('elapsedSeconds')} | "
            f"{item_run.get('rowsWritten', 0)} | {item_run.get('byStatus')} | "
            f"{item_run.get('byTextKind')} |")
    lines += [
        '',
        '## Per-day coverage after run',
        '',
        '| Date | Links | Sidecar rows | Full | Standfirst | None | ok | blocked_bot | paywall | empty | error | Attempted this run |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for d in report['coverageAfterRun']['perDay']:
        lines.append(
            f"| {d['date']} | {d['links']} | {d['sidecarRows']} | {d['full']} | "
            f"{d['standfirst']} | {d['none']} | {d['ok']} | {d['blocked_bot']} | "
            f"{d['paywall']} | {d['empty']} | {d['error']} | {d['attemptedThisRun']} |")
    lines += [
        '',
        f"Coverage totals: sidecar files **{len(report.get('sidecarFiles') or [])}**, "
        f"rows **{report['coverageAfterRun'].get('sidecarRowsInAuditWindow', report['coverageAfterRun']['full'] + report['coverageAfterRun']['standfirst'] + report['coverageAfterRun']['none'])}**, "
        f"full **{report['coverageAfterRun']['full']}**, "
        f"standfirst **{report['coverageAfterRun']['standfirst']}**, "
        f"none **{report['coverageAfterRun']['none']}**.",
        '',
        '## Blocked and non-ok counts per outlet',
        '',
        '| Outlet | Rows | Full | Standfirst | None | Reasons |',
        '|---|---:|---:|---:|---:|---|',
    ]
    for outlet, row in report['coverageAfterRun']['byOutlet'].items():
        reasons = ', '.join(f'{k}={v}' for k, v in row['reasons'].items())
        lines.append(
            f"| {outlet} | {row['total']} | {row['full']} | {row['standfirst']} | "
            f"{row['none']} | {reasons} |")
    lines += ['', '## Counts per reason', '', '| Reason | Rows |', '|---|---:|']
    for reason, count in report['coverageAfterRun']['byReason'].items():
        lines.append(f'| {reason} | {count} |')
    known = report['skipped']['knownPermanentlyBlockedByOutletReason']
    if known:
        lines += ['', 'Known permanently blocked outlets (not fetched this round):', '']
        for outlet, reasons in known.items():
            lines.append(f"- {outlet}: {reasons}")
    lines += ['', f"## Every link still empty ({report.get('emptyLinkCount', 0)})", '',
              '| Date | Outlet | Reason | Status | Link |', '|---|---|---|---|---|']
    for item in report.get('emptyLinks') or []:
        lines.append(f"| {item['date']} | {item['outlet']} | {item['reason']} | {item['status']} | {item['link']} |")
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Backfill per-day body-text sidecar files.')
    ap.add_argument('--start', required=True, help='First date YYYY-MM-DD (inclusive).')
    ap.add_argument('--end', required=True, help='Last date YYYY-MM-DD (inclusive).')
    ap.add_argument('--links', required=True,
                    help='JSON link list: article objects with link/outlet/title/published or date.')
    ap.add_argument('--out-dir', default=str(DEFAULT_OUT_DIR))
    ap.add_argument('--max-fetches', type=int, default=DEFAULT_MAX_FETCHES)
    ap.add_argument('--max-seconds', type=float, default=DEFAULT_MAX_SECONDS)
    ap.add_argument('--timeout', type=float, default=B.DEFAULT_TIMEOUT)
    ap.add_argument('--max-retries', type=int, default=B.MAX_RETRIES)
    ap.add_argument('--report-prefix', default=str(ROOT / 'docs' / 'review25-bodytext-backfill'))
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args(argv)
    links = load_links(args.links, args.start, args.end)
    fetcher = B.BodyTextFetcher(
        timeout=args.timeout, max_retries=args.max_retries,
        max_seconds=args.max_seconds)
    report = run_backfill(
        links, args.start, args.end, args.out_dir, fetcher,
        max_fetches=args.max_fetches, max_seconds=args.max_seconds,
        report_prefix=args.report_prefix)
    if not args.quiet:
        print(json.dumps({
            'cap': report['cap'],
            'skipped': report['skipped'],
            'thisRun': {k: report['thisRun'][k] for k in
                        ('fetchesAttempted', 'rowsWritten', 'byStatus', 'byTextKind', 'byReason')},
            'coverageTotals': {k: report['coverageAfterRun'][k] for k in
                               ('full', 'standfirst', 'none', 'byReason')},
        }, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
