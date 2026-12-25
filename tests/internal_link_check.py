#!/usr/bin/env python3
"""Check Breadth's own internal site links.

Run from the repo root:
    python tests/internal_link_check.py

This is an offline check. It reads docs/index.html and docs/about.html and
checks every internal href and src: page links (index to About and About to
index), the footer note links (Outlet labels, Sources and update time) and
the Sections anchor, plus the CSS and JS assets. External links are skipped.
Uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import posixpath
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
PAGES = ("index.html", "about.html")
NOTE_FRAGMENTS = ("labels", "sources", "sections")


class PageParser(HTMLParser):
    """Collect ids, anchor hrefs and asset links from one HTML page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.anchors: list[str] = []
        self.assets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        values = {name.lower(): value for name, value in attrs}
        if values.get("id"):
            self.ids.add(values["id"])
        if tag == "a" and values.get("href") is not None:
            self.anchors.append(values["href"] or "")
        elif tag == "link" and values.get("href"):
            self.assets.append(values["href"] or "")
        elif tag == "script" and values.get("src"):
            self.assets.append(values["src"] or "")


def _is_external(href: str) -> bool:
    lowered = href.strip().lower()
    return lowered.startswith(("http://", "https://", "mailto:", "tel:", "data:", "//"))


def _resolve(source_page: str, path: str, fragment: str = "") -> str:
    if path in ("", ".", "./"):
        return source_page if (path == "" and fragment) else "index.html"
    if path.startswith("./"):
        path = path[2:]
    if path.startswith("/"):
        path = path.lstrip("/")
        return posixpath.normpath(path)
    return posixpath.normpath(posixpath.join(posixpath.dirname(source_page), path))


def _load_page(docs_dir: Path, page: str, cache: dict[str, PageParser]) -> PageParser:
    if page not in cache:
        parser = PageParser()
        parser.feed((docs_dir / page).read_text(encoding="utf-8"))
        cache[page] = parser
    return cache[page]


def check_internal_links(docs_dir: Path = DOCS_DIR) -> dict:
    """Return a report of internal links, broken links and category counts."""
    docs_dir = Path(docs_dir)
    cache: dict[str, PageParser] = {}
    checks: list[dict] = []
    skipped_external = 0
    missing_pages: list[str] = []
    for page in PAGES:
        if not (docs_dir / page).exists():
            missing_pages.append(page)
            continue
        parser = _load_page(docs_dir, page, cache)
        for kind, href in [("anchor", value) for value in parser.anchors] + [
            ("asset", value) for value in parser.assets
        ]:
            href = href.strip()
            if not href:
                continue
            if _is_external(href):
                skipped_external += 1
                continue
            split = urlsplit(href)
            if split.scheme or split.netloc:
                skipped_external += 1
                continue
            fragment = split.fragment
            target = _resolve(page, split.path, fragment)
            entry = {
                "source": page,
                "kind": kind,
                "href": href,
                "target": target,
                "fragment": fragment,
                "broken": False,
                "reason": "",
            }
            target_path = docs_dir / target
            if not target_path.is_file():
                entry["broken"] = True
                entry["reason"] = f"missing file {target}"
            elif fragment:
                if target.endswith(".html"):
                    target_parser = _load_page(docs_dir, target, cache)
                    if fragment not in target_parser.ids:
                        entry["broken"] = True
                        entry["reason"] = f"missing id #{fragment} in {target}"
                else:
                    entry["broken"] = True
                    entry["reason"] = f"fragment #{fragment} points to non-page {target}"
            checks.append(entry)
    for page in missing_pages:
        checks.append({
            "source": page,
            "kind": "page",
            "href": page,
            "target": page,
            "fragment": "",
            "broken": True,
            "reason": "missing page",
        })
    broken = [entry for entry in checks if entry["broken"]]
    anchors = [entry for entry in checks if entry["kind"] == "anchor"]
    assets = [entry for entry in checks if entry["kind"] == "asset"]
    index_to_about = [
        entry for entry in anchors if entry["source"] == "index.html" and entry["target"] == "about.html"
    ]
    about_to_index = [
        entry for entry in anchors if entry["source"] == "about.html" and entry["target"] == "index.html"
    ]
    note_links = [entry for entry in anchors if entry["fragment"] in NOTE_FRAGMENTS]

    def summary(items: list[dict]) -> dict:
        return {"checked": len(items), "broken": sum(1 for item in items if item["broken"])}

    return {
        "checked": len(checks),
        "broken": broken,
        "broken_count": len(broken),
        "anchors": summary(anchors),
        "assets": summary(assets),
        "index_to_about": summary(index_to_about),
        "about_to_index": summary(about_to_index),
        "note_links": summary(note_links),
        "skipped_external": skipped_external,
        "checks": checks,
    }


def report_text(report: dict) -> str:
    lines = [
        f"Internal links: {report['checked']} checked across {len(PAGES)} pages "
        f"({report['anchors']['checked']} anchors, {report['assets']['checked']} assets); "
        f"broken: {report['broken_count']}",
        f"  index -> About: {report['index_to_about']['checked']} checked, "
        f"{report['index_to_about']['broken']} broken",
        f"  About -> index: {report['about_to_index']['checked']} checked, "
        f"{report['about_to_index']['broken']} broken",
        f"  note links (Outlet labels, Sources and update time, Sections): "
        f"{report['note_links']['checked']} checked, {report['note_links']['broken']} broken",
        f"  assets (CSS and JS): {report['assets']['checked']} checked, "
        f"{report['assets']['broken']} broken",
        f"  external links skipped: {report['skipped_external']}",
    ]
    for entry in report["broken"]:
        lines.append(
            f"  BROKEN [{entry['source']}] {entry['href']} -> {entry['reason']}"
        )
    if report["broken_count"]:
        lines.append(f"FAIL: {report['broken_count']} broken internal link(s)")
    else:
        lines.append("PASS: 0 broken internal links")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Breadth's own internal site links.")
    parser.add_argument("--docs", default=str(DOCS_DIR), help="directory that holds the site pages")
    args = parser.parse_args(argv)
    report = check_internal_links(Path(args.docs))
    print(report_text(report))
    return 1 if report["broken_count"] else 0


if __name__ == "__main__":
    sys.exit(main())
