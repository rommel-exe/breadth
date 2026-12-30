#!/usr/bin/env python3
"""Fetch article pages and store readable body text in a sidecar.

This module is deliberately independent of the grouping engine and of the
live shard writer. It never writes to docs/data/index.json or docs/data/stories.
Body text belongs in the gzipped JSONL sidecar under docs/data/bodytext/.

Fetch rules:
- real browser User-Agent, Accept and Accept-Language headers
- per-host delay of at least 1 second (start to start)
- short timeout (10 seconds by default)
- at most 2 retries per URL for transient network/5xx failures
- one URL job per URL per run (duplicate URLs are never fetched again)
- a wall-clock run cap so a run stays under about 4 minutes on Actions
"""
from __future__ import annotations

import datetime as dt
import gzip
import html
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT / 'docs' / 'data' / 'bodytext'

USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
)
HEADERS = {
    'User-Agent': USER_AGENT,
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-AU,en;q=0.9',
    'Cache-Control': 'no-cache',
    'Upgrade-Insecure-Requests': '1',
}

MIN_HOST_DELAY = 1.0
DEFAULT_TIMEOUT = 10
MAX_RETRIES = 2
MAX_CHARS = 8000
DEFAULT_MAX_SECONDS = 210.0
DEFAULT_MAX_AGE_HOURS = 48
PAYWALL_SHORT_CHARS = 1200
MIN_BODY_CHARS = 40
MAX_HTML_BYTES = 2_000_000

STATUSES = (
    'ok',
    'blocked_bot',
    'paywall',
    'no_article',
    'empty',
    'error',
    'not_attempted',
)

TEXT_KINDS = ('full', 'standfirst', 'none')

# URL paths and page markers for pages that are not articles: photo galleries,
# cartoons, video pages and live indexes. Used only when no body text is found.
NON_ARTICLE_PATH_RE = re.compile(
    r'(?:^|/)(?:gallery|galleries|videos?|cartoons?)(?:/|$|[-_])'
    r'|(?:^|/)(?:live|live-coverage|live-index|live-news)(?:/|$)'
    r'|best-of-cartoons|cartoons-of-the-week',
    re.I,
)
NO_ARTICLE_HTML_RE = re.compile(
    r'(?i)(?:"@type"\s*:\s*"(?:ImageGallery|Gallery|VideoObject)"'
    r'|data-component=["\'][^"\']*(?:gallery|video|cartoon|live-blog|live-index)'
    r'|class=["\'][^"\']*\b(?:photo-gallery|image-gallery|gallery-page|cartoon-gallery|video-page|live-index)\b)'
)
NO_ARTICLE_TITLE_MARKERS = (
    'cartoon',
    'photo gallery',
    'photos of the day',
    'best photographs',
    'picture gallery',
    'photo essay',
)

PAYWALL_MARKERS = (
    'subscribe to continue',
    'subscribe to read',
    'subscribe to keep reading',
    'subscribe now',
    'already a subscriber',
    'sign in to continue',
    'log in to continue',
    'this article is for subscribers',
    'to continue reading',
    'create a free account',
    'members only',
    'paywall',
)

MIN_SECTION_CHARS = 120
MIN_PARAGRAPH_CHARS = 40
JSONLD_SCRIPT_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.I | re.S,
)
TITLE_RE = re.compile(r'<title[^>]*>(.*?)</title>', re.I | re.S)
OG_TITLE_RE = re.compile(
    r'<meta[^>]+(?:property|name)=["\']og:title["\'][^>]*>', re.I
)
TITLE_ATTR_RE = re.compile(r'content=["\']([^"\']*)["\']', re.I)
H1_RE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.I | re.S)
DESCRIPTION_RE = re.compile(
    r'<meta[^>]+(?:name|property)=["\'](?:description|og:description)["\'][^>]*>', re.I
)

# Elements that never hold readable article body text.
SKIP_TAGS = frozenset({
    'script', 'style', 'noscript', 'svg', 'template', 'nav', 'footer',
    'header', 'aside', 'form', 'button', 'iframe', 'menu', 'dialog',
    'head', 'title',
})

# Class/id fragments that mark site chrome, share bars and comments.
SKIP_ATTR_RE = re.compile(
    r'(?:\b|[-_])(?:share|sharing|social|comment|comments|related|recommend|'
    r'promo|promotion|newsletter|subscribe|subscription|paywall|advert|'
    r'advertisement|sponsor|sidebar|cookie|consent|popup|modal|nav|navbar|'
    r'menu|footer|header|toolbar|breadcrumb|pagination|skip-link|'
    r'outbrain|taboola|most-viewed|most-read|read-more|signup)(?:\b|[-_])',
    re.I,
)

