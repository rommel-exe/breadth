#!/usr/bin/env python3
"""Adversarial checks for Breadth Stage 1.

Run from the repo root: python tests/adversarial_check.py
"""

from __future__ import annotations

import importlib.util
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASS = 0
FAIL = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
    else:
        FAIL += 1
        print(f"FAIL: {name} {detail}")


def load_collector():
    spec = importlib.util.spec_from_file_location("collector", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main() -> int:
    c = load_collector()

    # 1. Text cleaning and injection resistance.
    check("clean_text strips tags", c.clean_text("<b>Hello</b> &amp; <i>world</i>") == "Hello & world")
    check("clean_text removes script", "alert" not in c.clean_text("<script>alert(1)</script>Safe"))
    check("clean_text removes style", "red" not in c.clean_text("<style>.x{color:red}</style>Safe"))
    check("clean_text handles None", c.clean_text(None) == "")
    check("clean_text collapses whitespace", c.clean_text("a\n\t  b") == "a b")

    # 2. Link canonicalisation and dangerous scheme rejection.
    check(
        "canonical strips tracking and sorts query",
        c.canonical_link("https://Example.com/a/?utm_source=x&b=2&a=1#frag")
        == "https://example.com/a?a=1&b=2",
    )
    check(
        "canonical strips oc and trailing slash",
        c.canonical_link("http://www.heraldsun.com.au/news/story/?oc=5")
        == "https://www.heraldsun.com.au/news/story",
    )
    check("canonical rejects javascript", c.canonical_link("javascript:alert(1)") is None)
    check("canonical rejects ftp", c.canonical_link("ftp://example.com/a") is None)
    check("canonical rejects relative", c.canonical_link("/news/story") is None)
    check("canonical rejects empty", c.canonical_link("") is None)

    # 3. Date parsing.
    check("parse RFC date", c.parse_published("Fri, 25 Dec 2026 10:35:08 +1100") == "2026-12-24T23:35:08Z")
    check("parse ISO date", c.parse_published("2026-12-25T01:02:03Z") == "2026-12-25T01:02:03Z")
    check("parse bad date", c.parse_published("not a date") is None)
    check("parse empty date", c.parse_published("") is None)

    # 4. Section extraction.
    check(
        "section from Herald Sun URL",
        c.section_from_url("https://www.heraldsun.com.au/sport/boxing-mma/x/news-story/hash") == "Sport",
    )
    check(
        "section from Canberra story URL",
        c.section_from_url("https://www.canberratimes.com.au/story/9414061/slug/") == "News",
    )
    check("section from AFR URL", c.section_from_url("https://www.afr.com/world/asia/x") == "World")

    # 5. Article parsing for direct and Bing feeds.
    feed = {"outlet": "herald-sun", "name": "Herald Sun", "domain": "heraldsun.com.au"}
    bing_item = ET.fromstring(
        """<item><title>Test headline</title>
        <link>http://www.bing.com/news/apiclick.aspx?url=https%3A%2F%2Fwww.heraldsun.com.au%2Fsport%2Fstory%2Fabc%3Foc%3D5</link>
        <pubDate>Fri, 25 Dec 2026 01:00:00 GMT</pubDate>
        <description>Short summary</description></item>"""
    )
    article = c.make_article(bing_item, feed, "bing")
    check("bing article parsed", article is not None)
    if article:
        check("bing link is original", article["link"] == "https://www.heraldsun.com.au/sport/story/abc")
        check("bing section is Sport", article["section"] == "Sport")
        check("bing summary is short", article["summary"] == "Short summary")
        check("bing outlet is Herald Sun", article["outlet"] == "herald-sun")
    wrong_domain = ET.fromstring(
        """<item><title>Wrong outlet</title>
        <link>https://www.bing.com/news/apiclick.aspx?url=https%3A%2F%2Fexample.com%2Fstory</link>
        <pubDate>Fri, 25 Dec 2026 01:00:00 GMT</pubDate></item>"""
    )
    check("bing rejects wrong domain", c.make_article(wrong_domain, feed, "bing") is None)
    empty_title = ET.fromstring(
        """<item><title>   </title>
        <link>https://www.heraldsun.com.au/news/story</link></item>"""
    )
    check("rejects empty title", c.make_article(empty_title, feed, "direct") is None)
    no_link = ET.fromstring("""<item><title>No link</title></item>""")
    check("rejects missing link", c.make_article(no_link, feed, "direct") is None)

    # 6. Age filter.
    now = datetime.now(timezone.utc)
    check("recent article kept", c.is_recent((now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), now - timedelta(days=14)))
    check("old article dropped", not c.is_recent((now - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"), now - timedelta(days=14)))
    check("undated article kept", c.is_recent(None, now - timedelta(days=14)))

    # 7. Feed and outlet configuration.
    feeds = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))["feeds"]
    outlets = json.loads((ROOT / "docs" / "data" / "outlets.json").read_text(encoding="utf-8"))["outlets"]
    outlet_ids = [o["id"] for o in outlets]
    feed_ids = [f["outlet"] for f in feeds]
    check("12 feeds configured", len(feeds) == 12, f"got {len(feeds)}")
    check("12 outlets configured", len(outlets) == 12, f"got {len(outlets)}")
    check("feed outlet ids are unique", len(set(feed_ids)) == len(feed_ids))
    check("feeds cover every outlet", set(feed_ids) == set(outlet_ids))
    check("all feed URLs are https", all(f["url"].startswith("https://") for f in feeds))
    check("bing feeds use site query", all("site%3A" in f["url"] for f in feeds if f.get("type") == "bing"))
    check("all outlets have a label", all(o.get("label") for o in outlets))
    check("no outlet is Unrated", all(o["label"] != "Unrated" for o in outlets))

    # 8. Collected data integrity.
    data = json.loads((ROOT / "docs" / "data" / "articles.json").read_text(encoding="utf-8"))
    articles = data["articles"]
    links = [a["link"] for a in articles]
    check("200+ articles collected", len(articles) >= 200, f"got {len(articles)}")
    check("at least 10 outlets present", len({a["outlet"] for a in articles}) >= 10)
    check("all 12 outlets present", len({a["outlet"] for a in articles}) == 12)
    check("no duplicate links", len(links) == len(set(links)), f"{len(links)} vs {len(set(links))}")
    check("required fields present", all(all(a.get(k) for k in ["outlet", "outletName", "title", "link", "section", "summary"]) for a in articles))
    check("all published times present", all(a.get("published") for a in articles))
    check("summaries are at most 200 chars", all(len(a["summary"]) <= 200 for a in articles))
    check("titles are at most 300 chars", all(len(a["title"]) <= 300 for a in articles))
    check("sections are non-empty", all(a["section"].strip() for a in articles))
    check("all links are http(s)", all(a["link"].startswith(("http://", "https://")) for a in articles))
    check("no javascript links", not any("javascript:" in a["link"].lower() for a in articles))
    check("articles sorted newest first", [a["published"] for a in articles] == sorted((a["published"] for a in articles), reverse=True))
    cutoff = (datetime.now(timezone.utc) - timedelta(days=14, minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    check("no stale articles", all((a["published"] or cutoff) >= cutoff for a in articles))
    check("outlet counts match articles", data.get("outletCounts") == {o: sum(1 for a in articles if a["outlet"] == o) for o in outlet_ids})

    # 9. Site wiring and workflow checks.
    index = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    check("site loads styles", 'href="styles.css"' in index)
    check("site loads app", 'src="app.js"' in index)
    check("site loads articles data", 'fetch("data/articles.json"' in (ROOT / "docs" / "app.js").read_text(encoding="utf-8"))
    check("site loads outlet data", 'fetch("data/outlets.json"' in (ROOT / "docs" / "app.js").read_text(encoding="utf-8"))
    workflow = (ROOT / ".github" / "workflows" / "collect.yml").read_text(encoding="utf-8")
    check("workflow runs every 30 minutes", 'cron: "*/30 * * * *"' in workflow)
    check("workflow can write repo", "contents: write" in workflow)
    check("workflow checks staged data", "git diff --cached --quiet" in workflow)
    check("workflow has manual trigger", "workflow_dispatch:" in workflow)

    print(f"PASS {PASS}, FAIL {FAIL}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
