#!/usr/bin/env python3
"""Run every Stage 1 check gate with one command.

Prints PASS or FAIL for each gate and a final summary line. Exits non-zero
when any gate fails. Uses the Python standard library only.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

GATES = [
    ("Offline suite", [sys.executable, "tests/adversarial_check.py"]),
    ("Data validation", [sys.executable, "collector/collect.py", "--validate-data"]),
    ("Health", [sys.executable, "collector/collect.py", "--check-health"]),
    ("Section audit", [sys.executable, "tests/section_audit.py", "--sample", "20"]),
    ("Link checks", [sys.executable, "tests/link_check.py", "--sample", "60"]),
    ("Duplicate audit", [sys.executable, "tests/duplicate_audit.py"]),
    ("Internal links", [sys.executable, "tests/internal_link_check.py"]),
    ("README checks", None),
    ("Stage 2 grouping", [sys.executable, "tests/stage2_check.py"]),
]

README_REQUIRED = [
    "more than 20%",
    "all bad",
    "rejected by data checks",
    "--validate-data",
    "--check-health",
    "480",
    "concurrency",
    "retry",
    "unchecked",
    "step summary",
    "Google News",
    "Bing",
    "--force-fallback",
    "every saved story",
    "JavaScript",
    "stage1-r6",
    "permissions",
    "bash -n",
    "major version",
    "320",
    "844",
    "390",
    "Broken link removed:",
    "404 or 410",
    "60 seconds",
    "2 hours",
    "GOOGLE_DECODE_WORKERS = 2",
    "403",
    "429",
    "refusal",
    "39 seconds",
    "17 seconds",
    "71 seconds",
    "25 seconds",
    "15 or more",
    "under **15**",
    "sourceNote",
    "console.warn",
    "deterministic",
    "1,577,725",
    "2,368,788",
    "1 MB guard",
    "Content-Security-Policy",
    "strict-origin-when-cross-origin",
    "noopener noreferrer",
    "third-party requests",
    "reduced motion",
    "Today",
    "Yesterday",
    "duplicate_audit.py",
    "500 KB",
    "500,000",
    "index.json",
    "Load older",
    "runs.json",
    "last 20 runs",
    "8,192",
    "Retry-After",
    "no HTTP 429",
    "14-day",
    "cached old index",
    "every outlet has",
    "main feed failed",
    "monthly",
    # Round 9
    "stage1_check.py",
    "loading note",
    "in loaded stories",
    "whole-dataset",
    "same-title follow-up",
    "more than one day",
    "summaries differ",
    "Data quality",
    "oldest story",
    "default-section",
    "quiet run",
    "status differs",
    "Search",
    "3000",
    # Round 10
    "duplicate-same-day-same-title",
    "--repair-same-day",
    "backup429",
    "backup429Day",
    "The Google backup for this outlet was busy on",
    "Round 10",
    "700",
    "3,873",
    "499,702",
    "59,992",
    "23.56",
    "5,413.4",
    "790.9",
    "923.6",
    "STAGE 1 CHECK: PASS - 8 of 8 gates passed",
    # Stage 2
    "Stage 2",
    "GENERIC_NEWS_WORDS",
    "COMMON_TITLE_STARTERS",
    "BROAD_ANCHOR_NAMES",
    "docs/data/outlets.json",
    "stage2-hand-check.md",
    "tests/stage2_check.py",
    "tests/stage2_fixture.json",
    "tests/stage2_answer_key.json",
    "STAGE 1 CHECK: PASS - 9 of 9 gates passed",
]


def check_readme(root: Path = ROOT) -> tuple[bool, str]:
    """Check that README.md still covers every round's main rules and numbers."""
    try:
        text = (Path(root) / "README.md").read_text(encoding="utf-8")
    except OSError as exc:
        return False, f"README could not be read: {exc}"
    missing = [phrase for phrase in README_REQUIRED if phrase not in text]
    return (not missing, "missing: " + ", ".join(missing[:12]) if missing else "README covers rounds 5-10 and Stage 2")


def run_command(command: list[str]) -> tuple[bool, str, str]:
    try:
        proc = subprocess.run(
            command,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=900,
        )
    except subprocess.TimeoutExpired:
        return False, "", "command timed out after 900 seconds"
    except OSError as exc:
        return False, "", f"command could not start: {exc}"
    return proc.returncode == 0, proc.stdout or "", proc.stderr or ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run all Stage 1 checks.")
    parser.add_argument("--verbose", action="store_true", help="print command output for passing gates too")
    args = parser.parse_args(argv)

    passed = 0
    total = len(GATES)
    failed_names: list[str] = []
    for label, command in GATES:
        if command is None:
            ok, detail = check_readme()
            stdout = ""
            stderr = "" if ok else detail
        else:
            ok, stdout, stderr = run_command(command)
            detail = ""
        if ok:
            passed += 1
            print(f"PASS  {label}")
            if label == "Duplicate audit":
                for line in stderr.splitlines():
                    if line.strip().startswith(("INFO:", "REJECT:")):
                        print(f"      {line.strip()}")
            if label == "Stage 2 grouping":
                for line in stdout.splitlines():
                    if line.startswith("STAGE 2 CHECK:"):
                        print(f"      {line}")
            if args.verbose:
                for line in (stdout + ("\n" + stderr if stderr else "")).splitlines():
                    print(f"      {line}")
        else:
            failed_names.append(label)
            print(f"FAIL  {label}")
            if label == "README checks":
                print(f"      {detail}")
            if label == "Duplicate audit":
                info_lines = [line.strip() for line in stderr.splitlines() if line.strip().startswith(("INFO:", "REJECT:"))]
                try:
                    report = json.loads(stdout)
                except (ValueError, TypeError):
                    report = None
                if isinstance(report, dict):
                    print(
                        "      articles={total} urlDuplicateGroups={url} titleDuplicateGroups={dup} "
                        "followUpGroups={follow} nearTitlePairs={near}".format(
                            total=report.get("totalArticles"),
                            url=report.get("withinOutletUrlDuplicateGroups"),
                            dup=report.get("withinOutletTitleDuplicateGroups"),
                            follow=report.get("withinOutletTitleFollowUpGroups"),
                            near=report.get("withinOutletNearTitlePairs"),
                        )
                    )
                    for group in report.get("samples", {}).get("titleDuplicates", []):
                        print(
                            "      violation: {outlet} | {title} | {count} stories | dates {dates} | "
                            "spanDays {span} | summariesDiffer {differ} | reason: {reason}".format(
                                outlet=group.get("outlet"), title=group.get("title"), count=group.get("count"),
                                dates=", ".join(group.get("dates", [])), span=group.get("spanDays"),
                                differ=group.get("summariesDiffer"), reason=group.get("reason"),
                            )
                        )
                    for line in info_lines:
                        print(f"      {line}")
                    output = ""
                else:
                    output = (stdout + "\n" + stderr).strip()
            else:
                output = (stdout + "\n" + stderr).strip()
            if output:
                lines = output.splitlines()
                shown = lines[-60:]
                for line in shown:
                    print(f"      {line}")
        sys.stdout.flush()

    if failed_names:
        print(f"STAGE 1 CHECK: FAIL - {len(failed_names)} of {total} gates failed: {', '.join(failed_names)}")
        return 1
    print(f"STAGE 1 CHECK: PASS - {passed} of {total} gates passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
