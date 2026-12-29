#!/usr/bin/env python3
"""Stage 2B full-text field fetch for the five outlets that allow it.

Only structured fields are stored: numbers with units, a day and named places. The article
body and raw HTML never leave this module. The six News Corp domains are on a
hard blocklist and are never requested, even if a caller passes a link for
them under one of the allowed outlet ids.

Safety rules implemented here:
- allowlist: Guardian Australia, Canberra Times, The West Australian, The Age, SMH
- robots.txt checked once per host and respected (conservative on errors)
- >= 1 request per second (global pacing, including robots.txt)
- browser User-Agent, no cookies, no paywall bypass
- honour Retry-After on 503 (one retry); stop the whole run on 403 or 429
- wall-clock cap and article cap so a run stays inside a 10 minute job
"""
from __future__ import annotations

import datetime as dt
import email.utils
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
)

# Five outlets whose pages may be fetched. Subdomains of these domains are allowed.
ALLOWED_OUTLETS = {
    'guardian-au': {'name': 'Guardian Australia', 'domains': ('theguardian.com',)},
    'canberra-times': {'name': 'The Canberra Times', 'domains': ('canberratimes.com.au',)},
    'the-west-australian': {'name': 'The West Australian', 'domains': ('thewest.com.au',)},
    'the-age': {'name': 'The Age', 'domains': ('theage.com.au',)},
    'smh': {'name': 'Sydney Morning Herald', 'domains': ('smh.com.au',)},
}

# Never request these domains (or any subdomain of them), under any outlet id.
NEWS_CORP_BLOCKED_DOMAINS = (
    'theaustralian.com.au',
    'heraldsun.com.au',
    'dailytelegraph.com.au',
    'couriermail.com.au',
    'advertiser.com.au',
    'themercury.com.au',
)

ALLOWED_DOMAINS = tuple(d for info in ALLOWED_OUTLETS.values() for d in info['domains'])

DEFAULT_MAX_ARTICLES = 60
DEFAULT_MAX_SECONDS = 480
DEFAULT_TIMEOUT = 15
MIN_INTERVAL_SECONDS = 1.0

PAYWALL_MARKERS = (
    'subscribe to continue',
    'subscribe to keep reading',
    'sign in to continue',
    'log in to continue',
    'already a subscriber',
    'this article is for subscribers',
    'paywall',
    'create a free account to continue',
)

MONTHS = {
    'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
    'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12,
    'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9,
    'sept': 9, 'oct': 10, 'nov': 11, 'dec': 12,
}


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _host_of(url: str) -> str:
    try:
        p = urllib.parse.urlparse(str(url or '').strip())
        return (p.hostname or '').lower().strip('.')
    except Exception:
        return ''


def _host_matches(host: str, domain: str) -> bool:
    return host == domain or host.endswith('.' + domain)


def outlet_for_url(url: str) -> str | None:
    """Return the allowed outlet id for a URL, or None if not allowed/blocked."""
    host = _host_of(url)
    if not host:
        return None
    if any(_host_matches(host, d) for d in NEWS_CORP_BLOCKED_DOMAINS):
        return None
    for outlet, info in ALLOWED_OUTLETS.items():
        if any(_host_matches(host, d) for d in info['domains']):
            return outlet
    return None


def domain_allowed(url: str, outlet: str | None = None) -> bool:
    """True only for an allowed outlet/domain pair; News Corp is always False."""
    host = _host_of(url)
    if not host:
        return False
    if any(_host_matches(host, d) for d in NEWS_CORP_BLOCKED_DOMAINS):
        return False
    if any(host == d or host.endswith('.' + d) for d in ALLOWED_DOMAINS) is False:
        return False
    if outlet is not None:
        info = ALLOWED_OUTLETS.get(outlet)
        if not info:
            return False
        if not any(_host_matches(host, d) for d in info['domains']):
            return False
    return True


class Response:
    def __init__(self, status: int | None, headers: dict | None = None, text: str = '', url: str = '', error: str | None = None):
        self.status = status
        self.headers = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        self.text = text
        self.url = url
        self.error = error


