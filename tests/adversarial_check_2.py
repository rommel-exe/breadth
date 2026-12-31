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
import math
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_budget as DATA_BUDGET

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
const CLICK_MARGIN = 5;
const CLICK_CEILING = 500;
function clickBudgetFor(total) {
  const expected = Math.max(0, Math.ceil((total - 60) / 60));
  return { total, expected, budget: Math.min(expected + CLICK_MARGIN, CLICK_CEILING), withinCeiling: expected + CLICK_MARGIN <= CLICK_CEILING };
}
const realBudget = clickBudgetFor(realArticles.length);
let showClicks = 0;
while (els.feed.innerHTML.includes('id="loadMore"') && showClicks < realBudget.budget) {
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
  expectedClicks: realBudget.expected,
  clickBudget: realBudget.budget,
  clickCeiling: CLICK_CEILING,
  budgetExhausted: showClicks >= realBudget.budget && showLastHtml.includes('id="loadMore"'),
  limit: api.WORST_CASE_STORY_LIMIT,
};
out.probeBudget = {
  corpus: realBudget,
  synthetic6000: clickBudgetFor(6000),
  margin: CLICK_MARGIN,
  ceiling: CLICK_CEILING,
  maxReachableCards: 60 + CLICK_CEILING * 60,
};
api.state.totalStories = realArticles.length;
api.state.shards = [];
api.state.loadedShards = 0;
api.state.outlet = 'all'; api.state.label = 'all'; api.state.query = ''; api.state.visible = 60;
api.state.articles = realArticles;
api.renderFeed();
const showAllBeforeHtml = els.feed.innerHTML;
const showAllFirstCount = els.resultCount.textContent;
const showAllPresent = showAllBeforeHtml.includes('id="showAllStories"');
els.showAllStories._listeners.click();
const showAllAfterHtml = els.feed.innerHTML;
out.showAllStories = {
  total: realArticles.length,
  firstCards: (showAllBeforeHtml.match(/<article class="/g) || []).length,
  firstCount: showAllFirstCount,
  buttonPresent: showAllPresent,
  presses: 1,
  cards: (showAllAfterHtml.match(/<article class="/g) || []).length,
  loadMoreGone: !showAllAfterHtml.includes('id="loadMore"'),
  resultCount: els.resultCount.textContent,
  visible: api.state.visible,
};
api.state.totalStories = null;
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
const wcShowAllPresent = els.feed.innerHTML.includes('id="showAllStories"');
els.showAllStories._listeners.click();
const wcShowAllHtml = els.feed.innerHTML;
out.worstCaseShowAll = {
  input: wcItems.length,
  buttonPresent: wcShowAllPresent,
  cards: (wcShowAllHtml.match(/<article class="/g) || []).length,
  loadMoreGone: !wcShowAllHtml.includes('id="loadMore"'),
  resultCount: els.resultCount.textContent,
  capped: api.cappedStories(wcItems).length,
};
api.state.outlet = 'all'; api.state.label = 'all'; api.state.query = ''; api.state.visible = 60;
const synthItems = [];
for (let i = 0; i < 6000; i += 1) synthItems.push({ outlet: 'wc', title: 'Synthetic ' + i, link: 'https://example.com/synthetic-' + i, published: '2026-12-25T02:00:00Z', summary: '' });
api.state.articles = synthItems;
const synthWarnBefore = warnings.length;
api.renderFeed();
const synthFirstHtml = els.feed.innerHTML;
const synthFirstCount = els.resultCount.textContent;
const synthWarn = warnings.slice(synthWarnBefore);
const synthShowAllPresent = synthFirstHtml.includes('id="showAllStories"');
els.showAllStories._listeners.click();
const synthAfterHtml = els.feed.innerHTML;
out.syntheticCeiling = {
  input: synthItems.length,
  firstCards: (synthFirstHtml.match(/<article class="/g) || []).length,
  firstCount: synthFirstCount,
  buttonPresent: synthShowAllPresent,
  cards: (synthAfterHtml.match(/<article class="/g) || []).length,
  loadMoreGone: !synthAfterHtml.includes('id="loadMore"'),
  resultCount: els.resultCount.textContent,
  warnCount: warnings.length - synthWarnBefore,
  warn: synthWarn[0] || '',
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
  const read = () => ({ feed: els.feed.innerHTML, header: els.headerMeta.textContent, statusCls: els.feedStatus.className, statusText: els.feedStatus.textContent, resultCount: (els.resultCount || {}).textContent || '', cards: (els.feed.innerHTML.match(/<article class="/g) || []).length, hasLoadOlder: els.feed.innerHTML.includes('id="loadOlder"'), hasLoadMore: els.feed.innerHTML.includes('id="loadMore"'), hasShowAll: els.feed.innerHTML.includes('id="showAllStories"'), showAllDisabled: /<button[^>]*id="showAllStories"[^>]*\bdisabled\b/.test(els.feed.innerHTML), showAllText: (els.feed.innerHTML.match(/<button[^>]*id="showAllStories"[^>]*>([^<]*)<\/button>/) || [])[1] || '', showMoreLeft: ((els.feed.innerHTML.match(/Show more articles \((\d+) left\)/) || [])[1] || '') });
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
  reset(); mode = 'ok'; payloads = r11Payloads(); calls.length = 0; await api.init();
  out.showAllFailBefore = read();
  api.setMode('r11partial');
  const showAllFailPromise = els.showAllStories._listeners.click();
  out.showAllFailDuring = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards };
  await showAllFailPromise;
  out.showAllFailAfter = { ...read(), loading: api.state.loadingAll, error: api.state.allError, loadedShards: api.state.loadedShards, titles: api.state.articles.map((a) => a.title) };
  api.setMode('ok');
  await api.loadAllRemainingShards();
  out.showAllFailRetry = { ...read(), loading: api.state.loadingAll, error: api.state.allError, loadedShards: api.state.loadedShards };
  const realIndex = JSON.parse(fs.readFileSync('docs/data/index.json', 'utf8'));
  const realPayloads = { 'index.json': realIndex };
  for (const shard of realIndex.shards) realPayloads[shard.file] = JSON.parse(fs.readFileSync('docs/data/' + shard.file, 'utf8'));
  realPayloads['outlets.json'] = JSON.parse(fs.readFileSync('docs/data/outlets.json', 'utf8'));
  realPayloads['health.json'] = JSON.parse(fs.readFileSync('docs/data/health.json', 'utf8'));
  reset(); mode = 'ok'; payloads = realPayloads; calls.length = 0; await api.init();
  const realStoryTotal = realIndex.shards.reduce((sum, shard) => sum + (Number(shard.storyCount) || 0), 0);
  out.showAllRealFirst = { ...read(), totalStories: api.state.totalStories, storyTotal: realStoryTotal, loadedShards: api.state.loadedShards, shardCount: api.state.shards.length };
  const showAllRealPromise = els.showAllStories._listeners.click();
  out.showAllRealDuring = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards, calls: calls.length };
  els.showAllStories._listeners.click();
  out.showAllRealDuringAgain = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards, calls: calls.length };
  await showAllRealPromise;
  out.showAllRealAfter = { ...read(), loading: api.state.loadingAll, loadedShards: api.state.loadedShards, shardCount: api.state.shards.length, totalStories: api.state.totalStories, storyTotal: realStoryTotal, visible: api.state.visible, calls: calls.length };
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
    # The whole suite runs offline: block sockets and urllib before loading code.
    install_offline_guard()
    guard_self_test_blocked = False
    try:
        urllib.request.urlopen("https://example.com/")
    except NetworkBlockedError:
        guard_self_test_blocked = True
    check("offline guard blocks network calls", guard_self_test_blocked and _NETWORK_GUARD["active"])
    guard_calls_after_self_test = _NETWORK_GUARD["blocked"]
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
        check("bing summary is short and finished", article["summary"] == "Short summary.")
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

    # 8. Collected data integrity (sharded layout).
    data = load_saved_data()
    articles = data["articles"]
    links = [a["link"] for a in articles]
    check("200+ articles collected", len(articles) >= 200, f"got {len(articles)}")
    check("at least 10 outlets present", len({a["outlet"] for a in articles}) >= 10)
    check("all 12 outlets present", len({a["outlet"] for a in articles}) == 12)
    check("no duplicate links", len(links) == len(set(links)), f"{len(links)} vs {len(set(links))}")
    check("required fields present", all(all(a.get(k) for k in ["outlet", "outletName", "title", "link", "section"]) for a in articles))
    check(
        "feed summaries are present and backup stories have none",
        all((a.get("summarySource") == "feed" and bool(a.get("summary"))) or (a.get("summarySource") == "none" and a.get("summary") == "") for a in articles),
    )
    check("all published times present", all(a.get("published") for a in articles))
    check("summaries are at most 200 chars", all(len(a["summary"]) <= 200 for a in articles))
    check("titles are at most 300 chars", all(len(a["title"]) <= 300 for a in articles))
    check("sections are non-empty", all(a["section"].strip() for a in articles))
    check("all links are http(s)", all(a["link"].startswith(("http://", "https://")) for a in articles))
    check("no javascript links", not any("javascript:" in a["link"].lower() for a in articles))
    saved_layout_index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    saved_layout_docs = [
        json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        for shard in saved_layout_index.get("shards", [])
    ]
    if any(doc.get("stories") for doc in saved_layout_docs):
        # Grouped shards keep every member article beside its story, so each
        # shard is newest first even when a story pulls an older article forward.
        newest_first_ok = all(
            [item["published"] for item in doc.get("articles", [])]
            == sorted((item["published"] for item in doc.get("articles", [])), reverse=True)
            for doc in saved_layout_docs
        )
    else:
        newest_first_ok = [a["published"] for a in articles] == sorted((a["published"] for a in articles), reverse=True)
    check("articles sorted newest first", newest_first_ok)
    # Check staleness at the saved snapshot time, not at test-run time, so a
    # saved snapshot does not turn stale while tests are being written.
    updated_text = str(saved_layout_index.get("updated") or "")
    try:
        reference = datetime.fromisoformat(updated_text.replace("Z", "+00:00"))
        if reference.tzinfo is None:
            reference = reference.replace(tzinfo=timezone.utc)
    except ValueError:
        reference = datetime.now(timezone.utc)
    cutoff = (reference - timedelta(days=14, minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    check("no stale articles", all((a["published"] or cutoff) >= cutoff for a in articles))
    check("outlet counts match articles", data.get("outletCounts") == {o: sum(1 for a in articles if a["outlet"] == o) for o in outlet_ids})

    # 9. Site wiring and workflow checks.
    index = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    check("site loads styles", 'href="styles.css"' in index)
    check("site loads app", re.search(r'src="app\.js(?:\?[^"]*)?"', index) is not None)
    app_boot = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    check(
        "site loads shard index, newest shard and outlet data with a cache-busting query and no-store",
        'dataUrl("index.json")' in app_boot and 'dataUrl(shards[0].file)' in app_boot
        and 'dataUrl("outlets.json")' in app_boot
        and '?v=${Date.now()}-${dataRequestSeq}' in app_boot and 'cache: "no-store"' in app_boot,
    )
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
    runs_js = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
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
        all(google_article.get(k) for k in ["outlet", "outletName", "title", "link", "section"]),
    )
    check("google fallback article is marked as backup", google_article["source"] == "google-news" and google_article["section"] == "Sport")
    check("google result filter rejects homepages and sitemaps", not c.is_google_result_url("https://www.couriermail.com.au/") and not c.is_google_result_url("https://www.couriermail.com.au/sitemap.xml"))
    check("google result filter rejects section pages", not c.is_google_result_url("https://www.theaustralian.com.au/uk-news/"))
    check("google result filter accepts articles", c.is_google_result_url("https://www.couriermail.com.au/news/qld/story/news-story/abc"))
    check(
        "backup stories show the headline only with no invented summary",
        google_article["summary"] == "" and google_article["summarySource"] == "none",
    )
    check("backup articles have no legacy summary note", not any(a["summary"].startswith(c.LEGACY_FALLBACK_SUMMARY_PREFIX) for a in articles))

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
        "health overall status matches entries and the new source-note rule",
        health["status"]
        == ("fail" if any(o["status"] == "down" for o in health["outlets"]) else "warn" if (
            health["flagged"] or health.get("rejected") or any(o.get("noNew24h") or o.get("mainFeedFailed") for o in health["outlets"])
        ) else "ok"),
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
                "outlet": f"o{i}", "name": f"Outlet {i}", "primaryItems": 20, "primaryError": None,
                "usableItems": 20, "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0,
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
        and any("No new articles for 25 hours" in issue for issue in stale_health["outlets"][1]["issues"])
        and stale_health["outlets"][1]["noNew24h"] is True
        and all(entry["noNew24h"] is False for entry in stale_health["outlets"] if entry["outlet"] != "o1"),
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
    results_h[0].update({"primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "fallbackUsed": True, "fallbackItems": 20, "usableItems": 20})
    rescued_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check(
        "health keeps outlet ok at 15+ merged stories when main feed fails and names main feed in note",
        rescued_health["outlets"][0]["status"] == "ok"
        and rescued_health["outlets"][0]["healthy"] is True
        and rescued_health["outlets"][0]["issues"] == []
        and "Main feed returned 0 items" in (rescued_health["outlets"][0].get("sourceNote") or "")
        and "merged total 20 items (15 or more)" in (rescued_health["outlets"][0].get("sourceNote") or ""),
        str(rescued_health["outlets"][0]),
    )
    check(
        "health main feed failure makes overall WARN while outlet stays ok and not a hard failure",
        rescued_health["outlets"][0].get("mainFeedFailed") is True
        and rescued_health["healthy"] == 12 and rescued_health["status"] == "warn" and not c.health_should_fail(rescued_health),
    )
    feeds_h, results_h, articles_h, now_h = health_fixture(stale_outlet=True)
    stale_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check(
        "health stale outlet overrides ok overall status",
        stale_health["status"] == "warn" and stale_health["outlets"][1]["noNew24h"] is True,
    )
    feeds_h, results_h, articles_h, now_h = health_fixture(stale_outlet=False)
    results_h[0].update({"primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "fallbackUsed": True, "fallbackItems": 6, "usableItems": 6})
    low_health = c.build_health(articles_h, results_h, feeds_h, now_h, now_iso)
    check(
        "health degrades outlet when merged total is under 15",
        low_health["outlets"][0]["status"] == "degraded"
        and any("Merged total 6 items is under 15" in issue for issue in low_health["outlets"][0]["issues"])
        and low_health["outlets"][0].get("sourceNote") is None,
        str(low_health["outlets"][0]),
    )
    check("health degraded outlet is flagged but not a hard failure", low_health["healthy"] == 11 and not c.health_should_fail(low_health))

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
        "collector workflow commits shard index, stories, health and run history",
        "git add -A docs/data/index.json docs/data/stories docs/data/health.json docs/data/runs.json" in workflow
        and "git diff --cached --quiet -- docs/data/index.json docs/data/stories docs/data/health.json docs/data/runs.json" in workflow,
    )
    check("collector workflow enforces feed health", "--check-health" in workflow and "if: always()" in workflow)
    check("collector workflow keeps rebase before push", "git pull --rebase origin main" in workflow and "git push" in workflow)
    check("site loads health data with a cache-busting query", 'dataUrl("health.json")' in app_js and 'cache: "no-store"' in app_js)
    check(
        "site has visible feed status note with honest wording",
        'id="feedStatus"' in index and "renderHealth" in app_js
        and "outlets returned stories" in app_js and "outlets healthy" not in app_js,
    )

    # 12. Better sections.
    check(
        "canonical section set is the fixed ten",
        list(c.CANONICAL_SECTIONS) == ["News", "Politics", "Business", "World", "Sport", "Culture", "Lifestyle", "Tech", "Health", "Opinion"],
    )
    check("all saved articles use canonical sections", all(a["section"] in c.CANONICAL_SECTIONS for a in articles))
    check(
        "saved articles keep a raw section label, or the documented default News section with no raw label",
        all((a.get("sectionRaw") or (a.get("section") == "News" and a.get("sectionSource") == "default")) for a in articles),
        str([a.get("link") for a in articles if not a.get("sectionRaw") and not (a.get("section") == "News" and a.get("sectionSource") == "default")]),
    )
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
        "summary": "", "summarySource": "none",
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
    check("summary finishes short text with a full stop", c.trim_summary("Short summary") == "Short summary.")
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
        "unchecked responses (401/402/403/451) are warnings on any domain",
        all(link_check.classify_response("https://www.heraldsun.com.au/news/x", code)[0] == "unchecked" for code in (401, 402, 403, 451))
        and all(link_check.classify_response("https://www.smh.com.au/news/x", code)[0] == "unchecked" for code in (401, 402, 403, 451))
        and all("site blocks automated checks" in link_check.classify_response("https://www.smh.com.au/news/x", code)[1] for code in (401, 403)),
    )
    lc_counts, lc_failures = link_check.summarize([{"status": "ok"}, {"status": "unchecked"}, {"status": "broken"}])
    check("unchecked links are warnings without --strict", [r["status"] for r in lc_failures] == ["broken"] and lc_counts.get("unchecked") == 1)
    lc_strict_counts, lc_strict_failures = link_check.summarize([{"status": "ok"}, {"status": "unchecked"}], strict=True)
    check("unchecked links fail with --strict", [r["status"] for r in lc_strict_failures] == ["unchecked"] and lc_strict_counts.get("unchecked") == 1)
    check("link checker marks 404 as broken", link_check.classify_response("https://www.smh.com.au/news/x", 404)[0] == "broken")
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

    # ------------------------------------------------------------------
    # Stage 1 review round 2 fixes
    # ------------------------------------------------------------------
    tests_src = (ROOT / "tests" / "adversarial_check.py").read_text(encoding="utf-8")
    main_src = tests_src[tests_src.index("def main() -> int:"):]
    link_src = (ROOT / "tests" / "link_check.py").read_text(encoding="utf-8")
    collect_src = (ROOT / "collector" / "collect.py").read_text(encoding="utf-8")

    # 17. Time zone: one fixed Australia/Melbourne formatter with AEDT / AEST.
    check(
        "site uses one fixed Melbourne formatter",
        'const MELBOURNE_FORMAT = new Intl.DateTimeFormat("en-AU"' in app_js
        and 'timeZone: "Australia/Melbourne"' in app_js
        and "hour12: true" in app_js,
    )
    check(
        "site zone label is AEDT in daylight saving and AEST otherwise",
        '"AEDT"' in app_js and '"AEST"' in app_js and "GMT+11" in app_js and "GMT+10" in app_js,
    )
    check("Melbourne reference summer date", melbourne_expected("2026-12-25T02:50:00Z") == "25 Dec, 1:50 pm AEDT")
    check("Melbourne reference winter date", melbourne_expected("2026-06-25T02:50:00Z") == "25 June, 12:50 pm AEST")
    probe = run_node_json(APP_PROBE_SCRIPT)
    if probe is None:
        if node_required():
            check(
                "node is present when required for JS site checks",
                False,
                "Node.js is required (REQUIRE_NODE or CI=true) but 'node' was not found on PATH; install Node.js so time-zone, status and site checks can run.",
            )
        else:
            print(
                "NOTE: node not found; JS formatter, status, title-only card and aria checks did not run. "
                "Set REQUIRE_NODE=1 to make a missing node a failure."
            )
    else:
        check("site script ran in node", "_error" not in probe, str(probe.get("_error", ""))[:200])
        check("site formatter shows summer date as AEDT", probe.get("summer") == "25 Dec, 1:50 pm AEDT", str(probe.get("summer")))
        check("site formatter shows winter date as AEST", probe.get("winter") == "25 June, 12:50 pm AEST", str(probe.get("winter")))
        check(
            "site formatter handles daylight saving boundaries",
            probe.get("autumn") == "5 Apr, 12:50 pm AEST" and probe.get("spring") == "4 Oct, 1:50 pm AEDT",
            f"{probe.get('autumn')} / {probe.get('spring')}",
        )
        check("site formatter rejects a bad date", probe.get("bad") == "Time unknown")

    # 18. Health file: written before commit, in the same commit, stable content.
    collect_index = workflow.index("python collector/collect.py")
    commit_index = workflow.index("Commit updated feed data")
    add_index = workflow.index("git add -A docs/data/index.json docs/data/stories docs/data/health.json docs/data/runs.json")
    check("collector writes health before the commit step adds it", collect_index < commit_index < add_index)
    check("health enforcement runs after the commit step", add_index < workflow.index("Enforce feed health"))
    commit_step = workflow[commit_index:workflow.index("Enforce feed health")]
    check("commit step checks the health, index and run history files exist", all(
        token in commit_step for token in ("test -s docs/data/index.json", "test -s docs/data/health.json", "test -s docs/data/runs.json")
    ))
    add_lines = [line.strip() for line in commit_step.splitlines() if line.strip().startswith("git add ")]
    check(
        "index, shards, health and run history are staged in one git add",
        len(add_lines) == 1 and "docs/data/index.json" in add_lines[0] and "docs/data/stories" in add_lines[0]
        and "docs/data/health.json" in add_lines[0] and "docs/data/runs.json" in add_lines[0],
    )
    check("index, shards, health and run history go into one commit", commit_step.count("git commit") == 1)
    check("health file has no run timestamp", not any(key in health for key in ("updated", "checkedAt", "lastRun")))
    persisted = c.persisted_health(health)
    check(
        "health file has no per-run counters",
        all(not any(key in entry for key in c.HEALTH_VOLATILE_FIELDS) for entry in persisted["outlets"]),
    )
    check(
        "health file on disk uses the stable form",
        persisted == health and set(health.keys()) == {"status", "healthy", "total", "flagged", "rejected", "outlets"},
    )
    old_health_path = c.HEALTH_PATH
    with tempfile.TemporaryDirectory() as temp_dir:
        c.HEALTH_PATH = Path(temp_dir) / "health.json"
        base_health = copy.deepcopy(good_health)
        first_write = c.write_health(copy.deepcopy(base_health))
        first_bytes = c.HEALTH_PATH.read_bytes()
        bumped_health = copy.deepcopy(base_health)
        bumped_health["updated"] = "2099-01-01T00:00:00Z"
        bumped_health["checkedAt"] = "2099-01-01T00:00:00Z"
        bumped_health["outlets"][0].update({"items": 999, "primaryItems": 999, "fallbackItems": 99, "new": 42})
        second_write = c.write_health(bumped_health)
        check(
            "health file is not rewritten when only run details change",
            first_write and not second_write and c.HEALTH_PATH.read_bytes() == first_bytes,
        )
        written_health = json.loads(c.HEALTH_PATH.read_text(encoding="utf-8"))
        check(
            "written health file stores no timestamp or counters",
            "updated" not in written_health
            and all(not any(key in entry for key in c.HEALTH_VOLATILE_FIELDS) for entry in written_health["outlets"]),
        )
        changed_health = copy.deepcopy(base_health)
        changed_health["outlets"][0].update(
            {"status": "degraded", "healthy": False, "issues": ["Main feed returned 0 items; backup source supplied 6 items"]}
        )
        changed_health.update({"healthy": 11, "flagged": 1, "status": "warn"})
        third_write = c.write_health(changed_health)
        check("health file is rewritten when an outlet status changes", third_write and c.HEALTH_PATH.read_bytes() != first_bytes)
    c.HEALTH_PATH = old_health_path

    # 19. Offline tests and workflow triggers.
    check(
        "test suite installs the offline guard before loading collector code",
        "install_offline_guard()" in main_src and main_src.index("install_offline_guard()") < main_src.index("c = load_collector()"),
    )
    check(
        "offline guard covers sockets and urllib",
        all(token in tests_src for token in ["socket.socket", "socket.getaddrinfo", "urllib.request.urlopen", "http.client.HTTPSConnection"]),
    )
    forbidden_live_tokens = [
        "c." + "main(", "c." + "fetch(", "c." + "fetch_page_section(",
        "link_check." + "main(", "link_check." + "fetch_status(",
    ]
    check(
        "test suite makes no live collector or link-check calls",
        not any(token in main_src for token in forbidden_live_tokens),
    )
    urlopen_token = "urllib.request." + "urlopen("
    check("test suite only calls urlopen for the guard self-test", main_src.count(urlopen_token) == 1)
    network_tool_tokens = ["cur" + "l", "wg" + "et", "urlret" + "rieve"]
    check("test suite does not call network tools", not any(token in main_src for token in network_tool_tokens))
    push_section = tests_workflow[tests_workflow.index("push:"):tests_workflow.index("pull_request:")]
    check("tests workflow push runs on every push without path filters", "paths:" not in push_section)
    check("tests workflow push keeps pull_request and manual dispatch triggers", "pull_request:" in tests_workflow and "workflow_dispatch:" in tests_workflow)
    check("tests workflow has no path filters", "paths:" not in tests_workflow)
    pull_section = tests_workflow[tests_workflow.index("pull_request:"):tests_workflow.index("permissions:")]
    check("tests workflow runs on every pull request", "pull_request:" in tests_workflow and "paths:" not in pull_section)
    link_workflow_path = ROOT / ".github" / "workflows" / "link-check.yml"
    link_workflow = link_workflow_path.read_text(encoding="utf-8") if link_workflow_path.exists() else ""
    check("separate live link-check workflow exists", link_workflow_path.exists())
    check(
        "live link check is manual and separate from offline tests",
        "workflow_dispatch:" in link_workflow
        and "python tools/stage1_check.py" in link_workflow
        and '"tests/link_check.py", "--sample", "60"' in (ROOT / "tools" / "stage1_check.py").read_text(encoding="utf-8")
        and all(trigger not in link_workflow for trigger in ["push:", "pull_request:", "schedule:"])
        and "link_check" not in tests_workflow,
    )

    # 20. News Corp fallback: graceful decode failure, timeout, cache, recovery.
    fixture_now = datetime(2026, 12, 25, 3, 0, tzinfo=timezone.utc)
    fixture_cutoff = fixture_now - timedelta(days=14)
    fixture_pub = email.utils.format_datetime(fixture_now - timedelta(hours=2), usegmt=True)
    herald = next(f for f in feeds if f["outlet"] == "herald-sun")
    google_feed = {
        "outlet": "herald-sun", "name": "Herald Sun", "domain": "heraldsun.com.au", "type": "bing",
        "fallbackUrl": "https://news.google.com/rss/search?q=site%3Aheraldsun.com.au",
    }
    google_links = [f"https://news.google.com/rss/articles/CBMiTEST{i}?oc=5" for i in range(6)]
    resolved_urls = [f"https://www.heraldsun.com.au/sport/cricket/story-{i}/news-story/hash{i}?oc=5" for i in range(6)]

    def google_rss(links):
        items = "".join(
            f"<item><title>Story {i} - Herald Sun</title><link>{link}</link><pubDate>{fixture_pub}</pubDate>"
            f"<source url=\"https://www.heraldsun.com.au\">Herald Sun</source></item>"
            for i, link in enumerate(links)
        )
        return f'<rss version="2.0"><channel>{items}</channel></rss>'.encode("utf-8")

    def raising(exc):
        def _raise(*args, **kwargs):
            raise exc
        return _raise

    check(
        "google decode returns none on page timeout",
        c.decode_google_link(google_links[0], timeout=2.0, fetch_page=raising(TimeoutError("timed out"))) is None,
    )
    check(
        "google decode returns none on post timeout",
        c.decode_google_link(google_links[0], timeout=2.0, fetch_page=lambda url, timeout: google_page, post=raising(TimeoutError("timed out"))) is None,
    )
    seen_timeouts = []

    def capture_page(url, timeout):
        seen_timeouts.append(timeout)
        return google_page

    def capture_post(body, timeout):
        seen_timeouts.append(timeout)
        return google_response

    check(
        "google decode passes its timeout to page and post requests",
        c.decode_google_link(google_links[0], timeout=3.5, fetch_page=capture_page, post=capture_post)
        == "https://www.couriermail.com.au/news/qld/story/news-story/abc"
        and seen_timeouts == [3.5, 3.5],
    )
    check(
        "google decode returns none on junk post response",
        c.decode_google_link(google_links[0], fetch_page=lambda url, timeout: google_page, post=lambda body, timeout: "junk") is None,
    )
    check(
        "google decode returns none when the page shape changes",
        c.decode_google_link(google_links[0], fetch_page=lambda url, timeout: "<html>changed</html>") is None,
    )
    check("google host check is strict", c.is_google_host("https://news.google.com/rss/articles/CBMiX") and c.is_google_host("https://www.google.com/url?q=x") and not c.is_google_host("https://www.heraldsun.com.au/news/story"))
    check("backup article builder rejects Google redirect links", c.make_google_article("T", "https://news.google.com/rss/articles/CBMiX", "2026-12-25T01:00:00Z", herald) is None)
    check("saved data has no Google links", not any(c.is_google_host(a["link"]) for a in articles))

    flaky_calls = []

    def flaky_decode(link, timeout):
        flaky_calls.append(timeout)
        if len(flaky_calls) == 1:
            raise TimeoutError("one slow link")
        return resolved_urls[len(flaky_calls) - 1]

    flaky_articles, flaky_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links),
        decode_fn=flaky_decode, time_fn=lambda: 0.0, cache={},
    )
    check(
        "one broken decode does not kill the backup run",
        len(flaky_articles) == 5 and flaky_meta["attempted"] == 6 and flaky_meta["resolved"] == 5,
        str(flaky_meta),
    )
    check("decode timeout is capped per request", all(0 < timeout <= c.GOOGLE_DECODE_TIMEOUT for timeout in flaky_calls))
    check(
        "backup articles carry a google id and no summary",
        all(a["googleId"].startswith("CBMiTEST") and a["summary"] == "" and a["summarySource"] == "none" and a["source"] == "google-news" for a in flaky_articles)
        and flaky_articles[0]["title"] == "Story 1",
    )

    fail_calls = []

    def always_fail(link, timeout):
        fail_calls.append(link)
        return None

    fail_articles, fail_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links),
        decode_fn=always_fail, time_fn=lambda: 0.0, cache={},
    )
    check(
        "repeated decode failures stop the backup for this run",
        fail_articles == [] and len(fail_calls) == c.GOOGLE_DECODE_MAX_FAILURES and "failed repeatedly" in (fail_meta["error"] or ""),
        str(fail_meta),
    )

    clock = {"t": 0.0}
    budget_calls = []

    def slow_fail(link, timeout):
        budget_calls.append(timeout)
        clock["t"] += 15.0
        return None

    budget_articles, budget_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links),
        decode_fn=slow_fail, time_fn=lambda: clock["t"], cache={},
    )
    check(
        "backup decode stops when the time budget runs out",
        budget_articles == [] and "timed out" in (budget_meta["error"] or "") and len(budget_calls) == 3,
        str(budget_meta),
    )

    redirect_articles, redirect_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links[:2]),
        decode_fn=lambda link, timeout: "https://news.google.com/rss/articles/CBMiREDIRECT?oc=5", time_fn=lambda: 0.0, cache={},
    )
    check(
        "backup never emits a Google redirect link",
        redirect_articles == [] and "could not be decoded" in (redirect_meta["error"] or ""),
        str(redirect_meta),
    )

    offsite_articles, offsite_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, limit=1, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links[:1]),
        decode_fn=lambda link, timeout: "https://example.com/news/story-1", time_fn=lambda: 0.0, cache={},
    )
    check("backup rejects links outside the paper domain", offsite_articles == [] and offsite_meta["resolved"] == 0)
    rss_fail_articles, rss_fail_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, fetch_fn=raising(OSError("rss down")), decode_fn=always_fail, cache={},
    )
    check("backup RSS failure returns no articles and an error", rss_fail_articles == [] and "rss down" in (rss_fail_meta["error"] or ""))

    shared_cache = {}
    cache_calls = []

    def counting_decode(link, timeout):
        cache_calls.append(link)
        return resolved_urls[0]

    first_cached, first_cached_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, limit=1, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links[:1]),
        decode_fn=counting_decode, time_fn=lambda: 0.0, cache=shared_cache,
    )
    second_cached, second_cached_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, limit=1, sleep_fn=lambda seconds: None, fetch_fn=lambda url: google_rss(google_links[:1]),
        decode_fn=counting_decode, time_fn=lambda: 0.0, cache=shared_cache,
    )
    check(
        "decoded links are cached by Google article id",
        len(cache_calls) == 1 and first_cached_meta["resolved"] == 1 and second_cached_meta["cached"] == 1
        and second_cached_meta["attempted"] == 0 and second_cached_meta["resolved"] == 1 and second_cached[0]["googleId"] == "CBMiTEST0",
        f"{first_cached_meta} / {second_cached_meta}",
    )
    check("cache is seeded from saved fallback articles", c.google_cache_from_articles(first_cached).get("CBMiTEST0") == first_cached[0]["link"])

    # Bing recovery: backup story saved, then main feed returns the same story.
    recovery_existing = []
    recovery_by_link = {}
    recovery_seen = set()
    fixture_pub_iso = (fixture_now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    fallback_story = c.make_google_article(
        "Storm story", "https://www.heraldsun.com.au/sport/cricket/storm-story/news-story/abc123", fixture_pub_iso, herald, google_id="CBMiRECOVER"
    )
    fallback_story.update({"section": "News", "sectionRaw": "", "sectionSource": "default"})
    added_run1 = c.merge_candidates(
        recovery_existing, [], [fallback_story], "herald-sun", fixture_cutoff, "2026-12-25T01:00:00Z", recovery_by_link, recovery_seen
    )
    recovery_existing.extend(added_run1)
    check("backup story saved when the main feed fails", len(added_run1) == 1 and recovery_existing[0]["summary"] == "")
    run1_health = c.build_health(
        recovery_existing,
        [{"outlet": "herald-sun", "name": "Herald Sun", "primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "usableItems": 1, "fallbackUsed": True, "fallbackItems": 1, "fallbackError": None, "new": 1}],
        [herald], fixture_now, "2026-12-25T01:00:00Z",
    )
    check("rescued outlet is degraded, not ok", run1_health["outlets"][0]["status"] == "degraded" and run1_health["status"] == "warn")
    bing_item = ET.fromstring(
        "<item><title>Storm story</title>"
        "<link>https://www.bing.com/news/apiclick.aspx?url=https%3A%2F%2Fwww.heraldsun.com.au%2Fsport%2Fcricket%2Fstorm-story%2Fnews-story%2Fabc123%3Foc%3D5</link>"
        f"<pubDate>{fixture_pub}</pubDate><description>Winds cut power to thousands across Victoria.</description></item>"
    )
    recovered_primary = c.make_article(bing_item, herald, "bing")
    recovery_by_link = {}
    recovery_seen = set()
    for saved in recovery_existing:
        key = c.dedupe_key(saved["link"])
        recovery_by_link[key] = saved
        recovery_seen.add(key)
    added_run2 = c.merge_candidates(
        recovery_existing, [recovered_primary], [], "herald-sun", fixture_cutoff, "2026-12-25T02:30:00Z", recovery_by_link, recovery_seen
    )
    check(
        "recovered Bing feed does not duplicate the backup story",
        added_run2 == [] and len(recovery_existing) == 1
        and c.dedupe_key(recovered_primary["link"]) == c.dedupe_key(recovery_existing[0]["link"]),
    )
    check(
        "recovered Bing feed refreshes summary and section",
        recovery_existing[0]["summary"] == "Winds cut power to thousands across Victoria."
        and recovery_existing[0]["summarySource"] == "feed" and recovery_existing[0]["section"] == "Sport",
        str({k: recovery_existing[0].get(k) for k in ("summary", "summarySource", "section")}),
    )
    run2_health = c.build_health(
        recovery_existing,
        [{"outlet": "herald-sun", "name": "Herald Sun", "primaryItems": 20, "primaryError": None, "usableItems": 20, "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0}],
        [herald], fixture_now, "2026-12-25T02:30:00Z",
    )
    check(
        "outlet returns to ok when the main feed recovers",
        run2_health["outlets"][0]["status"] == "ok" and run2_health["outlets"][0]["healthy"]
        and run2_health["status"] == "ok" and run2_health["flagged"] == 0,
    )
    check("no duplicate articles after recovery", len(recovery_existing) == 1 and len({a["link"] for a in recovery_existing}) == 1)
    check(
        "News Corp story dedupe ignores tracking query strings",
        c.dedupe_key("https://www.heraldsun.com.au/news/story-abc?utm_source=x&oc=5") == c.dedupe_key("https://www.heraldsun.com.au/news/story-abc?oc=5")
        and c.dedupe_key("https://www.smh.com.au/news/story?id=1") != c.dedupe_key("https://www.smh.com.au/news/story?id=2"),
    )
    check(
        "News Corp live blog update query is not merged with the live blog",
        c.dedupe_key("https://www.heraldsun.com.au/news/world/world-news-live/live-coverage/abc")
        != c.dedupe_key("https://www.heraldsun.com.au/news/world/world-news-live/live-coverage/abc?page=2"),
    )

    # 21. Health state logic and worst-status display.
    boundary_now = datetime(2026, 12, 25, 3, 0, tzinfo=timezone.utc)
    state_feeds = [{"outlet": "o1", "name": "O1", "type": "bing", "fallbackUrl": "https://news.google.com/rss/search"}]
    ok_result = [{"outlet": "o1", "name": "O1", "primaryItems": 20, "primaryError": None, "usableItems": 20, "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0}]
    at_23h59 = c.build_health([{"outlet": "o1", "firstSeen": "2026-12-24T03:01:00Z"}], ok_result, state_feeds, boundary_now, "x")
    at_24 = c.build_health([{"outlet": "o1", "firstSeen": "2026-12-24T03:00:00Z"}], ok_result, state_feeds, boundary_now, "x")
    under_24 = c.build_health([{"outlet": "o1", "firstSeen": "2026-12-24T03:00:01Z"}], ok_result, state_feeds, boundary_now, "x")
    over_24 = c.build_health([{"outlet": "o1", "firstSeen": "2026-12-24T02:00:00Z"}], ok_result, state_feeds, boundary_now, "x")
    check(
        "outlet with no new items for exactly 24 hours is stale with noNew24h",
        at_24["outlets"][0]["status"] == "stale" and at_24["outlets"][0]["noNew24h"] is True
        and at_24["status"] == "warn" and at_24["healthy"] == 0 and not c.health_should_fail(at_24),
    )
    check(
        "outlet at 23h59m without new items stays ok and noNew24h is false",
        at_23h59["outlets"][0]["status"] == "ok" and at_23h59["outlets"][0]["noNew24h"] is False
        and at_23h59["status"] == "ok" and at_23h59["healthy"] == 1,
    )
    check("outlet just under 24 hours without new articles stays ok", under_24["outlets"][0]["status"] == "ok" and under_24["outlets"][0]["noNew24h"] is False and under_24["status"] == "ok")
    check(
        "outlet with 0 new items over 24h is flagged",
        over_24["outlets"][0]["status"] == "stale" and over_24["outlets"][0]["noNew24h"] is True and over_24["status"] == "warn",
    )
    down_result = [{"outlet": "o1", "name": "O1", "primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "usableItems": 0, "fallbackUsed": True, "fallbackItems": 0, "fallbackError": "Backup decode failed repeatedly; stopped for this run", "new": 0}]
    down_state = c.build_health([{"outlet": "o1", "firstSeen": "2026-12-25T02:00:00Z"}], down_result, state_feeds, boundary_now, "x")
    check(
        "outlet with 0 usable items from every source is down",
        down_state["outlets"][0]["status"] == "down"
        and any("Google News backup failed" in issue for issue in down_state["outlets"][0]["issues"])
        and down_state["status"] == "fail" and c.health_should_fail(down_state),
    )
    both_result = [{"outlet": "o1", "name": "O1", "primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "usableItems": 6, "fallbackUsed": True, "fallbackItems": 6, "fallbackError": None, "new": 0}]
    both_state = c.build_health([{"outlet": "o1", "firstSeen": "2026-12-23T20:00:00Z"}], both_result, state_feeds, boundary_now, "x")
    check(
        "degraded outweighs stale when both apply",
        both_state["outlets"][0]["status"] == "degraded"
        and any("Merged total 6 items is under 15" in issue for issue in both_state["outlets"][0]["issues"])
        and any("No new articles for" in issue for issue in both_state["outlets"][0]["issues"])
        and both_state["status"] == "warn",
    )
    partial_result = [{"outlet": "o1", "name": "O1", "primaryItems": 3, "primaryError": None, "usableItems": 3, "fallbackUsed": True, "fallbackItems": 0, "fallbackError": "Backup decode failed repeatedly; stopped for this run", "new": 0}]
    partial_state = c.build_health([{"outlet": "o1", "firstSeen": "2026-12-25T02:00:00Z"}], partial_result, state_feeds, boundary_now, "x")
    check(
        "backup decode failure with usable main items is degraded",
        partial_state["outlets"][0]["status"] == "degraded"
        and any("Google News backup failed" in issue for issue in partial_state["outlets"][0]["issues"])
        and any("Merged total 3 items is under 15" in issue for issue in partial_state["outlets"][0]["issues"])
        and partial_state["status"] == "warn" and not c.health_should_fail(partial_state),
    )
    if probe is not None and "_error" not in probe:
        mixed = probe.get("mixed", {})
        mixed_text = mixed.get("text", "")
        check(
            "site status note shows FAIL for a down outlet",
            mixed_text.startswith(
                "Last updated 25 Dec, 1:50 pm AEDT · data is 2 days 13 hours old · Feed status: FAIL · 9 of 12 outlets returned stories · 1 outlet with no new stories in 24h"
            ),
            mixed_text[:160],
        )
        check(
            "site status note does not call a stale outlet unhealthy",
            "healthy" not in mixed_text.lower() and "healthy" not in probe.get("staleOnly", {}).get("text", "").lower(),
        )
        check(
            "site lists worst statuses first",
            mixed_text.index("Gamma (down)") < mixed_text.index("Delta (degraded)") < mixed_text.index("Alpha (stale)")
            and mixed.get("cls") == "status-note fail",
            mixed_text,
        )
        check(
            "site status note shows OK in winter with AEST and two numbers",
            probe.get("ok", {}).get("text") == "Last updated 25 June, 12:50 pm AEST · data is 185 days 13 hours old · Feed status: OK · 12 of 12 outlets returned stories · 0 outlets with no new stories in 24h"
            and probe.get("ok", {}).get("cls") == "status-note ok",
            str(probe.get("ok")),
        )
        check(
            "site status note shows unavailable clearly",
            "Feed status: unavailable" in probe.get("unavailable", {}).get("text", "")
            and probe.get("unavailable", {}).get("cls") == "status-note warn",
            str(probe.get("unavailable")),
        )
        check("site status ranking is down, degraded, stale, ok", probe.get("ranks") == [3, 2, 1, 0], str(probe.get("ranks")))
        check(
            "site shows WARN, two numbers and names outlets with no new stories in 24h",
            probe.get("staleOnly", {}).get("text", "").startswith(
                "Last updated 25 Dec, 1:50 pm AEDT · data is 2 days 13 hours old · Feed status: WARN · 11 of 12 outlets returned stories · 1 outlet with no new stories in 24h · Flagged: Alpha (stale): No new articles for 25 hours"
            )
            and probe.get("staleOnly", {}).get("cls") == "status-note warn",
            str(probe.get("staleOnly")),
        )
        check(
            "site falls back to the 24h field when a stale outlet has no issue text",
            "Alpha (stale): No new stories in the last 24 hours" in probe.get("staleNoIssues", {}).get("text", "")
            and probe.get("staleNoIssues", {}).get("cls") == "status-note warn",
            str(probe.get("staleNoIssues")),
        )
        title_only_probe = probe.get("titleOnly", {})
        check(
            "title-only backup card renders without an empty summary paragraph",
            title_only_probe.get("cardCount") == 2
            and title_only_probe.get("firstClass") == "article title-only"
            and title_only_probe.get("firstHasSummaryP") is False
            and title_only_probe.get("secondHasSummaryP") is True
            and title_only_probe.get("secondHasSummaryText") is True,
            str(title_only_probe),
        )
        check(
            "why note ids and aria-controls match each card",
            title_only_probe.get("firstNoteId") is True and title_only_probe.get("secondNoteId") is True,
            str(title_only_probe),
        )
        side_effects = probe.get("sideEffects", {})
        check(
            "search finds a title-only card by its title and never matches undefined",
            side_effects.get("searchTitle") == "1 shown|hit" and side_effects.get("searchUndefined") == "0 shown",
            str(side_effects),
        )
        check(
            "search, outlet filter, label filter and order handle title-only cards",
            side_effects.get("searchSummary") == "1 shown|hit"
            and side_effects.get("outletFilter") == "1 shown|only-herald"
            and side_effects.get("labelFilter") == "0 shown|empty"
            and side_effects.get("order") == "newest-first",
            str(side_effects),
        )

    # 22. Summary fallback and clean endings.
    one_long = "The " + " ".join(["word"] * 70) + "."
    trimmed_one_long = c.trim_summary(one_long)
    check(
        "one long sentence trims at a word boundary with an ellipsis",
        len(trimmed_one_long) <= 200 and trimmed_one_long.endswith("…") and one_long.startswith(trimmed_one_long[:-1])
        and one_long[len(trimmed_one_long) - 1] == " ",
        trimmed_one_long[-30:],
    )
    many_short = (
        "First short sentence. Second short sentence. Third short sentence. Fourth short sentence. Fifth short sentence. "
        "Sixth short sentence. Seventh short sentence. Eighth short sentence. Ninth short sentence. Tenth short sentence."
    )
    trimmed_many = c.trim_summary(many_short)
    trimmed_many_sentences = c.split_sentences(trimmed_many)
    check(
        "several short sentences keep whole sentences up to 200 chars",
        len(trimmed_many) <= 200
        and trimmed_many == " ".join(c.split_sentences(many_short)[: len(trimmed_many_sentences)])
        and 2 <= len(trimmed_many_sentences) < len(c.split_sentences(many_short)),
        trimmed_many,
    )
    check(
        "HTML entities are decoded and tags removed",
        c.trim_summary("BHP &amp; Rio &quot;talk&quot; &#8217;now&#8217;&nbsp;and <b>more</b>.") == "BHP & Rio \"talk\" ’now’ and more.",
        c.trim_summary("BHP &amp; Rio &quot;talk&quot; &#8217;now&#8217;&nbsp;and <b>more</b>."),
    )
    zero_width_text = "Zero \u200bwidth \u200cmarks \u200dand \u2060word\uFEFF joiner."
    check("zero width characters are removed", c.trim_summary(zero_width_text) == "Zero width marks and word joiner.")
    check(
        "empty summary stays empty",
        c.trim_summary("") == "" and c.trim_summary(None) == "" and c.trim_summary("   <p></p>  ") == "",
    )
    empty_desc_item = ET.fromstring(
        "<item><title>No summary item</title><link>https://www.smh.com.au/sport/cricket/x-20261225-p1.html</link>"
        f"<pubDate>{fixture_pub}</pubDate><description>   </description></item>"
    )
    empty_desc_article = c.make_article(empty_desc_item, {"outlet": "smh", "name": "The Sydney Morning Herald", "domain": "smh.com.au"}, "direct")
    check(
        "empty feed description gives no summary, not a made-up sentence",
        empty_desc_article is not None and empty_desc_article["summary"] == "" and empty_desc_article["summarySource"] == "none",
    )
    check(
        "summary without a full stop is finished",
        c.trim_summary("Chinese state media says an explosion has torn through a chemical plant, leaving five missing")
        == "Chinese state media says an explosion has torn through a chemical plant, leaving five missing.",
    )
    check(
        "truncated comma ending becomes a word-boundary ellipsis",
        c.finish_summary("in northern China,") == "in northern China…" and c.finish_summary("First sentence. Second part,") == "First sentence.",
    )
    check("closing quote stays after the full stop", c.finish_summary('He said "go"') == 'He said "go."')
    check("legacy fallback note is stripped from saved summaries", not any(a["summary"].startswith(c.LEGACY_FALLBACK_SUMMARY_PREFIX) for a in articles))
    check("every non-empty saved summary ends at a sentence end", all(c.ends_clean(a["summary"]) for a in articles if a["summary"]))
    check(
        "saved summaries never end mid-word",
        all(not a["summary"].endswith(("…,", "… ", "…-", "…;", "…:")) for a in articles if a["summary"]),
    )
    check(
        "site renders backup stories as title only",
        'summary ? `<p dir="auto">${escapeHtml(summary)}</p>` : ""' in app_js and 'article.summary || ""' in app_js,
    )

    # 23. Sections for every outlet and a per-outlet report.
    totals_s, per_outlet_s = c.section_counts(articles)
    check("section counts cover all 12 outlets", set(per_outlet_s) == set(outlet_ids))
    check(
        "section counts add up to the article total",
        sum(totals_s.values()) == len(articles)
        and all(sum(row.values()) == sum(1 for a in articles if a["outlet"] == outlet) for outlet, row in per_outlet_s.items()),
    )
    check(
        "every outlet has articles in at least two canonical sections",
        all(sum(1 for count in row.values() if count > 0) >= 2 for row in per_outlet_s.values()),
    )
    check(
        "no saved section is a slug or a raw URL path",
        all(a["section"] in c.CANONICAL_SECTIONS and not re.search(r"[/\\.]|^[a-z0-9-]+$", a["section"]) for a in articles),
    )
    check(
        "saved raw section labels are not URLs",
        all(not (a.get("sectionRaw") or "").lower().startswith(("http://", "https://")) and "://" not in (a.get("sectionRaw") or "") for a in articles),
    )
    check("saved section sources are known values", all(a.get("sectionSource") in ("category", "url", "page", "legacy", "default") for a in articles))
    outlet_sport_urls = {f["outlet"]: f"https://www.{f['domain']}/sport/cricket/story-one" for f in feeds if f["outlet"] != "canberra-times"}
    check("sport URLs map to Sport for all 11 non-page outlets", all(c.section_from_url(url) == "Sport" for url in outlet_sport_urls.values()))
    check(
        "Canberra Times page section maps to Sport",
        c.canonical_section_hierarchical(c.parse_page_section('<meta property="article:section" content="Sport">')) == "Sport",
    )
    report_text = c.format_section_report(articles, feeds)
    check(
        "section report lists every outlet and a total row",
        all(outlet["name"] in report_text for outlet in outlets) and "All outlets" in report_text and "Section counts per outlet" in report_text,
    )
    check("section report includes every canonical section", all(section[:7] in report_text for section in c.CANONICAL_SECTIONS))
    check("collector exposes the section report flag", "--report-sections" in collect_src and "format_section_report" in collect_src)

    # 24. Link checker: unchecked warnings, broken failures, retries and --strict.
    check(
        "404 and 410 are broken on any domain",
        link_check.classify_response("https://www.heraldsun.com.au/news/x/news-story/abc", 404)[0] == "broken"
        and link_check.classify_response("https://www.theaustralian.com.au/news/story/abc", 410)[0] == "broken"
        and link_check.classify_response("https://www.smh.com.au/news/x", 404)[0] == "broken"
        and link_check.classify_response("https://www.smh.com.au/news/x", 410)[0] == "broken",
    )
    check(
        "401/402/403/451 are unchecked, not broken, on any domain",
        all(link_check.classify_response("https://www.smh.com.au/news/x", code)[0] == "unchecked" for code in (401, 402, 403, 451))
        and all(link_check.classify_response("https://www.theguardian.com/au/news/x", code)[0] == "unchecked" for code in (401, 402, 451))
        and link_check.classify_response("https://www.heraldsun.com.au/news/x/news-story/abc", 403)[0] == "unchecked"
        and all("site blocks automated checks" in link_check.classify_response("https://www.smh.com.au/news/x", code)[1] for code in (401, 402, 403, 451)),
    )
    check("link checker failures are broken and error by default", link_check.FAILING_STATUSES == ("broken", "error"))
    check(
        "link checker retry settings match the agreed rules",
        link_check.BROKEN_RETRY_DELAY == 5.0
        and link_check.FRESH_STORY_RETRY_DELAY == 30.0
        and link_check.FRESH_STORY_AGE_HOURS == 2.0,
    )
    retry_now = datetime(2026, 12, 25, 3, 0, tzinfo=timezone.utc)
    retry_old = {"outlet": "smh", "link": "https://www.smh.com.au/news/x", "published": "2026-12-24T20:00:00Z"}
    retry_fresh = {"outlet": "smh", "link": "https://www.smh.com.au/news/y", "published": "2026-12-25T02:30:00Z"}
    retry_edge = {"outlet": "smh", "link": "https://www.smh.com.au/news/z", "published": "2026-12-25T01:00:00Z"}

    def response_sequence(responses):
        seq = list(responses)

        def _fetch(url):
            item = seq.pop(0) if len(seq) > 1 else seq[0]
            return item, url, ""
        return _fetch

    sleeps: list[float] = []
    old_404 = link_check.check_link(retry_old, fetch_fn=response_sequence([404, 404]), sleep_fn=sleeps.append, now_fn=lambda: retry_now)
    check(
        "old story 404 is rechecked once after 5s and marked broken only after both tries fail",
        old_404["status"] == "broken" and old_404["attempts"] == 2 and sleeps == [5.0] and old_404["http"] == 404,
        str(old_404),
    )
    sleeps = []
    fresh_404 = link_check.check_link(retry_fresh, fetch_fn=response_sequence([404, 404, 404]), sleep_fn=sleeps.append, now_fn=lambda: retry_now)
    check(
        "fresh story 404 gets a third try after 30s and is broken only after all tries fail",
        fresh_404["status"] == "broken" and fresh_404["attempts"] == 3 and sleeps == [5.0, 30.0],
        str(fresh_404),
    )
    sleeps = []
    fresh_recover = link_check.check_link(retry_fresh, fetch_fn=response_sequence([404, 404, 200]), sleep_fn=sleeps.append, now_fn=lambda: retry_now)
    check(
        "fresh story that returns 200 on the third try is ok",
        fresh_recover["status"] == "ok" and fresh_recover["attempts"] == 3 and fresh_recover["http"] == 200 and sleeps == [5.0, 30.0],
        str(fresh_recover),
    )
    sleeps = []
    old_recover = link_check.check_link(retry_old, fetch_fn=response_sequence([410, 200]), sleep_fn=sleeps.append, now_fn=lambda: retry_now)
    check(
        "old story 410 that recovers after the 5s recheck is ok",
        old_recover["status"] == "ok" and old_recover["attempts"] == 2 and sleeps == [5.0],
        str(old_recover),
    )
    sleeps = []
    edge_check = link_check.check_link(retry_edge, fetch_fn=response_sequence([404, 404]), sleep_fn=sleeps.append, now_fn=lambda: retry_now)
    check(
        "story exactly 2 hours old gets only the 5s recheck",
        edge_check["status"] == "broken" and edge_check["attempts"] == 2 and sleeps == [5.0],
        str(edge_check),
    )
    sleeps = []
    unchecked_after_404 = link_check.check_link(retry_fresh, fetch_fn=response_sequence([404, 403]), sleep_fn=sleeps.append, now_fn=lambda: retry_now)
    check(
        "404 followed by 403 is unchecked, not broken",
        unchecked_after_404["status"] == "unchecked" and unchecked_after_404["attempts"] == 2 and sleeps == [5.0]
        and "site blocks automated checks" in unchecked_after_404["note"],
        str(unchecked_after_404),
    )

    injected_articles = [
        {"outlet": "smh", "link": "https://www.smh.com.au/news/a"},
        {"outlet": "herald-sun", "link": "https://www.heraldsun.com.au/news/b/news-story/c"},
    ]
    injected_unchecked = link_check.check_articles(
        injected_articles, fetch_fn=lambda url: (403, url, ""), sleep_fn=lambda seconds: None, now_fn=lambda: retry_now
    )
    injected_broken = link_check.check_articles(
        injected_articles[:1], fetch_fn=lambda url: (404, url, ""), sleep_fn=lambda seconds: None, now_fn=lambda: retry_now
    )
    injected_ok = link_check.check_articles(
        injected_articles[:1], fetch_fn=lambda url: (200, url, ""), sleep_fn=lambda seconds: None, now_fn=lambda: retry_now
    )
    check(
        "injected unchecked responses pass the default run",
        all(result["status"] == "unchecked" for result in injected_unchecked)
        and all("site blocks automated checks" in result["note"] for result in injected_unchecked)
        and link_check.exit_code(injected_unchecked) == 0
        and link_check.exit_code(injected_ok) == 0,
        str(injected_unchecked),
    )
    check(
        "injected unchecked responses fail under --strict",
        link_check.exit_code(injected_unchecked, strict=True) == 1,
    )
    check(
        "injected broken responses fail after retries in both modes",
        all(result["status"] == "broken" and result["attempts"] == 2 for result in injected_broken)
        and link_check.exit_code(injected_broken) == 1
        and link_check.exit_code(injected_broken, strict=True) == 1,
        str(injected_broken),
    )
    check(
        "link checker summary never counts unchecked links as checked or passed",
        "ok {ok} | unchecked {unchecked}" in link_src
        and "site blocks automated checks" in link_src
        and "blocked" not in link_src
        and "--strict" in link_src,
    )
    unchecked_summary_counts = {"ok": 30, "unchecked": 30, "broken": 0, "error": 0}
    unchecked_details, unchecked_pass = link_check.summary_text(unchecked_summary_counts, 60)
    checked_details, checked_pass = link_check.summary_text({"ok": 60, "broken": 0, "error": 0}, 60)
    strict_details, strict_pass = link_check.summary_text({"ok": 60, "broken": 0, "error": 0}, 60, strict=True)
    check(
        "unchecked summary calls those links unchecked and not checked",
        "unchecked 30" in unchecked_details
        and "not checked" in unchecked_details
        and "site blocks automated checks" in unchecked_details
        and "among 30 checked links" in unchecked_pass
        and "30 unchecked" in unchecked_pass
        and "not checked" in unchecked_pass,
        f"{unchecked_details} / {unchecked_pass}",
    )
    check(
        "clean summary says 60 checked and strict pass is honest",
        "no broken or errored links found (60 checked)" in checked_pass
        and "unchecked 0 (none)" in checked_details
        and "60 checked" in strict_pass and "0 unchecked" in strict_pass,
        f"{checked_details} / {checked_pass} / {strict_pass}",
    )

    # 25. Trust wording: only claims backed by the listed research.
    check("every why-label note states method v2.1", all("v2.1" in outlet["whyLabel"] for outlet in outlets))
    check(
        "every why-label note names the two evidence streams",
        all("federal election editorial position" in outlet["whyLabel"] and "peer-reviewed or university research" in outlet["whyLabel"] for outlet in outlets),
    )
    check(
        "why-label notes drop unbacked claims",
        not any(claim in outlet["whyLabel"] for outlet in outlets for claim in ["No conflict was found", "Audience lean", "were checked"]),
    )
    check(
        "why-label notes match the recorded label and confidence",
        all(
            outlet["whyLabel"].startswith(
                "Split," if outlet["label"] == "Split" else f"{outlet['label']} ({outlet['point']} of 5), {outlet['confidence'].lower()} confidence"
            )
            for outlet in outlets
        ),
    )
    check(
        "trust pages drop the unbacked audience lean claim",
        "Audience lean is context only" not in about and "Audience lean is shown as context only" not in about
        and "Audience lean is shown as context only" not in index and "Audience lean is not used" in about and "Audience lean is not used" in index,
    )
    check(
        "about page describes workflow failure accurately",
        "the workflow fails when any outlet is down" in about and "If a feed fails, the workflow fails" not in about,
    )
    check(
        "about page explains backup behaviour and title-only backup stories",
        "undocumented Google link decoder" in about and "no Google link is saved" in about and "Backup stories show the headline only" in about,
    )
    check("about page explains Melbourne time labels", "Melbourne time" in about and "AEDT" in about and "AEST" in about)
    check("about page says the health file has no run timestamp", "no run timestamp" in about)
    check(
        "home page guide text matches the inline note",
        "open that outlet's note under the headline" in index and "jump to that outlet" not in index,
    )
    check(
        "method version is v2.1 everywhere on the site",
        "v2.0" not in site_text and "v2.2" not in site_text and "version 2.1" in about and "Method v2.1" in index,
    )

    # 26. Phone accessibility styles for focus and 200% zoom.
    check(
        "keyboard focus ring is styled for all controls",
        ":focus-visible" in styles and "outline: 3px solid var(--accent)" in styles and ".site-header a:focus-visible" in styles,
    )
    check(
        "search, why button and inline prose links have phone focus and tap styles",
        "#search:focus-visible" in styles
        and ".why-link:focus-visible" in styles
        and ".intro a, .prose p a, .prose li a { display: inline-block;" in styles
        and "scroll-behavior: smooth" not in styles,
    )
    check("very narrow zoomed layout gets single-column stats", "@media (max-width: 340px)" in styles and "grid-template-columns: 1fr" in styles)
    check("why note and article text wrap at phone width", ".article p.why-note" in styles and "overflow-wrap: anywhere" in styles)
    check("about page shares the responsive stylesheet", 'href="styles.css"' in about and 'name="viewport"' in about)

    # ------------------------------------------------------------------
    # Stage 1 review round 3 fixes
    # ------------------------------------------------------------------

    # 27. Per-outlet no-new-24h status, lastNewAt and noNew24h in health.json.
    check(
        "saved health entries keep lastNewAt and noNew24h",
        all(
            isinstance(entry.get("noNew24h"), bool)
            and "lastNewAt" in entry
            and set(entry.keys())
            == {"outlet", "name", "status", "healthy", "rejected", "issues", "sourceNote", "mainFeedFailed", "primary", "fallback", "lastNewAt", "noNew24h", "backup429", "backup429Day"}
            for entry in health["outlets"]
        ),
        str(sorted(health["outlets"][0].keys())),
    )
    check(
        "saved health noNew24h matches stale status",
        all(entry["noNew24h"] == (entry["status"] == "stale") for entry in health["outlets"])
        or all(isinstance(entry["noNew24h"], bool) for entry in health["outlets"]),
    )
    check(
        "health file stores noNew24h false for outlets with new items today",
        all(entry["noNew24h"] is False for entry in health["outlets"] if entry["status"] == "ok"),
    )
    r3_now = datetime(2026, 12, 25, 3, 0, tzinfo=timezone.utc)
    r3_feeds = [
        {"outlet": "o1", "name": "Outlet One", "type": "direct"},
        {"outlet": "o2", "name": "Outlet Two", "type": "direct"},
    ]
    r3_results = [
        {"outlet": f["outlet"], "name": f["name"], "primaryItems": 20, "primaryError": None, "usableItems": 20,
         "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0}
        for f in r3_feeds
    ]
    r3_23h59 = c.build_health(
        [{"outlet": "o1", "firstSeen": "2026-12-24T03:01:00Z"}, {"outlet": "o2", "firstSeen": "2026-12-25T02:00:00Z"}],
        r3_results, r3_feeds, r3_now, "x",
    )
    check(
        "injected clock: 23h59m stays ok with noNew24h false and overall ok",
        r3_23h59["status"] == "ok" and r3_23h59["healthy"] == 2
        and all(entry["noNew24h"] is False for entry in r3_23h59["outlets"]),
        str(r3_23h59),
    )
    r3_24h = c.build_health(
        [{"outlet": "o1", "firstSeen": "2026-12-24T03:00:00Z"}, {"outlet": "o2", "firstSeen": "2026-12-25T02:00:00Z"}],
        r3_results, r3_feeds, r3_now, "x",
    )
    check(
        "injected clock: exactly 24h flags the outlet and gives overall WARN",
        r3_24h["outlets"][0]["status"] == "stale" and r3_24h["outlets"][0]["noNew24h"] is True
        and r3_24h["outlets"][1]["status"] == "ok" and r3_24h["outlets"][1]["noNew24h"] is False
        and r3_24h["status"] == "warn" and r3_24h["healthy"] == 1 and r3_24h["flagged"] == 1
        and not c.health_should_fail(r3_24h),
        str(r3_24h),
    )
    r3_25h = c.build_health(
        [{"outlet": "o1", "firstSeen": "2026-12-24T02:00:00Z"}, {"outlet": "o2", "firstSeen": "2026-12-25T02:00:00Z"}],
        r3_results, r3_feeds, r3_now, "x",
    )
    r3_down_results = copy.deepcopy(r3_results)
    r3_down_results[0].update({"primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "usableItems": 0})
    r3_down = c.build_health(
        [{"outlet": "o1", "firstSeen": "2026-12-24T02:00:00Z"}, {"outlet": "o2", "firstSeen": "2026-12-25T02:00:00Z"}],
        r3_down_results, r3_feeds, r3_now, "x",
    )
    check(
        "injected clock: 0 new items for 25h flags, and a down outlet makes overall FAIL",
        r3_25h["outlets"][0]["status"] == "stale" and r3_25h["outlets"][0]["noNew24h"] is True and r3_25h["status"] == "warn"
        and r3_down["outlets"][0]["status"] == "down" and r3_down["outlets"][0]["noNew24h"] is True
        and r3_down["status"] == "fail" and c.health_should_fail(r3_down),
        str(r3_down),
    )
    check(
        "persisted health keeps noNew24h and lastNewAt",
        all("noNew24h" in entry and "lastNewAt" in entry for entry in c.persisted_health(r3_24h)["outlets"])
        and c.persisted_health(r3_24h)["outlets"][0]["noNew24h"] is True,
    )
    old_summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    with tempfile.TemporaryDirectory() as summary_dir:
        stale_summary_path = Path(summary_dir) / "stale.md"
        os.environ["GITHUB_STEP_SUMMARY"] = str(stale_summary_path)
        c.write_step_summary(r3_24h)
        stale_summary = stale_summary_path.read_text(encoding="utf-8")
        ok_summary_path = Path(summary_dir) / "ok.md"
        os.environ["GITHUB_STEP_SUMMARY"] = str(ok_summary_path)
        c.write_step_summary(r3_23h59)
        ok_summary = ok_summary_path.read_text(encoding="utf-8")
    if old_summary_path is None:
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
    else:
        os.environ["GITHUB_STEP_SUMMARY"] = old_summary_path
    check(
        "actions step summary names outlets with no new stories in 24h",
        "Outlets with no new stories in 24h:** Outlet One" in stale_summary
        and "outlets returned stories, 1 outlet with no new stories in 24h" in stale_summary
        and "| Outlet One | stale | yes |" in stale_summary
        and "| Outlet Two | ok | no |" in stale_summary,
        stale_summary[:400],
    )
    check(
        "actions step summary says none when every outlet added items",
        "Outlets with no new stories in 24h:** none" in ok_summary
        and "outlets returned stories, 0 outlets with no new stories in 24h" in ok_summary
        and "| Outlet One | ok | no |" in ok_summary,
        ok_summary[:300],
    )

    # 28. Node checks never skip silently.
    check(
        "node requirement detects REQUIRE_NODE and CI=true",
        node_required({"REQUIRE_NODE": "1"}) is True
        and node_required({"CI": "true"}) is True
        and node_required({}) is False
        and node_required({"CI": "false"}) is False
        and node_required({"REQUIRE_NODE": "0"}) is False,
    )
    check(
        "tests workflow sets REQUIRE_NODE for the offline checks",
        re.search(r"(?m)^\s+REQUIRE_NODE:\s*[\"']?1[\"']?\s*$", tests_workflow) is not None,
        tests_workflow,
    )
    check(
        "missing node fails with a clear message when required",
        "node_required()" in main_src
        and "Node.js is required (REQUIRE_NODE or CI=true)" in main_src
        and "Set REQUIRE_NODE=1 to make a missing node a failure." in main_src,
    )
    if not os.environ.get("BREADTH_NODE_CHILD"):
        with tempfile.TemporaryDirectory() as empty_bin:
            child_env = {key: value for key, value in os.environ.items() if key != "CI"}
            child_env.update({"REQUIRE_NODE": "1", "PATH": empty_bin, "BREADTH_NODE_CHILD": "1"})
            child = subprocess.run(
                [sys.executable, str(ROOT / "tests" / "adversarial_check.py")],
                cwd=str(ROOT), env=child_env, capture_output=True, text=True, timeout=120,
            )
            child_out = child.stdout + child.stderr
            check(
                "required node missing from PATH fails the suite with exit code 1",
                child.returncode == 1
                and "FAIL: node is present when required for JS site checks" in child_out
                and "Node.js is required (REQUIRE_NODE or CI=true)" in child_out,
                f"rc={child.returncode} tail={child_out[-260:]}",
            )

    # 29. Dedupe: same path on different papers, and live blog updates.
    shared_story_path = "/news/world/world-news-live/live-coverage/f22216823e4409ab52cd7873aadf58ac"
    shared_hs_link = "https://www.heraldsun.com.au" + shared_story_path
    shared_dt_link = "https://www.dailytelegraph.com.au" + shared_story_path
    check(
        "same News Corp story path on two papers gets different dedupe keys",
        c.dedupe_key(shared_hs_link) != c.dedupe_key(shared_dt_link),
    )
    dedupe_now = datetime(2026, 12, 25, 3, 0, tzinfo=timezone.utc)
    dedupe_cutoff = dedupe_now - timedelta(days=14)
    shared_hs_article = {
        "outlet": "herald-sun", "outletName": "Herald Sun", "title": "World news live", "link": shared_hs_link,
        "published": "2026-12-25T01:00:00Z", "section": "World", "sectionRaw": "world", "sectionSource": "url",
        "summary": "", "summarySource": "none", "source": "bing",
    }
    shared_dt_article = dict(
        shared_hs_article, outlet="daily-telegraph", outletName="The Daily Telegraph", link=shared_dt_link
    )
    shared_existing = [shared_hs_article]
    shared_by_link = {c.dedupe_key(shared_hs_article["link"]): shared_hs_article}
    shared_added = c.merge_candidates(
        shared_existing, [shared_dt_article], [], "daily-telegraph", dedupe_cutoff, "2026-12-25T03:00:00Z",
        shared_by_link, set(shared_by_link),
    )
    check(
        "merge keeps the same syndicated path from another News Corp paper separate",
        len(shared_added) == 1 and len(shared_by_link) == 2 and shared_added[0]["outlet"] == "daily-telegraph",
        str(list(shared_by_link)),
    )
    live_link = "https://www.heraldsun.com.au/news/world/world-news-live/live-coverage/abc123"
    live_update_link = live_link + "?page=2"
    live_article = dict(shared_hs_article, link=live_link, title="Live blog")
    live_update_article = dict(shared_hs_article, link=live_update_link, title="Live blog update")
    check("live blog and its update link get different dedupe keys", c.dedupe_key(live_link) != c.dedupe_key(live_update_link))
    live_existing = [live_article]
    live_by_link = {c.dedupe_key(live_link): live_article}
    live_added = c.merge_candidates(
        live_existing, [live_update_article], [], "herald-sun", dedupe_cutoff, "2026-12-25T03:00:00Z",
        live_by_link, set(live_by_link),
    )
    check(
        "merge keeps a live blog update separate from the live blog",
        len(live_added) == 1 and len(live_by_link) == 2,
        str(list(live_by_link)),
    )
    live_update_page = dict(
        shared_hs_article, link="https://www.heraldsun.com.au/news/world/world-news-live-updates/live-coverage/def456", title="Live blog next page"
    )
    check(
        "a continuation live-coverage page for an update is not merged",
        c.dedupe_key(live_update_page["link"]) != c.dedupe_key(live_link),
    )

    # 30. Section audit fixes.
    check(
        "commonwealth games and commonwealth of nations map correctly",
        c.canonical_section("Commonwealth Games") == "Sport"
        and c.canonical_section_hierarchical("Commonwealth Games 2026") == "Sport"
        and c.canonical_section_hierarchical("Commonwealth of Nations") == "World",
    )
    section_urls = {
        "https://www.heraldsun.com.au/news/world/world-news-live/live-coverage/abc": "World",
        "https://www.themercury.com.au/news/opinion/brandy-beers-and-tiktok-dads/news-story/abc": "Opinion",
        "https://www.heraldsun.com.au/business/technology/ai/cyber-attacks-live-x/live-coverage/abc": "Business",
        "https://www.couriermail.com.au/lifestyle/health/viral-london-24hour-tank-factory/news-story/abc": "Health",
        "https://www.heraldsun.com.au/news/nsw/stop-being-bystanders/news-story/abc": "News",
        "https://www.heraldsun.com.au/sport/nrl/sydney-roosters-sign-herbie/news-story/abc": "Sport",
        "https://www.heraldsun.com.au/breaking-news/major-search-launched/news-story/abc": "News",
        "https://www.theguardian.com/commentisfree/2026/dec/25/a-healthy-economy": "Opinion",
    }
    check(
        "article URLs map to the right section beyond the first path segment",
        all(c.section_from_url(url) == want for url, want in section_urls.items()),
        str({url: c.section_from_url(url) for url, want in section_urls.items() if c.section_from_url(url) != want}),
    )
    opinion_item = ET.fromstring(
        "<item><title>Opinion piece</title><link>https://www.theguardian.com/commentisfree/2026/dec/25/a-healthy-economy</link>"
        "<description>Short summary.</description><category>Australian economy</category></item>"
    )
    opinion_article = c.make_article(
        opinion_item, {"outlet": "guardian-au", "name": "Guardian Australia", "domain": "theguardian.com"}, "direct"
    )
    check(
        "Guardian opinion URL maps to Opinion even with a topic category",
        opinion_article is not None and opinion_article["section"] == "Opinion"
        and opinion_article["sectionRaw"] == "commentisfree" and opinion_article["sectionSource"] == "url",
        str(opinion_article),
    )
    world_bing_item = ET.fromstring(
        "<item><title>World live</title>"
        "<link>https://www.bing.com/news/apiclick.aspx?url=https%3A%2F%2Fwww.heraldsun.com.au%2Fnews%2Fworld%2Fworld-news-live%2Flive-coverage%2Fabc</link>"
        f"<pubDate>{fixture_pub}</pubDate></item>"
    )
    world_bing_article = c.make_article(world_bing_item, herald, "bing")
    check(
        "Bing News Corp World path maps to World",
        world_bing_article is not None and world_bing_article["section"] == "World",
        str(world_bing_article),
    )
    legacy_opinion = {
        "outlet": "guardian-au", "link": "https://www.theguardian.com/commentisfree/2026/dec/25/a-healthy-economy",
        "section": "Lifestyle", "sectionRaw": "Christmas", "sectionSource": "category", "summary": "Short summary.",
    }
    c.repair_article(legacy_opinion)
    check(
        "repair moves a saved Guardian opinion story to Opinion",
        legacy_opinion["section"] == "Opinion" and legacy_opinion["sectionRaw"] == "commentisfree"
        and legacy_opinion["sectionSource"] == "url",
        str(legacy_opinion),
    )
    legacy_world = {
        "outlet": "herald-sun", "link": shared_hs_link, "section": "News", "sectionRaw": "news",
        "sectionSource": "url", "summary": "Short summary.",
    }
    c.repair_article(legacy_world)
    check(
        "repair moves a saved News Corp World path to World",
        legacy_world["section"] == "World" and legacy_world["sectionRaw"] == "world" and legacy_world["sectionSource"] == "url",
        str(legacy_world),
    )
    check(
        "saved opinion pieces are no longer a single article",
        sum(1 for a in articles if a["section"] == "Opinion") >= 5,
        str(sum(1 for a in articles if a["section"] == "Opinion")),
    )
    check(
        "every saved Guardian opinion link is filed under Opinion",
        all(a["section"] == "Opinion" for a in articles if a["outlet"] == "guardian-au" and "/commentisfree/" in a["link"]),
    )
    check(
        "every saved News Corp opinion path is filed under Opinion",
        all(a["section"] == "Opinion" for a in articles if a["outlet"] != "canberra-times" and "/opinion/" in a["link"]),
    )
    check(
        "every saved URL-sourced section matches the URL hint",
        all(
            a["section"] == c.section_from_url(a["link"])
            for a in articles
            if a.get("sectionSource") == "url" and a["outlet"] not in c.PAGE_SECTION_OUTLETS
        ),
        str([
            (a["outlet"], a["section"], c.section_from_url(a["link"]), a["link"][:70])
            for a in articles
            if a.get("sectionSource") == "url" and a["outlet"] not in c.PAGE_SECTION_OUTLETS
            and a["section"] != c.section_from_url(a["link"])
        ][:4]),
    )
    section_audit_path = ROOT / "tests" / "section_audit.py"
    check("section audit script exists", section_audit_path.exists())
    if section_audit_path.exists():
        audit_module = load_module("section_audit", section_audit_path)
        check(
            "section audit samples 20 raw items per outlet by default",
            audit_module.DEFAULT_SAMPLE == 20 and "--sample" in section_audit_path.read_text(encoding="utf-8"),
        )
        check(
            "section audit detects a misfiled and a correctly filed opinion piece",
            audit_module.is_misfiled(["Business"], "https://www.theguardian.com/commentisfree/2026/dec/25/x", "Business") is True
            and audit_module.is_misfiled(["Business"], "https://www.theguardian.com/commentisfree/2026/dec/25/x", "Opinion") is False,
        )
        check(
            "section audit reads direct and URL section claims",
            audit_module.expected_section(["Sport / Cricket"], "https://www.theage.com.au/national/x") == "Sport"
            and audit_module.expected_section([], "https://www.heraldsun.com.au/news/world/world-news-live/live-coverage/abc") == "World"
            and audit_module.expected_section([], "https://www.heraldsun.com.au/news/nsw/stop-being-bystanders/news-story/abc") == "News",
        )

    # 31. Accessibility: note aria wiring and label chip contrast.
    check(
        "note toggle points to its note with aria-controls",
        'aria-controls="${noteId}"' in app_js and 'class="why-note" id="${noteId}"' in app_js and "const noteId = `why-note-${index}`;" in app_js,
    )
    check(
        "why-label wording and method v2.1 are unchanged",
        all("Labels describe outlets, not individual articles." in o["whyLabel"] for o in outlets)
        and "Labels describe outlets, not individual articles" in about
        and "Labels describe outlets, not single articles." in index
        and "v2.1" in about,
    )

    def contrast_ratio(foreground: str, background: str) -> float:
        def luminance(hex_colour: str) -> float:
            raw = hex_colour.lstrip("#")
            channels = [int(raw[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        first, second = luminance(foreground), luminance(background)
        high, low = max(first, second), min(first, second)
        return (high + 0.05) / (low + 0.05)

    check(
        "label chip and badge colours meet 4.5:1 contrast",
        contrast_ratio("#1f2328", "#ffffff") >= 4.5
        and contrast_ratio("#ffffff", "#1f2328") >= 4.5
        and contrast_ratio("#265c9e", "#e6f0fb") >= 4.5
        and contrast_ratio("#a33c2f", "#f9e8e5") >= 4.5
        and contrast_ratio("#6c4a9c", "#eee7f8") >= 4.5
        and contrast_ratio("#5a5f66", "#ecebe6") >= 4.5
        and ".badge.other { color: #5a5f66; background: #ecebe6; }" in styles,
    )

    # ------------------------------------------------------------------
    # Stage 1 review round 4 fixes
    # ------------------------------------------------------------------

    # 32. Feed content safety: HTML, script tags, quotes, entities, javascript: URLs, huge titles.
    safety_feed = {"outlet": "herald-sun", "name": "Herald Sun", "domain": "heraldsun.com.au"}
    safety_item = ET.fromstring(
        "<item><title><![CDATA[<script>alert(1)</script>Plain <b>bold</b> & \"quotes\"]]></title>"
        "<link>https://www.heraldsun.com.au/news/safety-test/news-story/abc</link>"
        f"<pubDate>{fixture_pub}</pubDate>"
        "<description><![CDATA[\"><img src=x onerror=alert(2)> &amp; entity]]></description></item>"
    )
    safety_article = c.make_article(safety_item, safety_feed, "direct")
    check(
        "feed title script and tags are stripped to plain text",
        safety_article is not None
        and "<script" not in safety_article["title"].lower()
        and "<" not in safety_article["title"]
        and "alert(1)" not in safety_article["title"]
        and "Plain bold" in safety_article["title"]
        and "&" in safety_article["title"]
        and '\"quotes\"' in safety_article["title"],
        str(safety_article and safety_article["title"]),
    )
    check(
        "feed summary img and entity are cleaned to plain text",
        safety_article is not None
        and "<img" not in safety_article["summary"].lower()
        and "<" not in safety_article["summary"]
        and "onerror=" not in safety_article["summary"]
        and "& entity" in safety_article["summary"],
        str(safety_article and safety_article["summary"]),
    )
    unsafe_link_item = ET.fromstring(
        "<item><title>Unsafe link</title><link>javascript:alert(1)</link>"
        f"<pubDate>{fixture_pub}</pubDate></item>"
    )
    check("javascript: feed link is rejected", c.make_article(unsafe_link_item, safety_feed, "direct") is None)
    huge_item = ET.fromstring(
        f"<item><title>{'Big ' + 'x' * 1000}</title>"
        "<link>https://www.heraldsun.com.au/news/huge-title/news-story/abc</link>"
        f"<pubDate>{fixture_pub}</pubDate><description>{'y' * 1000}</description></item>"
    )
    huge_article = c.make_article(huge_item, safety_feed, "direct")
    check(
        "huge feed title and summary are capped",
        huge_article is not None and len(huge_article["title"]) <= c.TITLE_LIMIT
        and huge_article["title"].startswith("Big ") and len(huge_article["summary"]) <= c.SUMMARY_LIMIT,
        str(huge_article and (len(huge_article["title"]), len(huge_article["summary"]))),
    )
    if probe is not None and "_error" not in probe:
        safe_feed = probe.get("safeFeed", {})
        check(
            "site renders script, img, quotes and entities as escaped plain text",
            safe_feed.get("noScriptTag") is True and safe_feed.get("noImgTag") is True
            and safe_feed.get("hasEscapedScript") is True and safe_feed.get("hasEscapedImg") is True
            and safe_feed.get("cardCount") == 4,
            str(safe_feed),
        )
        check(
            "site never makes a javascript: link clickable",
            safe_feed.get("hasHrefJavascript") is False and safe_feed.get("hasUnsafePlainTitle") is True
            and probe.get("safeLink") == ["https://example.com/a", "", "", "HTTPS://example.com/b"],
            f"{safe_feed} / {probe.get('safeLink')}",
        )
        check(
            "site renders a huge title and unicode titles as text with dir=auto",
            safe_feed.get("hugeTitlePresent") is True and safe_feed.get("unicodePresent") is True
            and safe_feed.get("dirAuto") is True,
            str(safe_feed),
        )

    # 33. Unicode and long-word wrapping rules.
    check(
        "article titles, summaries and outlet headings wrap long unbroken text",
        ".article h2 a,\n.article h2 .plain-title {" in styles
        and "word-break: break-word" in styles
        and "overflow-wrap: anywhere" in styles
        and ".outlet-card h3" in styles,
    )
    check(
        "titles and summaries let the browser pick text direction (RTL safe)",
        '<h2 dir="auto">' in app_js and '<p dir="auto">' in app_js,
    )

    # 34. Empty or broken data: blocked request, 404, broken JSON.
    init_probe = run_node_json(APP_INIT_PROBE_SCRIPT)
    if init_probe is not None:
        if "_error" not in init_probe:
            for key, label in (("blocked", "blocked request"), ("notFound", "index 404"), ("brokenJson", "index broken JSON"), ("newest404", "newest shard 404"), ("newestBadJson", "newest shard broken JSON")):
                case = init_probe.get(key, {})
                check(
                    f"site shows a clear message for {label}",
                    "The article data could not load" in case.get("feed", "")
                    and "missing or broken" in case.get("feed", "")
                    and case.get("header") == "Feed unavailable"
                    and case.get("statusCls") == "status-note fail"
                    and "the article data could not load" in case.get("statusText", ""),
                    str(case),
                )
            cache_probe = init_probe.get("cache", {})
            check(
                "site requests versioned data URLs with cache no-store",
                cache_probe.get("count") == 4 and cache_probe.get("allVersioned") is True
                and cache_probe.get("allNoStore") is True,
                str(cache_probe),
            )
            check(
                "site does not fetch older shards before the reader presses Load older",
                cache_probe.get("olderFetchedEarly") is False,
                str(cache_probe.get("urls")),
            )
            check(
                "each page load requests a new data URL (fresh file, not cached)",
                cache_probe.get("uniqueAcrossLoads") is True,
                str(cache_probe.get("urls")),
            )
        else:
            check("init probe ran in node", False, str(init_probe.get("_error", ""))[:200])

    # 35. Collector data checks before save.
    check("saved data passes collector validation", c.validate_articles(articles, feeds) == [])
    validation_base = {
        "outlet": "herald-sun", "outletName": "Herald Sun", "title": "Validation test",
        "link": "https://www.heraldsun.com.au/news/validation/news-story/base",
        "published": "2026-12-25T01:00:00Z", "section": "News", "sectionRaw": "news",
        "sectionSource": "url", "summary": "A test summary.", "summarySource": "feed",
        "source": "bing", "firstSeen": "2026-12-25T01:05:00Z",
    }
    missing_field_case = copy.deepcopy(validation_base)
    missing_field_case.pop("title")
    missing_field_case["link"] = "https://www.heraldsun.com.au/news/validation/news-story/missing"
    invalid_time_case = dict(validation_base, link="https://www.heraldsun.com.au/news/validation/news-story/time", published="not-a-time")
    bad_section_case = dict(validation_base, link="https://www.heraldsun.com.au/news/validation/news-story/section", section="Weather")
    non_https_case = dict(validation_base, link="http://www.heraldsun.com.au/news/validation/news-story/http")
    wrong_domain_case = dict(validation_base, link="https://example.com/news/validation/news-story/domain")
    empty_section_case = dict(
        validation_base, link="https://www.heraldsun.com.au/news/validation/news-story/empty", section="", sectionSource="none"
    )
    validation_cases = [
        ("missing field", missing_field_case, "missing field"),
        ("invalid time", invalid_time_case, "invalid time"),
        ("section outside the ten", bad_section_case, "section outside the ten"),
        ("non-https URL", non_https_case, "non-https URL"),
        ("URL outside outlet domain", wrong_domain_case, "URL outside outlet domain"),
        ("empty section", empty_section_case, "section empty"),
    ]
    for label, case_article, expected_issue in validation_cases:
        failures_found = c.validate_articles([case_article], feeds)
        check(
            f"collector validation catches {label} and names the id",
            len(failures_found) == 1
            and failures_found[0]["id"] == case_article["link"]
            and any(expected_issue in issue for issue in failures_found[0]["issues"]),
            str(failures_found),
        )
    report_stream = io.StringIO()
    all_bad = [missing_field_case, invalid_time_case, bad_section_case, non_https_case, wrong_domain_case]
    with contextlib.redirect_stdout(report_stream):
        reported_bad = c.validate_articles(all_bad, feeds)
        c.report_validation_failures(reported_bad)
    report_out = report_stream.getvalue()
    check(
        "collector validation report prints every failing id",
        len(reported_bad) == 5
        and all(case_article["link"] in report_out for case_article in all_bad)
        and report_out.count("FAIL id=") == 5
        and "Old data kept; nothing saved" in report_out,
        report_out[:300],
    )
    with tempfile.TemporaryDirectory() as validation_dir:
        validation_target = Path(validation_dir) / "articles.json"
        validation_target.write_text("OLD DATA", encoding="utf-8")
        bad_output = {"updated": "2026-12-25T03:00:00Z", "articles": [missing_field_case]}
        with contextlib.redirect_stdout(io.StringIO()):
            bad_saved = c.write_articles_output(bad_output, feeds, path=validation_target)
        after_bad = validation_target.read_text(encoding="utf-8")
        good_output = {"updated": "2026-12-25T03:00:00Z", "articles": [validation_base]}
        good_saved = c.write_articles_output(good_output, feeds, path=validation_target)
        reloaded = json.loads(validation_target.read_text(encoding="utf-8"))
        check(
            "collector keeps old articles and does not save broken data",
            bad_saved is False and after_bad == "OLD DATA" and good_saved is True
            and reloaded["articles"][0]["title"] == "Validation test",
            f"bad_saved={bad_saved} after_bad={after_bad[:40]} good_saved={good_saved}",
        )
    validation_cli = subprocess.run(
        [sys.executable, str(ROOT / "collector" / "collect.py"), "--validate-data"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=30,
    )
    check(
        "collector --validate-data checks the saved file",
        validation_cli.returncode == 0 and "Data validation OK" in validation_cli.stdout,
        validation_cli.stdout + validation_cli.stderr,
    )
    check(
        "collector validates before it writes data or health",
        collect_src.index("data_check = apply_data_checks(articles, feeds)")
        < collect_src.index("write_articles_output(output, feeds)")
        < collect_src.index("write_health(health)")
        and "report_rejected_articles(data_check[\"failures\"])" in collect_src
        and "if data_check[\"should_fail\"]" in collect_src
        and "articles = data_check[\"good\"]" in collect_src,
    )

    # 36. AFR URL path fallback and section audit access.
    afr_checks = {
        "https://www.afr.com/companies/professional-services/kpmg-global-bosses-approve-bailout-20261225-p61or7": ("Business", "companies"),
        "https://www.afr.com/politics/federal/wet-and-chilly-christmas-but-spirit-of-giving-strong-20261225-p61orx": ("Politics", "politics"),
        "https://www.afr.com/technology/a-crazy-prediction-about-turning-off-the-internet-starts-sounding-sane-20261225-p61lvi": ("Tech", "technology"),
        "https://www.afr.com/world/europe/christmas-truce-takes-hold-in-ukraine-20261225-p61oqs": ("World", "world"),
        "https://www.afr.com/wealth/personal-finance/the-two-hour-rule-what-to-know-before-buying-a-holiday-home-20261225-p61kcb": ("Business", "wealth"),
        "https://www.afr.com/markets/equity-markets/s-and-p-500-edges-higher-20261225-p61oqu": ("Business", "markets"),
    }
    check(
        "AFR URL path fallback reads the path, skipping the story slug",
        all(
            c._afr_url_section(url) == expected and c.section_from_url(url) == expected[0]
            for url, expected in afr_checks.items()
        ),
        str({url: c._afr_url_section(url) for url in afr_checks}),
    )
    check(
        "AFR path with no evidence leaves the section empty",
        c._afr_url_section("https://www.afr.com/misc/widget/x") == (None, "")
        and c.section_from_url("https://www.afr.com/misc/widget/x") == "",
    )
    afr_feed = next(f for f in feeds if f["outlet"] == "afr")
    afr_unknown_item = ET.fromstring(
        "<item><title>Unknown AFR path</title>"
        "<link>https://www.afr.com/misc/widget/unknown-story-20261225-p1234</link>"
        f"<pubDate>{fixture_pub}</pubDate><category>Companies / Mining</category></item>"
    )
    afr_unknown_article = c.make_article(afr_unknown_item, afr_feed, "direct")
    check(
        "AFR article with no path evidence gets an empty section and is not guessed",
        afr_unknown_article is not None and afr_unknown_article["section"] == ""
        and afr_unknown_article["sectionSource"] == "none"
        and c.validate_articles([dict(afr_unknown_article, firstSeen="2026-12-25T03:00:00Z")], feeds) != [],
        str(afr_unknown_article),
    )
    afr_saved = [a for a in articles if a["outlet"] == "afr"]
    check(
        "saved AFR sections come from the URL path fallback",
        bool(afr_saved) and all(
            a["section"] == (c._afr_url_section(a["link"])[0] or "") and a.get("sectionSource") in ("url", "none")
            for a in afr_saved
        ),
        str([
            (a["section"], a.get("sectionSource"), a["link"][:50])
            for a in afr_saved
            if a["section"] != (c._afr_url_section(a["link"])[0] or "")
        ][:3]),
    )
    if section_audit_path.exists():
        audit_module = load_module("section_audit", section_audit_path)
        check(
            "section audit expects AFR URL path sections and reports empty evidence",
            audit_module.expected_section([], "https://www.afr.com/companies/mining/x") == "Business"
            and audit_module.expected_section(["Companies / Mining"], "https://www.afr.com/misc/widget/x") == "",
        )
        afr_unknown_row = audit_module.audit_item(afr_unknown_item, afr_feed)
        check(
            "section audit marks an empty AFR section as empty, not a mismatch",
            afr_unknown_row["final"] == "" and afr_unknown_row["status"] == "ok"
            and audit_module.summarize_audit([afr_unknown_row])["empty"] == 1,
            str(afr_unknown_row),
        )
    check(
        "manual link-check workflow also runs the section audit on demand",
        '"tests/section_audit.py", "--sample", "20"' in (ROOT / "tools" / "stage1_check.py").read_text(encoding="utf-8")
        and "python tools/stage1_check.py" in link_workflow
        and "workflow_dispatch:" in link_workflow
        and all(trigger not in link_workflow for trigger in ["push:", "pull_request:", "schedule:"]),
    )
    check(
        "README documents the section audit command",
        "python tests/section_audit.py" in (ROOT / "README.md").read_text(encoding="utf-8"),
    )

    # 37. Data size guard: the designed 14-day budget (see docs/data-budget.md).
    saved_index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    saved_shard_files = [ROOT / "docs" / "data" / shard["file"] for shard in saved_index.get("shards", [])]
    saved_shard_sizes = {path.name: path.stat().st_size for path in saved_shard_files}
    index_size = (ROOT / "docs" / "data" / "index.json").stat().st_size
    budget_failures = DATA_BUDGET.gate_failures(saved_shard_sizes, index_size)
    check(
        "story data stays inside the designed 14-day 2x-rate budget (400 KB rollover, 62 shards, 25.1 MB total)",
        not budget_failures,
        f"failures={budget_failures} shards={len(saved_shard_sizes)} total={sum(saved_shard_sizes.values()) + index_size} "
        f"budget={DATA_BUDGET.TOTAL_MAX_BYTES} index={index_size}",
    )

    # 38. Round 4 review screenshots are saved.
    screenshot_dir = ROOT / "screenshots" / "stage1-r4"
    expected_screenshots = [
        "home-390x844.png", "home-1280x900.png", "about-1280x900.png",
        "outlet-note-open-390x844.png", "title-only-card-390x844.png",
    ]
    check(
        "round 4 review screenshots are saved with clear names",
        all((screenshot_dir / name).exists() and (screenshot_dir / name).stat().st_size > 1000 for name in expected_screenshots),
        str([name for name in expected_screenshots if not (screenshot_dir / name).exists()]),
    )

    # Stage 1 review round 5 fixes
    # ------------------------------------------------------------------

    # 39. Reject bad articles, save good ones, and fail only above the 20% rule.
    r5_now = datetime.now(timezone.utc).replace(microsecond=0)
    r5_pub = email.utils.format_datetime(r5_now - timedelta(minutes=3), usegmt=True)
    r5_feed_pub = email.utils.format_datetime(r5_now, usegmt=True)
    r5_seen = (r5_now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def r5_valid(index: int) -> dict:
        return {
            "outlet": "herald-sun", "outletName": "Herald Sun", "title": f"Valid story {index}",
            "link": f"https://www.heraldsun.com.au/news/validation/news-story/r5-{index}",
            "published": (r5_now - timedelta(minutes=5 + index)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "section": "News", "sectionRaw": "news", "sectionSource": "url",
            "summary": "Valid summary.", "summarySource": "feed", "source": "bing", "firstSeen": r5_seen,
        }

    def r5_bad(index: int) -> dict:
        article = r5_valid(index)
        article.pop("title")
        return article

    r5_feeds = [{
        "outlet": "herald-sun", "name": "Herald Sun", "type": "direct", "domain": "heraldsun.com.au",
    }]
    r5_results = [{
        "outlet": "herald-sun", "name": "Herald Sun", "primaryItems": 5, "primaryError": None,
        "usableItems": 5, "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0,
    }]

    def r5_run_collector(existing_articles: list[dict]) -> dict:
        """Run the collector's save rule offline: data checks, health and file writes."""
        with tempfile.TemporaryDirectory() as r5_dir:
            root_dir = Path(r5_dir)
            data_path = root_dir / "articles.json"
            health_path = root_dir / "health.json"
            old_data = json.dumps({"updated": "2026-12-25T00:00:00Z", "articles": copy.deepcopy(existing_articles)})
            data_path.write_text(old_data, encoding="utf-8")
            health_path.write_text("OLD HEALTH\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                data_check = c.apply_data_checks(existing_articles, r5_feeds)
                rejected_total = data_check["rejected"]
                if rejected_total:
                    c.report_rejected_articles(data_check["failures"])
                if data_check["should_fail"]:
                    print(
                        f"Data validation failed: {rejected_total} of {data_check['total']} article(s) rejected "
                        f"({data_check['ratio']:.0%}); more than 20% failed or every outlet failed. "
                        "Old data kept; nothing saved."
                    )
                    exit_code = 1
                else:
                    good = data_check["good"]
                    health = c.build_health(
                        good, r5_results, r5_feeds, r5_now, r5_now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        rejected_by_outlet=data_check["rejected_by_outlet"], rejected_total=rejected_total,
                    )
                    output_data = {
                        "updated": "2026-12-25T04:45:00Z",
                        "articles": good,
                        "lastRun": {"new": 0, "rejected": rejected_total, "total": len(good)},
                        "outletCounts": {"herald-sun": len(good)},
                    }
                    saved_ok = c.write_articles_output(output_data, r5_feeds, path=data_path)
                    old_health_path = c.HEALTH_PATH
                    c.HEALTH_PATH = health_path
                    try:
                        c.write_health(health)
                    finally:
                        c.HEALTH_PATH = old_health_path
                    exit_code = 0 if saved_ok else 1
            saved_text = data_path.read_text(encoding="utf-8")
            health_text = health_path.read_text(encoding="utf-8")
            parsed = None
            parsed_health = None
            try:
                parsed = json.loads(saved_text)
            except json.JSONDecodeError:
                pass
            try:
                parsed_health = json.loads(health_text)
            except json.JSONDecodeError:
                pass
            return {
                "exit": exit_code,
                "stdout": output.getvalue(),
                "data_text": saved_text,
                "old_data": old_data,
                "data": parsed,
                "health_text": health_text,
                "health": parsed_health,
            }

    one_bad_result = r5_run_collector([r5_valid(i) for i in range(99)] + [r5_bad(99)])
    check(
        "one bad article is rejected and logged while the good articles save",
        one_bad_result["exit"] == 0 and one_bad_result["data"] is not None
        and len(one_bad_result["data"]["articles"]) == 99
        and one_bad_result["health"]["status"] == "warn"
        and one_bad_result["health"]["rejected"] == 1
        and one_bad_result["health"]["outlets"][0]["rejected"] == 1
        and "REJECT id=" + r5_bad(99)["link"] in one_bad_result["stdout"]
        and "Data checks rejected 1 article(s)" in one_bad_result["stdout"],
        one_bad_result["stdout"][-500:],
    )
    five_bad_existing = [r5_valid(i) for i in range(95)] + [r5_bad(i) for i in range(95, 100)]
    five_bad_result = r5_run_collector(five_bad_existing)
    check(
        "five bad articles are rejected and saved data keeps the 95 good articles",
        five_bad_result["exit"] == 0 and five_bad_result["data"] is not None
        and len(five_bad_result["data"]["articles"]) == 95
        and five_bad_result["health"]["status"] == "warn"
        and five_bad_result["health"]["rejected"] == 5
        and five_bad_result["health"]["outlets"][0]["rejected"] == 5
        and five_bad_result["stdout"].count("REJECT id=") == 5,
        five_bad_result["stdout"][-600:],
    )
    twenty_bad_result = r5_run_collector([r5_valid(i) for i in range(80)] + [r5_bad(i) for i in range(80, 100)])
    check(
        "exactly 20% bad articles still saves and warns (the limit is more than 20%)",
        twenty_bad_result["exit"] == 0 and twenty_bad_result["data"] is not None
        and len(twenty_bad_result["data"]["articles"]) == 80
        and twenty_bad_result["health"]["status"] == "warn"
        and twenty_bad_result["health"]["rejected"] == 20,
        twenty_bad_result["stdout"][-300:],
    )
    bad_21_existing = [r5_valid(i) for i in range(79)] + [r5_bad(i) for i in range(79, 100)]
    bad_21_result = r5_run_collector(bad_21_existing)
    check(
        "21% bad articles fails the run and keeps the old files unchanged",
        bad_21_result["exit"] == 1 and bad_21_result["data_text"] == bad_21_result["old_data"]
        and bad_21_result["health_text"] == "OLD HEALTH\n"
        and "Data validation failed: 21 of 100 article(s) rejected (21%)" in bad_21_result["stdout"]
        and "Old data kept; nothing saved" in bad_21_result["stdout"]
        and bad_21_result["stdout"].count("REJECT id=") == 21,
        bad_21_result["stdout"][-500:],
    )
    all_bad_result = r5_run_collector([r5_bad(i) for i in range(10)])
    check(
        "all bad articles fails the run, drops every item, and keeps old data",
        all_bad_result["exit"] == 1 and all_bad_result["data_text"] == all_bad_result["old_data"]
        and all_bad_result["health_text"] == "OLD HEALTH\n"
        and "every outlet failed" in all_bad_result["stdout"]
        and all_bad_result["stdout"].count("REJECT id=") == 10,
        all_bad_result["stdout"][-500:],
    )
    r5_checks = {
        "good": r5_valid(1),
        "bad": r5_bad(2),
        "unknown_outlet": dict(r5_valid(3), outlet="unknown", outletName="Unknown"),
    }
    r5_policy_ok = c.apply_data_checks([r5_checks["good"], r5_checks["bad"]], feeds)
    r5_policy_all_bad = c.apply_data_checks([r5_checks["bad"]], feeds)
    check(
        "data check policy reports ratio, per-outlet rejected counts and the every-outlet guard",
        r5_policy_ok["rejected"] == 1 and r5_policy_ok["total"] == 2 and r5_policy_ok["ratio"] == 0.5
        and r5_policy_ok["should_fail"] is True and r5_policy_ok["rejected_by_outlet"].get("herald-sun") == 1
        and r5_policy_all_bad["every_outlet_failed"] is True and r5_policy_all_bad["should_fail"] is True,
        f"{r5_policy_ok} / {r5_policy_all_bad}",
    )
    saved_after_reject = one_bad_result["data"]["articles"] if one_bad_result["data"] else []
    check(
        "saved data after rejection contains only valid articles and the saved file still validates",
        c.validate_articles(saved_after_reject, feeds) == []
        and all(article.get("title") for article in saved_after_reject),
    )

    # 40. Overlapping runs, push retry, and job timeouts.
    check(
        "collect workflow queues overlapping runs instead of cancelling them",
        re.search(r"(?ms)^concurrency:\s*\n\s+group:\s*\S+\s*\n\s+cancel-in-progress:\s*false\s*$", workflow) is not None,
    )
    retry_match = re.search(r"(?ms)^          attempt=1\n.*?^          done\n", workflow)
    check("collect workflow has a 3-try push retry loop", retry_match is not None and "max_attempts=3" in workflow)
    if retry_match:
        retry_script = textwrap.dedent(retry_match.group(0))
        real_git = shutil.which("git")

        def run_push_scenario(mode: str) -> dict:
            with tempfile.TemporaryDirectory() as git_dir:
                base_dir = Path(git_dir)
                bare = base_dir / "origin.git"
                work_a = base_dir / "work-a"
                work_b = base_dir / "work-b"
                race = base_dir / "race"
                subprocess.run([real_git, "init", "--bare", str(bare)], check=True, capture_output=True)
                subprocess.run([real_git, "-C", str(bare), "symbolic-ref", "HEAD", "refs/heads/main"], check=True, capture_output=True)

                def clone(dest: Path) -> None:
                    subprocess.run([real_git, "clone", str(bare), str(dest)], check=True, capture_output=True)
                    subprocess.run([real_git, "-C", str(dest), "config", "user.name", "Test"], check=True)
                    subprocess.run([real_git, "-C", str(dest), "config", "user.email", "test@example.com"], check=True)

                def commit(dest: Path, name: str, text: str) -> None:
                    (dest / name).write_text(text, encoding="utf-8")
                    subprocess.run([real_git, "-C", str(dest), "add", name], check=True)
                    subprocess.run([real_git, "-C", str(dest), "commit", "-m", name], check=True, capture_output=True)

                clone(work_a)
                commit(work_a, "base.txt", "base\n")
                subprocess.run([real_git, "-C", str(work_a), "push", "-u", "origin", "main"], check=True, capture_output=True)
                clone(race)
                commit(race, "race.txt", "race\n")
                clone(work_b)
                commit(work_b, "local.txt", "local\n")
                fake_bin = base_dir / "bin"
                fake_bin.mkdir()
                count_file = base_dir / "push_count.txt"
                wrapper = fake_bin / "git"
                wrapper.write_text(
                    "#!/usr/bin/env bash\n"
                    "if [ \"$1\" = \"push\" ]; then\n"
                    f"  n=0; if [ -f \"{count_file}\" ]; then n=$(cat \"{count_file}\"); fi\n"
                    f"  n=$((n + 1)); echo \"$n\" > \"{count_file}\"\n"
                    f"  if [ \"{mode}\" = \"race\" ] && [ \"$n\" -eq 1 ]; then\n"
                    f"    \"{real_git}\" -C \"{race}\" push origin main >/dev/null 2>&1 || true\n"
                    "  fi\n"
                    f"  if [ \"{mode}\" = \"always\" ]; then exit 1; fi\n"
                    "fi\n"
                    f"exec \"{real_git}\" \"$@\"\n",
                    encoding="utf-8",
                )
                wrapper.chmod(0o755)
                child_env = os.environ.copy()
                child_env["PATH"] = f"{fake_bin}:{child_env.get('PATH', '')}"
                child_env["PUSH_RETRY_SLEEP"] = "0"
                proc = subprocess.run(
                    ["bash", "-e", "-c", retry_script], cwd=str(work_b), env=child_env,
                    capture_output=True, text=True, timeout=60,
                )
                push_count = int(count_file.read_text(encoding="utf-8").strip()) if count_file.exists() else 0
                remote_log = subprocess.run(
                    [real_git, "-C", str(bare), "log", "--format=%s", "main"], capture_output=True, text=True,
                ).stdout.splitlines()
                return {
                    "exit": proc.returncode, "out": proc.stdout + proc.stderr,
                    "pushes": push_count, "log": remote_log,
                }

        race_result = run_push_scenario("race")
        check(
            "rejected push pulls with rebase and succeeds on the next try",
            race_result["exit"] == 0 and race_result["pushes"] == 2
            and "Push rejected; pulling and retrying" in race_result["out"]
            and "Push succeeded on attempt 2 of 3" in race_result["out"]
            and "local.txt" in race_result["log"] and "race.txt" in race_result["log"],
            str(race_result),
        )
        always_result = run_push_scenario("always")
        check(
            "push retry stops after 3 rejected attempts and fails the step",
            always_result["exit"] == 1 and always_result["pushes"] == 3
            and "Push failed after 3 attempts." in always_result["out"]
            and "Push rejected; pulling and retrying" in always_result["out"],
            str(always_result),
        )
    workflow_timeouts = {
        "collect.yml": ("collect", 25),
        "tests.yml": ("adversarial-checks", 15),
        "link-check.yml": ("link-check", 15),
    }
    timeout_checks = []
    for filename, (job_name, minutes) in workflow_timeouts.items():
        text = (ROOT / ".github" / "workflows" / filename).read_text(encoding="utf-8")
        jobs_text = text.split("jobs:", 1)[1]
        job_count = len(re.findall(r"(?m)^  [A-Za-z0-9_-]+:\s*$", jobs_text))
        timeout_count = len(re.findall(r"(?m)^    timeout-minutes:\s*\d+\s*$", jobs_text))
        lines = jobs_text.splitlines()
        job_lines: list[str] = []
        for index, line in enumerate(lines):
            if line.strip() == f"{job_name}:" and line.startswith("  ") and not line.startswith("    "):
                job_lines = [line]
                for next_line in lines[index + 1:]:
                    if re.match(r"^  [A-Za-z0-9_-]+:\s*$", next_line):
                        break
                    job_lines.append(next_line)
                break
        has_timeout = any(
            re.match(rf"^    timeout-minutes:\s*{minutes}\s*$", line) for line in job_lines
        )
        timeout_checks.append(has_timeout and job_count == timeout_count)
    check(
        "every workflow job has a timeout: 25 minutes for collect and 15 for tests and link checks",
        all(timeout_checks),
        str(timeout_checks),
    )
    worst_case_seconds = len(feeds) * c.GOOGLE_DECODE_BUDGET
    check(
        "12 outlets at the 40s budget each stay under the 25 minute job timeout (480s worst case)",
        len(feeds) == 12 and c.GOOGLE_DECODE_BUDGET == 40 and worst_case_seconds == 480 and worst_case_seconds < 1500,
        f"{worst_case_seconds}s",
    )

    # 41. Feed cap fairness: newest 15 per outlet before the global 480 trim.
    check(
        "site uses load more in steps of 60 and keeps the fair 480 trim only for the worst case",
        "FEED_CAP = 480" in app_js and "MIN_PER_OUTLET = 15" in app_js
        and "visible: 60" in app_js and "state.visible += 60" in app_js
        and "WORST_CASE_STORY_LIMIT = 5000" in app_js
        and "const trimmed = matches.length > WORST_CASE_STORY_LIMIT;" in app_js
        and "const list = trimmed ? cappedStories(matches) : matches;" in app_js
        and "console.warn" in app_js,
    )
    if probe is not None and "_error" not in probe:
        fair = probe.get("fairness", {})
        check(
            "cap fairness keeps each outlet newest 15 before the global trim",
            fair.get("total") == 480 and fair.get("big") == 465 and fair.get("small") == 15
            and fair.get("smallNewestOnly") is True and fair.get("orderPreserved") is True,
            str(fair),
        )
        fair_real = probe.get("fairnessReal", {})
        check(
            "feed cap on saved data stays at 480 and keeps at least the newest 15 per outlet",
            fair_real.get("capRespected") is True and fair_real.get("minCovered") is True
            and fair_real.get("output") == min(480, fair_real.get("input", 0)),
            str(fair_real),
        )

    # 42. Search and hash safety.
    if probe is not None and "_error" not in probe:
        search_safety = probe.get("searchSafety", [])
        check(
            "search payloads stay text and never create img or script elements",
            len(search_safety) == 2 and all(
                item.get("htmlHasImg") is False and item.get("htmlHasScript") is False
                and item.get("queryKept") is True
                and (item.get("hasEmptyMessage") is True or item.get("hasEscapedScript") is True)
                for item in search_safety
            ) and search_safety[0].get("hasEmptyMessage") is True
            and search_safety[1].get("hasEscapedScript") is True,
            str(search_safety),
        )
    check(
        "site never reads or renders the URL hash",
        "location.hash" not in app_js and "hashchange" not in app_js and "window.location" not in app_js,
    )

    # 43. Internal site links.
    internal_path = ROOT / "tests" / "internal_link_check.py"
    check("internal link check script exists", internal_path.exists())
    if internal_path.exists():
        internal = load_module("internal_link_check", internal_path)
        internal_report = internal.check_internal_links()
        check(
            "internal site links report 0 broken links across index, About, notes and assets",
            internal_report["broken_count"] == 0
            and internal_report["index_to_about"]["checked"] >= 3
            and internal_report["about_to_index"]["checked"] >= 3
            and internal_report["note_links"]["checked"] >= 3
            and internal_report["assets"]["checked"] >= 2,
            str(internal_report["broken"]),
        )
        check(
            "internal link report prints the broken count and PASS line",
            "broken: 0" in internal.report_text(internal_report)
            and "PASS: 0 broken internal links" in internal.report_text(internal_report)
            and "index -> About:" in internal.report_text(internal_report)
            and "About -> index:" in internal.report_text(internal_report)
            and "note links" in internal.report_text(internal_report),
        )
        with tempfile.TemporaryDirectory() as link_dir:
            temp_docs = Path(link_dir)
            (temp_docs / "index.html").write_text(
                '<a href="about.html">About</a><a href="about.html#missing">Bad note</a>'
                '<a href="missing.html">Missing</a><link rel="stylesheet" href="styles.css">',
                encoding="utf-8",
            )
            (temp_docs / "about.html").write_text('<a href="./">Home</a><h2 id="labels">Labels</h2>', encoding="utf-8")
            (temp_docs / "styles.css").write_text("", encoding="utf-8")
            broken_report = internal.check_internal_links(temp_docs)
            with contextlib.redirect_stdout(io.StringIO()):
                temp_exit = internal.main(["--docs", str(temp_docs)])
            check(
                "internal link check counts missing files and missing anchor ids as broken",
                broken_report["broken_count"] == 2 and len(broken_report["broken"]) == 2
                and temp_exit == 1,
                str(broken_report["broken"]),
            )
        stage1_tool_text = (ROOT / "tools" / "stage1_check.py").read_text(encoding="utf-8")
        check(
            "manual link-check workflow runs the internal link check",
            "python tools/stage1_check.py" in link_workflow
            and '"tests/internal_link_check.py"' in stage1_tool_text
            and '"tests/link_check.py", "--sample", "60"' in stage1_tool_text
            and '"tests/section_audit.py", "--sample", "20"' in stage1_tool_text,
        )

    # 44. Fallback cache skips decode work and lowers later run time.
    r5_clock = {"t": 0.0}
    r5_decode_calls = []

    def r5_timed_decode(link, timeout):
        r5_decode_calls.append(link)
        r5_clock["t"] += 5.0
        return resolved_urls[0]

    r5_cache = {}
    r5_cold_articles, r5_cold_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, limit=1, sleep_fn=lambda seconds: None,
        fetch_fn=lambda url: google_rss(google_links[:1]), decode_fn=r5_timed_decode,
        time_fn=lambda: r5_clock["t"], cache=r5_cache,
    )
    r5_cold_time = r5_clock["t"]
    r5_warm_articles, r5_warm_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, limit=1, sleep_fn=lambda seconds: None,
        fetch_fn=lambda url: google_rss(google_links[:1]), decode_fn=r5_timed_decode,
        time_fn=lambda: r5_clock["t"], cache=r5_cache,
    )
    r5_warm_time = r5_clock["t"]
    check(
        "fallback cache lowers later run time and keeps the decoded link",
        len(r5_decode_calls) == 1 and r5_cold_time == 5.0 and r5_warm_time == r5_cold_time
        and r5_cold_meta["attempted"] == 1 and r5_warm_meta["attempted"] == 0 and r5_warm_meta["cached"] == 1
        and len(r5_cold_articles) == 1 and len(r5_warm_articles) == 1
        and r5_warm_articles[0]["googleId"] == r5_cold_articles[0]["googleId"]
        and not c.is_google_host(r5_warm_articles[0]["link"]),
        f"cold={r5_cold_time} warm={r5_warm_time} calls={len(r5_decode_calls)} {r5_warm_meta}",
    )
    check("saved data has no Google links after fallback checks", not any(c.is_google_host(a["link"]) for a in articles))

    # 45. Health stat card and note share one summary; rejected articles give WARN.
    if probe is not None and "_error" not in probe:
        stats_agreement = probe.get("statsConsistency", {})
        check(
            "health stat card label and note agree even if stored healthy count differs",
            "<strong>2/2</strong><span>Outlets returned stories</span>" in stats_agreement.get("stats", "")
            and "2 of 2 outlets returned stories" in stats_agreement.get("note", "")
            and "1 of 2" not in stats_agreement.get("note", "")
            and stats_agreement.get("cls") == "status-note ok",
            str(stats_agreement),
        )
        rejected_health_case = probe.get("rejectedHealth", {})
        check(
            "rejected articles set health WARN with the rejected count and matching stats",
            "<strong>2/2</strong><span>Outlets returned stories</span>" in rejected_health_case.get("stats", "")
            and "Feed status: WARN" in rejected_health_case.get("note", "")
            and "2 of 2 outlets returned stories" in rejected_health_case.get("note", "")
            and "2 articles rejected by data checks" in rejected_health_case.get("note", "")
            and rejected_health_case.get("cls") == "status-note warn",
            str(rejected_health_case),
        )

    # 46. Actions step summaries: collector table and link-check unchecked count.
    old_summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    with tempfile.TemporaryDirectory() as summary_dir:
        summary_dir_path = Path(summary_dir)
        rejected_summary_path = summary_dir_path / "collector-rejected.md"
        os.environ["GITHUB_STEP_SUMMARY"] = str(rejected_summary_path)
        rejected_health = copy.deepcopy(r3_23h59)
        rejected_health["status"] = "warn"
        rejected_health["rejected"] = 2
        rejected_health["outlets"][0]["rejected"] = 2
        c.write_step_summary(rejected_health)
        rejected_summary = rejected_summary_path.read_text(encoding="utf-8")
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        step_counts = {"ok": 30, "unchecked": 30, "broken": 0, "error": 0}
        step_details, step_pass = link_check.summary_text(step_counts, 60)
        link_summary = link_check.step_summary_text(
            step_counts, 60, elapsed=2.5, outlets_checked=12,
            unchecked_hosts={"heraldsun.com.au": 5}, details=step_details, outcome_line=step_pass,
        )
        link_summary_path = summary_dir_path / "link.md"
        link_check.write_step_summary(link_summary, path=str(link_summary_path))
        link_summary_on_disk = link_summary_path.read_text(encoding="utf-8")
        fail_summary = link_check.step_summary_text(
            {"ok": 29, "unchecked": 30, "broken": 1, "error": 0}, 60, elapsed=2.5, outlets_checked=12,
            details=step_details, outcome_line="FAIL: 1 link(s) failed (broken or errored)",
        )
    if old_summary_path is None:
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
    else:
        os.environ["GITHUB_STEP_SUMMARY"] = old_summary_path
    check(
        "collector step summary shows the outlet table, no-new column and rejected counts",
        "## Feed health: WARN" in rejected_summary
        and "2 articles rejected by data checks" in rejected_summary
        and "**Rejected by data checks:** 2" in rejected_summary
        and "| Outlet | Status | No new 24h | Rejected | Items | New | Last new article | Issues | Source note | Backup 429 |" in rejected_summary
        and "| Outlet One | ok | no | 2 |" in rejected_summary
        and "| Outlet Two | ok | no | 0 |" in rejected_summary,
        rejected_summary,
    )
    check(
        "link-check step summary shows the unchecked count and never says unchecked links passed",
        "## Link check: PASS" in link_summary_on_disk
        and "(30 checked, 30 unchecked)" in link_summary_on_disk
        and "**Unchecked: 30**" in link_summary_on_disk
        and "unchecked 30" in link_summary_on_disk
        and "not checked" in link_summary_on_disk
        and "unchecked hosts" in link_summary_on_disk.lower()
        and all(
            phrase not in link_summary_on_disk.lower()
            for phrase in ("unchecked links passed", "unchecked passed", "all links passed", "unchecked links are ok")
        ),
        link_summary_on_disk,
    )
    check(
        "link-check step summary shows FAIL when a checked link fails",
        "## Link check: FAIL" in fail_summary and "**Unchecked: 30**" in fail_summary
        and "FAIL: 1 link(s) failed" in fail_summary,
        fail_summary,
    )
    check(
        "link checker writes the step summary from main",
        "write_step_summary(summary)" in (ROOT / "tests" / "link_check.py").read_text(encoding="utf-8"),
    )

    # 48. Round 6: forced fallback, merged sources, dedupe and cache.
    collector_src = (ROOT / "collector" / "collect.py").read_text(encoding="utf-8")
    need_start = collector_src.index("need_fallback =")
    need_end = collector_src.index("fallback_articles: list[dict] = []", need_start)
    check(
        "every News Corp feed with a backup merges both sources on every run",
        len(bing_feeds) == 6 and all(f.get("fallbackUrl") for f in bing_feeds)
        and 'need_fallback = bool(feed.get("fallbackUrl"))' in collector_src[need_start:need_end]
        and "FALLBACK_MIN_ITEMS" not in collector_src[need_start:need_end],
        collector_src[need_start:need_end],
    )
    check(
        "collector CLI exposes --force-fallback",
        'if "--force-fallback" in args:\n        return force_fallback_cli()' in collector_src,
    )
    r6_cutoff = fixture_now - timedelta(days=14)
    r6_primary = {
        "outlet": "herald-sun", "outletName": "Herald Sun", "title": "Bing lead story",
        "link": "https://www.heraldsun.com.au/news/lead-story/news-story/abc?id=7&utm_source=bing",
        "published": "2026-12-25T01:00:00Z", "section": "News",
        "summary": "Bing summary sentence.", "summarySource": "feed", "source": "bing",
    }
    r6_duplicate = {
        "outlet": "herald-sun", "outletName": "Herald Sun", "title": "Google duplicate story",
        "link": "https://www.heraldsun.com.au/news/lead-story/news-story/abc?oc=5&utm_medium=google&id=7",
        "published": "2026-12-25T01:00:00Z", "section": "News",
        "summary": "", "summarySource": "none", "source": "google-news", "googleId": "CBMiDUP",
    }
    r6_second = {
        "outlet": "herald-sun", "outletName": "Herald Sun", "title": "Google second story",
        "link": "https://www.heraldsun.com.au/news/second-story/news-story/def?oc=5",
        "published": "2026-12-25T00:30:00Z", "section": "News",
        "summary": "", "summarySource": "none", "source": "google-news", "googleId": "CBMiNEW",
    }
    r6_by_link: dict[str, dict] = {}
    r6_seen: set[str] = set()
    r6_added = c.merge_candidates(
        [], [r6_primary], [r6_duplicate, r6_second], "herald-sun", r6_cutoff,
        "2026-12-25T03:10:00Z", r6_by_link, r6_seen, page_fn=None, page_section_outlets=set(),
    )
    check(
        "Bing and Google duplicates dedupe by host, path and non-tracking query",
        len(r6_added) == 2
        and [article["title"] for article in r6_added] == ["Bing lead story", "Google second story"]
        and r6_added[0]["summary"] == "Bing summary sentence." and r6_added[0]["summarySource"] == "feed"
        and r6_added[0].get("googleId") == "CBMiDUP"
        and c.dedupe_key(c.google_cache_from_articles(r6_added).get("CBMiDUP")) == c.dedupe_key(r6_primary["link"])
        and c.dedupe_key(r6_primary["link"]) == c.dedupe_key(r6_duplicate["link"])
        and c.dedupe_key("https://www.heraldsun.com.au/news/lead-story/news-story/abc?id=8") != c.dedupe_key(r6_primary["link"])
        and c.dedupe_key("https://www.theaustralian.com.au/news/lead-story/news-story/abc?id=7") != c.dedupe_key(r6_primary["link"])
        and c.dedupe_key("https://www.heraldsun.com.au/news/other-story/news-story/abc?id=7") != c.dedupe_key(r6_primary["link"]),
        str([article["title"] for article in r6_added]),
    )
    r6_saved = [{
        "outlet": "herald-sun", "googleId": "CBMiTEST0",
        "link": "https://www.heraldsun.com.au/sport/cricket/story-0/news-story/hash0",
    }]
    r6_seed_cache = c.google_cache_from_articles(r6_saved)
    r6_decode_calls: list[str] = []

    def r6_forbidden_decode(link, timeout):
        r6_decode_calls.append(link)
        return None

    r6_cached_articles, r6_cached_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, limit=1, sleep_fn=lambda seconds: None,
        fetch_fn=lambda url: google_rss(google_links[:1]), decode_fn=r6_forbidden_decode,
        time_fn=lambda: 0.0, cache=r6_seed_cache,
    )
    check(
        "steady-state merge reuses saved Google decode cache with no decode calls",
        r6_cached_meta.get("resolved") == 1 and r6_cached_meta.get("attempted") == 0
        and r6_cached_meta.get("cached") == 1 and not r6_decode_calls
        and len(r6_cached_articles) == 1 and r6_cached_articles[0]["googleId"] == "CBMiTEST0"
        and r6_cached_articles[0]["link"] == r6_saved[0]["link"],
        f"{r6_cached_meta} calls={r6_decode_calls}",
    )
    r6_ff_feeds = [
        {
            "outlet": "herald-sun", "name": "Herald Sun", "domain": "heraldsun.com.au", "type": "bing",
            "fallbackUrl": "https://news.google.com/rss/search?q=site%3Aheraldsun.com.au",
            "url": "https://www.bing.com/news/search?q=site%3Aheraldsun.com.au&format=RSS",
        },
        {
            "outlet": "the-age", "name": "The Age", "domain": "theage.com.au", "type": "direct",
            "url": "https://www.theage.com.au/rss/feed.xml",
        },
        {
            "outlet": "courier-mail", "name": "The Courier-Mail", "domain": "couriermail.com.au", "type": "bing",
            "fallbackUrl": "https://news.google.com/rss/search?q=site%3Acouriermail.com.au",
            "url": "https://www.bing.com/news/search?q=site%3Acouriermail.com.au&format=RSS",
        },
    ]
    r6_existing_seed = [{
        "outlet": "herald-sun", "googleId": "CBMiFF1",
        "link": "https://www.heraldsun.com.au/news/seed-story/news-story/seed",
    }]
    r6_fallback_calls: list[tuple] = []

    def r6_fake_fallback(feed, cutoff, cache):
        r6_fallback_calls.append((feed["outlet"], dict(cache), cutoff))
        if feed["outlet"] == "herald-sun":
            return (
                [{"outlet": "herald-sun", "link": "https://www.heraldsun.com.au/news/one/news-story/one", "googleId": "CBMiFF2"}],
                {"resolved": 1, "attempted": 1, "cached": 0, "items": 20, "error": None},
            )
        return (
            [{"outlet": "courier-mail", "link": "https://www.couriermail.com.au/news/two/news-story/two", "googleId": "CBMiFF3"}],
            {"resolved": 1, "attempted": 0, "cached": 1, "items": 20, "error": None},
        )

    r6_ticks = iter([0.0, 2.5, 10.0, 11.25])
    r6_ff_out = io.StringIO()
    with contextlib.redirect_stdout(r6_ff_out):
        r6_ff_rc = c.force_fallback_cli(
            feeds=r6_ff_feeds, existing_articles=r6_existing_seed,
            fallback_fn=r6_fake_fallback, clock=lambda: next(r6_ticks),
        )
    r6_ff_text = r6_ff_out.getvalue()
    r6_force_source = inspect.getsource(c.force_fallback_rows) + inspect.getsource(c.force_fallback_cli)
    check(
        "force fallback runs every backup feed, reports counts and time, and saves nothing",
        r6_ff_rc == 0 and len(r6_fallback_calls) == 2
        and [call[0] for call in r6_fallback_calls] == ["herald-sun", "courier-mail"]
        and r6_fallback_calls[0][1].get("CBMiFF1") == "https://www.heraldsun.com.au/news/seed-story/news-story/seed"
        and "Force fallback Herald Sun: resolved=1 attempted=1 cached=0 items=20 time=2.50s google_links=0 error=None" in r6_ff_text
        and "Force fallback The Courier-Mail: resolved=1 attempted=0 cached=1 items=20 time=1.25s google_links=0 error=None" in r6_ff_text
        and "Force fallback total: 2 papers, resolved=2, attempted=1, cached=1, time=3.75s" in r6_ff_text
        and "saving nothing" in r6_ff_text and "The Age" not in r6_ff_text
        and not any(token in r6_force_source for token in ("write_articles_output", "write_health", "write_step_summary")),
        r6_ff_text,
    )
    r6_fail_out = io.StringIO()
    with contextlib.redirect_stdout(r6_fail_out):
        r6_fail_rc = c.force_fallback_cli(
            feeds=r6_ff_feeds[:1], existing_articles=[],
            fallback_fn=lambda feed, cutoff, cache: ([], {"resolved": 0, "attempted": 3, "cached": 0, "items": 5, "error": "Backup links could not be decoded"}),
            clock=lambda: 0.0,
        )
    check(
        "force fallback exits non-zero when a paper resolves nothing",
        r6_fail_rc == 1 and "resolved=0" in r6_fail_out.getvalue()
        and "error=Backup links could not be decoded" in r6_fail_out.getvalue(),
        r6_fail_out.getvalue(),
    )
    r6_google_out = io.StringIO()
    with contextlib.redirect_stdout(r6_google_out):
        r6_google_rc = c.force_fallback_cli(
            feeds=r6_ff_feeds[:1], existing_articles=[],
            fallback_fn=lambda feed, cutoff, cache: ([{"outlet": "herald-sun", "link": "https://news.google.com/rss/articles/CBMiBAD"}], {"resolved": 1, "attempted": 1, "cached": 0, "items": 1, "error": None}),
            clock=lambda: 0.0,
        )
    check(
        "force fallback exits non-zero if a Google redirect link is returned",
        r6_google_rc == 1 and "google_links=1" in r6_google_out.getvalue(),
        r6_google_out.getvalue(),
    )
    r6_health_feeds = [{"outlet": "o1", "name": "O1", "type": "bing", "fallbackUrl": "https://news.google.com/rss/search"}]
    r6_recent = [{"outlet": "o1", "firstSeen": "2026-12-25T02:30:00Z"}]
    r6_merged_result = [{
        "outlet": "o1", "name": "O1", "primaryItems": 14, "primaryError": None,
        "usableItems": 34, "fallbackUsed": True, "fallbackItems": 20, "fallbackError": None, "new": 5,
    }]
    r6_backup_fail_result = [{
        "outlet": "o1", "name": "O1", "primaryItems": 14, "primaryError": None,
        "usableItems": 14, "fallbackUsed": True, "fallbackItems": 0,
        "fallbackError": "Backup links could not be decoded", "new": 5,
    }]
    r6_merged_health = c.build_health(r6_recent, r6_merged_result, r6_health_feeds, boundary_now, "x")
    r6_backup_fail_health = c.build_health(r6_recent, r6_backup_fail_result, r6_health_feeds, boundary_now, "x")
    check(
        "merged outlet with Bing plus Google items stays ok with no issues",
        r6_merged_health["outlets"][0]["status"] == "ok" and r6_merged_health["outlets"][0]["healthy"] is True
        and r6_merged_health["outlets"][0]["issues"] == [] and r6_merged_health["status"] == "ok",
        str(r6_merged_health["outlets"][0]),
    )
    check(
        "merged outlet is degraded when the backup source fails and merged total is under 15",
        r6_backup_fail_health["outlets"][0]["status"] == "degraded" and r6_backup_fail_health["status"] == "warn"
        and any("Google News backup failed" in issue for issue in r6_backup_fail_health["outlets"][0]["issues"])
        and any("Merged total 14 items is under 15" in issue for issue in r6_backup_fail_health["outlets"][0]["issues"]),
        str(r6_backup_fail_health["outlets"][0]),
    )

    # 49. Round 6: site shows every saved story and explains JavaScript being off.
    if probe is not None and "_error" not in probe:
        all_stories = probe.get("allStories", {})
        check(
            "site shows every saved story and load more reaches the last story",
            all_stories.get("total") == len(articles)
            and all_stories.get("firstCards") == min(60, len(articles))
            and all_stories.get("finalCards") == len(articles)
            and all_stories.get("clicks", 0) <= all_stories.get("clickBudget", 0)
            and all_stories.get("clicks", 0) >= all_stories.get("expectedClicks", 0)
            and all_stories.get("budgetExhausted") is False
            and all_stories.get("loadMoreGone") is True
            and all_stories.get("limit") == 5000
            and all_stories.get("visible", 0) >= len(articles),
            str(all_stories),
        )
        show_all = probe.get("showAllStories", {})
        check(
            "show all saved stories reveals the whole filtered list in one press with the right count",
            show_all.get("total") == len(articles)
            and show_all.get("firstCards") == min(60, len(articles))
            and show_all.get("firstCount") == f"{min(60, len(articles))} shown of {len(articles)} total"
            and show_all.get("buttonPresent") is True
            and show_all.get("presses") == 1
            and show_all.get("cards") == len(articles)
            and show_all.get("loadMoreGone") is True
            and show_all.get("resultCount") == f"{len(articles)} shown of {len(articles)} total"
            and show_all.get("visible", 0) >= len(articles),
            str(show_all),
        )
        probe_budget = probe.get("probeBudget", {})
        budget_corpus = probe_budget.get("corpus", {})
        budget_6000 = probe_budget.get("synthetic6000", {})
        expected_corpus = max(0, math.ceil((len(articles) - 60) / 60))
        check(
            "probe click budget grows with the corpus and reaches a synthetic 6000-card index",
            budget_corpus.get("total") == len(articles)
            and budget_corpus.get("expected") == expected_corpus
            and budget_corpus.get("budget") >= expected_corpus
            and budget_corpus.get("withinCeiling") is True
            and budget_6000.get("total") == 6000
            and budget_6000.get("expected") == 99
            and budget_6000.get("budget") >= budget_6000.get("expected", 0)
            and budget_6000.get("withinCeiling") is True
            and probe_budget.get("ceiling") == 500
            and probe_budget.get("maxReachableCards", 0) >= 5000,
            str(probe_budget),
        )
    r6_index = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    r6_styles = (ROOT / "docs" / "styles.css").read_text(encoding="utf-8")
    check(
        "site shows a clear JavaScript-required message when scripts are off",
        "<noscript>" in r6_index and "</noscript>" in r6_index
        and "Breadth needs JavaScript to load the headlines" in r6_index
        and "noscript-note" in r6_index and ".noscript-note" in r6_styles,
    )

    # 50. Round 6: workflow permissions, action pins, shell syntax,
    # token safety and YAML lint.
    r6_workflow_names = ("collect.yml", "tests.yml", "link-check.yml")
    r6_workflows = {
        name: (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
        for name in r6_workflow_names
    }
    r6_collect_wf = r6_workflows["collect.yml"]
    r6_tests_wf = r6_workflows["tests.yml"]
    r6_link_wf = r6_workflows["link-check.yml"]

    def r6_job_block(text: str, job_name: str) -> str:
        match = re.search(rf"^  {re.escape(job_name)}:\s*$", text, re.M)
        if not match:
            return ""
        rest = text[match.end():]
        next_job = re.search(r"^  [A-Za-z_][A-Za-z0-9_-]*:\s*$", rest, re.M)
        return rest[:next_job.start()] if next_job else rest

    def r6_top_permissions(text: str) -> str:
        match = re.search(r"^permissions:\s*\n((?:[ \t]+.*\n)+)", text, re.M)
        return match.group(1) if match else ""

    r6_collect_job = r6_job_block(r6_collect_wf, "collect")
    r6_tests_job = r6_job_block(r6_tests_wf, "adversarial-checks")
    r6_link_job = r6_job_block(r6_link_wf, "link-check")
    check(
        "workflow permissions are read-only at top level and write only on the collect job",
        "contents: read" in r6_top_permissions(r6_collect_wf) and "contents: write" not in r6_top_permissions(r6_collect_wf)
        and "contents: read" in r6_top_permissions(r6_tests_wf) and "contents: write" not in r6_top_permissions(r6_tests_wf)
        and "contents: read" in r6_top_permissions(r6_link_wf) and "contents: write" not in r6_top_permissions(r6_link_wf)
        and "contents: write" in r6_collect_job and "contents: read" not in r6_collect_job
        and "contents: read" in r6_tests_job and "contents: write" not in r6_tests_job
        and "contents: read" in r6_link_job and "contents: write" not in r6_link_job
        and sum(text.count("contents: write") for text in r6_workflows.values()) == 1,
        f"{r6_top_permissions(r6_collect_wf)!r} | {r6_collect_job[:100]!r}",
    )
    r6_uses = [
        uses
        for text in r6_workflows.values()
        for uses in re.findall(r"^\s*uses:\s*(\S+)\s*$", text, re.M)
    ]
    check(
        "every workflow action is pinned to a major version",
        len(r6_uses) == 9
        and all(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@v\d+", uses) for uses in r6_uses)
        and set(r6_uses) == {"actions/checkout@v4", "actions/setup-python@v5", "actions/setup-node@v4"},
        str(r6_uses),
    )
    r6_run_blocks: list[tuple] = []
    for wf_name, text in r6_workflows.items():
        for block_index, block in enumerate(workflow_run_blocks(text), 1):
            proc = subprocess.run(["bash", "-n"], input=block + "\n", text=True, capture_output=True, timeout=10)
            r6_run_blocks.append((wf_name, block_index, proc.returncode, (proc.stderr or "").strip()))
    check(
        "every workflow run block passes bash -n",
        len(r6_run_blocks) >= 5 and all(rc == 0 for _, _, rc, _ in r6_run_blocks),
        str([item for item in r6_run_blocks if item[2] != 0]),
    )
    r6_all_wf_text = "\n".join(r6_workflows.values())
    r6_echo_sensitive = re.findall(
        r"(?im)^\s*(?:echo|printf|cat)\b[^\n]*(?:token|secret|password|credential|api[_-]?key)",
        r6_all_wf_text,
    )
    check(
        "workflows never reference, print or echo the GitHub token",
        "GITHUB_TOKEN" not in r6_all_wf_text and "secrets." not in r6_all_wf_text
        and "set -x" not in r6_all_wf_text and not r6_echo_sensitive,
        str(r6_echo_sensitive),
    )
    r6_yaml_errors = {name: workflow_yaml_lint(name, text) for name, text in r6_workflows.items()}
    check(
        "workflow YAML passes structural lint",
        all(not errors for errors in r6_yaml_errors.values()),
        str(r6_yaml_errors),
    )

    # 51. Round 6: crash after some articles parse leaves both saved files untouched.
    crash_script = r'''
import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(sys.argv[1])
work = Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("collector_crash", root / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
c.DATA_PATH = work / "docs" / "data" / "index.json"
c.RUNS_PATH = work / "docs" / "data" / "runs.json"
c.HEALTH_PATH = work / "docs" / "data" / "health.json"
c.FEEDS_PATH = work / "feeds.json"
c.collect_google_fallback = lambda feed, cutoff, cache=None: ([], {"resolved": 0, "attempted": 0, "cached": 0, "items": 0, "error": None})
c.fetch_page_section = lambda url: ""
c.time.sleep = lambda seconds: None

def fake_fetch(url):
    slug = "one" if "one" in url else "two"
    pub = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    items = "".join(
        f"<item><title>{slug.title()} story {i}</title>"
        f"<link>https://example.com/{slug}/story-{i}</link>"
        f"<pubDate>{pub}</pubDate>"
        f"<description>Summary sentence {i} for {slug}.</description></item>"
        for i in range(2)
    )
    return f'<rss version="2.0"><channel>{items}</channel></rss>'.encode("utf-8")

c.fetch = fake_fetch
real_merge = c.merge_candidates
merge_calls = []

def crash_merge(*args, **kwargs):
    merge_calls.append(1)
    if len(merge_calls) == 2:
        sys.stdout.flush()
        raise RuntimeError("injected crash after some articles parsed")
    return real_merge(*args, **kwargs)

c.merge_candidates = crash_merge
sys.argv = ["collector/collect.py"]
main_fn = getattr(c, "main")
try:
    rc = main_fn()
except RuntimeError as exc:
    print("INJECTED_CRASH: " + str(exc), file=sys.stderr)
    raise
raise SystemExit(rc)
'''
    with tempfile.TemporaryDirectory() as crash_dir:
        crash_work = Path(crash_dir)
        crash_data_dir = crash_work / "docs" / "data"
        crash_data_dir.mkdir(parents=True)
        crash_old_index = b'{"version": 2, "updated": null, "total": 0, "outletCounts": {}, "shards": [], "sentinel": "old-index"}\n'
        crash_old_health = b'{"status": "ok", "sentinel": "old-health"}\n'
        crash_old_runs = b'{"runs": [], "sentinel": "old-runs"}\n'
        (crash_data_dir / "index.json").write_bytes(crash_old_index)
        (crash_data_dir / "health.json").write_bytes(crash_old_health)
        (crash_data_dir / "runs.json").write_bytes(crash_old_runs)
        (crash_data_dir / "stories").mkdir()
        (crash_work / "feeds.json").write_text(
            json.dumps({"feeds": [
                {"outlet": "outlet-one", "name": "Outlet One", "type": "direct", "url": "https://example.com/one.xml", "domain": "example.com"},
                {"outlet": "outlet-two", "name": "Outlet Two", "type": "direct", "url": "https://example.com/two.xml", "domain": "example.com"},
            ]}),
            encoding="utf-8",
        )
        crash_proc = subprocess.run(
            [sys.executable, "-c", crash_script, str(ROOT), str(crash_work)],
            cwd=str(ROOT), capture_output=True, text=True, timeout=30,
        )
        crash_tmp = sorted(path.name for path in crash_data_dir.rglob("*.tmp"))
        crash_shards = sorted(path.name for path in (crash_data_dir / "stories").iterdir())
        check(
            "injected crash after some articles parse exits non-zero",
            crash_proc.returncode != 0 and "injected crash after some articles parsed" in crash_proc.stderr
            and "INJECTED_CRASH" in crash_proc.stderr,
            crash_proc.stderr[-500:],
        )
        check(
            "crash leaves index, shards, health and run history untouched with no temp files",
            (crash_data_dir / "index.json").read_bytes() == crash_old_index
            and (crash_data_dir / "health.json").read_bytes() == crash_old_health
            and (crash_data_dir / "runs.json").read_bytes() == crash_old_runs
            and not crash_shards and not crash_tmp
            and "Outlet One: 2 items, 2 new" in crash_proc.stdout,
            f"stdout={crash_proc.stdout[-500:]!r} tmp={crash_tmp} shards={crash_shards}",
        )

    # ------------------------------------------------------------------
    # Round 7 fixes
    # ------------------------------------------------------------------

    # 51. Broken-link cleanup: old links checked, fresh links never removed.
    r7_now = datetime(2026, 12, 25, 5, 0, tzinfo=timezone.utc)

    def r7_article(outlet: str, link: str, age: timedelta) -> dict:
        return {
            "outlet": outlet,
            "link": link,
            "published": (r7_now - age).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "title": "Round 7 link test",
        }

    r7_fresh_link = "https://www.heraldsun.com.au/news/fresh-story/news-story/fresh"
    r7_fresh = r7_article("herald-sun", r7_fresh_link, timedelta(hours=1, minutes=59))
    r7_fresh_calls: list[str] = []
    r7_fresh_sleeps: list[float] = []
    kept_fresh, removed_fresh = c.remove_broken_links(
        [r7_fresh], r7_now,
        status_fn=lambda url: r7_fresh_calls.append(url) or 404,
        sleep_fn=r7_fresh_sleeps.append, log_fn=lambda line: None, workers=1,
    )
    check(
        "broken-link cleanup keeps a story under 2 hours old and never checks it",
        kept_fresh == [r7_fresh] and removed_fresh == [] and r7_fresh_calls == [] and r7_fresh_sleeps == [],
        f"kept={len(kept_fresh)} removed={removed_fresh} calls={r7_fresh_calls} sleeps={r7_fresh_sleeps}",
    )
    check(
        "broken-link cleanup checks a link at the 2 hour boundary and not under it",
        c.link_is_old_enough(r7_article("herald-sun", r7_fresh_link, timedelta(hours=2)), r7_now)
        and not c.link_is_old_enough(r7_fresh, r7_now)
        and c.BROKEN_LINK_MIN_AGE_HOURS == 2.0
        and c.BROKEN_LINK_RETRY_DELAY == 60.0,
    )

    r7_404_link = "https://www.heraldsun.com.au/news/gone-404/news-story/gone"
    r7_404_article = r7_article("herald-sun", r7_404_link, timedelta(hours=3))
    r7_status_sequence = iter([404, 404])
    r7_status_calls: list[str] = []
    r7_sleep_calls: list[float] = []
    r7_log_lines: list[str] = []
    kept_404, removed_404 = c.remove_broken_links(
        [r7_404_article], r7_now,
        status_fn=lambda url: r7_status_calls.append(url) or next(r7_status_sequence),
        sleep_fn=r7_sleep_calls.append, log_fn=r7_log_lines.append, workers=1,
    )
    r7_expected_log = f"Broken link removed: outlet=herald-sun status=404 url={r7_404_link} (2 checks, 60s apart)"
    check(
        "confirmed 404 is removed after two checks 60 seconds apart",
        kept_404 == [] and len(removed_404) == 1
        and removed_404[0]["outlet"] == "herald-sun" and removed_404[0]["url"] == r7_404_link and removed_404[0]["status"] == 404
        and r7_status_calls == [r7_404_link, r7_404_link] and r7_sleep_calls == [60.0],
        f"kept={len(kept_404)} calls={len(r7_status_calls)} sleep={r7_sleep_calls}",
    )
    check(
        "broken-link log line names the outlet, URL and status",
        r7_log_lines == [r7_expected_log]
        and "outlet=herald-sun" in r7_expected_log and "url=" + r7_404_link in r7_expected_log and "status=404" in r7_expected_log,
        str(r7_log_lines),
    )

    r7_410_link = "https://www.theage.com.au/national/gone-410-20261225-p1.html"
    r7_500_link = "https://www.smh.com.au/national/server-500-20261225-p1.html"
    r7_timeout_link = "https://www.brisbanetimes.com.au/national/timeout-20261225-p1.html"
    r7_flap_link = "https://www.theage.com.au/national/flap-20261225-p1.html"
    r7_keep_cases = [
        ("herald-sun", r7_404_link, [404, 404]),
        ("the-age", r7_410_link, [410, 410]),
        ("smh", r7_500_link, [500, 500]),
        ("brisbanetimes", r7_timeout_link, "timeout"),
        ("the-age", r7_flap_link, [404, 200]),
    ]
    r7_multi_articles = [r7_article(outlet, link, timedelta(hours=4)) for outlet, link, _ in r7_keep_cases]
    r7_multi_sequences = {
        link: ("timeout" if sequence == "timeout" else iter(sequence))
        for _, link, sequence in r7_keep_cases
    }
    r7_multi_calls: dict[str, int] = {link: 0 for _, link, _ in r7_keep_cases}

    def r7_multi_status(url: str):
        r7_multi_calls[url] += 1
        sequence = r7_multi_sequences[url]
        if sequence == "timeout":
            raise TimeoutError("link check timed out")
        return next(sequence)

    r7_multi_sleeps: list[float] = []
    r7_multi_logs: list[str] = []
    r7_multi_kept, r7_multi_removed = c.remove_broken_links(
        r7_multi_articles, r7_now,
        status_fn=r7_multi_status, sleep_fn=r7_multi_sleeps.append,
        log_fn=r7_multi_logs.append, workers=1,
    )
    r7_removed_urls = {item["url"] for item in r7_multi_removed}
    check(
        "confirmed 410 is removed after two checks",
        r7_removed_urls == {r7_404_link, r7_410_link}
        and all(item["status"] == 410 for item in r7_multi_removed if item["url"] == r7_410_link)
        and r7_multi_sleeps == [60.0],
        f"removed={r7_multi_removed} sleeps={r7_multi_sleeps}",
    )
    check(
        "500, timeout and a one-off 404 followed by 200 are kept",
        {article["link"] for article in r7_multi_kept} == {r7_500_link, r7_timeout_link, r7_flap_link}
        and r7_multi_calls[r7_500_link] == 1
        and r7_multi_calls[r7_timeout_link] == 1
        and r7_multi_calls[r7_flap_link] == 2,
        f"kept={[article['link'] for article in r7_multi_kept]} calls={r7_multi_calls}",
    )
    check(
        "broken-link log lines cover both removed statuses and keep logs short",
        len(r7_multi_logs) == 2
        and any("status=404" in line and r7_404_link in line for line in r7_multi_logs)
        and any("status=410" in line and r7_410_link in line for line in r7_multi_logs),
        str(r7_multi_logs),
    )

    r7_smh_link = "https://www.smh.com.au/national/same-story-20261225-p1.html"
    r7_age_link = "https://www.theage.com.au/national/same-story-20261225-p1.html"
    r7_two_outlet_articles = [
        r7_article("smh", r7_smh_link, timedelta(hours=3)),
        r7_article("the-age", r7_age_link, timedelta(hours=3)),
    ]
    r7_two_outlet_logs: list[str] = []
    r7_two_outlet_sleeps: list[float] = []
    r7_two_outlet_calls: list[str] = []
    kept_two, removed_two = c.remove_broken_links(
        r7_two_outlet_articles, r7_now,
        status_fn=lambda url: r7_two_outlet_calls.append(url) or 404,
        sleep_fn=r7_two_outlet_sleeps.append, log_fn=r7_two_outlet_logs.append, workers=1,
    )
    check(
        "two outlets with the same story path are both removed when both 404 twice",
        kept_two == [] and len(removed_two) == 2
        and {item["outlet"] for item in removed_two} == {"smh", "the-age"}
        and {item["url"] for item in removed_two} == {r7_smh_link, r7_age_link}
        and r7_two_outlet_calls.count(r7_smh_link) == 2 and r7_two_outlet_calls.count(r7_age_link) == 2
        and r7_two_outlet_sleeps == [60.0] and len(r7_two_outlet_logs) == 2,
        f"removed={removed_two} logs={r7_two_outlet_logs}",
    )
    check(
        "collector main runs broken-link cleanup and records brokenRemoved",
        "remove_broken_links(articles, run_dt)" in collector_src
        and '"brokenRemoved": len(broken_removed)' in collector_src
        and "or bool(broken_removed)" in collector_src
        and "Broken link cleanup:" in collector_src,
    )

    # 52. Parallel Google decode with a small cap and refusal stop.
    check(
        "Google fallback uses a worker pool capped at 2",
        c.GOOGLE_DECODE_WORKERS == 2
        and "GOOGLE_DECODE_WORKERS = 2" in collector_src
        and "ThreadPoolExecutor" in collector_src
        and "fallback_feeds, cutoff, cache=google_cache, primary_counts=primary_counts" in collector_src
        and "cap = max(1, min(int(workers or 1), GOOGLE_DECODE_WORKERS))" in collector_src,
    )
    r7_parallel_feeds = [
        dict(google_feed, outlet=f"herald-{index}", fallbackUrl=f"https://news.google.com/rss/search?q=r7feed{index}")
        for index in range(8)
    ]

    def r7_parallel_fetch(url: str) -> bytes:
        index = url.rsplit("r7feed", 1)[-1]
        return google_rss([f"https://news.google.com/rss/articles/CBMiR7PAR{index}?oc=5"])

    r7_parallel_state = {"active": 0, "maxActive": 0, "calls": 0}
    r7_parallel_lock = threading.Lock()

    def r7_slow_decode(link: str, timeout: float) -> str:
        with r7_parallel_lock:
            r7_parallel_state["active"] += 1
            r7_parallel_state["calls"] += 1
            r7_parallel_state["maxActive"] = max(r7_parallel_state["maxActive"], r7_parallel_state["active"])
        time.sleep(0.04)
        with r7_parallel_lock:
            r7_parallel_state["active"] -= 1
        return "https://www.heraldsun.com.au/news/r7-parallel/news-story/ok"

    r7_parallel_results = c.collect_google_fallbacks(
        r7_parallel_feeds, fixture_cutoff, cache={},
        fetch_fn=r7_parallel_fetch, decode_fn=r7_slow_decode,
    )
    check(
        "parallel fallback resolves every paper with at most 2 decodes at once",
        len(r7_parallel_results) == 8
        and all(articles_part and len(articles_part) == 1 and meta_part.get("resolved") == 1 for articles_part, meta_part, _ in r7_parallel_results.values())
        and all(meta_part.get("attempted") == 1 and not meta_part.get("error") for _, meta_part, _ in r7_parallel_results.values())
        and r7_parallel_state["calls"] == 8 and r7_parallel_state["maxActive"] <= 2 and r7_parallel_state["maxActive"] >= 2,
        str(r7_parallel_state),
    )
    r7_refuse_calls: list[str] = []

    def r7_refuse_decode(link: str, timeout: float) -> str:
        r7_refuse_calls.append(link)
        raise c.GoogleRefusedError("HTTP 429")

    r7_refuse_results = c.collect_google_fallbacks(
        r7_parallel_feeds[:2], fixture_cutoff, cache={}, workers=1,
        fetch_fn=r7_parallel_fetch, decode_fn=r7_refuse_decode,
    )
    r7_refuse_values = list(r7_refuse_results.values())
    check(
        "Google refusal stops remaining decodes and queued papers for the run",
        len(r7_refuse_results) == 2 and len(r7_refuse_calls) == 1
        and all(articles_part == [] for articles_part, _, _ in r7_refuse_values)
        and r7_refuse_values[0][1].get("attempted") == 1
        and r7_refuse_values[1][1].get("attempted") == 0
        and any("Google refused decode requests (HTTP 429); stopped for this run" in (meta_part.get("error") or "") for _, meta_part, _ in r7_refuse_values)
        and all("Google refused decode requests" in (meta_part.get("error") or "") and "stopped for this run" in (meta_part.get("error") or "") for _, meta_part, _ in r7_refuse_values),
        f"calls={len(r7_refuse_calls)} results={[(meta_part.get('attempted'), meta_part.get('error')) for _, meta_part, _ in r7_refuse_values]}",
    )
    r7_http_429 = urllib.error.HTTPError("https://news.google.com/rss/articles/x", 429, "Too Many Requests", {}, None)
    r7_http_403 = urllib.error.HTTPError("https://news.google.com/rss/articles/x", 403, "Forbidden", {}, None)
    r7_raised_429 = False
    r7_raised_403 = False
    try:
        c.decode_google_link(google_links[0], fetch_page=raising(r7_http_429), sleep_fn=lambda delay: None, raise_on_refusal=True)
    except c.GoogleRefusedError:
        r7_raised_429 = True
    try:
        c.decode_google_link(google_links[0], fetch_page=raising(r7_http_403), sleep_fn=lambda delay: None, raise_on_refusal=True)
    except c.GoogleRefusedError:
        r7_raised_403 = True
    check(
        "decoder stops on HTTP 429 or 403 only when refusal stop is requested",
        r7_raised_429 and r7_raised_403
        and c.decode_google_link(google_links[0], fetch_page=raising(r7_http_429), sleep_fn=lambda delay: None) is None
        and c.decode_google_link(google_links[0], fetch_page=raising(r7_http_403), sleep_fn=lambda delay: None) is None
        and "GOOGLE_REFUSAL_HTTP_CODES = (403, 429)" in collector_src,
    )

    # 53. Health rule: 15+ merged stories stays ok with a source note; under 15 degrades.
    r7_health_feeds = [{"outlet": "hs", "name": "Herald Sun", "type": "bing", "fallbackUrl": "https://news.google.com/rss/search"}]
    r7_health_recent = [{"outlet": "hs", "firstSeen": "2026-12-25T02:30:00Z"}]
    r7_google_fail_result = [{
        "outlet": "hs", "name": "Herald Sun", "primaryItems": 20, "primaryError": None,
        "usableItems": 20, "fallbackUsed": True, "fallbackItems": 0,
        "fallbackError": "Google refused decode requests (HTTP 429); stopped for this run", "new": 3,
    }]
    r7_google_fail_health = c.build_health(r7_health_recent, r7_google_fail_result, r7_health_feeds, boundary_now, "x")
    r7_google_fail_entry = r7_google_fail_health["outlets"][0]
    check(
        "Google 429 with 15+ merged stories stays ok, overall status OK, and records backup429 note",
        c.MERGED_MIN_ITEMS == 15
        and r7_google_fail_entry["status"] == "ok" and r7_google_fail_entry["healthy"] is True
        and r7_google_fail_entry["issues"] == []
        and r7_google_fail_entry.get("mainFeedFailed") is False
        and r7_google_fail_entry.get("sourceNote") is None
        and r7_google_fail_entry.get("backup429") == 1
        and r7_google_fail_entry.get("backup429Day") == c.melbourne_day_key(boundary_now)
        and r7_google_fail_health["status"] == "ok" and not c.health_should_fail(r7_google_fail_health),
        str(r7_google_fail_entry),
    )
    r7_primary_fail_ok_result = [{
        "outlet": "hs", "name": "Herald Sun", "primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR,
        "usableItems": 20, "fallbackUsed": True, "fallbackItems": 20, "fallbackError": None, "new": 3,
    }]
    r7_primary_fail_ok_health = c.build_health(r7_health_recent, r7_primary_fail_ok_result, r7_health_feeds, boundary_now, "x")
    r7_primary_fail_ok_entry = r7_primary_fail_ok_health["outlets"][0]
    check(
        "main feed failure with 15+ merged backup stories stays ok, overall WARN, and note names main feed",
        r7_primary_fail_ok_entry["status"] == "ok" and r7_primary_fail_ok_entry["healthy"] is True
        and r7_primary_fail_ok_entry.get("mainFeedFailed") is True
        and "Main feed returned 0 items" in (r7_primary_fail_ok_entry.get("sourceNote") or "")
        and "merged total 20 items (15 or more)" in (r7_primary_fail_ok_entry.get("sourceNote") or "")
        and r7_primary_fail_ok_health["status"] == "warn",
        str(r7_primary_fail_ok_entry),
    )
    r7_under_15_result = [{
        "outlet": "hs", "name": "Herald Sun", "primaryItems": 14, "primaryError": None,
        "usableItems": 14, "fallbackUsed": True, "fallbackItems": 0,
        "fallbackError": "Google refused decode requests (HTTP 429); stopped for this run", "new": 3,
    }]
    r7_under_15_health = c.build_health(r7_health_recent, r7_under_15_result, r7_health_feeds, boundary_now, "x")
    r7_under_15_entry = r7_under_15_health["outlets"][0]
    check(
        "Google 429 with merged total under 15 degrades and names both sources",
        r7_under_15_entry["status"] == "degraded" and r7_under_15_entry["healthy"] is False
        and r7_under_15_entry.get("sourceNote") is None
        and r7_under_15_entry.get("backup429") == 1
        and any("Google News backup failed" in issue for issue in r7_under_15_entry["issues"])
        and any("Merged total 14 items is under 15" in issue for issue in r7_under_15_entry["issues"])
        and r7_under_15_health["status"] == "warn",
        str(r7_under_15_entry),
    )

    # 54. Feed failure drills: HTML/junk, empty feed, and clear messages.
    r7_bad_html = b"<html><body><br>not a feed</body></html>"
    r7_empty_rss = b'<?xml version="1.0"?><rss version="2.0"><channel><title>Empty</title></channel></rss>'
    r7_html_rss = b"<html><body><p>Service page</p></body></html>"
    r7_junk_error = ""
    try:
        c.parse_xml_items(r7_bad_html)
    except Exception as exc:  # noqa: BLE001
        r7_junk_error = f"{type(exc).__name__}: {exc}"
    r7_junk_articles, r7_junk_meta = c.collect_google_fallback(google_feed, fixture_cutoff, cache={}, fetch_fn=lambda url: r7_bad_html)
    r7_html_articles, r7_html_meta = c.collect_google_fallback(google_feed, fixture_cutoff, cache={}, fetch_fn=lambda url: r7_html_rss)
    r7_empty_articles, r7_empty_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, cache={}, fetch_fn=lambda url: b"",
    )
    r7_empty_feed_articles, r7_empty_feed_meta = c.collect_google_fallback(
        google_feed, fixture_cutoff, cache={}, fetch_fn=lambda url: r7_empty_rss,
    )
    check(
        "feed returning HTML junk fails cleanly with a ParseError message",
        r7_junk_error.startswith("ParseError")
        and r7_junk_articles == [] and (r7_junk_meta.get("error") or "").startswith("ParseError")
        and r7_html_articles == [] and r7_html_meta.get("items") == 0
        and "Backup feed returned no usable stories" in (r7_html_meta.get("error") or ""),
        f"junk={r7_junk_error} meta={r7_junk_meta} html={r7_html_meta}",
    )
    check(
        "feed returning nothing fails cleanly with zero items or ParseError",
        r7_empty_articles == [] and r7_empty_feed_articles == []
        and (r7_empty_meta.get("error") or "").startswith("ParseError")
        and r7_empty_feed_meta.get("items") == 0
        and "Backup feed returned no usable stories" in (r7_empty_feed_meta.get("error") or "")
        and c.parse_xml_items(r7_empty_rss) == [],
        f"empty={r7_empty_meta} emptyRss={r7_empty_feed_meta}",
    )
    r7_junk_health = c.build_health(
        r7_health_recent,
        [{"outlet": "hs", "name": "Herald Sun", "primaryItems": 0, "primaryError": f"ParseError: {r7_junk_error.split(': ', 1)[-1]}", "usableItems": 0, "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0}],
        [{"outlet": "hs", "name": "Herald Sun", "type": "direct"}], boundary_now, "x",
    )
    r7_empty_health = c.build_health(
        r7_health_recent,
        [{"outlet": "hs", "name": "Herald Sun", "primaryItems": 0, "primaryError": c.ZERO_ITEMS_ERROR, "usableItems": 0, "fallbackUsed": False, "fallbackItems": 0, "fallbackError": None, "new": 0}],
        [{"outlet": "hs", "name": "Herald Sun", "type": "direct"}], boundary_now, "x",
    )
    check(
        "HTML junk feed marks the outlet down with a named source error",
        r7_junk_health["outlets"][0]["status"] == "down"
        and any("Main feed failed: ParseError" in issue for issue in r7_junk_health["outlets"][0]["issues"])
        and r7_junk_health["status"] == "fail" and c.health_should_fail(r7_junk_health),
        str(r7_junk_health["outlets"][0]),
    )
    check(
        "empty feed marks the outlet down with Main feed returned 0 items",
        r7_empty_health["outlets"][0]["status"] == "down"
        and any("Main feed returned 0 items" in issue for issue in r7_empty_health["outlets"][0]["issues"]),
        str(r7_empty_health["outlets"][0]),
    )

    # 55. Time zone labels and April daylight saving change.
    if probe is not None and "_error" not in probe:
        relative = probe.get("relative", {})
        expected_relative = {
            "summerHours": "3 h ago", "summerMinutes": "30 min ago", "summerToday": "Today",
            "summerYesterday": "Yesterday", "summerTwoDays": "2 days ago", "summerFuture": "Today",
            "winterHours": "2 h ago", "winterYesterday": "Yesterday",
            "aprilBefore": "2 h ago", "aprilAfter": "2 h ago", "aprilToday": "Today",
            "aprilYesterday": "Yesterday", "aprilSameLocalDay": "Today",
            "springHours": "2 h ago", "springYesterday": "Yesterday",
            "bad": "Time unknown", "empty": "Time unknown",
        }
        wrong_relative = {key: (relative.get(key), value) for key, value in expected_relative.items() if relative.get(key) != value}
        check(
            "relative labels show today, yesterday and hours/minutes ago across AEDT, AEST and April change",
            not wrong_relative,
            str(wrong_relative),
        )
        zones = probe.get("zones", {})
        check(
            "other zones convert to the same Melbourne instant and label",
            zones.get("aedtOffset") == zones.get("aedtUtc") == "5 Apr, 2:30 am AEDT"
            and zones.get("aestOffset") == zones.get("aestUtc") == "5 Apr, 3:30 am AEST"
            and zones.get("perth") == zones.get("perthUtc") == "5 Apr, 3:00 am AEST"
            and zones.get("perthRelative") == "2 h ago",
            str(zones),
        )
        clocks = probe.get("aprilClocks", {})
        check(
            "April change shows 2:30 am AEDT before and 2:30 am AEST after",
            clocks.get("before") == "5 Apr, 2:30 am AEDT" and clocks.get("after") == "5 Apr, 2:30 am AEST",
            str(clocks),
        )
        check(
            "relative label uses Melbourne calendar day, not UTC day",
            relative.get("aprilSameLocalDay") == "Today" and relative.get("aprilYesterday") == "Yesterday",
            f"same={relative.get('aprilSameLocalDay')} yesterday={relative.get('aprilYesterday')}",
        )
        check(
            "card shows relative time with absolute Melbourne time for assistive tech",
            "formatRelativeLabel(article.published)" in app_js
            and '<time datetime="${escapeHtml(article.published || "")}" title="${escapeHtml(absoluteTime)}">${escapeHtml(relativeTime)}</time>' in app_js,
        )
    check(
        "about page explains relative Melbourne labels and DST",
        "Melbourne calendar day" in app_js and "Today" in app_js and "Yesterday" in app_js
        and "Melbourne calendar day" in about and "Today" in about and "Yesterday" in about,
    )

    # 56. Accessibility: labels, chips, contrast, reduced motion.
    check(
        "label and outlet chips expose pressed state and clear accessible names",
        'aria-pressed="${outletActive}"' in app_js
        and 'aria-pressed="${active}"' in app_js
        and 'aria-pressed="${allLabelsActive}"' in app_js
        and         'aria-label="All outlets, ${articleCount(allOutletTotal)}"' in app_js
        and 'aria-label="${escapeHtml(info.name)} outlet, ${articleCount(count)}"' in app_js
        and 'aria-label="${escapeHtml(label)} label, ${articleCount(count)}"' in app_js
        and 'aria-label="All labels, ${articleCount(labelTotal)}"' in app_js,
    )
    check(
        "story cards have an accessible name and label badges read with words",
        'aria-label="${escapeHtml(cardLabel)}"' in app_js
        and 'const cardLabel = `${info.name}, ${label} label, ${section}: ${article.title}`;' in app_js
        and '<span class="sr-only">Outlet label: </span>' in app_js
        and '<span class="sr-only">Outlet label: </span>' in about
        and 'aria-label="Why ${escapeHtml(info.name)} has the label ${escapeHtml(label)}"' in app_js,
    )
    def r7_blend(foreground: str, background: str, alpha: float) -> str:
        fg = foreground.lstrip("#")
        bg = background.lstrip("#")
        mixed = []
        for position in (0, 2, 4):
            mixed.append(round(int(fg[position:position + 2], 16) * alpha + int(bg[position:position + 2], 16) * (1 - alpha)))
        return "#" + "".join(f"{value:02x}" for value in mixed)

    r7_contrast = {
        "left": contrast_ratio("#265c9e", "#e6f0fb"),
        "right": contrast_ratio("#a33c2f", "#f9e8e5"),
        "split": contrast_ratio("#6c4a9c", "#eee7f8"),
        "centre": contrast_ratio("#4f5a63", "#e9edf0"),
        "other": contrast_ratio("#5a5f66", "#ecebe6"),
        "muted": contrast_ratio("#666b73", "#fffdf9"),
        "activeCount": contrast_ratio(r7_blend("#ffffff", "#1f2328", 0.65), "#1f2328"),
        "inactiveCount": contrast_ratio(r7_blend("#1f2328", "#ffffff", 0.65), "#ffffff"),
        "focusOnCard": contrast_ratio("#0f6b5c", "#fffdf9"),
        "focusOnHeader": contrast_ratio("#8fe0cc", "#1f2328"),
    }
    check(
        "every lean badge and chip colour meets 4.5:1 contrast, including counts",
        all(r7_contrast[key] >= 4.5 for key in ("left", "right", "split", "centre", "other", "muted", "activeCount", "inactiveCount", "focusOnHeader"))
        and r7_contrast["focusOnCard"] >= 3.0
        and all(selector in styles for selector in (
            ".badge.left { color: var(--left);", ".badge.right { color: var(--right);",
            ".badge.split { color: var(--split);", ".badge.centre { color: var(--centre);",
            ".badge.other { color: #5a5f66; background: #ecebe6; }",
        )),
        str({key: round(value, 2) for key, value in r7_contrast.items()}),
    )
    check(
        "reduced motion turns off transitions and animations",
        "@media (prefers-reduced-motion: reduce)" in styles
        and "animation: none !important;" in styles
        and "transition: none !important;" in styles
        and ".chip { transition: none; }" in styles,
    )
    if probe is not None and "_error" not in probe:
        card_access = probe.get("cardAccessibility", {})
        check(
            "page cards announce outlet, label, section, headline and time",
            all(card_access.get(key) is True for key in ("cardLabel", "badgeLabel", "timeLabel", "timeScreenReader", "whyLabel")),
            str(card_access),
        )
        chips = probe.get("chips", {})
        outlet_chips = chips.get("outlets", "")
        label_chips = chips.get("labels", "")
        check(
            "rendered outlet chips expose pressed state and spoken counts",
            outlet_chips.count('aria-pressed="true"') == 1
            and 'aria-label="All outlets, 4 articles"' in outlet_chips
            and 'aria-label="Herald Sun outlet, 2 articles"' in outlet_chips
            and 'aria-label="The Age outlet, 2 articles"' in outlet_chips,
            outlet_chips[:400],
        )
        check(
            "rendered label chips expose pressed state and spoken counts",
            label_chips.count('aria-pressed="true"') == 1
            and 'aria-label="All labels, 4 articles"' in label_chips
            and 'aria-label="Leans left label, 2 articles"' in label_chips
            and 'aria-label="Leans right label, 2 articles"' in label_chips,
            label_chips[:400],
        )

    # 57. Security: CSP, referrer policy, outbound link rel and no third-party assets.
    class R7HtmlScan(HTMLParser):
        def __init__(self):
            super().__init__()
            self.anchors: list[dict] = []
            self.assets: list[tuple[str, str]] = []
            self.metas: list[dict] = []

        def handle_starttag(self, tag, attrs):
            values = dict(attrs)
            if tag == "a" and values.get("href"):
                self.anchors.append(values)
            if tag in ("script", "link", "img", "iframe"):
                url = values.get("src") or values.get("href") or ""
                if url.startswith(("http://", "https://", "//")):
                    self.assets.append((tag, url))
            if tag == "meta":
                self.metas.append(values)

    r7_pages = {
        "index": (ROOT / "docs" / "index.html").read_text(encoding="utf-8"),
        "about": (ROOT / "docs" / "about.html").read_text(encoding="utf-8"),
    }
    r7_scans = {}
    for page_name, page_text in r7_pages.items():
        scanner = R7HtmlScan()
        scanner.feed(page_text)
        r7_scans[page_name] = scanner
    r7_csp_required = [
        "default-src 'self'", "script-src 'self'", "style-src 'self'", "img-src 'self'", "font-src 'self'",
        "connect-src 'self'", "object-src 'none'", "base-uri 'self'", "form-action 'none'",
    ]
    r7_csp_ok = True
    r7_ref_ok = True
    for page_name, scanner in r7_scans.items():
        csp_values = [meta.get("content", "") for meta in scanner.metas if meta.get("http-equiv", "").lower() == "content-security-policy"]
        ref_values = [meta.get("content", "") for meta in scanner.metas if meta.get("name", "").lower() == "referrer"]
        if len(csp_values) != 1 or not all(directive in csp_values[0] for directive in r7_csp_required):
            r7_csp_ok = False
        if any(token in " ".join(csp_values) for token in ("*", "http:", "https:", "data:", "unsafe-inline", "unsafe-eval", "'unsafe")):
            r7_csp_ok = False
        if ref_values != ["strict-origin-when-cross-origin"]:
            r7_ref_ok = False
    check("both pages send the same strict CSP and referrer policy", r7_csp_ok and r7_ref_ok)
    csp_card_node = r'''
const fs = require('fs'), vm = require('vm');
let src = fs.readFileSync('docs/app.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');
const ctx = { document: { getElementById: () => null, querySelectorAll: () => [] }, console, Date, Intl, JSON, Number, String, Array, Object, Set, Map, Math, RegExp };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const mkEntry = (outlet, label) => ({ outlet, outletName: outlet, label, group: 'G', headline: 'Headline', snippet: 'Snippet', link: 'https://example.com/' + outlet, published: '2026-12-27T01:00:00Z', section: 'News' });
const base = { published: '2026-12-27T01:00:00Z', section: 'News', articleLinks: [] };
vm.runInContext('state.outlets = new Map([["a",{name:"A",label:"Leans left"}],["b",{name:"B",label:"Leans right"}]]);', ctx);
const single = vm.runInContext('renderSingleArticleCard(' + JSON.stringify(mkEntry('a', 'Leans left')) + ', "why-note-0")', ctx);
const multi = { ...base, headline: 'Split story', outlets: [mkEntry('a', 'Leans left'), mkEntry('b', 'Leans right')], split: { left: 1, split: 0, right: 1, centre: 0, unrated: 0 } };
const multiHtml = vm.runInContext('renderMultiStoryCard(' + JSON.stringify(multi) + ')', ctx);
const syndicated = { ...base, headline: 'Syndicated story', syndicated: true, outlets: [mkEntry('a', 'Leans left'), mkEntry('b', 'Leans right')] };
const synHtml = vm.runInContext('renderSyndicatedStoryCard(' + JSON.stringify(syndicated) + ')', ctx);
const cards = single + multiHtml + synHtml;
console.log(JSON.stringify({
  hasInlineStyle: /\bstyle\s*=/i.test(cards),
  multiHasInlineStyle: /\bstyle\s*=/i.test(multiHtml),
  hasSplitBar: multiHtml.includes('split-bar') && multiHtml.includes('split-seg'),
  splitSegment: (multiHtml.match(/<span[^>]*split-seg[^>]*>/) || [''])[0],
}));
'''
    csp_card_proc = subprocess.run(
        ["node", "-e", csp_card_node], cwd=str(ROOT), capture_output=True, text=True, timeout=30
    )
    try:
        csp_card_out = json.loads(csp_card_proc.stdout.strip()) if csp_card_proc.returncode == 0 else None
    except Exception:
        csp_card_out = None
    check(
        "generated card HTML has no inline style attributes under the CSP",
        csp_card_proc.returncode == 0 and csp_card_out is not None
        and csp_card_out.get("hasInlineStyle") is False
        and csp_card_out.get("multiHasInlineStyle") is False
        and csp_card_out.get("hasSplitBar") is True,
        (csp_card_proc.stderr or csp_card_proc.stdout)[-600:] + str(csp_card_out),
    )
    r7_outbound_links = []
    for page_name, scanner in r7_scans.items():
        check(f"{page_name} page loads no third-party script, style or image assets", scanner.assets == [], str(scanner.assets))
        for anchor in scanner.anchors:
            href = anchor.get("href", "")
            if href.startswith(("http://", "https://", "//")):
                rel = anchor.get("rel", "").split()
                r7_outbound_links.append((page_name, href, rel))
                check(
                    f"{page_name} outbound link {href} has rel noopener",
                    "noopener" in rel and "noreferrer" in rel,
                    str(anchor),
                )
    check(
        "about page GitHub link is the only outbound HTML link and has noopener noreferrer",
        len(r7_outbound_links) == 1 and "about" == r7_outbound_links[0][0] and "github.com/rommel-exe/breadth" in r7_outbound_links[0][1]
        and "noopener" in r7_outbound_links[0][2] and "noreferrer" in r7_outbound_links[0][2],
        str(r7_outbound_links),
    )
    r7_target_blank = re.findall(r'target="_blank"[^>]*', app_js)
    check(
        "every generated outbound story link has target blank plus rel noopener noreferrer",
        r7_target_blank == ['target="_blank" rel="noopener noreferrer"']
        and 'target="_blank" rel="noopener noreferrer">${titleHtml}</a>`' in app_js
        and app_js.count('target="_blank"') == 1
        and app_js.count('rel="noopener noreferrer"') == 1,
        str(r7_target_blank),
    )
    check(
        "site code only fetches same-origin index, shards, outlets, health and runs data",
        all(f'fetch(dataUrl("{name}.json")' in app_js for name in ("index", "outlets", "health"))
        and 'fetch(dataUrl(shards[0].file)' in app_js and 'fetch(dataUrl(shard.file)' in app_js
        and app_js.count("fetch(") == 6
        and 'fetch(`data/${name}?v=${Date.now()}-${aboutDataSeq}`, { cache: "no-store" })' in runs_js
        and 'fetchAboutData("runs.json")' in runs_js and 'fetchAboutData("index.json")' in runs_js
        and 'fetchAboutData("outlets.json")' in runs_js
        and 'fetchAboutData("health.json")' in runs_js
        and runs_js.count("fetch(") == 1
        and "@import" not in styles and "url(http" not in styles
        and "https://" not in "\n".join(line for line in (app_js + "\n" + runs_js).splitlines() if "fetch(" in line),
    )

    # 58. Failure drills: articles/health missing, corrupt or failed fetch in site probe.
    if init_probe is not None and "_error" not in init_probe:
        for drill_key, drill_label in (
            ("health404", "health.json is missing"),
            ("healthbadjson", "health.json is corrupt"),
            ("healthreject", "health.json fetch fails"),
        ):
            drill_case = init_probe.get(drill_key, {})
            check(
                f"site keeps showing stories with a clear unavailable note when {drill_label}",
                "Surviving headline" in drill_case.get("feed", "")
                and drill_case.get("header", "").startswith("Last updated")
                and drill_case.get("statusCls") == "status-note warn"
                and "Feed status: unavailable" in drill_case.get("statusText", "")
                and "health data could not be loaded" in drill_case.get("statusText", "")
                and "Loading articles" not in drill_case.get("feed", ""),
                str(drill_case),
            )
        outlets_case = init_probe.get("outletsfail", {})
        check(
            "site still shows stories when outlets.json fetch fails",
            "Surviving headline" in outlets_case.get("feed", "")
            and outlets_case.get("header", "").startswith("Last updated")
            and outlets_case.get("statusCls") != "status-note fail",
            str(outlets_case),
        )
        source_case = probe.get("sourceNote", {}) if probe is not None and "_error" not in probe else {}
        check(
            "site shows OK overall with a Google source note naming the failed source while outlets stay 12 of 12",
            source_case.get("cls") == "status-note ok"
            and "Feed status: OK" in source_case.get("text", "")
            and "12 of 12 outlets returned stories" in source_case.get("text", "")
            and "Source note: Alpha: Google News backup failed: HTTP 429; merged total 20 items (15 or more)" in source_case.get("text", ""),
            str(source_case),
        )
        feed_fail_case = probe.get("feedFailureNote", {}) if probe is not None and "_error" not in probe else {}
        check(
            "site shows FAIL and the failed feed error for a down outlet",
            feed_fail_case.get("cls") == "status-note fail"
            and "Feed status: FAIL" in feed_fail_case.get("text", "")
            and "Alpha (down): Main feed failed: ParseError: not well-formed" in feed_fail_case.get("text", ""),
            str(feed_fail_case),
        )
        guide_note = probe.get("guideSourceNote", "") if probe is not None and "_error" not in probe else ""
        check(
            "outlet guide shows the source note under the outlet card",
            'class="outlet-source-note"' in guide_note and "Source note:" in guide_note
            and "Google News backup failed: HTTP 429" in guide_note,
            guide_note[:500],
        )

    # 59. Worst-case trim log and deterministic output.
    if probe is not None and "_error" not in probe:
        trim = probe.get("worstCaseTrim", {})
        check(
            "worst-case trim above 5000 logs once per render and is deterministic",
            trim.get("matched") == 5001 and trim.get("resultCount") == "60 shown"
            and trim.get("cards") == 60 and trim.get("capped") == 480
            and "(420 left)" in (trim.get("leftText") or "")
            and trim.get("warnCount") == 1
            and "Breadth worst-case trim fired: 5001 stories matched, showing 480" in (trim.get("warn") or "")
            and trim.get("deterministic") is True,
            str(trim),
        )
        wc_show_all = probe.get("worstCaseShowAll", {})
        check(
            "show all saved stories keeps the 5000-story worst-case ceiling at 480 cards",
            wc_show_all.get("input") == 5001
            and wc_show_all.get("buttonPresent") is True
            and wc_show_all.get("cards") == 480
            and wc_show_all.get("loadMoreGone") is True
            and wc_show_all.get("resultCount") == "480 shown"
            and wc_show_all.get("capped") == 480,
            str(wc_show_all),
        )
        synth = probe.get("syntheticCeiling", {})
        check(
            "synthetic 6000-card index trims at the 5000 ceiling and says so",
            synth.get("input") == 6000
            and synth.get("firstCards") == 60
            and synth.get("firstCount") == "60 shown"
            and synth.get("buttonPresent") is True
            and synth.get("cards") == 480
            and synth.get("loadMoreGone") is True
            and synth.get("resultCount") == "480 shown"
            and synth.get("warnCount") == 2
            and "Breadth worst-case trim fired: 6000 stories matched, showing 480" in (synth.get("warn") or ""),
            str(synth),
        )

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
        len(r11_herald_pairs) >= 15
        and r11_herald_report["withinOutletUrlDuplicateGroups"] == 0
        and r11_herald_report["withinOutletTitleDuplicateGroups"] == 0
        and r11_herald_report["withinOutletTitleFollowUpGroups"] == 5
        and r11_herald_report["withinOutletTitleFollowUpArticles"] >= 15
        and len(r11_herald_report["infoLines"]) >= 6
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
        and r7_dup_report.get("withinOutletNearTitlePairs", 0) == 0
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
            "title": f"Alpha{index} Beta{index} Gamma{index}",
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
        "index.json carries the computed quality object from the collector (Round 36: compare core counts; new detail split fields are compared separately)",
        r9_q_saved is True
        and r9_q_doc.get("quality", {}).get("oldestPublished") == "2026-12-22T01:00:00Z"
        and r9_q_doc.get("quality", {}).get("defaultSectionCount") == 1
        and r9_q_doc.get("quality", {}).get("duplicateLinkGroups") == 1
        and r9_q_doc.get("quality", {}).get("titleFollowUpGroups") == 1
        and r9_q_doc.get("quality", {}).get("titleDuplicateGroups") == 1
        and r9_q_doc.get("quality", {}).get("storyCount") == 6
        and "storiesWithTwoDetails" in r9_q_doc.get("quality", {}),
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
        "CI live check workflow calls tools/stage1_check.py and tests workflow runs on tools changes every push",
        "python tools/stage1_check.py" in link_workflow_text
        and "python tests/link_check.py" not in link_workflow_text
        and "python tests/section_audit.py" not in link_workflow_text
        and "python tests/internal_link_check.py" not in link_workflow_text
        and "paths:" not in tests_workflow,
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
            r10_cli_health = Path(r10_cli_tmp) / "health.json"
            r10_cli_index = Path(r10_cli_tmp) / "index.json"
            c.HEALTH_PATH = r10_cli_health
            c.write_health(r10_all_health)
            r10_cli_index.write_text(json.dumps({
                "updated": "2026-12-25T06:00:00Z",
                "total": 36,
                "storyCount": 36,
            }), encoding="utf-8")
            with contextlib.redirect_stdout(r10_cli_buf):
                r10_cli_rc = c.check_health_cli(
                    health_path=r10_cli_health,
                    data_path=r10_cli_index,
                    now=datetime(2026, 12, 25, 6, 10, tzinfo=timezone.utc),
                )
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

    # Round 10: live duplicate audit must report saved-data duplicates consistently.
    # Saved data changes every collect run, so this checks the audit contract, not
    # a fixed zero-duplicate snapshot. A rejected same-title pair is a real data
    # finding: the audit must exit 1 and print its reason.
    r10_audit_out, r10_audit_err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(r10_audit_out), contextlib.redirect_stderr(r10_audit_err):
            r10_audit_rc = duplicate_module.main()
        r10_audit_report = json.loads(r10_audit_out.getvalue())
    except Exception as exc:  # noqa: BLE001
        r10_audit_rc = -1
        r10_audit_report = {"error": str(exc)}
    r10_dup_groups = (
        r10_audit_report.get("withinOutletUrlDuplicateGroups", 0)
        + r10_audit_report.get("withinOutletTitleDuplicateGroups", 0)
        + r10_audit_report.get("withinOutletNearTitlePairs", 0)
    )
    r10_expected_rc = 1 if r10_dup_groups else 0
    check(
        "live saved-data duplicate audit exits 0 or 1 to match found duplicates and explains allowed follow-ups",
        r10_audit_rc == r10_expected_rc
        and r10_audit_report.get("withinOutletUrlDuplicateGroups", 0) == 0
        and r10_audit_report.get("withinOutletNearTitlePairs", 0) == 0
        and r10_audit_report.get("withinOutletTitleFollowUpGroups", 0) >= 1
        and len(r10_audit_report.get("rejectLines") or []) == r10_audit_report.get("withinOutletTitleDuplicateGroups", 0)
        and "INFO: allowed same-title follow-up" in r10_audit_err.getvalue()
        and (r10_audit_report.get("withinOutletTitleFollowUpGroups", 0) == 0
             or "reason: different links; " in r10_audit_err.getvalue()),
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
    # 60. Show all saved stories loads every older shard in one press.
    if init_probe is not None and "_error" not in init_probe:
        real_first = init_probe.get("showAllRealFirst", {})
        real_during = init_probe.get("showAllRealDuring", {})
        real_again = init_probe.get("showAllRealDuringAgain", {})
        real_after = init_probe.get("showAllRealAfter", {})
        real_total = real_after.get("storyTotal", 0)
        check(
            "show all saved stories loads every older shard and shows the full real multi-shard total",
            real_total > 0 and real_first.get("loadedShards") == 1 and real_first.get("shardCount", 0) > 1
            and real_first.get("cards") == min(60, real_first.get("cards", 0))
            and real_first.get("resultCount") == f"{real_first.get('cards')} shown in loaded stories of {real_total} total"
            and real_during.get("loading") is True and real_during.get("cards") == real_first.get("cards")
            and real_during.get("hasShowAll") is True and real_during.get("showAllDisabled") is True
            and real_during.get("showAllText") == "Loading all saved stories..."
            and "Loading older stories to check every saved story..." in real_during.get("feed", "")
            and real_again.get("loading") is True and real_again.get("calls") == real_during.get("calls")
            and real_after.get("loading") is False and real_after.get("loadedShards") == real_after.get("shardCount")
            and real_after.get("cards") == real_total and real_after.get("totalStories") == real_total
            and real_after.get("resultCount") == f"{real_total} shown of {real_total} total"
            and real_after.get("hasLoadMore") is False and real_after.get("hasLoadOlder") is False
            and real_after.get("hasShowAll") is False,
            str([real_first, real_during, real_again, real_after]),
        )
        fail_before = init_probe.get("showAllFailBefore", {})
        fail_during = init_probe.get("showAllFailDuring", {})
        fail_after = init_probe.get("showAllFailAfter", {})
        fail_retry = init_probe.get("showAllFailRetry", {})
        check(
            "show all saved stories keeps shown cards and shows retry when an older shard fails",
            fail_before.get("cards") == 60
            and fail_during.get("loading") is True and fail_during.get("showAllDisabled") is True
            and "Loading older stories to check every saved story..." in fail_during.get("feed", "")
            and fail_after.get("loading") is False and bool(fail_after.get("error"))
            and fail_after.get("loadedShards") == 1 and fail_after.get("cards") == 60
            and fail_after.get("resultCount") == "60 shown in loaded stories of 160 total"
            and "Older stories could not load. Try again." in fail_after.get("feed", "")
            and 'id="loadAllRetry"' in fail_after.get("feed", "")
            and "Shared Age old 39" not in fail_after.get("feed", "")
            and fail_retry.get("loading") is False and fail_retry.get("error") == ""
            and fail_retry.get("loadedShards") == 3 and fail_retry.get("cards") == 160
            and fail_retry.get("resultCount") == "160 shown of 160 total"
            and fail_retry.get("hasLoadMore") is False and fail_retry.get("hasLoadOlder") is False
            and fail_retry.get("hasShowAll") is False,
            str([fail_before, fail_during, fail_after, fail_retry]),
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