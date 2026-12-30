#!/usr/bin/env python3
"""Review 25 evidence-tie merge rule and blast-radius guard.

The rule is deliberately a list of named, printable conditions, not a score.
A pair may merge on disagreeing fields only when a tie is printed:

  T1 tie_shared_full_person_name / tie_shared_org_name
  T2 tie_shared_venue_or_address / tie_shared_unusual_number
  T3 tie_text_subject_alias_sentence (both forms in one stored body sentence)

Action disagreement is allowed only for a tested action-compat or stage pair,
or when the tie fires.  Day disagreement is allowed only inside the tested
stage window, or inside a two-day window when the tie fires.  The rule never
overrides a hard veto (place/object/victim/waterway/piece veto).
"""
from __future__ import annotations

import re

RARE_STRING_MAX_RECORDS = 20
DAY_STAGE_WINDOW = 2

PERSON_STOP = {
    'the', 'a', 'an', 'and', 'or', 'of', 'to', 'in', 'on', 'for', 'at', 'by',
    'with', 'from', 'is', 'are', 'was', 'were', 'as', 'after', 'before',
    'over', 'under', 'new', 'old', 'first', 'last', 'next', 'this', 'that',
    'he', 'she', 'his', 'her', 'their', 'its', 'it', 'we', 'you', 'they',
    'christmas', 'boxing', 'day', 'year', 'sunday', 'monday', 'tuesday',
    'wednesday', 'thursday', 'friday', 'saturday', 'january', 'february',
    'march', 'april', 'may', 'june', 'july', 'august', 'september',
    'october', 'november', 'december', 'australia', 'australian', 'american',
    'british', 'victoria', 'queensland', 'perth', 'sydney', 'melbourne',
    'brisbane', 'south', 'north', 'east', 'west', 'police', 'commission',
    'court', 'council', 'government', 'ministry', 'group', 'company',
    'corporation', 'university', 'institute', 'association', 'party',
}

_NAME_TOKEN = r"(?:[A-Z][a-z]+|[A-Z]{2,3})"
_FULL_NAME_RE = re.compile(r"\b" + _NAME_TOKEN + r"(?:\s+" + _NAME_TOKEN + r"){1,2}\b")
_ORG_RE = re.compile(
    r"\b(?:[A-Z][A-Za-z&.'’-]+\s+){0,4}(?:Police|Council|Court|Commission|"
    r"University|Institute|Association|Party|Ministry|Government|Group|"
    r"Company|Corporation)\b")
_ADDRESS_RE = re.compile(
    r"\b\d{1,5}\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,3}\s+"
    r"(?:Street|St|Road|Rd|Avenue|Ave|Lane|Drive|Tce|Terrace|Close|Court|"
    r"Place|Pde|Parade|Highway|Hwy)\b")
_VENUE_RE = re.compile(
    r"\b(?:[A-Z][A-Za-z&.'’-]+\s+){1,4}"
    r"(?:Arena|Stadium|Park|Ground|Oval|Hall|Centre|Center|Theatre|Cinema|Mall)\b")
_NUMBER_RE = re.compile(
    r"(?:\$|A\$|US\$)?\d[\d,]*(?:\.\d+)?\s*"
    r"(?:million|billion|bn|m|%|per cent|officers?|people|children|patients?|"
    r"residents?|victims?|stores?|suburbs?|jobs?|fans?|wounded|injured|killed)\b",
    re.I)


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9$%]+", " ", str(s or "").lower()).strip()


def record_corpus(rec: dict) -> str:
    parts = [str(rec.get('title') or ''), str(rec.get('summary') or '')]
    for key in ('bodyText', 'articleText', 'text'):
        val = rec.get(key)
        if val:
            parts.append(str(val))
    return ' '.join(p for p in parts if p)


def record_body(rec: dict) -> str:
    for key in ('bodyText', 'articleText', 'text'):
        val = rec.get(key)
        if val:
            return str(val)
    return ''


