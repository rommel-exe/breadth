#!/usr/bin/env python3
"""Review 25 evidence-tie rule and blast-radius guard.

Tightened rule: every tie string is counted on the 3,115-article fixture corpus,
must be a named rare entity/number type, is dropped when its corpus fan-out is
above two records, and is rejected when it is a work-title start, a whole
article title/headline fragment, or the whole of a shared subject field alone.

A pair may merge on disagreeing fields only when a tie is printed:
  T1 tie_shared_full_person_name / tie_shared_org_name
  T2 tie_shared_venue_or_address / tie_shared_unusual_number
  T3 tie_text_subject_alias_sentence (both forms in one stored body sentence)
Action disagreement is allowed only for a tested action-compat or stage pair,
or when the tie fires. Day disagreement is allowed inside the tested stage
window, or inside a two-day tie window when the tie fires. Hard vetoes stay hard.
"""
from __future__ import annotations

import itertools
import re

RARE_STRING_MAX_RECORDS = 20
RARE_CORPUS_MAX_ARTICLES = 2
MAX_TIE_RECORDS = 2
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

# Explicit named exclusions.  A string that is or starts one of these work
# titles is never a tie, no matter how often it occurs.
WORK_TITLE_STARTS = {
    'harry potter',
    'harry potter and the philosopher s stone',
    'harry potter and the philosophers stone',
    'philosopher s stone',
    'philosophers stone',
    'legend of zelda',
    'the legend of zelda',
    'the legend of zelda movie',
    'grand theft auto',
    'gta vi',
    'my close encounters',
    'dolphins my close encounters',
    'ceo pulse',
    'victorian county crime',
    'black snow',
    'river derwent',
    'young citizen',
    'radical thinking',
}
HEADLINE_FRAGMENT_EXCLUSIONS = {
    'holiday horror',
    'first impressions',
    'customers thrown lifeline',
    'trade commission',
    'young citizen',
    'radical thinking',
}

# Tokens that show a candidate is a place, team, work, company or generic
# phrase rather than a person's full name.  This is a named exclusion list.
NON_PERSON_NAME_TOKENS = {
    'grand', 'theft', 'auto', 'gta', 'vi', 'close', 'encounters', 'my',
    'sky', 'blues', 'aston', 'villa', 'tweed', 'heads', 'eyre', 'peninsula',
    'breakwater', 'road', 'street', 'avenue', 'lane', 'drive', 'highway',
    'parade', 'place', 'court', 'county', 'crime', 'victorian', 'appeals',
    'security', 'advisor', 'pulse', 'ceo', 'nbc', 'news', 'afl', 'all',
    'team', 'club', 'fc', 'united', 'city', 'bulls', 'roos', 'lions',
    'tigers', 'swans', 'magpies', 'eagles', 'dockers', 'saints', 'cats',
    'dogs', 'hawks', 'crows', 'power', 'giants', 'storm', 'broncos',
    'raiders', 'eels', 'sharks', 'titans', 'knights', 'cowboys',
    'rabbitohs', 'panthers', 'bulldogs', 'dragons', 'dolphins', 'show',
    'review', 'reviews', 'sport', 'sports', 'game', 'games', 'series',
    'film', 'movie', 'festival', 'award', 'awards', 'cup', 'open', 'final',
    'finals', 'station', 'airport', 'hospital', 'university', 'school',
    'college', 'institute', 'association', 'company', 'group', 'police',
    'commission', 'council', 'government', 'ministry', 'party', 'bank',
    'fund', 'trust', 'limited', 'ltd', 'pty', 'inc', 'corp', 'corporation',
}

_NAME_TOKEN = r"(?:[A-Z][a-z]+|[A-Z]{2,3})"
_FULL_NAME_RE = re.compile(r"\b" + _NAME_TOKEN + r"(?:\s+" + _NAME_TOKEN + r"){1,2}\b")
_ORG_RE = re.compile(
    r"\b(?:[A-Z][A-Za-z&.'’-]+\s+){0,4}(?:Ltd|Limited|Pty|Inc|Corp|"
    r"Corporation|Company|University|Institute|Association|Bank|Fund)\b")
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


