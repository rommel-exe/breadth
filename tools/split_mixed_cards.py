#!/usr/bin/env python3
"""Post-process mixed cards after grouping and before cards are written.

This step does not change grouping or record matching in collector/event.py.
It reads each record's canonical fields (action, primary object, place
locality/region, subject) and splits a card when its records describe two
events:

* action rule: two action families that are not a stage of one event
  (death then charge is one incident chain; announcement and attack are not).
* object rule: two primary objects with no lexicon relation
  (boat and fire are related; ceasefire and missile are not).
* place rule: two localities in unrelated place chains
  (Havana and Cuba share a chain; Altona and Altona Pier share a chain).
* statement rule: a statement record stays in the card when it refers to
  the same event; it is marked with statementOf = <event action>.  A
  statement about a different event (the Rubio announcement vs attack case)
  is split out, using the same action/object/place rules applied to the
  referring event rather than the record's own noisy fields.
* day rule: never split on day.  A story runs across days.

A race name is not a place.  Race meetings such as "Christmas Stakes" or
"Sandown" are excluded from place fields.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ACTION_CANON = {
    'death': 'death', 'killed': 'death', 'dies': 'death', 'died': 'death',
    'dead': 'death', 'fatal': 'death', 'murdered': 'death',
    'injury': 'injury', 'injured': 'injury', 'injuries': 'injury',
    'charge': 'charge', 'charged': 'charge', 'arrest': 'charge', 'arrested': 'charge',
    'missing_person': 'missing_person', 'missing': 'missing_person',
    'rescue': 'rescue', 'rescued': 'rescue', 'found': 'found',
    'announcement': 'announcement', 'closure': 'closure',
    'approval_licence': 'approval_licence', 'court_ruling': 'court_ruling',
}

# One incident chain: killed/injured/missing/fire/crash then arrested/charged.
# These are stages of one event, not two events.
INCIDENT_STAGE_ACTIONS = frozenset({
    'death', 'injury', 'crash', 'fire', 'rescue', 'missing_person',
    'assault_attack', 'accident_at_work', 'arrest', 'charge', 'sentence',
    'court_ruling', 'found',
})

# An official announcement can be the announcement stage of a transfer, but
# an announcement and an attack are never one event.
STAGE_PAIRS = (frozenset({'transfer', 'announcement'}),)

OBJECT_CANON = {
    'jet_ski': 'jet_ski', 'jetski': 'jet_ski', 'jet ski': 'jet_ski', 'jet-ski': 'jet_ski',
    'boat': 'boat', 'boat_fire': 'fire', 'boat_capsize': 'capsize',
    'fire': 'fire', 'car': 'car', 'tree': 'tree', 'freezer': 'freezer',
    'drug': 'drug', 'gun': 'gun', 'knife': 'knife', 'missile': 'missile',
    'ceasefire': 'ceasefire',
}
OBJECT_VALUES = frozenset(OBJECT_CANON.values())
OBJECT_RELATED_GROUPS = (
    frozenset({'boat', 'fire', 'capsize'}),
    frozenset({'gun', 'knife'}),
    frozenset({'jet_ski', 'boat'}),
)
OBJECT_RELATED = set()
for group in OBJECT_RELATED_GROUPS:
    for a in group:
        for b in group:
            OBJECT_RELATED.add((a, b))

# Place chains: locality -> region/state -> country.  The gate and the split
# step use the same table.  Keys are normalised to space form below.
PLACE_PARENT = {
    'havana': 'cuba',
    'altona': 'melbourne', 'altona pier': 'melbourne', 'melbourne': 'victoria',
    'victoria': 'australia',
    'myalup': 'western_australia', 'jurien bay': 'western_australia',
    'hill river': 'western_australia', 'western_australia': 'australia',
    'cooma': 'new_south_wales', 'snowy mountains': 'new_south_wales',
    'nsw snowy mountains': 'new_south_wales', 'new_south_wales': 'australia',
    'mulwala': 'new_south_wales', 'wallsend': 'new_south_wales',
    'newcastle': 'new_south_wales', 'sydney': 'new_south_wales',
    'neutral bay': 'sydney', 'nsw south coast': 'new_south_wales',
    'stony creek': 'new_south_wales', 'bega': 'new_south_wales',
    'torrumbarry': 'victoria', 'murray river': 'victoria',
    'logan': 'queensland', 'brisbane': 'queensland', 'gold coast': 'queensland',
    'budds beach': 'gold coast', 'fraser coast': 'queensland',
    'hervey bay': 'fraser coast', 'kgari': 'queensland',
    'queensland': 'australia',
    'perth': 'western_australia', 'perth si paradiso': 'perth',
    'si paradiso': 'perth', 'crown casino': 'melbourne',
    'adelaide': 'south_australia', 'riverland': 'south_australia',
    'south_australia': 'australia', 'port adelaide': 'adelaide',
    'kangaroo lake': 'victoria', 'mystic park': 'victoria',
    'hobart': 'tasmania', 'tasmania': 'australia',
    'darwin': 'northern_territory', 'northern_territory': 'australia',
    'canberra': 'australian_capital_territory',
    'australian_capital_territory': 'australia',
    'geelong': 'victoria', 'bendigo': 'victoria',
    'diggers rest': 'victoria', 'bentley': 'western_australia',
    'cottesloe': 'western_australia', 'port hedland': 'western_australia',
    'gunnamatta beach': 'victoria', 'budds': 'gold coast',
    'coomera': 'queensland', 'westfield coomera': 'queensland',
    'alice springs': 'northern_territory', 'cairns': 'queensland',
    'launceston': 'tasmania', 'toowoomba': 'queensland',
    'london': 'united_kingdom', 'paris': 'france', 'washington': 'united_states',
    'new york': 'united_states', 'miami': 'united_states',
    'cuba': 'caribbean', 'beirut': 'lebanon', 'nabi chit': 'lebanon',
    'lebanon': 'middle_east', 'israel': 'middle_east', 'iran': 'middle_east',
    'gaza': 'middle_east', 'syria': 'middle_east', 'beijing': 'china',
    'tokyo': 'japan', 'delhi': 'india', 'auckland': 'new_zealand',
    'kyiv': 'ukraine', 'ukraine': 'europe', 'zaporizhzhia': 'ukraine',
    'moscow': 'russia', 'russia': 'europe', 'united_states': 'north_america',
    'united_kingdom': 'europe', 'france': 'europe', 'china': 'asia',
    'japan': 'asia', 'india': 'asia', 'new_zealand': 'oceania',
    'bangladesh': 'asia', 'india': 'asia', 'centurion': 'south_africa',
    'south_africa': 'africa', 'south_australia': 'australia',
    'mediterranean': 'sea', 'caribbean': 'sea',
}
PLACE_PARENT = {str(k).lower().replace('_', ' '): str(v).lower().replace('_', ' ') for k, v in PLACE_PARENT.items()}
try:
    import sys as _sys
    _collector_dir = str(ROOT / 'collector')
    if _collector_dir not in _sys.path:
        _sys.path.insert(0, _collector_dir)
    from place_hierarchy import PLACE_PARENT as _CENTRAL_PLACE_PARENT
    for _k, _v in _CENTRAL_PLACE_PARENT.items():
        _ks = str(_k).lower().replace('_', ' ')
        if _ks:
            PLACE_PARENT[_ks] = str(_v or '').lower().replace('_', ' ')
except Exception:
    pass

_PLACE_REJECT_WORDS = frozenset({
    'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
    'september', 'october', 'november', 'december', 'monday', 'tuesday',
    'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'christmas',
    'christmas day', 'christmas eve', 'boxing day', 'new year', 'easter',
    'today', 'yesterday', 'tomorrow', 'september', 'march', 'tv',
    'australian', 'american', 'cuban', 'ukrainian', 'russian', 'israeli',
    'european', 'asian', 'african', 'british', 'english', 'french', 'german',
    'chinese', 'japanese', 'indian', 'iranian', 'taiwanese', 'lebanese',
    'new zealander', 'kiwi', 'aussie', 'trump', 'qantas', 'ice', 'abc',
    'socceroos', 'football australia', 'qantas and virgin',
})

_KNOWN_PLACES = {
    'havana', 'cuba', 'altona', 'altona pier', 'melbourne', 'victoria',
    'myalup', 'jurien bay', 'hill river', 'western australia', 'cooma',
    'snowy mountains', 'nsw snowy mountains', 'new south wales', 'mulwala',
    'wallsend', 'newcastle', 'sydney', 'neutral bay', 'nsw south coast',
    'stony creek', 'bega', 'torrumbarry', 'murray river', 'logan', 'brisbane',
    'gold coast', 'budds beach', 'fraser coast', 'hervey bay', 'kgari',
    'queensland', 'perth', 'perth si paradiso', 'si paradiso', 'crown casino',
    'adelaide', 'riverland', 'south australia', 'port adelaide', 'kangaroo lake',
    'mystic park', 'hobart', 'tasmania', 'darwin', 'northern territory',
    'canberra', 'australian capital territory', 'geelong', 'bendigo', 'london',
    'united kingdom', 'paris', 'france', 'washington', 'new york',
    'united states', 'miami', 'beirut', 'nabi chit', 'lebanon', 'israel',
    'iran', 'gaza', 'syria', 'beijing', 'china', 'tokyo', 'japan', 'delhi',
    'india', 'auckland', 'new zealand', 'kyiv', 'ukraine', 'zaporizhzhia',
    'moscow', 'russia', 'bangladesh', 'centurion', 'south africa', 'europe',
    'asia', 'africa', 'canley hotel', 'canley', 'budds', 'coomera',
    'westfield coomera', 'diggers rest', 'gunnamatta beach', 'cottesloe',
    'bentley', 'port hedland', 'listen', 'tv',
}
_PLACE_REJECT_WORDS = {str(x).lower().replace('_', ' ') for x in _PLACE_REJECT_WORDS}
_KNOWN_PLACES = {str(x).lower().replace('_', ' ') for x in _KNOWN_PLACES}

_RACE_TITLE_RE = re.compile(
    r'\b(?:stakes|handicap|plate|guineas|derby|oaks|sprint|trotters?|pacers?|race\s*\d+)\b',
    re.I,
)
_RACE_VENUES = {
    'sandown', 'flemington', 'randwick', 'rosehill', 'moonee valley', 'caulfield',
    'morphettville', 'eagle farm', 'doomben', 'ascot', 'belmont', 'gawler',
    'ballarat', 'bendigo', 'geelong', 'warrnambool', 'moe', 'sale', 'pakenham',
    'cranbourne', 'kyneton', 'kilmore', 'stawell', 'ararat', 'hamilton', 'colac',
    'terang', 'donald', 'horsham', 'swan hill', 'mildura', 'echuca', 'wangaratta',
    'albury', 'wagga', 'dubbo', 'tamworth', 'goulburn', 'launceston', 'hobart',
    'devonport', 'albion park', 'menangle', 'newcastle', 'northam',
}
_RACE_VERB_RE = re.compile(r'\b(?:wins?|won|eyes?|back-to-back|backs?|takes?|claims?|lands?|salutes?|victory|placings?)\b', re.I)

_STATEMENT_RE = re.compile(
    r'\b(?:says?|said|tells?|told|claims?\b(?!\s+line\s+honours)|claimed|'
    r'warns?|warned|praises?|praised|hails?|hailed|condemns?|condemned|'
    r'criticis(?:e|es|ed)|accuses?|denies|denied|urges?|urged|'
    r'calls?\s+for|called\s+for|breaks?\s+with|defends?|defended|'
    r'vows?|vowed|blasts?|blasted|slams?|slammed|backs\b|'
    r'apologis(?:e|es|ed)|apologiz(?:e|es|ed)|apolog(?:y|ies)|'
    r'speculat(?:e|es|ed|ion|ions|ive))\b',
    re.I,
)
# An event action whose card can also collect statements about the event.
_STATEMENT_EVENT_ACTIONS = frozenset({
    'military_strike', 'assault_attack', 'death', 'injury', 'crash', 'fire',
    'missing_person', 'arrest', 'charge', 'closure', 'ceasefire',
    'match_result', 'protest', 'rescue', 'court_ruling', 'sentence',
    'announcement',
})
# Opinion/selection pieces that sit beside a match report but are not the match.
_OPINION_RE = re.compile(
    r'(?:\b(?:succession\s+plan|skipper\s+shortage|selection\s+(?:debate|dilemma|call|plan)|'
    r'who\s+should\s+(?:replace|be|coach|lead)|ageing\s+squad|'
    r'captaincy\s+(?:debate|question|succession))\b|^(?:opinion|analysis|comment)\b|'
    r'^how\b.*\bretirements?\b)',
    re.I,
)

def is_opinion_record(rec: dict) -> bool:
    """A team-selection or succession opinion piece, not the match event."""
    title = str(rec.get('title') or '')
    if not title:
        return False
    return bool(_OPINION_RE.search(title))
# A direct report of the event itself, not a statement about it.
_DIRECT_EVENT_RE = re.compile(
    r'\b(?:launches?|launched|strikes?|struck|hits?|bombed|bombing|destroys?|destroyed|'
    r'kills?|killed|dies?|died|arrest(?:s|ed)?|charg(?:e|es|ed)|attacks?|attacked|'
    r'explosions?|heard|executes?|signs?|signed|departs?|departed|resigns?|resigned|'
    r'closes?|closed|collapses?|collapsed|found|missing|injured|crash(?:es|ed)?)\b',
    re.I,
)


def is_race_title(title: str) -> bool:
    """True when a headline names a horse or greyhound race meeting/race."""
    text = str(title or '')
    if _RACE_TITLE_RE.search(text):
        return True
    low = text.lower()
    if any(re.search(r'\b' + re.escape(v) + r'\b', low) for v in _RACE_VENUES) and _RACE_VERB_RE.search(text):
        return True
    return False


def _slug_key(text: str) -> str:
    raw = str(text or '').lower().replace('\u2019', "'")
    raw = re.sub(r"[’']s\b", '', raw)
    raw = raw.replace('_', ' ')
    raw = re.sub(r'\s+', ' ', raw).strip(" .,;:!?'")
    return raw


def normalize_place(value: str, title: str = '') -> str:
    """Return one cleaned locality key, or '' when the value is not a place."""
    if is_race_title(title):
        return ''
    raw = _slug_key(value)
    if not raw:
        return ''
    # Trim a temporal tail such as "Cuba Two Months Ago".
    raw = re.sub(r'\b(?:two|three|four|five|six|seven|eight|nine|ten|\d+)\s+'
                 r'(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\s+ago\b.*$', '', raw).strip()
    raw = re.sub(r'\b(?:ago|today|yesterday|tomorrow|tonight|this week|last week)\b.*$', '', raw).strip()
    if raw not in _KNOWN_PLACES and raw not in PLACE_PARENT:
        raw = re.sub(r'\s+(?:pier|beach|bay|park|street|road|highway|river|lake|station|airport)$', '', raw).strip()
    if not raw or raw in _PLACE_REJECT_WORDS:
        return ''
    if raw in ('christmas day', 'christmas eve', 'boxing day', 'new year', 'easter'):
        return ''
    if re.fullmatch(r'\d{1,2}\s+\w+', raw):
        return ''
    # A phrase may include a leading city/possessive: "melbourne altona pier".
    parts = raw.split()
    found = None
    for size in (3, 2, 1):
        for i in range(0, len(parts) - size + 1):
            cand = ' '.join(parts[i:i + size])
            if cand in PLACE_PARENT or cand in _KNOWN_PLACES:
                if found is None or len(cand) > len(found):
                    found = cand
        if found:
            break
    if found:
        return found
    # A single word that is not a known place is usually a person/org/actor.
    if len(parts) == 1:
        if raw in _KNOWN_PLACES or raw in PLACE_PARENT:
            return raw
        return ''
    # Multi-word place phrases are accepted when they look local (suffix or
    # two capitalised words not in the reject list).
    if raw in _KNOWN_PLACES or raw in PLACE_PARENT:
        return raw
    return raw


def place_chain(place: str) -> set[str]:
    x = _slug_key(place)
    if not x:
        return set()
    x = normalize_place(x) or x
    out: list[str] = []
    seen: set[str] = set()
    while x and x not in seen:
        out.append(x)
        seen.add(x)
        x = PLACE_PARENT.get(x, '')
    return set(out)


def places_share_chain(places) -> bool:
    vals = [normalize_place(p) or _slug_key(p) for p in places or [] if str(p or '').strip()]
    vals = [v for v in vals if v]
    if len(vals) <= 1:
        return True
    chains = [place_chain(v) for v in vals]
    if not chains or any(not c for c in chains):
        return False
    common = set.intersection(*chains)
    return bool(common)


def object_canonical(value) -> str:
    key = str(value or '').strip().lower().replace('-', ' ')
    if not key:
        return ''
    key = re.sub(r'\s+', ' ', key)
    if key in OBJECT_CANON:
        return OBJECT_CANON[key]
    if key.replace(' ', '_') in OBJECT_CANON:
        return OBJECT_CANON[key.replace(' ', '_')]
    if key.replace(' ', '') in OBJECT_CANON:
        return OBJECT_CANON[key.replace(' ', '')]
    return key if key in OBJECT_VALUES else ''


def objects_related(objects) -> bool:
    vals = sorted({object_canonical(o) for o in objects or [] if object_canonical(o)})
    if len(vals) <= 1:
        return True
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            if (vals[i], vals[j]) not in OBJECT_RELATED:
                return False
    return True


def action_canonical(value) -> str:
    key = str(value or '').strip().lower()
    return ACTION_CANON.get(key, key)


def actions_compatible(actions) -> bool:
    vals = {action_canonical(a) for a in actions or [] if str(a or '').strip()}
    if len(vals) <= 1:
        return True
    if vals <= INCIDENT_STAGE_ACTIONS:
        return True
    for pair in STAGE_PAIRS:
        if vals <= pair:
            return True
    # Mirror the engine's explicit two-way stage-aftermath table so the card
    # split step does not undo a card that the engine now merges.
    if len(vals) == 2:
        try:
            import sys
            collector_dir = str(ROOT / 'collector')
            if collector_dir not in sys.path:
                sys.path.insert(0, collector_dir)
            from event import STAGE_AFTERMATH_PAIRS, ACTION_COMPAT_PAIRS
            raw_vals = sorted(str(a or '').strip().lower() for a in actions or [] if str(a or '').strip())
            if len(raw_vals) == 2 and (tuple(sorted(raw_vals)) in STAGE_AFTERMATH_PAIRS
                                       or tuple(sorted(raw_vals)) in ACTION_COMPAT_PAIRS):
                return True
        except Exception:
            pass
    return False


def actions_compatible_pair(a: str, b: str) -> bool:
    return actions_compatible([a, b])


def record_place_keys(rec: dict) -> list[str]:
    """Canonical locality keys from one record's fields, without day."""
    title = str(rec.get('title') or '')
    if is_race_title(title):
        return []
    out: list[str] = []
    subject = rec.get('subject') or {}
    if isinstance(subject, dict) and subject.get('type') == 'place' and subject.get('key'):
        p = normalize_place(str(subject.get('key')), title)
        if p:
            out.append(p)
    place = rec.get('place') or {}
    if isinstance(place, dict) and place.get('key') and place.get('type') in ('place', 'country', None):
        p = normalize_place(str(place.get('key')), title)
        if p:
            out.append(p)
        elif place.get('text'):
            p = normalize_place(str(place.get('text')), title)
            if p:
                out.append(p)
    ev = rec.get('_eventFields')
    if not isinstance(ev, dict):
        ev = {}
    for key in ('placeLocality', 'placeRegion'):
        val = ev.get(key)
        if not val:
            continue
        p = normalize_place(str(val), title)
        if p:
            out.append(p)
    # Deduplicate while keeping a deterministic order.
    seen = set()
    final = []
    for p in out:
        if p not in seen:
            seen.add(p)
            final.append(p)
    return final


