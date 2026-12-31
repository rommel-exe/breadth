#!/usr/bin/env python3
"""Review 25 round 17: any-member proof and headline fallback for recall.

Flag: BREADTH_EVENT2B_RECALL_MODE (default off)
  off                baseline: proof to earliest record only, no fallback
  any_member         proof to any member already in the group
  any_headline       any-member + headline proper-noun/verb fallback
  any_headline_body  any_headline + body text as an optional extra signal

The headline fallback is used only for records missing a typed subject or
action. It takes the proper noun from the headline and the action class from
the headline verb, and requires the same day with no place, person or action
contradiction. Body text is never required; when present it can add an extra
shared proper-noun signal or a second confirmation. The splitter flag stays
separate and default off.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))

RECALL_ENV = 'BREADTH_EVENT2B_RECALL_MODE'
MODES = ('off', 'any_member', 'any_headline', 'any_headline_body')

_BODY_PROPER = None

# Headline verbs mapped to the closed action classes.
VERB_PATTERNS = [
    ('closure', r'\b(?:clos(?:e|es|ed|ing)|shut(?:s|ting)?|axe[sd]?|collapse[sd]?|withdraw(?:s|n)?|cuts?)\b'),
    ('resignation_appointment', r'\b(?:resign(?:s|ed|ing)?|quit(?:s|ting)?|steps?\s+down|depart(?:s|ed)?|retir(?:e|es|ed)|appoint(?:s|ed)?|hire[sd]?|sack(?:s|ed)?|named\s+as|names\s+as)\b'),
    ('death', r'\b(?:die[sd]?|kill(?:s|ed|ing)?|murder(?:s|ed|ing)?|dead|fatal|mourn(?:s|ed|ing)?)\b'),
    ('injury', r'\b(?:injur(?:e[sd]?|ing)|hurt|wound(?:s|ed)?|hospitalis(?:e[sd]?|ed)|hospitaliz(?:e[sd]?|ed)|airlift(?:s|ed)?|fractur(?:e[sd]?)|burns?|burned)\b'),
    ('assault_attack', r'\b(?:attack(?:s|ed|ing)?|assault(?:s|ed)?|stab(?:s|bed|bing)?|slash(?:es|ed)?|shoot(?:s|ing)?|shot|bash(?:es|ed)?|punch(?:es|ed)?)\b'),
    ('match_result', r'\b(?:beat(?:s|en)?|defeat(?:s|ed)?|win(?:s|ning)?|won|los(?:e[s]?|t)|draw(?:s|n)?|thrash(?:es|ed)?|smash(?:es|ed)?|edge[sd]?|clinch(?:es|ed)?|top(?:s|ped)?|upset(?:s|ting)?|crush(?:es|ed)?|rout(?:s|ed)?)\b'),
    ('arrest', r'\b(?:arrest(?:s|ed|ing)?|detain(?:s|ed)?|custody)\b'),
    ('charge', r'\b(?:charg(?:e|es|ed|ing)|accus(?:e|es|ed|ing)|alleg(?:e|es|ed|ing))\b'),
    ('sentence', r'\b(?:sentenc(?:e|es|ed|ing)|jail(?:s|ed)?|imprison(?:s|ed)?|fined?)\b'),
    ('court_ruling', r'\b(?:rul(?:e|es|ed|ing)|order(?:s|ed)?|convict(?:s|ed)?|acquit(?:s|ted)?|sue[sd]?|verdict)\b'),
    ('rescue', r'\b(?:rescu(?:e|es|ed|ing)|save[sd]?|savi(?:ng|our)|winch(?:es|ed)?)\b'),
    ('missing_person', r'\b(?:missing|disappear(?:s|ed|ing)?|vanish(?:es|ed)?)\b'),
    ('fire', r'\b(?:fire|blaze|bushfire|burn(?:s|ing|ed)?|flames?)\b'),
    ('crash', r'\b(?:crash(?:es|ed|ing)?|collid(?:e|es|ed)?|capsiz(?:e|es|ed)?|rollover|plough(?:s|ed)?)\b'),
    ('weather_event', r'\b(?:cyclone|storm|flood(?:s|ing)?|heatwave|heat\s+wave|wild\s+weather|severe\s+weather|damaging\s+winds|heavy\s+rain|warning)\b'),
    ('military_strike', r'\b(?:strik(?:e|es|ing)|bomb(?:s|ed|ing)?|missile[s]?|shell(?:s|ing|ed)?|invad(?:e|es|ed|ing)|invasion|airstrike[s]?)\b'),
    ('ceasefire', r'\b(?:ceasefire|truce|armistice|peace\s+deal)\b'),
    ('protest', r'\b(?:protest(?:s|ed|ing)?|rally|rallies|march(?:es|ed|ing)?|demonstrat(?:e|es|ed|ing)?)\b'),
    ('election_vote', r'\b(?:elect(?:s|ed|ion)?|vote(?:s|d)?|poll(?:s|ed)?|ballot|referendum)\b'),
    ('cyber_breach', r'\b(?:hack(?:s|ed|ing)?|breach(?:es|ed)?|leak(?:s|ed)?|ransomware|expos(?:e|es|ed))\b'),
    ('business_result', r'\b(?:ris(?:e|es|ing)|rose|fall(?:s|ing)?|fell|drop(?:s|ped)?|grow(?:s|th|ing)?|grew|climb(?:s|ed)?|surg(?:e|es|ed)|slump(?:s|ed)?|plung(?:e|es|ed)|gain(?:s|ed)?|profits?|sales?|revenue|earnings?)\b'),
    ('approval_licence', r'\b(?:approv(?:e|es|ed|al)|grant(?:s|ed)?|reject(?:s|ed)?|block(?:s|ed)?|clear(?:s|ed)?|licen[cs]e|permit|nod)\b'),
    ('transfer', r'\b(?:transfer(?:s|red)?|sign(?:s|ed)?|join(?:s|ed)?|switch(?:es|ed)?|move[sd]?)\b'),
    ('announcement', r'\b(?:announc(?:e|es|ed|ing)|unveil(?:s|ed)?|launch(?:e|es|ed)?|reveal(?:s|ed)?|confirm(?:s|ed)?|warn(?:s|ed)?|say[sd]?|share[sd]?|shares|break(?:s)?|eyes|plan(?:s|ned)?|urge[sd]?|apologis(?:e|es|ed))\b'),
    ('accident_at_work', r'\b(?:workplace|construction\s+site|factory|mine|industrial\s+accident|electrocut(?:e|ed))\b'),
    ('recall', r'\b(?:recall(?:s|ed)?|withdrawn|contaminat(?:e|ed|ion))\b'),
    ('outbreak', r'\b(?:outbreak|epidemic|pandemic|virus|disease|infection)\b'),
]

PROPER_STOP = {
    'the', 'a', 'an', 'this', 'that', 'these', 'those', 'he', 'she', 'it',
    'they', 'we', 'i', 'but', 'and', 'or', 'if', 'when', 'while', 'after',
    'before', 'in', 'on', 'at', 'to', 'of', 'for', 'from', 'with', 'by',
    'as', 'is', 'was', 'were', 'are', 'has', 'have', 'had', 'said', 'says',
    'mr', 'mrs', 'ms', 'dr', 'new', 'one', 'two', 'three', 'four', 'five',
    'alleged', 'man', 'woman', 'boy', 'girl', 'police', 'retailers',
    'murder', 'charge', 'tributes', 'ministers', 'ministerial', 'flat',
    'christmas', 'xmas', 'eve', 'day', 'sales', 'shops', 'stores',
}


def get_mode():
    raw = str(os.environ.get(RECALL_ENV) or 'off').strip().lower()
    raw = raw.replace('-', '_')
    if raw in ('', '0', 'false', 'no', 'off', 'none'):
        return 'off'
    if raw in ('any', 'any_member', 'member', 'on', 'true', 'yes', '1'):
        return 'any_member'
    if raw in ('any_headline', 'headline', 'headline_fallback'):
        return 'any_headline'
    if raw in ('any_headline_body', 'headline_body', 'body', 'headline_body_split'):
        return 'any_headline_body'
    return 'off'


def _slug(text):
    return '_'.join(re.findall(r'[a-z0-9]+', str(text or '').lower()))


def _day(rec):
    p = str(rec.get('published') or '')[:10]
    if p:
        return p
    d = rec.get('day')
    if isinstance(d, dict):
        return str(d.get('iso') or '')[:10]
    return str(d or '')[:10]


def headline_action(rec):
    """Action class from the headline verb, else the record's typed action."""
    title = str(rec.get('title') or '')
    best = None
    for action, pat in VERB_PATTERNS:
        m = re.search(pat, title, re.I)
        if m:
            pos = m.start()
            if best is None or pos < best[0]:
                best = (pos, action)
    if best:
        return best[1]
    act = rec.get('action')
    if act and act not in ('none', 'other'):
        return act
    return None


