#!/usr/bin/env python3
"""Breadth Stage 1 collector.

Fetches free headline feeds for the 12 launch outlets, keeps new articles,
and writes docs/data/articles.json for the static site.
Uses only the Python standard library.
"""

from __future__ import annotations

import email.utils
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEEDS_PATH = ROOT / "feeds.json"
DATA_PATH = ROOT / "docs" / "data" / "articles.json"
USER_AGENT = "Breadth/0.1 (Australian news feed collector; +https://github.com/rommel-exe/breadth)"
FETCH_TIMEOUT = 25
MAX_PER_FEED = 150
MAX_AGE_DAYS = 14

TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "cmp", "smid", "ref", "source", "fbclid", "gclid", "oc",
}
SECTION_NAMES = {
    "news": "News",
    "world": "World",
    "national": "National",
    "politics": "Politics",
    "business": "Business",
    "companies": "Business",
    "markets": "Markets",
    "money": "Money",
    "sport": "Sport",
    "sports": "Sport",
    "afl": "AFL",
    "cricket": "Cricket",
    "football": "Football",
    "rugby": "Rugby",
    "netball": "Netball",
    "lifestyle": "Lifestyle",
    "life": "Life",
    "culture": "Culture",
    "entertainment": "Entertainment",
    "technology": "Technology",
    "tech": "Technology",
    "science": "Science",
    "health": "Health",
    "environment": "Environment",
    "climate": "Climate",
    "education": "Education",
    "opinion": "Opinion",
    "comment": "Opinion",
    "analysis": "Analysis",
    "property": "Property",
    "real-estate": "Property",
    "travel": "Travel",
    "food": "Food",
    "video": "Video",
    "live": "Live",
    "breaking-news": "Breaking news",
    "tasmania": "Tasmania",
    "queensland": "Queensland",
    "victoria": "Victoria",
    "nsw": "NSW",
    "south-australia": "South Australia",
    "western-australia": "Western Australia",
}
SKIP_SECTION_SEGMENTS = {
    "story", "news-story", "live-coverage", "live", "article", "articles",
    "rss", "feed", "index.html", "index", "podcast", "audio", "video",
}


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = html.unescape(value)
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_published(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    try:
        dt = email.utils.parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError, OverflowError):
        pass
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def is_recent(published: str | None, cutoff: datetime) -> bool:
    """Keep articles with no date, and drop dated articles older than cutoff."""
    if not published:
        return True
    try:
        dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc) >= cutoff
    except ValueError:
        return True


def canonical_link(raw: str | None) -> str | None:
    if not raw:
        return None
    raw = raw.strip()
    if not raw.startswith(("http://", "https://")):
        return None
    try:
        parts = urllib.parse.urlsplit(raw)
    except ValueError:
        return None
    if not parts.netloc:
        return None
    host = parts.netloc.lower()
    path = re.sub(r"/+", "/", parts.path or "/")
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    query_items = []
    for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=False):
        if key.lower() in TRACKING_PARAMS:
            continue
        query_items.append((key, value))
    query = urllib.parse.urlencode(sorted(query_items))
    return urllib.parse.urlunsplit(("https", host, path, query, ""))


def section_from_url(url: str) -> str:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return "News"
    segments = [urllib.parse.unquote(s).lower() for s in parts.path.split("/") if s]
    if segments and segments[0] in {"story", "news-story", "article", "articles"}:
        return "News"
    for segment in segments:
        if segment in SKIP_SECTION_SEGMENTS or segment.isdigit():
            continue
        name = SECTION_NAMES.get(segment)
        if name:
            return name
        return segment.replace("-", " ").title()
    return "News"


def item_section(item: ET.Element, url: str, feed_type: str) -> str:
    if feed_type == "direct":
        for category in item.findall("category"):
            text = clean_text(category.text)
            if text:
                return text[:60]
    return section_from_url(url)


