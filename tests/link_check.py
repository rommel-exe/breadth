#!/usr/bin/env python3
"""Live link checker for Breadth articles.

Run from the repo root:
    python tests/link_check.py --sample 60
    python tests/link_check.py --all

News Corp papers (The Australian, Herald Sun, Daily Telegraph, Courier-Mail,
The Advertiser, The Mercury) answer scripted requests with HTTP 401/402/403/451,
but their article links open in a real browser. This checker reports those
responses on the six News Corp domains as "blocked-known" and does not count
them as failures, so there are no false alarms.

Every other bad response is a real problem and fails the run:
  broken  - 404/410 on any domain, and 401/402/403/451 on any non-News Corp
            domain (a block is not a known, expected case there)
  error   - network failures, timeouts, 429 and 5xx responses
Uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLES_PATH = ROOT / "docs" / "data" / "articles.json"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
TIMEOUT = 20
MAX_BYTES = 64_000
RETRY_DELAY = 2.0
KNOWN_SCRIPT_BLOCKED_DOMAINS = (
    "theaustralian.com.au",
    "heraldsun.com.au",
    "dailytelegraph.com.au",
    "couriermail.com.au",
    "adelaidenow.com.au",
    "themercury.com.au",
)
FAILING_STATUSES = ("broken", "error")


def host_of(url: str) -> str:
    try:
        return urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")
    except ValueError:
        return ""


def is_known_script_blocked(url: str) -> bool:
    host = host_of(url)
    return any(host == domain or host.endswith("." + domain) for domain in KNOWN_SCRIPT_BLOCKED_DOMAINS)


def classify_response(url: str, status: int | None, final_url: str | None = None, error: str | None = None) -> tuple[str, str]:
    """Return (verdict, note) for one link result."""
    if error or status is None:
        return "error", error or "no response"
    if 200 <= status < 400:
        return "ok", ""
    if status in (404, 410):
        return "broken", f"HTTP {status}"
    if status in (401, 402, 403, 451):
        if is_known_script_blocked(url):
            return "blocked-known", f"News Corp blocks scripted requests (HTTP {status}); opens in a real browser"
        return "broken", f"HTTP {status} blocked a non-News Corp publisher"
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


def check_link(article: dict, fetch_fn=None) -> dict:
    url = article.get("link", "")
    status, final_url, error = fetch_status(url, fetch_fn=fetch_fn)
    verdict, note = classify_response(url, status, final_url, error)
    return {
        "outlet": article.get("outlet"),
        "url": url,
        "status": verdict,
        "http": status,
        "final": final_url or "",
        "note": note,
    }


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


def summarize(results: list[dict]) -> tuple[dict[str, int], list[dict]]:
    counts: dict[str, int] = {}
    for result in results:
        status = result.get("status", "error")
        counts[status] = counts.get(status, 0) + 1
    failures = [result for result in results if result.get("status") in FAILING_STATUSES]
    return counts, failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Breadth article links.")
    parser.add_argument("--sample", type=int, default=60, help="check an even sample of N articles (default 60)")
    parser.add_argument("--all", action="store_true", help="check every article link")
    parser.add_argument("--workers", type=int, default=8, help="parallel requests (default 8)")
    parser.add_argument("--json", dest="json_path", help="optional path for a JSON report")
    args = parser.parse_args(argv)

    data = json.loads(ARTICLES_PATH.read_text(encoding="utf-8"))
    articles = data.get("articles", [])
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
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(check_link, unique_targets))
    elapsed = time.monotonic() - started

    counts, failures = summarize(results)
    outlets_checked = len({result.get("outlet") for result in results})
    print(f"Checked {len(results)} unique links across {outlets_checked} outlets in {elapsed:.1f}s")
    print(
        f"  ok {counts.get('ok', 0)} | known-blocked {counts.get('blocked-known', 0)} "
        f"(News Corp blocks scripted requests, not broken) | broken {counts.get('broken', 0)} | errors {counts.get('error', 0)}"
    )
    known_domains: dict[str, int] = {}
    for result in results:
        if result["status"] == "blocked-known":
            host = host_of(result["url"])
            known_domains[host] = known_domains.get(host, 0) + 1
    if known_domains:
        print("  known-blocked hosts: " + ", ".join(f"{host} ({count})" for host, count in sorted(known_domains.items())))
    for result in failures[:25]:
        print(f"  {result['status'].upper()} [{result['outlet']}] {result['url']} -> {result['http']} {result['note']}")
    if len(failures) > 25:
        print(f"  ... and {len(failures) - 25} more failures (use --json for the full report)")

    if args.json_path:
        report = {
            "checkedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "checked": len(results),
            "counts": counts,
            "failures": failures,
            "results": results,
        }
        Path(args.json_path).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Report written to {args.json_path}")

    if failures:
        print(f"FAIL: {len(failures)} link(s) are broken or errored")
        return 1
    print("PASS: no broken links found (News Corp script blocks are known, not broken)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