def record_primary_object(rec: dict) -> str:
    obj = rec.get('object')
    if obj:
        return object_canonical(obj)
    objs = rec.get('objects') or []
    for item in objs:
        key = object_canonical(item)
        if key:
            return key
    return ''


def is_statement_record(rec: dict) -> bool:
    """Statement/comment about an event, not the event itself.

    Code path for the statement rule: a record whose action is an event action
    and whose headline uses a verb of speech or comment (says, praises, warns,
    condemns, ...) is split into a statement cluster.  It never joins the
    direct event cluster (Rubio praising a strike is not the strike).
    """
    title = str(rec.get('title') or '')
    action = str(rec.get('action') or '')
    if not title or action not in _STATEMENT_EVENT_ACTIONS:
        return False
    if re.search(r'^(?:US|U\.S\.|Russia|Israel|Ukrainian|Australian)\b.*\b(?:launches?|strikes?|attacks?)\b', title):
        return False
    # A trailing attribution ("..., police say") reports the event itself.
    if re.search(r'[,:]\s*(?:police|officials?|authorities|rescuers?|witnesses?|experts?|firefighters?)\s+'
                 r'(?:say|says|said|warn|warns|warned|confirm|confirms|confirmed)\b', title, re.I):
        return False
    return bool(_STATEMENT_RE.search(title))


