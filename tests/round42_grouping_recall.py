#!/usr/bin/env python3
"""Reproduce the Round 42 seeded grouping-recall sample.

Measurement only; this does not change merge rules.
"""
from __future__ import annotations

import argparse
import json
import random
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
SEED = 4242
SAMPLE_SIZE = 100

MATCHES = {
    "s_4896c5b2e892": ["s_6c2db4f0d05d", "s_b306fee29c54", "s_f9845334baa1"],
    "s_563b45cac0a9": ["s_40a5ac4dc9b3"],
    "s_e2c88e8a9119": ["s_fdb0b1be2764", "s_32d35d6b379c"],
    "s_9b517ef530e3": ["s_1145a583d33b"],
    "s_20d5f3673706": ["s_cd81e9392344", "s_0e232628c87f"],
    "s_cbbb137b0db4": ["s_3a0374733d9e"],
    "s_62e9ea31ac25": ["s_a4ac0274aecd", "s_864a5e3314ac"],
    "s_67cf9450e5cd": ["s_64e8cbf9ab1f"],
    "s_45fa2ccb83a8": ["s_003542e5f19c"],
    "s_ac7c926bf0db": ["s_f6f956b9bb5d", "s_ef2aebdfe5eb", "s_af9a0b3aa34c", "s_fecf90cdc0ce"],
    "s_f6f956b9bb5d": ["s_ac7c926bf0db", "s_ef2aebdfe5eb", "s_af9a0b3aa34c", "s_fecf90cdc0ce"],
}


def load_deployed(url: str | None) -> list[dict]:
    if url:
        base = url.rstrip("/") + "/"
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as resp:
            index = json.load(resp)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as resp:
                doc = json.load(resp)
            stories.extend(doc.get("stories") or [])
        return stories
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(doc.get("stories") or [])
    return stories


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    stories = load_deployed(args.deployed_url)
    single = sorted([s for s in stories if int(s.get("outletCount") or 0) == 1], key=lambda s: str(s.get("id")))
    sampled = random.Random(SEED).sample(single, SAMPLE_SIZE)
    sample_ids = {str(s["id"]) for s in sampled}
    by_id = {str(s["id"]): s for s in stories}
    print(f"POPULATION={len(single)} SEED={SEED} SAMPLE={len(sampled)} MATCHED={len(MATCHES)} RATIO={len(MATCHES)/len(sampled):.2f}")
    for sid in sorted(MATCHES):
        if sid not in sample_ids:
            raise SystemExit(f"FAIL: matched story {sid} is not in the seeded sample")
        day = str(by_id[sid].get("published") or "")[:10]
        for other in MATCHES[sid]:
            if other not in by_id:
                raise SystemExit(f"FAIL: counterpart {other} missing")
            if str(by_id[other].get("published") or "")[:10] != day:
                raise SystemExit(f"FAIL: {sid} and {other} are not same-day")
        print(f"MATCH {sid} -> {','.join(MATCHES[sid])} [{day}]")
    print("SAMPLE_IDS " + " ".join(sorted(sample_ids)))


if __name__ == "__main__":
    main()