def headline_subject(rec, aliases):
    """Proper noun from the headline: alias canonical first, else proper phrase."""
    title = str(rec.get('title') or '')
    if not title.strip():
        return None
    allowed = {'person', 'organisation', 'team', 'country', 'place'}
    try:
        scanned = list(aliases.scan(title))
    except Exception:
        scanned = []
    best = None
    for m in scanned:
        typ = m.get('type')
        if typ not in allowed:
            continue
        key = m.get('canonical') or m.get('key')
        if not key or key in _GENERIC:
            continue
        surf = str(m.get('surface') or '')
        score = (len(surf), -title.find(surf) if surf and title.find(surf) >= 0 else 0)
        if best is None or score > best[0]:
            best = (score, _slug(key), typ, surf)
    if best:
        return {'subjectKey': best[1], 'subjectType': best[2],
                'surface': best[3], 'source': 'alias'}
    # Capitalised phrase not starting with a common headline word.
    phrases = []
    for m in re.finditer(r"\b([A-Z][A-Za-z’'.-]+(?:\s+[A-Z][A-Za-z’'.-]+)*)\b", title):
        raw = m.group(1).strip(" .,;:'’\"“”()[]")
        toks = raw.split()
        while toks and toks[0].lower() in PROPER_STOP:
            toks.pop(0)
        while toks and toks[-1].lower() in PROPER_STOP:
            toks.pop()
        if not toks:
            continue
        if len(toks) == 1 and (len(toks[0]) < 3 or toks[0].lower() in PROPER_STOP):
            continue
        surface = ' '.join(toks)
        key = _slug(surface)
        if not key:
            continue
        phrases.append((len(toks), m.start(), surface, key))
    if not phrases:
        return None
    # Prefer the longest proper phrase; ties keep earliest.
    phrases.sort(key=lambda x: (-x[0], x[1]))
    _n, _pos, surface, key = phrases[0]
    typ = 'person' if len(surface.split()) >= 2 else 'other'
    return {'subjectKey': key, 'subjectType': typ,
            'surface': surface, 'source': 'headline'}