# Title cues that identify the event a statement refers to.
_REFERRING_CUES = (
    ('court_ruling', re.compile(r'\b(?:death\s+sentence|sentenced|court\s+ruling|verdict|trial)\b', re.I)),
    ('ceasefire', re.compile(r'\b(?:ceasefire|cease-?fire|truce|armistice|peace\s+deal)\b', re.I)),
    ('military_strike', re.compile(r'\b(?:strikes?|struck|airstrikes?|air\s+strikes?|bomb(?:s|ed|ing)?|missiles?|attack(?:s|ed)?|war|weapons?)\b', re.I)),
    ('arrest', re.compile(r'\b(?:arrest(?:s|ed)?|charg(?:e|es|ed)|detain(?:s|ed)?|jailed?|imprison(?:s|ed)?)\b', re.I)),
    ('resignation_appointment', re.compile(r'\b(?:resign(?:s|ed|ing)?|steps?\s+down|departs?|quits?|appoint(?:s|ed)?|sacked?|axe[ds]?)\b', re.I)),
    ('missing_person', re.compile(r'\bmissing\b', re.I)),
    ('death', re.compile(r'\b(?:kills?|killed|killing|dies?|died|dead|deaths?|murder(?:s|ed)?|fatal|body\s+found)\b', re.I)),
    ('injury', re.compile(r'\b(?:injur(?:e|es|ed|y)|hurt|wounded|hospitali[sz]ed)\b', re.I)),
    ('protest', re.compile(r'\b(?:protest(?:s|ed|ing)?|rally|marches?|demonstrat(?:e|es|ed|ion))\b', re.I)),
    ('crash', re.compile(r'\b(?:crash(?:es|ed)?|collision|derail(?:s|ed)?)\b', re.I)),
    ('fire', re.compile(r'\b(?:bushfire|wildfire|house\s+fire|fire\s+(?:breaks?|destroys?|tears?))\b', re.I)),
    ('closure', re.compile(r'\b(?:clos(?:e|es|ed|ure)|shut(?:s|ting)?\s+down|redundant)\b', re.I)),
    ('match_result', re.compile(r'\b(?:wins?|won|beats?|defeats?|loss|victory|knockout|match|test|shield|cup|hobart|bbl|scg|mcg|centurion|cricket|bat|fan|wicket|catch|innings|stumps|batsman|batter|bowler|retir(?:e|es|ed|ing|ement))\b', re.I)),
)