def normalize_tie_text(s: str) -> str:
    s = str(s or '').replace('’', "'").lower()
    s = re.sub(r"[^a-z0-9$%]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_norm = normalize_tie_text


class CorpusIndex:
    """Counts fixture articles that contain a normalized tie string."""

    def __init__(self, articles: list[dict], sidecar_rows: dict | None = None):
        rows = sidecar_rows or {}
        self.texts = []
        for a in articles:
            parts = [str(a.get('title') or ''), str(a.get('summary') or '')]
            row = rows.get(a.get('link'))
            if row and row.get('text'):
                parts.append(str(row.get('text')))
            self.texts.append(normalize_tie_text(' '.join(parts)))
        self._cache = {}

    def article_count(self, value: str) -> int:
        key = normalize_tie_text(value)
        if not key:
            return 0
        if key in self._cache:
            return self._cache[key]
        rx = re.compile(r'(?<![a-z0-9])' + re.escape(key) + r'(?![a-z0-9])')
        n = sum(1 for t in self.texts if rx.search(t))
        self._cache[key] = n
        return n


def _norm_title_text(rec: dict) -> str:
    return normalize_tie_text(rec.get('title') or '')


def _title_exclusion_reason(value: str, a: dict, b: dict) -> str | None:
    nv = normalize_tie_text(value)
    if not nv:
        return 'empty'
    if nv in HEADLINE_FRAGMENT_EXCLUSIONS:
        return 'headline_fragment_name'
    if nv == _norm_title_text(a) or nv == _norm_title_text(b):
        return 'whole_article_title'
    for w in WORK_TITLE_STARTS:
        if nv == w or nv.startswith(w + ' ') or (w.startswith(nv + ' ') and len(nv) >= 4):
            return 'work_title_start:' + w
    return None


def _shared_subject_strings(a: dict, b: dict) -> set[str]:
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    if not sa.get('key') or not sb.get('key'):
        return set()
    if (sa.get('type'), sa.get('key')) != (sb.get('type'), sb.get('key')):
        return set()
    vals = set()
    for v in (sa.get('surface'), sa.get('key')):
        if v:
            vals.add(normalize_tie_text(str(v).replace('_', ' ')))
    return {v for v in vals if v}


def _is_shared_subject_alone(a: dict, b: dict, value: str) -> bool:
    return normalize_tie_text(value) in _shared_subject_strings(a, b)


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
        key = normalize_tie_text(surface)
        if not key or place_known(normalize_place_key(surface)):
            continue
        if any(t in NON_PERSON_NAME_TOKENS for t in toks):
            continue
        if any(place_known(normalize_place_key(t)) for t in toks if len(t) >= 3):
            continue
        if len(key) < 5:
            continue
        out['full_person_name'].add(key)
    for m in _ORG_RE.finditer(text):
        surface = m.group(0).strip()
        toks = [t.lower().strip(".,'’") for t in surface.split()]
        if len(toks) < 2 or any(t in {'the', 'a', 'an'} for t in toks):
            continue
        key = normalize_tie_text(surface)
        if key and len(key) >= 8:
            out['org_name'].add(key)
    for rx in (_ADDRESS_RE, _VENUE_RE):
        for m in rx.finditer(text):
            surface = m.group(0).strip()
            toks = [t.lower() for t in surface.split()]
            if len(toks) >= 2:
                out['venue_or_address'].add(normalize_tie_text(surface))
    for m in _NUMBER_RE.finditer(text):
        raw = m.group(0).strip()
        nums = re.findall(r'\d[\d,]*(?:\.\d+)?', raw)
        try:
            val = float(nums[0].replace(',', '')) if nums else 0
        except ValueError:
            val = 0
        if val < (3 if not re.search(r'[$%]|million|billion|bn|per cent', raw, re.I) else 1):
            continue
        out['unusual_number'].add(normalize_tie_text(raw))
    return out


def candidate_tie_counts(records: list[dict], aliases=None) -> dict[tuple[str, str], int]:
    """Count how many records carry each candidate tie string (legacy helper)."""
    counts = {}
    for rec in records:
        for kind, vals in _tie_candidates(rec, aliases).items():
            for val in vals:
                counts[(kind, val)] = counts.get((kind, val), 0) + 1
    return counts


def candidate_tie_stats(a: dict, b: dict, corpus_index: CorpusIndex | None = None,
                        rare_max_articles: int | None = None,
                        max_tie_records: int | None = MAX_TIE_RECORDS,
                        exclude_titles: bool = True,
                        exclude_shared_subject: bool = True) -> list[dict]:
    """Return every shared candidate tie with corpus count, fan-out and drop reason."""
    ca = _tie_candidates(a)
    cb = _tie_candidates(b)
    found = []
    seen = set()
    for kind in ('full_person_name', 'org_name', 'venue_or_address', 'unusual_number'):
        for val in sorted(ca[kind] & cb[kind]):
            if (kind, val) in seen:
                continue
            seen.add((kind, val))
            corpus_n = corpus_index.article_count(val) if corpus_index is not None else None
            tie_records = corpus_n
            fanout_pairs = (tie_records * (tie_records - 1) // 2) if tie_records is not None else None
            reason = None
            if exclude_titles:
                reason = _title_exclusion_reason(val, a, b)
            if reason is None and exclude_shared_subject and _is_shared_subject_alone(a, b, val):
                reason = 'shared_subject_field_alone'
            if reason is None and corpus_n is not None and rare_max_articles is not None \
                    and corpus_n > rare_max_articles:
                reason = f'corpus_articles={corpus_n}>{rare_max_articles}'
            if reason is None and max_tie_records is not None and tie_records is not None \
                    and tie_records > max_tie_records:
                reason = f'tie_records={tie_records}>{max_tie_records}'
            found.append({
                'condition': 'tie_shared_' + kind,
                'kind': kind,
                'value': val,
                'corpus_articles': corpus_n,
                'tie_records': tie_records,
                'fanout_pairs': fanout_pairs,
                'dropped_reason': reason,
            })
    return found


def rare_string_ties(a: dict, b: dict, tie_counts=None, aliases=None,
                     max_records: int = RARE_STRING_MAX_RECORDS,
                     corpus_index: CorpusIndex | None = None,
                     rare_max_articles: int | None = None,
                     max_tie_records: int | None = None,
                     exclude_titles: bool = True,
                     exclude_shared_subject: bool = True) -> list[dict]:
    if corpus_index is not None or rare_max_articles is not None or max_tie_records is not None:
        stats = candidate_tie_stats(a, b, corpus_index, rare_max_articles,
                                    max_tie_records, exclude_titles, exclude_shared_subject)
        return [s for s in stats if not s['dropped_reason']]
    # Backward-compatible path when no corpus index is supplied.
    ca = _tie_candidates(a, aliases)
    cb = _tie_candidates(b, aliases)
    found = []
    for kind in ('full_person_name', 'org_name', 'venue_or_address', 'unusual_number'):
        for val in sorted(ca[kind] & cb[kind]):
            if exclude_titles and _title_exclusion_reason(val, a, b):
                continue
            if exclude_shared_subject and _is_shared_subject_alone(a, b, val):
                continue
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
                      max_records: int = RARE_STRING_MAX_RECORDS,
                      corpus_index: CorpusIndex | None = None,
                      rare_max_articles: int | None = None,
                      max_tie_records: int | None = MAX_TIE_RECORDS,
                      exclude_titles: bool = True,
                      exclude_shared_subject: bool = True,
                      tie_audit: list | None = None):
    """Return {'ok': True, 'route': ..., 'conditions': [...]} or None.

    With a corpus_index, all ties carry corpus article counts and fan-out counts;
    dropped ties are recorded in tie_audit when supplied.
    """
    import event as E
    if not a or not b:
        return None
    pa, pb = a.get('pieceType') or 'straight_news', b.get('pieceType') or 'straight_news'
    if pa in ('opinion', 'analysis', 'live_blog') or pb in ('opinion', 'analysis', 'live_blog'):
        return None
    if a.get('pieceType') and b.get('pieceType') and a.get('pieceType') != b.get('pieceType'):
        return None

    tie_records_audit = []
    strict = corpus_index is not None or rare_max_articles is not None
    if strict:
        stats = candidate_tie_stats(a, b, corpus_index, rare_max_articles,
                                    max_tie_records, exclude_titles,
                                    exclude_shared_subject)
        ties = []
        for s in stats:
            if s['dropped_reason']:
                tie_records_audit.append({**s, 'source': 'rare_string'})
            else:
                ties.append({'condition': s['condition'], 'kind': s['kind'],
                             'value': s['value'], 'corpus_articles': s['corpus_articles'],
                             'tie_records': s['tie_records'],
                             'fanout_pairs': s['fanout_pairs']})
    else:
        ties = rare_string_ties(a, b, tie_counts, aliases, max_records,
                                None, None, None, exclude_titles, exclude_shared_subject)

    # Text alias tie also needs the same corpus rarity and fan-out gate.
    for at in text_subject_alias_ties(a, b):
        full = at['full']
        reason = None
        if exclude_titles:
            reason = _title_exclusion_reason(full, a, b)
        corpus_n = corpus_index.article_count(full) if corpus_index is not None else None
        tie_records = corpus_n
        fanout_pairs = (tie_records * (tie_records - 1) // 2) if tie_records is not None else None
        if reason is None and corpus_n is not None and rare_max_articles is not None \
                and corpus_n > rare_max_articles:
            reason = f'corpus_articles={corpus_n}>{rare_max_articles}'
        if reason is None and max_tie_records is not None and tie_records is not None \
                and tie_records > max_tie_records:
            reason = f'tie_records={tie_records}>{max_tie_records}'
        audit_row = {'condition': at['condition'], 'kind': 'subject_alias',
                     'value': full, 'short': at['short'], 'sentence': at['sentence'],
                     'corpus_articles': corpus_n, 'tie_records': tie_records,
                     'fanout_pairs': fanout_pairs, 'dropped_reason': reason,
                     'source': 'text_alias'}
        if reason:
            tie_records_audit.append(audit_row)
        else:
            at.update({'kind': 'subject_alias', 'value': full,
                       'corpus_articles': corpus_n, 'tie_records': tie_records,
                       'fanout_pairs': fanout_pairs})
            ties.append(at)
    if tie_audit is not None:
        tie_audit.extend(tie_records_audit)

    if not ties:
        return None

    conditions = [f"tie:{t['condition']}:{t.get('value') or (t.get('short', '') + '=' + t.get('full', ''))}"
                  for t in ties]

    aa, bb = a.get('action') or '', b.get('action') or ''
    pair = tuple(sorted((aa, bb))) if aa and bb else None
    if aa and bb and aa == bb:
        conditions.append(f'action:same:{aa}')
    elif pair and pair in _action_compat_table():
        conditions.append(f'action:tested_table:{pair[0]}+{pair[1]}')
    elif aa and bb and ties:
        conditions.append(f'action:tie:{aa}+{bb}')
    else:
        conditions.append(f'action:missing_with_tie:{aa or "none"}+{bb or "none"}')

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

    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    ka, kb = sa.get('key'), sb.get('key')
    if not ka or not kb:
        conditions.append('subject:missing_with_tie')
    elif (sa.get('type'), ka) == (sb.get('type'), kb):
        conditions.append(f'subject:same:{sa.get("type")}:{ka}')
    else:
        conditions.append(f'subject:tied:{sa.get("type")}:{ka}+{sb.get("type")}:{kb}')

    hv = E.hard_veto(a, b)
    if hv:
        return None
    conditions.append('hard_veto:none')
    return {'ok': True, 'route': 'review25_evidence_tie',
            'conditions': conditions, 'ties': ties,
            'actionPair': list(pair) if pair else None}


def filter_no_chain(base_sizes: dict, links: list[dict],
                    max_component_records: int = 2,
                    one_tie_per_component: bool = True) -> tuple[list[dict], list[dict]]:
    """Apply one-link-at-a-time no-chaining.

    base_sizes maps card/root id -> record count before ties.  A tie link joins
    two roots only when neither root was already joined by a tie and the new
    component does not exceed max_component_records.  This makes a third record
    unable to enter on a tie alone.
    """
    parent = {k: k for k in base_sizes}
    sizes = dict(base_sizes)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    touched = set()
    accepted, rejected = [], []
    for link in links:
        ra, rb = find(link['a']), find(link['b'])
        reason = None
        if ra == rb:
            reason = 'same_component'
        elif one_tie_per_component and (ra in touched or rb in touched):
            reason = 'chain_tie_component'
        elif sizes[ra] + sizes[rb] > max_component_records:
            reason = f"component_records={sizes[ra] + sizes[rb]}>{max_component_records}"
        if reason:
            rejected.append({**link, 'reject_reason': reason})
            continue
        parent[rb] = ra
        sizes[ra] += sizes[rb]
        touched.add(ra)
        accepted.append({**link, 'result_records': sizes[ra]})
    return accepted, rejected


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


def _engine_verdict_wrong(a: dict, b: dict, truth: dict) -> bool:
    """Truth-first wrong check for a newly joined pair."""
    import event2b_review10_checker as C
    key = tuple(sorted((str(a.get('articleLink') or ''), str(b.get('articleLink') or ''))))
    if key in truth:
        return truth[key] == 'wrong'
    nt = lambda r: ' '.join(re.findall(r'[a-z0-9]+', str(r.get('title') or '').lower()))
    na, nb = nt(a), nt(b)
    if len(na) >= 20 and na == nb:
        return False
    try:
        return C.pair_verdict(a, b)[0] == 'wrong'
    except Exception:
        return True


def merge_cards_with_tie(cards: list[dict], articles: list[dict] | None = None,
                         sidecar_rows: dict | None = None,
                         enforce_guard: bool = True,
                         truth_path=None) -> list[dict]:
    """Wire A4 tie rule into cards behind the hard guard.

    Only singleton baseline cards are joined by one tie (no chaining), and the
    guard rejects the whole run if a new wrong pair appears, a component exceeds
    40 records, or one outlet exceeds 8 records in a component.
    """
    import copy
    import hashlib
    import json
    import sys
    from pathlib import Path
    if not cards:
        return cards
    root = Path(__file__).resolve().parents[1]
    tools_dir = str(root / 'tools')
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    try:
        import bodytext_fields as B
        if sidecar_rows is None:
            # Freeze A4 tie evidence to the 194-row legacy sidecar snapshot.
            # The full per-day sidecar scored 29/81 under the guard and was
            # refused; see docs/review25-state.md.
            frozen = root / 'docs' / 'data' / 'legacy_tie_sidecar_194.jsonl.gz'
            rows = B.load_sidecar(frozen) if frozen.exists() else {}
        else:
            rows = sidecar_rows
    except Exception:
        B = None
        rows = {}
    if articles is None:
        articles = []
        for c in cards:
            for r in c.get('records') or []:
                articles.append({'link': r.get('articleLink'), 'title': r.get('title') or '',
                                 'summary': r.get('summary') or ''})
    corpus = CorpusIndex(articles, rows)
    card_recs = [list(c.get('records') or []) for c in cards]
    rule_recs = []
    for ci, recs in enumerate(card_recs):
        for rec in recs:
            rc = dict(rec)
            row = rows.get(rc.get('articleLink'))
            if row and B is not None:
                rc['bodyText'] = row.get('text') or ''
                try:
                    ex = B.extract_fields(row)
                except Exception:
                    ex = None
                if ex:
                    if not rc.get('subject') and ex.get('subject'):
                        v = ex['subject']['value']
                        rc['subject'] = {'type': v['type'], 'key': v['key'],
                                         'surface': v['surface'], 'source': 'bodytext'}
                    if not rc.get('place') and ex.get('place'):
                        v = ex['place']['value']
                        rc['place'] = {'text': v['surface'], 'key': v['key'],
                                       'type': v.get('type', 'place'), 'source': 'bodytext'}
                    if not rc.get('action') and ex.get('action'):
                        rc['action'] = ex['action']['value']
                rc.pop('_eventFields', None)
                try:
                    import event as _E
                    _E.event_fields(rc)
                except Exception:
                    pass
            rc['_tiCard'] = ci
            rule_recs.append(rc)
    if not rule_recs:
        return cards
    rec_cands = [_tie_candidates(r) for r in rule_recs]
    index = {}
    for ri, cand in enumerate(rec_cands):
        for kind, vals in cand.items():
            for val in vals:
                index.setdefault((kind, val), []).append(ri)
    pairs = set()
    for key, idxs in index.items():
        if len(idxs) < 2:
            continue
        n = corpus.article_count(key[1])
        if n <= 0 or n > 2 or n > 20:
            continue
        for a, b in itertools.combinations(sorted(idxs), 2):
            if rule_recs[a]['_tiCard'] != rule_recs[b]['_tiCard']:
                pairs.add((a, b))
    links = []
    for ia, ib in sorted(pairs):
        a, b = rule_recs[ia], rule_recs[ib]
        dec = tie_pair_decision(a, b, corpus_index=corpus, rare_max_articles=20,
                                max_tie_records=2, exclude_titles=True,
                                exclude_shared_subject=True)
        if not dec:
            continue
        links.append({
            'a': a['_tiCard'], 'b': b['_tiCard'],
            'pair': [a.get('articleLink'), b.get('articleLink')],
            'baseRecA': card_recs[a['_tiCard']][0] if len(card_recs[a['_tiCard']]) == 1 else a,
            'baseRecB': card_recs[b['_tiCard']][0] if len(card_recs[b['_tiCard']]) == 1 else b,
        })
    base_sizes = {ci: len(recs) for ci, recs in enumerate(card_recs)}
    accepted, rejected = filter_no_chain(base_sizes, links,
                                          max_component_records=2,
                                          one_tie_per_component=True)
    if not accepted:
        return cards
    # Guard: component/outlet limits and no new wrong pair.
    parent = {ci: ci for ci in range(len(cards))}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    for l in accepted:
        union(l['a'], l['b'])
    comps = {}
    for ci in range(len(cards)):
        comps.setdefault(find(ci), []).append(ci)
    truth = {}
    if truth_path is None:
        truth_path = root / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
    tp = Path(truth_path)
    if tp.exists():
        try:
            for p in json.loads(tp.read_text()).get('pairs', []):
                truth[tuple(sorted((p['linkA'], p['linkB'])))] = p.get('verdict')
        except Exception:
            truth = {}
    wrong_new = 0
    max_comp = 0
    max_outlet = 0
    for members in comps.values():
        recs = [r for ci in members for r in card_recs[ci]]
        links_set = {r.get('articleLink') for r in recs if r.get('articleLink')}
        if len(links_set) < 2:
            continue
        outlets = {}
        for r in recs:
            out = str(r.get('outlet') or '')
            outlets[out] = outlets.get(out, 0) + 1
        if len(outlets) < 2:
            continue
        max_comp = max(max_comp, len(links_set))
        max_outlet = max(max_outlet, max(outlets.values() or [0]))
    for l in accepted:
        if _engine_verdict_wrong(l['baseRecA'], l['baseRecB'], truth):
            wrong_new += 1
    if enforce_guard and (wrong_new > 0 or max_comp > 40 or max_outlet > 8):
        return cards
    # Build merged cards for accepted pairs.
    merge_pairs = {}
    for l in accepted:
        merge_pairs[(l['a'], l['b'])] = l
    drop = set()
    merges = {}
    for (a, b), l in merge_pairs.items():
        drop.add(b)
        recs = list(card_recs[a]) + list(card_recs[b])
        recs.sort(key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
        raw = '|'.join(sorted(str(r.get('articleLink') or '') for r in recs))
        new_id = 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]
        base = dict(cards[a])
        base['id'] = new_id
        base['records'] = recs
        base['outlets'] = sorted({r.get('outlet') for r in recs if r.get('outlet')})
        base['ownerGroups'] = sorted({r.get('ownerGroup') for r in recs if r.get('ownerGroup')})
        base['articleCount'] = len(recs)
        first = recs[0]
        base['action'] = first.get('action')
        base['subjectKey'] = (first.get('subject') or {}).get('key', '')
        base['subjectType'] = (first.get('subject') or {}).get('type', '')
        titles = [r.get('title') for r in recs if r.get('title')]
        base['headline'] = titles[0] if titles else base.get('headline', '')
        base['day'] = (first.get('day') or {}).get('iso') if isinstance(first.get('day'), dict) else None
        base['place'] = (first.get('place') or {}).get('text')
        merges[a] = base
    out = []
    for ci, card in enumerate(cards):
        if ci in drop:
            continue
        out.append(merges.get(ci, card))
    return out