_GENERIC = {
    'generic', 'unknown', 'none', 'other', 'news', 'world', 'australia',
    'the', 'a', 'an',
}


def fallback_info(rec, aliases):
    """Return cached headline fallback info or None when no identity exists."""
    cached = rec.get('_r17fb')
    if isinstance(cached, dict):
        return cached or None
    info = _build_fallback_info(rec, aliases)
    rec['_r17fb'] = info or {}
    return info


def _build_fallback_info(rec, aliases):
    if not rec or not rec.get('title'):
        return None
    subj = headline_subject(rec, aliases)
    act = headline_action(rec)
    if not subj or not act or not _day(rec):
        return None
    keys = set()
    keys.add(subj['subjectKey'])
    typed = rec.get('subject') or {}
    if typed.get('key'):
        keys.add(_slug(typed.get('key')))
        if typed.get('surface'):
            keys.add(_slug(typed['surface']))
    # Always include headline proper noun keys for either side.
    return {'subjectKey': subj['subjectKey'], 'keys': keys,
            'subjectType': subj['subjectType'],
            'action': act, 'day': _day(rec),
            'surface': subj['surface'], 'source': subj['source']}


def _record_keys(rec, aliases):
    info = fallback_info(rec, aliases)
    keys = set(info['keys']) if info else set()
    typed = rec.get('subject') or {}
    if typed.get('key'):
        keys.add(_slug(typed['key']))
        if typed.get('surface'):
            keys.add(_slug(typed['surface']))
    if not keys and rec.get('title'):
        subj = headline_subject(rec, aliases)
        if subj:
            keys.add(subj['subjectKey'])
    return keys


def _action_of(rec, aliases):
    info = fallback_info(rec, aliases)
    if info:
        return info.get('action')
    act = rec.get('action')
    return act if act and act not in ('none', 'other') else None


def _place_keys(rec):
    import event as E
    out = set()
    p = rec.get('place') or {}
    if isinstance(p, dict) and p.get('key'):
        out.add(str(p['key']).lower())
    try:
        out |= {str(x).lower() for x in E.named_localities(rec)}
    except Exception:
        pass
    ft = rec.get('fullText') or {}
    if isinstance(ft, dict):
        out |= {str(x).lower() for x in (ft.get('places') or []) if x}
    return out


def _contradiction(a, b, aliases):
    import event as E
    pa, pb = _place_keys(a), _place_keys(b)
    if pa and pb:
        if all(E.places_conflict(x, y) for x in pa for y in pb):
            return True
    ka, kb = E.named_person_keys(a), E.named_person_keys(b)
    if ka and kb and not (ka & kb):
        return True
    aa, ab = _action_of(a, aliases), _action_of(b, aliases)
    if aa and ab and aa != ab:
        return True
    return False


