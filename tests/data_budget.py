"""Designed data budget for the public docs/data layout.

The collector keeps articles newer than MAX_AGE_DAYS = 14 days and rolls
grouped story shards at SHARD_TARGET_BYTES = 400,000 bytes (hard cap
SHARD_MAX_BYTES = 500,000 bytes).  The numbers below derive the worst case
from that design rule, not from the current measurement.

Measured on the 2026-12-29 live snapshot:
- 3,068 articles over the 14-day retention window -> 219.1 articles/day
  (design current rate rounded up to 220/day)
- average 2,860 bytes/article across shards; worst full-shard average 3,522
  -> design ceiling 3,600 bytes/article
- largest single grouped story JSON 32,571 bytes -> design unit ceiling 40,000
  bytes (the slack a shard can leave below the 400 KB rollover)
- current index 72,194 bytes for 23 shards / 1,836 stories -> design index
  ceiling 300,000 bytes after growth.
"""
from __future__ import annotations

import math

RETENTION_DAYS = 14
CURRENT_DAILY_RATE = 220
DESIGN_RATE_MULTIPLIER = 2
PEAK_DAILY_ARTICLES = CURRENT_DAILY_RATE * DESIGN_RATE_MULTIPLIER  # 440/day
RETENTION_WINDOW_ARTICLES = RETENTION_DAYS * PEAK_DAILY_ARTICLES  # 6,160

MEASURED_AVG_BYTES_PER_ARTICLE = 2860
DESIGN_BYTES_PER_ARTICLE = 3600
WORST_PAYLOAD_BYTES = RETENTION_WINDOW_ARTICLES * DESIGN_BYTES_PER_ARTICLE

SHARD_TARGET_BYTES = 400_000
SHARD_MAX_BYTES = 500_000
MAX_UNIT_BYTES = 40_000
# A full shard must be larger than TARGET - MAX_UNIT before the next unit is
# refused, so this is the smallest full shard the rollover rule can produce.
MIN_FULL_SHARD_BYTES = SHARD_TARGET_BYTES - MAX_UNIT_BYTES  # 360,000
MAX_SHARDS = math.ceil(WORST_PAYLOAD_BYTES / MIN_FULL_SHARD_BYTES)  # 62

INDEX_MAX_BYTES = 300_000
# Derived worst case: every one of MAX_SHARDS shards can sit just under the
# 400 KB rollover target, plus the index ceiling.  No arbitrary extra padding.
TOTAL_MAX_BYTES = MAX_SHARDS * SHARD_TARGET_BYTES + INDEX_MAX_BYTES  # 25,100,000


def gate_failures(shard_sizes, index_size: int) -> list[str]:
    """Return the reasons the current data misses the designed budget."""
    sizes = list(shard_sizes.values()) if isinstance(shard_sizes, dict) else list(shard_sizes)
    failures = []
    if not sizes:
        failures.append("no story shards")
    if any(size > SHARD_MAX_BYTES for size in sizes):
        failures.append(f"a shard is over the {SHARD_MAX_BYTES} byte hard cap")
    if len(sizes) > MAX_SHARDS:
        failures.append(f"{len(sizes)} shards > designed max {MAX_SHARDS}")
    if index_size > INDEX_MAX_BYTES:
        failures.append(f"index {index_size} > designed {INDEX_MAX_BYTES}")
    total = sum(sizes) + index_size
    if total > TOTAL_MAX_BYTES:
        failures.append(f"total {total} > designed budget {TOTAL_MAX_BYTES}")
    return failures


def passes(shard_sizes, index_size: int) -> bool:
    return not gate_failures(shard_sizes, index_size)


def design_summary() -> dict:
    return {
        "retentionDays": RETENTION_DAYS,
        "currentDailyRate": CURRENT_DAILY_RATE,
        "designRateMultiplier": DESIGN_RATE_MULTIPLIER,
        "peakDailyArticles": PEAK_DAILY_ARTICLES,
        "retentionWindowArticles": RETENTION_WINDOW_ARTICLES,
        "designBytesPerArticle": DESIGN_BYTES_PER_ARTICLE,
        "worstPayloadBytes": WORST_PAYLOAD_BYTES,
        "shardTargetBytes": SHARD_TARGET_BYTES,
        "shardHardCapBytes": SHARD_MAX_BYTES,
        "maxUnitBytes": MAX_UNIT_BYTES,
        "minFullShardBytes": MIN_FULL_SHARD_BYTES,
        "maxShards": MAX_SHARDS,
        "indexMaxBytes": INDEX_MAX_BYTES,
        "totalMaxBytes": TOTAL_MAX_BYTES,
    }
