#!/usr/bin/env python3
"""Synthetic growth guard for the docs/data size budget.

Simulates the collector's 400 KB shard rollover over the 14-day retention
window at 2x the current daily rate.  The designed budget must hold at 2x;
a 3x rate must fail, so the guard proves the design limit is real.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import data_budget as B


def simulate(daily_rate: int, days: int = B.RETENTION_DAYS,
             article_bytes: int = B.MEASURED_AVG_BYTES_PER_ARTICLE) -> dict:
    """Pack synthetic article+story units into shards at the 400 KB rollover."""
    total_articles = daily_rate * days
    # Real shard documents carry both the article record and its story record;
    # one unit is one article plus its share of story data.
    payload = "x" * max(1, article_bytes - 180)
    article = {
        "outlet": "smh", "outletName": "The Sydney Morning Herald",
        "title": "Synthetic growth article", "link": "https://example.com/a",
        "published": "2026-12-29T00:00:00Z", "section": "News", "summary": payload,
    }
    story = {
        "id": "s_synthetic_growth", "headline": "Synthetic growth article",
        "published": "2026-12-29T00:00:00Z", "section": "News",
        "articleLinks": ["https://example.com/a"],
    }
    unit_a = len(json.dumps(article, ensure_ascii=False, separators=(",", ":")).encode())
    unit_s = len(json.dumps(story, ensure_ascii=False, separators=(",", ":")).encode())
    unit = unit_a + unit_s + 4  # array commas / document overhead share
    shard_overhead = 240  # month, part, count, storyCount, articleToStory, stories, articles
    shard_sizes = []
    size = shard_overhead
    count = 0
    for _ in range(total_articles):
        if count and size + unit > B.SHARD_TARGET_BYTES:
            shard_sizes.append(size)
            size = shard_overhead
            count = 0
        size += unit
        count += 1
    if count:
        shard_sizes.append(size)
    # Index grows with shard metadata and story ids (~25 bytes per synthetic story).
    index_size = 4000 + len(shard_sizes) * 320 + total_articles * 25
    failures = B.gate_failures(shard_sizes, index_size)
    return {
        "dailyRate": daily_rate, "days": days, "articles": total_articles,
        "shards": len(shard_sizes),
        "shardTotalBytes": sum(shard_sizes),
        "maxShardBytes": max(shard_sizes) if shard_sizes else 0,
        "indexBytes": index_size,
        "totalBytes": sum(shard_sizes) + index_size,
        "failures": failures,
    }


def main() -> int:
    checks = []
    summary = B.design_summary()
    checks.append((
        "budget constants derive from the 14-day retention, 2x current rate and 400 KB rollover",
        summary["retentionDays"] == 14
        and summary["currentDailyRate"] == 220
        and summary["peakDailyArticles"] == 440
        and summary["retentionWindowArticles"] == 6160
        and summary["maxShards"] == 62
        and summary["totalMaxBytes"] == 25_100_000,
        str(summary),
    ))
    at_2x = simulate(B.PEAK_DAILY_ARTICLES)
    checks.append((
        "synthetic 2x current daily rate over 14 days stays inside the designed budget",
        not at_2x["failures"] and at_2x["shards"] <= B.MAX_SHARDS
        and at_2x["totalBytes"] <= B.TOTAL_MAX_BYTES
        and at_2x["maxShardBytes"] <= B.SHARD_TARGET_BYTES,
        str(at_2x),
    ))
    worst_2x = simulate(B.PEAK_DAILY_ARTICLES, article_bytes=B.DESIGN_BYTES_PER_ARTICLE)
    checks.append((
        "synthetic 2x rate at the 3,600 byte design ceiling still stays inside the budget",
        not worst_2x["failures"] and worst_2x["totalBytes"] <= B.TOTAL_MAX_BYTES,
        str(worst_2x),
    ))
    at_3x = simulate(B.PEAK_DAILY_ARTICLES * 3 // 2)
    checks.append((
        "synthetic 3x current daily rate fails the designed budget, so the guard is real",
        bool(at_3x["failures"]),
        str(at_3x),
    ))
    failed = 0
    for name, ok, detail in checks:
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failed += 1
            print("  " + detail)
    print(f"data_budget_growth: {len(checks) - failed}/{len(checks)} passed; 2x={at_2x['totalBytes']} bytes/{at_2x['shards']} shards; budget={B.TOTAL_MAX_BYTES}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
