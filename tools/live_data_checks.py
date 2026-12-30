#!/usr/bin/env python3
"""Run the live collected-data checks and compare their numbers to a baseline.

Live-data checks read docs/data/ and the deployed site. New news moves their
numbers every day. This runner prints every check and its numbers, writes a
Markdown table to GITHUB_STEP_SUMMARY, and fails only when a result is worse
than tests/live_data_baseline.json. Two checks stay hard failures and ignore
the baseline: a card with no facts at all (Round 29 empty cards) and a card
whose facts have no source (Round 26 fact support truth).

Use --record only after reviewing an intentional baseline change.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "tests" / "live_data_baseline.json"
DEPLOYED_URL = "https://rommel-exe.github.io/breadth/"

# Two hard-failure checks. These are always bugs, so they ignore the baseline.
HARD_CHECKS = {
    "round29_empty_cards": "a card with no facts at all",
    "round26_fact_support_truth": "a card whose facts have no source",
}

CHECKS: list[dict] = [
    {"key": "round24_empty_cards", "title": "Round 24 empty cards and headline-only badges", "cmd": ["tests/round24_empty_cards_check.py"]},
    {"key": "round24_fact_distinctness", "title": "Round 24 fact distinctness, sentence shape and freshness", "cmd": ["tests/round24_fact_distinctness.py"]},
    {"key": "round24_headline_backing", "title": "Round 24 headline backing", "cmd": ["tests/round24_headline_backing.py"]},
    {"key": "round24_section", "title": "Round 24 section majority", "cmd": ["tests/round24_section_check.py"]},
    {"key": "round25_no_data_rewind", "title": "Round 25 data rewind guard", "cmd": ["tests/round25_no_data_rewind.py"]},
    {"key": "round25_progression", "title": "Round 25 story progression", "cmd": ["tests/round25_progression_check.py"]},
    {"key": "round25_section", "title": "Round 25 section majority", "cmd": ["tests/round25_section_check.py"]},
    {"key": "round25_text_lint", "title": "Round 25 text lint and fact freshness", "cmd": ["tests/round25_text_lint.py"]},
    {"key": "round25_zero_fact_state", "title": "Round 25 zero-fact and headline-only state", "cmd": ["tests/round25_zero_fact_state.py"]},
    {"key": "round26_duplicate_event", "title": "Round 26 duplicate event check", "cmd": ["tests/round26_duplicate_event_check.py"]},
    {"key": "round26_fact_support_truth", "title": "Round 26 fact support truth by distinct report", "cmd": ["tests/round26_fact_support_truth.py"]},
    {"key": "round27_empty_snippet_support", "title": "Round 27 empty-snippet support exclusion", "cmd": ["tests/round27_empty_snippet_support.py"]},
    {"key": "round27_fact_shape", "title": "Round 27 fact shape and freshness", "cmd": ["tests/round27_fact_shape.py"]},
    {"key": "round27_snippet_topic", "title": "Round 27 snippet topic and headline-only flags", "cmd": ["tests/round27_snippet_topic.py"]},
    {"key": "round28_fact_originality", "title": "Round 28 fact originality (Round 36 quote rule)", "cmd": ["tests/round28_fact_originality.py"]},
    {"key": "round28_copy_support", "title": "Round 28 copy support by distinct report", "cmd": ["tests/round28_copy_support.py"]},
    {"key": "round28_section_majority", "title": "Round 28 section majority and written tie order", "cmd": ["tests/round28_section_majority.py"]},
    {"key": "round29_holdout_facts", "title": "Round 29 hold-out fact writer", "cmd": ["tests/round29_holdout_facts.py"]},
    {"key": "round29_report_coverage", "title": "Round 29 report coverage and half support", "cmd": ["tests/round29_report_coverage.py"]},
    {"key": "round29_empty_cards", "title": "Round 29 empty cards filled", "cmd": ["tests/round29_empty_cards.py"]},
    {"key": "round30_fact_grammar", "title": "Round 30 fact grammar gate", "cmd": ["tests/round30_fact_grammar.py"]},
    {"key": "round30_live_rewind", "title": "Round 30 live rewind gate", "cmd": ["tests/round30_live_rewind.py"]},
    {"key": "round35_stability", "title": "Round 35 two-run stability", "cmd": ["tests/round35_stability.py"]},
    {"key": "round36_verbatim_lines", "title": "Round 36 verbatim quoted lines", "cmd": ["tests/round36_verbatim_lines.py"]},
    {"key": "round37_shared_lines", "title": "Round 37 shared lines verbatim in two owner groups", "cmd": ["tests/round37_shared_lines.py"]},
    {"key": "round43_agreement_elements", "title": "Round 43 chip self-sufficiency gate and deployed DOM render check", "cmd": ["tests/round43_agreement_elements.py", "--deployed-url", DEPLOYED_URL]},
    {"key": "round44_cross_outlet_merge", "title": "Round 44 article-keyed cross-outlet merge-rule precision check", "cmd": ["tests/round44_cross_outlet_merge.py", "--deployed-url", DEPLOYED_URL]},
    {"key": "round45_agreement_fixes", "title": "Round 45 blocked audit, chip subject, clean proof line and ceiling gate", "cmd": ["tests/round45_agreement_fixes.py", "--deployed-url", DEPLOYED_URL]},
    {"key": "round45_holdout_independent", "title": "Round 45 independent hold-out rebuild from raw article text", "cmd": ["tests/round45_holdout_independent.py", "--deployed-url", DEPLOYED_URL]},
    {"key": "round45_merge_candidates", "title": "Round 45 three merge candidate keys and shipped key-a check", "cmd": ["tests/round45_merge_candidates.py", "--deployed-url", DEPLOYED_URL]},
]

SKIP_KEYS = {"updated", "id", "story", "seed", "sampleIds", "element", "outlet", "groups"}

MAX_KEYS = {
    "exit_code",
    "failures",
    "silent_losses",
    "split_groups",
    "generic_pairs",
    "duplicate_cards",
    "r45_keya_false",
    "r45_keyb_false",
    "r45_keyc_false",
}
MIN_KEYS = {
    "precision",
    "ratio",
    "r45_keya_precision",
    "r45_keyc_precision",
}


def metric_value(raw: str):
    value = float(raw)
    return int(value) if value.is_integer() else value


def extract_metrics(output: str) -> dict:
    text = output
    lines = text.splitlines()
    metrics: dict = {}

    failure_patterns = [
        r"FAILED \((\d+) of \d+",
        r"FAILED \((\d+) (?:failures?|findings|errors?)\)",
        r"Round 43 chip gate FAILED: (\d+) failures",
        r"Round 45 merge candidate gate FAILED: (\d+) errors",
    ]
    failures = None
    for pattern in failure_patterns:
        match = re.search(pattern, text)
        if match:
            failures = int(match.group(1))
            break
    fail_lines = sum(1 for line in lines if line.startswith("FAIL "))
    metrics["failures"] = failures if failures is not None else fail_lines

    for match in re.finditer(
        r"(?<![A-Za-z0-9_])([A-Za-z][A-Za-z0-9_]*)=(-?\d+(?:\.\d+)?)(?![A-Za-z0-9_])",
        text,
    ):
        key = match.group(1)
        if key in SKIP_KEYS:
            continue
        metrics[key] = metric_value(match.group(2))

    for match in re.finditer(r"^R45_(KEY[ABC])_(PROPOSED|TRUE|FALSE|PRECISION|RECALL_GAIN) (\d+(?:\.\d+)?)", text, re.M):
        key = f"r45_{match.group(1).lower()}_{match.group(2).lower()}"
        metrics[key] = metric_value(match.group(3))

    for match in re.finditer(r"^R45_([A-Z0-9_]+) (-?\d+(?:\.\d+)?)$", text, re.M):
        key = f"r45_{match.group(1).lower()}"
        metrics.setdefault(key, metric_value(match.group(2)))

    phrase_patterns = [
        (r"(\d+) checks", "checks"),
        (r"(\d+) clean cards", "clean_cards"),
        (r"(\d+) clean hold-out cards", "holdout_cards"),
        (r"(\d+) with 2\+ details", "holdout_two_details"),
        (r"(\d+) broken lines", "broken_lines"),
        (r"(\d+) shared facts", "shared_facts"),
        (r"(\d+) outlet snippets", "outlet_snippets"),
        (r"(\d+) flags reviewed", "flags_reviewed"),
        (r"(\d+) empty-snippet rows", "empty_snippet_rows"),
        (r"duplicate-copy cards=(\d+)", "duplicate_copy_cards"),
        (r"(\d+) of (\d+) audited empty cards", "audited_empty_pair"),
    ]
    for pattern, key in phrase_patterns:
        matches = re.findall(pattern, text)
        if not matches:
            continue
        if key == "audited_empty_pair":
            filled, total = matches[0]
            metrics["filled_audited"] = int(filled)
            metrics["audited_empty"] = int(total)
        else:
            metrics[key] = max(int(value) for value in matches)

    return metrics


def direction_for(key: str) -> str:
    if key in MAX_KEYS:
        return "max"
    if key in MIN_KEYS:
        return "min"
    return "info"


def hard_reason(check_key: str) -> str | None:
    return HARD_CHECKS.get(check_key)


def run_check(check: dict) -> tuple[int, str]:
    command = [sys.executable, *check["cmd"]]
    proc = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=900,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    output = proc.stdout or ""
    if proc.stderr:
        output += ("\n" if output and not output.endswith("\n") else "") + proc.stderr
    return proc.returncode, output


def evaluate(check_key: str, baseline_entry: dict | None, exit_code: int, metrics: dict) -> list[str]:
    problems: list[str] = []
    reason = hard_reason(check_key)
    if reason:
        failures = int(metrics.get("failures") or 0)
        if exit_code != 0 or failures:
            problems.append(f"HARD FAILURE ({reason}): exit={exit_code} failures={failures}")
        return problems
    if baseline_entry is None:
        return ["no recorded baseline entry"]
    for key, spec in baseline_entry.get("metrics", {}).items():
        direction = spec.get("direction", "info")
        base = spec.get("baseline")
        if key == "exit_code":
            if exit_code > int(base):
                problems.append(f"exit_code {exit_code} > baseline {base}")
            continue
        if direction == "info":
            continue
        if key not in metrics:
            problems.append(f"metric {key} is missing (baseline {base})")
            continue
        current = metrics[key]
        if direction == "max" and current > base:
            problems.append(f"{key} {current} > baseline {base} (worse)")
        elif direction == "min" and current < base:
            problems.append(f"{key} {current} < baseline {base} (worse)")
    baseline_failures = int((baseline_entry.get("metrics", {}).get("failures") or {}).get("baseline") or 0)
    current_failures = int(metrics.get("failures") or 0)
    if baseline_failures > 0 and current_failures == 0 and exit_code != 0:
        problems.append("nonzero exit without expected failure count")
    return problems


def format_numbers(metrics: dict) -> str:
    preferred = [
        "exit_code", "failures", "checks", "clean", "clean_cards", "cardsOne", "cardsTwo",
        "holdoutClean", "independentAgreement", "ratio", "precision", "r45_keya_precision",
        "r45_keyc_precision", "silent_losses", "split_groups", "generic_pairs",
        "linkedHighlights", "chips",
    ]
    parts: list[str] = []
    used: set[str] = set()
    for key in preferred:
        if key in metrics:
            parts.append(f"{key}={metrics[key]}")
            used.add(key)
    for key in sorted(metrics):
        if key in used or key in {"exit_code"}:
            continue
        if key.startswith("r45_") and key.endswith(("_name", "_eligible")):
            continue
        if len(parts) >= 14:
            break
        parts.append(f"{key}={metrics[key]}")
    return ", ".join(parts)


def write_summary(rows: list[dict], baseline_doc: dict | None, failed: bool) -> None:
    lines = [
        "## Live collected data checks",
        "",
        "These checks read live `docs/data/` output and the deployed site. "
        "They print numbers and fail only when a result is worse than the recorded baseline. "
        "Round 26 fact support truth and Round 29 empty cards are always hard failures.",
        "",
    ]
    comment = (baseline_doc or {}).get("_comment")
    if comment:
        lines += [f"Baseline: {comment}", ""]
    lines += [
        "| # | Check | Exit | Verdict | Numbers |",
        "|---:|---|---:|---|---|",
    ]
    for row in rows:
        verdict = "PASS" if row["ok"] else "FAIL"
        detail = "; ".join(row["problems"])
        numbers = row["numbers"].replace("|", "\\|")
        lines.append(
            f"| {row['index']} | {row['title']} | {row['exit_code']} | {verdict} {detail} | {numbers} |"
        )
    lines += ["", f"Overall live-data result: {'FAILED' if failed else 'PASSED'}."]
    summary = "\n".join(lines) + "\n"
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as handle:
            handle.write(summary)
    print("\n" + summary)


def record_baseline(results: list[dict]) -> None:
    baseline_path = ROOT / "docs" / "data" / "index.json"
    index = json.loads(baseline_path.read_text(encoding="utf-8"))
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    checks = {}
    for result in results:
        check = result["check"]
        metrics = result["metrics"]
        checks[check["key"]] = {
            "title": check["title"],
            "hard_failure": hard_reason(check["key"]),
            "metrics": {
                key: {"baseline": value, "direction": direction_for(key)}
                for key, value in sorted(metrics.items())
                if direction_for(key) != "info"
            },
        }
    doc = {
        "_comment": (
            "Live-data baseline recorded on 2026-12-30 from local runs of every live-data check "
            f"against docs/data at commit {commit} (index updated {index.get('updated')}, "
            f"total={index.get('total')}, storyCount={index.get('storyCount')}) and the deployed site "
            f"{DEPLOYED_URL} (same updated timestamp). direction=max fails when the number rises above "
            "baseline; direction=min fails when it falls below baseline. Only threshold metrics are stored; "
            "all numbers are still printed and shown in the summary. Round 26 fact support truth and Round 29 empty cards are hard failures and "
            "never use this baseline. Re-record only after reviewing an intentional change."
        ),
        "recorded_at": "2026-12-30",
        "source": {
            "commit": commit,
            "data_updated": index.get("updated"),
            "total": index.get("total"),
            "storyCount": index.get("storyCount"),
            "deployed_url": DEPLOYED_URL,
        },
        "checks": checks,
    }
    BASELINE.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Recorded baseline for {len(checks)} checks in {BASELINE.relative_to(ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true", help="record current numbers as the baseline")
    parser.add_argument("--only", help="run only one check key (used for a quick local test)")
    args = parser.parse_args()

    baseline_doc = None
    if not args.record and BASELINE.exists():
        baseline_doc = json.loads(BASELINE.read_text(encoding="utf-8"))
    baseline_checks = (baseline_doc or {}).get("checks", {})

    selected = [c for c in CHECKS if not args.only or c["key"] == args.only]
    if not selected:
        print(f"Unknown check key: {args.only}", file=sys.stderr)
        return 2

    results = []
    for index, check in enumerate(selected, start=1):
        print(f"\n===== LIVE CHECK {index}/{len(selected)}: {check['title']} ({check['key']}) =====", flush=True)
        exit_code, output = run_check(check)
        print(output.rstrip(), flush=True)
        metrics = extract_metrics(output)
        metrics["exit_code"] = exit_code
        baseline_entry = baseline_checks.get(check["key"])
        problems = evaluate(check["key"], baseline_entry, exit_code, metrics)
        ok = not problems
        print(
            f"----- RESULT {'PASS' if ok else 'FAIL'}: exit={exit_code} numbers: {format_numbers(metrics)} "
            f"-----",
            flush=True,
        )
        if problems:
            for problem in problems:
                print(f"  REGRESSION: {problem}", flush=True)
        results.append({
            "index": index,
            "key": check["key"],
            "title": check["title"],
            "check": check,
            "exit_code": exit_code,
            "metrics": metrics,
            "problems": problems,
            "ok": ok,
            "numbers": format_numbers(metrics),
        })

    if args.record:
        record_baseline(results)
        return 0

    failed = any(not row["ok"] for row in results)
    write_summary(results, baseline_doc, failed)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