# Classes that commonly wrap the real article body.
CONTENT_ATTR_RE = re.compile(
    r'(?:article[-_]?body|articlebody|article[-_]?content|article[-_]?text|'
    r'story[-_]?body|story[-_]?content|story[-_]?text|entry[-_]?content|'
    r'post[-_]?content|body[-_]?copy|main[-_]?content|rich[-_]?text|'
    r'news[-_]?content|content[-_]?body|text[-_]?content|article__body)',
    re.I,
)

ARTICLE_TAGS = frozenset({'article'})

# Nine metro mastheads share the same server-rendered article template.
NINE_HOSTS = (
    'smh.com.au',
    'theage.com.au',
    'brisbanetimes.com.au',
    'watoday.com.au',
)

# Chrome and prompt fragments to drop inside the Nine article container.
NINE_SKIP_ATTR_RE = re.compile(
    r'(?:\b|[-_])(?:share|sharing|social|comment|comments|related|recommend|'
    r'promo|promotion|newsletter|subscribe|subscription|advert|advertisement|'
    r'sponsor|sidebar|cookie|consent|popup|modal|nav|navbar|menu|footer|header|'
    r'toolbar|breadcrumb|pagination|skip-link|outbrain|taboola|most-viewed|'
    r'most-read|read-more|signup|noprint|prompt|piano|meter|toaster|'
    r'reg-wall|register-wall|gift)(?:\b|[-_])',
    re.I,
)

NINE_SKIP_TAGS = SKIP_TAGS - {'header'}

NINE_DROP_PREFIXES = (
    'updated ',
    'save you have reached',
    'remove items from your saved list',
    'gift icon',
    'gift ',
    "you've used all of your gift articles",
    '3 more will become available',
    'share a a a',
    'advertisement',
    'brought to you by',
)

DROP_LINE_PATTERNS = (
    re.compile(r'^(?:share|share this|share on|share via|follow us|follow @)\b', re.I),
    re.compile(r'^(?:advertisement|advertising|sponsored|promoted)\b', re.I),
    re.compile(r'^(?:subscribe|sign up|sign in|log in|register)\b.{0,80}$', re.I),
    re.compile(r'^(?:read more|related|see also|you may also like|most viewed|most read)\b', re.I),
    re.compile(r'^(?:comments?|leave a comment|join the conversation)\b', re.I),
    re.compile(r'^(?:loading|skip to content|back to top|menu)\b', re.I),
)


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def host_of(url: str) -> str:
    try:
        return (urllib.parse.urlparse(str(url or '').strip()).hostname or '').lower()
    except Exception:
        return ''


def clean_text(value: str) -> str:
    return re.sub(r'\s+', ' ', html.unescape(str(value or ''))).strip()


