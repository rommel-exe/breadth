#!/usr/bin/env python3
"""Review 25 subject aliasing helpers.  Standard library only.

Normalise a subject string for comparison only.  Stored values are never
changed.  A match returns a readable tag that the guarded merge rule records in
the card's subjectAlias tag.
"""
from __future__ import annotations

import re

TITLE_WORDS = {
    'mr', 'mrs', 'ms', 'miss', 'dr', 'premier', 'senator', 'prime',
}
COMPANY_SUFFIX_WORDS = {
    'pty', 'ltd', 'limited', 'inc', 'incorporated', 'corp', 'corporation',
    'co',
}
TEAM_SUFFIX_WORDS = {'fc', 'afc', 'sc', 'club'}
STOP_WORDS = {'the', 'of', 'and', 'at', 'in', 'on', 'for', 'to'}

GENERIC_ROLE_WORDS = {
    'minister', 'premier', 'senator', 'president', 'treasurer', 'governor',
    'mayor', 'leader', 'opposition', 'speaker', 'attorney', 'general',
    'chancellor', 'ceo', 'coach', 'captain', 'chair', 'chairman',
    'chairwoman', 'chairperson', 'spokesman', 'spokeswoman', 'spokesperson',
    'mp', 'member', 'government', 'council', 'police', 'court', 'club',
    'team', 'company', 'party', 'union', 'commission', 'authority',
    'department', 'office', 'agency', 'boss', 'official',
    'minister', 'prime', 'deputy', 'assistant', 'shadow',
}

# A common city name alone is never an alias ground.
CITY_WORDS = {
    'sydney', 'melbourne', 'brisbane', 'perth', 'adelaide', 'canberra',
    'hobart', 'darwin', 'geelong', 'newcastle', 'wollongong', 'goldcoast',
    'townsville', 'cairns', 'toowoomba', 'ballarat', 'bendigo', 'launceston',
    'albury', 'wagga', 'dubbo', 'orange', 'bathurst', 'mackay', 'rockhampton',
    'sunshine', 'coast', 'queensland', 'victoria', 'tasmania', 'australia',
    'nsw', 'wa', 'sa', 'nt', 'act',
}

# Common surnames/common words alone are never an alias ground.
COMMON_ALIAS_WORDS = {
    'smith', 'jones', 'brown', 'wilson', 'taylor', 'johnson', 'williams',
    'lee', 'nguyen', 'kim', 'jackson', 'white', 'martin', 'thompson',
    'anderson', 'clark', 'wright', 'robinson', 'walker', 'young', 'king',
    'scott', 'green', 'baker', 'adams', 'hill', 'campbell', 'mitchell',
    'roberts', 'carter', 'ward', 'turner', 'phillips', 'parker', 'evans',
    'edwards', 'collins', 'stewart', 'morris', 'murphy', 'cook', 'rogers',
    'morgan', 'cooper', 'peterson', 'bailey', 'reed', 'kelly', 'howard',
    'cox', 'richardson', 'wood', 'watson', 'brooks', 'bennett', 'gray',
    'james', 'hughes', 'price', 'myers', 'long', 'foster', 'sanders',
    'ross', 'powell', 'sullivan', 'russell', 'jenkins', 'perry', 'butler',
    'barnes', 'fisher', 'henderson', 'coleman', 'simmons', 'patterson',
    'jordan', 'reynolds', 'hamilton', 'graham', 'gonzalez', 'alexander',
    'tyler', 'watts', 'dunn', 'harris', 'lewis', 'hall', 'allen', 'lopez',
    'nelson', 'perez', 'carter', 'common', 'news', 'update', 'police',
    'court', 'council', 'government',
}


def _subject_text(value):
    if isinstance(value, dict):
        # Canonical key is the stored comparison key.  Fall back to surface.
        text = value.get('key') or value.get('canonical') or value.get('surface') or ''
    else:
        text = value or ''
    return str(text)


def _subject_raw(value):
    if isinstance(value, dict):
        parts = []
        for key in ('surface', 'canonical', 'key'):
            if value.get(key):
                parts.append(str(value.get(key)))
        return ' '.join(parts)
    return str(value or '')


def _strip_tokens(words):
    # Drop titles anywhere, then drop trailing company/team suffixes.
    out = [w for w in words if w not in TITLE_WORDS]
    while out and out[-1] in COMPANY_SUFFIX_WORDS:
        out.pop()
    while out and out[-1] in TEAM_SUFFIX_WORDS:
        out.pop()
    # Company suffixes can appear in the middle after a team suffix, e.g.
    # "Swans Pty Ltd FC".  Drop again if needed.
    while out and out[-1] in COMPANY_SUFFIX_WORDS:
        out.pop()
    return out


def normalize_subject(value):
    """Return normalised comparison tokens.  Input is never changed."""
    low = _subject_text(value).lower()
    low = re.sub(r'[_\-/]+', ' ', low)
    low = re.sub(r'[^a-z0-9 ]+', ' ', low)
    words = [w for w in low.split() if w]
    while words and words[0] == 'the':
        words = words[1:]
    words = _strip_tokens(words)
    while words and words[0] in STOP_WORDS:
        words = words[1:]
    return tuple(words)


def subject_key(value):
    """Canonical lookup key used for the fan-out group count."""
    return ' '.join(normalize_subject(value))