def _tie_candidates(rec: dict, aliases=None) -> dict[str, set[str]]:
    """Return rare-string candidates extracted from one record's text."""
    from event import place_known, normalize_place_key
    text = record_corpus(rec)
    out = {
        'full_person_name': set(),
        'org_name': set(),
        'venue_or_address': set(),
        'unusual_number': set(),
    }
    for m in _FULL_NAME_RE.finditer(text):
        surface = m.group(0).strip()
        toks = [t.lower().strip(".,'’") for t in surface.split()]
        if not toks or any(t in PERSON_STOP for t in toks):
            continue
        key = _norm(surface)
        if not key or place_known(normalize_place_key(surface)):
            continue
        if any(t in {'commission', 'court', 'council', 'government', 'ministry',
                     'group', 'company', 'corporation', 'university', 'institute',
                     'association', 'party', 'police'} for t in toks):
            continue
        if len(key) < 5:
            continue
        out['full_person_name'].add(key)
    for m in _ORG_RE.finditer(text):
        surface = m.group(0).strip()
        toks = [t.lower().strip(".,'’") for t in surface.split()]
        if len(toks) < 2 or any(t in {'the', 'a', 'an'} for t in toks):
            continue
        key = _norm(surface)
        if key and len(key) >= 8:
            out['org_name'].add(key)
    for rx in (_ADDRESS_RE, _VENUE_RE):
        for m in rx.finditer(text):
            surface = m.group(0).strip()
            toks = [t.lower() for t in surface.split()]
            if len(toks) >= 2:
                out['venue_or_address'].add(_norm(surface))
    for m in _NUMBER_RE.finditer(text):
        raw = m.group(0).strip()
        nums = re.findall(r'\d[\d,]*(?:\.\d+)?', raw)
        try:
            val = float(nums[0].replace(',', '')) if nums else 0
        except ValueError:
            val = 0
        # A bare one- or two-digit count is too common unless it has a unit/currency.
        if val < (3 if not re.search(r'[$%]|million|billion|bn|per cent', raw, re.I) else 1):
            continue
        out['unusual_number'].add(_norm(raw))
    return out


def candidate_tie_counts(records: list[dict], aliases=None) -> dict[tuple[str, str], int]:
    """Count how many records carry each candidate tie string (rarity gate)."""
    counts = {}
    for rec in records:
        for kind, vals in _tie_candidates(rec, aliases).items():
            for val in vals:
                counts[(kind, val)] = counts.get((kind, val), 0) + 1
    return counts


def rare_string_ties(a: dict, b: dict, tie_counts=None, aliases=None,
                     max_records: int = RARE_STRING_MAX_RECORDS) -> list[dict]:
    ca = _tie_candidates(a, aliases)
    cb = _tie_candidates(b, aliases)
    found = []
    for kind in ('full_person_name', 'org_name', 'venue_or_address', 'unusual_number'):
        for val in sorted(ca[kind] & cb[kind]):
            if tie_counts is not None:
                cnt = tie_counts.get((kind, val), 0)
                if cnt <= 0 or cnt > max_records:
                    continue
            found.append({'condition': 'tie_shared_' + kind, 'kind': kind, 'value': val})
    return found


def _subject_full_surface(rec: dict) -> str:
    subj = rec.get('subject') or {}
    if (subj.get('type') or '') not in ('person', 'organisation'):
        return ''
    surface = str(subj.get('surface') or '').replace('_', ' ').strip()
    if not surface:
        surface = str(subj.get('key') or '').replace('_', ' ').strip()
    return surface


def text_subject_alias_ties(a: dict, b: dict) -> list[dict]:
    """A stored body sentence names the full form and the short form (T3)."""
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    if not sa.get('key') or not sb.get('key'):
        return []
    if (sa.get('type'), sa.get('key')) == (sb.get('type'), sb.get('key')):
        return []
    sa_surf, sb_surf = _subject_full_surface(a), _subject_full_surface(b)
    if not sa_surf or not sb_surf:
        return []
    a_toks, b_toks = sa_surf.split(), sb_surf.split()
    pairs = []
    if len(a_toks) >= 2 and len(b_toks) == 1:
        pairs.append((sa_surf, b_toks[0], b))
    if len(b_toks) >= 2 and len(a_toks) == 1:
        pairs.append((sb_surf, a_toks[0], a))
    out = []
    for full, short, holder in pairs:
        full_toks = full.split()
        if len(short) < 3 or short.lower() not in {t.lower().strip(".,'’") for t in full_toks}:
            continue
        surf_to_key = {t.lower().strip(".,'’"): k for t, k in zip(full_toks, [full] * len(full_toks))}
        # Prefer the surname (last token) of the full name.
        if short.lower() != full_toks[-1].lower().strip(".,'’"):
            continue
        body = record_body(holder)
        for sent in re.split(r'(?<=[.!?])\s+', body):
            if re.search(r'\b' + re.escape(full) + r'\b', sent, re.I) and \
                    re.search(r'\b' + re.escape(short) + r'\b', sent, re.I):
                out.append({'condition': 'tie_text_subject_alias_sentence',
                            'short': short, 'full': full,
                            'sentence': re.sub(r'\s+', ' ', sent).strip()[:240]})
                break
    return out


def _day_iso(rec: dict) -> str:
    return str((rec.get('day') or {}).get('iso') or '')[:10]


def _day_distance(a: str, b: str) -> int:
    import datetime as _dt
    try:
        da = _dt.date.fromisoformat(a)
        db = _dt.date.fromisoformat(b)
        return abs((da - db).days)
    except Exception:
        return 999


