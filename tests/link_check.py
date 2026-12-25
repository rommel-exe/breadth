#!/usr/bin/env python3
"""Live link checker for Breadth articles.

Run from the repo root:
    python tests/link_check.py --sample 60
    python tests/link_check.py --all
    python tests/link_check.py --all --strict

Verdicts:
  ok         - HTTP 200-399
  unchecked  - HTTP 401/402/403/451 on any domain. The site blocks automated
               checks, so the link was not checked. This is a warning and does
               not fail the run unless --strict is passed.
  broken     - HTTP 404/410 on any domain. A 404/410 is checked again after
               5 seconds. If the story is under 2 hours old, a third try is
               made after 30 seconds. It is marked broken only after every
               try fails.
  error      - network failures, timeouts, 429 and 5xx responses.

Uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "docs" / "data"
ARTICLES_PATH = DATA_DIR / "index.json"
LEGACY_ARTICLES_PATH = DATA_DIR / "articles.json"


def load_articles(index_path: Path = ARTICLES_PATH) -> list[dict]:
    """Load all saved stories from the shard index, newest shards first."""
    data = json.loads(Path(index_path).read_text(encoding="utf-8"))
    if isinstance(data.get("shards"), list):
        articles: list[dict] = []
        for shard in data["shards"]:
            shard_path = Path(index_path).parent / shard["file"]
            shard_doc = json.loads(shard_path.read_text(encoding="utf-8"))
            articles.extend(shard_doc.get("articles", []))
        return articles
    return data.get("articles", [])


def load_legacy_articles(path: Path = LEGACY_ARTICLES_PATH) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8")).get("articles", [])
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
TIMEOUT = 20
MAX_BYTES = 64_000
RETRY_DELAY = 2.0
BROKEN_RETRY_DELAY = 5.0
FRESH_STORY_RETRY_DELAY = 30.0
FRESH_STORY_AGE_HOURS = 2.0
UNCHECKED_STATUSES = (401, 402, 403, 451)
BROKEN_STATUSES = (404, 410)
FAILING_STATUSES = ("broken", "error")


def host_of(url: str) -> str:
    try:
        return urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")
    except ValueError:
        return ""


def classify_response(url: str, status: int | None, final_url: str | None = None, error: str | None = None) -> tuple[str, str]:
    """Return (verdict, note) for one link result."""
    if error or status is None:
        return "error", error or "no response"
    if 200 <= status < 400:
        return "ok", ""
    if status in BROKEN_STATUSES:
        return "broken", f"HTTP {status}"
    if status in UNCHECKED_STATUSES:
        return "unchecked", f"HTTP {status}: site blocks automated checks (not checked; warning, not a broken link)"
    if status == 429:
        return "error", "rate limited (HTTP 429)"
    return "error", f"HTTP {status}"


def fetch_status(url: str, timeout: int = TIMEOUT, retries: int = 1, fetch_fn=None) -> tuple[int | None, str, str]:
    """Fetch a URL. Returns (status, final_url, error). Retries once on 429/5xx/network errors."""
    if fetch_fn is not None:
        return fetch_fn(url)
    last_error = ""
    for attempt in range(retries + 1):
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-AU,en;q=0.9",
                },
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                response.read(MAX_BYTES)
                return response.status, response.geturl(), ""
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(RETRY_DELAY)
                continue
            return exc.code, getattr(exc, "url", url) or url, ""
        except Exception as exc:  # noqa: BLE001 - report the failure, keep checking
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < retries:
                time.sleep(RETRY_DELAY)
                continue
    return None, "", last_error


def is_fresh_story(article: dict, now_dt: datetime) -> bool:
    """True when the article is under 2 hours old at check time."""
    published = article.get("published")
    if not published:
        return False
    try:
        published_dt = datetime.fromisoformat(str(published).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    if published_dt.tzinfo is None:
        published_dt = published_dt.replace(tzinfo=timezone.utc)
    age_hours = (now_dt - published_dt.astimezone(timezone.utc)).total_seconds() / 3600.0
    return age_hours < FRESH_STORY_AGE_HOURS


def check_link(article: dict, fetch_fn=None, sleep_fn=time.sleep, now_fn=None) -> dict:
    """Check one article link, with delayed retries for 404/410 responses."""
    url = article.get("link", "")
    now_dt = now_fn() if now_fn is not None else datetime.now(timezone.utc)
    status, final_url, error = fetch_status(url, fetch_fn=fetch_fn)
    verdict, note = classify_response(url, status, final_url, error)
    retries: list[float] = []
    if verdict == "broken":
        delays = [BROKEN_RETRY_DELAY]
        if is_fresh_story(article, now_dt):
            delays.append(FRESH_STORY_RETRY_DELAY)
        for delay in delays:
            sleep_fn(delay)
            retries.append(delay)
            status, final_url, error = fetch_status(url, fetch_fn=fetch_fn)
            verdict, note = classify_response(url, status, final_url, error)
            if verdict != "broken":
                break
    return {
        "outlet": article.get("outlet"),
        "url": url,
        "status": verdict,
        "http": status,
        "final": final_url or "",
        "note": note,
        "attempts": 1 + len(retries),
        "retries": retries,
    }


def check_articles(articles: list[dict], workers: int = 8, fetch_fn=None, sleep_fn=time.sleep, now_fn=None) -> list[dict]:
    """Check a list of articles. fetch_fn and sleep_fn can be injected for tests."""
    def _one(article: dict) -> dict:
        return check_link(article, fetch_fn=fetch_fn, sleep_fn=sleep_fn, now_fn=now_fn)

    if fetch_fn is not None:
        return [_one(article) for article in articles]
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(check_link, articles))


def exit_code(results: list[dict], strict: bool = False) -> int:
    """0 when the run passes, 1 when any failure remains."""
    _counts, failures = summarize(results, strict=strict)
    return 1 if failures else 0


def choose_sample(articles: list[dict], size: int) -> list[dict]:
    """Pick articles evenly across outlets, newest first, with unique links."""
    by_outlet: dict[str, list[dict]] = {}
    seen_links: set[str] = set()
    for article in articles:
        link = article.get("link")
        if not link or link in seen_links:
            continue
        seen_links.add(link)
        outlet = article.get("outlet", "unknown")
        by_outlet.setdefault(outlet, []).append(article)
    picked: list[dict] = []
    index = 0
    outlets = sorted(by_outlet)
    while len(picked) < size:
        added = False
        for outlet in outlets:
            bucket = by_outlet[outlet]
            if index < len(bucket) and len(picked) < size:
                picked.append(bucket[index])
                added = True
        if not added:
            break
        index += 1
    return picked


def summarize(results: list[dict], strict: bool = False) -> tuple[dict[str, int], list[dict]]:
    counts: dict[str, int] = {}
    for result in results:
        status = result.get("status", "error")
        counts[status] = counts.get(status, 0) + 1
    failing = set(FAILING_STATUSES)
    if strict:
        failing.add("unchecked")
    failures = [result for result in results if result.get("status") in failing]
    return counts, failures


def summary_text(counts: dict[str, int], total: int, strict: bool = False) -> tuple[str, str]:
    """Return (details line, pass line) that never treat unchecked links as checked."""
    ok = counts.get("ok", 0)
    unchecked = counts.get("unchecked", 0)
    broken = counts.get("broken", 0)
    errors = counts.get("error", 0)
    checked = total - unchecked
    if unchecked == 0:
        unchecked_note = "none"
    elif strict:
        unchecked_note = "site blocks automated checks; strict: counts as failures"
    else:
        unchecked_note = "site blocks automated checks; not checked; warning, not a failure"
    details = f"  ok {ok} | unchecked {unchecked} ({unchecked_note}) | broken {broken} | errors {errors}"
    if strict:
        pass_line = f"PASS: every checked link is ok ({checked} checked, 0 broken, 0 errored, 0 unchecked)"
    elif unchecked:
        pass_line = (
            f"PASS: no broken or errored links among {checked} checked links; "
            f"{unchecked} unchecked (site blocks automated checks; not checked; use --strict to fail on them)"
        )
    else:
        pass_line = f"PASS: no broken or errored links found ({checked} checked)"
    return details, pass_line


def step_summary_text(
    counts: dict[str, int],
    total: int,
    *,
    strict: bool = False,
    elapsed: float = 0.0,
    outlets_checked: int = 0,
    unchecked_hosts: dict[str, int] | None = None,
    details: str = "",
    outcome_line: str = "",
) -> str:
    """Build the GitHub Actions step summary. Unchecked links are never passed."""
    unchecked = counts.get("unchecked", 0)
    checked = total - unchecked
    status = "FAIL" if outcome_line.startswith("FAIL") else "PASS"
    if strict:
        unchecked_note = "site blocks automated checks; strict: counts as failures"
    else:
        unchecked_note = "site blocks automated checks; not checked; warning, not a failure"
    lines = [
        f"## Link check: {status}",
        "",
        f"Links: {total} unique across {outlets_checked} outlets in {elapsed:.1f}s "
        f"({checked} checked, {unchecked} unchecked)",
        details,
        "",
        f"**Unchecked: {unchecked}** ({unchecked_note})",
    ]
    if unchecked_hosts:
        shown_hosts = sorted(unchecked_hosts.items())
        host_text = ", ".join(f"{host} ({count})" for host, count in shown_hosts[:10])
        if len(shown_hosts) > 10:
            host_text += f", +{len(shown_hosts) - 10} more hosts"
        lines.append(f"Unchecked hosts (site blocks automated checks): {host_text}")
    if outcome_line:
        lines.append("")
        lines.append(outcome_line)
    return "\n".join(lines)


def write_step_summary(text: str, path: str | None = None) -> bool:
    """Append text to the GitHub Actions step summary file when one is set."""
    target = path if path is not None else os.environ.get("GITHUB_STEP_SUMMARY")
    if not target:
        return False
    try:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(text.rstrip() + "\n")
        return True
    except OSError:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Breadth article links.")
    parser.add_argument("--sample", type=int, default=60, help="check an even sample of N articles (default 60)")
    parser.add_argument("--all", action="store_true", help="check every article link")
    parser.add_argument("--workers", type=int, default=8, help="parallel requests (default 8)")
    parser.add_argument(
        "--strict", action="store_true",
        help="treat unchecked links (HTTP 401/402/403/451: site blocks automated checks) as failures too",
    )
    parser.add_argument("--json", dest="json_path", help="optional path for a JSON report")
    args = parser.parse_args(argv)

    articles = load_articles(ARTICLES_PATH) if ARTICLES_PATH.exists() else load_legacy_articles()
    targets = articles if args.all else choose_sample(articles, args.sample)
    # De-duplicate while keeping order.
    seen: set[str] = set()
    unique_targets: list[dict] = []
    for article in targets:
        link = article.get("link")
        if not link or link in seen:
            continue
        seen.add(link)
        unique_targets.append(article)

    started = time.monotonic()
    results = check_articles(unique_targets, workers=args.workers)
    elapsed = time.monotonic() - started

    counts, failures = summarize(results, strict=args.strict)
    outlets_checked = len({result.get("outlet") for result in results})
    unchecked_count = counts.get("unchecked", 0)
    checked_count = len(results) - unchecked_count
    print(
        f"Links: {len(results)} unique across {outlets_checked} outlets in {elapsed:.1f}s "
        f"({checked_count} checked, {unchecked_count} unchecked)"
    )
    details, pass_line = summary_text(counts, len(results), strict=args.strict)
    print(details)
    unchecked_hosts: dict[str, int] = {}
    for result in results:
        if result["status"] == "unchecked":
            host = host_of(result["url"])
            unchecked_hosts[host] = unchecked_hosts.get(host, 0) + 1
    if unchecked_hosts:
        shown_hosts = sorted(unchecked_hosts.items())
        text = ", ".join(f"{host} ({count})" for host, count in shown_hosts[:8])
        if len(shown_hosts) > 8:
            text += f", +{len(shown_hosts) - 8} more hosts"
        print("  unchecked hosts (site blocks automated checks): " + text)
    for result in failures[:25]:
        print(f"  {result['status'].upper()} [{result['outlet']}] {result['url']} -> {result['http']} {result['note']}")
    if len(failures) > 25:
        print(f"  ... and {len(failures) - 25} more failures (use --json for the full report)")
    if failures:
        kind = "broken, errored or unchecked" if args.strict else "broken or errored"
        outcome_line = f"FAIL: {len(failures)} link(s) failed ({kind})"
    else:
        outcome_line = pass_line
    summary = step_summary_text(
        counts, len(results), strict=args.strict, elapsed=elapsed, outlets_checked=outlets_checked,
        unchecked_hosts=unchecked_hosts, details=details, outcome_line=outcome_line,
    )
    write_step_summary(summary)

    if args.json_path:
        report = {
            "checkedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "strict": args.strict,
            "requested": len(results),
            "checked": checked_count,
            "unchecked": unchecked_count,
            "counts": counts,
            "failures": failures,
            "results": results,
        }
        Path(args.json_path).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Report written to {args.json_path}")

    print(outcome_line)
    return exit_code(results, strict=args.strict)


if __name__ == "__main__":
    sys.exit(main())