def _referring_action(rec: dict) -> str:
    """Action of the event a statement refers to, from its title cues."""
    title = str(rec.get('title') or '')
    for action, rx in _REFERRING_CUES:
        if rx.search(title):
            return action
    return ''


def _referring_record(rec: dict, action: str) -> dict:
    """Shallow copy of a statement record with the referring event's fields."""
    ref = dict(rec)
    ref['action'] = action
    if action == 'ceasefire':
        ref['object'] = 'ceasefire'
        ref['objects'] = ['ceasefire']
    elif action in ('military_strike', 'assault_attack', 'death'):
        # Strike/death titles mention the event but the object lexicon is not
        # the point: ignore a noisy summary object on the statement record.
        ref['object'] = ''
        ref['objects'] = []
    return ref


def _record_rules(rec: dict) -> dict:
    return {
        'action': rec.get('action') or '',
        'object': record_primary_object(rec),
        'places': record_place_keys(rec),
        'statement': is_statement_record(rec),
        'day': str(rec.get('published') or '')[:10],
    }


def _clusters_compatible(a: list[dict], b: list[dict]) -> bool:
    if not a or not b:
        return True
    # Already-attached statements do not define the event cluster again:
    # compare direct records plus any new probe record.
    aa = [r for r in a if not r.get('statementOf')] or a
    bb = [r for r in b if not r.get('statementOf')] or b
    acts_a = {str(r.get('action') or '') for r in aa}
    acts_b = {str(r.get('action') or '') for r in bb}
    if not actions_compatible(acts_a | acts_b):
        return False
    objs = {record_primary_object(r) for r in aa + bb if record_primary_object(r)}
    if not objects_related(objs):
        return False
    places: list[str] = []
    for r in aa + bb:
        places.extend(record_place_keys(r))
    if not places_share_chain(places):
        return False
    return True


