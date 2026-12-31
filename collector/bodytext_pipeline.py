#!/usr/bin/env python3
"""Fetch body text for collector articles into one daily sidecar.

The normal collector calls run_pipeline() after it stores the articles for a
run. The pipeline only fetches links that are not already in any sidecar under
docs/data/bodytext/, that are inside the age window, and that fit the per-run
cap. It never bypasses a paywall or login and stores one row per link with the
same schema as collector/bodytext.py (including textKind).
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import tempfile
import urllib.parse
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bodytext as B

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SIDECAR_DIR = ROOT / 'docs' / 'data' / 'bodytext'
DEFAULT_REPORT_PATH = ROOT / 'docs' / 'review25-bodytext-pipeline.md'

MAX_LINKS_PER_RUN = 400
PIPELINE_MAX_SECONDS = 180.0

# News Corp domains that block automated collection at A$0. Do not request
# them; the same blocklist rule as the earlier full-text work.
BLOCKED_DOMAINS = (
    'theaustralian.com.au',
    'heraldsun.com.au',
    'dailytelegraph.com.au',
    'couriermail.com.au',
    'adelaidenow.com.au',
    'advertiser.com.au',
    'themercury.com.au',
)

STAT_KEYS = (
    'seen',
    'fetched',
    'selected',
    'already_done',
    'skipped_age',
    'skipped_cap',
    'skipped_blocked',
    'not_attempted',
)


def parse_time(value) -> datetime | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def utc_day(now: datetime) -> str:
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc).strftime('%Y-%m-%d')


def is_blocked_url(url: str) -> bool:
    try:
        host = (urllib.parse.urlparse(str(url or '').strip()).hostname or '').lower().strip('.')
    except Exception:
        return False
    return any(host == domain or host.endswith('.' + domain) for domain in BLOCKED_DOMAINS)


def _empty_stats() -> dict:
    row = {key: 0 for key in STAT_KEYS}
    row['window_start'] = None
    row['window_end'] = None
    return row


def _update_window(stats: dict, stamp: datetime | None) -> None:
    if stamp is None:
        return
    if stats['window_start'] is None or stamp < stats['window_start']:
        stats['window_start'] = stamp
    if stats['window_end'] is None or stamp > stats['window_end']:
        stats['window_end'] = stamp


def load_sidecar_links(sidecar_dir: str | Path) -> set[str]:
    """Return every link already stored in any sidecar under sidecar_dir."""
    links: set[str] = set()
    directory = Path(sidecar_dir)
    if not directory.exists():
        return links
    for path in sorted(directory.glob('*.jsonl.gz')):
        try:
            with gzip.open(path, 'rt', encoding='utf-8') as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    link = str(row.get('link') or '').strip()
                    if link:
                        links.add(link)
        except (OSError, EOFError):
            continue
    return links


def load_day_rows(path: str | Path) -> list[dict]:
    target = Path(path)
    if not target.exists():
        return []
    rows: list[dict] = []
    try:
        with gzip.open(target, 'rt', encoding='utf-8') as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except (OSError, EOFError):
        return []
    return rows


def write_day_rows(path: str | Path, rows: list[dict]) -> int:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    # One day file holds at most one row per link. A later row for the same
    # link replaces the earlier one, including after a backfill rerun.
    merged: dict[str, dict] = {}
    order: list[str] = []
    for index, row in enumerate(rows or []):
        if not isinstance(row, dict):
            continue
        clean = B.normalize_sidecar_row(row)
        link = str(clean.get('link') or '').strip()
        key = link if link else f'__nolink_{index}'
        if key not in merged:
            order.append(key)
        merged[key] = clean
    unique_rows = [merged[key] for key in order]
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix='.bodytext-', suffix='.gz')
    os.close(fd)
    try:
        with gzip.open(tmp_name, 'wt', encoding='utf-8') as handle:
            for row in unique_rows:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(tmp_name, target)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    return len(unique_rows)


def load_stored_articles(data_dir: str | Path) -> list[dict]:
    """Read all article rows from the collector shard index for CLI use."""
    directory = Path(data_dir)
    index_path = directory / 'index.json'
    if not index_path.exists():
        return []
    try:
        index = json.loads(index_path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return []
    articles: list[dict] = []
    for shard in index.get('shards', []) or []:
        relative = shard.get('file') if isinstance(shard, dict) else None
        if not relative:
            continue
        shard_path = directory / str(relative)
        try:
            doc = json.loads(shard_path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            continue
        rows = doc.get('articles') if isinstance(doc, dict) else None
        if isinstance(rows, list):
            articles.extend(row for row in rows if isinstance(row, dict))
    return articles


def select_candidates(
    articles: list[dict],
    already_links: set[str],
    now: datetime,
    max_age_hours: float,
    limit: int = MAX_LINKS_PER_RUN,
    *,
    backfill: bool = False,
) -> dict:
    """Classify links and choose at most limit links to fetch.

    Scheduled runs keep the age window and walk newest first. Backfill mode
    keeps stored links oldest first, ignores the age window, and still skips
    links already stored and blocked outlet domains.
    """
    cutoff = None if backfill else now - timedelta(hours=float(max_age_hours))
    unique: dict[str, dict] = {}
    for article in articles or []:
        if not isinstance(article, dict):
            continue
        link = str(article.get('link') or '').strip()
        if link and link not in unique:
            unique[link] = article

    def sort_key(article: dict):
        stamp = parse_time(article.get('published')) or parse_time(article.get('firstSeen'))
        if stamp is None:
            stamp = datetime.min.replace(tzinfo=timezone.utc)
        return (stamp, str(article.get('link') or ''))

    ordered = sorted(unique.values(), key=sort_key, reverse=not backfill)
    per_outlet: dict[str, dict] = {}
    selected: list[dict] = []
    seen = 0
    for article in ordered:
        link = str(article.get('link') or '').strip()
        outlet = str(article.get('outlet') or 'unknown')
        stats = per_outlet.setdefault(outlet, _empty_stats())
        seen += 1
        stats['seen'] += 1
        published = str(article.get('published') or article.get('firstSeen') or '')
        stamp = parse_time(published)
        if link in already_links:
            stats['already_done'] += 1
            continue
        if is_blocked_url(link):
            stats['skipped_blocked'] += 1
            continue
        if not backfill and (stamp is None or stamp < cutoff):
            stats['skipped_age'] += 1
            continue
        if len(selected) >= int(limit):
            stats['skipped_cap'] += 1
            continue
        selected.append({
            'link': link,
            'outlet': outlet,
            'published': published,
        })
        stats['selected'] += 1
        _update_window(stats, stamp)
    return {
        'selected': selected,
        'per_outlet': per_outlet,
        'links_seen': seen,
        'cutoff': cutoff,
        'backfill': bool(backfill),
    }


def _sum_stats(per_outlet: dict[str, dict], key: str) -> int:
    return sum(int(stats.get(key) or 0) for stats in per_outlet.values())


def _format_window(stats: dict) -> str:
    start = stats.get('window_start')
    end = stats.get('window_end')
    if not start and not end:
        return '-'
    start_text = start.strftime('%Y-%m-%dT%H:%M:%SZ') if start else '-'
    end_text = end.strftime('%Y-%m-%dT%H:%M:%SZ') if end else '-'
    return f'{start_text} to {end_text}'


def write_report(path: str | Path, summary: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    per_outlet = summary.get('per_outlet') or {}
    lines = [
        '# Body text pipeline run summary',
        '',
        f"- Run at: {summary.get('now')}",
        f"- Mode: {summary.get('mode') or ('dry-run' if summary.get('dry_run') else 'collect')}",
        f"- Backfill mode: {'yes' if summary.get('backfill') else 'no'}",
        f"- UTC day file: {summary.get('day_file') or '-'}",
        f"- Max links per run: {summary.get('limit')}",
        f"- Max age hours: {summary.get('max_age_hours'):g}",
        f"- Age cutoff: {summary.get('cutoff') or 'disabled (backfill)'}",
        '',
        '## Counts',
        '',
        f"- Links seen: {summary.get('links_seen', 0)}",
        f"- Fetched: {summary.get('fetched', 0)}",
        f"- Would fetch: {summary.get('would_fetch', 0)}",
        f"- Already done: {summary.get('already_done', 0)}",
        f"- Skipped by age: {summary.get('skipped_age', 0)}",
        f"- Skipped by cap: {summary.get('skipped_cap', 0)}",
        f"- Skipped blocked domain: {summary.get('skipped_blocked', 0)}",
        f"- Not attempted (time budget): {summary.get('not_attempted', 0)}",
        f"- Text kinds fetched: full={summary.get('text_full', 0)}, "
        f"standfirst={summary.get('text_standfirst', 0)}, none={summary.get('text_none', 0)}",
        f"- Day file text kinds: full={summary.get('day_full', 0)}, "
        f"standfirst={summary.get('day_standfirst', 0)}, none={summary.get('day_none', 0)}",
        f"- Results: ok={summary.get('status_ok', 0)}, paywall={summary.get('status_paywall', 0)}, "
        f"standfirst={summary.get('status_standfirst', 0)}, no_article={summary.get('status_no_article', 0)}, "
        f"blocked={summary.get('status_blocked', 0)}, error={summary.get('status_error', 0)}",
        '',
        '## Per-outlet windows',
        '',
        'The window is the published date range of links this run selects to fetch.',
        '',
        '| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---|',
    ]
    for outlet in sorted(per_outlet):
        stats = per_outlet[outlet]
        lines.append(
            f"| {outlet} | {stats.get('seen', 0)} | {stats.get('fetched', 0)} | "
            f"{stats.get('selected', 0)} | {stats.get('already_done', 0)} | "
            f"{stats.get('skipped_age', 0)} | {stats.get('skipped_cap', 0)} | "
            f"{stats.get('skipped_blocked', 0)} | {_format_window(stats)} |"
        )
    lines.extend([
        f"| **Total** | **{summary.get('links_seen', 0)}** | **{summary.get('fetched', 0)}** | "
        f"**{summary.get('would_fetch', 0)}** | **{summary.get('already_done', 0)}** | "
        f"**{summary.get('skipped_age', 0)}** | **{summary.get('skipped_cap', 0)}** | "
        f"**{summary.get('skipped_blocked', 0)}** | |",
        '',
        '## Rules',
        '',
        f'- At most {summary.get("limit")} new links per run.',
        '- One request per link; no retries on 403 or 429.',
        '- At least 1 second between requests to the same host.',
        '- Any link already stored in a sidecar under docs/data/bodytext/ is skipped.',
        ('- Backfill mode walks stored links oldest first and ignores the age window; the scheduled run keeps the 48 hour age window.'
         if summary.get('backfill') else f'- Only links published in the last {summary.get("max_age_hours"):g} hours are selected.'),
        '- Blocked outlet domains are skipped and counted as skipped blocked domain.',
        '- A standfirst-only page stays status=paywall with textKind=standfirst and keeps the standfirst text.',
        '- No paywall bypass, no login and no archive copies.',
        '- If this step throws, the collector logs it and keeps the stored articles.',
        '',
    ])
    if summary.get('dry_run') and summary.get('would_links'):
        lines.extend(['## Links a dry-run would fetch', ''])
        for item in summary['would_links']:
            lines.append(f"- `{item.get('outlet')}` {item.get('link')}")
        lines.append('')
    tmp_path = target.with_name(target.name + '.tmp')
    tmp_path.write_text('\n'.join(lines), encoding='utf-8')
    tmp_path.replace(target)


def run_pipeline(
    articles: list[dict],
    *,
    now: datetime | None = None,
    max_age_hours: float | None = None,
    limit: int = MAX_LINKS_PER_RUN,
    dry_run: bool = False,
    sidecar_dir: str | Path = DEFAULT_SIDECAR_DIR,
    report_path: str | Path = DEFAULT_REPORT_PATH,
    fetcher=None,
    max_seconds: float = PIPELINE_MAX_SECONDS,
    backfill: bool = False,
) -> dict:
    """Fetch selected body text and write the daily sidecar and run report."""
    # The collect step sets BREADTH_DEFER_BODYTEXT=1 so it commits the stories
    # first; the workflow then runs this pipeline in its own step.
    if str(os.environ.get('BREADTH_DEFER_BODYTEXT') or '') == '1':
        return {}
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    if max_age_hours is None:
        max_age_hours = float(B.DEFAULT_MAX_AGE_HOURS)
    else:
        max_age_hours = float(max_age_hours)
    day = utc_day(now)
    day_path = Path(sidecar_dir) / f'{day}.jsonl.gz'
    already_links = load_sidecar_links(sidecar_dir)
    selection = select_candidates(
        articles, already_links, now, max_age_hours, limit=limit, backfill=backfill
    )
    selected = selection['selected']
    per_outlet = selection['per_outlet']

    if dry_run:
        mode_label = 'Backfill dry run' if backfill else 'Dry run'
        age_label = 'no age cutoff' if backfill else f'max age {max_age_hours:g}h'
        print(f"{mode_label}: would fetch {len(selected)} link(s) (max {limit}, {age_label})")
        for candidate in selected:
            print(f"WOULD_FETCH {candidate['outlet']} {candidate['link']}")
    elif selected and fetcher is None:
        fetcher = B.BodyTextFetcher(max_retries=0, max_seconds=max_seconds)

    status_counts: Counter = Counter()
    text_kind_counts: Counter = Counter()
    new_rows: list[dict] = []
    existing_rows: list[dict] = []
    normalized_existing: list[dict] = []
    if not dry_run:
        existing_rows = load_day_rows(day_path)
        normalized_existing = [B.normalize_sidecar_row(row) for row in existing_rows]
        for candidate in selected:
            link = candidate['link']
            outlet = candidate['outlet']
            try:
                record = fetcher.fetch(link, outlet=outlet)
            except Exception as exc:  # noqa: BLE001 - keep the run and store one error row
                record = B.make_record(
                    link, 'error', fetched_at=B.now_utc(),
                    error=f'{type(exc).__name__}: {exc}', outlet=outlet,
                )
            status = str(record.get('status') or 'error')
            if status == 'not_attempted':
                per_outlet.setdefault(outlet, _empty_stats())['not_attempted'] += 1
                continue
            row = B.sidecar_row(record)
            if not row.get('link'):
                row['link'] = link
            if not row.get('outlet'):
                row['outlet'] = outlet
            new_rows.append(row)
            stats = per_outlet.setdefault(outlet, _empty_stats())
            stats['fetched'] += 1
            status_counts[status] += 1
            text_kind_counts[str(row.get('textKind') or 'none')] += 1
            if row.get('textKind') == 'standfirst':
                status_counts['standfirst'] += 1
        if new_rows or normalized_existing != existing_rows:
            merged_by_link = {str(row.get('link')): row for row in normalized_existing if row.get('link')}
            order: list[str] = []
            for row in normalized_existing + new_rows:
                link = str(row.get('link') or '')
                if link and link not in order:
                    order.append(link)
            for row in new_rows:
                merged_by_link[str(row.get('link'))] = row
            write_day_rows(day_path, [merged_by_link[link] for link in order if link in merged_by_link])

    if dry_run:
        fetched = 0
        day_rows_for_counts = load_day_rows(day_path)
    else:
        fetched = len(new_rows)
        day_rows_for_counts = load_day_rows(day_path)
    day_kind_counts = Counter(str(row.get('textKind') or 'none') for row in day_rows_for_counts)
    try:
        day_display = str(day_path.resolve().relative_to(ROOT))
    except ValueError:
        day_display = str(day_path)
    mode = 'backfill' if backfill else ('dry-run' if dry_run else 'collect')
    cutoff_text = None if selection['cutoff'] is None else selection['cutoff'].strftime('%Y-%m-%dT%H:%M:%SZ')
    summary = {
        'now': now.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'dry_run': bool(dry_run),
        'mode': mode,
        'backfill': bool(backfill),
        'day_file': day_display,
        'limit': int(limit),
        'max_age_hours': max_age_hours,
        'cutoff': cutoff_text,
        'links_seen': selection['links_seen'],
        'would_fetch': len(selected),
        'fetched': fetched,
        'already_done': _sum_stats(per_outlet, 'already_done'),
        'skipped_age': _sum_stats(per_outlet, 'skipped_age'),
        'skipped_cap': _sum_stats(per_outlet, 'skipped_cap'),
        'skipped_blocked': _sum_stats(per_outlet, 'skipped_blocked'),
        'not_attempted': _sum_stats(per_outlet, 'not_attempted'),
        'per_outlet': per_outlet,
        'text_full': text_kind_counts.get('full', 0),
        'text_standfirst': text_kind_counts.get('standfirst', 0),
        'text_none': text_kind_counts.get('none', 0),
        'day_full': day_kind_counts.get('full', 0),
        'day_standfirst': day_kind_counts.get('standfirst', 0),
        'day_none': day_kind_counts.get('none', 0),
        'status_ok': status_counts.get('ok', 0),
        'status_paywall': status_counts.get('paywall', 0),
        'status_standfirst': status_counts.get('standfirst', 0),
        'status_no_article': status_counts.get('no_article', 0),
        'status_blocked': status_counts.get('blocked_bot', 0) + status_counts.get('blocked', 0),
        'status_error': status_counts.get('error', 0),
    }
    if dry_run:
        summary['would_links'] = selected
    write_report(report_path, summary)
    if not dry_run:
        print(
            f"Body text [{mode}]: seen={summary['links_seen']} fetched={summary['fetched']} "
            f"already_done={summary['already_done']} skipped_age={summary['skipped_age']} "
            f"skipped_blocked={summary['skipped_blocked']} skipped_cap={summary['skipped_cap']} "
            f"not_attempted={summary['not_attempted']} file={day_path}"
        )
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Fetch body text for collector articles into daily sidecars.')
    parser.add_argument('--dry-run', action='store_true', help='List links that would be fetched and how many.')
    parser.add_argument(
        '--max-age-hours', type=float, default=float(B.DEFAULT_MAX_AGE_HOURS),
        help=f'Only fetch links published in this many hours (default {B.DEFAULT_MAX_AGE_HOURS}).',
    )
    parser.add_argument('--limit', type=int, default=MAX_LINKS_PER_RUN)
    parser.add_argument('--backfill', action='store_true',
                        help='One-off backfill: walk stored links oldest first and ignore the age window.')
    parser.add_argument('--max-seconds', type=float, default=PIPELINE_MAX_SECONDS,
                        help=f'Wall-clock fetch cap in seconds (default {PIPELINE_MAX_SECONDS:g}).')
    parser.add_argument('--data-dir', default=str(ROOT / 'docs' / 'data'))
    parser.add_argument('--sidecar-dir', default=str(DEFAULT_SIDECAR_DIR))
    parser.add_argument('--report', default=str(DEFAULT_REPORT_PATH))
    args = parser.parse_args(argv)
    articles = load_stored_articles(args.data_dir)
    summary = run_pipeline(
        articles,
        max_age_hours=args.max_age_hours,
        limit=args.limit,
        dry_run=args.dry_run,
        sidecar_dir=args.sidecar_dir,
        report_path=args.report,
        max_seconds=args.max_seconds,
        backfill=args.backfill,
    )
    if args.dry_run:
        print(f"Dry run total: {summary['would_fetch']} link(s) would be fetched")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