class _BodyParser(HTMLParser):
    """Collect paragraph text with context: article, content class, parent."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[dict] = []
        self.paragraphs: list[dict] = []
        self.all_parts: list[str] = []
        self.content_parts: list[str] = []
        self._elem_id = 0
        self._p_buffer: list[str] | None = None
        self._p_meta: dict | None = None

    def _current_skip(self) -> bool:
        return bool(self.stack and self.stack[-1]['skip'])

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        ad = {str(k).lower(): str(v or '') for k, v in attrs}
        parent = self.stack[-1] if self.stack else None
        inherited_skip = bool(parent and parent['skip'])
        attr_text = f"{ad.get('class', '')} {ad.get('id', '')}"
        skip_here = (
            tag in SKIP_TAGS
            or bool(SKIP_ATTR_RE.search(attr_text))
            or ('hidden' in ad)
        )
        skip = inherited_skip or skip_here
        self._elem_id += 1
        entry = {
            'tag': tag,
            'eid': self._elem_id,
            'skip': skip,
            'in_article': (parent['in_article'] if parent else False) or tag in ARTICLE_TAGS,
            'in_content': (parent['in_content'] if parent else False)
            or bool(CONTENT_ATTR_RE.search(attr_text)),
        }
        self.stack.append(entry)
        if not skip and tag in ('p',):
            parent_eid = parent['eid'] if parent else 0
            p_parent = None
            if parent and parent['tag'] in ('p',):
                p_parent = parent.get('p_parent')
            self._p_buffer = []
            self._p_meta = {
                'in_article': entry['in_article'],
                'in_content': entry['in_content'],
                'parent': p_parent if p_parent is not None else parent_eid,
                'tag': tag,
            }
        if not skip and tag in ('div', 'article', 'section', 'main', 'li', 'h1', 'h2', 'h3', 'h4', 'br', 'tr', 'blockquote'):
            self.all_parts.append('\n')
            if entry['in_article'] or entry['in_content'] or tag == 'main':
                self.content_parts.append('\n')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == 'p' and self._p_buffer is not None:
            self._finish_paragraph()
        if tag in ('div', 'article', 'section', 'main', 'li', 'h1', 'h2', 'h3', 'h4', 'tr', 'blockquote') and not self._current_skip():
            self.all_parts.append('\n')
            if self.stack and (
                self.stack[-1].get('in_article')
                or self.stack[-1].get('in_content')
                or self.stack[-1].get('tag') == 'main'
            ):
                self.content_parts.append('\n')
        # Pop to the nearest matching tag. Tolerates unclosed tags.
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]['tag'] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self._current_skip():
            return
        if data:
            self.all_parts.append(data)
            if self.stack and (
                self.stack[-1].get('in_article')
                or self.stack[-1].get('in_content')
                or self.stack[-1].get('tag') == 'main'
            ):
                self.content_parts.append(data)
            if self._p_buffer is not None:
                self._p_buffer.append(data)

    def handle_comment(self, data):
        return

    def _finish_paragraph(self):
        text = clean_text(''.join(self._p_buffer or []))
        if text and self._p_meta:
            self.paragraphs.append({'text': text, **self._p_meta})
        self._p_buffer = None
        self._p_meta = None

    def close(self):
        super().close()
        if self._p_buffer is not None:
            self._finish_paragraph()

    def visible_text(self) -> str:
        raw = ''.join(self.all_parts)
        lines = [clean_text(line) for line in raw.splitlines()]
        return '\n'.join(line for line in lines if line)

    def content_text(self) -> str:
        raw = ''.join(self.content_parts)
        lines = [clean_text(line) for line in raw.splitlines()]
        return '\n'.join(line for line in lines if line)


def extract_title(page_html: str) -> str:
    """Return the page title, preferring og:title, then <title>."""
    for meta in OG_TITLE_RE.finditer(page_html or ''):
        match = TITLE_ATTR_RE.search(meta.group(0))
        if match:
            title = clean_text(re.sub(r'<[^>]+>', ' ', match.group(1)))
            if title:
                return title
    match = TITLE_RE.search(page_html or '')
    if match:
        title = clean_text(re.sub(r'<[^>]+>', ' ', match.group(1)))
        if title:
            return title
    match = H1_RE.search(page_html or '')
    if match:
        title = clean_text(re.sub(r'<[^>]+>', ' ', match.group(1)))
        if title:
            return title
    return ''


def is_nine_host(host: str) -> bool:
    host = str(host or '').lower().strip('.')
    return any(host == domain or host.endswith('.' + domain) for domain in NINE_HOSTS)


def _normalize_match(value: str) -> str:
    return clean_text(value or '').lower()


def extract_descriptions(page_html: str) -> list[str]:
    """Return standfirst/description strings from meta tags and JSON-LD."""
    out: list[str] = []
    for meta in DESCRIPTION_RE.finditer(page_html or ''):
        match = TITLE_ATTR_RE.search(meta.group(0))
        if match:
            text = clean_text(match.group(1))
            if text:
                out.append(text)
    for body in _jsonld_descriptions(page_html):
        text = clean_text(body)
        if text:
            out.append(text)
    return out


def matches_description(body_text: str, page_html: str) -> bool:
    """True when the extracted text is the page standfirst or description."""
    body = _normalize_match(body_text)
    if not body or len(body) > PAYWALL_SHORT_CHARS:
        return False
    return any(_normalize_match(desc) == body for desc in extract_descriptions(page_html))


class _NineBodyParser(HTMLParser):
    """Collect <p> text inside <main>, keeping the Nine article wrapper."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[dict] = []
        self.paragraphs: list[str] = []
        self.details: list[dict] = []
        self._p_buffer: list[str] | None = None
        self._p_in_header = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        ad = {str(k).lower(): str(v or '') for k, v in attrs}
        parent = self.stack[-1] if self.stack else None
        attr_text = f"{ad.get('class', '')} {ad.get('id', '')}"
        skip_here = (
            tag in NINE_SKIP_TAGS
            or bool(NINE_SKIP_ATTR_RE.search(attr_text))
            or ('hidden' in ad)
        )
        entry = {
            'tag': tag,
            'skip': bool(parent and parent['skip']) or skip_here,
            'in_main': (parent['in_main'] if parent else False) or tag == 'main',
            'in_header': (parent['in_header'] if parent else False) or tag == 'header',
        }
        self.stack.append(entry)
        if not entry['skip'] and entry['in_main'] and tag == 'p':
            self._p_buffer = []
            self._p_in_header = entry['in_header']

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def _finish_p(self):
        text = clean_text(''.join(self._p_buffer or []))
        if text:
            self.paragraphs.append(text)
            self.details.append({'text': text, 'in_header': self._p_in_header})
        self._p_buffer = None

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == 'p' and self._p_buffer is not None:
            self._finish_p()
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]['tag'] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self._p_buffer is not None and data:
            self._p_buffer.append(data)

    def close(self):
        super().close()
        if self._p_buffer is not None:
            self._finish_p()


