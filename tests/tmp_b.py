#!/usr/bin/env python3
"""Adversarial checks for Breadth Stage 1.

Run from the repo root: python tests/adversarial_check.py
"""

from __future__ import annotations

import contextlib
import copy
import email.utils
import fnmatch
import html as html_lib
import importlib.util
import inspect
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASS = 0
FAIL = 0


class NetworkBlockedError(RuntimeError):
    """Raised when anything in this offline test suite tries to use the network."""


_NETWORK_ORIGINALS: dict = {}
_NETWORK_GUARD = {"active": False, "blocked": 0}


def _blocked_network(*args, **kwargs):
    _NETWORK_GUARD["blocked"] += 1
    raise NetworkBlockedError("Offline test suite tried to use the network")


def install_offline_guard() -> None:
    """Block sockets and urllib so any live call fails the offline test run."""
    if _NETWORK_GUARD["active"]:
        return
    targets = [
        (socket.socket, "connect"),
        (socket.socket, "connect_ex"),
        (socket, "create_connection"),
        (socket, "getaddrinfo"),
        (urllib.request, "urlopen"),
    ]
    try:
        import http.client

        targets += [(http.client.HTTPConnection, "connect"), (http.client.HTTPSConnection, "connect")]
    except Exception:  # pragma: no cover - stdlib always has http.client
        pass
    for owner, attr in targets:
        _NETWORK_ORIGINALS[(owner, attr)] = getattr(owner, attr)
        setattr(owner, attr, _blocked_network)
    _NETWORK_GUARD["active"] = True


def remove_offline_guard() -> None:
    for (owner, attr), original in _NETWORK_ORIGINALS.items():
        setattr(owner, attr, original)
    _NETWORK_ORIGINALS.clear()
    _NETWORK_GUARD["active"] = False


def node_required(env: dict | None = None) -> bool:
    """True when the JS checks must run: REQUIRE_NODE is set or CI is true."""
    source = os.environ if env is None else env

    def truthy(value) -> bool:
        return str(value or "").strip().lower() in ("1", "true", "yes", "on")

    return truthy(source.get("REQUIRE_NODE")) or truthy(source.get("CI"))


def run_node_json(script: str, timeout: int = 20):
    """Run a small JavaScript harness when node is present.

    Node is preinstalled on GitHub Actions runners. It lets the suite check the
    real site formatter, status renderer and card markup with no network
    access. When node is missing, main() fails with a clear message if
    REQUIRE_NODE is set or CI is true, and prints a loud note otherwise.
    """
    node = shutil.which("node")
    if not node:
        return None
    try:
        proc = subprocess.run(
            [node, "-e", script], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout
        )
    except Exception:  # noqa: BLE001
        return None
    if proc.returncode != 0:
        return {"_error": (proc.stderr or proc.stdout)[-400:]}
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"_error": "unexpected output: " + proc.stdout[-200:]}


def melbourne_expected(iso: str) -> str:
    """Python reference for the site's fixed Melbourne formatter."""
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    try:
        from zoneinfo import ZoneInfo

        local = dt.astimezone(ZoneInfo("Australia/Melbourne"))
        offset_hours = local.utcoffset().total_seconds() / 3600
    except Exception:  # pragma: no cover - no tzdata on this machine
        offset_hours = 11 if dt.month in (10, 11, 12, 1, 2, 3) else 10
        local = dt.astimezone(timezone(timedelta(hours=offset_hours)))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "June", "July", "Aug", "Sep", "Oct", "Nov", "Dec"]
    hour12 = local.hour % 12 or 12
    ampm = "am" if local.hour < 12 else "pm"
    zone = "AEDT" if offset_hours == 11 else "AEST"
    return f"{local.day} {months[local.month - 1]}, {hour12}:{local.minute:02d} {ampm} {zone}"


APP_PROBE_SCRIPT = r"""
const fs = require('fs'), vm = require('vm');
let src = fs.readFileSync('docs/app.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');
const els = {};
function el(id) { return els[id] || (els[id] = (() => { const classes = new Set(); return { id, innerHTML: '', textContent: '', className: '', hidden: false, value: '', dataset: {}, _listeners: {}, addEventListener(type, fn) { this._listeners[type] = fn; }, setAttribute() {}, getAttribute() { return null; }, querySelector() { return null; }, querySelectorAll() { return []; }, style: {}, classList: { toggle(name, force) { const on = force === undefined ? !classes.has(name) : Boolean(force); if (on) classes.add(name); else classes.delete(name); return on; }, add(name) { classes.add(name); }, remove(name) { classes.delete(name); }, contains(name) { return classes.has(name); } } }; })()); }
const warnings = [];
const testConsole = { log: (...args) => console.log(...args), warn: (...args) => warnings.push(args.join(' ')), error: (...args) => console.error(...args) };
const RealDate = Date;
const FIXED_NOW_MS = RealDate.parse('2026-12-27T15:50:00Z');
class FixedDate extends RealDate {
  constructor(...args) { if (args.length === 0) super(FIXED_NOW_MS); else super(...args); }
  static now() { return FIXED_NOW_MS; }
}
const ctx = { document: { getElementById: el, querySelectorAll: () => [] }, console: testConsole, Intl, Date: FixedDate };
vm.createContext(ctx);
vm.runInContext(src + '\n;globalThis.__api = { formatTime, formatRelativeLabel, renderHealth, renderStats, renderChips, renderOutletGuide, healthSummary, cappedStories, state, statusRank, escapeHtml, safeHttpsUrl, filteredArticles, renderFeed, outletReason, WORST_CASE_STORY_LIMIT };', ctx);
const api = ctx.__api;
const mk = (name, status, issues, extra) => ({ outlet: name.toLowerCase(), name, status, healthy: status === 'ok', issues: issues || [], ...(extra || {}) });
const out = {};
out.summer = api.formatTime('2026-12-25T02:50:00Z');
out.winter = api.formatTime('2026-06-25T02:50:00Z');
out.autumn = api.formatTime('2026-04-05T02:50:00Z');
out.spring = api.formatTime('2026-10-04T02:50:00Z');
out.bad = api.formatTime('not-a-date');
out.ranks = [api.statusRank('down'), api.statusRank('degraded'), api.statusRank('stale'), api.statusRank('ok')];
const rel = (iso, now) => api.formatRelativeLabel(iso, new Date(now));
out.relative = {
  summerHours: rel('2026-12-24T21:00:00Z', '2026-12-25T00:00:00Z'),
  summerMinutes: rel('2026-12-24T23:30:00Z', '2026-12-25T00:00:00Z'),
  summerToday: rel('2026-12-24T16:00:00Z', '2026-12-25T00:00:00Z'),
  summerYesterday: rel('2026-12-24T10:00:00Z', '2026-12-25T00:00:00Z'),
  summerTwoDays: rel('2026-12-23T10:00:00Z', '2026-12-25T00:00:00Z'),
  summerFuture: rel('2026-12-25T01:00:00Z', '2026-12-25T00:00:00Z'),
  winterHours: rel('2026-06-24T22:00:00Z', '2026-06-25T00:00:00Z'),
  winterYesterday: rel('2026-06-24T13:00:00Z', '2026-06-25T00:00:00Z'),
  aprilBefore: rel('2026-04-04T13:00:00Z', '2026-04-04T15:00:00Z'),
  aprilAfter: rel('2026-04-04T15:00:00Z', '2026-04-04T17:00:00Z'),
  aprilToday: rel('2026-04-04T15:00:00Z', '2026-04-04T23:00:00Z'),
  aprilYesterday: rel('2026-04-04T14:30:00Z', '2026-04-05T14:00:00Z'),
  aprilSameLocalDay: rel('2026-04-04T13:30:00Z', '2026-04-05T00:00:00Z'),
  springHours: rel('2026-10-03T15:00:00Z', '2026-10-03T17:00:00Z'),
  springYesterday: rel('2026-10-03T15:00:00Z', '2026-10-04T15:00:00Z'),
  bad: api.formatRelativeLabel('not-a-date', new Date('2026-12-25T00:00:00Z')),
  empty: api.formatRelativeLabel('', new Date('2026-12-25T00:00:00Z')),
};
out.zones = {
  aedtOffset: api.formatTime('2026-04-05T02:30:00+11:00'),
  aedtUtc: api.formatTime('2026-04-04T15:30:00Z'),
  aestOffset: api.formatTime('2026-04-05T03:30:00+10:00'),
  aestUtc: api.formatTime('2026-04-04T17:30:00Z'),
  perth: api.formatTime('2026-04-05T01:00:00+08:00'),
  perthUtc: api.formatTime('2026-04-04T17:00:00Z'),
  perthRelative: rel('2026-04-05T01:00:00+08:00', '2026-04-04T19:00:00Z'),
};
out.aprilClocks = {
  before: api.formatTime('2026-04-04T15:30:00Z'),
  after: api.formatTime('2026-04-04T16:30:00Z'),
};
api.state.health = { outlets: [mk('Alpha', 'stale', ['No new articles for 25 hours'], { noNew24h: true }), mk('Beta', 'ok'), mk('Gamma', 'down', ['No usable items from any source']), mk('Delta', 'degraded', ['Main feed returned 0 items; backup source supplied 4 items']), ...Array.from({ length: 8 }, (_, i) => mk('Ok' + i, 'ok', [], { noNew24h: false }))] };
api.renderHealth({ updated: '2026-12-25T02:50:00Z' });
out.mixed = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { outlets: Array.from({ length: 12 }, (_, i) => mk('O' + i, 'ok', [], { noNew24h: false })) };
api.renderHealth({ updated: '2026-06-25T02:50:00Z' });
out.ok = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { outlets: [] };
api.renderHealth({ updated: '2026-12-25T02:50:00Z' });
out.unavailable = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { outlets: [mk('Alpha', 'ok', [], { noNew24h: false, sourceNote: 'Google News backup failed: HTTP 429; merged total 20 items (15 or more)' }), ...Array.from({ length: 11 }, (_, i) => mk('Ok' + i, 'ok', [], { noNew24h: false }))] };
api.renderHealth({ updated: '2026-12-25T02:50:00Z' });
out.sourceNote = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { outlets: [mk('Alpha', 'ok', [], { noNew24h: false, sourceNote: 'Main feed returned 0 items; merged total 20 items (15 or more)', mainFeedFailed: true }), ...Array.from({ length: 11 }, (_, i) => mk('Ok' + i, 'ok', [], { noNew24h: false }))] };
api.renderHealth({ updated: '2026-12-25T02:50:00Z' });
out.mainFeedSourceNote = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { outlets: [mk('Alpha', 'down', ['Main feed failed: ParseError: not well-formed'], { noNew24h: false }), ...Array.from({ length: 11 }, (_, i) => mk('Ok' + i, 'ok', [], { noNew24h: false }))] };
api.renderHealth({ updated: '2026-12-25T02:50:00Z' });
out.feedFailureNote = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { outlets: [mk('Alpha', 'stale', ['No new articles for 25 hours'], { noNew24h: true }), ...Array.from({ length: 11 }, (_, i) => mk('Ok' + i, 'ok', [], { noNew24h: false }))] };
api.renderHealth({ updated: '2026-12-25T02:50:00Z' });
out.staleOnly = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { outlets: [mk('Alpha', 'stale', [], { noNew24h: true }), ...Array.from({ length: 11 }, (_, i) => mk('Ok' + i, 'ok', [], { noNew24h: false }))] };
api.renderHealth({ updated: '2026-12-25T02:50:00Z' });
out.staleNoIssues = { text: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.outlets.set('herald-sun', { name: 'Herald Sun', label: 'Leans right', whyLabel: 'Herald note.' });
api.state.outlets.set('the-age', { name: 'The Age', label: 'Leans left', whyLabel: 'Age note.' });
api.state.outlet = 'all'; api.state.label = 'all'; api.state.query = ''; api.state.visible = 60;
api.state.articles = [
  { outlet: 'herald-sun', outletName: 'Herald Sun', title: 'Storm recovery LIVE', link: 'https://www.heraldsun.com.au/news/storm-recovery-live-1', published: '2026-12-25T02:50:00Z', section: 'News', summary: '', summarySource: 'none' },
  { outlet: 'the-age', outletName: 'The Age', title: 'Albanese polls', link: 'https://www.theage.com.au/politics/federal/albanese-polls-1', published: '2026-12-25T01:50:00Z', section: 'Politics', summary: 'A real summary sentence.', summarySource: 'feed' },
];
api.renderFeed();
const cardHtml = els.feed.innerHTML;
const cards = cardHtml.split('<article class="').slice(1).map((part) => '<article class="' + part.split('</article>')[0] + '</article>');
out.titleOnly = {
  cardCount: cards.length,
  firstClass: (cards[0].match(/class="([^"]+)"/) || [])[1],
  firstHasSummaryP: /<\/h2>\s*<p[\s>]/.test(cards[0]),
  secondHasSummaryP: /<\/h2>\s*<p[\s>]/.test(cards[1] || ''),
  secondHasSummaryText: (cards[1] || '').includes('A real summary sentence.'),
  firstNoteId: cards[0].includes('aria-controls="why-note-0"') && cards[0].includes('id="why-note-0"'),
  secondNoteId: (cards[1] || '').includes('aria-controls="why-note-1"') && (cards[1] || '').includes('id="why-note-1"'),
};
out.cardAccessibility = {
  cardLabel: cards[0].includes('aria-label="Herald Sun, Leans right label, News: Storm recovery LIVE"'),
  badgeLabel: cards[0].includes('<span class="sr-only">Outlet label: </span>Leans right'),
  timeLabel: cards[0].includes('<time datetime="2026-12-25T02:50:00Z" title="25 Dec, 1:50 pm AEDT">'),
  timeScreenReader: cards[0].includes('<span class="sr-only"> (25 Dec, 1:50 pm AEDT)</span>'),
  whyLabel: cards[0].includes('aria-label="Why Herald Sun has the label Leans right"'),
};
const sideEffects = {};
api.state.query = 'storm recovery'; api.renderFeed(); sideEffects.searchTitle = els.resultCount.textContent + '|' + (els.feed.innerHTML.includes('Storm recovery LIVE') ? 'hit' : 'miss');
api.state.query = 'real summary'; api.renderFeed(); sideEffects.searchSummary = els.resultCount.textContent + '|' + (els.feed.innerHTML.includes('Albanese polls') ? 'hit' : 'miss');
api.state.query = 'undefined'; api.renderFeed(); sideEffects.searchUndefined = els.resultCount.textContent;
api.state.query = ''; api.state.outlet = 'herald-sun'; api.renderFeed(); sideEffects.outletFilter = els.resultCount.textContent + '|' + (els.feed.innerHTML.includes('Storm recovery LIVE') && !els.feed.innerHTML.includes('Albanese polls') ? 'only-herald' : 'bad');
api.state.outlet = 'the-age'; api.state.label = 'Leans right'; api.renderFeed(); sideEffects.labelFilter = els.resultCount.textContent + '|' + (els.feed.innerHTML.includes('No articles match') ? 'empty' : 'bad');
api.state.outlet = 'all'; api.state.label = 'all'; api.renderFeed(); sideEffects.order = els.feed.innerHTML.indexOf('Storm recovery LIVE') < els.feed.innerHTML.indexOf('Albanese polls') ? 'newest-first' : 'bad';
out.sideEffects = sideEffects;
const hugeTitle = 'Huge headline ' + 'x'.repeat(2000);
api.state.outlets.set('herald-sun', { name: 'Herald Sun', label: 'Leans right', whyLabel: 'Herald note.' });
api.state.outlets.set('the-age', { name: 'The Age', label: 'Leans left', whyLabel: 'Age note.' });
api.state.outlet = 'all'; api.state.label = 'all'; api.state.query = ''; api.state.visible = 60;
api.state.articles = [
  { outlet: 'herald-sun', outletName: 'Herald Sun', title: 'Script <script>alert(1)</script> & "quotes"', link: 'https://www.heraldsun.com.au/news/script-test/news-story/a', published: '2026-12-25T02:50:00Z', section: 'News', summary: '"><img src=x onerror=alert(2)> &amp; entity' },
  { outlet: 'the-age', outletName: 'The Age', title: 'Unsafe link headline', link: 'javascript:alert(3)', published: '2026-12-25T02:40:00Z', section: 'News', summary: 'Safe summary.' },
  { outlet: 'herald-sun', outletName: 'Herald Sun', title: hugeTitle, link: 'https://www.heraldsun.com.au/news/huge-title/news-story/b', published: '2026-12-25T02:30:00Z', section: 'News', summary: '' },
  { outlet: 'the-age', outletName: 'The Age', title: 'Unicode 😀 中文 العربية', link: 'https://www.theage.com.au/national/unicode-test-20261225-p1.html', published: '2026-12-25T02:20:00Z', section: 'News', summary: 'Long ' + 'w'.repeat(200) },
];
api.renderFeed();
const safeHtml = els.feed.innerHTML;
out.safeFeed = {
  noScriptTag: !/<script[\s>]/i.test(safeHtml),
  noImgTag: !/<img[\s>]/i.test(safeHtml),
  hasEscapedScript: safeHtml.includes('&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;quotes&quot;'),
  hasEscapedImg: safeHtml.includes('&quot;&gt;&lt;img src=x onerror=alert(2)&gt; &amp;amp; entity'),
  hasHrefJavascript: /href="javascript:/i.test(safeHtml),
  hasUnsafePlainTitle: safeHtml.includes('<span class="plain-title">Unsafe link headline</span>'),
  hugeTitlePresent: safeHtml.includes(hugeTitle),
  unicodePresent: safeHtml.includes('Unicode 😀 中文 العربية') && safeHtml.includes('w'.repeat(200)),
  cardCount: (safeHtml.match(/<article class=/g) || []).length,
  dirAuto: safeHtml.includes('<h2 dir="auto">') && safeHtml.includes('<p dir="auto">'),
};
out.safeLink = [api.safeHttpsUrl('https://example.com/a'), api.safeHttpsUrl('javascript:alert(3)'), api.safeHttpsUrl('http://example.com/a'), api.safeHttpsUrl(' HTTPS://example.com/b ')];
api.state.outlet = 'all'; api.state.label = 'all'; api.state.query = ''; api.state.visible = 60;
api.renderChips();
out.chips = { outlets: els.outletChips.innerHTML, labels: els.labelChips.innerHTML };
api.state.health = { outlets: [{ outlet: 'herald-sun', name: 'Herald Sun', status: 'ok', healthy: true, issues: [], sourceNote: 'Google News backup failed: HTTP 429; merged total 20 items (15 or more)' }] };
api.renderOutletGuide();
out.guideSourceNote = els.outletGuide.innerHTML;
api.state.health = { healthy: 1, total: 2, rejected: 0, outlets: [mk('Alpha', 'ok', [], { noNew24h: false }), mk('Beta', 'ok', [], { noNew24h: false })] };
api.renderStats({ updated: '2026-12-25T02:50:00Z' });
out.statsConsistency = { stats: els.stats.innerHTML, note: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.health = { healthy: 2, total: 2, rejected: 2, outlets: [mk('Alpha', 'ok', [], { noNew24h: false, rejected: 2 }), mk('Beta', 'ok', [], { noNew24h: false, rejected: 0 })] };
api.renderStats({ updated: '2026-12-25T02:50:00Z' });
out.rejectedHealth = { stats: els.stats.innerHTML, note: els.feedStatus.textContent, cls: els.feedStatus.className };
api.state.outlet = 'all'; api.state.label = 'all';
const searchPayloads = ['"><img onerror=alert(1)>', '<script>alert(1)</script>'];
out.searchSafety = searchPayloads.map((payload) => {
  api.state.query = payload; api.renderFeed();
  const html = els.feed.innerHTML;
  return {
    payload,
    htmlHasImg: /<img[\s>]/i.test(html),
    htmlHasScript: /<script[\s>]/i.test(html),
    hasEmptyMessage: html.includes('No articles match these filters.'),
    hasEscapedScript: html.includes('&lt;script&gt;alert(1)&lt;/script&gt;'),
    queryKept: api.state.query === payload,
  };
});
api.state.query = '';
api.state.outlets.set('big', { name: 'Big News', label: 'Unrated', whyLabel: '' });
api.state.outlets.set('small', { name: 'Small News', label: 'Unrated', whyLabel: '' });
const fairInput = [];
for (let i = 0; i < 600; i += 1) fairInput.push({ outlet: 'big', title: 'Big ' + i, link: 'https://example.com/big-' + i, published: '2026-12-25T02:00:00Z', summary: '' });
for (let i = 0; i < 20; i += 1) fairInput.push({ outlet: 'small', title: 'Small ' + i, link: 'https://example.com/small-' + i, published: '2026-12-25T01:00:00Z', summary: '' });
const fairPicked = api.cappedStories(fairInput);
const fairCounts = {};
fairPicked.forEach((article) => { fairCounts[article.outlet] = (fairCounts[article.outlet] || 0) + 1; });
const smallPicked = fairPicked.filter((article) => article.outlet === 'small');
out.fairness = {
  input: fairInput.length,
  total: fairPicked.length,
  big: fairCounts.big || 0,
  small: fairCounts.small || 0,
  smallNewestOnly: smallPicked.length === 15 && smallPicked.every((article) => Number(article.title.split(' ')[1]) < 15),
  orderPreserved: fairPicked[0].title === 'Big 0' && fairPicked[464].title === 'Big 464' && fairPicked[465].title === 'Small 0',
};
const realIndex = JSON.parse(fs.readFileSync('docs/data/index.json', 'utf8'));
const realArticles = [];
for (const shard of realIndex.shards) {
  realArticles.push(...JSON.parse(fs.readFileSync('docs/data/' + shard.file, 'utf8')).articles);
}
const realFair = api.cappedStories(realArticles);
const realTotals = {}, realCounts = {};
realArticles.forEach((article) => { realTotals[article.outlet] = (realTotals[article.outlet] || 0) + 1; });
realFair.forEach((article) => { realCounts[article.outlet] = (realCounts[article.outlet] || 0) + 1; });
out.fairnessReal = {
  input: realArticles.length,
  output: realFair.length,
  capRespected: realFair.length === Math.min(480, realArticles.length),
  minCovered: Object.keys(realTotals).every((outlet) => (realCounts[outlet] || 0) >= Math.min(15, realTotals[outlet])),
  counts: realCounts,
};
api.state.outlet = 'all'; api.state.label = 'all'; api.state.query = ''; api.state.visible = 60;
api.state.articles = realArticles;
api.renderFeed();
const showFirst = {
  cards: (els.feed.innerHTML.match(/<article class="/g) || []).length,
  left: Number((els.feed.innerHTML.match(/Show more articles \((\d+) left\)/) || [])[1] || 0),
};
let showClicks = 0;
while (els.feed.innerHTML.includes('id="loadMore"') && showClicks < 60) {
  els.loadMore._listeners.click();
  showClicks += 1;
}
const showLastHtml = els.feed.innerHTML;
out.allStories = {
  total: realArticles.length,
  firstCards: showFirst.cards,
  firstLeft: showFirst.left,
  clicks: showClicks,
  finalCards: (showLastHtml.match(/<article class="/g) || []).length,
  loadMoreGone: !showLastHtml.includes('id="loadMore"'),
  visible: api.state.visible,
  expectedClicks: Math.max(0, Math.ceil((realArticles.length - 60) / 60)),
  limit: api.WORST_CASE_STORY_LIMIT,
};
api.state.outlets.set('wc', { name: 'WC News', label: 'Unrated', whyLabel: '' });
api.state.outlet = 'all'; api.state.label = 'all'; api.state.query = ''; api.state.visible = 60;
const wcItems = [];
for (let i = 0; i < 5001; i += 1) wcItems.push({ outlet: 'wc', title: 'WC ' + i, link: 'https://example.com/wc-' + i, published: '2026-12-25T02:00:00Z', summary: '' });
api.state.articles = wcItems;
const warnBefore = warnings.length;
api.renderFeed();
const wcFirstHtml = els.feed.innerHTML;
const wcWarn = warnings.slice(warnBefore);
api.renderFeed();
const wcSecondHtml = els.feed.innerHTML;
out.worstCaseTrim = {
  matched: 5001,
  resultCount: els.resultCount.textContent,
  cards: (wcFirstHtml.match(/<article class="/g) || []).length,
  leftText: (wcFirstHtml.match(/Show more articles[^<]*/) || [''])[0],
  warnCount: wcWarn.length,
  warn: wcWarn[0] || '',
  deterministic: wcFirstHtml === wcSecondHtml && wcFirstHtml.length > 0 && warnings.length === warnBefore + 2,
  capped: api.cappedStories(wcItems).length,
};
console.log(JSON.stringify(out));
"""