class UrllibClient:
    """Minimal HTTP client with browser headers and no cookie jar."""

    def get(self, url: str, headers: dict | None = None, timeout: int = DEFAULT_TIMEOUT) -> Response:
        req = urllib.request.Request(url, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read(2_000_000)
                charset = resp.headers.get_content_charset() or 'utf-8'
                return Response(resp.status, dict(resp.headers.items()), raw.decode(charset, errors='replace'), resp.geturl())
        except urllib.error.HTTPError as exc:
            raw = b''
            try:
                raw = exc.read(200_000)
            except Exception:
                pass
            charset = exc.headers.get_content_charset() if exc.headers else None
            if not charset:
                charset = 'utf-8'
            return Response(exc.code, dict(exc.headers.items()) if exc.headers else {}, raw.decode(charset, errors='replace'), url)
        except urllib.error.URLError as exc:
            return Response(None, {}, '', url, f'urlerror: {exc.reason}')
        except Exception as exc:  # timeout, ssl, reset
            return Response(None, {}, '', url, f'error: {type(exc).__name__}: {exc}')


def parse_retry_after(value: str | None) -> float:
    """Parse Retry-After seconds or HTTP-date into seconds (>= 0)."""
    if not value:
        return 0.0
    text = str(value).strip()
    try:
        seconds = float(text)
        return max(0.0, seconds)
    except ValueError:
        pass
    try:
        when = email.utils.parsedate_to_datetime(text)
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        now = dt.datetime.now(dt.timezone.utc)
        return max(0.0, (when - now).total_seconds())
    except Exception:
        return 0.0


class _PageParser(HTMLParser):
    """Collect only the pieces needed for transient field extraction."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.jsonld = []
        self.text_parts = []
        self._skip_depth = 0
        self._in_jsonld = False
        self._jsonld_buf = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        ad = {str(k).lower(): (v or '') for k, v in attrs}
        if tag in ('script', 'style', 'noscript', 'svg', 'template'):
            if tag == 'script' and 'ld+json' in str(ad.get('type', '')).lower():
                self._in_jsonld = True
                self._jsonld_buf = []
            self._skip_depth += 1
            return
        if tag == 'meta':
            key = (ad.get('property') or ad.get('name') or ad.get('itemprop') or '').lower().strip()
            if key and ad.get('content'):
                self.meta[key] = ad['content']
            return
        if tag in ('p', 'div', 'br', 'li', 'h1', 'h2', 'h3', 'article', 'section', 'tr', 'td'):
            self.text_parts.append('\n')

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ('script', 'style', 'noscript', 'svg', 'template'):
            if self._in_jsonld:
                self.jsonld.append(''.join(self._jsonld_buf))
                self._in_jsonld = False
                self._jsonld_buf = []
            if self._skip_depth:
                self._skip_depth -= 1
            return
        if tag in ('p', 'div', 'li', 'h1', 'h2', 'h3', 'article', 'section', 'tr', 'td'):
            self.text_parts.append('\n')

    def handle_data(self, data):
        if self._in_jsonld:
            self._jsonld_buf.append(data)
            return
        if self._skip_depth:
            return
        if data:
            self.text_parts.append(data)

    def visible_text(self) -> str:
        raw = ''.join(self.text_parts)
        raw = html.unescape(raw)
        lines = [re.sub(r'\s+', ' ', ln).strip() for ln in raw.splitlines()]
        return '\n'.join(ln for ln in lines if ln)


def _iter_jsonld_objects(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _iter_jsonld_objects(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_jsonld_objects(item)


def _iso_day_from_text(text: str) -> str | None:
    if not text:
        return None
    m = re.search(r'\b(\d{4})-(\d{2})-(\d{2})[T\s]', str(text))
    if m:
        try:
            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            return d.isoformat()
        except ValueError:
            pass
    m = re.search(r'\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b', str(text), re.I)
    if m:
        try:
            return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
        except ValueError:
            pass
    m = re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})\b', str(text), re.I)
    if m:
        try:
            return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()
        except ValueError:
            pass
    m = re.search(r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b', str(text))
    if m:
        try:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1 <= d <= 31 and 1 <= mo <= 12:
                return dt.date(y, mo, d).isoformat()
        except ValueError:
            pass
    return None


def _find_explicit_day(text: str) -> str | None:
    """Find the first explicit calendar date in visible page text."""
    # Prefer full month-name dates; skip weekday-only relative words.
    patterns = [
        r'\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b',
        r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})\b',
        r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b',
    ]
    for pat in patterns:
        m = re.search(pat, text or '', re.I)
        if not m:
            continue
        if pat.startswith(r'\b(January'):
            try:
                return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()
            except ValueError:
                continue
        if '/' in pat:
            try:
                d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                if 1 <= d <= 31 and 1 <= mo <= 12:
                    return dt.date(y, mo, d).isoformat()
            except ValueError:
                continue
        try:
            return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
        except ValueError:
            continue
    return None


_NUM = r'\d[\d,]*(?:\.\d+)?'
_NUMBER_PATTERNS = [
    # $1.2 million, A$50, US$3bn
    ('currency', re.compile(r'(?:(?:A|US|U\.S\.|NZ|HK)\s*)?\$\s?(' + _NUM + r')\s*(million|billion|thousand|m|bn|k)?\b', re.I)),
    # 42 per cent / 42%
    ('percent', re.compile(r'(' + _NUM + r')\s*(?:%|per\s*cent\b|percent\b)', re.I)),
    # temperature
    ('temperature', re.compile(r'(-?' + _NUM + r')\s*(?:°\s*C\b|degrees?\s+Celsius\b)', re.I)),
    # speed / distance
    ('speed', re.compile(r'(' + _NUM + r')\s*(km/h|kph|mph)\b', re.I)),
    ('distance', re.compile(r'(' + _NUM + r')\s*(km|kilometres?|kilometers?|mm|cm|metres?|meters?|m)\b', re.I)),
    # duration
    ('duration', re.compile(r'(' + _NUM + r')\s*(seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b', re.I)),
    # counts with a noun
    ('count', re.compile(r'(' + _NUM + r')\s+(people|person|children|child|workers?|homes?|houses?|jobs?|patients?|cases?|deaths?|injuries?|officers?|residents?|animals?|hectares?|acres?|tonnes?|tons?|trips?|flights?|votes?|seats?)\b', re.I)),
]


def _clean_num(raw: str) -> tuple[str, float]:
    cleaned = raw.replace(',', '')
    try:
        return cleaned, float(cleaned)
    except ValueError:
        return cleaned, 0.0


def _normalize_number(kind: str, raw_num: str, suffix: str | None, raw: str) -> dict:
    value, num = _clean_num(raw_num)
    suffix_low = (suffix or '').lower()
    if kind == 'currency':
        mult = {'thousand': 1_000, 'k': 1_000, 'million': 1_000_000, 'm': 1_000_000,
                'billion': 1_000_000_000, 'bn': 1_000_000_000}.get(suffix_low, 1)
        if mult != 1:
            num *= mult
        shown = str(int(round(num))) if abs(num - round(num)) < 1e-6 else f'{num:.6g}'
        return {'kind': 'currency', 'value': shown, 'unit': 'dollars', 'raw': raw.strip()}
    if kind == 'percent':
        return {'kind': 'percent', 'value': value, 'unit': 'per_cent', 'raw': raw.strip()}
    if kind == 'temperature':
        return {'kind': 'temperature', 'value': value, 'unit': 'C', 'raw': raw.strip()}
    if kind == 'speed':
        return {'kind': 'speed', 'value': value, 'unit': 'km/h' if suffix_low != 'mph' else 'mph', 'raw': raw.strip()}
    if kind == 'distance':
        unit = suffix_low.lower()
        unit_map = {'kilometre': 'km', 'kilometres': 'km', 'kilometer': 'km', 'kilometers': 'km',
                    'metre': 'm', 'metres': 'm', 'meter': 'm', 'meters': 'm'}
        return {'kind': 'distance', 'value': value, 'unit': unit_map.get(unit, unit), 'raw': raw.strip()}
    if kind == 'duration':
        unit = suffix_low.rstrip('s')
        return {'kind': 'duration', 'value': value, 'unit': unit, 'raw': raw.strip()}
    if kind == 'count':
        unit = suffix_low.rstrip('s')
        return {'kind': 'count', 'value': value, 'unit': unit, 'raw': raw.strip()}
    return {'kind': kind, 'value': value, 'unit': suffix_low or 'count', 'raw': raw.strip()}


def extract_numbers(text: str, limit: int = 12) -> list[dict]:
    """Extract numbers that carry a unit from visible text, in text order."""
    found = []
    seen_spans = []
    for kind, pat in _NUMBER_PATTERNS:
        for m in pat.finditer(text or ''):
            start, end = m.span()
            if any(not (end <= a or start >= b) for a, b in seen_spans):
                continue
            seen_spans.append((start, end))
            suffix = m.group(2) if kind in ('currency', 'speed', 'distance', 'duration', 'count') else None
            item = _normalize_number(kind, m.group(1), suffix, m.group(0))
            item['_start'] = start
            found.append(item)
    found.sort(key=lambda x: x['_start'])
    out = []
    seen = set()
    for item in found:
        item.pop('_start', None)
        key = (item['kind'], item['value'], item['unit'])
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
        if len(out) >= limit:
            break
    return out


_PLACE_ALIASES = None


def _place_alias_regex():
    global _PLACE_ALIASES
    if _PLACE_ALIASES is not None:
        return _PLACE_ALIASES
    path = Path(__file__).with_name('subject_aliases.json')
    pairs = []
    try:
        data = json.load(open(path, encoding='utf-8'))
        for canon, entry in (data.get('entities') or {}).items():
            if entry.get('type') not in ('place', 'country'):
                continue
            for surface in entry.get('surfaces') or []:
                low = str(surface).strip().lower()
                if len(low) >= 3:
                    pairs.append((low, canon))
    except Exception:
        pairs = []
    pairs.sort(key=lambda x: -len(x[0]))
    lookup = {}
    for low, canon in pairs:
        lookup.setdefault(low, canon)
    pat = None
    if lookup:
        alt = '|'.join(re.escape(x) for x in sorted(lookup, key=len, reverse=True))
        pat = (re.compile(r'(?<![A-Za-z0-9])(?:' + alt + r')(?![A-Za-z0-9])', re.I), lookup)
    _PLACE_ALIASES = pat
    return pat


def extract_places(text: str, limit: int = 20) -> list[str]:
    """Return canonical place/country keys named verbatim on the page."""
    pair = _place_alias_regex()
    if not pair:
        return []
    pat, lookup = pair
    out = []
    seen = set()
    for m in pat.finditer(text or ''):
        key = lookup.get(m.group(0).lower())
        if key and key not in seen:
            seen.add(key)
            out.append(key)
            if len(out) >= limit:
                break
    return out


def extract_fields_from_html(html_text: str) -> dict:
    """Extract only structured fields (day, numbers, places) from one HTML page."""
    parser = _PageParser()
    try:
        parser.feed(html_text or '')
        parser.close()
    except Exception:
        pass
    meta = parser.meta
    visible = parser.visible_text()
    # Drop site chrome and subscription promos before field extraction. These lines
    # are not article text and often carry repeated offer numbers such as '35% off'.
    promo_tokens = (
        'subscribe', 'subscription', 'newsletter', 'sign up', 'sign in', 'log in',
        'new year offer', '% off', 'off now', 'free trial', 'download the app',
        'already a subscriber', 'advertisement', 'follow us', 'share this',
        'read more', 'related topics', 'most viewed', 'latest news', 'top stories',
        'today\'s paper', 'crossword', 'sudoku', 'horoscope', 'puzzles', 'weather',
        'terms of use', 'privacy policy', 'all rights reserved', 'copyright',
    )
    clean_lines = []
    for line in visible.splitlines():
        low_line = line.lower()
        if any(tok in low_line for tok in promo_tokens):
            continue
        if re.search(r'\$\s*\d[\d,.]*\s*(?:/|a|per)?\s*(?:week|month|day|year)', low_line):
            continue
        if 'billed' in low_line or 'minimum cost' in low_line or 'cancel anytime' in low_line:
            continue
        if low_line.startswith('save $') or low_line.startswith('save up to'):
            continue
        if re.fullmatch(r'\$?\d[\d,.]*\s*(?:%|m|bn|million|billion)?', line.strip(), re.I):
            continue
        if re.fullmatch(r'(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday),?\s+.*\d{1,2}.*', low_line) and len(line) < 70:
            continue
        clean_lines.append(line)
    article_text = '\n'.join(clean_lines)
    low_visible = visible.lower()
    # Paywall check first: never try to parse or bypass a paywalled page.
    # Note: some sites put isAccessibleForFree=false in JSON-LD site-wide even when
    # the served page shows the article; rely on visible paywall markers instead.
    jsonld_objs = []
    for raw in parser.jsonld:
        try:
            obj = json.loads(raw)
        except Exception:
            continue
        for node in _iter_jsonld_objects(obj):
            jsonld_objs.append(node)
    paywalled = any(marker in low_visible for marker in PAYWALL_MARKERS) \
        or str(meta.get('isaccessibleforfree', '')).lower() == 'false'
    if paywalled:
        return {'paywalled': True, 'fields': [], 'numbers': [], 'number': None, 'day': None, 'daySource': None, 'places': []}

    # Day: an explicit date inside a real article sentence first (site chrome
    # date lines are short and skipped), then JSON-LD/meta publication date.
    day = None
    day_source = None
    for line in article_text.splitlines():
        if len(line.split()) < 6:
            continue
        cand = _find_explicit_day(line)
        if cand and cand >= '2025-01-01':
            day, day_source = cand, 'visible'
            break
    for node in jsonld_objs if not day else []:
        for key in ('datePublished', 'dateCreated', 'dateModified'):
            cand = node.get(key)
            if cand:
                d = _iso_day_from_text(str(cand))
                if d:
                    day, day_source = d, 'jsonld'
                    break
        if day:
            break
    if not day:
        for key in ('article:published_time', 'datepublished', 'pubdate', 'og:published_time'):
            if meta.get(key):
                d = _iso_day_from_text(meta[key])
                if d:
                    day, day_source = d, 'meta'
                    break

    numbers = extract_numbers(article_text)
    # Drop year-like counts that come from legal/footer text (e.g. '2020, Person').
    numbers = [n for n in numbers if not (re.fullmatch(r'(?:19|20)\d{2}', str(n.get('value'))) and n.get('unit') in ('person', 'count'))]
    # Also use meta description when it adds a unit-bearing number and page text has none.
    if not numbers and meta.get('description'):
        numbers = extract_numbers(meta.get('description'))
    places = extract_places(article_text)
    fields = []
    if numbers:
        fields.append('number')
    if day:
        fields.append('day')
    if places:
        fields.append('place')
    return {
        'paywalled': False,
        'fields': fields,
        'numbers': numbers,
        'number': numbers[0] if numbers else None,
        'day': day,
        'daySource': day_source,
        'places': places,
    }


class FullTextFetcher:
    def __init__(self, client=None, min_interval: float = MIN_INTERVAL_SECONDS,
                 max_articles: int = DEFAULT_MAX_ARTICLES, max_seconds: float = DEFAULT_MAX_SECONDS,
                 timeout: int = DEFAULT_TIMEOUT, clock=None, sleeper=None, user_agent: str = USER_AGENT):
        self.client = client or UrllibClient()
        self.min_interval = float(min_interval)
        self.max_articles = int(max_articles)
        self.max_seconds = float(max_seconds)
        self.timeout = timeout
        self.clock = clock or time.monotonic
        self.sleeper = sleeper or time.sleep
        self.user_agent = user_agent
        self._last_request_at: float | None = None
        self._started_at = self.clock()
        self._robots: dict[str, dict] = {}
        self.requests: list[dict] = []
        self.stopped_reason: str | None = None
        self.retry_after: float = 0.0
        self.hosts_stopped: set[str] = set()
        self._article_requests = 0

    def _headers(self) -> dict:
        return {
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-AU,en;q=0.9',
            'Cache-Control': 'no-cache',
        }

    def _pace(self) -> None:
        now = self.clock()
        if self._last_request_at is not None:
            wait = self.min_interval - (now - self._last_request_at)
            if wait > 0:
                self.sleeper(wait)
                now = self._last_request_at + wait
        self._last_request_at = now

    def _over_budget(self) -> bool:
        return (self.clock() - self._started_at) > self.max_seconds

    def _request(self, url: str, kind: str) -> Response:
        host = _host_of(url)
        if self.stopped_reason:
            return Response(None, {}, '', url, 'run_stopped')
        if host in self.hosts_stopped:
            return Response(None, {}, '', url, 'host_stopped')
        if self._over_budget():
            self.stopped_reason = 'time_budget_exhausted'
            return Response(None, {}, '', url, 'time_budget_exhausted')
        self._pace()
        self.requests.append({'url': url, 'kind': kind, 'at': self.clock()})
        resp = self.client.get(url, headers=self._headers(), timeout=self.timeout)
        if resp.status in (403, 429):
            self.stopped_reason = 'forbidden_403' if resp.status == 403 else 'rate_limited_429'
            self.hosts_stopped.add(host)
            self.retry_after = parse_retry_after(resp.headers.get('retry-after')) if resp.status == 429 else self.retry_after
        return resp

    def _check_robots(self, url: str) -> tuple[bool, str | None]:
        p = urllib.parse.urlparse(url)
        host = (p.hostname or '').lower()
        if host in self._robots:
            entry = self._robots[host]
            if entry['state'] == 'blocked':
                return False, entry.get('reason') or 'robots_blocked'
            rp = entry.get('rp')
            if rp is not None and not rp.can_fetch(self.user_agent, url):
                return False, 'robots_disallowed'
            return True, None
        robots_url = f'{p.scheme or "https"}://{p.netloc}/robots.txt'
        resp = self._request(robots_url, 'robots')
        if self.stopped_reason:
            self._robots[host] = {'state': 'blocked', 'reason': self.stopped_reason}
            return False, self.stopped_reason
        if resp.status == 200:
            rp = urllib.robotparser.RobotFileParser()
            rp.parse((resp.text or '').splitlines())
            self._robots[host] = {'state': 'ok', 'rp': rp}
            if not rp.can_fetch(self.user_agent, url):
                return False, 'robots_disallowed'
            return True, None
        if resp.status in (401, 403, 429):
            self._robots[host] = {'state': 'blocked', 'reason': f'robots_http_{resp.status}'}
            return False, f'robots_http_{resp.status}'
        if resp.status == 404:
            # Standard robots.txt absence means crawling is allowed.
            self._robots[host] = {'state': 'ok', 'rp': None}
            return True, None
        if resp.status is not None and resp.status >= 500:
            self._robots[host] = {'state': 'blocked', 'reason': f'robots_http_{resp.status}'}
            return False, f'robots_http_{resp.status}'
        # Network error / timeout on robots: be conservative and skip the host.
        self._robots[host] = {'state': 'blocked', 'reason': resp.error or 'robots_unavailable'}
        return False, resp.error or 'robots_unavailable'

    def fetch_article(self, article: dict) -> dict:
        link = str(article.get('link') or '').strip()
        outlet = str(article.get('outlet') or '').strip() or outlet_for_url(link)
        out = {
            'link': link,
            'outlet': outlet,
            'status': 'skipped',
            'fetchedAt': _utc_now(),
            'httpStatus': None,
            'number': None,
            'numbers': [],
            'day': None,
            'daySource': None,
            'places': [],
        }
        if not link or outlet not in ALLOWED_OUTLETS:
            out['status'] = 'blocked_outlet'
            return out
        if not domain_allowed(link, outlet):
            out['status'] = 'blocked_domain'
            return out
        if self.stopped_reason:
            out['status'] = 'run_stopped'
            out['reason'] = self.stopped_reason
            return out
        if self._over_budget():
            self.stopped_reason = 'time_budget_exhausted'
            out['status'] = 'run_stopped'
            out['reason'] = self.stopped_reason
            return out
        if self._article_requests >= self.max_articles:
            out['status'] = 'skipped_cap'
            return out
        allowed, why = self._check_robots(link)
        if not allowed:
            out['status'] = why or 'robots_disallowed'
            out['reason'] = why
            return out
        if self.stopped_reason:
            out['status'] = 'run_stopped'
            out['reason'] = self.stopped_reason
            return out
        self._article_requests += 1
        resp = self._request(link, 'article')
        out['httpStatus'] = resp.status
        if self.stopped_reason and resp.status in (403, 429):
            out['status'] = 'forbidden_403' if resp.status == 403 else 'rate_limited_429'
            out['reason'] = self.stopped_reason
            out['retryAfter'] = self.retry_after
            return out
        if resp.status == 503:
            wait = parse_retry_after(resp.headers.get('retry-after'))
            if wait > 0:
                out['retryAfter'] = wait
                if wait > max(0.0, self.max_seconds - (self.clock() - self._started_at)):
                    self.stopped_reason = 'retry_after_too_long'
                    out['status'] = 'run_stopped'
                    out['reason'] = self.stopped_reason
                    return out
                self.sleeper(wait)
            resp = self._request(link, 'article_retry')
            out['httpStatus'] = resp.status
        if resp.status in (403, 429):
            out['status'] = 'forbidden_403' if resp.status == 403 else 'rate_limited_429'
            out['reason'] = self.stopped_reason
            out['retryAfter'] = self.retry_after
            return out
        if resp.status != 200:
            out['status'] = 'http_error'
            out['reason'] = resp.error or f'http_{resp.status}'
            return out
        parsed = extract_fields_from_html(resp.text or '')
        if parsed.get('paywalled'):
            out['status'] = 'paywalled'
            return out
        out.update({
            'status': 'ok',
            'number': parsed.get('number'),
            'numbers': parsed.get('numbers') or [],
            'day': parsed.get('day'),
            'daySource': parsed.get('daySource'),
            'places': parsed.get('places') or [],
        })
        return out

    def fetch_many(self, articles: list[dict], limit: int | None = None) -> list[dict]:
        """Fetch eligible articles in input order up to cap/budget; never News Corp."""
        cap = self.max_articles if limit is None else min(self.max_articles, int(limit))
        results = []
        for art in articles:
            if self.stopped_reason or self._over_budget():
                break
            link = str(art.get('link') or '')
            outlet = str(art.get('outlet') or '')
            if outlet not in ALLOWED_OUTLETS or not domain_allowed(link, outlet):
                continue
            if len([r for r in results if r.get('status') not in ('blocked_domain', 'blocked_outlet')]) >= cap:
                break
            rec = self.fetch_article(art)
            results.append(rec)
            if rec.get('status') == 'run_stopped':
                break
        return results


def write_cache(results: list[dict], out_path: str | Path) -> dict:
    """Write extracted fields only; never any article body or HTML."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'generatedAt': _utc_now(),
        'outlets': sorted(ALLOWED_OUTLETS),
        'blockedDomains': list(NEWS_CORP_BLOCKED_DOMAINS),
        'articles': {r['link']: r for r in results if r.get('link')},
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return payload


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Fetch extracted fields (numbers, day) from five allowed outlets only.')
    ap.add_argument('--data-dir', default='/tmp/live2')
    ap.add_argument('--out', default='/tmp/event_2b_fulltext_cache.json')
    ap.add_argument('--max-articles', type=int, default=DEFAULT_MAX_ARTICLES)
    ap.add_argument('--max-seconds', type=float, default=DEFAULT_MAX_SECONDS)
    args = ap.parse_args(argv)
    idx = json.load(open(Path(args.data_dir) / 'index.json', encoding='utf-8'))
    articles = []
    for shard in idx.get('shards', []):
        doc = json.load(open(Path(args.data_dir) / 'shards' / shard['file'].replace('/', '__'), encoding='utf-8'))
        articles.extend(doc.get('articles') or [])
    eligible = [a for a in articles if a.get('outlet') in ALLOWED_OUTLETS and domain_allowed(a.get('link') or '', a.get('outlet'))]
    fetcher = FullTextFetcher(max_articles=args.max_articles, max_seconds=args.max_seconds)
    results = fetcher.fetch_many(eligible)
    payload = write_cache(results, args.out)
    summary = {
        'eligible': len(eligible),
        'requested': sum(1 for r in results if r.get('httpStatus') is not None),
        'ok': sum(1 for r in results if r.get('status') == 'ok'),
        'withNumber': sum(1 for r in results if r.get('number')),
        'withDay': sum(1 for r in results if r.get('day')),
        'withPlace': sum(1 for r in results if r.get('places')),
        'stoppedReason': fetcher.stopped_reason,
        'out': args.out,
    }
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