def _nine_drop_line(text: str) -> bool:
    low = text.strip().lower()
    if _drop_line(low):
        return True
    return any(low.startswith(prefix) for prefix in NINE_DROP_PREFIXES)


def extract_nine_body_info(page_html: str, max_chars: int = MAX_CHARS) -> tuple[str, bool]:
    """Return (body text, standfirst_only) for a Nine template page."""
    parser = _NineBodyParser()
    try:
        parser.feed(page_html or '')
        parser.close()
    except Exception:
        pass
    details = [
        item for item in parser.details
        if len(item['text']) >= MIN_PARAGRAPH_CHARS and not _nine_drop_line(item['text'])
    ]
    markup_text = '\n\n'.join(item['text'] for item in details)
    markup_intro_only = bool(details) and not any(not item['in_header'] for item in details)
    bodies = _jsonld_article_bodies(page_html)
    jsonld_text = max(bodies, key=len) if bodies else ''
    if len(jsonld_text) > len(markup_text):
        text = jsonld_text
        standfirst_only = False
    else:
        text = markup_text
        standfirst_only = markup_intro_only
    if not text.strip():
        text = extract_body(page_html, max_chars=max_chars)
        standfirst_only = False
    text = text.strip()
    if len(text) > max_chars:
        text = text[:max_chars]
    if standfirst_only and len(text) > PAYWALL_SHORT_CHARS:
        standfirst_only = False
    return text, standfirst_only


def extract_nine_body(page_html: str, max_chars: int = MAX_CHARS) -> str:
    """Extract Nine article body from JSON-LD articleBody or body markup."""
    return extract_nine_body_info(page_html, max_chars=max_chars)[0]


def _jsonld_article_bodies(page_html: str) -> list[str]:
    """Return articleBody strings found in JSON-LD script blocks."""
    bodies: list[str] = []

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key.lower() == 'articlebody' and isinstance(value, str):
                    text = html.unescape(value)
                    lines = [clean_text(line) for line in text.splitlines()]
                    joined = '\n'.join(line for line in lines if line)
                    if joined:
                        bodies.append(joined)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for match in JSONLD_SCRIPT_RE.finditer(page_html or ''):
        try:
            obj = json.loads(match.group(1).strip())
        except Exception:
            continue
        walk(obj)
    return bodies


def _jsonld_descriptions(page_html: str) -> list[str]:
    """Return description strings found in JSON-LD script blocks."""
    out: list[str] = []

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key.lower() == 'description' and isinstance(value, str):
                    out.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for match in JSONLD_SCRIPT_RE.finditer(page_html or ''):
        try:
            obj = json.loads(match.group(1).strip())
        except Exception:
            continue
        walk(obj)
    return out


def _drop_line(text: str) -> bool:
    low = text.strip().lower()
    if not low:
        return True
    return any(pattern.match(low) for pattern in DROP_LINE_PATTERNS)


def _join_paragraphs(paragraphs: list[dict]) -> str:
    texts = []
    for item in paragraphs:
        text = clean_text(item.get('text', ''))
        if text and not _drop_line(text):
            texts.append(text)
    return '\n\n'.join(texts)