_BODY_ROW_CACHE = None


def _body_rows():
    global _BODY_ROW_CACHE
    if _BODY_ROW_CACHE is None:
        try:
            import review25_new_evidence as NB
            rows = NB.load_body_rows()
        except Exception:
            rows = {}
        _BODY_ROW_CACHE = rows
    return _BODY_ROW_CACHE


def _body_proper(link):
    global _BODY_PROPER
    if _BODY_PROPER is None:
        _BODY_PROPER = {}
    if link in _BODY_PROPER:
        return _BODY_PROPER[link]
    row = _body_rows().get(link) or {}
    text = str(row.get('text') or '')
    if not text.strip():
        _BODY_PROPER[link] = set()
        return _BODY_PROPER[link]
    import review25_new_evidence as NB
    try:
        props = NB._proper_nouns(text)
    except Exception:
        props = set()
    # Exclude bare common words.
    props = {p for p in props if p and p not in PROPER_STOP}
    _BODY_PROPER[link] = props
    return props


def _body_shared(a, b):
    la, lb = a.get('articleLink'), b.get('articleLink')
    if not la or not lb:
        return False
    pa, pb = _body_proper(la), _body_proper(lb)
    return bool(pa & pb)


def headline_match(a, b, aliases, body_mode=False):
    """Direct headline-fallback pair test for a record missing typed fields."""
    ia = fallback_info(a, aliases)
    ib = fallback_info(b, aliases)
    if not ia and not ib:
        return False
    da, db = _day(a), _day(b)
    if not da or da != db:
        return False
    if _contradiction(a, b, aliases):
        return False
    keys_a = _record_keys(a, aliases)
    keys_b = _record_keys(b, aliases)
    subject_match = bool(keys_a & keys_b)
    action_a = _action_of(a, aliases)
    action_b = _action_of(b, aliases)
    if action_a and action_b and action_a != action_b:
        return False
    if subject_match:
        # Require action evidence equal when both have one.
        return bool(action_a and action_a == action_b)
    # Optional body extra signal: shared body proper noun, never required.
    if body_mode and action_a and action_a == action_b:
        if _body_shared(a, b):
            return True
    return False


def attach_headline_groups(records, groups, grouped_ids, enforce_piece_type,
                           aliases, body_mode=False):
    """Attach records missing typed subject/action to groups via headline rule."""
    import event as E
    candidates = []
    for rec in records:
        if id(rec) in grouped_ids:
            continue
        info = fallback_info(rec, aliases)
        if info:
            candidates.append((rec, info))
    candidates.sort(key=lambda x: (str(x[0].get('published') or ''),
                                   str(x[0].get('articleLink') or '')))
    # Index existing members by (day, subject key).
    index = {}

    def add_index(g, rec):
        d = _day(rec)
        if not d:
            return
        for k in _record_keys(rec, aliases):
            index.setdefault((d, k), []).append(g)
        if body_mode and rec.get('articleLink'):
            for prop in _body_proper(rec.get('articleLink')):
                index.setdefault((d, 'body:' + prop), []).append(g)

    for g in groups:
        for rec in g:
            add_index(g, rec)
    added = 0
    new_groups = 0
    for rec, info in candidates:
        d = info['day']
        cand_groups = []
        seen = set()
        lookup_keys = list(info['keys'])
        if body_mode and rec.get('articleLink'):
            lookup_keys += ['body:' + p
                            for p in _body_proper(rec.get('articleLink'))]
        for k in lookup_keys:
            for g in index.get((d, k), []):
                gid = id(g)
                if gid not in seen:
                    seen.add(gid)
                    cand_groups.append(g)
        placed = False
        for g in cand_groups:
            if enforce_piece_type:
                p = rec.get('pieceType') or 'straight_news'
                gp = g[0].get('pieceType') or 'straight_news'
                if p != gp:
                    continue
            if any(headline_match(rec, other, aliases, body_mode)
                   for other in g):
                g.append(rec)
                grouped_ids.add(id(rec))
                add_index(g, rec)
                added += 1
                placed = True
                break
        if not placed:
            # New fallback group; it can collect more fallback records later.
            g = [rec]
            groups.append(g)
            grouped_ids.add(id(rec))
            add_index(g, rec)
            added += 1
            new_groups += 1
    return {'headlineAdded': added, 'headlineNewGroups': new_groups}


LAST_STATS = {}