def make_article(item: ET.Element, feed: dict, feed_type: str) -> dict | None:
    title = clean_text(item.findtext("title"))
    if not title:
        return None

    raw_link = (item.findtext("link") or "").strip()
    if feed_type == "bing":
        try:
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(raw_link).query)
            target = (query.get("url") or [""])[0]
        except ValueError:
            target = ""
        if not target:
            return None
        raw_link = target
        domain = feed.get("domain", "").lower()
        target_host = urllib.parse.urlsplit(raw_link).netloc.lower().removeprefix("www.")
        domain_host = domain.removeprefix("www.")
        if not (target_host == domain_host or target_host.endswith("." + domain_host)):
            return None

    link = canonical_link(raw_link)
    if not link:
        return None

    published = parse_published(item.findtext("pubDate") or item.findtext("date"))
    if not published:
        published = None

    description = clean_text(item.findtext("description"))
    summary = description[:200]
    section = item_section(item, link, feed_type)

    return {
        "outlet": feed["outlet"],
        "outletName": feed["name"],
        "title": title[:300],
        "link": link,
        "published": published,
        "section": section[:60] or "News",
        "summary": summary,
        "source": feed_type,
    }


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
            "Accept-Language": "en-AU,en;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT) as response:
        return response.read()


def load_existing() -> dict:
    if not DATA_PATH.exists():
        return {"updated": None, "articles": [], "lastRun": None}
    try:
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("articles"), list):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return {"updated": None, "articles": [], "lastRun": None}


def main() -> int:
    feeds_doc = json.loads(FEEDS_PATH.read_text(encoding="utf-8"))
    feeds = feeds_doc.get("feeds", [])
    existing = load_existing()
    previous_articles = existing.get("articles", [])
    cutoff = datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)
    existing_articles = [a for a in previous_articles if is_recent(a.get("published"), cutoff)]
    pruned = len(previous_articles) - len(existing_articles)
    sections_fixed = 0
    for article in existing_articles:
        if article.get("outlet") == "canberra-times":
            new_section = section_from_url(article.get("link") or "")
            if article.get("section") != new_section:
                article["section"] = new_section
                sections_fixed += 1
    seen = {canonical_link(a.get("link")) for a in existing_articles if a.get("link")}
    seen.discard(None)

    run_started = now_utc()
    added: list[dict] = []
    per_feed = []
    errors = []

    for feed in feeds:
        name = feed.get("name") or feed.get("outlet") or "unknown"
        feed_type = feed.get("type", "direct")
        stats = {"outlet": feed.get("outlet"), "name": name, "type": feed_type, "items": 0, "new": 0}
        try:
            xml_bytes = fetch(feed["url"])
            root = ET.fromstring(xml_bytes)
            items = root.findall(".//item")
            stats["items"] = len(items)
            new_for_feed = 0
            for item in items[:MAX_PER_FEED]:
                article = make_article(item, feed, feed_type)
                if not article:
                    continue
                if not is_recent(article.get("published"), cutoff):
                    continue
                link_key = canonical_link(article["link"])
                if not link_key or link_key in seen:
                    continue
                seen.add(link_key)
                article["firstSeen"] = run_started
                added.append(article)
                new_for_feed += 1
            stats["new"] = new_for_feed
        except Exception as exc:  # noqa: BLE001 - keep other feeds running
            stats["error"] = f"{type(exc).__name__}: {exc}"
            errors.append({"outlet": feed.get("outlet"), "error": stats["error"]})
        per_feed.append(stats)
        print(f"{name}: {stats['items']} items, {stats['new']} new" + (f" ({stats['error']})" if stats.get("error") else ""))
        time.sleep(0.3)

    data_changed = bool(added) or pruned > 0 or sections_fixed > 0 or not DATA_PATH.exists() or existing.get("updated") is None
    if not data_changed:
        print(f"No data changes: +0 new, {len(existing_articles)} total, {len({a.get('outlet') for a in existing_articles})} outlets (0 pruned)")
        return 0

    articles = existing_articles + added
    articles.sort(key=lambda a: (a.get("published") or "", a.get("title") or ""), reverse=True)
    now = now_utc()
    outlet_counts: dict[str, int] = {}
    for article in articles:
        outlet = article.get("outlet", "unknown")
        outlet_counts[outlet] = outlet_counts.get(outlet, 0) + 1

    output = {
        "updated": now,
        "articles": articles,
        "lastRun": {
            "at": run_started,
            "finished": now,
            "new": len(added),
            "pruned": pruned,
            "sectionsFixed": sections_fixed,
            "total": len(articles),
            "outlets": len([c for c in outlet_counts.values() if c > 0]),
            "perFeed": per_feed,
            "errors": errors,
        },
        "outletCounts": outlet_counts,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = DATA_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(DATA_PATH)

    print(f"Done: +{len(added)} new, {pruned} pruned, {len(articles)} total, {output['lastRun']['outlets']} outlets")
    if errors:
        print(f"Feed errors: {len(errors)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