def extract_body(page_html: str, max_chars: int = MAX_CHARS) -> str:
    """Return readable article body text, capped at max_chars.

    Prefer paragraphs inside <article>; then paragraphs inside known content
    classes; then the largest run of <p> tags in one parent; then visible text
    when the page has no <p> tags. Scripts, styles, nav, share bars and
    comments are removed before extraction. The first max_chars characters are
    kept.
    """
    parser = _BodyParser()
    try:
        parser.feed(page_html or '')
        parser.close()
    except Exception:
        pass
    paragraphs = parser.paragraphs or []
    text = ''

    article_paras = [p for p in paragraphs if p.get('in_article') and len(p['text']) >= MIN_PARAGRAPH_CHARS]
    article_text = _join_paragraphs(article_paras)
    if len(article_text) >= MIN_SECTION_CHARS:
        text = article_text

    if not text:
        content_paras = [p for p in paragraphs if p.get('in_content') and len(p['text']) >= MIN_PARAGRAPH_CHARS]
        content_text = _join_paragraphs(content_paras)
        if len(content_text) >= MIN_SECTION_CHARS:
            text = content_text

    if not text:
        # Largest run of <p> tags: the parent element with the most total
        # paragraph text, ignoring tiny chrome lines.
        usable = [p for p in paragraphs if len(p['text']) >= MIN_PARAGRAPH_CHARS]
        if usable:
            grouped: dict[int, list[dict]] = {}
            for para in usable:
                grouped.setdefault(int(para.get('parent') or 0), []).append(para)
            best = max(
                grouped.values(),
                key=lambda items: (sum(len(p['text']) for p in items), len(items)),
            )
            candidate = _join_paragraphs(best)
            if len(candidate) >= MIN_SECTION_CHARS:
                text = candidate

    if not text:
        # Some pages ship the body only in JSON-LD articleBody.
        bodies = _jsonld_article_bodies(page_html)
        if bodies:
            longest = max(bodies, key=len)
            if len(longest) >= MIN_PARAGRAPH_CHARS:
                text = longest

    if not text:
        # Pages without <p> tags: fall back only to text inside article,
        # content-class or main containers, so site chrome is never used.
        lines = [line for line in parser.content_text().splitlines() if not _drop_line(line)]
        text = '\n'.join(lines)

    text = text.strip()
    if len(text) > max_chars:
        text = text[:max_chars]
    return text


def is_paywall(body_text: str, page_text: str) -> bool:
    """Paywall = a short body plus a small list of subscription strings."""
    if len(body_text or '') >= PAYWALL_SHORT_CHARS:
        return False
    low = (page_text or '').lower()
    return any(marker in low for marker in PAYWALL_MARKERS)


def is_non_article_page(url: str, page_html: str = '', title: str = '') -> bool:
    """True for gallery, cartoon, video or live-index pages, not articles."""
    try:
        path = urllib.parse.urlparse(str(url or '').strip()).path
    except Exception:
        path = ''
    if path and NON_ARTICLE_PATH_RE.search(path):
        return True
    title_text = str(title or extract_title(page_html or '')).strip().lower()
    if title_text:
        if any(marker in title_text for marker in NO_ARTICLE_TITLE_MARKERS):
            return True
        if re.match(r'^(?:video|watch|live)\s*[:\-|]', title_text):
            return True
    if page_html and NO_ARTICLE_HTML_RE.search(page_html):
        return True
    return False


def page_visible_text(page_html: str) -> str:
    parser = _BodyParser()
    try:
        parser.feed(page_html or '')
        parser.close()
    except Exception:
        pass
    # Include skipped chrome too, because paywall prompts often sit in a modal
    # or overlay that is removed from the body text.
    raw = re.sub(r'<(script|style|noscript)[^>]*>.*?</\1>', ' ', page_html or '', flags=re.I | re.S)
    raw = re.sub(r'<[^>]+>', ' ', raw)
    return clean_text(parser.visible_text() + ' ' + html.unescape(raw))


class Response:
    def __init__(self, status: int | None, headers: dict | None = None, text: str = '',
                 url: str = '', error: str | None = None):
        self.status = status
        self.headers = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        self.text = text
        self.url = url
        self.error = error


