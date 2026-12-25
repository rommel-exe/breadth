#!/usr/bin/env python3
"""Live section audit for Breadth.

Run from the repo root:
    python tests/section_audit.py
    python tests/section_audit.py --sample 20 --json /tmp/section-audit.json

For each outlet this fetches the raw primary feed, samples up to 20 raw items,
and shows the raw section signal (feed categories, or the article URL when the
feed has no categories) beside the final section the collector assigns. It
logs items the extractor drops, items whose final section differs from the
expected mapping, and prints a mismatch count per outlet.

This script uses the network. It is kept out of the offline test suite.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEEDS_PATH = ROOT / "feeds.json"
DEFAULT_SAMPLE = 20


def _load_collector():
    spec = importlib.util.spec_from_file_location("breadth_collector_audit", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


collector = _load_collector()


def _priority() -> dict[str, int]:
    return {name: index for index, (name, _phrases) in enumerate(collector._SECTION_RULES)}


def _is_afr_link(link: str | None) -> bool:
    return collector._domain_matches(link or "", "afr.com")


def expected_section(categories: list[str], link: str | None) -> str:
    """Expected section from the raw categories and URL.

    An opinion path segment wins. AFR's feed only tags four sections, so an
    AFR link uses its URL path fallback; if the path gives no evidence the
    expected section is empty (and the audit says so). Otherwise feed
    categories are checked and the highest-priority section wins; generic
    News tags are used only when no specific category matches. Without a
    matching category the URL decides, and News is the fallback. This is the
    documented mapping order, written separately from the extractor so a
    disagreement shows up in the audit.
    """
    link = link or ""
    if collector._url_opinion_segment(link):
        return "Opinion"
    if _is_afr_link(link):
        afr_section, _afr_raw = collector._afr_url_section(link)
        return afr_section or ""
    priority = _priority()
    claims: list[str] = []
    for category in categories:
        mapped = collector.canonical_section_hierarchical(category)
        if mapped:
            claims.append(mapped)
    specific = [name for name in claims if name != "News"]
    if specific:
        return min(specific, key=lambda name: priority.get(name, len(priority)))
    if claims:
        return "News"
    hint_section, _hint_raw = collector._url_section_hint(link)
    return hint_section or "News"


def is_misfiled(categories: list[str], link: str | None, final_section: str) -> bool:
    """True when the final section differs from the expected section."""
    return expected_section(categories, link) != final_section


def sample_items(items: list[ET.Element], size: int = DEFAULT_SAMPLE) -> list[ET.Element]:
    return list(items[: max(0, size)])


def raw_categories(item: ET.Element) -> list[str]:
    categories = [collector.clean_text(category.text) for category in item.findall("category")]
    return [category for category in categories if category]


def _bing_target(item: ET.Element) -> str:
    link = (item.findtext("link") or "").strip()
    try:
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
    except ValueError:
        return ""
    return (query.get("url") or [""])[0]


def drop_reason(item: ET.Element, feed: dict, feed_type: str) -> str:
    title = collector.clean_text(item.findtext("title"))
    if not title:
        return "empty title"
    if feed_type == "google-news":
        return "Google News redirect item (not a raw publisher link)"
    raw_link = (item.findtext("link") or "").strip()
    target = _bing_target(item) if feed_type == "bing" else raw_link
    if feed_type == "bing":
        if not target:
            return "Bing item has no target URL"
        if not collector._domain_matches(target, feed.get("domain", "")):
            return "Bing item points at another domain"
    if not collector.canonical_link(target):
        return "missing or unsafe link"
    return "extractor returned no article"


def audit_item(item: ET.Element, feed: dict, page_fn=None) -> dict:
    feed_type = feed.get("type", "direct")
    title = collector.clean_text(item.findtext("title"))
    categories = raw_categories(item)
    article = collector.make_article(item, feed, feed_type)
    if article is None:
        link = _bing_target(item) if feed_type == "bing" else (item.findtext("link") or "").strip()
        return {
            "outlet": feed.get("outlet"),
            "title": title,
            "categories": categories,
            "link": link,
            "raw": "categories: " + " / ".join(categories) if categories else "URL: " + (urllib.parse.urlsplit(link).path or link),
            "final": "DROPPED",
            "status": "drop",
            "reason": drop_reason(item, feed, feed_type),
            "expected": expected_section(categories, link),
        }
    final_section = article["section"]
    final_raw = article.get("sectionRaw") or ""
    final_source = article.get("sectionSource") or ""
    if (
        page_fn
        and feed.get("outlet") in collector.PAGE_SECTION_OUTLETS
        and final_source != "page"
        and final_raw.lower() in ("", "news")
    ):
        page_raw = collector.clean_text(page_fn(article["link"]))[:80]
        if page_raw:
            final_section = collector.canonical_section_hierarchical(page_raw) or "News"
            final_raw = page_raw
            final_source = "page"
    expected_categories = categories + ([final_raw] if final_source == "page" else [])
    expected = expected_section(expected_categories, article["link"])
    mismatch = final_section != expected
    if categories:
        raw_display = "categories: " + " / ".join(categories)
    else:
        raw_display = "URL: " + (urllib.parse.urlsplit(article["link"]).path or article["link"])
    return {
        "outlet": feed.get("outlet"),
        "title": title,
        "categories": categories,
        "link": article["link"],
        "raw": raw_display,
        "final": final_section,
        "finalRaw": final_raw,
        "finalSource": final_source,
        "expected": expected,
        "status": "mismatch" if mismatch else "ok",
    }


def audit_rows(feed: dict, items: list[ET.Element], size: int = DEFAULT_SAMPLE, page_fn=None) -> list[dict]:
    return [audit_item(item, feed, page_fn=page_fn) for item in sample_items(items, size)]


def summarize_audit(rows: list[dict]) -> dict:
    return {
        "sample": len(rows),
        "drops": sum(1 for row in rows if row["status"] == "drop"),
        "mismatches": sum(1 for row in rows if row["status"] == "mismatch"),
        "ok": sum(1 for row in rows if row["status"] == "ok"),
        "empty": sum(1 for row in rows if row["status"] != "drop" and not row.get("final")),
    }


def print_outlet_rows(feed: dict, raw_count: int, rows: list[dict]) -> None:
    name = feed.get("name") or feed.get("outlet")
    print(f"== {name} ({feed.get('outlet')}, {feed.get('type', 'direct')}) raw={raw_count} sample={len(rows)}")
    for row in rows:
        title = (row.get("title") or "")[:64]
        if row["status"] == "drop":
            print(f"  DROP     | {row['raw']} | final=DROPPED | reason={row['reason']} | {title} | {row['link'][:90]}")
        else:
            flag = "MISMATCH" if row["status"] == "mismatch" else "ok      "
            extra = f" | expected={row['expected']}" if row["status"] == "mismatch" else ""
            if row.get("final"):
                final_text = f"final={row['final']} ({row['finalSource']})"
            else:
                final_text = "final=EMPTY (no URL path evidence)"
            print(f"  {flag} | {row['raw']} | {final_text}{extra} | {title}")
    counts = summarize_audit(rows)
    print(
        f"  -- {name}: sample={counts['sample']} ok={counts['ok']} drops={counts['drops']} "
        f"mismatches={counts['mismatches']} empty={counts['empty']}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Breadth section extraction against raw feeds.")
    parser.add_argument("--sample", type=int, default=DEFAULT_SAMPLE, help="raw items sampled per outlet (default 20)")
    parser.add_argument("--json", dest="json_path", help="optional path for a JSON report")
    args = parser.parse_args(argv)

    feeds = json.loads(FEEDS_PATH.read_text(encoding="utf-8")).get("feeds", [])
    page_cache: dict[str, str] = {}

    def cached_page_section(url: str) -> str:
        if url not in page_cache:
            page_cache[url] = collector.fetch_page_section(url)
            time.sleep(0.1)
        return page_cache[url]

    report: list[dict] = []
    print(f"Section audit: up to {args.sample} raw items per outlet (live feeds)")
    for feed in feeds:
        name = feed.get("name") or feed.get("outlet")
        try:
            items = collector.parse_xml_items(collector.fetch(feed["url"]))
        except Exception as exc:  # noqa: BLE001 - keep auditing other outlets
            print(f"== {name} ({feed.get('outlet')}) FETCH ERROR: {type(exc).__name__}: {exc}")
            report.append({"outlet": feed.get("outlet"), "name": name, "error": f"{type(exc).__name__}: {exc}", "rows": [], "summary": {"sample": 0, "drops": 0, "mismatches": 0, "ok": 0, "empty": 0}, "rawCount": 0})
            continue
        rows = audit_rows(feed, items, size=args.sample, page_fn=cached_page_section)
        print_outlet_rows(feed, len(items), rows)
        report.append({
            "outlet": feed.get("outlet"),
            "name": name,
            "rawCount": len(items),
            "rows": rows,
            "summary": summarize_audit(rows),
        })
        time.sleep(0.2)

    print("Mismatch count per outlet:")
    total_drops = 0
    total_mismatches = 0
    total_empty = 0
    for entry in report:
        summary = entry["summary"]
        total_drops += summary["drops"]
        total_mismatches += summary["mismatches"]
        total_empty += summary.get("empty", 0)
        print(
            f"  {entry['name']}: sample={summary['sample']} drops={summary['drops']} "
            f"mismatches={summary['mismatches']} empty={summary.get('empty', 0)}"
        )
    print(f"Total: drops={total_drops} mismatches={total_mismatches} empty={total_empty}")

    if args.json_path:
        Path(args.json_path).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Report written to {args.json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