APP_INIT_PROBE_SCRIPT = r"""
const fs = require('fs'), vm = require('vm');
let src = fs.readFileSync('docs/app.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');
const els = {};
function el(id) { return els[id] || (els[id] = (() => { const classes = new Set(); return { id, innerHTML: '', textContent: '', className: '', hidden: false, value: '', dataset: {}, _listeners: {}, addEventListener(type, fn) { this._listeners[type] = fn; }, setAttribute() {}, getAttribute() { return null; }, querySelector() { return null; }, querySelectorAll() { return []; }, style: {}, classList: { toggle(name, force) { const on = force === undefined ? !classes.has(name) : Boolean(force); if (on) classes.add(name); else classes.delete(name); return on; }, add(name) { classes.add(name); }, remove(name) { classes.delete(name); }, contains(name) { return classes.has(name); } } }; })()); }
const calls = [];
let mode = 'ok';
let payloads = {};
function basePayloads() {
  const surviving = { outlet: 'herald-sun', outletName: 'Herald Sun', title: 'Surviving headline', link: 'https://www.heraldsun.com.au/news/survive/news-story/a', published: '2026-12-25T02:00:00Z', firstSeen: '2026-12-25T02:05:00Z', section: 'News', sectionRaw: 'news', sectionSource: 'url', summary: '', summarySource: 'none', source: 'bing' };
  const older = { outlet: 'herald-sun', outletName: 'Herald Sun', title: 'Older headline', link: 'https://www.heraldsun.com.au/news/older/news-story/b', published: '2026-11-20T02:00:00Z', firstSeen: '2026-11-20T02:05:00Z', section: 'News', sectionRaw: 'news', sectionSource: 'url', summary: '', summarySource: 'none', source: 'bing' };
  return {
    'index.json': { version: 2, updated: '2026-12-25T03:00:00Z', total: 2, outletCounts: { 'herald-sun': 2 }, shards: [
      { month: '2026-12', part: 1, file: 'stories/2026-12.json', count: 1 },
      { month: '2026-11', part: 1, file: 'stories/2026-11.json', count: 1 },
    ] },
    'stories/2026-12.json': { month: '2026-12', part: 1, count: 1, articles: [surviving] },
    'stories/2026-11.json': { month: '2026-11', part: 1, count: 1, articles: [older] },
    'outlets.json': { outlets: [{ id: 'herald-sun', name: 'Herald Sun', label: 'Leans right', whyLabel: 'Herald note.' }] },
    'health.json': { status: 'ok', healthy: 1, total: 1, outlets: [{ outlet: 'herald-sun', name: 'Herald Sun', status: 'ok', healthy: true, issues: [], noNew24h: false }] },
  };
}
function r9Payloads() {
  const data = basePayloads();
  const older = data['stories/2026-11.json'].articles[0];
  older.outlet = 'the-age'; older.outletName = 'The Age'; older.title = 'Older Age headline';
  older.link = 'https://www.theage.com.au/national/older/news-story/b';
  data['outlets.json'] = { outlets: [
    { id: 'herald-sun', name: 'Herald Sun', label: 'Leans right', whyLabel: 'Herald note.' },
    { id: 'the-age', name: 'The Age', label: 'Leans left', whyLabel: 'Age note.' },
  ] };
  data['index.json'].total = 2;
  data['index.json'].outletCounts = { 'herald-sun': 1, 'the-age': 1 };
  return data;
}
function r11Article(series, index, outlet, title, baseIso) {
  const published = new Date(Date.parse(baseIso) - index * 60000).toISOString().replace('.000Z', 'Z');
  const isAge = outlet === 'the-age';
  return {
    outlet, outletName: isAge ? 'The Age' : 'Herald Sun',
    title: `${title} ${index}`,
    link: `https://www.${isAge ? 'theage.com.au/national' : 'heraldsun.com.au/news'}/r11-${series}-${index}/news-story/a`,
    published, firstSeen: published, section: 'News', sectionRaw: 'news', sectionSource: 'url',
    summary: '', summarySource: 'none', source: 'bing',
  };
}
function r11Outlets() {
  return { outlets: [
    { id: 'herald-sun', name: 'Herald Sun', label: 'Leans right', whyLabel: 'Herald note.' },
    { id: 'the-age', name: 'The Age', label: 'Leans left', whyLabel: 'Age note.' },
  ] };
}
function r11Health() {
  return { status: 'ok', healthy: 2, total: 2, outlets: [
    { outlet: 'herald-sun', name: 'Herald Sun', status: 'ok', healthy: true, issues: [], noNew24h: false },
    { outlet: 'the-age', name: 'The Age', status: 'ok', healthy: true, issues: [], noNew24h: false },
  ] };
}
function r11TwoPayloads() {
  const newest = [];
  for (let i = 0; i < 70; i += 1) newest.push(r11Article('n', i, 'herald-sun', 'Herald newest', '2026-12-25T12:00:00Z'));
  const older = [];
  for (let i = 0; i < 40; i += 1) older.push(r11Article('o', i, 'the-age', 'Shared Age older', '2026-11-20T12:00:00Z'));
  return {
    'index.json': { version: 2, updated: '2026-12-25T12:05:00Z', total: 110, outletCounts: { 'herald-sun': 70, 'the-age': 40 }, shards: [
      { month: '2026-12', part: 1, file: 'stories/2026-12.json', count: 70 },
      { month: '2026-11', part: 1, file: 'stories/2026-11.json', count: 40 },
    ] },
    'stories/2026-12.json': { month: '2026-12', part: 1, count: 70, articles: newest },
    'stories/2026-11.json': { month: '2026-11', part: 1, count: 40, articles: older },
    'outlets.json': r11Outlets(),
    'health.json': r11Health(),
  };
}
function r11Payloads() {
  const newest = [];
  for (let i = 0; i < 70; i += 1) newest.push(r11Article('n', i, 'herald-sun', 'Herald newest', '2026-12-25T12:00:00Z'));
  const mid = [];
  for (let i = 0; i < 50; i += 1) {
    const outlet = i < 45 ? 'the-age' : 'herald-sun';
    mid.push(r11Article('m', i, outlet, outlet === 'the-age' ? 'Shared Age mid' : 'Herald mid', '2026-11-20T12:00:00Z'));
  }
  const old = [];
  for (let i = 0; i < 40; i += 1) {
    const outlet = i < 35 ? 'the-age' : 'herald-sun';
    old.push(r11Article('o', i, outlet, outlet === 'the-age' ? 'Shared Age old' : 'Herald old', '2026-10-15T12:00:00Z'));
  }
  return {
    'index.json': { version: 2, updated: '2026-12-25T12:05:00Z', total: 160, outletCounts: { 'herald-sun': 80, 'the-age': 80 }, shards: [
      { month: '2026-12', part: 1, file: 'stories/2026-12.json', count: 70 },
      { month: '2026-11', part: 1, file: 'stories/2026-11.json', count: 50 },
      { month: '2026-10', part: 1, file: 'stories/2026-10.json', count: 40 },
    ] },
    'stories/2026-12.json': { month: '2026-12', part: 1, count: 70, articles: newest },
    'stories/2026-11.json': { month: '2026-11', part: 1, count: 50, articles: mid },
    'stories/2026-10.json': { month: '2026-10', part: 1, count: 40, articles: old },
    'outlets.json': r11Outlets(),
    'health.json': r11Health(),
  };
}
function mockFetch(url, options) {
  calls.push({ url, cache: options && options.cache });
  const path = String(url).split('?')[0].replace(/^.*?data\//, '');
  const jsonOk = (payload) => Promise.resolve({ ok: true, status: 200, json: async () => payload });
  if ((ctx.__mode || mode) === 'blocked') return Promise.reject(new TypeError('Failed to fetch'));
  if ((ctx.__mode || mode) === 'index404' && path === 'index.json') return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
  if ((ctx.__mode || mode) === 'indexbadjson' && path === 'index.json') return Promise.resolve({ ok: true, status: 200, json: async () => { throw new SyntaxError('Unexpected token'); } });
  if ((ctx.__mode || mode) === 'newest404' && path === 'stories/2026-12.json') return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
  if ((ctx.__mode || mode) === 'newestbadjson' && path === 'stories/2026-12.json') return Promise.resolve({ ok: true, status: 200, json: async () => { throw new SyntaxError('Unexpected token'); } });
  if ((ctx.__mode || mode) === 'older404' && path === 'stories/2026-11.json') return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
  if ((ctx.__mode || mode) === 'r11partial' && path === 'stories/2026-10.json') return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
  if ((ctx.__mode || mode) === 'health404' && path === 'health.json') return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
  if ((ctx.__mode || mode) === 'healthbadjson' && path === 'health.json') return Promise.resolve({ ok: true, status: 200, json: async () => { throw new SyntaxError('Unexpected token'); } });
  if ((ctx.__mode || mode) === 'healthreject' && path === 'health.json') return Promise.reject(new TypeError('Failed to fetch'));
  if ((ctx.__mode || mode) === 'outletsfail' && path === 'outlets.json') return Promise.reject(new TypeError('Failed to fetch'));
  if (!(path in payloads)) return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
  return jsonOk(payloads[path]);
}
const ctx = { document: { getElementById: el, querySelectorAll: () => [] }, console, Intl, Date, fetch: mockFetch, Promise, TypeError, SyntaxError };
vm.createContext(ctx);
vm.runInContext(src + '\n;globalThis.__api = { init, state, loadNextShard, loadAllRemainingShards, setOutletFilter, setLabelFilter, setSearchQuery, setMode: (next) => { globalThis.__mode = next; } };', ctx);
const api = ctx.__api;
(async () => {
  const out = {};
  const read = () => ({ feed: els.feed.innerHTML, header: els.headerMeta.textContent, statusCls: els.feedStatus.className, statusText: els.feedStatus.textContent, resultCount: (els.resultCount || {}).textContent || '', cards: (els.feed.innerHTML.match(/<article class="/g) || []).length, hasLoadOlder: els.feed.innerHTML.includes('id="loadOlder"'), hasLoadMore: els.feed.innerHTML.includes('id="loadMore"'), showMoreLeft: ((els.feed.innerHTML.match(/Show more articles \((\d+) left\)/) || [])[1] || '') });
  const reset = () => { els.feed.innerHTML = ''; els.headerMeta.textContent = ''; els.feedStatus.textContent = ''; els.feedStatus.className = ''; if (els.resultCount) els.resultCount.textContent = ''; delete ctx.__mode; };
  mode = 'blocked'; payloads = basePayloads(); await api.init(); out.blocked = read();
  reset(); mode = 'index404'; await api.init(); out.notFound = read();
  reset(); mode = 'indexbadjson'; await api.init(); out.brokenJson = read();
  reset(); mode = 'newest404'; await api.init(); out.newest404 = read();
  reset(); mode = 'newestbadjson'; await api.init(); out.newestBadJson = read();
  for (const drill of ['health404', 'healthbadjson', 'healthreject']) {
    reset(); mode = drill; payloads = basePayloads(); await api.init(); out[drill] = read();
  }
  reset(); mode = 'outletsfail'; payloads = basePayloads(); await api.init(); out.outletsfail = read();
  reset(); mode = 'ok'; payloads = basePayloads(); calls.length = 0; await api.init();
  out.first = read();
  out.firstState = { total: api.state.totalStories, loadedShards: api.state.loadedShards, shardCount: api.state.shards.length, titles: api.state.articles.map((a) => a.title), visible: api.state.visible, outletCount: api.state.outlets.size };
  out.firstCalls = calls.slice();
  const firstUrls = calls.map((call) => call.url);
  await api.loadNextShard();
  out.afterOlder = read();
  out.afterOlderState = { total: api.state.totalStories, loadedShards: api.state.loadedShards, titles: api.state.articles.map((a) => a.title), visible: api.state.visible };
  out.afterOlderCalls = calls.slice();
  reset(); mode = 'older404'; payloads = basePayloads(); await api.init(); out.olderFailureBefore = read(); await api.loadNextShard();
  out.olderFail = read();
  out.olderFailState = { loadedShards: api.state.loadedShards, error: api.state.olderError, titles: api.state.articles.map((a) => a.title) };
  reset(); mode = 'ok'; payloads = basePayloads(); calls.length = 0; await api.init();
  const cachedFirstUrls = calls.map((call) => call.url);
  payloads = basePayloads(); payloads['index.json'] = { version: 2, updated: '2026-12-25T04:00:00Z', total: 1, outletCounts: { 'herald-sun': 1 }, shards: [payloads['index.json'].shards[0]] };
  calls.length = 0; await api.init();
  const cachedSecondUrls = calls.map((call) => call.url);
  out.cachedOld = { firstUrls: cachedFirstUrls, secondUrls: cachedSecondUrls, total: api.state.totalStories, loadedShards: api.state.loadedShards, shardCount: api.state.shards.length, header: els.headerMeta.textContent, hasLoadOlder: read().hasLoadOlder, allNoStore: calls.every((call) => call.cache === 'no-store'), unique: cachedFirstUrls.every((url) => !cachedSecondUrls.includes(url)) };
  out.secondCalls = calls.slice();
  const secondUrls = calls.map((call) => call.url);
  out.cache = {
    count: firstUrls.length,
    urls: firstUrls,
    allVersioned: firstUrls.length === 4 && firstUrls.every((url) => /^data\/((index|outlets|health)\.json|stories\/2026-12\.json)\?v=\d+-\d+$/.test(url)),
    allNoStore: out.firstCalls.concat(out.afterOlderCalls).concat(out.secondCalls).every((call) => call.cache === 'no-store'),
    uniqueAcrossLoads: firstUrls.every((url) => !secondUrls.includes(url)),
    olderFetchedEarly: firstUrls.some((url) => url.includes('2026-11')),
    olderFetchedOnLoad: out.afterOlderCalls.some((call) => call.url.includes('2026-11.json')),
  };
  reset(); mode = 'ok'; payloads = r9Payloads(); calls.length = 0; await api.init();
  out.r9Chips = { html: els.outletChips.innerHTML, labels: els.labelChips.innerHTML, resultCount: (els.resultCount || {}).textContent || '', calls: calls.slice() };
  const filterPromise = api.setOutletFilter('the-age');
  out.r9FilterDuring = { loading: api.state.loadingAll, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', loadedShards: api.state.loadedShards };
  await filterPromise;
  out.r9FilterAfter = { loading: api.state.loadingAll, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', loadedShards: api.state.loadedShards, loaded: api.state.shards.length, titles: api.state.articles.map((a) => a.title), calls: calls.slice() };
  reset(); mode = 'ok'; payloads = r9Payloads(); calls.length = 0; await api.init();
  const searchPromise = api.setSearchQuery('Older Age');
  out.r9SearchDuring = { loading: api.state.loadingAll, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', loadedShards: api.state.loadedShards };
  await searchPromise;
  out.r9SearchAfter = { loading: api.state.loadingAll, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', loadedShards: api.state.loadedShards, shardCount: api.state.shards.length, titles: api.state.articles.map((a) => a.title), calls: calls.slice() };
  reset(); mode = 'ok'; payloads = r9Payloads(); calls.length = 0; await api.init();
  const labelPromise = api.setLabelFilter('Leans left');
  out.r9LabelDuring = { loading: api.state.loadingAll, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '' };
  await labelPromise;
  out.r9LabelAfter = { loading: api.state.loadingAll, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', loadedShards: api.state.loadedShards, titles: api.state.articles.map((a) => a.title) };
  reset(); mode = 'older404'; payloads = r9Payloads(); calls.length = 0; await api.init();
  await api.setSearchQuery('Older Age');
  out.r9AllFail = { loading: api.state.loadingAll, error: api.state.allError, loadedShards: api.state.loadedShards, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', titles: api.state.articles.map((a) => a.title) };
  api.setMode('ok');
  await api.loadAllRemainingShards();
  out.r9AllRetry = { loading: api.state.loadingAll, error: api.state.allError, loadedShards: api.state.loadedShards, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', titles: api.state.articles.map((a) => a.title) };
  await api.setSearchQuery('no-such-story-xyz');
  out.r9SearchEmpty = { loading: api.state.loadingAll, feed: els.feed.innerHTML, resultCount: (els.resultCount || {}).textContent || '', loadedShards: api.state.loadedShards };
  reset(); mode = 'ok'; payloads = r11TwoPayloads(); calls.length = 0; await api.init();
  out.r11TwoFirst = read();
  els.loadMore._listeners.click();
  out.r11TwoAfterShowMore = read();
  await api.loadNextShard();
  out.r11TwoAfterOlder = read();
  reset(); mode = 'ok'; payloads = r11Payloads(); calls.length = 0; await api.init();
  out.r11ThreeFirst = read();
  els.loadMore._listeners.click();
  out.r11ThreeAfterShowMore = read();
  await api.loadNextShard();
  out.r11ThreeAfterOlderOne = read();
  await api.loadNextShard();
  out.r11ThreeAfterOlderTwo = read();
  reset(); mode = 'ok'; payloads = r11Payloads(); calls.length = 0; await api.init();
  const r11FilterPromise = api.setOutletFilter('the-age');
  out.r11FilterDuring = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards };
  await r11FilterPromise;
  out.r11FilterAfter = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards };
  reset(); mode = 'ok'; payloads = r11Payloads(); calls.length = 0; await api.init();
  const r11SearchPromise = api.setSearchQuery('Shared');
  out.r11SearchDuring = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards };
  await r11SearchPromise;
  out.r11SearchAfter = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards };
  reset(); api.setMode('r11partial'); payloads = r11Payloads(); calls.length = 0; await api.init();
  await api.setOutletFilter('herald-sun');
  out.r11PartialFail = { ...read(), loading: api.state.loadingAll, error: api.state.allError, loadedShards: api.state.loadedShards };
  els.loadMore._listeners.click();
  out.r11PartialAfterShowMore = read();
  api.setMode('ok');
  await api.loadAllRemainingShards();
  out.r11PartialRetry = { ...read(), loading: api.state.loadingAll, error: api.state.allError, loadedShards: api.state.loadedShards };
  reset(); mode = 'ok'; payloads = r11Payloads(); calls.length = 0; await api.init();
  els.loadMore._listeners.click();
  await api.loadNextShard();
  out.r11OlderLoaded = read();
  api.setMode('r11partial');
  await api.loadNextShard();
  out.r11OlderFail = { ...read(), error: api.state.olderError, loadedShards: api.state.loadedShards };
  api.setMode('ok');
  await api.loadNextShard();
  out.r11OlderRetry = { ...read(), error: api.state.olderError, loadedShards: api.state.loadedShards };
  console.log(JSON.stringify(out));
})().catch((error) => console.log(JSON.stringify({ _error: error && error.stack || String(error) })));
"""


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