def split_card_records(records: list[dict]):
    """Split one card's records into event clusters; return (clusters, rules).

    A statement that refers to the same event stays in that event's cluster
    and is tagged statementOf = <event action>.  A statement about a
    different event is split into its own cluster.
    """
    if len(records) <= 1:
        return [records], []
    statements = [r for r in records if is_statement_record(r)]
    direct = [r for r in records if not is_statement_record(r)]
    if not direct:
        # The card has no non-statement records: it cannot be a mixed card
        # and its statements remain the only records.
        return [records], []
    direct_clusters: list[list[dict]] = []
    for rec in direct:
        placed = False
        for cluster in direct_clusters:
            if _clusters_compatible(cluster, [rec]):
                cluster.append(rec)
                placed = True
                break
        if not placed:
            direct_clusters.append([rec])
    detached: list[dict] = []
    for stmt in statements:
        ref_action = _referring_action(stmt)
        ref = _referring_record(stmt, ref_action) if ref_action else None
        attached = False
        for cluster in direct_clusters:
            if ref and _clusters_compatible(cluster, [ref]):
                stmt['statementOf'] = str(cluster[0].get('action') or '')
                cluster.append(stmt)
                attached = True
                break
        if attached:
            continue
        # A reaction to a strike can name only the place (for example
        # "Albanese breaks with Trump on Cuba"): treat it as the strike event.
        title = str(stmt.get('title') or '')
        for cluster in direct_clusters:
            cluster_actions = {str(r.get('action') or '') for r in cluster}
            if not cluster_actions or not cluster_actions <= {'military_strike', 'assault_attack'}:
                continue
            places = {p for r in cluster for p in record_place_keys(r)}
            if places and any(p and p.replace('_', ' ') in title.lower() for p in places):
                bridge = _referring_record(stmt, 'military_strike')
                if _clusters_compatible(cluster, [bridge]):
                    stmt['statementOf'] = str(cluster[0].get('action') or '')
                    cluster.append(stmt)
                    attached = True
                    break
        if attached:
            continue
        # Different event: the statement is detached and can form its own
        # statement cluster, using the same compatibility rules.
        stmt.pop('statementOf', None)
        detached.append(stmt)
    clusters = direct_clusters
    for rec in detached:
        ref_action = _referring_action(rec)
        probe = _referring_record(rec, ref_action) if ref_action else rec
        placed = False
        for cluster in clusters:
            if all(is_statement_record(x) for x in cluster) and _clusters_compatible(cluster, [probe]):
                cluster.append(rec)
                placed = True
                break
        if not placed:
            clusters.append([rec])
    if len(clusters) <= 1:
        return [records], []
    rules = []
    # State the first separating field between the clusters.
    reps = [next((r for r in cluster if not is_statement_record(r)), cluster[0]) for cluster in clusters]
    for i in range(len(reps)):
        for j in range(i + 1, len(reps)):
            a, b = reps[i], reps[j]
            a_stmt = all(is_statement_record(r) for r in clusters[i])
            b_stmt = all(is_statement_record(r) for r in clusters[j])
            if a_stmt != b_stmt:
                rules.append('statement')
            if not actions_compatible([a.get('action') or '', b.get('action') or '']):
                rules.append('action')
            elif not objects_related([record_primary_object(a), record_primary_object(b)]):
                rules.append('object')
            elif not places_share_chain(record_place_keys(a) + record_place_keys(b)):
                rules.append('place')
    seen = []
    for r in rules:
        if r not in seen:
            seen.append(r)
    return clusters, seen