def _is_generic_token(token):
    return (not token or len(token) < 3 or token.isdigit()
            or token in GENERIC_ROLE_WORDS or token in CITY_WORDS
            or token in COMMON_ALIAS_WORDS)


def _distinctive(tokens):
    return any(not _is_generic_token(t) and len(t) >= 4 for t in tokens)


def _has_common_only(tokens):
    return all(_is_generic_token(t) for t in tokens)


def _headline_tokens(headlines):
    text = ' '.join(str(h or '') for h in (headlines or []))
    text = re.sub(r'[_\-/]+', ' ', text.lower())
    return set(re.findall(r'[a-z0-9]+', text))


def _is_role(tokens, raw_low):
    if not tokens:
        return False
    if all(t in GENERIC_ROLE_WORDS or t in TITLE_WORDS or t in STOP_WORDS
           for t in tokens):
        return True
    return bool(re.search(
        r'\b(?:prime minister|deputy prime minister|premier|minister|'
        r'senator|president|treasurer|governor|mayor|opposition leader|'
        r'leader|spokesman|spokeswoman|spokesperson|coach|captain|ceo)\b',
        raw_low))


def _fanout_reject(value, group_counts):
    if not group_counts:
        return 0
    key = subject_key(value)
    raw_key = _subject_text(value).strip().lower()
    count = max(int(group_counts.get(key, 0) or 0),
                int(group_counts.get(raw_key, 0) or 0))
    return count


def is_role_subject(value):
    tokens = normalize_subject(value)
    return _is_role(tokens, _subject_raw(value).lower())


def subject_alias_match(subject_a, subject_b, headlines=None, group_counts=None):
    """Compare two stored subject values.

    Returns a dict with match, tag, normalizedA, normalizedB and reason.
    """
    ta = normalize_subject(subject_a)
    tb = normalize_subject(subject_b)
    result = {
        'match': False,
        'tag': '',
        'normalizedA': ' '.join(ta),
        'normalizedB': ' '.join(tb),
        'reason': '',
    }
    if not ta or not tb:
        result['reason'] = 'empty_subject'
        return result
    if _fanout_reject(subject_a, group_counts) > 3 or _fanout_reject(subject_b, group_counts) > 3:
        result['reason'] = 'fanout_cap_exceeded'
        return result
    raw_a = _subject_raw(subject_a).lower()
    raw_b = _subject_raw(subject_b).lower()
    role_a = _is_role(ta, raw_a)
    role_b = _is_role(tb, raw_b)

    if ta == tb:
        # Same normalised string.  Reject a common word/city/generic role alone.
        if len(ta) == 1 and _is_generic_token(ta[0]) and not _distinctive(ta):
            result['reason'] = 'common_word_alone'
            return result
        if _has_common_only(ta):
            result['reason'] = 'common_word_alone'
            return result
        if role_a and role_b:
            result['reason'] = 'generic_role_only'
            return result
        result.update(match=True, tag='normalized_equal:' + ' '.join(ta),
                      reason='normalized strings are equal')
        return result

    set_a, set_b = set(ta), set(tb)
    smaller, larger = (set_a, set_b) if len(set_a) <= len(set_b) else (set_b, set_a)
    if smaller <= larger:
        # Token-subset containment.  A one-token ground must be distinctive.
        if len(smaller) == 1:
            token = next(iter(smaller))
            if _is_generic_token(token) or len(token) < 4:
                result['reason'] = 'common_word_alone'
                return result
        else:
            if _has_common_only(smaller) or not _distinctive(smaller):
                result['reason'] = 'no_distinctive_token'
                return result
        if role_a or role_b:
            # A generic role is not a name subset ground.
            result['reason'] = 'generic_role_only'
            return result
        short = ' '.join(sorted(smaller))
        long = ' '.join(sorted(larger))
        result.update(match=True, tag='token_subset:%s<%s' % (short, long),
                      reason='token-subset containment')
        return result

    # Role-name match needs the role word and the name in the same group's
    # headlines.  A generic role with no name never counts.
    if role_a != role_b:
        role_tokens, role_raw = (ta, raw_a) if role_a else (tb, raw_b)
        name_tokens, name_raw = (tb, raw_b) if role_a else (ta, raw_a)
        if not _distinctive(name_tokens) or _has_common_only(name_tokens):
            result['reason'] = 'no_distinctive_name'
            return result
        if _is_role(name_tokens, name_raw):
            result['reason'] = 'generic_role_only'
            return result
        head = _headline_tokens(headlines)
        if not head:
            result['reason'] = 'role_name_needs_headlines'
            return result
        role_words = re.findall(r'[a-z0-9]+', role_raw)
        role_words = [w for w in role_words if w not in STOP_WORDS
                      and w not in {'the'}]
        # Check the full role phrase when present, else the normalised role
        # tokens (e.g. Prime Minister -> minister after title stripping).
        phrase_ok = bool(role_words) and all(w in head for w in role_words)
        tokens_ok = all(w in head for w in role_tokens)
        name_ok = all(w in head for w in name_tokens)
        if not (phrase_ok or tokens_ok) or not name_ok:
            result['reason'] = 'role_name_not_in_headlines'
            return result
        role_label = ' '.join(role_words) if phrase_ok else ' '.join(role_tokens)
        result.update(
            match=True,
            tag='role_name_headline:%s=%s' % (role_label,
                                              ' '.join(name_tokens)),
            reason='role word and name appear in the same headlines')
        return result

    result['reason'] = 'no_alias_match'
    return result
