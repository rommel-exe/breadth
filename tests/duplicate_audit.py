#!/usr/bin/env python3
"""Audit saved stories for duplicates inside one outlet.

This is a read-only report. It does not merge or edit any story, and it keeps
stories from different outlets separate on purpose.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import urllib.parse
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "docs" / "data"
DATA_PATH = DATA_DIR / "index.json"
LEGACY_DATA_PATH = DATA_DIR / "articles.json"

# One shared rule lives in the collector so index quality and this audit agree.
_collector_spec = importlib.util.spec_from_file_location(
    "breadth_collect_shared_duplicate_rule", ROOT / "collector" / "collect.py"
)
_collector = importlib.util.module_from_spec(_collector_spec)
_collector_spec.loader.exec_module(_collector)
normalize_url = _collector.duplicate_normalize_url
normalize_title = _collector.duplicate_normalize_title
normalize_summary = _collector.duplicate_normalize_summary
evaluate_title_group = _collector.evaluate_same_title_group
TRACKING_PARAMS = _collector._DUPLICATE_TRACKING_PARAMS


def load_articles(index_path: Path | None = None) -> list[dict]:
    """Load saved stories from the shard index, newest shards first."""
    target = Path(DATA_PATH if index_path is None else index_path)
    if target.exists():
        data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(data.get("shards"), list):
            articles: list[dict] = []
            for shard in data["shards"]:
                shard_doc = json.loads((target.parent / shard["file"]).read_text(encoding="utf-8"))
                articles.extend(shard_doc.get("articles", []))
            return articles
        return data.get("articles", [])
    return json.loads(LEGACY_DATA_PATH.read_text(encoding="utf-8")).get("articles", [])

TITLE_STOPWORDS = {"the", "a", "an", "and", "of", "to", "in", "on", "for", "at", "with"}


def title_tokens(title: str | None) -> set[str]:
    return {token for token in normalize_title(title).split() if token not in TITLE_STOPWORDS}


def date_span_days(dates: list[str]) -> int:
    parsed: list[date] = []
    for value in dates:
        try:
            parsed.append(date.fromisoformat(str(value)[:10]))
        except ValueError:
            pass
    if len(parsed) < 2:
        return 0
    return (max(parsed) - min(parsed)).days


def series_title_key(title: str | None) -> str:
    """Normalise daily/series labels so day two and day three are not near duplicates."""
    key = normalize_title(title)
    ordinals = r"(one|two|three|four|five|six|seven|eight|nine|ten|\d+)"
    key = re.sub(rf"\b(day|round|stage|part|game|test|leg|match)\s+{ordinals}\b", r"\1 #", key)
    return key


def raw_variant_flags(link: str | None) -> dict[str, bool]:
    text = link or ""
    parsed = urllib.parse.urlsplit(text)
    host = (parsed.hostname or "").lower()
    params = {key.lower() for key, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=False)}
    lower = text.lower()
    return {
        "amp": bool(re.search(r"(?i)(/amp(?:/|$|\.html)|[?&](?:amp|output|outputtype|output_type)=)", text)),
        "tracking": bool(params & TRACKING_PARAMS),
        "mobileHost": host.startswith(("m.", "mobile.", "amp.")),
        "storyVariant": bool(re.search(r"/(?:news-story|article|articles)/", lower)),
    }


def audit_articles(articles: list[dict]) -> dict:
    url_groups: dict[tuple, list[dict]] = defaultdict(list)
    title_groups: dict[tuple, list[dict]] = defaultdict(list)
    by_outlet: dict[str, list[dict]] = defaultdict(list)
    flags = {"amp": 0, "tracking": 0, "mobileHost": 0, "storyVariant": 0}
    for article in articles:
        outlet = article.get("outlet") or ""
        link = article.get("link") or ""
        by_outlet[outlet].append(article)
        url_groups[(outlet, normalize_url(link))].append(article)
        title_groups[(outlet, normalize_title(article.get("title")))].append(article)
        for key, present in raw_variant_flags(link).items():
            if present:
                flags[key] += 1

    url_duplicates = [
        {"outlet": outlet, "key": key, "count": len(group), "links": [item.get("link") for item in group]}
        for (outlet, key), group in url_groups.items()
        if key and len(group) > 1
    ]
    title_duplicates = []
    title_follow_ups = []
    for (outlet, key), group in title_groups.items():
        if not key or len(group) <= 1:
            continue
        dates = sorted({str(item.get("published") or "")[:10] for item in group})
        summaries_differ = len({normalize_summary(item.get("summary")) for item in group}) > 1
        span_days = date_span_days(dates)
        verdict = evaluate_title_group(group)
        allowed = verdict["allowed"]
        reason = verdict["reason"]
        first_pair = verdict["firstPair"] or {}
        record = {
            "outlet": outlet,
            "title": key,
            "count": len(group),
            "dates": dates,
            "spanDays": span_days,
            "summariesDiffer": summaries_differ,
            "linksDiffer": first_pair.get("linksDiffer"),
            "summariesEmpty": first_pair.get("summariesEmpty"),
            "summaryLengths": first_pair.get("summaryLengths"),
            "sameDay": first_pair.get("sameDay"),
            "gapHours": first_pair.get("gapHours"),
            "reason": reason,
            "allowed": allowed,
        }
        if allowed:
            title_follow_ups.append(record)
        else:
            title_duplicates.append(record)
    info_lines = []
    if title_follow_ups:
        info_lines.append(
            f"INFO: allowed same-title follow-up groups: {len(title_follow_ups)} "
            f"({sum(group['count'] for group in title_follow_ups)} stories; different links, summaries empty or under 40 characters, gap over 24 hours)"
        )
        for group in title_follow_ups:
            info_lines.append(
                f"INFO: allowed same-title follow-up: {group['outlet']} | {group['title']} | "
                f"{group['count']} stories | dates {', '.join(group['dates'])} | reason: {group['reason']}"
            )
    reject_lines = []
    for group in title_duplicates:
        reject_lines.append(
            f"REJECT: same-title duplicate: {group['outlet']} | {group['title']} | "
            f"{group['count']} stories | dates {', '.join(group['dates'])} | reason: {group['reason']}"
        )

    near_pairs = []
    for outlet, items in by_outlet.items():
        for index, first in enumerate(items):
            first_tokens = title_tokens(first.get("title"))
            if len(first_tokens) < 4:
                continue
            for second in items[index + 1:]:
                if str(first.get("published") or "")[:10] == str(second.get("published") or "")[:10]:
                    continue
                second_tokens = title_tokens(second.get("title"))
                if not second_tokens:
                    continue
                jaccard = len(first_tokens & second_tokens) / len(first_tokens | second_tokens)
                same_series = series_title_key(first.get("title")) == series_title_key(second.get("title"))
                if jaccard >= 0.8 and normalize_title(first.get("title")) != normalize_title(second.get("title")) and not same_series:
                    diff_tokens = first_tokens.symmetric_difference(second_tokens)
                    if len(diff_tokens) <= 1:
                        info_lines.append(
                            f"INFO: allowed cross-day near-title update: {outlet} | {first.get('title')} | {second.get('title')} | "
                            f"dates {str(first.get('published') or '')[:10]}, {str(second.get('published') or '')[:10]} | reason: one-word headline update on a different day"
                        )
                        continue
                    near_pairs.append({
                        "outlet": outlet,
                        "score": round(jaccard, 3),
                        "titleA": first.get("title"),
                        "titleB": second.get("title"),
                        "dateA": str(first.get("published") or "")[:10],
                        "dateB": str(second.get("published") or "")[:10],
                    })

    cross_outlet_titles: dict[str, set[str]] = defaultdict(set)
    cross_outlet_urls: dict[str, set[str]] = defaultdict(set)
    for article in articles:
        title_key = normalize_title(article.get("title"))
        url_key = normalize_url(article.get("link"))
        if title_key:
            cross_outlet_titles[title_key].add(article.get("outlet") or "")
        if url_key:
            cross_outlet_urls[url_key].add(article.get("outlet") or "")
    cross_title_groups = sum(1 for outlets in cross_outlet_titles.values() if len(outlets) > 1)
    cross_url_groups = sum(1 for outlets in cross_outlet_urls.values() if len(outlets) > 1)

    return {
        "totalArticles": len(articles),
        "outlets": len(by_outlet),
        "withinOutletUrlDuplicateGroups": len(url_duplicates),
        "withinOutletUrlDuplicateArticles": sum(group["count"] for group in url_duplicates),
        "withinOutletTitleDuplicateGroups": len(title_duplicates),
        "withinOutletTitleDuplicateArticles": sum(group["count"] for group in title_duplicates),
        "withinOutletTitleFollowUpGroups": len(title_follow_ups),
        "withinOutletTitleFollowUpArticles": sum(group["count"] for group in title_follow_ups),
        "withinOutletNearTitlePairs": len(near_pairs),
        "infoLines": info_lines,
        "rejectLines": reject_lines,
        "savedUrlVariantFlags": flags,
        "crossOutletTitleGroupsKeptSeparate": cross_title_groups,
        "crossOutletUrlGroupsKeptSeparate": cross_url_groups,
        "samples": {
            "urlDuplicates": url_duplicates[:10],
            "titleDuplicates": title_duplicates[:10],
            "titleFollowUps": title_follow_ups[:20],
            "nearPairs": near_pairs[:10],
        },
    }


def main() -> int:
    report = audit_articles(load_articles())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    for line in report.get("infoLines", []):
        print(line, file=sys.stderr)
    for line in report.get("rejectLines", []):
        print(line, file=sys.stderr)
    has_within_duplicates = (
        report["withinOutletUrlDuplicateGroups"] > 0
        or report["withinOutletTitleDuplicateGroups"] > 0
        or report["withinOutletNearTitlePairs"] > 0
    )
    return 1 if has_within_duplicates else 0


if __name__ == "__main__":
    sys.exit(main())