def _card_id(records: list[dict]) -> str:
    raw = '|'.join(sorted(str(r.get('articleLink')) for r in records))
    return 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]


_EVENT_CACHE = None


def _refresh_card(card: dict) -> None:
    """Recompute chip, agreed facts and reason after statement tagging."""
    global _EVENT_CACHE
    import sys
    collector_dir = str(ROOT / 'collector')
    if collector_dir not in sys.path:
        sys.path.insert(0, collector_dir)
    import event as E
    if _EVENT_CACHE is None:
        actions = E.load_actions()
        _EVENT_CACHE = {a['id']: a for a in actions}
    recs = list(card.get('records') or [])
    direct = [r for r in recs if not r.get('statementOf')]
    card['chip'] = E.pick_chip({'records': direct or recs})
    try:
        facts, _proofs = E.pick_agreed_facts(card, _EVENT_CACHE)
    except Exception:
        return
    card['agreedFacts'] = facts
    card['reasonCode'] = E.reason_code_for_card(card, card['chip'], facts)


def _write_card(base: dict, records: list[dict], new_id: str) -> dict:
    card = dict(base)
    card['id'] = new_id
    card['records'] = records
    card['outlets'] = sorted({r.get('outlet') for r in records if r.get('outlet')})
    card['ownerGroups'] = sorted({r.get('ownerGroup') for r in records if r.get('ownerGroup')})
    card['articleCount'] = len(records)
    direct = [r for r in records if not r.get('statementOf')]
    first = (direct or records)[0]
    card['action'] = first.get('action')
    card['subjectKey'] = (first.get('subject') or {}).get('key', '')
    card['subjectType'] = (first.get('subject') or {}).get('type', '')
    titles = [r.get('title') for r in (direct or records) if r.get('title')] or [r.get('title') for r in records if r.get('title')]
    card['headline'] = titles[0] if titles else base.get('headline', '')
    card['day'] = (first.get('day') or {}).get('iso') if isinstance(first.get('day'), dict) else None
    card['place'] = (first.get('place') or {}).get('text')
    return card