class UrllibClient:
    """Minimal HTTP client with browser headers and no cookie jar."""

    def get(self, url: str, headers: dict | None = None, timeout: float = DEFAULT_TIMEOUT) -> Response:
        req = urllib.request.Request(url, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read(MAX_HTML_BYTES)
                charset = resp.headers.get_content_charset() or 'utf-8'
                body = raw.decode(charset, errors='replace')
                return Response(int(resp.status), dict(resp.headers.items()), body, resp.geturl())
        except urllib.error.HTTPError as exc:
            raw = b''
            try:
                raw = exc.read(200_000)
            except Exception:
                pass
            charset = exc.headers.get_content_charset() if exc.headers else None
            if not charset:
                charset = 'utf-8'
            return Response(
                int(exc.code),
                dict(exc.headers.items()) if exc.headers else {},
                raw.decode(charset, errors='replace'),
                exc.geturl() if hasattr(exc, 'geturl') else url,
                f'http_{exc.code}',
            )
        except urllib.error.URLError as exc:
            return Response(None, {}, '', url, f'urlerror: {exc.reason}')
        except Exception as exc:  # timeout, ssl, reset
            return Response(None, {}, '', url, f'error: {type(exc).__name__}: {exc}')


def make_record(
    url: str,
    status: str,
    *,
    http_status: int | None = None,
    final_url: str = '',
    content_type: str = '',
    fetched_at: str | None = None,
    chars: int = 0,
    text: str = '',
    error: str | None = None,
    outlet: str | None = None,
    title: str = '',
    teaser_chars: int = 0,
    text_kind: str = 'full',
) -> dict:
    if status not in STATUSES:
        raise ValueError(f'unknown body text status: {status}')
    if text_kind not in TEXT_KINDS:
        raise ValueError(f'unknown text kind: {text_kind}')
    # Keep text for ok rows and for standfirst-only paywall rows. Never store
    # text for other paywall, blocked, no-article or error rows.
    if status != 'ok' and text_kind != 'standfirst':
        text = ''
        chars = 0
    if text_kind == 'none':
        text = ''
        chars = 0
    if not text.strip():
        text = ''
        text_kind = 'none'
        chars = 0
        # An ok row must carry text. Never store ok with an empty body.
        if status == 'ok':
            status = 'error'
            error = error or 'empty'
    elif text and not chars:
        chars = len(text)
    record = {
        'url': str(url or ''),
        'status': status,
        'http_status': http_status,
        'final_url': final_url or str(url or ''),
        'content_type': content_type or '',
        'fetched_at': fetched_at,
        'chars': int(chars),
        'text': text,
        'title': title,
        'teaser_chars': int(teaser_chars),
        'text_kind': text_kind,
    }
    if outlet:
        record['outlet'] = outlet
    if error:
        record['error'] = str(error)[:300]
    return record


class BodyTextFetcher:
    def __init__(
        self,
        client=None,
        *,
        min_host_delay: float = MIN_HOST_DELAY,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = MAX_RETRIES,
        max_seconds: float = DEFAULT_MAX_SECONDS,
        max_chars: int = MAX_CHARS,
        clock=None,
        sleeper=None,
        user_agent: str = USER_AGENT,
    ):
        self.client = client or UrllibClient()
        self.min_host_delay = max(MIN_HOST_DELAY, float(min_host_delay))
        self.timeout = float(timeout)
        self.max_retries = max(0, min(MAX_RETRIES, int(max_retries)))
        self.max_seconds = float(max_seconds)
        self.max_chars = int(max_chars)
        self.clock = clock or time.monotonic
        self.sleeper = sleeper or time.sleep
        self.user_agent = user_agent
        self._started_at = self.clock()
        self._last_host_start: dict[str, float] = {}
        self._seen_urls: set[str] = set()
        self._records: dict[str, dict] = {}
        self.requests = 0

    def headers(self) -> dict:
        out = dict(HEADERS)
        out['User-Agent'] = self.user_agent
        return out

    def _pace(self, host: str) -> None:
        last = self._last_host_start.get(host)
        if last is not None:
            wait = self.min_host_delay - (self.clock() - last)
            if wait > 0:
                self.sleeper(wait)
        self._last_host_start[host] = self.clock()

    def _over_budget(self) -> bool:
        return (self.clock() - self._started_at) >= self.max_seconds

    def _request(self, url: str) -> Response:
        host = host_of(url)
        self._pace(host)
        self.requests += 1
        return self.client.get(url, headers=self.headers(), timeout=self.timeout)

    def fetch(self, url: str, outlet: str | None = None) -> dict:
        url = str(url or '').strip()
        if not url:
            return make_record(url, 'not_attempted', error='empty_url', outlet=outlet)
        if url in self._seen_urls:
            # Hard cap: one URL job per URL per run.
            return self._records.get(url) or make_record(url, 'not_attempted', error='duplicate_url', outlet=outlet)
        self._seen_urls.add(url)
        if self._over_budget():
            record = make_record(url, 'not_attempted', fetched_at=None, final_url=url,
                                 error='run_time_budget', outlet=outlet)
            self._records[url] = record
            return record

        last_resp = None
        for attempt in range(self.max_retries + 1):
            if self._over_budget():
                record = make_record(url, 'not_attempted', fetched_at=None, final_url=url,
                                     error='run_time_budget', outlet=outlet)
                self._records[url] = record
                return record
            resp = self._request(url)
            last_resp = resp
            transient = resp.status is None or (resp.status is not None and 500 <= resp.status <= 599)
            if transient and attempt < self.max_retries:
                continue
            break

        resp = last_resp
        fetched_at = now_utc()
        content_type = resp.headers.get('content-type', '') if resp else ''
        final_url = (resp.url if resp else '') or url
        status_code = resp.status if resp else None
        http_status = int(status_code) if isinstance(status_code, int) else None

        if status_code in (403, 429):
            record = make_record(url, 'blocked_bot', http_status=http_status, final_url=final_url,
                                 content_type=content_type, fetched_at=fetched_at,
                                 error=resp.error or f'http_{status_code}', outlet=outlet)
        elif status_code is None:
            record = make_record(url, 'error', http_status=None, final_url=final_url,
                                 content_type=content_type, fetched_at=fetched_at,
                                 error=(resp.error if resp else 'no_response') or 'no_response',
                                 outlet=outlet)
        elif status_code != 200:
            record = make_record(url, 'error', http_status=http_status, final_url=final_url,
                                 content_type=content_type, fetched_at=fetched_at,
                                 error=resp.error or f'http_{status_code}', outlet=outlet)
        elif 'html' not in content_type.lower() and content_type:
            record = make_record(url, 'error', http_status=http_status, final_url=final_url,
                                 content_type=content_type, fetched_at=fetched_at,
                                 error=f'not_html:{content_type}', outlet=outlet)
        else:
            page_html = resp.text or ''
            nine_standfirst = False
            if is_nine_host(host_of(url)):
                body, nine_standfirst = extract_nine_body_info(page_html, max_chars=self.max_chars)
            else:
                body = extract_body(page_html, max_chars=self.max_chars)
            paywall_prompt = is_paywall(body, page_visible_text(page_html))
            standfirst = bool(body) and (
                nine_standfirst
                or matches_description(body, page_html)
                or (paywall_prompt and len(body) <= PAYWALL_SHORT_CHARS)
            )
            if standfirst:
                text = body[:self.max_chars]
                record = make_record(url, 'paywall', http_status=http_status, final_url=final_url,
                                     content_type=content_type, fetched_at=fetched_at,
                                     outlet=outlet, text=text, chars=len(text),
                                     error='standfirst_only', text_kind='standfirst',
                                     title=extract_title(page_html))
            elif paywall_prompt:
                record = make_record(url, 'paywall', http_status=http_status, final_url=final_url,
                                     content_type=content_type, fetched_at=fetched_at,
                                     outlet=outlet, teaser_chars=len(body))
            elif len(body) < MIN_BODY_CHARS:
                title = extract_title(page_html)
                if is_non_article_page(url, page_html, title):
                    record = make_record(url, 'no_article', http_status=http_status, final_url=final_url,
                                         content_type=content_type, fetched_at=fetched_at,
                                         error='no_article', outlet=outlet, title=title)
                else:
                    record = make_record(url, 'empty', http_status=http_status, final_url=final_url,
                                         content_type=content_type, fetched_at=fetched_at,
                                         error=None if not body else 'short_body', outlet=outlet,
                                         title=title)
            else:
                text = body[:self.max_chars]
                record = make_record(url, 'ok', http_status=http_status, final_url=final_url,
                                     content_type=content_type, fetched_at=fetched_at,
                                     chars=len(text), text=text, outlet=outlet,
                                     title=extract_title(page_html), text_kind='full')
        self._records[url] = record
        return record

    def fetch_articles(self, articles: list[dict], limit: int | None = None) -> list[dict]:
        """Fetch each unique article URL once; keep input order."""
        cap = None if limit is None else max(0, int(limit))
        records: list[dict] = []
        fetched_count = 0
        for article in articles:
            url = str(article.get('link') or article.get('url') or '').strip()
            outlet = article.get('outlet')
            if not url:
                continue
            if url in self._records:
                record = self._records[url]
            elif cap is not None and fetched_count >= cap:
                record = make_record(url, 'not_attempted', fetched_at=None, final_url=url,
                                     error='limit_reached', outlet=outlet)
                self._records[url] = record
            else:
                record = self.fetch(url, outlet=outlet)
                if record.get('error') not in ('limit_reached', 'duplicate_url'):
                    fetched_count += 1
            records.append(dict(record))
        return records


def load_jsonl_gz(path: str | Path) -> dict[str, dict]:
    path = Path(path)
    if not path.exists():
        return {}
    rows: dict[str, dict] = {}
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            url = str(row.get('url') or '')
            if url:
                rows[url] = row
    return rows


def write_jsonl_gz(records: list[dict], path: str | Path) -> int:
    """Merge records by URL into one gzipped JSONL file; return row count."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = load_jsonl_gz(path)
    for record in records:
        url = str(record.get('url') or '')
        if url:
            rows[url] = record
    ordered = [rows[key] for key in sorted(rows)]
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix='.bodytext-', suffix='.gz')
    os.close(fd)
    try:
        with gzip.open(tmp_name, 'wt', encoding='utf-8') as handle:
            for row in ordered:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    return len(ordered)


SIDECAR_STATUS = {
    'ok': 'ok',
    'paywall': 'paywall',
    'no_article': 'no_article',
    'blocked_bot': 'blocked',
    'empty': 'error',
    'error': 'error',
    'not_attempted': 'error',
}


def sidecar_row(record: dict) -> dict:
    """Convert a fetcher record to the stored sidecar row schema."""
    status = SIDECAR_STATUS.get(str(record.get('status') or 'error'), 'error')
    text = str(record.get('text') or '')
    text_kind = record.get('text_kind') or ('standfirst' if status == 'paywall' else 'full')
    if status != 'ok' and text_kind != 'standfirst':
        text = ''
    if not text.strip():
        text = ''
        text_kind = 'none'
    elif text_kind not in ('full', 'standfirst'):
        text_kind = 'full' if status == 'ok' else 'standfirst'
    reason = str(record.get('error') or record.get('status') or '')
    if not text and status == 'ok':
        status = 'error'
        reason = str(record.get('error') or 'empty')
    if status == 'no_article':
        reason = 'no_article'
    elif status == 'paywall' and text_kind == 'standfirst' and text:
        reason = 'standfirst_only'
    elif status == 'paywall' and record.get('teaser_chars'):
        reason = f'paywall:teaser_chars={int(record["teaser_chars"])}'
    return {
        'link': str(record.get('url') or ''),
        'outlet': record.get('outlet'),
        'status': status,
        'reason': reason,
        'httpStatus': record.get('http_status'),
        'fetchedAt': record.get('fetched_at'),
        'title': record.get('title') or '',
        'textKind': text_kind,
        'text': text,
        'textChars': len(text),
    }


def normalize_sidecar_row(row: dict) -> dict:
    """Repair old labels: zero text is textKind=none and non-articles get no_article."""
    out = dict(row or {})
    text = str(out.get('text') or '')
    status = str(out.get('status') or 'error')
    reason = str(out.get('reason') or '')
    kind = str(out.get('textKind') or '')
    if not text.strip():
        out['text'] = ''
        out['textChars'] = 0
        out['textKind'] = 'none'
        # Old ok rows with no body are errors, not valid full-text rows.
        if status == 'ok':
            out['status'] = 'error'
            out['reason'] = 'empty'
            status = 'error'
            reason = 'empty'
        if status in ('error', 'empty') and reason in ('empty', 'short_body', ''):
            if is_non_article_page(str(out.get('link') or ''), '', str(out.get('title') or '')):
                out['status'] = 'no_article'
                out['reason'] = 'no_article'
        elif status == 'no_article':
            out['reason'] = 'no_article'
        return out
    out['text'] = text
    out['textChars'] = len(text)
    if kind not in ('full', 'standfirst'):
        out['textKind'] = 'full' if status == 'ok' else 'standfirst'
    if status == 'no_article':
        out['status'] = 'ok' if out.get('textKind') == 'full' else 'paywall'
    return out


def write_sidecar(records: list[dict], path: str | Path) -> int:
    """Write sidecar rows as gzipped JSONL in the input order; return row count."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [sidecar_row(record) for record in records]
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix='.bodytext-', suffix='.gz')
    os.close(fd)
    try:
        with gzip.open(tmp_name, 'wt', encoding='utf-8') as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    return len(rows)


def default_output_path(day: str | None = None) -> Path:
    day = day or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')
    return DEFAULT_OUT_DIR / f'{day}.jsonl.gz'


def summarize(records: list[dict]) -> dict:
    by_status: dict[str, int] = {}
    by_outlet: dict[str, dict] = {}
    for record in records:
        status = str(record.get('status') or 'error')
        by_status[status] = by_status.get(status, 0) + 1
        outlet = str(record.get('outlet') or 'unknown')
        row = by_outlet.setdefault(
            outlet, {'total': 0, 'ok': 0, 'blocked': 0, 'paywall': 0, 'no_article': 0, 'error': 0}
        )
        row['total'] += 1
        mapped = SIDECAR_STATUS.get(status, 'error')
        row[mapped] = row.get(mapped, 0) + 1
    return {'total': len(records), 'by_status': by_status, 'by_outlet': by_outlet}
