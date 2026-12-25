#!/usr/bin/env python3
"""Adversarial checks for Breadth Stage 1.

Run from the repo root: python tests/adversarial_check.py
"""

from __future__ import annotations

import copy
import html as html_lib
import importlib.util
import json
import re
import tempfile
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


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def load_collector():
    return load_module("collector", ROOT / "collector" / "collect.py")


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

    # ------------------------------------------------------------------
    # Stage 1 review round 1 fixes
    # ------------------------------------------------------------------
    link_check = load_module("link_check", ROOT / "tests" / "link_check.py")
    app_js = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    styles = (ROOT / "docs" / "styles.css").read_text(encoding="utf-8")
    about = (ROOT / "docs" / "about.html").read_text(encoding="utf-8")
    feeds_doc = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))
    bing_feeds = [f for f in feeds if f.get("type") == "bing"]
    courier = next(f for f in feeds if f["outlet"] == "courier-mail")

    # 10. News Corp feed reliability: free second source / fallback.
    check("six News Corp papers use Bing with a fallback", len(bing_feeds) == 6 and all(f.get("fallbackUrl") for f in bing_feeds))
    check(
        "fallback is the free Google News RSS search",
        all(
            f.get("fallbackType") == "google-news"
            and "news.google.com/rss/search" in f.get("fallbackUrl", "")
            and f["fallbackUrl"].startswith("https://")
            for f in bing_feeds
        ),
    )
    check("fallback URL targets the same paper domain", all(f"site%3A{f['domain']}" in f.get("fallbackUrl", "") for f in bing_feeds))
    courier_variants = c.google_name_variants(courier, "The Courier Mail")
    check("google title strips outlet suffix", c.clean_google_title("Big story - The Courier Mail", courier_variants) == "Big story")
    check("google title keeps unrelated dash suffix", c.clean_google_title("Trump - what it means", courier_variants) == "Trump - what it means")
    check("google article id parsed", c.google_article_id("https://news.google.com/rss/articles/CBMiABCD?oc=5") == "CBMiABCD")
    check("google article id rejects other hosts", c.google_article_id("https://www.couriermail.com.au/news/story") is None)
    google_page = '<c-wiz><div data-n-a-id="ABC123" data-p="%.@.[&quot;en-AU&quot;,null,false,1798165475,&quot;SIG-xyz&quot;]"></div></c-wiz>'
    check("google decode params parsed", c.parse_google_page_params(google_page) == ("ABC123", 1798165475, "SIG-xyz"))
    check("google decode params reject junk", c.parse_google_page_params("<html>nothing</html>") is None)
    decode_body = c.build_google_decode_body("ABC123", 1798165475, "SIG-xyz").decode("utf-8")
    check("google decode body has rpc", "Fbv4je" in decode_body and "ABC123" in decode_body)
    google_response = ')]}\'\n[["wrb.fr","Fbv4je","[\\"garturlres\\",\\"https://www.couriermail.com.au/news/qld/story/news-story/abc\\",1]"]]'
    check(
        "google decode response url extracted",
        c.extract_decoded_url(google_response) == "https://www.couriermail.com.au/news/qld/story/news-story/abc",
    )
    check("google decode response rejects junk", c.extract_decoded_url("not a response") is None)
    check("google fallback domain check accepts paper", c._domain_matches("https://www.couriermail.com.au/news/x", "couriermail.com.au"))
    check("google fallback domain check rejects other site", not c._domain_matches("https://example.com/news/x", "couriermail.com.au"))
    google_article = c.make_google_article("A headline", "https://www.couriermail.com.au/sport/cricket/story-x", "2026-12-25T01:00:00Z", courier)
    check(
        "google fallback article has required fields",
        all(google_article.get(k) for k in ["outlet", "outletName", "title", "link", "section", "summary"]),
    )
    check("google fallback article is marked as backup", google_article["source"] == "google-news" and google_article["section"] == "Sport")
    check("google result filter rejects homepages and sitemaps", not c.is_google_result_url("https://www.couriermail.com.au/") and not c.is_google_result_url("https://www.couriermail.com.au/sitemap.xml"))
    check("google result filter rejects section pages", not c.is_google_result_url("https://www.theaustralian.com.au/uk-news/"))
    check("google result filter accepts articles", c.is_google_result_url("https://www.couriermail.com.au/news/qld/story/news-story/abc"))
    check("fallback summary is non-empty and honest", "backup" in c.fallback_summary(courier).lower() and len(c.fallback_summary(courier)) > 20)

    # 11. Feed health check.
    health = json.loads((ROOT / "docs" / "data" / "health.json").read_text(encoding="utf-8"))
    check("health file lists 12 outlets", len(health.get("outlets", [])) == 12 and {o["outlet"] for o in health["outlets"]} == set(outlet_ids))
    check(
        "health counts match entries",
        health["total"] == 12
        and health["healthy"] == sum(1 for o in health["outlets"] if o["healthy"])
        and health["flagged"] == 12 - health["healthy"],
    )
    check("health healthy flag matches status", all(o["healthy"] == (o["status"] == "ok") for o in health["outlets"]))
    check(
        "health overall status matches entries",
        health["status"]
        == ("fail" if any(o["status"] == "down" for o in health["outlets"]) else "warn" if health["flagged"] else "ok"),
    )
    check("flagged outlets list a reason", all(o.get("issues") for o in health["outlets"] if not o["healthy"]))
    check("healthy outlets list no issues", all(not o.get("issues") for o in health["outlets"] if o["healthy"]))
    check("health statuses are known values", all(o["status"] in ("ok", "degraded", "stale", "down") for o in health["outlets"]))

    def health_fixture(stale_outlet=True):
        feeds_h = [{"outlet": f"o{i}", "name": f"Outlet {i}", "type": "direct"} for i in range(12)]
        now_h = datetime.now(timezone.utc).replace(microsecond=0)
        recent = (now_h - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        old = (now_h - timedelta(hours=25)).strftime("%Y-%m-%dT%H:%M:%SZ")
        results_h = [
            {
                "outlet": f"o{i}", "name": f"Outlet {i}", "primaryItems": 10, "primaryError": None,
                "usableItems": 10, "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0,
            }
            for i in range(12)
        ]
        articles_h = [{"outlet": f"o{i}", "firstSeen": (old if stale_outlet and i == 1 else recent)} for i in range(12)]
        return feeds_h, results_h, articles_h, now_h

    feeds_h, results_h, articles_h, now_h = health_fixture()
    now_iso = now_h.strftime("%Y-%m-%dT%H:%M:%SZ")
    stale_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check(
        "health flags 0 new items for a full day",
        stale_health["outlets"][1]["status"] == "stale"
        and any("No new articles for 25 hours" in issue for issue in stale_health["outlets"][1]["issues"]),
    )
    check("health stale outlet is flagged but not a hard failure", stale_health["status"] == "warn" and stale_health["healthy"] == 11 and not c.health_should_fail(stale_health))

    feeds_h, results_h, articles_h, now_h = health_fixture(stale_outlet=False)
    results_h[0].update({"primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "usableItems": 0})
    zero_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check(
        "health flags feed with 0 items as down",
        zero_health["outlets"][0]["status"] == "down"
        and any("returned 0 items" in issue for issue in zero_health["outlets"][0]["issues"]),
    )
    check("health down feed fails the workflow", zero_health["status"] == "fail" and c.health_should_fail(zero_health) and zero_health["healthy"] == 11)

    feeds_h, results_h, articles_h, now_h = health_fixture(stale_outlet=False)
    results_h[0].update({"primaryItems": 0, "primaryError": "HTTPError: 503", "usableItems": 0})
    fail_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check(
        "health flags feed failure as down",
        fail_health["outlets"][0]["status"] == "down"
        and any("Main feed failed" in issue for issue in fail_health["outlets"][0]["issues"]),
    )

    feeds_h, results_h, articles_h, now_h = health_fixture(stale_outlet=False)
    results_h[0].update({"primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "fallbackUsed": True, "fallbackItems": 6, "usableItems": 6})
    rescued_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check(
        "health flags empty main feed even when backup rescues it",
        rescued_health["outlets"][0]["status"] == "degraded"
        and any("backup source supplied 6 items" in issue for issue in rescued_health["outlets"][0]["issues"]),
    )
    check("health degraded outlet is flagged but not a hard failure", rescued_health["healthy"] == 11 and not c.health_should_fail(rescued_health))

    feeds_h, results_h, articles_h, now_h = health_fixture(stale_outlet=False)
    results_h[1]["new"] = 2
    articles_h[1]["firstSeen"] = now_iso
    good_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check("health is all ok when every outlet added stories", good_health["status"] == "ok" and good_health["healthy"] == 12 and good_health["flagged"] == 0)
    check("health keeps outlet last-new time", good_health["outlets"][1]["lastNewAt"] == now_iso and good_health["outlets"][0]["lastNewAt"] is not None)

    old_health_path = c.HEALTH_PATH
    with tempfile.TemporaryDirectory() as temp_dir:
        c.HEALTH_PATH = Path(temp_dir) / "health.json"
        first_write = c.write_health(copy.deepcopy(good_health))
        second_health = copy.deepcopy(good_health)
        second_health["updated"] = "2099-01-01T00:00:00Z"
        second_write = c.write_health(second_health)
        check("health file is not rewritten when only the timestamp changes", first_write and not second_write)
    c.HEALTH_PATH = old_health_path
    check(
        "collector workflow commits health file",
        "git add docs/data/articles.json docs/data/health.json" in workflow
        and "git diff --cached --quiet -- docs/data/articles.json docs/data/health.json" in workflow,
    )
    check("collector workflow enforces feed health", "--check-health" in workflow and "if: always()" in workflow)
    check("collector workflow keeps rebase before push", "git pull --rebase origin main" in workflow and "git push" in workflow)
    check("site loads health data", 'fetch("data/health.json"' in app_js)
    check("site has visible feed status note", 'id="feedStatus"' in index and "renderHealth" in app_js and "outlets healthy" in app_js)

    # 12. Better sections.
    check(
        "canonical section set is the fixed ten",
        list(c.CANONICAL_SECTIONS) == ["News", "Politics", "Business", "World", "Sport", "Culture", "Lifestyle", "Tech", "Health", "Opinion"],
    )
    check("all saved articles use canonical sections", all(a["section"] in c.CANONICAL_SECTIONS for a in articles))
    check("saved articles keep a raw section label", all(a.get("sectionRaw") for a in articles))
    guardian_cases = {
        "Australian politics": "Politics", "World news": "World", "Donald Trump": "World", "Life and style": "Lifestyle",
        "Film": "Culture", "Technology": "Tech", "Health": "Health", "Opinion": "Opinion", "Christmas": "Lifestyle",
        "Australia cricket team": "Sport", "US news": "World", "Business": "Business", "Sport": "Sport",
    }
    check("guardian categories map to canonical sections", all(c.canonical_section_hierarchical(raw) == want for raw, want in guardian_cases.items()))
    nine_cases = {
        "National / Victoria": "News", "Sport / Cricket": "Sport", "Politics / Federal": "Politics",
        "Business / Companies": "Business", "World / Europe": "World", "Culture / Music": "Culture",
        "Lifestyle / Life & relationships": "Lifestyle", "Lifestyle / Health & wellness": "Health",
        "Property / News": "Business", "Travel / Inspiration": "Lifestyle", "National / WA": "News",
    }
    check("nine categories map to canonical sections", all(c.canonical_section_hierarchical(raw) == want for raw, want in nine_cases.items()))
    check(
        "afr categories and urls map to canonical sections",
        c.canonical_section_hierarchical("Companies / Mining") == "Business"
        and c.canonical_section_hierarchical("Markets / Equity markets") == "Business"
        and c.canonical_section_hierarchical("Wealth / Personal finance") == "Business"
        and c.section_from_url("https://www.afr.com/wealth/personal-finance/x") == "Business"
        and c.section_from_url("https://www.afr.com/markets/equity-markets/x") == "Business"
        and c.section_from_url("https://www.afr.com/politics/federal/x") == "Politics",
    )
    check(
        "west australian urls map to canonical sections",
        [c.section_from_url(u) for u in [
            "https://thewest.com.au/entertainment/x", "https://thewest.com.au/technology/x",
            "https://thewest.com.au/travel/x", "https://thewest.com.au/news/crime/x",
            "https://thewest.com.au/sport/cricket/x",
        ]] == ["Culture", "Tech", "Lifestyle", "News", "Sport"],
    )
    check(
        "news corp urls map to canonical sections",
        [c.section_from_url(u) for u in [
            "https://www.heraldsun.com.au/truecrimeaustralia/police-courts-victoria/x/news-story/a",
            "https://www.heraldsun.com.au/business/money/x/news-story/a",
            "https://www.heraldsun.com.au/entertainment/x/news-story/a",
            "https://www.heraldsun.com.au/lifestyle/food/x/news-story/a",
            "https://www.heraldsun.com.au/sport/boxing-mma/x/news-story/a",
            "https://www.heraldsun.com.au/news/victoria/x/news-story/a",
            "https://www.heraldsun.com.au/leader/x/news-story/a",
        ]] == ["News", "Business", "Culture", "Lifestyle", "Sport", "News", "News"],
    )
    check("canberra page meta section parsed", c.parse_page_section('<meta property="article:section" content="Weather and Environment"/>') == "Weather and Environment")
    check("canberra page meta reversed attrs parsed", c.parse_page_section('<meta content="Federal politics" property="article:section"/>') == "Federal politics")
    check("canberra json-ld section fallback parsed", c.parse_page_section('<script type="application/ld+json">{"articleSection":"Sport"}</script>') == "Sport")
    check(
        "canberra page sections map to canonical",
        [c.canonical_section_hierarchical(x) for x in [
            "Weather and Environment", "Life and Culture", "Health", "Property and Development",
            "Education", "Federal politics", "National News",
        ]] == ["News", "Culture", "Health", "Business", "News", "Politics", "News"],
    )
    direct_item = ET.fromstring(
        "<item><title>Test</title><link>https://www.theage.com.au/sport/cricket/x-20261225-p1.html</link>"
        "<description>Short summary.</description><category>Sport / Cricket</category></item>"
    )
    age_feed = {"outlet": "the-age", "name": "The Age", "domain": "theage.com.au"}
    direct_article = c.make_article(direct_item, age_feed, "direct")
    check("direct article gets category section", direct_article is not None and direct_article["section"] == "Sport")
    no_cat_item = ET.fromstring(
        "<item><title>Test</title><link>https://thewest.com.au/entertainment/x-c-123</link>"
        "<description>Short summary.</description></item>"
    )
    west_feed = {"outlet": "the-west-australian", "name": "The West Australian", "domain": "thewest.com.au"}
    no_cat_article = c.make_article(no_cat_item, west_feed, "direct")
    check("direct article falls back to url section", no_cat_article is not None and no_cat_article["section"] == "Culture")
    check("canberra times uses the page section reader", "canberra-times" in c.PAGE_SECTION_OUTLETS and c.pick_section_from_categories([]) == (None, ""))
    legacy_article = {
        "outlet": "guardian-au", "link": "https://www.theguardian.com/us-news/2026/dec/24/example",
        "section": "Donald Trump", "summary": "a" * 200,
    }
    c.repair_article(legacy_article)
    check("legacy saved section repaired", legacy_article["section"] == "World" and legacy_article["sectionRaw"] == "Donald Trump")
    check("legacy cut summary repaired", len(legacy_article["summary"]) <= 200 and legacy_article["summary"].endswith("…"))
    ct_article = {
        "outlet": "canberra-times", "link": "https://www.canberratimes.com.au/story/9414061/example/",
        "section": "News", "summary": "Short summary.",
    }
    c.repair_article(ct_article, page_fn=lambda url: "Federal politics")
    check("canberra saved article repaired from page", ct_article["section"] == "Politics" and ct_article["sectionRaw"] == "Federal politics")
    refresh_target = {
        "outlet": "herald-sun", "section": "News", "sectionRaw": "", "sectionSource": "default",
        "summary": c.fallback_summary(courier), "summarySource": "fallback",
    }
    fresh_article = {"section": "Sport", "sectionRaw": "sport", "sectionSource": "url", "summary": "A real sentence from the feed.", "summarySource": "feed"}
    c.refresh_existing(refresh_target, fresh_article)
    check(
        "live feed refreshes saved summary and section",
        refresh_target["summary"] == "A real sentence from the feed." and refresh_target["section"] == "Sport",
    )
    ct_sections = {a["section"] for a in articles if a["outlet"] == "canberra-times"}
    check("canberra times is not all News any more", len(ct_sections) >= 3, f"got {sorted(ct_sections)}")
    check("saved data spans at least eight sections", len({a["section"] for a in articles}) >= 8)

    # 13. Better summaries.
    check(
        "summary keeps whole sentences up to limit",
        c.trim_summary("First sentence is here. Second sentence adds detail and more words to the story. Third sentence is extra.", 60)
        == "First sentence is here.",
    )
    long_sentence = (
        "This is one very long sentence with many words that keeps going and going without any full stop "
        "until the very end of the text so the trimmer has to stop at a word boundary safely."
    )
    trimmed_long = c.trim_summary(long_sentence, 60)
    check(
        "long single sentence trims at a word boundary",
        len(trimmed_long) <= 60
        and trimmed_long.endswith("…")
        and trimmed_long[:-1] in long_sentence
        and long_sentence[len(trimmed_long) - 1] == " ",
    )
    check("summary cleans html and whitespace", c.trim_summary("<p>Hello   <b>world</b> .</p>\nSecond sentence.") == "Hello world. Second sentence.")
    check(
        "summary does not split abbreviations",
        c.split_sentences("Mr. Smith met Dr. Jones on Tuesday. They agreed.") == ["Mr. Smith met Dr. Jones on Tuesday.", "They agreed."],
    )
    check("summary keeps short text unchanged", c.trim_summary("Short summary") == "Short summary")
    check("summary handles empty text", c.trim_summary("") == "" and c.trim_summary(None) == "")
    check("summary trims with default limit to 200", len(c.trim_summary("Word " * 100)) <= 200)
    check("summary repairs old mid-word cut", c.repair_summary("a" * 200).endswith("…") and len(c.repair_summary("a" * 200)) <= 200)
    check("saved summaries are at most 200 chars", all(len(a["summary"]) <= 200 for a in articles))
    check(
        "saved summaries have no html or double spaces",
        all(not re.search(r"<[a-zA-Z/][^>]*>", a["summary"]) and "  " not in a["summary"] for a in articles),
    )
    check("saved summaries have no zero width characters", all("\u2060" not in a["summary"] for a in articles))
    check(
        "saved summaries end cleanly when near the limit",
        all(
            not (len(a["summary"]) >= 190 and not a["summary"].endswith((".", "!", "?", "…", '"', "”", "’", ")")))
            for a in articles
        ),
    )

    # 14. Trust pages, labels and plain wording.
    expected_labels = {
        "guardian-au": ("Guardian Australia", "Leans left"),
        "canberra-times": ("The Canberra Times", "Leans left"),
        "the-age": ("The Age", "Leans left"),
        "smh": ("The Sydney Morning Herald", "Leans left"),
        "afr": ("Australian Financial Review", "Split"),
        "the-australian": ("The Australian", "Leans right"),
        "herald-sun": ("Herald Sun", "Leans right"),
        "daily-telegraph": ("The Daily Telegraph", "Leans right"),
        "courier-mail": ("The Courier-Mail", "Leans right"),
        "advertiser": ("The Advertiser", "Leans right"),
        "mercury": ("The Mercury", "Leans right"),
        "the-west-australian": ("The West Australian", "Leans right"),
    }
    check("12 outlets keep their names and labels", len(outlets) == 12 and {o["id"]: (o["name"], o["label"]) for o in outlets} == expected_labels)
    check("every outlet has a why-label note", all(len(o.get("whyLabel", "").strip()) >= 80 for o in outlets))
    check("why-label notes match their outlet label", all(o["label"].split()[0] in o["whyLabel"] for o in outlets))
    check("why-label notes avoid banned words", not any(re.search(r"\b(fake|fakes|faked|lies)\b", o.get("whyLabel", ""), re.I) for o in outlets))
    check(
        "site renders a why-label note toggle on each article",
        'class="why-link" data-why="' in app_js and "Why this label" in app_js and "why-note" in app_js and 'id="outletGuide"' in index,
    )
    check("site renders outlet label notes", 'id="outletGuide"' in index and "renderOutletGuide" in app_js and "whyLabel" in app_js)
    check("site links to the how-it-works page", 'href="about.html"' in index and (ROOT / "docs" / "about.html").exists())
    check(
        "about page explains sources and update time",
        all(term in about for term in ["Bing News", "Google News", "RSS", "every 30 minutes", "docs/data/health.json"]),
    )
    check("about page explains the Breadth method and labels", "Breadth method" in about and "version 2.1" in about and "Split" in about and "Audience lean" in about)
    check(
        "about page repeats every outlet note",
        all(
            html_lib.escape(o["name"]) in about
            and html_lib.escape(o["label"]) in about
            and html_lib.escape(o["whyLabel"]) in about
            for o in outlets
        ),
    )
    check(
        "trust pages mention the two evidence streams",
        "federal election editorial" in about and "peer-reviewed or university research" in about,
    )
    site_text = (
        index
        + about
        + app_js
        + styles
        + (ROOT / "docs" / "data" / "outlets.json").read_text(encoding="utf-8")
    )
    check("site files avoid banned label words", not re.search(r"\b(fake|fakes|faked|lies)\b", site_text, re.I))
    check("no outlet label uses banned words", not any(re.search(r"\b(fake|lies)\b", o["label"], re.I) for o in outlets))

    # 15. Automatic tests workflow.
    tests_workflow_path = ROOT / ".github" / "workflows" / "tests.yml"
    check("tests workflow exists", tests_workflow_path.exists())
    tests_workflow = tests_workflow_path.read_text(encoding="utf-8") if tests_workflow_path.exists() else ""
    check("tests workflow runs on push", re.search(r"(?m)^\s+push:", tests_workflow) is not None)
    check("tests workflow runs on pull request", re.search(r"(?m)^\s+pull_request:", tests_workflow) is not None)
    check("tests workflow runs the adversarial checks", "python tests/adversarial_check.py" in tests_workflow)
    check("tests workflow sets up python", "actions/setup-python" in tests_workflow)
    check("tests workflow does not hide failures", "continue-on-error" not in tests_workflow and "|| true" not in tests_workflow)
    check("collector workflow still runs every 30 minutes", 'cron: "*/30 * * * *"' in workflow and "python collector/collect.py" in workflow)

    # 16. Phone layout and link checking.
    check("site has viewport meta tags", 'name="viewport"' in index and 'name="viewport"' in about)
    check(
        "tap targets are enlarged on phones",
        "min-height: 44px" in styles and ".chip { min-height: 44px; }" in styles and ".why-link { min-height: 44px;" in styles,
    )
    check(
        "phone layout prevents long-word overflow",
        "overflow-wrap: anywhere" in styles and "@media (max-width: 440px)" in styles,
    )
    check("search field has a comfortable tap height", re.search(r"#search\s*\{[^}]*min-height:\s*46px", styles, re.S) is not None)
    check(
        "saved links use their outlet's publisher domain",
        all(c._domain_matches(a["link"], next(f["domain"] for f in feeds if f["outlet"] == a["outlet"])) for a in articles),
    )
    check("link checker file exists", (ROOT / "tests" / "link_check.py").exists())
    check(
        "link checker knows News Corp script blocks",
        link_check.is_known_script_blocked("https://www.heraldsun.com.au/news/x/news-story/abc")
        and link_check.is_known_script_blocked("https://www.couriermail.com.au/x")
        and not link_check.is_known_script_blocked("https://www.smh.com.au/news/x"),
    )
    check(
        "news corp 403 is a known block, not a failure",
        link_check.classify_response("https://www.heraldsun.com.au/news/x/news-story/abc", 403)[0] == "blocked-known",
    )
    lc_counts, lc_failures = link_check.summarize([{"status": "ok"}, {"status": "blocked-known"}, {"status": "blocked"}])
    check("known script blocks produce no failures", lc_failures == [] and lc_counts.get("blocked-known") == 1 and lc_counts.get("blocked") == 1)
    check("link checker marks 404 as broken", link_check.classify_response("https://www.smh.com.au/news/x", 404)[0] == "broken")
    check("link checker marks other 403 as blocked, not broken", link_check.classify_response("https://example.com/story", 403)[0] == "blocked")
    check("link checker marks network errors as errors", link_check.classify_response("https://example.com/story", None, error="timeout")[0] == "error")
    check("link checker marks 200 as ok", link_check.classify_response("https://www.smh.com.au/news/x", 200)[0] == "ok")
    lc_broken_counts, lc_broken_failures = link_check.summarize([{"status": "ok"}, {"status": "broken"}, {"status": "error"}])
    check("broken links and errors fail the link check", len(lc_broken_failures) == 2 and lc_broken_counts.get("broken") == 1)
    sample_articles = link_check.choose_sample(articles, 24)
    check(
        "link sample covers all 12 outlets",
        len(sample_articles) == 24 and len({a["outlet"] for a in sample_articles}) == 12,
    )
    check("link sample has unique links", len({a["link"] for a in sample_articles}) == len(sample_articles))

    print(f"PASS {PASS}, FAIL {FAIL}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