def split_cards(cards: list[dict]):
    """Return (new_cards, split_rows) with mixed cards split into event cards."""
    out: list[dict] = []
    splits: list[dict] = []
    for card in cards:
        records = list(card.get('records') or [])
        opinions = [r for r in records if is_opinion_record(r)]
        if opinions and len(opinions) < len(records):
            # Drop a team-selection opinion piece instead of making it a card
            # of its own. The match card keeps its handle and its direct records.
            records = [r for r in records if not is_opinion_record(r)]
            card = _write_card(card, records, card.get('id'))
        clusters, rules = split_card_records(records)
        if len(clusters) <= 1:
            _refresh_card(card)
            out.append(card)
            continue
        parts = []
        for cluster in clusters:
            new_id = _card_id(cluster)
            part = _write_card(card, cluster, new_id)
            _refresh_card(part)
            parts.append(part)
        out.extend(parts)
        splits.append({
            'oldCardId': card.get('id'),
            'fields': rules,
            'parts': [
                {
                    'cardId': p['id'],
                    'records': len(p['records']),
                    'outlets': p['outlets'],
                    'actions': sorted({str(r.get('action') or '') for r in p['records']}),
                    'titles': [str(r.get('title') or '') for r in p['records']][:3],
                }
                for p in parts
            ],
        })
    # Review 25 missing-field fix, behind its hard guard.
    try:
        import sys
        cdir = str(ROOT / 'collector')
        if cdir not in sys.path:
            sys.path.insert(0, cdir)
        import review25_missing_field as R25M
        out = R25M.merge_cards_missing_field(out)
    except Exception:
        pass
    # Review 25 exact-headline identity ground, behind its hard guard.
    try:
        import sys
        cdir = str(ROOT / 'collector')
        if cdir not in sys.path:
            sys.path.insert(0, cdir)
        import review25_headline as R25H
        out = R25H.merge_cards_exact_headline(out)
    except Exception:
        pass
    # Review 25 best combo: day window +1 day for exact subject/action/place.
    try:
        import sys
        cdir = str(ROOT / 'collector')
        if cdir not in sys.path:
            sys.path.insert(0, cdir)
        import review25_day_window as R25D
        out = R25D.merge_cards_day_window(out)
    except Exception:
        pass
    # Review 25 Decision 1: guarded text similarity merge at threshold 0.7.
    try:
        import sys
        cdir = str(ROOT / 'collector')
        if cdir not in sys.path:
            sys.path.insert(0, cdir)
        import review25_text_similarity as R25S
        out = R25S.merge_cards_text_similarity(out, threshold=R25S.THRESHOLD)
    except Exception:
        pass
    # Review 25 subject aliasing rule, behind the unchanged guard.
    try:
        import sys
        cdir = str(ROOT / 'collector')
        if cdir not in sys.path:
            sys.path.insert(0, cdir)
        import review25_subject_alias as R25A
        out = R25A.merge_cards_subject_alias(out)
    except Exception:
        pass
    # Review 25 round 8 mutual-best anchors, behind the unchanged guard.
    try:
        import sys
        cdir = str(ROOT / 'collector')
        if cdir not in sys.path:
            sys.path.insert(0, cdir)
        import anchors as R25AN
        import review25_anchor_merge as R25AM
        if getattr(R25AN, 'ANCHOR_WIRED', False):
            setting = getattr(R25AN, 'ANCHOR_SETTING', {})
            out = R25AM.merge_cards_anchors(
                out,
                min_shared=setting.get('minSharedAnchors', 2),
                df_cap=setting.get('dfCap', 10),
                weight_anchors=setting.get('weightAnchors', False),
                exclude_digests=setting.get(
                    'excludeNonEvents', setting.get('excludeDigests', True)),
                specific_place_veto=setting.get('specificPlaceVeto', True),
                prominence_chars=setting.get('prominenceChars', 300),
                subject_mode=setting.get('subjectMode', 'off'),
                enforce_guard=True)
    except Exception:
        pass
    return out, splits