def _action_compat_table() -> set[tuple[str, str]]:
    import event as E
    return set(E.ACTION_COMPAT_PAIRS) | set(E.STAGE_AFTERMATH_PAIRS)


def tie_pair_decision(a: dict, b: dict, tie_counts=None, aliases=None,
                      max_records: int = RARE_STRING_MAX_RECORDS):
    """Return {'ok': True, 'route': ..., 'conditions': [...]} or None.

    The new rule is only invoked on blocked pairs; it requires a printed tie.
    It allows missing action/subject only when the tie itself is present.
    """
    import event as E
    if not a or not b:
        return None
    pa, pb = a.get('pieceType') or 'straight_news', b.get('pieceType') or 'straight_news'
    if pa in ('opinion', 'analysis', 'live_blog') or pb in ('opinion', 'analysis', 'live_blog'):
        return None
    if a.get('pieceType') and b.get('pieceType') and a.get('pieceType') != b.get('pieceType'):
        return None

    ties = rare_string_ties(a, b, tie_counts, aliases, max_records)
    ties += text_subject_alias_ties(a, b)
    if not ties:
        return None

    conditions = [f"tie:{t['condition']}:{t.get('value') or (t.get('short', '') + '=' + t.get('full', ''))}"
                  for t in ties]

    # Action condition.
    aa, bb = a.get('action') or '', b.get('action') or ''
    pair = tuple(sorted((aa, bb))) if aa and bb else None
    if aa and bb and aa == bb:
        conditions.append(f'action:same:{aa}')
    elif pair and pair in _action_compat_table():
        conditions.append(f'action:tested_table:{pair[0]}+{pair[1]}')
    elif aa and bb and ties:
        conditions.append(f'action:tie:{aa}+{bb}')
    else:
        # Missing action on one or both sides is allowed only with the tie.
        conditions.append(f'action:missing_with_tie:{aa or "none"}+{bb or "none"}')

    # Day condition.
    da, db = _day_iso(a), _day_iso(b)
    if not da or not db or da == db:
        conditions.append('day:same_or_missing')
    else:
        dist = _day_distance(da, db)
        stage_pair = bool(pair and pair in set(E.STAGE_AFTERMATH_PAIRS))
        if stage_pair and dist <= DAY_STAGE_WINDOW:
            conditions.append(f'day:stage_window:{pair[0]}+{pair[1]}:{da}..{db}')
        elif ties and dist <= DAY_STAGE_WINDOW:
            conditions.append(f'day:tie_window:{da}..{db}')
        else:
            return None

    # Subject condition.
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    ka, kb = sa.get('key'), sb.get('key')
    if not ka or not kb:
        conditions.append('subject:missing_with_tie')
    elif (sa.get('type'), ka) == (sb.get('type'), kb):
        conditions.append(f'subject:same:{sa.get("type")}:{ka}')
    else:
        conditions.append(f'subject:tied:{sa.get("type")}:{ka}+{sb.get("type")}:{kb}')

    # Hard veto stays hard (place, locality, waterway, victim, piece, object).
    hv = E.hard_veto(a, b)
    if hv:
        return None
    conditions.append('hard_veto:none')
    return {'ok': True, 'route': 'review25_evidence_tie',
            'conditions': conditions, 'ties': ties,
            'actionPair': list(pair) if pair else None}


def guard_verdict(merged_pairs: int, wrong_pairs: int, unlabelled_pairs: int,
                  components: list[dict], max_wrong: int = 4,
                  max_component_records: int = 40, max_outlet_in_component: int = 8) -> dict:
    """Apply the hard blast-radius gate. Any trip means merge nothing."""
    largest = max((c.get('records', 0) for c in components), default=0)
    max_outlet = max((c.get('max_outlet', 0) for c in components), default=0)
    reasons = []
    if wrong_pairs > max_wrong:
        reasons.append(f'wrong_pairs={wrong_pairs}>{max_wrong}')
    if largest > max_component_records:
        reasons.append(f'largest_component={largest}>{max_component_records}')
    if max_outlet > max_outlet_in_component:
        reasons.append(f'max_outlet_in_component={max_outlet}>{max_outlet_in_component}')
    return {
        'verdict': 'PASS' if not reasons else 'FAIL',
        'merged_pairs': merged_pairs,
        'wrong_pairs': wrong_pairs,
        'unlabelled_pairs': unlabelled_pairs,
        'largest_component_records': largest,
        'max_outlet_in_component': max_outlet,
        'thresholds': {'max_wrong': max_wrong,
                       'max_component_records': max_component_records,
                       'max_outlet_in_component': max_outlet_in_component},
        'reasons': reasons,
    }