def load_saved_data():
    """Load docs/data/index.json and all story shards in index order."""
    data_dir = ROOT / "docs" / "data"
    index = json.loads((data_dir / "index.json").read_text(encoding="utf-8"))
    articles = []
    for shard in index.get("shards", []):
        shard_doc = json.loads((data_dir / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(shard_doc.get("articles", []))
    data = dict(index)
    data["articles"] = articles
    return data


def workflow_run_blocks(text: str) -> list[str]:
    """Return every shell block from a workflow's run: keys, for bash -n."""
    lines = text.splitlines()
    blocks: list[str] = []
    index = 0
    while index < len(lines):
        match = re.match(r"^(\s*)(?:-\s+)?run:\s*(.*)$", lines[index])
        if not match:
            index += 1
            continue
        key_indent = len(match.group(1))
        value = match.group(2).strip()
        if value in ("|", "|-", ">", ">-"):
            block_lines: list[str] = []
            index += 1
            while index < len(lines):
                line = lines[index]
                if not line.strip():
                    block_lines.append("")
                    index += 1
                    continue
                indent = len(line) - len(line.lstrip(" "))
                if indent <= key_indent:
                    break
                block_lines.append(line)
                index += 1
            nonempty = [line for line in block_lines if line.strip()]
            if nonempty:
                dedent = min(len(line) - len(line.lstrip(" ")) for line in nonempty)
                blocks.append("\n".join(line[dedent:] if line.strip() else "" for line in block_lines))
            continue
        if value:
            blocks.append(value)
        index += 1
    return blocks


def workflow_yaml_lint(name: str, text: str) -> list[str]:
    """Small stdlib lint for workflow structure, indentation and action pins."""
    errors: list[str] = []
    if "\t" in text:
        errors.append(f"{name}: tab character")
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip(" ")
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(stripped)
        if indent % 2:
            errors.append(f"{name}: odd indentation on line {number}")
        if line.rstrip() != line:
            errors.append(f"{name}: trailing whitespace on line {number}")
    top_keys = re.findall(r"^([A-Za-z_][A-Za-z0-9_-]*):", text, re.M)
    for required in ("name", "on", "permissions", "jobs"):
        if top_keys.count(required) != 1:
            errors.append(f"{name}: expected one top-level {required}")
    if len(top_keys) != len(set(top_keys)):
        errors.append(f"{name}: duplicate top-level key")
    jobs_match = re.search(r"^jobs:\s*$", text, re.M)
    if not jobs_match:
        errors.append(f"{name}: missing jobs")
        return errors
    jobs_text = text[jobs_match.end():]
    jobs = list(re.finditer(r"^  ([A-Za-z_][A-Za-z0-9_-]*):\s*$", jobs_text, re.M))
    if not jobs:
        errors.append(f"{name}: no jobs found")
    for index, job_match in enumerate(jobs):
        job_name = job_match.group(1)
        start = job_match.end()
        end = jobs[index + 1].start() if index + 1 < len(jobs) else len(jobs_text)
        block = jobs_text[start:end]
        for required in ("runs-on:", "timeout-minutes:", "permissions:", "steps:"):
            if required not in block:
                errors.append(f"{name}: job {job_name} missing {required}")
        parts = re.split(r"(?m)^      - name: .+$", block)[1:]
        if not parts:
            errors.append(f"{name}: job {job_name} has no named steps")
        for step_index, part in enumerate(parts, 1):
            if not re.search(r"^        (?:uses|run):", part, re.M):
                errors.append(f"{name}: job {job_name} step {step_index} has no uses or run")
    for uses in re.findall(r"^\s*uses:\s*(\S+)\s*$", text, re.M):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@v\d+", uses):
            errors.append(f"{name}: action not pinned to a major version: {uses}")
    return errors


def main() -> int:
    import faulthandler; faulthandler.dump_traceback_later(8, repeat=True)
    install_offline_guard()
    guard_calls_after_self_test = _NETWORK_GUARD["blocked"]
    c = load_collector()
    data = load_saved_data()
    articles = data["articles"]
    feeds = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))["feeds"]
    outlets = json.loads((ROOT / "docs" / "data" / "outlets.json").read_text(encoding="utf-8"))["outlets"]
    now = datetime.now(timezone.utc)
    report_text = c.format_section_report(articles, feeds)
    # 60. Duplicate audit inside one outlet, with cross-outlet stories kept separate.
    duplicate_spec = importlib.util.spec_from_file_location("r7_duplicate_audit", ROOT / "tests" / "duplicate_audit.py")
    duplicate_module = importlib.util.module_from_spec(duplicate_spec)
    duplicate_spec.loader.exec_module(duplicate_module)
    r7_dup_report = duplicate_module.audit_articles(articles)
    check(
        "duplicate audit normalizes AMP, tracking, mobile host and /story/ URL variants",
        duplicate_module.normalize_url("https://www.heraldsun.com.au/news/x/news-story/abc?utm_source=a&oc=5")
        == duplicate_module.normalize_url("https://m.heraldsun.com.au/news/x/story/abc/amp?outputType=amp&fbclid=z")
        == "heraldsun.com.au/news/x/story/abc"
        and duplicate_module.normalize_url("https://www.theage.com.au/national/x-20261225-p1.html?utm_medium=social")
        == "theage.com.au/national/x-20261225-p1.html",
    )
    r7_dup_sample = [
        {"outlet": "herald-sun", "title": "Same story", "link": "https://www.heraldsun.com.au/news/x/news-story/abc", "published": "2026-12-24T01:00:00Z", "summary": "Same summary."},
        {"outlet": "herald-sun", "title": "Same story", "link": "https://m.heraldsun.com.au/news/x/story/abc/amp?utm_source=fb", "published": "2026-12-24T02:00:00Z", "summary": "Same summary."},
        {"outlet": "the-age", "title": "Same story", "link": "https://www.theage.com.au/news/x/news-story/abc", "published": "2026-12-22T01:00:00Z", "summary": "First summary."},
        {"outlet": "the-age", "title": "Same story", "link": "https://www.theage.com.au/news/x/story/def", "published": "2026-12-25T01:00:00Z", "summary": "Later summary."},
    ]
    r7_dup_sample_report = duplicate_module.audit_articles(r7_dup_sample)
    check(
        "duplicate audit finds same-outlet URL variants, same-day title violations and allowed follow-ups without merging outlets",
        r7_dup_sample_report["withinOutletUrlDuplicateGroups"] == 1
        and r7_dup_sample_report["withinOutletTitleDuplicateGroups"] == 1
        and r7_dup_sample_report["withinOutletTitleFollowUpGroups"] == 1
        and r7_dup_sample_report["withinOutletTitleFollowUpArticles"] == 2
        and r7_dup_sample_report["crossOutletTitleGroupsKeptSeparate"] == 1
        and r7_dup_sample_report["crossOutletUrlGroupsKeptSeparate"] == 0
        and len(r7_dup_sample_report["infoLines"]) == 2
        and all(line.startswith("INFO:") for line in r7_dup_sample_report["infoLines"]),
        str(r7_dup_sample_report),
    )
    r9_follow_text = "same headline across a follow-up day"
    r9_dup_allowed = [
        {"outlet": "daily-telegraph", "title": r9_follow_text, "link": "https://www.dailytelegraph.com.au/news/a/news-story/a", "published": "2026-12-22T01:00:00Z", "summary": "Day one summary."},
        {"outlet": "daily-telegraph", "title": r9_follow_text, "link": "https://www.dailytelegraph.com.au/news/b/news-story/b", "published": "2026-12-24T01:00:00Z", "summary": "  Day \n two summary. "},
    ]
    r9_dup_allowed_report = duplicate_module.audit_articles(r9_dup_allowed)
    check(
        "same-title group more than one day apart with different summaries is allowed as an info follow-up",
        r9_dup_allowed_report["withinOutletTitleDuplicateGroups"] == 0
        and r9_dup_allowed_report["withinOutletTitleFollowUpGroups"] == 1
        and r9_dup_allowed_report["withinOutletTitleFollowUpArticles"] == 2
        and r9_dup_allowed_report["infoLines"][0].startswith("INFO: allowed same-title follow-up groups: 1 (2 stories")
        and r9_dup_allowed_report["samples"]["titleFollowUps"][0]["spanDays"] == 2,
        str(r9_dup_allowed_report),
    )
    r9_dup_same_day = [
        {"outlet": "the-west-australian", "title": r9_follow_text, "link": "https://thewest.com.au/news/a", "published": "2026-12-24T01:00:00Z", "summary": "Morning summary."},
        {"outlet": "the-west-australian", "title": r9_follow_text, "link": "https://thewest.com.au/news/b", "published": "2026-12-24T11:00:00Z", "summary": "Evening summary."},
    ]
    r9_dup_one_day = [
        {"outlet": "the-west-australian", "title": r9_follow_text, "link": "https://thewest.com.au/news/a", "published": "2026-12-24T01:00:00Z", "summary": "First summary."},
        {"outlet": "the-west-australian", "title": r9_follow_text, "link": "https://thewest.com.au/news/b", "published": "2026-12-25T01:00:00Z", "summary": "Second summary."},
    ]
    r9_dup_same_summary = [
        {"outlet": "the-west-australian", "title": r9_follow_text, "link": "https://thewest.com.au/news/a", "published": "2026-12-22T01:00:00Z", "summary": "Same summary."},
        {"outlet": "the-west-australian", "title": r9_follow_text, "link": "https://thewest.com.au/news/b", "published": "2026-12-25T01:00:00Z", "summary": " Same  summary. "},
    ]
    r9_dup_same_day_report = duplicate_module.audit_articles(r9_dup_same_day)
    r9_dup_one_day_report = duplicate_module.audit_articles(r9_dup_one_day)
    r9_dup_same_summary_report = duplicate_module.audit_articles(r9_dup_same_summary)
    check(
        "same-day same-title and one-day-apart same-title groups stay violations with no info line",
        r9_dup_same_day_report["withinOutletTitleDuplicateGroups"] == 1
        and r9_dup_same_day_report["withinOutletTitleFollowUpGroups"] == 0
        and r9_dup_same_day_report["infoLines"] == []
        and r9_dup_one_day_report["withinOutletTitleDuplicateGroups"] == 1
        and r9_dup_one_day_report["withinOutletTitleFollowUpGroups"] == 0
        and r9_dup_one_day_report["infoLines"] == [],
        str(r9_dup_same_day_report) + str(r9_dup_one_day_report),
    )
    check(
        "same-title stories more than one day apart with the same summary stay a violation",
        r9_dup_same_summary_report["withinOutletTitleDuplicateGroups"] == 1
        and r9_dup_same_summary_report["withinOutletTitleFollowUpGroups"] == 0
        and r9_dup_same_summary_report["infoLines"] == [],
        str(r9_dup_same_summary_report),
    )
    r9_original_load_articles = duplicate_module.load_articles
    r9_dup_cli_results = []
    try:
        for label, fixture in (("allowed", r9_dup_allowed), ("same-day", r9_dup_same_day)):
            duplicate_module.load_articles = lambda fixture=fixture: fixture
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = duplicate_module.main()
            parsed = json.loads(out_buf.getvalue())
            r9_dup_cli_results.append((label, rc, parsed["withinOutletTitleDuplicateGroups"], err_buf.getvalue()))
    finally:
        duplicate_module.load_articles = r9_original_load_articles
    check(
        "duplicate audit exits 0 with info lines on stderr for allowed follow-ups and exits 1 for same-day duplicates",
        r9_dup_cli_results[0][1] == 0 and r9_dup_cli_results[0][2] == 0
        and "INFO: allowed same-title follow-up groups: 1 (2 stories" in r9_dup_cli_results[0][3]
        and r9_dup_cli_results[1][1] == 1 and r9_dup_cli_results[1][2] == 1
        and "REJECT: same-title duplicate" in r9_dup_cli_results[1][3]
        and "same day" in r9_dup_cli_results[1][3],
        str(r9_dup_cli_results),
    )

    # Round 11: cross-day empty/short summary guard and clear pair reasons.
    r11_herald_titles = {
        "weather report for moorabbin",
        "weather report for macedon ranges",
        "weather report for albury wodonga",
        "weather report for mildura",
        "weather report for whittlesea",
    }
    r11_herald_pairs = [
        a for a in articles
        if a.get("outlet") == "herald-sun"
        and duplicate_module.normalize_title(a.get("title")) in r11_herald_titles
    ]
    r11_herald_report = duplicate_module.audit_articles(r11_herald_pairs)
    check(
        "round 11: five real Herald Sun weather report groups (three daily reports each) pass with different links, empty summaries and gap over 24 hours",
        len(r11_herald_pairs) == 15
        and r11_herald_report["withinOutletUrlDuplicateGroups"] == 0
        and r11_herald_report["withinOutletTitleDuplicateGroups"] == 0
        and r11_herald_report["withinOutletTitleFollowUpGroups"] == 5
        and r11_herald_report["withinOutletTitleFollowUpArticles"] == 15
        and len(r11_herald_report["infoLines"]) == 6
        and all(
            group["allowed"] and group["linksDiffer"] and group["summariesEmpty"]
            and group["gapHours"] > 24 and "both summaries empty" in group["reason"]
            for group in r11_herald_report["samples"]["titleFollowUps"]
        )
        and all(
            any(title in line for line in r11_herald_report["infoLines"])
            for title in r11_herald_titles
        ),
        str(r11_herald_report),
    )

    def r11_pair(title: str, link_a: str, link_b: str, pub_a: str, pub_b: str,
                 sum_a: str = "", sum_b: str = "") -> list[dict]:
        return [
            {"outlet": "herald-sun", "title": title, "link": link_a, "published": pub_a, "summary": sum_a},
            {"outlet": "herald-sun", "title": title, "link": link_b, "published": pub_b, "summary": sum_b},
        ]

    r11_same_link = r11_pair(
        "Same link pair test",
        "https://www.heraldsun.com.au/news/x/news-story/abc",
        "https://m.heraldsun.com.au/news/x/story/abc/amp?utm_source=test",
        "2026-12-25T10:00:00Z", "2026-12-27T10:00:00Z",
    )
    r11_same_day = r11_pair(
        "Same day pair test",
        "https://www.heraldsun.com.au/news/a/news-story/a",
        "https://www.heraldsun.com.au/news/b/news-story/b",
        "2026-12-27T01:00:00Z", "2026-12-27T11:00:00Z",
    )
    r11_matching_summary = r11_pair(
        "Matching summary pair test",
        "https://www.heraldsun.com.au/news/c/news-story/c",
        "https://www.heraldsun.com.au/news/d/news-story/d",
        "2026-12-25T10:00:00Z", "2026-12-27T10:00:00Z",
        "Rain and strong winds today.", "Rain and strong winds today.",
    )
    r11_gap_24 = r11_pair(
        "Gap 24 hour pair test",
        "https://www.heraldsun.com.au/news/e/news-story/e",
        "https://www.heraldsun.com.au/news/f/news-story/f",
        "2026-12-25T10:00:00Z", "2026-12-26T10:00:00Z",
        "First short summary.", "Second short summary.",
    )
    r11_same_link_report = duplicate_module.audit_articles(r11_same_link)
    r11_same_day_report = duplicate_module.audit_articles(r11_same_day)
    r11_matching_summary_report = duplicate_module.audit_articles(r11_matching_summary)
    r11_gap_24_report = duplicate_module.audit_articles(r11_gap_24)
    r11_weather_gap = r11_pair(
        "Weather report for Port Lincoln",
        "https://www.adelaidenow.com.au/news/south-australia/weather-a/news-story/a",
        "https://www.adelaidenow.com.au/news/south-australia/weather-b/news-story/b",
        "2026-12-26T14:00:00Z", "2026-12-27T06:00:00Z",
    )
    r11_weather_gap_report = duplicate_module.audit_articles(r11_weather_gap)
    check(
        "round 11: cross-day daily weather report pair under 24 hours is an allowed follow-up",
        r11_weather_gap_report["withinOutletTitleDuplicateGroups"] == 0
        and r11_weather_gap_report["withinOutletTitleFollowUpGroups"] == 1
        and r11_weather_gap_report["samples"]["titleFollowUps"][0]["allowed"]
        and "on different days" in r11_weather_gap_report["samples"]["titleFollowUps"][0]["reason"],
        str(r11_weather_gap_report),
    )
    check(
        "round 11: same-link copy still fails even across two days with empty summaries",
        r11_same_link_report["withinOutletUrlDuplicateGroups"] == 1
        and r11_same_link_report["withinOutletTitleDuplicateGroups"] == 1
        and r11_same_link_report["withinOutletTitleFollowUpGroups"] == 0
        and "same link" in r11_same_link_report["samples"]["titleDuplicates"][0]["reason"],
        str(r11_same_link_report),
    )
    check(
        "round 11: same-day same-title pair still fails",
        r11_same_day_report["withinOutletTitleDuplicateGroups"] == 1
        and r11_same_day_report["withinOutletTitleFollowUpGroups"] == 0
        and "same day" in r11_same_day_report["samples"]["titleDuplicates"][0]["reason"],
        str(r11_same_day_report),
    )
    check(
        "round 11: cross-day pair with a real matching summary still fails",
        r11_matching_summary_report["withinOutletTitleDuplicateGroups"] == 1
        and r11_matching_summary_report["withinOutletTitleFollowUpGroups"] == 0
        and "matching summary with real text" in r11_matching_summary_report["samples"]["titleDuplicates"][0]["reason"],
        str(r11_matching_summary_report),
    )
    check(
        "round 11: cross-day pair with a gap of 24 hours or less still fails",
        r11_gap_24_report["withinOutletTitleDuplicateGroups"] == 1
        and r11_gap_24_report["withinOutletTitleFollowUpGroups"] == 0
        and "gap 24 hours or less" in r11_gap_24_report["samples"]["titleDuplicates"][0]["reason"],
        str(r11_gap_24_report),
    )

    r11_original_load = duplicate_module.load_articles
    r11_allowed_err = io.StringIO()
    try:
        duplicate_module.load_articles = lambda: r11_herald_pairs
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(r11_allowed_err):
            r11_allowed_rc = duplicate_module.main()
    finally:
        duplicate_module.load_articles = r11_original_load
    l11_allowed_err = r11_allowed_err.getvalue()
    check(
        "round 11: allowed weather pairs print why each pair passed",
        r11_allowed_rc == 0
        and l11_allowed_err.count("INFO: allowed same-title follow-up:") == 5
        and all(title in l11_allowed_err for title in r11_herald_titles)
        and "reason: different links; both summaries empty; gap" in l11_allowed_err,
        l11_allowed_err,
    )
    r11_original_load = duplicate_module.load_articles
    r11_reject_err = io.StringIO()
    try:
        duplicate_module.load_articles = lambda: r11_same_link + r11_same_day + r11_matching_summary + r11_gap_24
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(r11_reject_err):
            r11_reject_rc = duplicate_module.main()
    finally:
        duplicate_module.load_articles = r11_original_load
    r11_reject_err_text = r11_reject_err.getvalue()
    check(
        "round 11: rejected pairs print the reason they failed",
        r11_reject_rc == 1
        and r11_reject_err_text.count("REJECT: same-title duplicate:") == 4
        and "same link" in r11_reject_err_text
        and "same day" in r11_reject_err_text
        and "matching summary with real text" in r11_reject_err_text
        and "gap 24 hours or less" in r11_reject_err_text,
        r11_reject_err_text,
    )

    check(
        "saved data duplicate audit separates allowed follow-ups from violations and has no URL or near-title duplicates",
        r7_dup_report["withinOutletUrlDuplicateGroups"] == 0
        and r7_dup_report["withinOutletNearTitlePairs"] == 0
        and all(
            group["allowed"] and group["linksDiffer"]
            and (group["gapHours"] > 24 or "on different days" in group["reason"])
            and (group["summariesEmpty"] or group["summariesDiffer"]) and group["reason"]
            for group in r7_dup_report["samples"]["titleFollowUps"]
        )
        and all(not group["allowed"] and group["reason"] for group in r7_dup_report["samples"]["titleDuplicates"])
        and all(line.startswith("INFO:") for line in r7_dup_report["infoLines"])
        and all(line.startswith("REJECT:") for line in r7_dup_report["rejectLines"]),
        str({key: r7_dup_report[key] for key in ("totalArticles", "withinOutletUrlDuplicateGroups", "withinOutletTitleDuplicateGroups", "withinOutletTitleFollowUpGroups", "withinOutletTitleFollowUpArticles", "withinOutletNearTitlePairs")}),
    )
    r8_follow_ups = r7_dup_report["samples"]["titleFollowUps"]
    r8_title_dup = next(
        (group for group in r8_follow_ups if group.get("allowed") and group.get("count", 0) >= 2 and len(group.get("dates", [])) >= 2),
        None,
    )
    check(
        "a current saved-data same-title follow-up is allowed with different links, multiple dates and an allowed reason (URL dedupe unchanged)",
        r8_title_dup is not None and r8_title_dup["count"] >= 2 and len(r8_title_dup["dates"]) >= 2
        and r8_title_dup["linksDiffer"] is True and r8_title_dup["reason"]
        and r7_dup_report["withinOutletUrlDuplicateGroups"] == 0,
        str(r8_title_dup),
    )

    # Round 12: index quality and duplicate audit must use one shared rule.
    def r12_quality_counts(quality: dict) -> dict:
        return {
            "duplicateLinkGroups": quality.get("duplicateLinkGroups"),
            "duplicateLinks": quality.get("duplicateLinks"),
            "titleFollowUpGroups": quality.get("titleFollowUpGroups"),
            "titleFollowUpStories": quality.get("titleFollowUpStories"),
            "titleDuplicateGroups": quality.get("titleDuplicateGroups"),
            "titleDuplicateStories": quality.get("titleDuplicateStories"),
        }

    r12_audit_counts = {
        "duplicateLinkGroups": r7_dup_report["withinOutletUrlDuplicateGroups"],
        "duplicateLinks": r7_dup_report["withinOutletUrlDuplicateArticles"] - r7_dup_report["withinOutletUrlDuplicateGroups"],
        "titleFollowUpGroups": r7_dup_report["withinOutletTitleFollowUpGroups"],
        "titleFollowUpStories": r7_dup_report["withinOutletTitleFollowUpArticles"],
        "titleDuplicateGroups": r7_dup_report["withinOutletTitleDuplicateGroups"],
        "titleDuplicateStories": r7_dup_report["withinOutletTitleDuplicateArticles"],
    }
    r12_saved_quality = r12_quality_counts(data.get("quality") or {})
    r12_saved_stories = []
    for r12_shard in data.get("shards", []):
        r12_saved_stories.extend(json.loads((ROOT / "docs" / "data" / r12_shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    r12_fresh_quality = r12_quality_counts(c.data_quality_summary(articles, r12_saved_stories))
    check(
        "collector quality and duplicate audit agree on saved data (About panel counts match the audit)",
        r12_saved_quality == r12_audit_counts
        and r12_fresh_quality == r12_audit_counts
        and hasattr(c, "evaluate_same_title_group")
        and duplicate_module.evaluate_title_group is duplicate_module._collector.evaluate_same_title_group
        and Path(duplicate_module._collector.__file__).resolve() == Path(c.__file__).resolve(),
        f"audit={r12_audit_counts} index={r12_saved_quality} fresh={r12_fresh_quality}",
    )

    # ------------------------------------------------------------------
    # Round 8: sharded story data, run history, cold-start order and retry
    # ------------------------------------------------------------------

    def r8_story(index: int, published: str, summary_len: int = 20, outlet: str = "herald-sun") -> dict:
        summary_text = ("This is a test summary sentence. " * 20)[:max(8, summary_len)]
        return {
            "outlet": outlet,
            "outletName": "Herald Sun" if outlet == "herald-sun" else outlet,
            "title": f"Shard test story {index}",
            "link": f"https://www.heraldsun.com.au/news/shard-{index}/news-story/{index}",
            "published": published,
            "firstSeen": published,
            "section": "News",
            "sectionRaw": "news",
            "sectionSource": "url",
            "summary": summary_text,
            "summarySource": "feed",
            "source": "bing",
        }

    r8_tz_months = {
        "2026-12-31T12:30:00Z": "2026-12",  # 11:30 pm AEDT, still December
        "2026-12-31T13:30:00Z": "2027-01",  # 12:30 am AEDT, January
        "2026-01-31T12:30:00Z": "2026-01",
        "2026-01-31T13:30:00Z": "2026-02",
        "2026-06-30T13:30:00Z": "2026-06",  # 11:30 pm AEST
        "2026-06-30T14:30:00Z": "2026-07",  # 12:30 am AEST
        "2026-10-31T12:30:00Z": "2026-10",
        "2026-10-31T13:30:00Z": "2026-11",
    }
    check(
        "shard month uses the Melbourne calendar month across time zones and DST",
        all(c.shard_month(published) == expected for published, expected in r8_tz_months.items())
        and c.shard_month("2026-04-04T15:30:00Z") == "2026-04"
        and c.shard_month(None) == "0000-00",
        str({published: c.shard_month(published) for published in r8_tz_months}),
    )
    r8_fields_story = r8_story(1, "2026-12-20T01:00:00Z", 80)
    r8_entries, r8_files = c.build_shard_files([r8_fields_story])
    r8_roundtrip = json.loads(r8_files["stories/2026-12.json"].decode("utf-8"))["articles"][0]
    check(
        "story fields and values are unchanged in a shard and shard files stay under 500 KB",
        r8_roundtrip == r8_fields_story
        and set(r8_roundtrip.keys()) == set(r8_fields_story.keys())
        and len(r8_files["stories/2026-12.json"]) <= c.SHARD_MAX_BYTES
        and c.SHARD_MAX_BYTES == 500_000,
        str(r8_entries),
    )

    r8_temp_feeds = [{
        "outlet": "herald-sun", "name": "Herald Sun", "type": "bing", "url": "https://example.com/rss", "domain": "heraldsun.com.au",
    }]

    def r8_make_story(index: int, published: str, summary_len: int = 280) -> dict:
        return r8_story(index, published, summary_len)

    with tempfile.TemporaryDirectory() as r8_dir:
        r8_index = Path(r8_dir) / "index.json"
        r8_articles = [
            r8_story(1, "2026-12-20T01:00:00Z"),
            r8_story(2, "2026-10-20T01:00:00Z"),
            r8_story(3, "2026-09-20T01:00:00Z"),
        ]
        r8_output = {"updated": "2026-12-25T03:00:00Z", "articles": r8_articles, "outletCounts": {"herald-sun": 3}}
        r8_saved = c.write_articles_output(r8_output, r8_temp_feeds, path=r8_index)
        r8_index_doc = json.loads(r8_index.read_text(encoding="utf-8"))
        old_data_path = c.DATA_PATH
        c.DATA_PATH = r8_index
        try:
            r8_loaded = c.load_existing(strict=True)
            r8_layout_errors = c.validate_shard_layout(dict(r8_index_doc, articles=r8_loaded["articles"]), r8_index)
        finally:
            c.DATA_PATH = old_data_path
        check(
            "writer splits stories into newest-first monthly shards with an index and no empty month files",
            r8_saved is True
            and [shard["month"] for shard in r8_index_doc["shards"]] == ["2026-12", "2026-10", "2026-09"]
            and [shard["file"] for shard in r8_index_doc["shards"]] == ["stories/2026-12.json", "stories/2026-10.json", "stories/2026-09.json"]
            and r8_index_doc["total"] == 3 and r8_index_doc["outletCounts"] == {"herald-sun": 3}
            and not (r8_index.parent / "stories" / "2026-11.json").exists()
            and r8_layout_errors == []
            and [a["link"] for a in r8_loaded["articles"]] == [a["link"] for a in r8_articles]
            and not (r8_index.parent / "articles.json").exists(),
            str(r8_index_doc.get("shards")) + str(r8_layout_errors),
        )
        # Rebuild with one month removed: the deleted shard must leave no
        # broken index link and no stale file.
        r8_pruned_output = {"updated": "2026-12-25T04:00:00Z", "articles": [r8_articles[0], r8_articles[2]], "outletCounts": {"herald-sun": 2}}
        r8_saved_again = c.write_articles_output(r8_pruned_output, r8_temp_feeds, path=r8_index, allow_prune=True)
        r8_index_doc2 = json.loads(r8_index.read_text(encoding="utf-8"))
        check(
            "deleting a month removes its shard file and index entry with no broken index links",
            r8_saved_again is True
            and not (r8_index.parent / "stories" / "2026-10.json").exists()
            and [shard["month"] for shard in r8_index_doc2["shards"]] == ["2026-12", "2026-09"]
            and c.validate_shard_layout(dict(r8_index_doc2, articles=r8_pruned_output["articles"]), r8_index) == []
            and all((r8_index.parent / shard["file"]).is_file() for shard in r8_index_doc2["shards"]),
            str(r8_index_doc2.get("shards")),
        )
        # A shard deleted by hand, while still listed, is caught by validation
        # and strict loading instead of being silently ignored.
        (r8_index.parent / "stories" / "2026-09.json").unlink()
        r8_missing_errors = c.validate_shard_layout(dict(r8_index_doc2, articles=r8_pruned_output["articles"]), r8_index)
        c.DATA_PATH = r8_index
        try:
            try:
                c.load_existing(strict=True)
                r8_strict_raised = False
            except ValueError as exc:
                r8_strict_raised = "missing shard file" in str(exc)
        finally:
            c.DATA_PATH = old_data_path
        check(
            "a shard deleted by hand is reported as a missing shard, not a silent gap",
            any("missing shard file" in error for error in r8_missing_errors) and r8_strict_raised,
            str(r8_missing_errors),
        )

    # A story moves to the next part of its month when newer stories push the
    # first part past 500 KB. No story is lost or duplicated.
    r8_base_stories = [
        r8_make_story(1000 + i, (datetime(2026, 12, 1, tzinfo=timezone.utc) + timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        for i in range(450)
    ]
    r8_base_entries, r8_base_files = c.build_shard_files(r8_base_stories)
    r8_moving_target = r8_base_stories[0]
    r8_base_target_in_last_part = r8_moving_target["link"] in r8_base_files[r8_base_entries[-1]["file"]].decode("utf-8")
    r8_newer_stories = [
        r8_make_story(2000 + i, (datetime(2026, 12, 20, tzinfo=timezone.utc) + timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        for i in range(300)
    ]
    r8_grown = r8_base_stories + r8_newer_stories
    r8_grown_entries, r8_grown_files = c.build_shard_files(r8_grown)
    r8_grown_rebuilt_entries, r8_grown_rebuilt_files = c.build_shard_files(list(reversed(r8_grown)))
    r8_all_grown_links = []
    for content in r8_grown_files.values():
        r8_all_grown_links.extend(a["link"] for a in json.loads(content.decode("utf-8"))["articles"])
    check(
        "a story moves to a new shard part as data grows with no loss or duplicate",
        len(r8_base_entries) >= 1 and r8_base_target_in_last_part
        and all(len(content) <= c.SHARD_MAX_BYTES for content in r8_base_files.values())
        and len(r8_grown_entries) > len(r8_base_entries)
        and len(r8_grown_entries) >= 2
        and all(entry["month"] == "2026-12" for entry in r8_grown_entries)
        and [entry["part"] for entry in r8_grown_entries] == list(range(1, len(r8_grown_entries) + 1))
        and all(len(content) <= c.SHARD_MAX_BYTES for content in r8_grown_files.values())
        and r8_moving_target["link"] not in r8_grown_files["stories/2026-12.json"].decode("utf-8")
        and r8_moving_target["link"] in r8_grown_files[r8_grown_entries[-1]["file"]].decode("utf-8")
        and len(r8_all_grown_links) == len(r8_grown) and len(set(r8_all_grown_links)) == len(r8_grown)
        and r8_grown_rebuilt_files == r8_grown_files,
        f"base={len(r8_base_files['stories/2026-12.json'])} grown={[(e['file'], e['bytes'], e['count']) for e in r8_grown_entries]}",
    )

    # Synthetic 2000 and 3000 story sets: every shard stays below 500 KB.
    r8_scale_shards_ok = True
    r8_scale_details = {}
    for r8_count, r8_days in ((2000, 30), (3000, 45)):
        r8_now = datetime(2026, 12, 25, 5, 0, tzinfo=timezone.utc)
        r8_synth = [
            r8_story(10000 + i, (r8_now - timedelta(seconds=int(i * r8_days * 86400 / r8_count))).strftime("%Y-%m-%dT%H:%M:%SZ"), 270)
            for i in range(r8_count)
        ]
        r8_entries_s, r8_files_s = c.build_shard_files(r8_synth)
        r8_total = sum(entry["count"] for entry in r8_entries_s)
        r8_ordered = all(
            r8_entries_s[i]["month"] >= r8_entries_s[i + 1]["month"]
            for i in range(len(r8_entries_s) - 1)
        )
        r8_scale_details[str(r8_count)] = {
            "shards": len(r8_entries_s),
            "maxBytes": max(len(content) for content in r8_files_s.values()),
            "months": [entry["month"] for entry in r8_entries_s],
        }
        if not (
            r8_total == r8_count and r8_ordered
            and all(len(content) <= 500_000 for content in r8_files_s.values())
            and all(entry["file"] == f"stories/{c.shard_filename(entry['month'], entry['part'])}" for entry in r8_entries_s)
        ):
            r8_scale_shards_ok = False
    check(
        "2000 and 3000 synthetic stories split into shards under 500 KB raw, newest first",
        r8_scale_shards_ok, str(r8_scale_details),
    )

    # 14-day rule across shards, run history recording, and real main() with
    # offline fake feeds in a subprocess.
    r8_runs_path = ROOT / "docs" / "data" / "runs.json"
    with tempfile.TemporaryDirectory() as r8_runs_dir:
        r8_runs_tmp = Path(r8_runs_dir) / "runs.json"
        for index in range(25):
            c.record_run({
                "time": f"2026-12-25T{index // 60:02d}:{index % 60:02d}:00Z",
                "added": index, "rejected": 0, "brokenRemoved": 0, "duration": 1.25, "status": "ok",
            }, path=r8_runs_tmp)
        r8_runs_doc = json.loads(r8_runs_tmp.read_text(encoding="utf-8"))
        r8_runs_size = r8_runs_tmp.stat().st_size
        r8_runs_tmp.write_text(json.dumps({"runs": [
            {"time": f"2026-12-24T00:0{i}:00Z", "added": 0, "rejected": 0, "brokenRemoved": 0, "duration": 1, "status": "ok", "padding": "x" * 5000}
            for i in range(4)
        ]}), encoding="utf-8")
        c.record_run({"time": "2026-12-25T05:00:00Z", "added": 1, "rejected": 0, "brokenRemoved": 0, "duration": 2.0, "status": "warn"}, path=r8_runs_tmp)
        r8_capped_size = r8_runs_tmp.stat().st_size
        r8_capped_doc = json.loads(r8_runs_tmp.read_text(encoding="utf-8"))
        check(
            "run history keeps the last 20 runs, has the six fields and caps file size",
            c.RUNS_MAX_ENTRIES == 20 and len(r8_runs_doc["runs"]) == 20
            and r8_runs_doc["runs"][0]["added"] == 5 and r8_runs_doc["runs"][-1]["added"] == 24
            and set(r8_runs_doc["runs"][-1].keys()) == {"time", "added", "rejected", "brokenRemoved", "duration", "status"}
            and r8_runs_size <= c.RUNS_MAX_BYTES
            and r8_capped_size <= c.RUNS_MAX_BYTES
            and len(r8_capped_doc["runs"]) == 5 and r8_capped_doc["runs"][-1]["status"] == "warn"
            and all("padding" not in entry for entry in r8_capped_doc["runs"]),
            f"size={r8_runs_size} capped={r8_capped_size} cappedRuns={len(r8_capped_doc['runs'])}",
        )

    r8_main_script = r'''
import importlib.util, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import email.utils

root = Path(sys.argv[1]); work = Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("collector_r8main", root / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
data_dir = work / "docs" / "data"; data_dir.mkdir(parents=True)
c.DATA_PATH = data_dir / "index.json"
c.HEALTH_PATH = data_dir / "health.json"
c.RUNS_PATH = data_dir / "runs.json"
c.FEEDS_PATH = work / "feeds.json"
now = datetime.now(timezone.utc)
feeds = [{"outlet": "herald-sun", "name": "Herald Sun", "type": "direct", "url": "https://example.com/feed.xml", "domain": "heraldsun.com.au"}]
(work / "feeds.json").write_text(json.dumps({"feeds": feeds}), encoding="utf-8")

def old_story(title, link, published):
    stamp = published.strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"outlet": "herald-sun", "outletName": "Herald Sun", "title": title, "link": link, "published": stamp, "firstSeen": stamp, "section": "News", "sectionRaw": "news", "sectionSource": "url", "summary": "Old summary.", "summarySource": "feed", "source": "bing"}
old_article = old_story("Old story across months", "https://www.heraldsun.com.au/news/old/news-story/old", now - timedelta(days=40))
recent_article = old_story("Recent story", "https://www.heraldsun.com.au/news/recent/news-story/recent", now - timedelta(days=2))
(c.write_articles_output)({"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "articles": [old_article, recent_article], "outletCounts": {"herald-sun": 2}}, feeds)

def fake_fetch(url):
    pub = email.utils.format_datetime(now - timedelta(hours=1), usegmt=True)
    items = "".join(
        f"<item><title>Fresh story {i}</title><link>https://www.heraldsun.com.au/news/fresh-{i}/news-story/fresh-{i}</link><pubDate>{pub}</pubDate><description>Fresh summary sentence {i}.</description></item>"
        for i in range(15)
    )
    return f'<rss version="2.0"><channel>{items}</channel></rss>'.encode("utf-8")

c.fetch = fake_fetch
c.fetch_page_section = lambda url: ""
c.time.sleep = lambda seconds: None
c.remove_broken_links = lambda articles, run_dt: (articles, [])
sys.argv = ["collector/collect.py"]
rc = getattr(c, "main")([])
index = json.loads(c.DATA_PATH.read_text(encoding="utf-8"))
runs = json.loads(c.RUNS_PATH.read_text(encoding="utf-8"))["runs"]
articles = []
for shard in index["shards"]:
    articles.extend(json.loads((c.DATA_PATH.parent / shard["file"]).read_text(encoding="utf-8"))["articles"])
shard_files = sorted(p.name for p in (c.DATA_PATH.parent / "stories").glob("*.json"))
health = json.loads(c.HEALTH_PATH.read_text(encoding="utf-8"))
old_month = c.shard_month(old_article["published"])
print(json.dumps({"rc": rc, "index": index, "runs": runs, "titles": [a["title"] for a in articles], "shardFiles": shard_files, "healthStatus": health.get("status"), "oldMonth": old_month, "layoutErrors": c.validate_shard_layout(dict(index, articles=articles))}))
'''
    with tempfile.TemporaryDirectory() as r8_main_dir:
        r8_main_proc = subprocess.run(
            [sys.executable, "-c", r8_main_script, str(ROOT), r8_main_dir],
            cwd=str(ROOT), capture_output=True, text=True, timeout=30,
        )
        r8_main_out = None
        try:
            r8_main_out = json.loads(r8_main_proc.stdout.strip().splitlines()[-1])
        except Exception:
            r8_main_out = None
        check(
            "collector main prunes stories older than 14 days across shards and removes the old shard",
            r8_main_proc.returncode == 0 and r8_main_out is not None
            and r8_main_out["rc"] == 0
            and "Old story across months" not in r8_main_out["titles"]
            and "Recent story" in r8_main_out["titles"]
            and len(r8_main_out["titles"]) == 16
            and r8_main_out["index"]["total"] == 16
            and all(shard["month"] != r8_main_out["oldMonth"] for shard in r8_main_out["index"]["shards"])
            and r8_main_out["layoutErrors"] == []
            and (r8_main_out["oldMonth"] + ".json") not in r8_main_out["shardFiles"],
            (r8_main_proc.stderr or r8_main_proc.stdout)[-600:],
        )
        check(
            "collector main records a run history entry with time, added, rejected, broken removed, duration and status",
            r8_main_out is not None and len(r8_main_out["runs"]) == 1
            and set(r8_main_out["runs"][0].keys()) == {"time", "added", "rejected", "brokenRemoved", "duration", "status"}
            and r8_main_out["runs"][0]["added"] == 15 and r8_main_out["runs"][0]["rejected"] == 0
            and r8_main_out["runs"][0]["brokenRemoved"] == 0
            and r8_main_out["runs"][0]["duration"] >= 0
            and r8_main_out["runs"][0]["status"] == r8_main_out["healthStatus"],
            str(r8_main_out)[:500],
        )

    # Cold start: priority order, cap of 2, and Retry-After backoff then stop.
    check(
        "collector main fetches primary feeds before Google and passes Bing counts for priority order",
        'primary_counts[outlet] = result["primaryItems"]' in collector_src
        and "primary_counts=primary_counts" in collector_src
        and collector_src.index('primary_counts[outlet] = result["primaryItems"]')
        < collector_src.index("fallback_feeds, cutoff, cache=google_cache, primary_counts=primary_counts"),
    )
    check(
        "Retry-After parses seconds and HTTP dates",
        c.parse_retry_after("12") == 12.0
        and c.parse_retry_after("Sat, 25 Dec 2026 05:00:30 GMT", r7_now) == 30.0
        and c.parse_retry_after("not a delay") is None
        and c.parse_retry_after(None) is None,
    )
    r8_retry_sleeps = []
    r8_retry_calls = []
    r8_http_retry = urllib.error.HTTPError(
        "https://news.google.com/rss/articles/x", 429, "Too Many Requests", {"Retry-After": "9"}, None
    )

    def r8_retry_fetch(url, timeout):
        r8_retry_calls.append(url)
        raise r8_http_retry

    r8_caught_refusal = None
    try:
        c.decode_google_link(google_links[0], fetch_page=r8_retry_fetch, sleep_fn=r8_retry_sleeps.append, raise_on_refusal=True)
    except c.GoogleRefusedError as exc:
        r8_caught_refusal = exc
    check(
        "HTTP 429 with Retry-After backs off once and stops without another request",
        r8_caught_refusal is not None and r8_caught_refusal.retry_after == 9.0
        and r8_retry_sleeps == [9.0] and len(r8_retry_calls) == 1
        and "Retry-After 9s" in str(r8_caught_refusal),
        f"sleeps={r8_retry_sleeps} calls={len(r8_retry_calls)} err={r8_caught_refusal}",
    )
    r8_retry_state = {}

    def r8_refuse_with_retry(link, timeout):
        raise c.GoogleRefusedError("HTTP 429; Retry-After 9s", retry_after=9.0)

    r8_retry_meta_articles, r8_retry_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links[:2]),
        decode_fn=r8_refuse_with_retry, cache={}, refusal_state=r8_retry_state,
    )
    check(
        "Google refusal records Retry-After and does not decode the next link",
        r8_retry_meta_articles == [] and r8_retry_meta.get("attempted") == 1
        and r8_retry_meta.get("retryAfter") == 9.0 and r8_retry_state.get("retryAfter") == 9.0
        and "Retry-After 9s" in (r8_retry_meta.get("error") or ""),
        str(r8_retry_meta),
    )
    r8_priority_feeds = [
        dict(google_feed, outlet=f"p{index}", fallbackUrl=f"https://news.google.com/rss/search?q=r8prio{index}")
        for index in range(6)
    ]
    r8_priority_counts = {"p0": 14, "p1": 20, "p2": 5, "p3": 20, "p4": 0, "p5": 8}
    r8_priority_order = []

    def r8_priority_fetch(url: str) -> bytes:
        index = url.rsplit("r8prio", 1)[-1]
        return google_rss([f"https://news.google.com/rss/articles/CBMiR8P{index}?oc=5"])

    def r8_priority_decode(link: str, timeout: float) -> str:
        r8_priority_order.append(link.rsplit("R8P", 1)[-1].split("?", 1)[0])
        return "https://www.heraldsun.com.au/news/r8-priority/news-story/ok"

    r8_priority_results = c.collect_google_fallbacks(
        r8_priority_feeds, fixture_cutoff, cache={}, workers=1,
        fetch_fn=r8_priority_fetch, decode_fn=r8_priority_decode, primary_counts=r8_priority_counts,
    )
    check(
        "Google backup decodes papers with the fewest Bing items first",
        r8_priority_order == ["4", "2", "5", "0", "1", "3"]
        and len(r8_priority_results) == 6,
        str(r8_priority_order),
    )
    check(
        "Google worker pool never uses more than 2 decodes when asked for more",
        c.GOOGLE_DECODE_WORKERS == 2
        and "GOOGLE_RETRY_AFTER_MAX" in collector_src
        and "Retry-After" in collector_src,
    )

    # Site sharding behaviour from the Node init probe.
    if init_probe is not None and "_error" not in init_probe:
        first_state = init_probe.get("firstState", {})
        first_read = init_probe.get("first", {})
        older_state = init_probe.get("afterOlderState", {})
        older_read = init_probe.get("afterOlder", {})
        older_fail = init_probe.get("olderFail", {})
        older_fail_state = init_probe.get("olderFailState", {})
        cached_old = init_probe.get("cachedOld", {})
        cache_probe = init_probe.get("cache", {})
        check(
            "site loads the newest shard first, keeps total count visible and shows Load older",
            first_state.get("total") == 2 and first_state.get("loadedShards") == 1
            and first_state.get("shardCount") == 2
            and first_state.get("titles") == ["Surviving headline"]
            and first_read.get("resultCount") == "1 shown in loaded stories of 2 total"
            and first_read.get("hasLoadOlder") is True and first_read.get("hasLoadMore") is False
            and cache_probe.get("count") == 4 and cache_probe.get("olderFetchedEarly") is False,
            str(first_state) + str(first_read),
        )
        check(
            "Load older fetches the next shard and adds its stories without losing order",
            older_state.get("loadedShards") == 2
            and older_state.get("titles") == ["Surviving headline", "Older headline"]
            and older_read.get("resultCount") == "2 shown of 2 total"
            and older_read.get("hasLoadOlder") is False and older_read.get("cards") == 2
            and "Older headline" in older_read.get("feed", "")
            and cache_probe.get("olderFetchedOnLoad") is True,
            str(older_state) + str(older_read),
        )
        check(
            "failed older shard keeps the loaded stories and shows a clear retry message",
            older_fail_state.get("loadedShards") == 1
            and older_fail_state.get("titles") == ["Surviving headline"]
            and "The older stories could not load. Try again later." in older_fail.get("feed", "")
            and "Surviving headline" in older_fail.get("feed", "")
            and older_fail.get("hasLoadOlder") is True,
            str(older_fail) + str(older_fail_state),
        )
        check(
            "a reader with a cached old index gets the fresh shard list with cache-busting and no-store",
            cached_old.get("total") == 1 and cached_old.get("loadedShards") == 1
            and cached_old.get("shardCount") == 1 and cached_old.get("hasLoadOlder") is False
            and cached_old.get("unique") is True and cached_old.get("allNoStore") is True
            and all("2026-11" not in url for url in cached_old.get("secondUrls", [])),
            str(cached_old),
        )
        main_source_case = probe.get("mainFeedSourceNote", {}) if probe is not None and "_error" not in probe else {}
        check(
            "site shows overall WARN for a failed main feed while the outlet note stays visible",
            main_source_case.get("cls") == "status-note warn"
            and "Feed status: WARN" in main_source_case.get("text", "")
            and "Source note: Alpha: Main feed returned 0 items; merged total 20 items (15 or more)" in main_source_case.get("text", ""),
            str(main_source_case),
        )

    check(
        "About page shows recent collector runs from runs.json with a clear fallback",
        'id="recentRuns"' in about and 'src="runs.js' in about
        and "Recent collector runs" in about and "docs/data/runs.json" in about
        and 'data/runs.json' in runs_js and "cache: \"no-store\"" in runs_js
        and "Recent run history could not load" in runs_js
        and "New stories" in runs_js and "Broken links removed" in runs_js
        and "Run time (Melbourne)" in runs_js and "Status" in runs_js,
    )
    check(
        "Runs history on disk stays within the entry and byte caps and has the six fields",
        r8_runs_path.exists()
        and r8_runs_path.stat().st_size <= c.RUNS_MAX_BYTES
        and len(json.loads(r8_runs_path.read_text(encoding="utf-8")).get("runs", [])) <= c.RUNS_MAX_ENTRIES,
        str(r8_runs_path),
    )

    # ------------------------------------------------------------------
    # Round 9: search and filters across shards, honest counts, memory,
    # data quality panel, duplicate audit rule, run history and stage1_check.
    # ------------------------------------------------------------------
    r9_no_evidence_url = "https://www.adelaidenow.com.au/messenger/mount-gambier/riverland-hospital-worker-paul-francis-rushes-to-emergency-ward-after-daughter-jessica-critically-injured-in-monash-crash/news-story/9669beb8b4fff5da04c40504ad66e6d7"
    r9_news_url = "https://www.heraldsun.com.au/news/breaking-news/worker-rushes-to-help/news-story/abc123"
    r9_opinion_url = "https://www.heraldsun.com.au/news/opinion/foo/news-story/abc"
    check(
        "default section URL evidence checks News paths, AFR paths, opinion paths and no-evidence URLs",
        not c.url_has_section_evidence(r9_no_evidence_url)
        and c.url_has_section_evidence(r9_news_url)
        and c.url_has_section_evidence("https://www.afr.com/politics/federal/foo-p123")
        and c.url_has_section_evidence(r9_opinion_url)
        and not c.url_has_section_evidence("https://example.com/story/abc"),
    )
    r9_default_valid = copy.deepcopy(r8_story(9201, "2026-12-25T01:00:00Z"))
    r9_default_valid.update({
        "outlet": "advertiser", "outletName": "The Advertiser", "link": r9_no_evidence_url,
        "section": "News", "sectionRaw": "", "sectionSource": "default", "source": "direct",
    })
    r9_default_bad_url = copy.deepcopy(r9_default_valid)
    r9_default_bad_url["link"] = r9_news_url
    r9_default_bad_section = copy.deepcopy(r9_default_valid)
    r9_default_bad_section["section"] = "Sport"
    r9_default_bad_raw = copy.deepcopy(r9_default_valid)
    r9_default_bad_raw["sectionRaw"] = "news"
    def r9_default_issues(article):
        return [
            issue
            for failure in c.validate_articles([article], feeds)
            for issue in failure.get("issues", [])
            if "default section" in issue
        ]
    r9_valid_issues = r9_default_issues(r9_default_valid)
    r9_bad_url_issues = r9_default_issues(r9_default_bad_url)
    r9_bad_sec_issues = r9_default_issues(r9_default_bad_section)
    r9_bad_raw_issues = r9_default_issues(r9_default_bad_raw)
    check(
        "default section validation accepts News only with empty sectionRaw and no URL section evidence",
        r9_valid_issues == [] and len(r9_bad_url_issues) == 1 and len(r9_bad_sec_issues) == 1 and len(r9_bad_raw_issues) == 1,
        str([r9_valid_issues, r9_bad_url_issues, r9_bad_sec_issues, r9_bad_raw_issues]),
    )
    r9_repair_keep = copy.deepcopy(r9_default_valid)
    r9_repair_keep["summarySource"] = "feed"
    r9_keep_result = c.repair_article(r9_repair_keep)
    r9_repair_url = copy.deepcopy(r9_default_valid)
    r9_repair_url.update({"outlet": "herald-sun", "outletName": "Herald Sun", "link": r9_news_url, "summarySource": "feed"})
    r9_url_result = c.repair_article(r9_repair_url)
    check(
        "repair keeps default News when the URL has no section evidence and converts to url when it does",
        r9_keep_result[0] is False
        and r9_repair_keep["section"] == "News" and r9_repair_keep["sectionRaw"] == ""
        and r9_repair_keep["sectionSource"] == "default"
        and r9_url_result[0] is True
        and r9_repair_url["section"] == "News" and r9_repair_url["sectionRaw"] == "news"
        and r9_repair_url["sectionSource"] == "url",
        str([r9_keep_result, r9_repair_keep, r9_url_result, r9_repair_url]),
    )
    r9_q_articles = [
        dict(r8_story(9301, "2026-12-25T01:00:00Z"), outlet="advertiser", outletName="The Advertiser", link=r9_no_evidence_url, section="News", sectionRaw="", sectionSource="default", source="direct", summary="Latest default story.", summarySource="feed"),
        dict(r8_story(9302, "2026-12-22T01:00:00Z"), title="Follow-up headline", link="https://www.heraldsun.com.au/news/follow-a/news-story/a", summary="Day one summary.", summarySource="feed"),
        dict(r8_story(9303, "2026-12-25T01:00:00Z"), title="Follow-up headline", link="https://www.heraldsun.com.au/news/follow-b/news-story/b", summary="Day two summary.", summarySource="feed"),
        dict(r8_story(9304, "2026-12-25T02:00:00Z"), title="Same day headline", link="https://www.heraldsun.com.au/news/same-c/news-story/c", summary="Morning summary.", summarySource="feed"),
        dict(r8_story(9305, "2026-12-25T03:00:00Z"), title="Same day headline", link="https://www.heraldsun.com.au/news/same-d/news-story/d", summary="Evening summary.", summarySource="feed"),
        dict(r8_story(9306, "2026-12-25T04:00:00Z"), title="Duplicate link story", link="https://www.heraldsun.com.au/news/dup/news-story/dup", summary="One summary.", summarySource="feed"),
        dict(r8_story(9307, "2026-12-25T05:00:00Z"), title="Duplicate link story copy", link="https://www.heraldsun.com.au/news/dup/news-story/dup?utm_source=x", summary="Two summary.", summarySource="feed"),
    ]
    r9_quality = c.data_quality_summary(r9_q_articles)
    check(
        "data quality summary counts oldest story, default section, duplicate links, follow-ups and same-day duplicates",
        r9_quality["oldestPublished"] == "2026-12-22T01:00:00Z"
        and r9_quality["defaultSectionCount"] == 1
        and r9_quality["duplicateLinkGroups"] == 1 and r9_quality["duplicateLinks"] == 1
        and r9_quality["titleFollowUpGroups"] == 1 and r9_quality["titleFollowUpStories"] == 2
        and r9_quality["titleDuplicateGroups"] == 1 and r9_quality["titleDuplicateStories"] == 2,
        str(r9_quality),
    )
    with tempfile.TemporaryDirectory() as r9_quality_dir:
        r9_quality_index = Path(r9_quality_dir) / "data" / "index.json"
        r9_q_saved = c.write_articles_output({
            "updated": "2026-12-25T05:00:00Z", "articles": r9_q_articles,
            "outletCounts": {"advertiser": 1, "herald-sun": 6},
        }, feeds, path=r9_quality_index)
        r9_q_doc = json.loads(r9_quality_index.read_text(encoding="utf-8"))
    check(
        "index.json carries the computed quality object from the collector",
        r9_q_saved is True and r9_q_doc.get("quality") == r9_quality,
        str(r9_q_doc.get("quality")),
    )

    if init_probe is not None and "_error" not in init_probe:
        r9_chips = init_probe.get("r9Chips", {})
        r9_filter_during = init_probe.get("r9FilterDuring", {})
        r9_filter_after = init_probe.get("r9FilterAfter", {})
        r9_search_during = init_probe.get("r9SearchDuring", {})
        r9_search_after = init_probe.get("r9SearchAfter", {})
        r9_label_during = init_probe.get("r9LabelDuring", {})
        r9_label_after = init_probe.get("r9LabelAfter", {})
        r9_all_fail = init_probe.get("r9AllFail", {})
        r9_all_retry = init_probe.get("r9AllRetry", {})
        r9_search_empty = init_probe.get("r9SearchEmpty", {})
        r9_chip_html = r9_chips.get("html", "")
        r9_label_html = r9_chips.get("labels", "")
        r9_filter_urls = [call.get("url", "") for call in r9_filter_after.get("calls", [])]
        r9_search_urls = [call.get("url", "") for call in r9_search_after.get("calls", [])]
        check(
            "outlet and label chip counts come from whole-dataset index counts while older shards are unloaded",
            'data-outlet="all"' in r9_chip_html and 'All outlets <span class="count" aria-hidden="true">2</span>' in r9_chip_html
            and 'data-outlet="herald-sun"' in r9_chip_html and 'Herald Sun <span class="count" aria-hidden="true">1</span>' in r9_chip_html
            and 'data-outlet="the-age"' in r9_chip_html and 'The Age <span class="count" aria-hidden="true">1</span>' in r9_chip_html
            and 'data-label="Leans right"' in r9_label_html and 'Leans right <span class="count" aria-hidden="true">1</span>' in r9_label_html
            and 'data-label="Leans left"' in r9_label_html and 'Leans left <span class="count" aria-hidden="true">1</span>' in r9_label_html
            and r9_chips.get("resultCount") == "1 shown in loaded stories of 2 total",
            str(r9_chips),
        )
        check(
            "outlet filter with zero results in the newest shard shows a loading note and loads older shards",
            r9_filter_during.get("loading") is True
            and "Loading older stories" in r9_filter_during.get("feed", "")
            and r9_filter_during.get("resultCount") == "0 shown in loaded stories of 2 total"
            and r9_filter_during.get("loadedShards") == 1
            and r9_filter_after.get("loading") is False
            and r9_filter_after.get("loadedShards") == 2 and r9_filter_after.get("loaded") == 2
            and r9_filter_after.get("resultCount") == "1 shown of 2 total"
            and "Older Age headline" in r9_filter_after.get("feed", "")
            and "Loading older stories" not in r9_filter_after.get("feed", "")
            and any("stories/2026-11.json" in url for url in r9_filter_urls),
            str(r9_filter_during) + str(r9_filter_after),
        )
        check(
            "search shows a loading note, loads unloaded shards and finds older-shard stories",
            r9_search_during.get("loading") is True
            and "Loading older stories" in r9_search_during.get("feed", "")
            and r9_search_after.get("loading") is False
            and r9_search_after.get("loadedShards") == 2 and r9_search_after.get("shardCount") == 2
            and r9_search_after.get("resultCount") == "1 shown of 2 total"
            and "Older Age headline" in r9_search_after.get("feed", "")
            and "Loading older stories" not in r9_search_after.get("feed", "")
            and r9_search_after.get("titles") == ["Surviving headline", "Older Age headline"]
            and any("stories/2026-11.json" in url for url in r9_search_urls),
            str(r9_search_during) + str(r9_search_after),
        )
        check(
            "label filter triggers loading older shards and finds the older-shard outlet",
            r9_label_during.get("loading") is True
            and "Loading older stories" in r9_label_during.get("feed", "")
            and r9_label_after.get("loading") is False and r9_label_after.get("loadedShards") == 2
            and r9_label_after.get("resultCount") == "1 shown of 2 total"
            and "Older Age headline" in r9_label_after.get("feed", ""),
            str(r9_label_during) + str(r9_label_after),
        )
        check(
            "failed older-shard load during search keeps loaded stories and shows an error with retry",
            r9_all_fail.get("loading") is False
            and r9_all_fail.get("loadedShards") == 1
            and bool(r9_all_fail.get("error"))
            and "Older stories could not load. Try again." in r9_all_fail.get("feed", "")
            and 'id="loadAllRetry"' in r9_all_fail.get("feed", "")
            and "No articles match these filters." not in r9_all_fail.get("feed", "")
            and r9_all_fail.get("titles") == ["Surviving headline"]
            and "Older Age headline" not in r9_all_fail.get("feed", ""),
            str(r9_all_fail),
        )
        check(
            "retry after a failed older-shard load fetches all remaining shards and shows the match",
            r9_all_retry.get("loading") is False and r9_all_retry.get("error") == ""
            and r9_all_retry.get("loadedShards") == 2
            and r9_all_retry.get("resultCount") == "1 shown of 2 total"
            and "Older Age headline" in r9_all_retry.get("feed", "")
            and "Loading older stories" not in r9_all_retry.get("feed", ""),
            str(r9_all_retry),
        )
        check(
            "search with no matches after all shards load shows zero of total and the empty note",
            r9_search_empty.get("loadedShards") == 2 and r9_search_empty.get("loading") is False
            and r9_search_empty.get("resultCount") == "0 shown of 2 total"
            and "No articles match these filters." in r9_search_empty.get("feed", "")
            and "Loading older stories" not in r9_search_empty.get("feed", ""),
            str(r9_search_empty),
        )
        r11_two_first = init_probe.get("r11TwoFirst", {})
        r11_two_show = init_probe.get("r11TwoAfterShowMore", {})
        r11_two_older = init_probe.get("r11TwoAfterOlder", {})
        check(
            "two shards: Show more and Load older keep shown count equal to rendered cards",
            r11_two_first.get("cards") == 60
            and r11_two_first.get("resultCount") == "60 shown in loaded stories of 110 total"
            and r11_two_first.get("showMoreLeft") == "10"
            and r11_two_first.get("hasLoadMore") is True and r11_two_first.get("hasLoadOlder") is False
            and r11_two_show.get("cards") == 70
            and r11_two_show.get("resultCount") == "70 shown in loaded stories of 110 total"
            and r11_two_show.get("showMoreLeft") == ""
            and r11_two_show.get("hasLoadMore") is False and r11_two_show.get("hasLoadOlder") is True
            and r11_two_older.get("cards") == 110
            and r11_two_older.get("resultCount") == "110 shown of 110 total"
            and r11_two_older.get("hasLoadMore") is False and r11_two_older.get("hasLoadOlder") is False
            and "Shared Age older 39" in r11_two_older.get("feed", ""),
            str([r11_two_first, r11_two_show, r11_two_older]),
        )
        r11_three_first = init_probe.get("r11ThreeFirst", {})
        r11_three_show = init_probe.get("r11ThreeAfterShowMore", {})
        r11_three_one = init_probe.get("r11ThreeAfterOlderOne", {})
        r11_three_two = init_probe.get("r11ThreeAfterOlderTwo", {})
        check(
            "three shards: Show more and each Load older show every loaded card with a matching count",
            r11_three_first.get("cards") == 60
            and r11_three_first.get("resultCount") == "60 shown in loaded stories of 160 total"
            and r11_three_show.get("cards") == 70
            and r11_three_show.get("resultCount") == "70 shown in loaded stories of 160 total"
            and r11_three_show.get("hasLoadOlder") is True
            and r11_three_one.get("cards") == 120
            and r11_three_one.get("resultCount") == "120 shown in loaded stories of 160 total"
            and r11_three_one.get("hasLoadMore") is False and r11_three_one.get("hasLoadOlder") is True
            and r11_three_two.get("cards") == 160
            and r11_three_two.get("resultCount") == "160 shown of 160 total"
            and r11_three_two.get("hasLoadMore") is False and r11_three_two.get("hasLoadOlder") is False
            and "Herald old 39" in r11_three_two.get("feed", ""),
            str([r11_three_first, r11_three_show, r11_three_one, r11_three_two]),
        )
        r11_filter_during = init_probe.get("r11FilterDuring", {})
        r11_filter_after = init_probe.get("r11FilterAfter", {})
        check(
            "filter that loads older shards shows every match and the count matches the cards",
            r11_filter_during.get("loading") is True
            and "Loading older stories" in r11_filter_during.get("feed", "")
            and r11_filter_during.get("cards") == 0
            and r11_filter_during.get("resultCount") == "0 shown in loaded stories of 160 total"
            and r11_filter_after.get("loading") is False and r11_filter_after.get("loadedShards") == 3
            and r11_filter_after.get("cards") == 80
            and r11_filter_after.get("resultCount") == "80 shown of 160 total"
            and r11_filter_after.get("hasLoadMore") is False and r11_filter_after.get("hasLoadOlder") is False
            and "Shared Age old 34" in r11_filter_after.get("feed", ""),
            str([r11_filter_during, r11_filter_after]),
        )
        r11_search_during = init_probe.get("r11SearchDuring", {})
        r11_search_after = init_probe.get("r11SearchAfter", {})
        check(
            "search that loads older shards shows every match and the count matches the cards",
            r11_search_during.get("loading") is True
            and "Loading older stories" in r11_search_during.get("feed", "")
            and r11_search_during.get("cards") == 0
            and r11_search_during.get("resultCount") == "0 shown in loaded stories of 160 total"
            and r11_search_after.get("loading") is False and r11_search_after.get("loadedShards") == 3
            and r11_search_after.get("cards") == 80
            and r11_search_after.get("resultCount") == "80 shown of 160 total"
            and r11_search_after.get("hasLoadMore") is False,
            str([r11_search_during, r11_search_after]),
        )
        r11_partial_fail = init_probe.get("r11PartialFail", {})
        r11_partial_show = init_probe.get("r11PartialAfterShowMore", {})
        r11_partial_retry = init_probe.get("r11PartialRetry", {})
        check(
            "partly failed older-shard load keeps shown count, cards and retry labels in agreement",
            r11_partial_fail.get("loading") is False and bool(r11_partial_fail.get("error"))
            and r11_partial_fail.get("loadedShards") == 1
            and r11_partial_fail.get("cards") == 60
            and r11_partial_fail.get("resultCount") == "60 shown in loaded stories of 160 total"
            and r11_partial_fail.get("showMoreLeft") == "10"
            and "Older stories could not load. Try again." in r11_partial_fail.get("feed", "")
            and 'id="loadAllRetry"' in r11_partial_fail.get("feed", "")
            and r11_partial_show.get("cards") == 70
            and r11_partial_show.get("resultCount") == "70 shown in loaded stories of 160 total"
            and r11_partial_show.get("showMoreLeft") == "" and r11_partial_show.get("hasLoadMore") is False
            and r11_partial_retry.get("loading") is False and r11_partial_retry.get("error") == ""
            and r11_partial_retry.get("loadedShards") == 3
            and r11_partial_retry.get("cards") == 80
            and r11_partial_retry.get("resultCount") == "80 shown of 160 total"
            and r11_partial_retry.get("hasLoadMore") is False,
            str([r11_partial_fail, r11_partial_show, r11_partial_retry]),
        )
        r11_older_loaded = init_probe.get("r11OlderLoaded", {})
        r11_older_fail = init_probe.get("r11OlderFail", {})
        r11_older_retry = init_probe.get("r11OlderRetry", {})
        check(
            "Load older failure keeps all loaded cards and count, then retry shows the last shard",
            r11_older_loaded.get("cards") == 120
            and r11_older_loaded.get("resultCount") == "120 shown in loaded stories of 160 total"
            and r11_older_fail.get("loadedShards") == 2 and bool(r11_older_fail.get("error"))
            and r11_older_fail.get("cards") == 120
            and r11_older_fail.get("resultCount") == "120 shown in loaded stories of 160 total"
            and "The older stories could not load. Try again later." in r11_older_fail.get("feed", "")
            and r11_older_fail.get("hasLoadOlder") is True
            and r11_older_retry.get("loadedShards") == 3 and r11_older_retry.get("error") == ""
            and r11_older_retry.get("cards") == 160
            and r11_older_retry.get("resultCount") == "160 shown of 160 total"
            and "Herald old 39" in r11_older_retry.get("feed", ""),
            str([r11_older_loaded, r11_older_fail, r11_older_retry]),
        )

    check(
        "About page has a plain data quality panel with stories per outlet, oldest story, last update, default count and duplicates",
        'id="quality"' in about and 'id="dataQuality"' in about
        and "Data quality" in about and "stories per outlet" in about
        and 'src="runs.js' in about and 'data/runs.json' in about
        and 'fetchAboutData("index.json")' in runs_js and 'fetchAboutData("outlets.json")' in runs_js
        and 'fetchAboutData("health.json")' in runs_js
        and "renderDataQuality" in runs_js and "oldestPublished" in runs_js
        and "defaultSectionCount" in runs_js and "duplicateLinks" in runs_js
        and "titleFollowUpGroups" in runs_js and "titleDuplicateGroups" in runs_js
        and "backup429" in runs_js and "The Google backup for this outlet was busy on" in runs_js
        and "still had" in runs_js and "Outlet notes" in runs_js
        and "Stories per outlet" in runs_js and "Data quality could not load" in runs_js
        and ".quality-wrap" in styles and ".quality-outlets" in styles and ".quality-notes" in styles and ".loading-older" in styles,
    )
    check(
        "app search and filter source uses loading note, retry and loaded-count wording",
        "Loading older stories" in app_js
        and "Older stories could not load. Try again." in app_js
        and "shown in loaded stories of" in app_js
        and "loadAllRemainingShards" in app_js
        and "setSearchQuery" in app_js and "setOutletFilter" in app_js and "setLabelFilter" in app_js
        and "whole-dataset counts" in app_js and "index.json" in app_js,
    )

    stage1_tool = load_module("stage1_check_tool", ROOT / "tools" / "stage1_check.py")
    stage1_labels = [label for label, _ in stage1_tool.GATES]
    stage1_commands = " ".join(" ".join(command or []) for _, command in stage1_tool.GATES)
    stage1_source = (ROOT / "tools" / "stage1_check.py").read_text(encoding="utf-8")
    check(
        "stage1_check.py has all nine gates, prints PASS or FAIL per gate and ends with one final line",
        stage1_labels == [
            "Offline suite", "Data validation", "Health", "Section audit",
            "Link checks", "Duplicate audit", "Internal links", "README checks",
            "Stage 2 grouping",
        ]
        and "tests/adversarial_check.py" in stage1_commands
        and "collector/collect.py --validate-data" in stage1_commands
        and "collector/collect.py --check-health" in stage1_commands
        and "tests/section_audit.py --sample 20" in stage1_commands
        and "tests/link_check.py --sample 60" in stage1_commands
        and "tests/duplicate_audit.py" in stage1_commands
        and "tests/internal_link_check.py" in stage1_commands
        and "tests/stage2_check.py" in stage1_commands
        and "STAGE 1 CHECK: PASS" in stage1_source and "STAGE 1 CHECK: FAIL" in stage1_source
        and "PASS  {label}" in stage1_source and "FAIL  {label}" in stage1_source
        and "Duplicate audit" in stage1_source and "INFO:" in stage1_source
        and stage1_tool.check_readme()[0] is True,
        stage1_tool.check_readme()[1],
    )
    link_workflow_text = (ROOT / ".github" / "workflows" / "link-check.yml").read_text(encoding="utf-8")
    check(
        "CI live check workflow calls tools/stage1_check.py and tests workflow watches tools",
        "python tools/stage1_check.py" in link_workflow_text
        and "python tests/link_check.py" not in link_workflow_text
        and "python tests/section_audit.py" not in link_workflow_text
        and "python tests/internal_link_check.py" not in link_workflow_text
        and '"tools/**"' in tests_workflow,
    )

    r9_runs_script = r'''
import importlib.util, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import email.utils

root = Path(sys.argv[1]); work = Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("collector_r9runs", root / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
data_dir = work / "docs" / "data"; data_dir.mkdir(parents=True)
c.DATA_PATH = data_dir / "index.json"
c.HEALTH_PATH = data_dir / "health.json"
c.RUNS_PATH = data_dir / "runs.json"
c.FEEDS_PATH = work / "feeds.json"
feeds = [{"outlet": "herald-sun", "name": "Herald Sun", "type": "direct", "url": "https://example.com/feed.xml", "domain": "heraldsun.com.au"}]
(work / "feeds.json").write_text(json.dumps({"feeds": feeds}), encoding="utf-8")
now = datetime.now(timezone.utc)
state = {"mode": "ok"}
def fake_fetch(url):
    if state["mode"] == "fail":
        raise RuntimeError("feed down")
    pub = email.utils.format_datetime(now - timedelta(hours=1), usegmt=True)
    items = "".join(
        f"<item><title>Fresh story {i}</title><link>https://www.heraldsun.com.au/news/fresh-{i}/news-story/fresh-{i}</link><pubDate>{pub}</pubDate><description>Fresh summary sentence {i}.</description></item>"
        for i in range(15)
    )
    return f'<rss version="2.0"><channel>{items}</channel></rss>'.encode("utf-8")
c.fetch = fake_fetch
c.fetch_page_section = lambda url: ""
c.time.sleep = lambda seconds: None
c.remove_broken_links = lambda articles, run_dt: (articles, [])

def run_once(mode):
    state["mode"] = mode
    rc = getattr(c, "main")([])
    runs_path = c.RUNS_PATH
    raw = runs_path.read_bytes() if runs_path.exists() else b""
    runs = json.loads(raw.decode("utf-8")).get("runs", []) if raw else []
    health = json.loads(c.HEALTH_PATH.read_text(encoding="utf-8")) if c.HEALTH_PATH.exists() else {}
    return {"rc": rc, "runs": len(runs), "lastStatus": runs[-1]["status"] if runs else None, "bytes": raw, "healthStatus": health.get("status")}

r1 = run_once("ok"); r2 = run_once("ok"); r3 = run_once("fail"); r4 = run_once("fail")
print(json.dumps({
    "r1": {k: v for k, v in r1.items() if k != "bytes"},
    "r2": {k: v for k, v in r2.items() if k != "bytes"},
    "r3": {k: v for k, v in r3.items() if k != "bytes"},
    "r4": {k: v for k, v in r4.items() if k != "bytes"},
    "quietUnchanged": r1["bytes"] == r2["bytes"] and r3["bytes"] == r4["bytes"],
    "warnChanged": r2["bytes"] != r3["bytes"],
}))
'''
    with tempfile.TemporaryDirectory() as r9_runs_dir:
        r9_runs_proc = subprocess.run(
            [sys.executable, "-c", r9_runs_script, str(ROOT), r9_runs_dir],
            cwd=str(ROOT), capture_output=True, text=True, timeout=40,
        )
        try:
            r9_runs_out = json.loads(r9_runs_proc.stdout.strip().splitlines()[-1])
        except Exception:
            r9_runs_out = None
        r9_quiet_lines = r9_runs_proc.stdout.count("Run history unchanged: stories, health and status did not change.")
    check(
        "run history records first run, skips quiet runs, and records a run when the status differs",
        r9_runs_proc.returncode == 0 and r9_runs_out is not None
        and r9_runs_out["r1"]["runs"] == 1 and r9_runs_out["r1"]["lastStatus"] == "ok"
        and r9_runs_out["r2"]["runs"] == 1 and r9_runs_out["r2"]["lastStatus"] == "ok"
        and r9_runs_out["quietUnchanged"] is True and r9_quiet_lines == 2
        and r9_runs_out["r3"]["runs"] == 2 and r9_runs_out["r3"]["lastStatus"] == "fail"
        and r9_runs_out["r3"]["healthStatus"] == "fail"
        and r9_runs_out["r4"]["runs"] == 2 and r9_runs_out["r4"]["lastStatus"] == "fail"
        and r9_runs_out["warnChanged"] is True,
        (r9_runs_proc.stderr or r9_runs_proc.stdout)[-800:] + str(r9_runs_out),
    )
    check(
        "collector main limits run-history writes to story, health or overall status changes",
        'previous_status = previous_runs[-1].get("status") if previous_runs else None' in collector_src
        and 'status_changed = previous_status != health["status"]' in collector_src
        and "should_record = bool(data_changed or health_changed or status_changed)" in collector_src
        and "Run history unchanged: stories, health and status did not change." in collector_src,
    )

    # Round 10: same-day same-title keep rule and repair.
    def r10_dedupe_article(outlet, title, published, summary, link):
        return {
            "outlet": outlet, "title": title, "published": published,
            "summary": summary, "link": link,
        }

    r10_logs: list[str] = []
    r10_same_day_same_summary = [
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T01:00:00Z", "Same summary text.", "https://example.com/old"),
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T03:00:00Z", "Same summary text.", "https://example.com/new"),
    ]
    r10_kept, r10_dropped = c.drop_same_day_same_title(r10_same_day_same_summary, log_fn=r10_logs.append)
    check(
        "same day same title same summary drops the older story and logs kept and dropped URLs",
        len(r10_kept) == 1 and r10_kept[0]["link"] == "https://example.com/new"
        and len(r10_dropped) == 1 and r10_dropped[0]["outlet"] == "o1"
        and r10_dropped[0]["kept"] == "https://example.com/new"
        and r10_dropped[0]["dropped"] == "https://example.com/old"
        and len(r10_logs) == 1
        and r10_logs[0].startswith("duplicate-same-day-same-title: outlet=o1 title=Storm hits coast")
        and "kept=https://example.com/new" in r10_logs[0]
        and "dropped=https://example.com/old" in r10_logs[0],
        str(r10_logs) + str(r10_kept),
    )
    r10_logs.clear()
    r10_same_day_diff_summary = [
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T01:00:00Z", "A much longer older summary that must not win over the later published time.", "https://example.com/old-long"),
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T03:00:00Z", "Short new summary.", "https://example.com/new-short"),
    ]
    r10_kept, r10_dropped = c.drop_same_day_same_title(r10_same_day_diff_summary, log_fn=r10_logs.append)
    check(
        "same day same title different summaries drops the older story even when its summary is longer",
        len(r10_kept) == 1 and r10_kept[0]["link"] == "https://example.com/new-short"
        and len(r10_dropped) == 1 and "dropped=https://example.com/old-long" in r10_logs[0],
        str(r10_logs),
    )
    r10_logs.clear()
    r10_different_days = [
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-24T01:00:00Z", "Old day summary.", "https://example.com/day1"),
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T01:00:00Z", "New day summary.", "https://example.com/day2"),
    ]
    r10_kept, r10_dropped = c.drop_same_day_same_title(r10_different_days, log_fn=r10_logs.append)
    check(
        "different days with the same title keep both stories",
        len(r10_kept) == 2 and r10_dropped == [] and r10_logs == [],
        str(r10_kept),
    )
    r10_cross_outlet = [
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T01:00:00Z", "Same summary.", "https://example.com/a"),
        r10_dedupe_article("o2", "Storm hits coast", "2026-12-25T01:00:00Z", "Same summary.", "https://example.com/b"),
    ]
    r10_kept, r10_dropped = c.drop_same_day_same_title(r10_cross_outlet, log_fn=r10_logs.append)
    check(
        "cross-outlet same title on the same day keeps both stories",
        len(r10_kept) == 2 and r10_dropped == [] and r10_logs == [],
    )
    r10_equal_time = [
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T03:00:00Z", "Short summary.", "https://example.com/short"),
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T03:00:00Z", "A definitely longer summary for the same timestamp.", "https://example.com/long"),
    ]
    r10_kept, _ = c.drop_same_day_same_title(r10_equal_time, log_fn=r10_logs.append)
    r10_feed_order = [
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T03:00:00Z", "Same length summary.", "https://example.com/first"),
        r10_dedupe_article("o1", "Storm hits coast", "2026-12-25T03:00:00Z", "Same length summary.", "https://example.com/second"),
    ]
    r10_kept_tie, _ = c.drop_same_day_same_title(r10_feed_order, log_fn=r10_logs.append)
    check(
        "equal timestamps keep the longer summary, then the first in feed order",
        len(r10_kept) == 1 and r10_kept[0]["link"] == "https://example.com/long"
        and len(r10_kept_tie) == 1 and r10_kept_tie[0]["link"] == "https://example.com/first",
        str(r10_kept) + str(r10_kept_tie),
    )

    # Round 10: repair saved shards and check idempotence.
    r10_old_data_path, r10_old_feeds_path = c.DATA_PATH, c.FEEDS_PATH
    try:
        with tempfile.TemporaryDirectory() as r10_repair_tmp:
            r10_tmp = Path(r10_repair_tmp)
            r10_data_dir = r10_tmp / "docs" / "data"
            r10_data_dir.mkdir(parents=True)
            c.DATA_PATH = r10_data_dir / "index.json"
            c.FEEDS_PATH = r10_tmp / "feeds.json"
            r10_repair_feeds = [{
                "outlet": "herald-sun", "name": "Herald Sun", "type": "direct",
                "url": "https://example.com/feed.xml", "domain": "heraldsun.com.au",
            }]
            c.FEEDS_PATH.write_text(json.dumps({"feeds": r10_repair_feeds}), encoding="utf-8")
            def r10_saved_article(title, published, summary, slug):
                return {
                    "outlet": "herald-sun", "outletName": "Herald Sun", "title": title,
                    "link": f"https://www.heraldsun.com.au/news/{slug}/news-story/{slug}",
                    "published": published, "section": "News", "sectionRaw": "News",
                    "sectionSource": "category", "summary": summary, "summarySource": "feed",
                    "source": "feed", "firstSeen": published,
                }
            r10_repair_articles = [
                r10_saved_article("Saved duplicate title", "2026-12-25T01:00:00Z", "Older summary sentence.", "saved-old"),
                r10_saved_article("Saved duplicate title", "2026-12-25T04:00:00Z", "Newer summary sentence.", "saved-new"),
            ]
            check(
                "repair fixture writes valid shards before repair",
                c.write_articles_output({
                    "updated": "2026-12-25T00:00:00Z", "articles": r10_repair_articles,
                    "lastRun": {"at": "2026-12-25T00:00:00Z"}, "outletCounts": {"herald-sun": 2},
                }, r10_repair_feeds),
            )
            r10_repair_out1 = io.StringIO()
            with contextlib.redirect_stdout(r10_repair_out1):
                r10_repair_rc1 = c.repair_same_day_duplicates()
            r10_index1 = json.loads(c.DATA_PATH.read_text(encoding="utf-8"))
            r10_repaired = c.load_existing(strict=True)
            r10_repair_snapshot1 = {
                str(path.relative_to(r10_data_dir)): path.read_bytes()
                for path in sorted(r10_data_dir.rglob("*.json"))
            }
            r10_repair_out2 = io.StringIO()
            with contextlib.redirect_stdout(r10_repair_out2):
                r10_repair_rc2 = c.repair_same_day_duplicates()
            r10_repair_snapshot2 = {
                str(path.relative_to(r10_data_dir)): path.read_bytes()
                for path in sorted(r10_data_dir.rglob("*.json"))
            }
            check(
                "--repair-same-day drops same-day duplicates, keeps the newest, updates index and quality, and is idempotent",
                r10_repair_rc1 == 0 and r10_repair_rc2 == 0
                and "duplicate-same-day-same-title: outlet=herald-sun title=Saved duplicate title" in r10_repair_out1.getvalue()
                and r10_index1.get("total") == 1
                and r10_index1.get("outletCounts") == {"herald-sun": 1}
                and r10_index1.get("quality", {}).get("titleDuplicateGroups") == 0
                and len(r10_repaired.get("articles", [])) == 1
                and r10_repaired["articles"][0]["link"].endswith("/saved-new")
                and "No same-day same-title duplicates found." in r10_repair_out2.getvalue()
                and r10_repair_snapshot1 == r10_repair_snapshot2,
                r10_repair_out1.getvalue() + r10_repair_out2.getvalue() + str(r10_index1),
            )
    finally:
        c.DATA_PATH, c.FEEDS_PATH = r10_old_data_path, r10_old_feeds_path

    # Round 10: collect time applies the same-day rule before data checks.
    r10_collect_script = r'''
import importlib.util, json, sys, email.utils
from datetime import datetime, timedelta, timezone
from pathlib import Path
root = Path(sys.argv[1]); work = Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("collector_r10", root / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
data_dir = work / "docs" / "data"; data_dir.mkdir(parents=True)
c.DATA_PATH = data_dir / "index.json"
c.HEALTH_PATH = data_dir / "health.json"
c.RUNS_PATH = data_dir / "runs.json"
c.FEEDS_PATH = work / "feeds.json"
feeds = [{"outlet": "herald-sun", "name": "Herald Sun", "type": "direct", "url": "https://example.com/feed.xml", "domain": "heraldsun.com.au"}]
(work / "feeds.json").write_text(json.dumps({"feeds": feeds}), encoding="utf-8")
now = datetime.now(timezone.utc)
day_anchor = (datetime.now(timezone.utc) - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)
older = day_anchor; newer = day_anchor + timedelta(hours=1)
def rfc(dt): return email.utils.format_datetime(dt, usegmt=True)
def fake_fetch(url):
    items = (
        f"<item><title>Same day storm headline</title><link>https://www.heraldsun.com.au/news/same-story-old/news-story/old</link><pubDate>{rfc(older)}</pubDate><description>Old summary sentence here.</description></item>"
        f"<item><title>Same day storm headline</title><link>https://www.heraldsun.com.au/news/same-story-new/news-story/new</link><pubDate>{rfc(newer)}</pubDate><description>New summary sentence here.</description></item>"
    )
    return f'<rss version="2.0"><channel>{items}</channel></rss>'.encode("utf-8")
c.fetch = fake_fetch
c.fetch_page_section = lambda url: ""
c.time.sleep = lambda seconds: None
c.remove_broken_links = lambda articles, run_dt: (articles, [])
rc = getattr(c, "main")([])
data = c.load_existing(strict=True)
idx = json.loads(c.DATA_PATH.read_text(encoding="utf-8"))
print(json.dumps({"rc": rc, "total": idx.get("total"), "links": [a.get("link") for a in data.get("articles", [])], "quality": idx.get("quality", {}), "shards": idx.get("shards")}))
'''
    with tempfile.TemporaryDirectory() as r10_collect_dir:
        r10_collect_proc = subprocess.run(
            [sys.executable, "-c", r10_collect_script, str(ROOT), r10_collect_dir],
            cwd=str(ROOT), capture_output=True, text=True, timeout=40,
        )
        try:
            r10_collect_out = json.loads(r10_collect_proc.stdout.strip().splitlines()[-1])
        except Exception:
            r10_collect_out = None
    check(
        "collect time drops same-day same-title duplicates, logs the dropped URL and keeps the newest story",
        r10_collect_proc.returncode == 0 and r10_collect_out is not None
        and r10_collect_out["rc"] == 0 and r10_collect_out["total"] == 1
        and len(r10_collect_out["links"]) == 1 and r10_collect_out["links"][0].endswith("/new")
        and r10_collect_out["quality"].get("titleDuplicateGroups") == 0
        and "duplicate-same-day-same-title: outlet=herald-sun title=Same day storm headline" in r10_collect_proc.stdout
        and "kept=https://www.heraldsun.com.au/news/same-story-new/news-story/new" in r10_collect_proc.stdout
        and "dropped=https://www.heraldsun.com.au/news/same-story-old/news-story/old" in r10_collect_proc.stdout,
        (r10_collect_proc.stdout + r10_collect_proc.stderr)[-1000:] + str(r10_collect_out),
    )

    # Round 10: Google 429 policy above and below the floor, repeated runs, About and Actions notes.
    r10_health_feeds = [{"outlet": "hs", "name": "Herald Sun", "type": "bing", "fallbackUrl": "https://news.google.com/rss/search"}]
    r10_recent = [{"outlet": "hs", "firstSeen": "2026-12-25T02:30:00Z"}]
    r10_429_error = "Google refused decode requests (HTTP 429); stopped for this run"
    r10_above_result = [{
        "outlet": "hs", "name": "Herald Sun", "primaryItems": 20, "primaryError": None,
        "usableItems": 20, "fallbackUsed": True, "fallbackItems": 0,
        "fallbackError": r10_429_error, "new": 3,
    }]
    r10_above_health = c.build_health(r10_recent, r10_above_result, r10_health_feeds, boundary_now, "x")
    r10_above_entry = r10_above_health["outlets"][0]
    check(
        "429 with outlet above the floor gives overall OK plus a backup429 note, not a warning issue",
        r10_above_health["status"] == "ok" and r10_above_health["healthy"] == 1
        and r10_above_entry["status"] == "ok" and r10_above_entry["healthy"] is True
        and r10_above_entry["issues"] == [] and r10_above_entry.get("sourceNote") is None
        and r10_above_entry.get("backup429") == 1
        and r10_above_entry.get("backup429Day") == c.melbourne_day_key(boundary_now)
        and c.backup429_note(r10_above_entry, 26)
        == "The Google backup for this outlet was busy on 1 run today. The outlet still had 26 stories.",
        str(r10_above_entry),
    )
    r10_prev5 = {"outlets": [{
        "outlet": "hs", "backup429": 4, "backup429Day": c.melbourne_day_key(boundary_now),
    }]}
    r10_five_health = c.build_health(
        r10_recent, r10_above_result, r10_health_feeds, boundary_now, "x", previous_health=r10_prev5,
    )
    r10_five_note = c.backup429_note(r10_five_health["outlets"][0], 26)
    check(
        "repeated 429 runs increment backup429 once per run and keep one plain About line",
        r10_five_health["outlets"][0].get("backup429") == 5
        and r10_five_note == "The Google backup for this outlet was busy on 5 runs today. The outlet still had 26 stories."
        and r10_five_note.count("The Google backup") == 1
        and r10_five_health["outlets"][0]["issues"] == []
        and r10_five_health["status"] == "ok",
        str(r10_five_health["outlets"][0]),
    )
    r10_repeat2 = c.build_health(
        r10_recent, r10_above_result, r10_health_feeds, boundary_now, "x", previous_health=r10_above_health,
    )
    r10_repeat3 = c.build_health(
        r10_recent, r10_above_result, r10_health_feeds, boundary_now, "x", previous_health=r10_repeat2,
    )
    r10_prev_day = {"outlets": [{
        "outlet": "hs", "backup429": 7, "backup429Day": "2026-12-24",
    }]}
    r10_new_day = c.build_health(
        r10_recent, r10_above_result, r10_health_feeds, boundary_now, "x", previous_health=r10_prev_day,
    )
    check(
        "repeated 429 does not multiply the note or issues, and a new day resets the count",
        r10_repeat2["outlets"][0].get("backup429") == 2
        and r10_repeat3["outlets"][0].get("backup429") == 3
        and all(entry["issues"] == [] and entry.get("sourceNote") is None for entry in (
            r10_repeat2["outlets"][0], r10_repeat3["outlets"][0],
        ))
        and c.backup429_note(r10_repeat3["outlets"][0]).count("The Google backup") == 1
        and "3 runs today" in c.backup429_note(r10_repeat3["outlets"][0])
        and r10_new_day["outlets"][0].get("backup429") == 1,
        str(r10_repeat3["outlets"][0]) + str(r10_new_day["outlets"][0]),
    )
    r10_below_result = [{
        "outlet": "hs", "name": "Herald Sun", "primaryItems": 14, "primaryError": None,
        "usableItems": 14, "fallbackUsed": True, "fallbackItems": 0,
        "fallbackError": r10_429_error, "new": 3,
    }]
    r10_below_health = c.build_health(r10_recent, r10_below_result, r10_health_feeds, boundary_now, "x")
    r10_below_entry = r10_below_health["outlets"][0]
    check(
        "429 with outlet below the floor gives degraded and overall WARN",
        r10_below_entry["status"] == "degraded" and r10_below_entry["healthy"] is False
        and r10_below_entry.get("sourceNote") is None
        and any("Google News backup failed" in issue for issue in r10_below_entry["issues"])
        and any("Merged total 14 items is under 15" in issue for issue in r10_below_entry["issues"])
        and r10_below_health["status"] == "warn" and not c.health_should_fail(r10_below_health),
        str(r10_below_entry),
    )
    r10_all_feeds = [
        {"outlet": f"o{i}", "name": f"Outlet {i}", "type": "bing", "fallbackUrl": "https://news.google.com/rss/search"}
        for i in range(1, 13)
    ]
    r10_all_results = [
        {"outlet": f"o{i}", "name": f"Outlet {i}", "primaryItems": 20, "primaryError": None,
         "usableItems": 20, "fallbackUsed": True, "fallbackItems": 0, "fallbackError": None, "new": 2}
        for i in range(1, 13)
    ]
    r10_all_results[0]["fallbackError"] = r10_429_error
    r10_all_recent = [{"outlet": f"o{i}", "firstSeen": "2026-12-25T02:30:00Z"} for i in range(1, 13)]
    r10_all_health = c.build_health(r10_all_recent, r10_all_results, r10_all_feeds, boundary_now, "x")
    r10_print_buf = io.StringIO()
    with contextlib.redirect_stdout(r10_print_buf):
        c.print_health(r10_all_health)
    r10_print_text = r10_print_buf.getvalue()
    r10_step_lines: list[str] = []
    r10_step_old_env = os.environ.get("GITHUB_STEP_SUMMARY")
    try:
        with tempfile.TemporaryDirectory() as r10_step_tmp:
            r10_step_path = Path(r10_step_tmp) / "summary.md"
            os.environ["GITHUB_STEP_SUMMARY"] = str(r10_step_path)
            c.write_step_summary(r10_all_health)
            r10_step_text = r10_step_path.read_text(encoding="utf-8")
    finally:
        if r10_step_old_env is None:
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
        else:
            os.environ["GITHUB_STEP_SUMMARY"] = r10_step_old_env
    r10_old_health_path = c.HEALTH_PATH
    r10_cli_buf = io.StringIO()
    try:
        with tempfile.TemporaryDirectory() as r10_cli_tmp:
            c.HEALTH_PATH = Path(r10_cli_tmp) / "health.json"
            c.write_health(r10_all_health)
            with contextlib.redirect_stdout(r10_cli_buf):
                r10_cli_rc = c.check_health_cli()
    finally:
        c.HEALTH_PATH = r10_old_health_path
    r10_cli_text = r10_cli_buf.getvalue()
    check(
        "overall health is OK when every outlet reaches the floor after merge; About and Actions show 429 notes without warnings",
        r10_all_health["status"] == "ok" and r10_all_health["healthy"] == 12
        and r10_all_health["outlets"][0].get("backup429") == 1
        and all(entry["status"] == "ok" and entry["issues"] == [] for entry in r10_all_health["outlets"])
        and r10_print_text.startswith("Feed health: OK")
        and "NOTE Outlet 1: The Google backup for this outlet was busy on 1 run today." in r10_print_text
        and "DEGRADED" not in r10_print_text and "WARNING" not in r10_print_text
        and "| Backup 429 |" in r10_step_text
        and "The Google backup for this outlet was busy on 1 run today." in r10_step_text
        and "Google backup 429 notes (no warning when the outlet has 15 or more stories):" in r10_step_text
        and r10_cli_rc == 0
        and "::notice title=Feed health: Outlet 1::The Google backup for this outlet was busy on 1 run today." in r10_cli_text
        and "::warning" not in r10_cli_text
        and "backup429" in collector_src and "--repair-same-day" in collector_src
        and "duplicate-same-day-same-title" in collector_src,
        r10_print_text + r10_cli_text + r10_step_text,
    )
    r10_runs_node = r'''
const fs = require('fs'), vm = require('vm');
let src = fs.readFileSync(process.argv[1], 'utf8');
src = src.replace(/\ninitRecentRuns\(\);\ninitDataQuality\(\);\s*$/, '\n');
const els = { dataQuality: { innerHTML: '' } };
const ctx = { document: { getElementById: (id) => els[id] || null }, console };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const index = { total: 36, outletCounts: { alpha: 26, beta: 10 }, updated: '2026-12-25T06:00:00Z', quality: { oldestPublished: '2026-12-20T00:00:00Z', defaultSectionCount: 1, duplicateLinks: 0, titleFollowUpGroups: 1, titleFollowUpStories: 2, titleDuplicateGroups: 0 } };
const outlets = { outlets: [{ id: 'alpha', name: 'Alpha' }, { id: 'beta', name: 'Beta' }] };
const health = { outlets: [
  { outlet: 'alpha', name: 'Alpha', backup429: 5, healthy: true },
  { outlet: 'beta', name: 'Beta', backup429: 1, healthy: false },
  { outlet: 'alpha', name: 'Alpha', backup429: 5, healthy: true }
] };
vm.runInContext('renderDataQuality', ctx)(index, outlets, health);
const html = els.dataQuality.innerHTML;
vm.runInContext('globalThis.note5 = backup429Note({ backup429: 5 }, 26); globalThis.note1 = backup429Note({ backup429: 1 }, 10); globalThis.note0 = backup429Note({ backup429: 0 }, 26);', ctx);
console.log(JSON.stringify({
  html,
  noteLines: (html.match(/class="quality-note"/g) || []).length,
  alphaLines: (html.match(/The Google backup for this outlet was busy on 5 runs today\. The outlet still had 26 stories\./g) || []).length,
  betaLines: (html.match(/The Google backup for this outlet was busy on 1 run today\. The outlet had 10 stories\./g) || []).length,
  note5: ctx.note5, note1: ctx.note1, note0: ctx.note0,
}));
'''
    r10_node_proc = subprocess.run(
        ["node", "-e", r10_runs_node, str(ROOT / "docs" / "runs.js")],
        cwd=str(ROOT), capture_output=True, text=True, timeout=30,
    )
    try:
        r10_node_out = json.loads(r10_node_proc.stdout.strip())
    except Exception:
        r10_node_out = None
    check(
        "About notes panel renders one plain line per outlet with honest story count wording",
        r10_node_proc.returncode == 0 and r10_node_out is not None
        and r10_node_out["noteLines"] == 2
        and r10_node_out["alphaLines"] == 1 and r10_node_out["betaLines"] == 1
        and r10_node_out["note5"] == "The Google backup for this outlet was busy on 5 runs today. The outlet still had 26 stories."
        and r10_node_out["note1"] == "The Google backup for this outlet was busy on 1 run today. The outlet had 10 stories."
        and r10_node_out["note0"] == ""
        and "Outlet notes" in r10_node_out["html"],
        (r10_node_proc.stderr or r10_node_proc.stdout)[-800:] + str(r10_node_out),
    )

    # Round 10: live duplicate audit must exit 0 after repair, with allowed follow-up info only.
    r10_audit_out, r10_audit_err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(r10_audit_out), contextlib.redirect_stderr(r10_audit_err):
            r10_audit_rc = duplicate_module.main()
        r10_audit_report = json.loads(r10_audit_out.getvalue())
    except Exception as exc:  # noqa: BLE001
        r10_audit_rc = -1
        r10_audit_report = {"error": str(exc)}
    check(
        "live saved-data duplicate audit exits 0 after same-day repair and allows the daily weather pairs with reasons",
        r10_audit_rc == 0 and r10_audit_report.get("withinOutletTitleDuplicateGroups") == 0
        and r10_audit_report.get("withinOutletUrlDuplicateGroups") == 0
        and r10_audit_report.get("withinOutletNearTitlePairs") == 0
        and r10_audit_report.get("withinOutletTitleFollowUpGroups") >= 6
        and sum(
            1 for group in r10_audit_report.get("samples", {}).get("titleFollowUps", [])
            if group.get("outlet") == "herald-sun" and group.get("allowed")
        ) >= 5
        and "INFO: allowed same-title follow-up" in r10_audit_err.getvalue()
        and "reason: different links; both summaries empty; gap" in r10_audit_err.getvalue(),
        r10_audit_err.getvalue() + str(r10_audit_report)[:600],
    )

    # 47. README covers round 5 rules and commands.
    readme_text = (ROOT / "README.md").read_text(encoding="utf-8")
    check(
        "README explains the rejected-article rule, health WARN, 20% limit and all-bad rule",
        "more than 20%" in readme_text and "all bad" in readme_text.lower()
        and "every outlet" in readme_text and "rejected by data checks" in readme_text
        and "WARN" in readme_text and "--validate-data" in readme_text and "--check-health" in readme_text,
        readme_text[:300],
    )
    check(
        "README explains workflows, retries, timeouts, cap fairness, internal links and unchecked links",
        ("timeout-minutes" in readme_text or "10 minutes" in readme_text)
        and "python tests/internal_link_check.py" in readme_text
        and "480" in readme_text and "15" in readme_text
        and "retry" in readme_text.lower() and "concurrency" in readme_text.lower()
        and "unchecked" in readme_text and "step summary" in readme_text.lower(),
    )

    check(
        "README explains round 6 merged sources, force fallback, all stories, JavaScript message, hardened workflows and screenshots",
        "--force-fallback" in readme_text
        and "merge" in readme_text.lower() and "Google News" in readme_text and "Bing" in readme_text
        and "every saved story" in readme_text.lower()
        and "JavaScript" in readme_text
        and "stage1-r6" in readme_text
        and "permissions" in readme_text.lower() and "bash -n" in readme_text
        and "major version" in readme_text.lower()
        and "320" in readme_text and "844" in readme_text and "390" in readme_text,
        readme_text[-400:],
    )

    check(
        "README explains round 7 broken-link cleanup, source-note health rule, parallel cap, cold runs, scale, accessibility, security and duplicates",
        "Broken link removed:" in readme_text
        and ("404 or 410" in readme_text or "**404** or **410**" in readme_text) and "60 seconds" in readme_text and "2 hours" in readme_text
        and "GOOGLE_DECODE_WORKERS = 2" in readme_text and "403" in readme_text and "429" in readme_text
        and "refusal" in readme_text.lower() and "39 seconds" in readme_text and "17 seconds" in readme_text
        and "15 or more" in readme_text and "under **15**" in readme_text and "sourceNote" in readme_text
        and "console.warn" in readme_text and "deterministic" in readme_text
        and "1,577,725" in readme_text and "2,368,788" in readme_text and "1 MB guard" in readme_text
        and "Content-Security-Policy" in readme_text and "strict-origin-when-cross-origin" in readme_text
        and "noopener noreferrer" in readme_text and "third-party requests" in readme_text
        and "reduced motion" in readme_text and "Today" in readme_text and "Yesterday" in readme_text
        and "duplicate_audit.py" in readme_text,
        readme_text[-400:],
    )
    check(
        "README explains round 8 shards, 500 KB cap, Load older, runs history, priority order, Retry-After and new status rule",
        "500 KB" in readme_text and "500,000" in readme_text and "index.json" in readme_text
        and "Load older" in readme_text and "runs.json" in readme_text and "last 20 runs" in readme_text
        and "8,192" in readme_text and "priority" in readme_text.lower() and "Retry-After" in readme_text
        and "no HTTP 429" in readme_text and "71 seconds" in readme_text and "25 seconds" in readme_text
        and "670" in readme_text and "499,355" in readme_text and "499,931" in readme_text
        and "499,772" in readme_text and "33,186" in readme_text and "3,598" in readme_text
        and "81,430" in readme_text and "81,486" in readme_text
        and "4,170" in readme_text and "4,123" in readme_text
        and "14-day" in readme_text and "cached old index" in readme_text
        and "every outlet has" in readme_text and "main feed failed" in readme_text
        and "Monthly" not in readme_text and "monthly" in readme_text.lower(),
        readme_text[-500:],
    )

    check(
        "README explains round 9 search across shards, whole-dataset counts, loading note, memory walk, data quality panel, duplicate follow-up rule, default section, quiet runs and stage1_check",
        "search" in readme_text.lower() and "loading note" in readme_text
        and "in loaded stories" in readme_text and "whole-dataset" in readme_text
        and "Load older" in readme_text and "same-title follow-up" in readme_text
        and "more than one day" in readme_text and "summaries differ" in readme_text
        and "Data quality" in readme_text and "oldest story" in readme_text
        and "default-section" in readme_text and "quiet run" in readme_text
        and "status differs" in readme_text and "stage1_check.py" in readme_text
        and "651.3" in readme_text and "5,792.2" in readme_text
        and "2.54 MB" in readme_text and "0.88 KB per card" in readme_text
        and "32 MB" in readme_text and "683" in readme_text
        and "4,919" in readme_text and "499,685" in readme_text and "43,934" in readme_text,
        readme_text[-600:],
    )
    check(
        "README explains round 10 same-day keep rule, repair, 429 backup notes, live numbers, browser pass and final gate command",
        "duplicate-same-day-same-title" in readme_text
        and "--repair-same-day" in readme_text and "backup429" in readme_text and "backup429Day" in readme_text
        and "The Google backup for this outlet was busy on" in readme_text
        and "Round 10" in readme_text and "700" in readme_text
        and "3,873" in readme_text and "499,702" in readme_text and "59,992" in readme_text
        and "23.56" in readme_text and "5,413.4" in readme_text and "790.9" in readme_text and "923.6" in readme_text
        and "stage1_check.py" in readme_text
        and "STAGE 1 CHECK: PASS - 8 of 8 gates passed" in readme_text,
        readme_text[-800:],
    )
    # 48. Round 7 hard set of 30 real live-data article pairs.
    hard_set = json.loads((ROOT / "tests" / "round7_hard_set.json").read_text(encoding="utf-8"))
    hard_outlets = c._load_outlets()
    hard_failures = []
    hard_joined = 0
    hard_split = 0
    for pair in hard_set.get("pairs", []):
        hard_stories = c.group_articles(
            [copy.deepcopy(pair["leftArticle"]), copy.deepcopy(pair["rightArticle"])],
            outlets=hard_outlets,
            now=hard_set.get("checkNow", "2026-12-28T00:00:00Z"),
            log_fn=None,
        )
        got = "join" if len(hard_stories) == 1 else "split"
        if got == "join":
            hard_joined += 1
        else:
            hard_split += 1
        if got != pair["expected"]:
            hard_failures.append({
                "id": pair.get("id"), "category": pair.get("category"),
                "expected": pair["expected"], "got": got,
                "left": pair["leftArticle"].get("title"), "right": pair["rightArticle"].get("title"),
            })
    check(
        "round 7 hard set of 35 real pairs gets all 14 joins and 21 splits right",
        len(hard_set.get("pairs", [])) == 35
        and hard_joined == hard_set.get("expectedJoin")
        and hard_split == hard_set.get("expectedSplit")
        and not hard_failures,
        str(hard_failures[:4]),
    )
    check(
        "offline test suite made no unexpected network calls",
        _NETWORK_GUARD["blocked"] == guard_calls_after_self_test and _NETWORK_GUARD["active"],
        f"blocked calls: {_NETWORK_GUARD['blocked'] - guard_calls_after_self_test}",
    )
    remove_offline_guard()
    print(report_text)
    print(f"PASS {PASS}, FAIL {FAIL}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())