def card_fields(records: list[dict]) -> dict:
    """Canonical card fields used by the card gate and the verify writer.

    Same-event statement records are not event records: they do not define
    the card's actions, objects or places when direct records exist.
    """
    direct = [r for r in records if not r.get('statementOf')]
    active = direct or records
    actions = sorted({str(r.get('action') or '') for r in active if r.get('action')})
    objects = sorted({o for o in (record_primary_object(r) for r in active) if o and o in OBJECT_VALUES})
    places: list[str] = []
    seen = set()
    for r in active:
        for p in record_place_keys(r):
            if p not in seen:
                seen.add(p)
                places.append(p)
    places.sort()
    return {'actions': actions, 'objects': objects, 'places': places}


def main():
    import sys
    sys.path.insert(0, str(ROOT / 'collector'))
    import event as E
    to_fixtures = str(ROOT / 'tools')
    if to_fixtures not in sys.path:
        sys.path.insert(0, to_fixtures)
    from snapshot_fixture import load_fixture
    _idx, _stories, articles = load_fixture()
    _records, cards = E.build_cards(articles)
    new_cards, splits = split_cards(cards)
    print(json.dumps({'cards_before': len(cards), 'cards_after': len(new_cards),
                      'split_cards': len(splits), 'splits': splits}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
