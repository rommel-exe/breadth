#!/usr/bin/env python3
"""Typed field extractors over stored article body text.

This module reads the stored body-text sidecar rows.  It uses rules on text
spans only: alias/typed entity scans, place hierarchy checks, action regexes,
explicit date patterns and victim-count patterns.  It never calls a model and
never invents a value from a missing span.  Every returned field carries the
short source sentence and a weak flag for standfirst-only rows.
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

try:
    from . import event as E
    from .place_hierarchy import normalize_place_key, place_known, places_conflict
except ImportError:  # direct import when collector/ is on sys.path
    import event as E
    from place_hierarchy import normalize_place_key, place_known, places_conflict

ROOT = Path(__file__).resolve().parents[1]
SIDECAR_DIR = ROOT / 'docs' / 'data' / 'bodytext'
DEFAULT_SIDECAR = SIDECAR_DIR / '2026-12-29.jsonl.gz'


def sidecar_files(directory=None) -> list[Path]:
    folder = Path(directory) if directory else SIDECAR_DIR
    return sorted(folder.glob('*.jsonl.gz')) if folder.exists() else []

MONTHS = {m: i for i, m in enumerate(
    ['january', 'february', 'march', 'april', 'may', 'june', 'july',
     'august', 'september', 'october', 'november', 'december'], 1)}
WORD_COUNTS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
    'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
}
NON_PLACE_WORDS = {
    'electrolux', 'bunnings', 'socceroos', 'david_jones', 'qantas',
    'janus', 'chariot_resources', 'harvey_norman', 'hawthorn_hawks',
}
PERSON_STOP = {
    'christmas', 'day', 'boxing', 'new', 'year', 'sunday', 'monday', 'who', 'boy', 'girl', 'aussies',
    'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'january',
    'february', 'march', 'april', 'may', 'june', 'july', 'august',
    'september', 'october', 'november', 'december', 'australia', 'israel',
    'victoria', 'queensland', 'perth', 'sydney', 'melbourne', 'brisbane',
}
ORG_SUFFIX_RE = re.compile(
    r'\b(?:Ltd|Limited|Pty|Inc|Corp|Corporation|Company|Group|Council|Court|'
    r'Police|Commission|University|Institute|Association|Party|Ministry|'
    r'Government|Fund|Bank|Association)\b')


def load_sidecar(path=None) -> dict:
    """Load sidecar rows keyed by link; no path loads every per-day file."""
    if path is None:
        targets = sidecar_files()
    else:
        target = Path(path)
        targets = sidecar_files(target) if target.is_dir() else [target]
    rows = {}
    for target in targets:
        with gzip.open(target, 'rt', encoding='utf-8') as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                link = row.get('link') or row.get('url')
                if not link:
                    continue
                if not row.get('link'):
                    row = dict(row, link=link)
                rows[link] = row
    return rows


def is_weak(row: dict) -> bool:
    """Standfirst-only rows are weak evidence.

    The sidecar branch is being relabelled with textKind=standfirst; until
    that field is present, the 31 short rows under 250 chars match the 31
    standfirst-only rows (63-187 chars).
    """
    kind = row.get('textKind')
    if kind:
        low = str(kind).lower()
        if low in ('full', 'body'):
            return False
        if low in ('standfirst', 'none'):
            return True
        return low == 'standfirst'
    return len(str(row.get('text') or '').strip()) < 250


def split_sentences(text: str) -> list[str]:
    text = str(text or '').replace('\r', ' ').replace('\n', ' ')
    parts = re.split(r'(?<=[.!?])\s+', text)
    out = []
    for part in parts:
        part = re.sub(r'\s+', ' ', part).strip()
        if part:
            out.append(part)
    return out


def _quote(sentence: str, limit: int = 220) -> str:
    sentence = re.sub(r'\s+', ' ', str(sentence or '')).strip()
    if len(sentence) <= limit:
        return sentence
    return sentence[:limit - 1].rstrip() + '…'


def _field(value, sentence, weak):
    return {'value': value, 'sentence': _quote(sentence), 'weak': bool(weak)}


PLACE_ADJECTIVES = {
    'australian', 'american', 'british', 'israeli', 'french', 'chinese',
    'japanese', 'indian', 'ukrainian', 'russian', 'german', 'italian',
    'spanish', 'canadian', 'european', 'african', 'asian', 'cuban',
}


def _extract_subject(sentences, aliases, weak):
    """Pick a named person/team/org from the lead sentence only."""
    if not sentences:
        return None
    sent = sentences[0]
    cands = []
    for match in aliases.scan(sent):
        typ = match.get('type')
        key = match.get('canonical') or match.get('key')
        surface = match.get('surface') or ''
        if typ not in ('person', 'team', 'organisation'):
            continue
        if not key or key in E.GENERIC_SUBJECTS or not surface:
            continue
        if place_known(normalize_place_key(surface)):
            continue
        cands.append((match.get('start') or 0, typ, key, surface))
    # Proper-name span: organisation with a legal/company suffix.
    m = re.search(r'\b([A-Z][A-Za-z&.\'-]*(?:\s+[A-Z][A-Za-z&.\'-]*){0,4})\s+'
                  r'(?:Ltd|Limited|Pty|Inc|Corp|Corporation|Company|Group|Council|'
                  r'Court|Commission|University|Institute|Association)\b', sent)
    if m:
        surface = m.group(1).strip()
        key = normalize_place_key(surface)
        if not place_known(key) and surface.lower() not in {'the', 'a', 'an'}:
            cands.append((m.start(1), 'organisation', key, surface))
    # Proper-name span: named person with two or three capitalised name tokens.
    for pm in re.finditer(r"\b([A-Z][a-z]+(?:[-’'][A-Z]?[a-z]+)*(?:\s+[A-Z][a-z]+(?:[-’'][A-Z]?[a-z]+)*){1,2})\b", sent):
        surface = pm.group(1).strip()
        if surface.lower().startswith('the '):
            continue
        toks = [t.lower().strip(".,'’") for t in surface.split()]
        if not toks or any(t in PERSON_STOP for t in toks):
            continue
        key = normalize_place_key(surface)
        if place_known(key) or key in NON_PLACE_WORDS or ORG_SUFFIX_RE.search(surface):
            continue
        cands.append((pm.start(1), 'person', key, surface))
    if not cands:
        return None
    cands.sort(key=lambda x: x[0])
    _, typ, key, surface = cands[0]
    return _field({'type': typ, 'key': key, 'surface': surface}, sent, weak)


def _extract_place(sentences, aliases, weak):
    candidates = []
    for si, sent in enumerate(sentences):
        for match in aliases.scan(sent):
            typ = match.get('type')
            if typ not in ('place', 'country', 'waterway'):
                continue
            key = normalize_place_key(match.get('canonical') or match.get('key'))
            surface = match.get('surface') or ''
            if not key or not place_known(key) or key in NON_PLACE_WORDS:
                continue
            if surface.lower() in PLACE_ADJECTIVES:
                continue
            if surface == 'us' and 'US' not in sent:
                continue
            alias_type = aliases.surface_type.get(surface.lower())
            if alias_type in ('team', 'organisation', 'person', 'role'):
                continue
            candidates.append((si, match.get('start') or 0, key, surface, typ, sent))
        # Typed prepositional place span for hierarchy-known cities not in aliases.
        for pm in re.finditer(r"\b(?:in|at|from|to|near|outside|across|into)\s+([A-Z][A-Za-z]+)(?:['’]s)?\b", sent):
            surface = pm.group(1)
            key = normalize_place_key(surface)
            if not place_known(key) or key in NON_PLACE_WORDS:
                continue
            if surface.lower() in PLACE_ADJECTIVES or surface.lower() in PERSON_STOP:
                continue
            alias_type = aliases.surface_type.get(surface.lower())
            if alias_type in ('team', 'organisation', 'person', 'role'):
                continue
            candidates.append((si, pm.start(1), key, surface, 'place', sent))
    if not candidates:
        return None
    # Prefer the earliest specific (non-broad, non-waterway) place in text order.
    specific = [c for c in candidates if c[2] not in E.BROAD_PLACES and not E.is_waterway_place(c[2])]
    chosen = sorted(specific or candidates, key=lambda c: (c[0], c[1]))[0]
    _, _, key, surface, typ, sent = chosen
    return _field({'key': key, 'surface': surface, 'type': 'country' if typ == 'country' else 'place'}, sent, weak)


def _extract_day(sentences, row, weak):
    year = str(row.get('published') or row.get('fetchedAt') or '')[:4]
    if not re.fullmatch(r'\d{4}', year or ''):
        year = '2026'
    title_tokens = {t for t in re.findall(r'[a-z]{4,}', str(row.get('title') or '').lower())
                    if t not in {'with', 'from', 'that', 'this', 'after', 'over', 'says', 'said'}}
    for sent in sentences:
        low = sent.lower()
        if title_tokens and not (title_tokens & set(re.findall(r'[a-z]{4,}', low))):
            continue
        m = re.search(r'\b(20\d{2})-(\d{2})-(\d{2})\b', sent)
        if m:
            return _field(f'{m.group(1)}-{m.group(2)}-{m.group(3)}', sent, weak)
        m = re.search(r'\b(' + '|'.join(MONTHS) + r')\s+(\d{1,2})(?:st|nd|rd|th)?\b', sent, re.I)
        if m:
            return _field(f'{year}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}', sent, weak)
        m = re.search(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+(' + '|'.join(MONTHS) + r')\b', sent, re.I)
        if m:
            return _field(f'{year}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}', sent, weak)
    return None


def _extract_action(sentences, actions, weak):
    # Use the closed action table on the first three sentences only.
    for sent in sentences[:3]:
        for act in actions:
            try:
                if re.search(act['actionRegex'], sent, re.I):
                    return _field(act['id'], sent, weak)
            except re.error:
                continue
    return None


def _extract_victim_count(sentences, weak):
    num = r'(one|two|three|four|five|six|seven|eight|nine|ten|\d+)'
    people = r'(?:people|men|women|children|victims|drivers|workers|swimmers|players|civilians|pedestrians)'
    pats = [
        re.compile(r'\b' + num + r'\s+' + people + r'\b(?:\s+\w+){0,5}\s+(?:were\s+|have\s+been\s+)?(?:killed|dead|died|injured|hospitalised|hospitalized|wounded|hurt)\b', re.I),
        re.compile(r'\b(?:killed|injured|hospitalised|hospitalized|wounded|hurt)\s+' + num + r'\b', re.I),
        re.compile(r'\bfamily[- ]of[- ]' + num + r'\b', re.I),
    ]
    for sent in sentences:
        for rx in pats:
            m = rx.search(sent)
            if not m:
                continue
            raw = m.group(1).lower()
            val = int(raw) if raw.isdigit() else WORD_COUNTS.get(raw)
            if val is not None:
                return _field(val, sent, weak)
    return None


def extract_fields(row: dict, aliases=None, actions=None) -> dict:
    """Return subject, place, day, action and victim_count from stored text.

    Each value is either None (text does not state it) or
    {'value', 'sentence', 'weak'}.  Values come only from typed span rules.
    """
    aliases = aliases or E.load_aliases()
    actions = actions or E.load_actions()
    text = str(row.get('text') or '')
    weak = is_weak(row)
    if not text.strip():
        return {k: None for k in ('subject', 'place', 'day', 'action', 'victim_count')}
    sentences = split_sentences(text)
    return {
        'subject': _extract_subject(sentences, aliases, weak),
        'place': _extract_place(sentences, aliases, weak),
        'day': _extract_day(sentences, row, weak),
        'action': _extract_action(sentences, actions, weak),
        'victim_count': _extract_victim_count(sentences, weak),
    }
