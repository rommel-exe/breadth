#!/usr/bin/env python3
"""Stored feed-summary fallback rows for cards without body text.

The collector stores the RSS description in ``article['summary']`` with
``summarySource == 'feed'``.  This helper exposes that existing text as an
optional body-text-style row so report tools can test it as a field source.
It is opt-in and does not change the default grouping path.
"""
from __future__ import annotations


def build_feed_summary_rows(articles, sidecar=None, outlets=None):
    """Return rows keyed by link for articles with no readable body text.

    A row uses the stored ``summary`` field (the RSS description/standfirst).
    Links with a readable sidecar row are skipped.  ``outlets`` optionally
    limits the result to a set of outlet ids.
    """
    sidecar = sidecar or {}
    rows = {}
    wanted = set(outlets) if outlets else None
    for article in articles or []:
        link = article.get('link')
        if not link:
            continue
        outlet = article.get('outlet')
        if wanted is not None and outlet not in wanted:
            continue
        row = sidecar.get(link)
        if row and row.get('status') == 'ok' and str(row.get('text') or '').strip():
            continue
        summary = str(article.get('summary') or '').strip()
        if not summary:
            continue
        rows[link] = {
            'link': link,
            'outlet': outlet,
            'status': 'ok',
            'httpStatus': None,
            'title': article.get('title'),
            'published': article.get('published'),
            'text': summary,
            'textChars': len(summary),
            'textKind': 'feed_summary',
            'reason': 'feed_summary',
            'sourceField': 'summary',
            'summarySource': article.get('summarySource'),
        }
    return rows
