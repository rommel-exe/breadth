"""Stage 2B event engine, built beside the old grouping/chip engine.

The old engine in collector/collect.py stays in place. This module reads the
closed action list in collector/actions.json and the alias tables in
collector/subject_aliases.json, extracts one typed record per article, groups
records into events, and derives chip, agreed facts, proof lines and a reason
code for every card.

No record ever groups on an empty subject, an empty action, or none/other.
"""
from __future__ import annotations
import copy

import collections
import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path

from place_hierarchy import (
    PLACE_PARENT as _PLACE_HIERARCHY_PARENT,
    normalize_place_key,
    place_chain,
    place_known,
    places_conflict,
    places_compatible,
)

ROOT = Path(__file__).resolve().parent.parent
ACTIONS_PATH = ROOT / 'collector' / 'actions.json'
ALIASES_PATH = ROOT / 'collector' / 'subject_aliases.json'
ENGINE_FLAG_ENV = 'BREADTH_EVENT_ENGINE'
VALID_ENGINES = ('legacy', 'event2b')


GATE_REPORT_PATH = ROOT / 'docs' / 'event-2b-report.json'


def event2b_gate_passed(report_path=None) -> bool:
    path = Path(report_path) if report_path else GATE_REPORT_PATH
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return bool((data.get('gate') or {}).get('passed'))
    except Exception:
        return False


def require_event2b_gate(report_path=None) -> None:
    """Refuse event2b serving unless the recorded gate has passed."""
    if not event2b_gate_passed(report_path):
        raise RuntimeError(
            'event2b serving refused: the gate in docs/event-2b-report.json has not passed'
        )


def selected_engine() -> str:
    """Flag that chooses which engine fills data. Default is the old engine."""
    value = os.environ.get(ENGINE_FLAG_ENV, 'legacy').strip().lower()
    if value not in VALID_ENGINES:
        raise ValueError(f'{ENGINE_FLAG_ENV} must be one of {VALID_ENGINES}, got {value!r}')
    if value == 'event2b':
        require_event2b_gate()
    return value


def engine_is_new() -> bool:
    return selected_engine() == 'event2b'

SUBJECT_TYPES = {'person', 'organisation', 'team', 'place', 'country', 'role'}

OUTLET_OWNER_GROUP = {
    'guardian-au': 'Guardian',
    'the-australian': 'News Corp',
    'daily-telegraph': 'News Corp',
    'herald-sun': 'News Corp',
    'courier-mail': 'News Corp',
    'advertiser': 'News Corp',
    'mercury': 'News Corp',
    'smh': 'Nine',
    'the-age': 'Nine',
    'afr': 'Nine',
    'the-west-australian': 'Seven West Media',
    'canberra-times': 'ACM',
}

GENERIC_SUBJECTS = {
    'man', 'woman', 'men', 'women', 'boy', 'girl', 'child', 'children', 'teen', 'teenager',
    'people', 'person', 'persons', 'police', 'officers', 'workers', 'residents', 'driver',
    'drivers', 'rider', 'suspect', 'suspects', 'officials', 'authorities', 'company',
    'companies', 'government', 'governments', 'council', 'councils', 'family', 'families',
    'father', 'mother', 'couple', 'passenger', 'passengers', 'swimmers', 'fans', 'victims',
    'soldiers', 'civilians', 'crowd', 'crowds', 'group', 'groups', 'workers', 'staff',
    'employees', 'locals', 'tourists', 'travellers', 'court', 'commission', 'minister',
    'premier', 'prime minister', 'president', 'coach', 'captain', 'ceo', 'boss', 'director',
}

COMMON_SENTENCE_START = {
    'the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'and', 'or', 'but', 'as', 'after',
    'before', 'when', 'while', 'despite', 'following', 'from', 'with', 'by', 'is', 'are',
    'was', 'were', 'has', 'have', 'had', 'this', 'that', 'these', 'those', 'it', 'he', 'she',
    'they', 'we', 'you', 'new', 'first', 'last', 'next', 'two', 'three', 'four', 'five', 'six',
    'seven', 'eight', 'nine', 'ten', 'one', 'monday', 'tuesday', 'wednesday', 'thursday',
    'friday', 'saturday', 'sunday', 'january', 'february', 'march', 'april', 'may', 'june',
    'july', 'august', 'september', 'october', 'november', 'december', 'christmas', 'boxing',
    'easter', 'prime', 'deputy', 'former', 'federal', 'state', 'police', 'fire', 'weather',
    'why', 'how', 'what', 'who', 'where', 'when', 'live', 'watch', 'read', 'update', 'updates',
    'breaking', 'exclusive', 'opinion', 'analysis', 'video', 'photo', 'photos', 'search',
    'man', 'woman', 'boy', 'girl', 'teen', 'child', 'two', 'three', 'four', 'five', 'several',
    'multiple', 'hundreds', 'thousands', 'millions', 'australia', 'australian', 'sydney',
    'melbourne', 'brisbane', 'perth', 'adelaide', 'hobart', 'darwin', 'canberra',
}

ORG_SUFFIX = {
    'police', 'court', 'council', 'commission', 'corporation', 'corp', 'group', 'company',
    'resources', 'energy', 'airlines', 'retail', 'bank', 'fund', 'institute', 'trust',
    'authority', 'agency', 'department', 'ministry', 'association', 'union', 'party',
    'club', 'university', 'hospital', 'school', 'service', 'services', 'bureau', 'office',
    'australia', 'international', 'holdings', 'limited', 'ltd', 'inc', 'foundation',
}

PLACE_SUFFIX = {
    'river', 'lake', 'highway', 'road', 'street', 'beach', 'pier', 'park', 'valley', 'coast',
    'island', 'bay', 'bridge', 'mountain', 'mount', 'creek', 'centre', 'center', 'mall',
    'airport', 'station', 'suburb', 'town', 'city', 'region', 'peninsula', 'harbour',
    'harbor', 'port', 'dam', 'falls', 'range', 'desert', 'forest', 'garden', 'gardens',
}

# A waterway is a place type of its own: lakes, rivers, creeks, bays, beaches,
# piers, harbours, dams and gorges. It is never a locality and never equals a
# city or a state. Altona Beach/Pier stay the locality altona; Murray River is
# the waterway murray_river.
WATERWAY_PLACE_TYPE = 'waterway'
WATERWAY_WORDS = {
    'river', 'lake', 'creek', 'bay', 'pier', 'beach', 'harbour', 'harbor',
    'dam', 'gorge',
}
WATERWAY_TERMS = {
    'murray river', 'river murray', 'murray', 'lake', 'creek', 'river', 'bay',
    'pier', 'beach', 'harbour', 'harbor', 'dam', 'gorge',
}
WATERWAY_PLACE_KEYS = {
    'murray', 'murray_river', 'river_murray', 'hill_river', 'kangaroo_lake',
    'darling_river', 'swan_river', 'yarra_river', 'brisbane_river',
    'murrumbidgee_river', 'hawkesbury_river', 'lake_macquarie',
    'lake_illawarra', 'sydney_harbour', 'port_phillip_bay', 'moreton_bay',
    'botany_bay',
}
WATERWAY_SURFACE_NAMES = {
    'murray river': 'murray_river', 'river murray': 'murray_river',
    'murray': 'murray_river', 'hill river': 'hill_river',
    'kangaroo lake': 'kangaroo_lake', 'darling river': 'darling_river',
    'swan river': 'swan_river', 'yarra river': 'yarra_river',
    'brisbane river': 'brisbane_river', 'murrumbidgee river': 'murrumbidgee_river',
    'hawkesbury river': 'hawkesbury_river', 'lake macquarie': 'lake_macquarie',
    'lake illawarra': 'lake_illawarra', 'sydney harbour': 'sydney_harbour',
    'port phillip bay': 'port_phillip_bay', 'moreton bay': 'moreton_bay',
    'botany bay': 'botany_bay',
}
WATERWAY_LOCALITY_KEYS = {
    'altona', 'altona_beach', 'altona_pier', 'bondi', 'bondi_beach',
    'cottesloe', 'cottesloe_beach', 'jurien_bay', 'hervey_bay',
}
WATERWAY_LOCALITY_TOKENS = {'altona', 'bondi', 'cottesloe', 'jurien', 'hervey'}

ROLE_WORDS = {
    'prime minister', 'premier', 'minister', 'president', 'mayor', 'coach', 'captain',
    'ceo', 'chairman', 'chair', 'commissioner', 'attorney-general', 'treasurer', 'sheriff',
    'police', 'councillor', 'senator', 'governor', 'judge', 'magistrate',
}

# General role titles. A role is a typed subject only when no named person/org/place
# is found; for person events it needs a place slot before it can group.
ROLE_TITLES = sorted({
    'police officer', 'truck driver', 'bus driver', 'train driver', 'ambulance officer',
    'paramedic', 'firefighter', 'nurse', 'teacher', 'doctor', 'pilot', 'sailor', 'soldier',
    'driver', 'worker', 'coach', 'captain', 'minister', 'premier', 'mayor', 'senator',
    'judge', 'magistrate', 'commissioner', 'officer', 'ceo', 'boss', 'spokesperson',
    'spokesman', 'spokeswoman', 'volunteer', 'cyclist', 'passenger', 'resident',
    'student', 'apprentice', 'trainee', 'security guard', 'prison officer',
}, key=len, reverse=True)

ROLE_ABBREV = {
    'pm': ('PM', 'prime_minister', 'role'),
    'ceo': ('CEO', 'ceo', 'role'),
    'cfo': ('CFO', 'cfo', 'role'),
    'nsw': ('NSW', 'new_south_wales', 'place'),
    'wa': ('WA', 'western_australia', 'place'),
    'sa': ('SA', 'south_australia', 'place'),
    'nt': ('NT', 'northern_territory', 'place'),
    'act': ('ACT', 'australian_capital_territory', 'place'),
    'qld': ('Qld', 'queensland', 'place'),
    'vic': ('Vic', 'victoria', 'place'),
    'tas': ('Tas', 'tasmania', 'place'),
}

# Adjectival/demonym place surfaces map to the same canonical place key.
ADJECTIVAL_PLACES = {
    'victorian': ('Victoria', 'victoria'),
    'tasmanian': ('Tasmanian', 'tasmania'),
    'western australian': ('Western Australian', 'western_australia'),
    'south australian': ('South Australian', 'south_australia'),
    'queenslander': ('Queenslander', 'queensland'),
    'queenslanders': ('Queenslanders', 'queensland'),
    'northern territorian': ('Northern Territorian', 'northern_territory'),
    'new south welsh': ('New South Welsh', 'new_south_wales'),
}

AGENCY_LEAD_RE = re.compile(
    r'^\s*(?:Police|Cops|Officers|Detectives|Investigators|Authorities|Federal Police|'
    r'NSW Police|Victoria Police|Queensland Police)\s+'
    r'(?:allege[sd]?|say[s]?|said|claim[s]?|claimed|charge[sd]?|arrest(?:s|ed)?|'
    r'investigate[s]?|investigating|hunt(?:s|ing)?|probe[s]?|probing|issue[sd]?|warn(?:s|ed)?)\s+',
    re.I,
)


def _agency_stripped_title(title: str) -> str:
    """Remove a reporting-agency lead such as 'Police allege' before subject scanning."""
    return AGENCY_LEAD_RE.sub('', str(title or '')).strip()


def _load_common_words():
    path = ROOT / 'collector' / 'common_words.txt'
    try:
        return {w.strip().lower() for w in path.read_text(encoding='utf-8').splitlines() if w.strip()}
    except OSError:
        return set()


COMMON_WORDS = _load_common_words()


def _is_stop_single(surface: str) -> bool:
    low = surface.lower().strip(".,'’")
    if len(surface) < 3:
        return True
    if low in COMMON_WORDS or low in COMMON_SENTENCE_START or low in NON_NAME_WORDS:
        return True
    if low in GENERIC_SUBJECTS or low in TEMPORAL_NON_ENTITIES or low in MONTHS:
        return True
    if low in {'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'}:
        return True
    return False

BROAD_PLACES = {
    'australia', 'new_south_wales', 'victoria', 'queensland', 'western_australia',
    'south_australia', 'northern_territory', 'tasmania', 'australian_capital_territory',
    'united_states', 'new_zealand', 'china', 'russia', 'ukraine', 'iran', 'israel', 'cuba',
    'serbia', 'bangladesh', 'brazil', 'germany', 'france', 'pakistan', 'afghanistan', 'chad',
    'nigeria', 'cameroon', 'singapore', 'united_kingdom', 'canada', 'japan', 'india',
    'indonesia', 'mexico', 'venezuela', 'taiwan', 'lebanon', 'south_africa', 'england',
    'murray_river',
}

METRO_PLACES = {
    'sydney', 'melbourne', 'brisbane', 'perth', 'adelaide', 'hobart', 'darwin', 'canberra',
}

# A region-only subject cannot identify one event; it must stay single-outlet.
REGION_ONLY_KEYS = BROAD_PLACES | METRO_PLACES
PLACE_GENERIC_ACTIONS = {'weather_event', 'court_ruling'}
# A country can be a named actor for these actions; for other actions a broad
# country/place surface is only a region and cannot group.
COUNTRY_ACTOR_ACTIONS = {'military_strike', 'ceasefire', 'match_result', 'election_vote'}

TEMPORAL_NON_ENTITIES = {
    'boxing day', 'christmas', 'christmas day', 'christmas eve', 'new year', "new year's eve",
    'new years eve', 'easter', 'easter sunday', 'good friday', 'australia day', 'anzac day',
    'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
    'today', 'yesterday', 'tomorrow', 'tonight', 'this morning', 'this afternoon',
    'live', 'live blog', 'live updates', 'breaking news', 'exclusive', 'opinion', 'analysis',
    'watch', 'read', 'video', 'photos', 'search', 'update', 'updates', 'final', 'full',
    'first', 'last', 'next', 'new', 'top', 'best', 'worst', 'more', 'most', 'why', 'how',
    'what', 'who', 'where', 'when', 'australia day honours', 'boxing day sales',
    'boxing day test', 'new year celebrations', 'christmas celebrations',
}

TEAM_NICKNAMES = {
    'roosters', 'dolphins', 'storm', 'panthers', 'broncos', 'sharks', 'bulldogs',
    'rabbitohs', 'cowboys', 'raiders', 'titans', 'knights', 'dragons', 'tigers', 'wests',
    'eels', 'sea eagles', 'swans', 'hawks', 'suns', 'giants', 'dockers', 'eagles', 'cats',
    'demons', 'saints', 'magpies', 'bombers', 'blues', 'crows', 'power', 'lions',
}

ACTION_ALLOWED = {
    'military_strike': {'country', 'organisation', 'person'},
    'ceasefire': {'country', 'organisation'},
    'match_result': {'team', 'country', 'person'},
    'election_vote': {'person', 'organisation', 'country'},
    'death': {'person', 'organisation', 'role', 'place'},
    'missing_person': {'person', 'organisation', 'role', 'place'},
    'injury': {'person', 'organisation', 'role', 'place'},
    'assault_attack': {'person', 'organisation', 'role', 'place'},
    'arrest': {'person', 'organisation', 'role', 'place'},
    'charge': {'person', 'organisation', 'role', 'place'},
    'sentence': {'person', 'organisation', 'role', 'place'},
    'court_ruling': {'person', 'organisation', 'role', 'place'},
    'resignation_appointment': {'person', 'organisation', 'role'},
    'transfer': {'person', 'team', 'organisation'},
    'award': {'person', 'team', 'organisation'},
    'rescue': {'person', 'organisation', 'role', 'place'},
    'protest': {'person', 'organisation', 'role', 'place'},
    'fire': {'place', 'organisation'},
    'weather_event': {'place', 'organisation'},
    'crash': {'person', 'place', 'organisation'},
    'accident_at_work': {'person', 'place', 'organisation'},
    'announcement': {'organisation', 'person', 'role', 'team', 'country'},
    'business_result': {'organisation', 'person', 'team'},
    'cyber_breach': {'organisation', 'person', 'role'},
    'closure': {'organisation', 'person', 'place'},
    'approval_licence': {'organisation', 'person', 'place'},
    'price_rate': {'organisation', 'person', 'role', 'team'},
    'strike_dispute': {'organisation', 'person', 'role', 'team'},
    'outbreak': {'organisation', 'place', 'person'},
    'recall': {'organisation', 'person', 'place'},
}

PERSON_ACTIONS = {'death', 'injury', 'missing_person', 'assault_attack', 'arrest', 'charge',
                  'court_ruling', 'sentence', 'resignation_appointment', 'transfer', 'award',
                  'rescue', 'protest'}
ORG_ACTIONS = {'business_result', 'cyber_breach', 'closure', 'approval_licence',
               'announcement', 'strike_dispute', 'recall', 'outbreak', 'price_rate'}
TEAM_ACTIONS = {'match_result', 'transfer', 'award'}
PLACE_ACTIONS = {'fire', 'weather_event', 'crash', 'accident_at_work', 'military_strike'}

PRIORITY = ['ceasefire', 'military_strike', 'death', 'missing_person', 'accident_at_work', 'injury', 'crash',
            'fire', 'weather_event', 'election_vote', 'resignation_appointment', 'match_result',
            'transfer', 'award', 'cyber_breach', 'outbreak', 'recall',
            'charge', 'arrest', 'sentence', 'court_ruling', 'assault_attack', 'protest',
            'closure', 'rescue', 'approval_licence', 'business_result', 'price_rate',
            'strike_dispute', 'announcement']

DESCRIPTOR_LEAD = {
    'former', 'alleged', 'accused', 'apprentice', 'young', 'liberal', 'labor', 'nationals',
    'independent', 'candidate', 'footy', 'cricket', 'nrl', 'afl', 'star', 'player', 'coach',
    'mother', 'father', 'mum', 'dad', 'beloved', 'business', 'owner', 'streaming', 'show',
    'police', 'officer', 'officers', 'senior', 'deputy', 'assistant', 'chief', 'executive',
    'mr', 'mrs', 'ms', 'dr', 'sir', 'professor', 'saint', 'st', 'australian', 'federal',
    'state', 'local', 'teen', 'teenage', 'boy', 'girl', 'man', 'woman',
    'billionaire', 'millionaire', 'councillor', 'senator', 'minister', 'premier', 'mayor',
    'actress', 'actor', 'singer', 'mp', 'ex', 'late', 'slain', 'disgraced', 'convicted',
    'jockey', 'trainer', 'boss', 'economist', 'expert', 'spokesman', 'spokesperson',
    'free', 'happy', 'baby', 'queensland', 'victorian', 'tasmanian', 'western', 'south', 'north',
}

NUMBER_WORDS = {
    'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven',
    'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen',
    'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety', 'hundred',
    'hundreds', 'thousand', 'thousands', 'million', 'millions', 'billion', 'billions',
}

NON_NAME_WORDS = {
    'test', 'day', 'night', 'match', 'series', 'cup', 'title', 'final', 'grand', 'open',
    'bridge', 'road', 'street', 'highway', 'park', 'beach', 'pier', 'river', 'lake', 'bay',
    'wild', 'alarming', 'severe', 'heavy', 'strong', 'damaging', 'catastrophic', 'extreme',
    'intense', 'powerful', 'dangerous', 'urgent', 'bizarre', 'brutal', 'shocking', 'rare',
    'major', 'huge', 'massive', 'deadly', 'fatal', 'horror', 'terrifying', 'brave', 'sad',
    'australians', 'australian', 'americans', 'american', 'british', 'chinese', 'russians',
    'west', 'western', 'north', 'south', 'east', 'central', 'inner', 'outer', 'greater',
    'beyond', 'inside', 'outside', 'across', 'around', 'near', 'new', 'old', 'top', 'best',
    'worst', 'first', 'last', 'next', 'more', 'most', 'live', 'watch', 'read', 'video',
    'weather', 'report', 'forecast', 'warning', 'update', 'updates', 'news', 'traffic',
    'christmas', 'boxing', 'easter', 'eve', 'year', 'holiday', 'holidays', 'festival',
    'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
    'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september',
    'october', 'november', 'december', 'function', 'service', 'group', 'party', 'club',
    'league', 'bank', 'court', 'council', 'government', 'police', 'workers', 'union',
    'all', 'more', 'most', 'many', 'some', 'any', 'each', 'every',
}

MONTHS = {m: i for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july',
                                      'august', 'september', 'october', 'november', 'december'], 1)}


def _slug(text: str) -> str:
    text = str(text or '').lower().replace('’', "'")
    text = re.sub(r"['’]s\b", '', text)
    text = re.sub(r'[^a-z0-9]+', '_', text)
    return text.strip('_')


def is_waterway_key(key: str) -> bool:
    """True when a place key names a waterway, not a locality, city or state."""
    k = _slug(key)
    if not k or k in WATERWAY_LOCALITY_KEYS:
        return False
    toks = [t for t in k.split('_') if t]
    if any(t in WATERWAY_LOCALITY_TOKENS for t in toks) and any(t in WATERWAY_WORDS for t in toks):
        return False
    if k in WATERWAY_PLACE_KEYS:
        return True
    # A named waterway has a name plus a water word (for example swan_river).
    return len(toks) >= 2 and any(t in WATERWAY_WORDS for t in toks)


def is_waterway_place(key: str) -> bool:
    """True for a named waterway or a bare water place word."""
    k = _slug(key)
    return k in WATERWAY_WORDS or k in WATERWAY_TERMS or is_waterway_key(k)


def place_type_for_key(key: str) -> str:
    """Return the place type: waterway or locality/place."""
    return WATERWAY_PLACE_TYPE if is_waterway_place(key) else 'place'


_WATERWAY_CACHE = {}


def record_waterways(rec: dict, aliases=None) -> set[str]:
    """Return named waterway keys found in one record, never localities."""
    aliases = aliases or _default_aliases()
    ckey = (id(aliases), rec.get('articleLink'), rec.get('title'), rec.get('summary'),
            (rec.get('subject') or {}).get('key'), (rec.get('place') or {}).get('key'),
            (rec.get('target') or {}).get('key'), (rec.get('opponent') or {}).get('key'))
    if ckey in _WATERWAY_CACHE:
        return set(_WATERWAY_CACHE[ckey])
    out = set()

    def add(key):
        k = _slug(key)
        if k in ('murray', 'river_murray') and is_waterway_key('murray_river'):
            k = 'murray_river'
        if is_waterway_key(k):
            out.add(k)

    for slot in ('subject', 'place', 'target', 'opponent'):
        val = rec.get(slot) or {}
        if isinstance(val, dict) and val.get('key'):
            add(val['key'])
    text = str(rec.get('title') or '') + ' ' + str(rec.get('summary') or '')
    for m in aliases.scan(text):
        if m.get('type') in ('place', 'country', 'waterway'):
            add(m.get('canonical'))
    low = text.lower()
    for surface, key in sorted(WATERWAY_SURFACE_NAMES.items(), key=lambda kv: len(kv[0]), reverse=True):
        if re.search(r'(?<![a-z0-9])' + re.escape(surface) + r'(?![a-z0-9])', low):
            add(key)
    _WATERWAY_CACHE[ckey] = frozenset(out)
    return out


def _waterway_veto(a: dict, b: dict):
    """A named waterway that differs from the other place is a different event."""
    wa, wb = record_waterways(a), record_waterways(b)
    if not wa and not wb:
        return None
    if wa and wb and (wa & wb):
        return None
    if wa and not wb:
        other = _other_place_key(b)
        if not other:
            return None
        label = sorted(wa)[0] + '_vs_' + other
    elif wb and not wa:
        other = _other_place_key(a)
        if not other:
            return None
        label = sorted(wb)[0] + '_vs_' + other
    else:
        label = sorted(wa)[0] + '_vs_' + sorted(wb)[0]
    return {'reason': 'waterway_conflict:' + label, 'type': 'waterway_conflict'}


def _other_place_key(rec: dict):
    locs = named_localities(rec)
    if locs:
        return sorted(locs)[0]
    p = (rec.get('place') or {}).get('key') or ''
    if p and not is_waterway_place(p) and p not in BROAD_LOCALITY_KEYS:
        return _slug(p)
    loc = str(event_fields(rec).get('placeLocality') or '')
    if loc and not is_waterway_place(loc) and _slug(loc) not in BROAD_LOCALITY_KEYS:
        return _slug(loc)
    return ''


class AliasBook:
    def __init__(self, data: dict):
        self.entities = data.get('entities') or {}
        self.context = data.get('contextAliases') or []
        self.surface_map = {}
        self.surface_type = {}
        self.surface_canonical = {}
        for canonical, info in self.entities.items():
            typ = info.get('type') or 'other'
            for surface in info.get('surfaces') or []:
                low = surface.lower().strip()
                self.surface_map[low] = canonical
                self.surface_type[low] = typ
                self.surface_canonical[low] = canonical
        self.place_region = {}
        for entry in data.get('placeRegions') or []:
            region = entry.get('region')
            for surface in entry.get('surfaces') or []:
                key = (surface or '').lower().strip()
                if key and region:
                    self.place_region[key] = region
        # Longest surfaces first for scanning.
        self.person_surface_map = {}
        for canonical, info in self.entities.items():
            if (info.get('type') or '') == 'person':
                for surface in info.get('surfaces') or []:
                    self.person_surface_map[surface.lower().strip()] = canonical
        self.surfaces_sorted = sorted(self.surface_map, key=len, reverse=True)

    def region_for_place(self, key: str) -> str:
        """Resolve a place key to its shared region key when the alias file says so."""
        low = str(key or '').lower().strip()
        if low in self.place_region:
            return self.place_region[low]
        for surface, region in self.place_region.items():
            if _slug(surface) == low:
                return region
        return ''

    def normalize(self, surface: str, subject_type: str = '', action: str = '', text: str = ''):
        raw = str(surface or '').strip(" ,.;:'’\"“”")
        low = re.sub(r'\s+', ' ', raw.lower().replace('’', "'"))
        # A person's name is never canonicalised to a country or place when typed as a person.
        if subject_type and low in self.person_surface_map:
            return self.person_surface_map[low], 'person'
        # Longest alias match wins when a surface contains an alias plus a modifier.
        for rule in self.context:
            rule_surfaces = {s.lower().strip() for s in rule.get('surfaces') or []}
            if low in rule_surfaces:
                if subject_type == 'person' and (rule.get('type') or '') in ('country', 'place'):
                    continue
                actions = rule.get('actions') or []
                text_any = [t.lower() for t in rule.get('textAny') or []]
                action_ok = not actions or action in actions
                text_ok = not text_any or any(t in (text or '').lower() for t in text_any)
                if action_ok and text_ok:
                    return rule['canonical'], rule.get('type') or subject_type
        if low in self.surface_map:
            return self.surface_map[low], self.surface_type[low]
        # A named entity surface with a leading article is the same entity.
        low_no_article = re.sub(r'^the\s+', '', low)
        if low_no_article in self.surface_map:
            return self.surface_map[low_no_article], self.surface_type[low_no_article]
        return _slug(raw), subject_type or 'other'

    def scan(self, text: str):
        """Find alias entities in text, longest non-overlapping matches only."""
        matches = []
        low = (text or '').replace('’', "'")
        taken = []
        if not hasattr(self, '_surface_patterns'):
            self._surface_patterns = [
                (surface, re.compile(r'(?<![A-Za-z0-9])' + re.escape(surface).replace(r'\ ', r'\s+') + r'(?![A-Za-z0-9])', re.I))
                for surface in self.surfaces_sorted
            ]
        for surface, pat in self._surface_patterns:
            for m in pat.finditer(low):
                start, end = m.start(), m.end()
                if any(not (end <= a or start >= b) for a, b in taken):
                    continue
                taken.append((start, end))
                canon = self.surface_map[surface]
                matches.append({
                    'surface': m.group(0), 'canonical': canon,
                    'type': self.surface_type[surface], 'start': start, 'end': end,
                })
        matches.sort(key=lambda x: (x['start'], -(x['end'] - x['start'])))
        # Drop a shorter match that starts at the same place as a longer one.
        out = []
        for m in matches:
            if out and m['start'] == out[-1]['start']:
                if (m['end'] - m['start']) > (out[-1]['end'] - out[-1]['start']):
                    out[-1] = m
                continue
            out.append(m)
        return out


def load_actions(path=ACTIONS_PATH):
    data = json.load(open(path, encoding='utf-8'))
    actions = data['actions']
    order = {a: i for i, a in enumerate(PRIORITY)}
    actions = sorted(actions, key=lambda x: order.get(x['id'], 999))
    return actions


def load_aliases(path=ALIASES_PATH):
    return AliasBook(json.load(open(path, encoding='utf-8')))


def sentences_verbatim(article: dict):
    """Return complete verbatim sentences from the stored title and summary."""
    title = str(article.get('title') or '').strip()
    summary = str(article.get('summary') or '').strip()
    out = []
    for field_text in (title, summary):
        if not field_text:
            continue
        # Split on sentence boundaries while keeping the punctuation.
        parts = re.split(r'(?<=[.!?])["”’\']?\s+', field_text)
        for part in parts:
            s = part.strip()
            if not s:
                continue
            if len(s) < 18:
                continue
            if not re.search(r'[.!?]["”’\']?$', s) and field_text != title:
                continue
            if not re.match(r'^[A-Z0-9"“\'‘]', s):
                continue
            low = s.lower()
            if any(bad in low for bad in ('live updates', 'live blog', 'read more', 'sign up', 'get our breaking news',
                                           'follow us', 'watch the video', 'click here')):
                continue
            if s in field_text:
                out.append(s)
    # Deduplicate while keeping order.
    seen = set()
    return [s for s in out if not (s in seen or seen.add(s))]


def _plain_norm(text: str) -> str:
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]+', ' ', str(text or '').lower())).strip()


def proof_sentences_verbatim(article: dict):
    """Return verbatim summary/body sentences that are not the headline."""
    title_norm = _plain_norm(article.get('title') or '')
    out = []
    for sent in sentences_verbatim({'title': '', 'summary': article.get('summary') or ''}):
        if title_norm and _plain_norm(sent) == title_norm:
            continue
        if title_norm and _plain_norm(sent) in title_norm:
            continue
        out.append(sent)
    return out


def _date_near_base(base_iso: str, month: int, day: int) -> str:
    """Resolve a month/day to the year nearest the publish/base date.

    A story published on 30 December that names January 1 means next year's
    January 1, not the one 363 days in the past.
    """
    base = None
    try:
        base = dt.date.fromisoformat(str(base_iso or '')[:10])
    except Exception:
        pass
    year = base.year if base else (int(str(base_iso or '2026')[:4]) if str(base_iso or '')[:4].isdigit() else 2026)
    candidates = []
    for y in (year - 1, year, year + 1):
        try:
            d = dt.date(y, month, day)
        except ValueError:
            continue
        dist = abs((d - base).days) if base else abs(y - year) * 365
        candidates.append((dist, d.isoformat()))
    if candidates:
        return min(candidates)[1]
    return f'{year:04d}-{month:02d}-{day:02d}'


def date_is_background(text: str, start: int) -> bool:
    """True when a date is tied to a past/background clause, not the event."""
    prefix = str(text or '')[max(0, start - 100):start]
    return bool(re.search(
        r'(?:\bsince\b[^.;]{0,80}\b(?:sworn in|swearing[- ]in|oust(?:ed)?|founded|born)\b|\b(?:sworn in|swearing[- ]in|oust(?:ed)?|founded|born|previously)\b[^.;]{0,70})$',
        prefix, re.I))


def _sentence_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind('.', 0, start), text.rfind('!', 0, start), text.rfind('?', 0, start)) + 1
    rights = [i for i in (text.find('.', end), text.find('!', end), text.find('?', end)) if i >= 0]
    right = min(rights) + 1 if rights else len(text)
    return text[left:right].strip()


def action_cue_valid(action_id: str, text: str, match) -> bool:
    """Reject action cues that are figurative, background or the wrong kind.

    This is a context guard on the closed action regexes, not a new action list.
    It stops ``batting collapse`` from being a closure, ``This is our verdict``
    from being a court ruling, and old background dates/actions from the lead.
    """
    text = str(text or '')
    cue = (match.group(0) or '').lower().strip()
    start, end = match.span()
    before = text[max(0, start - 60):start]
    after = text[end:end + 60]
    sentence = _sentence_around(text, start, end)
    if action_id == 'closure' and 'collapse' in cue:
        if re.search(r'\b(?:batting|building|roof|wall|market|economy|government|team|order|talks?|negotiations?)\s+collapse\b', text, re.I):
            return False
        if not re.search(r'\b(?:store|shop|business|company|firm|retailer|service|road|bridge|factory|mine|school|hospital|restaurant|bank|airline|venue|office|branch|facility|industry|retail|operation|site|department|agency|clinic|centre|center|pub|club|hotel|plant|chain|brand|network|route|line)\b', text, re.I):
            return False
    if action_id == 'court_ruling' and cue in ('verdict', 'verdicts', 'judge', 'judges', 'judging', 'ruling', 'rulings'):
        rest = text[:start] + ' ' + text[end:]
        if not re.search(r'\b(?:court|tribunal|magistrate|jury|trial|case|lawsuit|sued|sue|prosecutor|prosecution|legal|convicted|conviction|guilty|acquitted|sentence|sentenced|sentencing|charges?|charged|arrest(?:ed)?|appeal|hearing|bench|justice|ruled|rules|judgment|judgement)\b', rest, re.I):
            return False
    if action_id == 'ceasefire' and cue in ('ceasefire', 'truce', 'armistice', 'peace deal', 'hostilities pause'):
        if re.search(r'\b(?:before|ahead of|planned|proposed|possible|talks? (?:of|about)|calls? for|hopes? for|another holiday)\b[^.;]{0,55}$', before, re.I):
            return False
    if action_id == 'announcement':
        if re.search(r'\b(?:years?|months?|weeks?)\s+ago\b|\bin\s+(?:19|20)\d{2}\b|\blast\s+(?:year|month|week)\b', after[:45], re.I):
            return False
    if action_id == 'death' and re.search(r'\bsentenced?\s+to\s+death\b|\bdeath\s+(?:sentence|penalty|row)\b', text, re.I):
        return False
    if action_id == 'sentence' and re.search(r'\bsentenced?\s+to\s+death\b', text, re.I):
        return False
    if action_id == 'assault_attack' and cue in ('attack', 'attacks', 'attacked'):
        if re.search(r'\b(?:cyber|online|data|ransomware|phishing|malware|DDoS|digital|computer|network|hack\w*)[- ]?$', before, re.I):
            return False
        if re.search(r'\b(?:cricket|Test|innings|runs?|wicket|football|match|team|squad|player|club|AFL|NRL|boxing|UFC)\b', text, re.I) and not re.search(r'\b(?:stab|shot|knife|gun|police|arrest|victim|assault|bashing|punch)\b', text, re.I):
            return False
    if action_id == 'arrest' and re.search(r'\b(?:before|after|without|avoid(?:ing)?|resist(?:ing)?|prevent)\b[^.]{0,35}\barrest(?:ed|s)?\b', sentence, re.I):
        return False
    if action_id == 'protest' and re.search(r'\bin\s+(?:19|20)\d{2}\b', sentence, re.I) and re.search(r'\b(?:crackdown|sentenced|ousted|exiled|historic|previous|former)\b', sentence, re.I):
        return False
    if action_id == 'recall' and re.search(r'\b(?:squad|team|test|match|cricket|football|AFL|NRL|player|coach|selection|Boxing Day)\b', text, re.I) and not re.search(r'\b(?:product|food|vehicle|car|battery|items?|toy|safety|contaminat|withdraw)\b', text, re.I):
        return False
    if action_id == 'match_result':
        if cue == 'won' and text[end:end + 1] in ("'", '’'):
            return False
        if cue in ('match', 'test', 'series', 'score', 'wicket'):
            rest = text[:start] + ' ' + text[end:]
            if not re.search(r'\b(?:beat|beats|defeat(?:ed|s)?|win(?:s|ning)?|won|victorious|victory|loss|lose|loses|lost|draw|drew|knockout|line honours|premier league|goal(?:s)?|lead over|trail(?:s|ing)?|day (?:one|two|three|four|five)|live|over-by-over)\b|\bv\.?\s+[A-Z]', rest, re.I):
                return False
        if re.search(r'\b(?:ASX|All Ordinaries|S&P|Nasdaq|Dow Jones|stocks?|shares?|Santa rally|winning streak)\b', text, re.I) and not re.search(r'\b(?:football|cricket|AFL|NRL|soccer|boxing|UFC|tennis|golf|rugby|basketball|baseball|wicket|goal|player|coach|team|club|final|cup|round)\b', text, re.I):
            return False
    if action_id == 'transfer' and ('deal' in cue):
        rest = text[:start] + ' ' + text[end:]
        if re.search(r'\b(?:energy|mining|resources|limited|ltd|ASX|shares?|company|corporate|acquisition|licen[cs]e|million|billion)\b', rest, re.I) and not re.search(r'\b(?:player|club|coach|team|contract|signing|roster|squad|football|cricket|boxing)\b', rest, re.I):
            return False
    if action_id == 'approval_licence' and re.search(r'\b(?:licen[cs]e|licen[cs]ed)\b', cue):
        rest = text[:start] + ' ' + text[end:]
        if re.search(r'\b(?:company|energy|mining|resources|limited|ltd|ASX|shares?|deal|million|billion|cash|payday|commercial)\b', rest, re.I) and not re.search(r'\b(?:regulator|regulatory|council|government|court|planning|permit|approval|authority|ACCC|minister|official)\b', rest, re.I):
            return False
    if action_id == 'resignation_appointment' and re.search(r'\b(?:retir|resign|quit|step|depart)', cue):
        if re.search(r'\b(?:rumours?|speculation|questions?|talks?|hints?|plans? to|considering|future)\b', sentence, re.I):
            return False
    return True


def parse_day(text: str, published: str):
    low = (text or '').lower()
    pub_day = (published or '')[:10]
    year = int(pub_day[:4]) if len(pub_day) >= 4 and pub_day[:4].isdigit() else 2026
    if "new year's eve" in low or 'new years eve' in low:
        return _date_near_base(pub_day, 12, 31), 'text'
    if 'christmas day' in low:
        return _date_near_base(pub_day, 12, 25), 'text'
    if 'boxing day' in low:
        return _date_near_base(pub_day, 12, 26), 'text'
    candidates = []
    for rx, dgroup, mgroup in (
        (r'\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\b', 1, 2),
        (r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})\b', 2, 1),
    ):
        for m in re.finditer(rx, text or '', re.I):
            if date_is_background(text or '', m.start()):
                continue
            day = int(m.group(dgroup))
            month = MONTHS[m.group(mgroup).lower()]
            candidates.append((m.start(), _date_near_base(pub_day, month, day)))
    if candidates:
        candidates.sort(key=lambda x: x[0])
        return candidates[0][1], 'text'
    if pub_day and len(pub_day) == 10:
        return pub_day, 'published'
    return '', 'none'


def day_distance(a: str, b: str) -> int:
    try:
        return abs((dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days)
    except Exception:
        return 999


def _is_generic_surface(surface: str) -> bool:
    low = re.sub(r'\s+', ' ', str(surface or '').lower().strip(" ,.;:'’"))
    if not low or low in GENERIC_SUBJECTS or low in TEMPORAL_NON_ENTITIES:
        return True
    if low.startswith(('the ', 'a ', 'an ')):
        low = low.split(' ', 1)[1]
    if low in GENERIC_SUBJECTS or low in TEMPORAL_NON_ENTITIES:
        return True
    if re.fullmatch(r'(?:january|february|march|april|may|june|july|august|september|october|november|december)(?:\s+\d{1,2})?', low):
        return True
    if re.fullmatch(r'\d{1,2}\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)', low):
        return True
    return len(low) < 2


def _allowed_subject(typ: str, action: str, surface: str, canonical: str = '') -> bool:
    allowed = ACTION_ALLOWED.get(action)
    if allowed is None:
        return typ in SUBJECT_TYPES
    if typ not in allowed:
        return False
    key = canonical or _slug(surface)
    person_place_actions = {'death', 'missing_person', 'injury', 'assault_attack', 'arrest',
                            'charge', 'sentence', 'court_ruling', 'rescue', 'protest'}
    if typ == 'place' and action in person_place_actions and key in METRO_PLACES:
        # A whole capital city is too broad to name a single person-event subject.
        return False
    if typ in ('place', 'country') and key in BROAD_PLACES:
        # A country/state is only a subject where the action is about that state actor
        # or an international contest. For weather/fire/crash it is a real but broad
        # place subject, kept single (see broad_single) and never grouped.
        if action not in ('military_strike', 'ceasefire', 'match_result', 'election_vote',
                          'fire', 'weather_event', 'crash', 'accident_at_work'):
            return False
    return True


def classify_phrase(phrase: str, action: str, aliases: AliasBook):
    low = re.sub(r'\s+', ' ', phrase.lower()).strip()
    if low in aliases.surface_map:
        return aliases.surface_type[low]
    if action == 'military_strike':
        return 'other'
    toks = phrase.split()
    last = toks[-1].lower().strip(".,'’") if toks else ''
    if last in TEAM_NICKNAMES or last in {'fc', 'united', 'utd'}:
        return 'team'
    if last in ORG_SUFFIX:
        return 'organisation'
    if last in PLACE_SUFFIX or any(t.lower() in PLACE_SUFFIX for t in toks):
        return 'place'
    if any(w in low for w in ROLE_WORDS) and len(toks) >= 2:
        return 'role'
    if action in TEAM_ACTIONS and (' vs ' in low or ' v ' in low or ' versus ' in low):
        return 'team'
    # A proper 2-4 token name is a person even when the action usually takes an
    # organisation; only name/role/team/place suffixes change that type.
    _lows = [t.lower().strip(".,'’") for t in toks]
    proper_name = (2 <= len(toks) <= 4 and all(t[:1].isupper() or t.isupper() for t in toks)
                   and not any(tl in ORG_SUFFIX or tl in PLACE_SUFFIX
                               or (tl in NON_NAME_WORDS and not (tl == 'best' and pos == len(toks) - 1))
                               for pos, tl in enumerate(_lows)))
    if proper_name and 'person' in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
        if any(t.lower().strip(".,'’") in ROLE_WORDS for t in toks):
            return 'role'
        return 'person'
    if action in ORG_ACTIONS:
        return 'other'
    if action in PLACE_ACTIONS:
        return 'place' if (len(toks) >= 2 or len(phrase) >= 4) else 'other'
    if len(toks) >= 2 and all(t[:1].isupper() or t.isupper() for t in toks):
        return 'person'
    if len(toks) == 1 and phrase.isupper() and len(phrase) >= 2:
        return 'organisation'
    return 'other'


def _proper_phrases(text: str):
    """Capitalised name phrases, longest first at each start."""
    pat = re.compile(r'(?<![A-Za-z0-9])(?:[A-Z][a-zA-Z\'’.-]*|[A-Z]{2,})(?:\s+(?:[A-Z][a-zA-Z\'’.-]*|[A-Z]{2,})){0,4}')
    out = []
    for m in pat.finditer(text or ''):
        phrase = re.sub(r"['’]s$", '', m.group(0).strip(" ,.;:'’"))
        toks = phrase.split()
        # Drop leading sentence-starter words such as The/A/Police/Two.
        while toks and toks[0].lower().strip(".,'’") in COMMON_SENTENCE_START and len(toks) > 1:
            toks = toks[1:]
        if not toks:
            continue
        phrase = ' '.join(toks)
        if _is_generic_surface(phrase):
            continue
        if len(toks) == 1 and toks[0].lower().strip(".,'’") in COMMON_SENTENCE_START:
            continue
        out.append((m.start(), phrase))
    return out



def _unknown_person_from_title(title: str):
    """Grammar rule: a named person after a role noun is the subject person."""
    role = r'(?:star|player|gun|captain|coach|champion|driver|jockey|boxer|singer|actor|actress|soldier|officer|worker|winner|author|chef|artist|model|presenter)'
    m = re.search(role + r'\s+([A-Z][A-Za-z\'’.-]+(?:\s+[A-Z][A-Za-z\'’.-]+){0,2})', title)
    if not m:
        return None
    phrase = re.sub(r'[’\']s$', '', m.group(1)).strip(" .,'’")
    words = phrase.split()
    while len(words) > 1 and words[-1].lower() in {'says', 'said', 'wins', 'win', 'dies', 'died', 'faces', 'beats', 'beat', 'signs', 'sign', 'joins', 'join', 'quits', 'quit'}:
        words.pop()
    phrase = ' '.join(words)
    if len(phrase) < 4 or _is_generic_surface(phrase):
        return None
    return phrase

def _choose_proper_headline(title: str, action: str, aliases: AliasBook, summary: str = ''):
    """Choose a named entity from the headline by grammar, not by a stored alias."""
    for _pos, phrase in _proper_phrases(title):
        low = phrase.lower().strip()
        if low in {'wall st', 'wall street'}:
            return {'surface': phrase, 'type': 'organisation', 'canonical': 'wall_st'}
        if low in GENERIC_MATCH_NOUNS or _is_generic_surface(phrase):
            continue
        typ = classify_phrase(phrase, action, aliases)
        if typ not in SUBJECT_TYPES or typ == 'role':
            continue
        if typ == 'person' and _looks_like_place_phrase(phrase, title, summary, aliases):
            continue
        if typ in ('place', 'country') and 'person' in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
            continue
        clean = _clean_and_validate_subject(phrase, typ, action, aliases)
        if not clean:
            continue
        canon, normtyp = aliases.normalize(clean, typ, action, str(title))
        if normtyp in SUBJECT_TYPES:
            typ = normtyp
        if not canon or typ == 'role' or canon in GENERIC_SUBJECTS or canon in TEMPORAL_NON_ENTITIES:
            continue
        if not _allowed_subject(typ, action, clean, canon):
            continue
        return {'surface': clean, 'type': typ, 'canonical': canon}
    return None


MAIN_VERB_CUES = {
    'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had', 'does', 'do', 'did',
    'will', 'would', 'can', 'could', 'may', 'might', 'shall', 'should', 'must', 'seems', 'appears',
    'say', 'says', 'said', 'tell', 'tells', 'told', 'reveal', 'reveals', 'revealed', 'announce',
    'announces', 'announced', 'launch', 'launches', 'launched', 'unveil', 'unveils', 'unveiled',
    'confirm', 'confirms', 'confirmed', 'warn', 'warns', 'warned', 'call', 'calls', 'called',
    'urge', 'urges', 'urged', 'plan', 'plans', 'planned', 'apologise', 'apologises', 'apologised',
    'apologize', 'apologizes', 'apologized', 'accuse', 'accuses', 'accused', 'suffer', 'suffers',
    'suffered', 'die', 'dies', 'died', 'kill', 'kills', 'killed', 'injure', 'injuries', 'injured',
    'hospitalise', 'hospitalised', 'hospitalize', 'hospitalized', 'hurt', 'rescue', 'rescues',
    'rescued', 'save', 'saves', 'saved', 'arrest', 'arrests', 'arrested', 'charge', 'charges',
    'charged', 'face', 'faces', 'faced', 'win', 'wins', 'won', 'beat', 'beats', 'defeat', 'defeats',
    'defeated', 'sign', 'signs', 'signed', 'join', 'joins', 'joined', 'transfer', 'transfers',
    'transferred', 'eye', 'eyes', 'eyeing', 'issue', 'issues', 'issued', 'pull', 'pulls', 'pulled',
    'ground', 'grounds', 'grounded', 'promise', 'promises', 'promised', 'pledge', 'pledges', 'pledged',
    'rise', 'rises', 'rose', 'fall', 'falls', 'fell', 'drop', 'drops', 'dropped', 'surge', 'surges',
    'surged', 'slump', 'slumps', 'slumped', 'climb', 'climbs', 'climbed', 'plunge', 'plunges',
    'plunged', 'soar', 'soars', 'soared', 'hit', 'hits', 'strike', 'strikes', 'struck', 'attack',
    'attacks', 'attacked', 'bomb', 'bombs', 'bombed', 'close', 'closes', 'closed', 'shut', 'shuts',
    'shutdown', 'withdraw', 'withdraws', 'withdrawn', 'collapse', 'collapses', 'collapsed',
    'stay', 'stays', 'stayed', 'remain', 'remains', 'remained', 'find', 'finds', 'found', 'search',
    'searches', 'searched', 'jail', 'jails', 'jailed', 'sentence', 'sentences', 'sentenced', 'fine',
    'fines', 'fined', 'evict', 'evicts', 'evicted', 'stop', 'stops', 'stopped', 'halt', 'halts',
    'halted', 'question', 'questions', 'questioned', 'seek', 'seeks', 'sought', 'reject', 'rejects',
    'rejected',     'block', 'blocks', 'blocked', 'approve', 'approves', 'approved', 'lose',
    'loses', 'lost', 'buy', 'buys', 'bought', 'sell', 'sells', 'sold', 'cut', 'cuts', 'slashes',
    'slashed', 'raise', 'raises', 'raised', 'hold', 'holds', 'held', 'set', 'sets', 'make', 'makes',
    'made', 'take', 'takes', 'took', 'give', 'gives', 'gave', 'get', 'gets', 'got', 'go', 'goes',
    'went', 'come', 'comes', 'came', 'become', 'becomes', 'became', 'leave', 'leaves', 'left',
    'return', 'returns', 'returned', 'send', 'sends', 'sent', 'bring', 'brings', 'brought', 'order',
    'orders', 'ordered', 'ask', 'asks', 'asked', 'back', 'backs', 'backed', 'slam', 'slams',
    'slammed', 'vow', 'vows', 'vowed', 'deny', 'denies', 'denied', 'admit', 'admits', 'admitted',
    'defend', 'defends', 'defended', 'enter', 'enters', 'entered', 'quit', 'quits', 'resign',
    'resigns', 'resigned', 'step', 'steps', 'stepped', 'appoint', 'appoints', 'appointed', 'name',
    'end', 'ends', 'ended', 'instil', 'instils', 'instill', 'instills', 'lands', 'landed', 'hold',
    'holds', 'held', 'catch', 'catches', 'caught',
    'names', 'named', 'sack', 'sacks', 'sacked', 'fire', 'fires', 'fired', 'disrespected', 'escape',
    'escapes', 'escaped', 'release', 'releases', 'released', 'sparks', 'sparked', 'benefitted',
    'benefited', 'grounds', 'wipes', 'wiped', 'racks', 'racked', 'faces', 'tipped', 'unloads',
    'unloaded', 'erupts', 'erupted', 'turns', 'turned', 'mirror', 'mirrors', 'busts', 'busted',
    'races', 'race', 'describe', 'describes', 'described', 'double', 'doubles', 'doubled', 'crushes',
    'crushed', 'crush', 'thrown', 'throws', 'tips', 'tip', 'issue', 'issues', 'issues', 'reveals',
}

# Lowercase human nouns that make a headline noun phrase a role or generic
# person, not a named person. A named person must come from a name or alias.
HUMAN_ROLE_NOUNS = set(GENERIC_SUBJECTS) | {
    'producer', 'icon', 'star', 'legend', 'veteran', 'pensioner', 'mother', 'mum', 'father',
    'dad', 'grandmother', 'grandfather', 'wife', 'husband', 'son', 'daughter', 'teen', 'youth',
    'baby', 'toddler', 'pensioner', 'worker', 'employee', 'owner', 'spokesman', 'spokeswoman',
    'spokesperson', 'resident', 'local', 'visitor', 'shopper', 'customer', 'rider', 'motorcyclist',
    'cyclist', 'passenger', 'boater', 'swimmer', 'climber', 'walker', 'surfer', 'trader', 'farmer',
    'cattle', 'cattle', 'driver', 'pilot', 'sailor', 'soldier', 'officer', 'detective', 'nurse',
    'doctor', 'teacher', 'student', 'apprentice', 'trainee', 'player', 'coach', 'captain',
    'minister', 'premier', 'mayor', 'senator', 'judge', 'magistrate', 'commissioner', 'author',
    'presenter', 'singer', 'actor', 'actress', 'athlete', 'boxer', 'jockey', 'trainer',
}


def _looks_like_place_phrase(phrase: str, title: str = '', summary: str = '', aliases=None) -> bool:
    """True when a phrase is a place, including a locative mention in the text."""
    raw = str(phrase or '').strip(" ,.;:'’\"“”")
    if not raw:
        return False
    low = raw.lower()
    if aliases is not None:
        typ = aliases.surface_type.get(low)
        if typ in ('place', 'country'):
            return True
    toks = [t.lower().strip(".,'’") for t in raw.split()]
    if any(t in PLACE_SUFFIX for t in toks):
        return True
    if any(t in {'occupied', 'russian-occupied', 'city', 'town', 'region', 'state', 'province'} for t in toks):
        return True
    text = (str(title or '') + ' ' + str(summary or ''))
    pat = (r'\b(?:in|at|near|outside|off|across)\s+'
           r'(?:the\s+|a\s+|an\s+)?' + re.escape(raw) + r'(?![A-Za-z0-9])')
    if re.search(pat, text, re.I):
        return True
    pat2 = (r'\b(?:north|south|east|west)\s+of\s+(?:the\s+)?' + re.escape(raw) + r'(?![A-Za-z0-9])')
    if re.search(pat2, text, re.I):
        return True
    return False


def _headline_main_clause(title: str) -> str:
    """The headline clause that carries the main verb; after a colon lead when present."""
    t = re.split(r'\s*\|\s*', str(title or '').strip())[0].strip()
    for colon in (':', '：'):
        if colon in t:
            left, right = t.split(colon, 1)
            if right.strip() and re.search(r'[A-Za-z]{2,}', right):
                t = right.strip()
            break
    return t


def _headline_subject_phrase(title: str):
    """Return the noun phrase before the headline's main verb, or None."""
    clause = _headline_main_clause(title)
    if not clause:
        return None
    matches = list(re.finditer(r"[A-Za-z][A-Za-z'’.-]*", clause))
    for idx, m in enumerate(matches):
        if idx == 0:
            continue
        word = m.group(0).strip("'’.,").lower()
        if word in MAIN_VERB_CUES:
            phrase = clause[:m.start()].strip(" ,.;:'’\"“”")
            phrase = re.sub(r"['’]s$", '', phrase).strip(" ,.;:'’\"“”")
            # Strip a leading quoted lead or a bare article.
            phrase = re.sub(r'^["“”‘’\']+', '', phrase).strip()
            phrase = re.sub(r'^(?:the|a|an)\s+', '', phrase, flags=re.I).strip()
            if phrase and len(phrase) >= 2 and len(phrase.split()) <= 6 and ',' not in phrase:
                return phrase
            return None
    return None


def _resolve_headline_actor(phrase: str, title: str, summary: str, action: str, aliases: AliasBook):
    """Type a headline subject phrase as a named actor, resolving a surname from the summary."""
    raw = str(phrase or '').strip(" ,.;:'’\"“”")
    if not raw:
        return None
    low = raw.lower()
    toks = raw.split()
    lows = [t.lower().strip(".,'’") for t in toks]
    # A phrase with a human role noun and no proper-name alias is not a named person.
    alias_type = aliases.surface_type.get(low)
    if alias_type is None and any(t in HUMAN_ROLE_NOUNS for t in lows):
        # A role title with a name in apposition: 'Coach John Smith', 'company Janus'.
        role_pat = '|'.join(re.escape(r) for r in sorted(HUMAN_ROLE_NOUNS, key=len, reverse=True))
        m = re.search(r'\b(?:' + role_pat + r')\b\s+(.+)$', raw, re.I)
        if not m:
            return None
        tail = re.sub(r'^(?:the|a|an)\s+', '', m.group(1).strip(), flags=re.I)
        tail = re.sub(r"['’]s$", '', tail).strip(" ,.;:'’\"“”")
        if not tail or tail[0] not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            return None
        if _looks_like_place_phrase(tail, title, summary, aliases):
            return None
        raw = tail
        toks = raw.split()
        lows = [t.lower().strip(".,'’") for t in toks]
        low = raw.lower()
    if _looks_like_place_phrase(raw, title, summary, aliases) and alias_type not in ('person', 'organisation', 'team'):
        if alias_type is None or alias_type in ('place', 'country'):
            typ = alias_type or 'place'
            if 'person' in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
                return None
            if typ not in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
                return None
            clean = _clean_and_validate_subject(raw, typ, action, aliases)
            if clean:
                return {'surface': clean, 'type': typ}
            return None
    candidate = raw
    typ = None
    if alias_type in SUBJECT_TYPES:
        typ = alias_type
    elif len(toks) == 1 and toks[0][:1].isupper():
        # A headline surname/short name resolves to the full name named in the summary.
        best = None
        for _pos, sp in _proper_phrases(summary or ''):
            stoks = sp.split()
            if len(stoks) <= 1:
                continue
            if any(t.lower().strip(".,'’") == low for t in stoks):
                styp = classify_phrase(sp, action, aliases)
                if styp not in SUBJECT_TYPES or styp == 'role':
                    continue
                # Do not join a stray place/country token across a sentence break
                # (for example 'of UK London has...').
                if any(aliases.surface_type.get(t.lower().strip(".,'’")) in ('place', 'country')
                       and t.lower().strip(".,'’") != low for t in stoks):
                    continue
                if styp == 'person' and len(stoks) > 2:
                    continue
                if _looks_like_place_phrase(sp, title, summary, aliases):
                    continue
                if action in TEAM_ACTIONS and styp == 'person' and len(stoks) == 2 and re.search(
                        r'\b(?:beat|beats|win|wins|hold|holds|clash|triumph|victory|defeat|defeats)\b', title, re.I):
                    styp = 'team'
                if best is None or len(sp) > len(best[0]):
                    best = (sp, styp)
        if best:
            candidate, typ = best
    if typ is None:
        typ = classify_phrase(candidate, action, aliases)
    if typ not in SUBJECT_TYPES or typ == 'role':
        return None
    if typ == 'person' and _looks_like_place_phrase(candidate, title, summary, aliases):
        return None
    clean = _clean_and_validate_subject(candidate, typ, action, aliases)
    if not clean:
        return None
    if not _allowed_subject(typ, action, clean):
        return None
    if typ in ('place', 'country') and 'person' in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
        return None
    return {'surface': clean, 'type': typ}


def _choose_headline_subject_phrase(title: str, summary: str, action: str, aliases: AliasBook):
    """Read the subject from the headline's own grammatical subject phrase."""
    phrase = _headline_subject_phrase(title)
    if not phrase:
        return None
    return _resolve_headline_actor(phrase, title, summary, action, aliases)


_HEADLINE_PERSON_CACHE = {}


def _headline_names_person(title: str, summary: str, aliases: AliasBook) -> bool:
    """True when the headline names a person (alias or proper name phrase)."""
    ckey = (id(aliases), title, summary)
    if ckey in _HEADLINE_PERSON_CACHE:
        return _HEADLINE_PERSON_CACHE[ckey]
    for e in aliases.scan(title):
        if e.get('type') == 'person':
            _HEADLINE_PERSON_CACHE[ckey] = True
            return True
    for _pos, phrase in _proper_phrases(title):
        low = phrase.lower()
        if _is_generic_surface(phrase) or _looks_like_place_phrase(phrase, title, summary, aliases):
            continue
        if aliases.surface_type.get(low) in ('place', 'country', 'organisation', 'team'):
            continue
        typ = classify_phrase(phrase, 'announcement', aliases)
        if typ == 'person':
            clean = _clean_and_validate_subject(phrase, 'person', 'announcement', aliases)
            if clean:
                _HEADLINE_PERSON_CACHE[ckey] = True
                return True
    _HEADLINE_PERSON_CACHE[ckey] = False
    return False


def _choose_alias_entity(title: str, summary: str, action: str, aliases: AliasBook):
    if action in PERSON_ACTIONS:
        preferred = ['person', 'role', 'organisation']
    elif action in TEAM_ACTIONS:
        preferred = ['person', 'team', 'country', 'organisation']
    elif action in ORG_ACTIONS:
        preferred = ['person', 'organisation', 'role', 'team']
    elif action in PLACE_ACTIONS:
        preferred = ['place', 'organisation']
    else:
        preferred = ['organisation', 'person', 'team', 'country', 'place']
    found_all = []
    for scope_order, scope in enumerate((title, (summary or '')[:220])):
        for e in aliases.scan(scope):
            e = dict(e)
            e['scopeOrder'] = scope_order
            found_all.append(e)
    title_places = {e['canonical'] for e in aliases.scan(title) if e['type'] in ('place', 'country')}
    has_person_in_headline = _headline_names_person(title, summary, aliases)
    found_all = [e for e in found_all
                 if not (e['scopeOrder'] == 1 and e['type'] in ('place', 'country')
                         and (has_person_in_headline or (title_places and e['canonical'] not in title_places)))]
    found_all = [e for e in found_all if _allowed_subject(e['type'], action, e['surface'], e['canonical'])]
    if not found_all:
        return None
    # Prefer the right type across title and summary together: a person named in
    # the summary wins over an organisation word in the title for a person event.
    for typ in preferred:
        cands = [e for e in found_all if e['type'] == typ]
        if cands:
            if typ == 'place':
                cands = sorted(cands, key=lambda e: (-(e['end'] - e['start']), e['scopeOrder'], e['start']))
            else:
                cands = sorted(cands, key=lambda e: (e['scopeOrder'], e['start']))
            for e in cands:
                clean = _clean_and_validate_subject(e['surface'], e['type'], action, aliases)
                if clean:
                    return {'surface': clean, 'type': e['type'], 'canonical': e['canonical']}
    for e in sorted(found_all, key=lambda e: (e['scopeOrder'], e['start'])):
        clean = _clean_and_validate_subject(e['surface'], e['type'], action, aliases)
        if clean:
            return {'surface': clean, 'type': e['type'], 'canonical': e['canonical']}
    return None


def _choose_generic_entity(title: str, summary: str, action: str, aliases: AliasBook):
    if action == 'weather_event':
        m = re.search(r"\b(?:weather report for|forecast for|weather warning for|warning for)\s+([A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){0,3})", title or '', re.I)
        if m:
            raw = m.group(1).strip(" ,.;:'’")
            toks = raw.split()
            lows = [t.lower().strip(".,'’") for t in toks]
            if 1 <= len(toks) <= 3 and all(t[:1].isupper() for t in toks) and not any(tl in NON_NAME_WORDS or tl in TEMPORAL_NON_ENTITIES for tl in lows):
                return {'surface': raw, 'type': 'place', 'canonical': None}
    if action in PERSON_ACTIONS:
        preferred = ['person', 'role', 'organisation']
    elif action in TEAM_ACTIONS:
        preferred = ['person', 'team', 'organisation', 'country']
    elif action in ORG_ACTIONS:
        preferred = ['person', 'organisation', 'role', 'team']
    elif action in PLACE_ACTIONS:
        preferred = ['place', 'organisation']
    else:
        preferred = ['organisation', 'person', 'team', 'place', 'country']
    title_places = {e['canonical'] for e in aliases.scan(title) if e['type'] in ('place', 'country')}
    has_person_in_headline = _headline_names_person(title, summary, aliases)
    for scope_order, scope in enumerate((title, (summary or '')[:160])):
        phrases = _proper_phrases(scope)
        typed = []
        for pos, phrase in phrases:
            if _is_generic_surface(phrase):
                continue
            typ = classify_phrase(phrase, action, aliases)
            if typ == 'other' or typ not in SUBJECT_TYPES:
                continue
            if typ == 'person' and _looks_like_place_phrase(phrase, title, summary, aliases):
                continue
            if typ in ('place', 'country') and scope_order == 1 and (has_person_in_headline or title_places):
                continue
            if not _allowed_subject(typ, action, phrase):
                continue
            clean = _clean_and_validate_subject(phrase, typ, action, aliases)
            if not clean:
                continue
            typed.append((pos, clean, typ))
        for want in preferred:
            cands = [x for x in typed if x[2] == want]
            if cands:
                return {'surface': cands[0][1], 'type': cands[0][2], 'canonical': None}
        if typed:
            return {'surface': typed[0][1], 'type': typed[0][2], 'canonical': None}
    return None


def _clean_and_validate_subject(surface: str, typ: str, action: str, aliases: AliasBook):
    """Return a cleaned real subject surface, or None when it is generic/noise."""
    raw = re.sub(r'\s+', ' ', str(surface or '').strip(" ,.;:'’"))
    if not raw or _is_generic_surface(raw):
        return None
    low = raw.lower()
    if low in aliases.surface_map:
        # The alias table already types this exact surface; accept if its type fits.
        if aliases.surface_type[low] == typ or _allowed_subject(aliases.surface_type[low], action, raw, aliases.surface_map[low]):
            return raw
        return None
    toks = raw.split()
    lows = [t.lower().strip(".,'’") for t in toks]
    if typ == 'person':
        raw = re.sub(r"['’]s$", '', raw).strip()
        toks = raw.split()
        lows = [t.lower().strip(".,'’") for t in toks]
        while len(toks) > 1 and lows and lows[0] in DESCRIPTOR_LEAD:
            toks = toks[1:]
            lows = lows[1:]
        raw = ' '.join(toks)
        if not (2 <= len(toks) <= 4):
            return None
        if not all(t[:1].isupper() or t.isupper() for t in toks):
            return None
        for pos, tl in enumerate(lows):
            if tl in NON_NAME_WORDS and not (tl == 'best' and len(toks) >= 2 and pos == len(toks) - 1):
                return None
        if any(tl in COMMON_SENTENCE_START or tl in PLACE_SUFFIX or tl in ORG_SUFFIX or tl in TEAM_NICKNAMES or tl in ROLE_WORDS for tl in lows):
            return None
        if any((tl in NUMBER_WORDS or tl in TEMPORAL_NON_ENTITIES or tl in GENERIC_SUBJECTS)
               and not (tl == 'best' and len(toks) >= 2 and pos == len(toks) - 1)
               for pos, tl in enumerate(lows)):
            return None
        for pos, t in enumerate(toks):
            for part in t.lower().split('-'):
                if len(part) > 2:
                    if part in NUMBER_WORDS:
                        return None
                    if part in NON_NAME_WORDS and not (part == 'best' and len(toks) >= 2 and pos == len(toks) - 1):
                        return None
        return raw
    if typ == 'organisation':
        if len(toks) == 1:
            if raw.isupper() and len(raw) >= 2 and lows[0] not in NON_NAME_WORDS:
                return raw
            return None
        lower_suffix_ok = (lows[-1] in ORG_SUFFIX and toks[0][:1].isupper()
                           and all(t[:1].isupper() or t.isupper() or t.lower() in ORG_SUFFIX
                                   or t.lower() in {'of', 'and', 'the', 'for', 'on'} for t in toks))
        if not lower_suffix_ok and not all(t[:1].isupper() or t.isupper() for t in toks):
            return None
        if any(tl in NON_NAME_WORDS and tl not in ORG_SUFFIX for tl in lows):
            return None
        if lows[-1] in ORG_SUFFIX or any(tl in {'energy', 'resources', 'airlines', 'retail', 'mining', 'group', 'holdings', 'bank', 'fund', 'trust', 'foundation', 'council', 'court', 'police', 'commission', 'authority', 'agency', 'department', 'university', 'hospital', 'school', 'association', 'union', 'party', 'club'} for tl in lows):
            return raw
        return None
    if typ == 'team':
        if lows[-1] in TEAM_NICKNAMES or lows[-1] in {'fc', 'united', 'utd'}:
            return raw
        if len(toks) == 2 and all(t[:1].isupper() for t in toks) and not any(tl in NON_NAME_WORDS for tl in lows):
            return raw
        if len(toks) == 1 and raw[:1].isupper() and not _is_stop_single(raw):
            # Headline-only club name such as 'Renegades win'.
            return raw
        return None
    if typ in ('place', 'country'):
        if len(toks) == 1:
            # A lone place name is only accepted from an explicit weather-report pattern or an alias.
            return None
        if not all(t[:1].isupper() or t.isupper() for t in toks):
            return None
        if any(tl in TEMPORAL_NON_ENTITIES for tl in lows):
            return None
        if any(tl in PLACE_SUFFIX for tl in lows) or lows[0] in {
                'cyclone', 'tropical', 'ex', 'typhoon', 'hurricane', 'lake', 'mount', 'port',
                'cape', 'greater', 'outer', 'inner', 'northern', 'southern', 'eastern', 'western',
                'north', 'south', 'east', 'west', 'central'}:
            return raw
        return None
    if typ == 'role':
        if low in ROLE_TITLES or any(low == rt or low.endswith(' ' + rt) for rt in ROLE_TITLES):
            if any(ch in raw for ch in ("'", '’')):
                return None
            if not any(tl in {'the', 'a', 'an', 'this', 'that'} for tl in lows):
                return raw
        if len(toks) >= 2 and not any(tl in NON_NAME_WORDS for tl in lows) and any(tl in ROLE_WORDS for tl in lows):
            return raw
        return None
    return None


def _choose_role_entity(title: str, summary: str, action: str, aliases: AliasBook):
    allowed = ACTION_ALLOWED.get(action) or SUBJECT_TYPES
    if 'role' not in allowed:
        return None
    for scope in (title, (summary or '')[:220]):
        low = (scope or '').lower()
        for role in ROLE_TITLES:
            if role in low:
                m = re.search(r'(?<![a-z])' + re.escape(role) + r'(?![a-z])', scope, re.I)
                if not m:
                    continue
                start = m.start()
                prefix = scope[max(0, start - 30):start]
                mod = re.search(r"([A-Z][A-Za-z'’-]+)\s+$", prefix)
                surface = (mod.group(1) + ' ' + m.group(0)).strip() if mod and mod.group(1).lower() not in COMMON_SENTENCE_START else m.group(0)
                clean = _clean_and_validate_subject(surface, 'role', action, aliases)
                if clean:
                    return {'surface': clean, 'type': 'role'}
    return None


def _choose_possessive_entity(title: str, summary: str, action: str, aliases: AliasBook):
    allowed = ACTION_ALLOWED.get(action) or SUBJECT_TYPES
    for scope in (title, (summary or '')[:220]):
        for m in re.finditer(r"(?P<subject>[A-Z][A-Za-z0-9'’.-]*(?:\s+[A-Z][A-Za-z0-9'’.-]*){0,2})(?:'s|’s)\s+", scope or ''):
            raw = m.group('subject').strip(" ,.;:'’")
            if not raw or _is_generic_surface(raw):
                continue
            low = raw.lower()
            if low in ROLE_ABBREV and ROLE_ABBREV[low][2] in allowed:
                _, canon, typ = ROLE_ABBREV[low]
                if _allowed_subject(typ, action, raw, canon):
                    return {'surface': raw, 'type': typ, 'canonical': canon}
            if low in aliases.surface_map:
                canon = aliases.surface_map[low]
                typ = aliases.surface_type[low]
                if typ in allowed and _allowed_subject(typ, action, raw, canon):
                    clean = _clean_and_validate_subject(raw, typ, action, aliases)
                    if clean:
                        return {'surface': clean, 'type': typ, 'canonical': canon}
            for typ in ('organisation', 'role', 'person', 'team', 'place', 'country'):
                if typ not in allowed:
                    continue
                if typ == 'organisation' and not (raw.isupper() or low.split()[-1] in ORG_SUFFIX):
                    continue
                if typ == 'role' and not any(w in low for w in ROLE_WORDS):
                    continue
                if typ == 'person' and not (2 <= len(raw.split()) <= 4):
                    continue
                if typ == 'team' and not (low in TEAM_NICKNAMES or low in aliases.surface_map):
                    continue
                if typ in ('place', 'country') and not (low.split()[-1] in PLACE_SUFFIX or raw in BROAD_PLACES):
                    continue
                clean = _clean_and_validate_subject(raw, typ, action, aliases)
                if clean and _allowed_subject(typ, action, clean):
                    return {'surface': clean, 'type': typ}
    return None


def _choose_org_entity(title: str, summary: str, action: str, aliases: AliasBook):
    """Org phrase with an explicit suffix, including lowercase 'court'/'police'."""
    if 'organisation' not in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
        return None
    rx = r"(?<![A-Za-z0-9])(?P<subject>[A-Z][A-Za-z0-9'’.-]*(?:\s+(?:[A-Z][A-Za-z0-9'’.-]*|of|and|the)){0,3}\s+(?:court|Court|tribunal|Tribunal|police|Police|commission|Commission|council|Council|government|Government|parliament|Parliament))(?![A-Za-z0-9])"
    for scope in (title, (summary or '')[:220]):
        for m in re.finditer(rx, scope or ''):
            raw = m.group('subject').strip(" ,.;:'’")
            clean = _clean_and_validate_subject(raw, 'organisation', action, aliases)
            if clean and _allowed_subject('organisation', action, clean):
                return {'surface': clean, 'type': 'organisation'}
    return None


def _choose_team_result_entity(title: str, action: str, aliases: AliasBook):
    if 'team' not in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
        return None
    m = re.search(r"(?P<subject>[A-Z][A-Za-z0-9'’.-]+(?:\s+[A-Z][A-Za-z0-9'’.-]+){0,2})\s+(?:win|wins|victory|beat|beats|defeat|defeats|loss|lose|loses|draw|clash|triumph|claim|claims|clinch|clinches)\b", title or '')
    if not m:
        return None
    raw = m.group('subject').strip(" ,.;:'’")
    toks = raw.split()
    while toks and toks[0].lower() in COMMON_SENTENCE_START and len(toks) > 1:
        toks = toks[1:]
    raw = ' '.join(toks)
    clean = _clean_and_validate_subject(raw, 'team', action, aliases)
    if clean:
        canon, typ = aliases.normalize(clean, 'team', action, title or '')
        return {'surface': clean, 'type': typ if typ in SUBJECT_TYPES else 'team', 'canonical': canon}
    return None


def _choose_adjectival_place(title: str, summary: str, action: str, aliases: AliasBook):
    if 'place' not in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
        return None
    text = ((title or '') + '. ' + (summary or '')[:220])
    low = text.lower()
    for adj, (surface, canon) in sorted(ADJECTIVAL_PLACES.items(), key=lambda kv: len(kv[0]), reverse=True):
        m = re.search(r'(?<![a-z])' + re.escape(adj) + r'(?![a-z])', low)
        if not m:
            continue
        if not _allowed_subject('place', action, surface, canon):
            continue
        return {'surface': surface, 'type': 'place', 'canonical': canon}
    return None


def _choose_place_entity(title: str, summary: str, action: str, aliases: AliasBook, place_regex: str = ''):
    """Fallback typed place from a locative phrase in the title or summary."""
    if 'place' not in (ACTION_ALLOWED.get(action) or SUBJECT_TYPES):
        return None
    rx = place_regex or r'\b(?:in|at|near|outside|off|on|across|after|over)\s+(?P<place>[A-Z][A-Za-z\'’-]*(?:\s+[A-Z][A-Za-z\'’-]*){0,3})'
    for scope in (title, (summary or '')[:260]):
        for m in re.finditer(rx, scope or ''):
            p = (m.groupdict().get('place') or '').strip(" ,.;:'’")
            if not p:
                continue
            toks = p.split()
            if not toks or toks[0].lower() in {'the', 'a', 'an', 'this', 'that', 'his', 'her', 'their', 'new'}:
                continue
            # Drop a trailing sentence word if the regex caught one.
            while len(toks) > 1 and (toks[-1].lower() in COMMON_SENTENCE_START or toks[-1].lower() in NON_NAME_WORDS):
                toks = toks[:-1]
            p = ' '.join(toks).strip(" ,.;:'’")
            if not p or _is_generic_surface(p) or p.lower() in TEMPORAL_NON_ENTITIES:
                continue
            canon, typ = aliases.normalize(p, 'place', action, (title or '') + ' ' + (summary or ''))
            if typ not in ('place', 'country'):
                typ = 'place'
            if not canon:
                continue
            # A lone unknown place name is accepted only from an explicit locative phrase.
            if len(toks) == 1 and canon not in aliases.surface_map.values():
                if _is_stop_single(p) or not p[:1].isupper() or len(p) < 4:
                    continue
            if not _allowed_subject(typ, action, p, canon):
                continue
            return {'surface': p, 'type': typ, 'canonical': canon}
    return None


LOCATIVE_PLACE_RE = re.compile(
    r"\b(?:in|at|near|outside|off|on|across)\s+(?:the\s+)?(?P<place>[A-Z][A-Za-z'’.-]*(?:\s+[A-Z][A-Za-z'’.-]*){0,4})"
)


def _place_from_match(raw: str, action_id: str, aliases: AliasBook, scope: str,
                      allow_unknown: bool = True):
    """Turn one explicit locative phrase into a typed place, or None."""
    p = (raw or '').strip(" ,.;:'’")
    toks = p.split()
    if not p or not toks:
        return None
    if toks[0].lower() in {'the', 'a', 'an', 'this', 'that', 'his', 'her', 'their'}:
        return None
    # Prefer a known place/country name inside the phrase. This avoids taking
    # sentence words that follow a place in a short summary snippet.
    hits = [m for m in aliases.scan(p) if m.get('type') in ('place', 'country')]
    if hits:
        hit = max(hits, key=lambda m: (len(str(m.get('surface') or '')), -int(m.get('start') or 0)))
        return {'text': hit['surface'], 'key': hit['canonical'], 'type': hit['type']}
    if not allow_unknown:
        return None
    if action_id in TEAM_ACTIONS:
        # Sport place slots must be a real venue/place alias, not a date
        # phrase or two adjacent capitalised words (e.g. 'MCG Cummins').
        if aliases.surface_type.get(p.lower()) in ('place', 'country'):
            canon, typ = aliases.normalize(p, 'place', action_id, scope)
            if canon:
                return {'text': p, 'key': canon, 'type': aliases.surface_type[p.lower()]}
        return None
    p = ' '.join(toks).strip(" ,.;:'’")
    first = (toks[0] if toks else '').lower()
    day_words = {'boxing', 'boxing_day', 'christmas', 'easter', 'new_year',
                 'new_year_day', 'new_years', 'new_years_day', 'new_years_eve',
                 'today', 'tonight', 'yesterday', 'tomorrow', 'day', 'port'}
    first_stop = day_words - {'port'}
    first_temporal = first in TEMPORAL_NON_ENTITIES and first != 'new'
    if (not p or _is_generic_surface(p) or p.lower() in TEMPORAL_NON_ENTITIES
            or p.lower() in day_words or first_temporal
            or first in MONTHS or first in first_stop):
        return None
    if p.lower() in {'australian', 'australians', 'cuban', 'cubans', 'aboriginal'}:
        return None
    # A possessive name such as "Michelin's" is an owner, not a place.
    if p.endswith(("'s", "’s")):
        return None

    canon, typ = aliases.normalize(p, 'place', action_id or '', scope)
    if not canon or canon in TEMPORAL_NON_ENTITIES or canon in ('boxing_day',):
        return None
    return {'text': p, 'key': canon, 'type': typ if typ in ('place', 'country') else 'place'}


def _extract_record_place(title: str, summary: str, action_id: str, aliases: AliasBook,
                          allow_unknown: bool = True):
    """Read a place from an explicit locative phrase in the headline or summary."""
    for scope in (title or '', summary or ''):
        for m in LOCATIVE_PLACE_RE.finditer(scope):
            place = _place_from_match(m.group('place'), action_id, aliases, scope, allow_unknown)
            if place:
                return place
    return None


def _choose_headline_single(title: str, action: str, aliases: AliasBook):
    """Single-token headline subject for team/organisation when no longer name exists."""
    allowed = ACTION_ALLOWED.get(action) or SUBJECT_TYPES
    for m in re.finditer(r"(?<![A-Za-z0-9])([A-Z][A-Za-z0-9'’.-]{2,})(?![A-Za-z0-9])", title or ''):
        raw = m.group(1).strip(" ,.;:'’")
        low = raw.lower()
        if low in aliases.surface_map:
            canon = aliases.surface_map[low]
            typ = aliases.surface_type[low]
            if typ in allowed and _allowed_subject(typ, action, raw, canon):
                clean = _clean_and_validate_subject(raw, typ, action, aliases)
                if clean:
                    return {'surface': clean, 'type': typ, 'canonical': canon}
        if _is_stop_single(raw):
            continue
        for typ in ('team', 'organisation', 'person', 'place', 'country'):
            if typ not in allowed:
                continue
            if typ == 'team' and low not in TEAM_NICKNAMES:
                continue
            if typ == 'organisation' and not raw.isupper():
                continue
            clean = _clean_and_validate_subject(raw, typ, action, aliases)
            if clean and _allowed_subject(typ, action, clean):
                return {'surface': clean, 'type': typ}
    return None


def _military_target(title: str, summary: str, subject: dict, aliases: AliasBook):
    """Pick the place/country a strike is aimed at, so one actor's separate strikes do not merge."""
    # A specific target place beats a country name when both are in the text.
    for scope in (title or '', (summary or '')[:260]):
        places = [e for e in aliases.scan(scope)
                  if e['type'] == 'place' and e['canonical'] != subject.get('canonical')]
        if places:
            return {'text': places[0]['surface'], 'key': places[0]['canonical'], 'type': 'place'}
    for scope in (title or '', (summary or '')[:260]):
        for pat in (r"(?:strikes?|struck|attacks?|attacked|bombing|bombed|invasion|action|war|missiles?)\s+(?:on|against|in|into|at|near)\s+([A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){0,3})",
                    r"(?:on|against|in|into|at|near)\s+([A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){0,3})"):
            m = re.search(pat, scope)
            if not m:
                continue
            raw = m.group(1).strip(" ,.;:'’")
            canon, typ = aliases.normalize(raw, 'place', 'military_strike', (title or '') + ' ' + (summary or ''))
            if canon and canon != subject.get('canonical'):
                # Strip leading scene words such as 'the' or a verb phrase tail.
                toks = raw.split()
                if len(toks) > 4:
                    raw = ' '.join(toks[:4])
                return {'text': raw, 'key': canon, 'type': typ if typ in ('country', 'place') else 'place'}
    # Fallback: first place or country alias that is not the actor.
    for scope in (title or '', (summary or '')[:220]):
        found = [e for e in aliases.scan(scope)
                 if e['type'] in ('country', 'place') and e['canonical'] != subject.get('canonical')]
        if found:
            places = [e for e in found if e['type'] == 'place']
            pick = places[0] if places else found[0]
            return {'text': pick['surface'], 'key': pick['canonical'], 'type': pick['type']}
    return None


def _military_actor(title: str, summary: str, aliases: AliasBook):
    """For military strikes the subject is the acting state/force, never the target place alone."""
    text = (title or '') + '. ' + (summary or '')[:240]
    actor_pats = [
        r'\b(US|U\.S\.|USA|United States|American)(?:\s+(?:military|forces|navy|air force|aircraft|warplanes|troops|president|leader|officials|generals))?\s+(?:launch(?:es|ed)?|strikes?|struck|attacks?|attacked|bomb(?:s|ed|ing)?|hits?|raid(?:s|ed)?|missiles?|air ?strikes?|airstrikes?|orders?|ordered|invasion|invades?|threat|threatens?|reposition(?:s|ed|ing)?|deploy(?:s|ed|ing)?|sends?|sent|sails?|sailed|carriers?|bombers?|defen[cs]e|kill(?:s|ed)?)\b',
        r'\b(Russia|Russian|China|Chinese|Israel|Israeli|Iran|Iranian|Ukraine|Ukrainian|NATO|Turkey|Turkish|India|Indian|Pakistan|Saudi|Yemen|Houthi|Syria|Syrian|Ethiopia|Sudan|France|French|UK|British)(?:\s+(?:forces|military|troops|air ?force|navy|warplanes|aircraft))?\s+(?:launch(?:es|ed)?|strikes?|struck|attacks?|attacked|bomb(?:s|ed|ing)?|hits?|raid(?:s|ed)?|missiles?|air ?strikes?|airstrikes?|invasion|invades?|threat|threatens?|reposition(?:s|ed|ing)?|deploy(?:s|ed|ing)?|sends?|sent|sails?|sailed|carriers?|bombers?|defen[cs]e|kill(?:s|ed)?)\b',
        r'\b((?:President\s+)?(?:Donald\s+)?Trump)\b[^.]{0,80}?\b(?:orders?|ordered|authori[sz]es?|launch(?:es|ed)?|strikes?|attacks?|bomb(?:s|ed|ing)?|war)' ,
        r'\b(?:strikes?|attacks?|bombing|bombed|raids?|airstrikes?|air ?strikes?|missiles?)\s+(?:on|against|in|by)\s+(?:the\s+)?(US|U\.S\.|United States|American|Russia|Russian|China|Chinese|Israel|Israeli|Iran|Iranian|Ukraine|Ukrainian)\b',
    ]
    for scope in (title or '', (summary or '')[:240]):
        for pat in actor_pats:
            m = re.search(pat, scope, re.I)
            if not m or not m.group(1):
                continue
            raw = m.group(1)
            canon, typ = aliases.normalize(raw, 'country', 'military_strike', scope)
            if canon:
                return {'surface': raw, 'type': 'country', 'canonical': canon}
    force_pat = r'\b(US military|U\.S\. military|US forces|U\.S\. forces|American forces|United States military|Russian military|Russian forces|Chinese military|Israeli military|Israeli forces|Ukrainian military|Ukrainian forces|Iranian military|Iranian forces|Turkish military|Turkish forces)\b'
    m = re.search(force_pat, text, re.I)
    if m:
        raw = m.group(1)
        canon, typ = aliases.normalize(raw, 'country', 'military_strike', text)
        if canon:
            return {'surface': raw, 'type': 'country', 'canonical': canon}
    # Fall back to an explicit context alias such as Trump during a strike article.
    for rule in aliases.context:
        if 'military_strike' not in (rule.get('actions') or []):
            continue
        text_any = [t.lower() for t in rule.get('textAny') or []]
        if text_any and not any(t in text.lower() for t in text_any):
            continue
        for surface in rule.get('surfaces') or []:
            m = re.search(r'(?<![A-Za-z0-9])' + re.escape(surface) + r'(?![A-Za-z0-9])', text, re.I)
            if m:
                return {'surface': m.group(0), 'type': rule.get('type') or 'country', 'canonical': rule['canonical']}
    return None


PIECE_TYPES = ('straight_news', 'analysis', 'opinion', 'live_blog', 'follow_up')

# Review 6 identity model.
# An entity that appears in more than N articles in the 24h window cannot identify one event.
RARE_ENTITY_MAX_ARTICLES = 20
EVENT_WINDOW_HOURS = {
    'death': 24, 'injury': 24, 'crash': 24, 'fire': 24, 'assault_attack': 24,
    'arrest': 24, 'charge': 24, 'sentence': 24, 'accident_at_work': 24,
    'missing_person': 48, 'rescue': 48, 'protest': 48, 'military_strike': 48,
    'court_ruling': 48, 'price_rate': 48, 'weather_event': 24,
    'ceasefire': 72, 'election_vote': 72, 'resignation_appointment': 72,
    'match_result': 72, 'transfer': 72, 'award': 72, 'cyber_breach': 72,
    'outbreak': 72, 'recall': 72, 'closure': 72, 'approval_licence': 72,
    'business_result': 72, 'strike_dispute': 72, 'announcement': 72,
}
DEFAULT_EVENT_WINDOW_HOURS = 48

# Action is a veto only. These pairs cannot be the same event.
ACTION_VETO_PAIRS = frozenset(tuple(sorted(p)) for p in {
    ('death', 'transfer'), ('death', 'match_result'), ('death', 'award'),
    ('death', 'business_result'), ('death', 'price_rate'), ('death', 'approval_licence'),
    ('death', 'cyber_breach'), ('death', 'announcement'), ('death', 'election_vote'),
    ('death', 'ceasefire'), ('death', 'closure'), ('death', 'weather_event'),
    ('injury', 'transfer'), ('injury', 'business_result'), ('injury', 'approval_licence'),
    ('injury', 'award'), ('injury', 'cyber_breach'),
    ('arrest', 'transfer'), ('arrest', 'business_result'), ('arrest', 'weather_event'),
    ('charge', 'transfer'), ('charge', 'weather_event'), ('sentence', 'transfer'),
    ('sentence', 'weather_event'), ('transfer', 'weather_event'), ('transfer', 'fire'),
    ('match_result', 'weather_event'), ('match_result', 'business_result'),
    ('match_result', 'cyber_breach'), ('match_result', 'closure'),
    ('cyber_breach', 'weather_event'), ('cyber_breach', 'fire'),
    ('weather_event', 'business_result'), ('weather_event', 'approval_licence'),
    ('weather_event', 'closure'), ('weather_event', 'award'),
    ('announcement', 'approval_licence'),
})

# Review 25 action compatibility table: actions that can be the same story moment.
# A merge across a compatible pair still needs the same typed subject, a shared
# object, and the same place or day. Death stays apart from the justice stages.
# The closed action ids above map the headline verbs onto these groups:
# justice stages: accused/alleged/charged/arrested/investigated/sentenced
# official: announced/revealed/confirmed (plus an approval or business result)
# emergency/death: death/funeral/tribute/remembered, and the same rescue or injury
# sport: won/lost/result, all already the one closed match_result action
ACTION_COMPAT_GROUPS = (
    frozenset({'arrest', 'charge', 'court_ruling', 'sentence'}),
    frozenset({'announcement', 'approval_licence', 'business_result'}),
    frozenset({'announcement', 'cyber_breach'}),
    frozenset({'death', 'injury', 'fire', 'rescue', 'missing_person'}),
    frozenset({'match_result'}),
)
ACTION_COMPAT_PAIRS = frozenset(
    tuple(sorted((x, y)))
    for group in ACTION_COMPAT_GROUPS
    for x in group for y in group if x != y
)


def _is_statement_or_opinion_record(rec: dict) -> bool:
    if (rec.get('pieceType') or '') in ('opinion', 'statement'):
        return True
    docs = set(rec.get('documentTypes') or []) | set(event_fields(rec).get('documentTypes') or [])
    return bool(docs & {'statement', 'police_statement'})


def _same_typed_subject(a: dict, b: dict) -> bool:
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    key = sa.get('key') or ''
    if not key or key != (sb.get('key') or ''):
        return False
    if not sa.get('type') or sa.get('type') != sb.get('type'):
        return False
    if sa.get('type') == 'role' or key in GENERIC_SUBJECTS or key in TEMPORAL_NON_ENTITIES:
        return False
    if sa.get('type') in ('place', 'country') and key in REGION_ONLY_KEYS:
        return False
    return True


def _compat_subject_agree(a: dict, b: dict) -> bool:
    if _same_typed_subject(a, b):
        return True
    ea = a.get('_identityEntities') or record_entities(a)
    eb = b.get('_identityEntities') or record_entities(b)
    for typ, key in (set(ea) & set(eb)):
        if typ in ('person', 'organisation', 'team') and key not in GENERIC_SUBJECTS and key not in TEMPORAL_NON_ENTITIES:
            return True
    return False


def _compat_place_or_day_agree(a: dict, b: dict) -> bool:
    pa = normalize_place_key((a.get('place') or {}).get('key') or (a.get('place') or {}).get('text') or '')
    pb = normalize_place_key((b.get('place') or {}).get('key') or (b.get('place') or {}).get('text') or '')
    if pa and pb and not places_conflict(pa, pb):
        return True
    da = (a.get('day') or {}).get('iso') or ''
    db = (b.get('day') or {}).get('iso') or ''
    return bool(da and db and da == db)


def action_compat_pair(a: dict, b: dict) -> bool:
    """True only for the strict Review 25 action-compatibility merge route."""
    aa, bb = a.get('action') or '', b.get('action') or ''
    if not aa or not bb or aa in ('none', 'other') or bb in ('none', 'other'):
        return False
    if aa == bb or tuple(sorted((aa, bb))) not in ACTION_COMPAT_PAIRS:
        return False
    if _is_statement_or_opinion_record(a) or _is_statement_or_opinion_record(b):
        return False
    if not _compat_subject_agree(a, b):
        return False
    if not shared_object_keys(a, b):
        return False
    return _compat_place_or_day_agree(a, b)


# Review 25 narrow action-stage aftermath table.  Keys are sorted pairs, so the
# rule is two-way: either record order is accepted, and the later report must
# be the aftermath stage of the earlier one.  One comment per allowed pair.
STAGE_AFTERMATH_PAIRS = {
    ('arrest', 'assault_attack'): 'incident: assault_attack -> arrest response',
    ('assault_attack', 'charge'): 'incident: assault_attack -> charge',
    ('death', 'injury'): 'injury report -> death update',
    ('death', 'missing_person'): 'missing person -> death or body found',
    ('fire', 'rescue'): 'fire -> rescue response',
    ('fire', 'injury'): 'fire -> injury update',
    ('fire', 'death'): 'fire -> death update',
    ('crash', 'rescue'): 'crash -> rescue response',
    ('crash', 'injury'): 'crash -> injury update',
    ('crash', 'death'): 'crash -> death update',
    ('arrest', 'court_ruling'): 'arrest -> court appearance or ruling',
    ('charge', 'court_ruling'): 'charge -> court appearance or ruling',
    ('announcement', 'cyber_breach'): 'cyber breach -> apology or announcement',
    ('announcement', 'missing_person'): 'missing person -> tributes or announcement',
}


def stage_aftermath_pair(a: dict, b: dict) -> bool:
    """True only for a listed stage pair with matching subject, place, day and victim count."""
    aa, bb = a.get('action') or '', b.get('action') or ''
    if not aa or not bb or aa in ('none', 'other') or bb in ('none', 'other') or aa == bb:
        return False
    if tuple(sorted((aa, bb))) not in STAGE_AFTERMATH_PAIRS:
        return False
    if (a.get('pieceType') or 'straight_news') != 'straight_news' or (b.get('pieceType') or 'straight_news') != 'straight_news':
        return False
    if _is_statement_or_opinion_record(a) or _is_statement_or_opinion_record(b):
        return False
    if not _same_typed_subject(a, b):
        return False
    pa, pb = a.get('place') or {}, b.get('place') or {}
    pa_k = normalize_place_key(pa.get('key') or pa.get('text') or '')
    pb_k = normalize_place_key(pb.get('key') or pb.get('text') or '')
    if not pa_k and not pb_k:
        # Both records have no place: allow only when the action pair is not
        # in the action/place veto table. Subject, day and victim count are
        # still checked below.
        if tuple(sorted((aa, bb))) in ACTION_VETO_PAIRS:
            return False
    elif not pa_k or not pb_k:
        return False
    elif places_conflict(pa_k, pb_k):
        return False
    da, db = (a.get('day') or {}).get('iso') or '', (b.get('day') or {}).get('iso') or ''
    if not da or not db or day_distance(da, db) > 2:
        return False
    if victim_profile(a).get('count') != victim_profile(b).get('count'):
        return False
    # The day check above is the card checker's 2-day window.  Do not apply
    # the shorter action publication window here.
    if hard_veto(a, b):
        return False
    return True


STAGE_LADDERS = {
    'justice': ['arrested', 'charged', 'appeared_in_court', 'convicted', 'sentenced'],
    'injury': ['injured', 'hospitalised', 'died'],
    'official': ['announced', 'confirmed', 'denied'],
}
STAGE_ACTION = {
    'arrest': ('justice', 'arrested'), 'charge': ('justice', 'charged'),
    'sentence': ('justice', 'sentenced'), 'death': ('injury', 'died'),
    'injury': ('injury', 'injured'), 'announcement': ('official', 'announced'),
}


def classify_piece_type(title: str, summary: str = '') -> str:
    """Type an article from its title and summary text only.

    The five types are straight news, analysis, opinion, live blog and follow-up.
    Rules are deliberately conservative: a mismatch blocks a merge; it never
    forces a merge.
    """
    t = str(title or '').strip().lower()
    sm = str(summary or '').strip().lower()
    head = t + ' ' + sm
    if (re.match(r'^(?:live|live blog|live updates|live coverage|rolling coverage)\b', t)
            or re.search(r'\blive (?:blog|updates|coverage|rolling)\b|\brolling coverage\b|\bas it happened\b', head)
            or re.search(r'\bmatchday live\b|\bpremier league\s*[\u2013-]\s*live\b|\blive\s*$', t)
            or re.search(r'\b(?:buildup|build-up)\b.*\b(?:host|v|vs)\b', t)):
        return 'live_blog'
    # A page that lists two fixtures is a multi-match live page, not one match report.
    fixture_pairs = len(re.findall(r'\b[A-Z][A-Za-z.]+(?:\s+(?:United|City|Town|Forest|Albion|Wanderers))?\s+(?:v|vs|host|face)\s+[A-Z][A-Za-z.]+', str(title or '')))
    if fixture_pairs >= 2 or re.search(r'\bmult(?:i|-)?match\b', t):
        return 'live_blog'
    # Verbless possessive comment headline, e.g. "X's latest blunder an affront to the whole world".
    if ("'s" in t or '’s' in t) and re.search(r'\b(?:to|for|of|against)\s+the\b', t) and not re.search(r'\b(?:is|are|was|were|has|have|had|will|would|can|could|says|said|warns|claims|wins|hits|dies|died|closes|signs|announces|plunges|climbs|approves|blocks|holds|faces|beats|kills|injured|charged|missing|found|launches|strikes)\b', t):
        return 'opinion'
    if (re.search(r'^(?:opinion|comment|editorial|column|view|letters?)\b', t)
            or re.search(r'\bopinion\b|\beditorial\b|\bop-ed\b|\bcomment:\s|\bcolumn\b', t)
            or re.search(r'\b(?:can[’\']?t|cannot|can not|will never)\s+\w+\s+[^.]{0,60}\binto\s+becoming\b', t)
            or re.search(r'\b(?:must|should)\s+(?:be|do|stop|end|act|go|resign|ban|change)\b', t)
            or re.search(r'\|\s*[A-Z][A-Za-z\'’.-]+(?:\s+[A-Z][A-Za-z\'’.-]+){1,3}\s*$', str(title or '').strip())
            or re.search(r'\b(?:opinion|editorial|commentary)\b', sm[:160])):
        return 'opinion'
    analysis_cues = (r'^(?:analysis|explainer)\b|\banalysis\b|\bexplainer\b|\bwhat we know\b|'
                     r'\bhow .{1,45} unfolded\b|\bwhy (?:has|is|are|did|would|do|does)\b|'
                     r'\bsad truth\b|\bseen and heard\b|\breflects? on\b|\btiming of .{1,40}questionable\b|'
                     r'\btargets? fall\b|\bcompares?\b|\bgeopolitical risk\b|\bshifting justifications\b|'
                     r'\bfaces? surprise\b|\bwhat (?:might|happens?) next\b|\bexplained\b')
    if (re.search(analysis_cues, t)
            or re.search(r'\b(?:analysis|explainer)\b|\breflects? on\b', sm[:200])):
        return 'analysis'
    if (re.search(r'^(?:follow[- ]?up|update|recap)\b|\bfollow[- ]?up\b|\brecap\b|\bday (?:two|three|four|2|3|4)\b|\bwhat happened next\b', t)
            or re.search(r'^(?:update|recap)\s*:', t)):
        return 'follow_up'
    return 'straight_news'


PROOF_EXTRA_CUES = {
    'injury': r'ruled out|sidelined|withdrawn|withdraws|out for|miss(?:es|ed)? (?:the )?|hamstring|knee|ankle|groin|concussion|surgery',
    'death': r'bod(?:y|ies) (?:of [^.]{0,80}?)?(?:located|found)|found (?:dead|deceased)|tributes?|mourn|death|dead|dies|died|killed|fatal|crash|tragedy|accident',
    'announcement': r'says?|said|tells?|told|reveals?|backs?|slams?|fires?|hits?|cuts?|seeks?|eyes?|faces?|wants?|pledges?|orders?|signs?|deal|watchdog|urges?|confirms?|warns?|plans?|launches?|unveils?|calls? for|engagement|announce(?:s|d)?',
    'crash': r'crash(?:es|ed)?|collision|collides?|halts?|smashes?|rollover|derail(?:s|ed)?',
    'weather_event': r'storms?|wild|weather|rain|flood|heat|winds?|windy|swells?|cyclone|thunder|coldest|shivers|conditions|forecast|warning',
    'match_result': r'\b(?:v|vs|versus|leads?|ahead|trail(?:s|ing)?|century|fifty|bowl(?:s|ed|ing)?|bat(?:s|ted|ting)?|innings|day \d|session|stumps|wickets?|runs?)\b',
    'military_strike': r'attack(?:s|ed|ing)?|bomb(?:s|ed|ing)?|missiles?|explosions?|hits?|launched?|strikes?',
    'closure': r'clos(?:e|es|ed|ing)|shuts?|shutdown|cancel(?:s|led)?|axed|ends?|final',
    'business_result': r'profit|loss(?:es)?|shares?|stock|revenue|sales|earnings|administration|liquidation|collapse|sale|deal|billion|million|\$',
    'cyber_breach': r'hack(?:ed|ing)?|breach(?:ed)?|stolen|exposed|leak(?:ed)?|cyber|data',
    'rescue': r'rescu(?:e|ed|es|ers)|saved|winch(?:ed)?|pulled|found|trapped|stranded|survivors?',
    'missing_person': r'missing|search|feared|disappeared|vanished|found',
    'resignation_appointment': r'resign(?:s|ed|ing)?|quits?|departs?|depart(?:ed|ure)?|appoint(?:ed|s|ment)?|named|steps? down|sacked|fired|leaves?|exit',
}


def _proof_cue_match(action_id: str, action_entry: dict, sent: str) -> bool:
    pat = action_entry.get('actionRegex') or r'(?!x)x'
    if re.search(pat, sent, re.I):
        return True
    extra = PROOF_EXTRA_CUES.get(action_id)
    return bool(extra and re.search(extra, sent, re.I))


OBJECT_RULES = [
    ('jet_ski', r'\bjet[-\s]?skis?\b|\bjetskis?\b'),
    ('freezer', r'\bfreezers?\b'),
    ('boat', r'\b(?:boat|tinny|kayak|canoe|vessel|ferry)\b'),
    ('bat', r'\bbat\b'),
    ('smart_glasses', r'\bsmart glasses\b'),
    ('plane', r'\b(?:plane|aircraft|airliner|jet)\b'),
    ('jetski', r'\b(?:jet[\s-]?skis?|jetskis?)\b'),
    ('boat_fire', r'\b(?:boat|vessel|yacht)\s+(?:on\s+)?fire\b|\bfire\b[^.]{0,30}\b(?:boat|vessel|yacht)\b'),
    ('boat_capsize', r'\b(?:boat|vessel|yacht)\b[^.]{0,40}\b(?:capsiz\w*|overturn\w*)\b'),
    ('flight', r'\b(?:flights?|airports?)\b'),
    ('ute', r'\b(?:ute|truck|van)\b'),
    ('motorbike', r'\b(?:motorbike|motorcycle|scooter)\b'),
    ('bicycle', r'\b(?:bicycle|bike)\b'),
    ('car', r'\b(?:car|sedan|vehicle)\b'),
    ('train', r'\btrain\b'),
    ('bus', r'\bbus\b'),
    ('stampede', r'\b(?:stampede|crush)\b'),
    ('concert', r'\b(?:concert|music show|rapper)\b'),
    ('spear_gun', r'\bspear[-\s]?gun\b'),
    ('gun', r'\b(?:gun|firearm|pistol|rifle)\b'),
    ('knife', r'\bknife\b|\bstab(?:bed|bing)?\b'),
    ('missile', r'\b(?:missiles?|airstrikes?|air strikes?|drones?|bombs?|bombed|bombing)\b'),
    ('ceasefire', r'\b(?:ceasefire|truce)\b'),
    ('jeep', r'\bjeep\b'),
    ('strike', r'\bstrikes?\b|\battack(?:s|ed)?\b'),
    ('data_breach', r'\b(?:data breach|cyber ?attack|hack(?:ed)?|breach(?:ed)?|leak(?:ed)?|stolen)\b'),
    ('drug', r'\b(?:drugs?|meth|heroin|cocaine)\b'),
    ('fire', r'\b(?:fire|blaze|flames?)\b'),
    ('tree', r'\btree\b'),
    ('roof', r'\broof\b'),
    ('remains', r'\b(?:remains|body)\b'),
]

OUTCOME_RULES = [
    ('killed', r'\b(?:died|dies|die|dead|death|deaths|killed|kills|fatal(?:ities)?|murdered|deadly|crushed)\b'),
    ('cancelled', r'\b(?:cancel|cancels|cancelled|canceled|cancellation|stranded)\b'),
    ('found', r'\b(?:body|remains)\b[^.]{0,90}\b(?:found|discovered)\b|\b(?:found|discover(?:ed|s)?|find|finds)\b[^.]{0,90}\b(?:body|remains)\b|\bsuspected remains\b|\bgrim find\b|\bdiscover(?:y|ed|s)\b'),
    ('missing', r'\b(?:missing|feared|not resurfaced|failed to resurface|search(?:ing)?)\b'),
    ('charged', r'\b(?:charge|charged|charges|charging|accused|murder charge)\b'),
    ('arrested', r'\b(?:arrest|arrested|arrests|arresting)\b'),
    ('injured', r'\b(?:injured|injuries|injury|hospitali[sz]ed|stabbed|hurt)\b'),
    ('burned', r'\b(?:burns?|burnt|burned|scalded)\b'),
    ('rescued', r'\b(?:rescue|rescued|rescues|saved)\b'),
    ('banned', r'\b(?:ban|bans|banned|banning|prohibited)\b'),
    ('closed', r'\b(?:close|closes|closed|closing|closure|shut|shuts|shutting)\b'),
    ('approved', r'\b(?:approve|approves|approved|approval)\b'),
    ('won', r'\b(?:win|wins|won|beat|beats|defeat|defeats|defeated|downed|upset|toppled|knocked out)\b'),
    ('mediated', r'\b(?:mediate|mediating|mediation|talks|ceasefire|truce)\b'),
]

VENUE_RULES = [
    ('water_access', r'\b(?:pier|beach|bay|river|lake|water|ocean|sea|swimmer|swimming)\b'),
    ('airport', r'\b(?:airport|terminal)\b'),
    ('retirement_home', r'\b(?:retirement home|aged care|nursing home)\b'),
    ('home', r'\b(?:home|house|residence|property|apartment|flat|unit)\b'),
    ('hospital', r'\b(?:hospital|clinic|medical centre)\b'),
    ('car_park', r'\b(?:carpark|car park|parking)\b'),
    ('court', r'\b(?:court|tribunal|magistrate|judge)\b'),
    ('stadium', r'\b(?:stadium|ground|mcg|oval|arena|field)\b'),
    ('road', r'\b(?:road|highway|freeway|street|intersection)\b'),
    ('school', r'\b(?:school|university|campus)\b'),
    ('shop', r'\b(?:shop|store|supermarket|mall|plaza)\b'),
    ('station', r'\b(?:station|police station)\b'),
    ('freezer_venue', r'\bfreezer\b'),
]

DOC_RULES = [
    ('police_statement', r'\bpolice\s+(?:say|says|said|confirm(?:s|ed)?|believe|are)\b'),
    ('court_document', r'\b(?:court|magistrate|judge|trial|plea|sentenced|charged)\b'),
    ('report', r'\b(?:report|review|inquiry|audit|study|survey)\b'),
    ('warning', r'\b(?:warn|warns|warned|warning|alert)\b'),
    ('statement', r'\b(?:says?|said|confirm(?:s|ed)?|announces?|announced)\b'),
    ('video', r'\b(?:video|camera|footage)\b'),
]


RACE_TITLE_RE = re.compile(
    r'\b(?:stakes|handicap|plate|guineas|derby|oaks|sprint|trotters?|pacers?|race\s*\d+)\b', re.I)
RACE_VENUES = {
    'sandown', 'flemington', 'randwick', 'rosehill', 'moonee valley', 'caulfield',
    'morphettville', 'eagle farm', 'doomben', 'ascot', 'belmont', 'gawler',
    'ballarat', 'bendigo', 'geelong', 'warrnambool', 'moe', 'sale', 'pakenham',
    'cranbourne', 'kyneton', 'kilmore', 'stawell', 'ararat', 'hamilton', 'colac',
    'terang', 'donald', 'horsham', 'swan hill', 'mildura', 'echuca', 'wangaratta',
    'albury', 'wagga', 'dubbo', 'tamworth', 'goulburn', 'launceston', 'hobart',
    'devonport', 'albion park', 'menangle', 'newcastle', 'northam',
}


def is_race_title(title: str) -> bool:
    """A race name or race meeting is not a locality."""
    text = str(title or '')
    if RACE_TITLE_RE.search(text):
        return True
    low = text.lower()
    if any(re.search(r'\b' + re.escape(v) + r'\b', low) for v in RACE_VENUES) and re.search(
            r'\b(?:wins?|won|eyes?|back-to-back|backs?|takes?|claims?|lands?|salutes?|victory|placings?)\b', text, re.I):
        return True
    return False


def extract_event_fields(title: str, summary: str, published: str = ''):
    text = str(title or '') + ' ' + str(summary or '')
    low = text.lower()
    objects = [name for name, pat in OBJECT_RULES if re.search(pat, low, re.I)]
    # One summary-noun fallback: a content noun shared by both summaries can
    # serve as a shared object when the lexicon finds no object.
    summary_nouns = []
    if not objects and summary:
        stop = {'about','after','before','being','between','could','would','should','their','there','these','those','which','while','where','when','with','from','that','this','have','were','been','into','over','under','also','amid','near','more','most','than','then','they','them','said','says','will','just','only','some','such','other','police','people','against','through','during','without','because','still','very','much','many','make','made','take','took','year','years','today','yesterday','tomorrow'}
        for w in re.findall(r'[a-z]{5,}', str(summary).lower()):
            if w not in stop and w not in summary_nouns:
                summary_nouns.append(w)
        objects = summary_nouns[:3]
    outcomes = [name for name, pat in OUTCOME_RULES if re.search(pat, low, re.I)]
    venues = [name for name, pat in VENUE_RULES if re.search(pat, low, re.I)]
    docs = [name for name, pat in DOC_RULES if re.search(pat, low, re.I)]
    ages = set()
    for m in re.finditer(r'\b(\d{1,3})\s*(?:-\s*)?(?:year|yr)(?:s)?\s*(?:-\s*)?old\b|\b(\d{1,3})\s*yo\b|\b(?:man|woman|boy|girl|victim|aged|age)\s*,?\s*(\d{1,3})\b', text, re.I):
        val = next((g for g in m.groups() if g), None)
        if val and 1 <= int(val) <= 120:
            ages.add(int(val))
    hours = set()
    for m in re.finditer(r'\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b', text, re.I):
        h = int(m.group(1)) % 12
        if m.group(3).lower() == 'pm':
            h += 12
        hours.add(h)
    pub_hour = ''
    if published and len(str(published)) >= 13:
        pub_hour = str(published)[:13]
    state_rules = [
        ('burning', r'\b(?:burning|on fire|caught fire|boat fire|house fire|fire|blaze|flames?)\b'),
        ('capsized', r'\b(?:capsiz(?:e|ed|es|ing)?|overturn(?:ed|s)?|flipped)\b'),
        ('collided', r'\b(?:collid(?:e|ed|es)|crashed|crash|smashed|struck)\b'),
        ('sank', r'\b(?:sank|sunk|sink(?:ing)?|submerged|went under)\b'),
        ('missing', r'\b(?:missing|failed to resurface|not resurfaced|feared)\b'),
    ]
    states = [name for name, pat in state_rules if re.search(pat, low, re.I)]
    GAZ = {'altona':'victoria','cooma':'new_south_wales','torrumbarry':'victoria','mulwala':'new_south_wales','logan':'queensland','wallsend':'new_south_wales','melbourne':'victoria','sydney':'new_south_wales','brisbane':'queensland','perth':'western_australia','adelaide':'south_australia','hobart':'tasmania','darwin':'northern_territory','canberra':'australian_capital_territory','myalup':'western_australia','jurien bay':'western_australia','hill river':'western_australia','bendigo':'victoria','geelong':'victoria','newcastle':'new_south_wales','wollongong':'new_south_wales','gold coast':'queensland','cairns':'queensland','toowoomba':'queensland','launceston':'tasmania','alice springs':'northern_territory','wollongong':'new_south_wales','london':'united_kingdom','paris':'france','washington':'united_states','new york':'united_states','beijing':'china','tokyo':'japan','delhi':'india','auckland':'new_zealand'}
    place_loc=''; place_reg=''
    raw_place=''
    if is_race_title(title):
        # A race name (Christmas Stakes) or race meeting venue (Sandown) is
        # not a locality for a news event card.
        raw_place=''
    else:
        m=re.match(r'^\s*([A-Z][A-Za-z\'’.-]+(?:\s+[A-Z][A-Za-z\'’.-]+){0,3}),\s*(?:[A-Z]{2,3})\s*:', str(title))
        if m: raw_place=m.group(1)
        if not raw_place:
            m=re.search(r'\b(?:at|near|in|off|outside)\s+(?:Melbourne\'s\s+)?([A-Z][A-Za-z\'’.-]+(?:\s+[A-Z][A-Za-z\'’.-]+){0,3})', str(title)+'. '+str(summary))
            if m: raw_place=m.group(1)
    rp=re.sub(r'\s+(?:Pier|Beach|River|Street|Road|Highway|Park|Bay|Lake|Station|Airport)$','',str(raw_place).strip(),flags=re.I).lower().strip()
    if is_race_title(title):
        pass
    elif rp in GAZ:
        place_loc=rp; place_reg=GAZ[rp]
    else:
        for g in sorted(GAZ, key=len, reverse=True):
            if re.search(r'\b'+re.escape(g)+r'\b', low, re.I):
                if g in ('melbourne','sydney','brisbane','perth','adelaide','hobart','darwin','canberra'):
                    place_reg=GAZ[g]
                else:
                    place_loc=g; place_reg=GAZ[g]
                break
    return {
        'objects': objects,
        'object': objects[0] if objects else None,
        'placeLocality': place_loc,
        'placeRegion': place_reg,
        'objectStates': states,
        'outcomes': outcomes,
        'venues': venues,
        'victimAges': sorted(ages),
        'textHours': sorted(hours),
        'publishedHour': pub_hour,
        'documentTypes': docs,
    }


def event_fields(rec: dict):
    cached = rec.get('_eventFields')
    if isinstance(cached, dict):
        return cached
    f = extract_event_fields(rec.get('title') or '', rec.get('summary') or '', rec.get('published') or '')
    rec['_eventFields'] = f
    return f


def signature_eligible(rec: dict):
    f = event_fields(rec)
    if not rec.get('action') or rec.get('action') in ('none', 'other'):
        if f.get('objects'):
            return True
        return any(typ == 'person' and 0 < _ENTITY_COUNTS.get((typ, key), 0) <= 12
                   for typ, key in (rec.get('_identityEntities') or []))
    return bool(f.get('objects') or f.get('victimAges') or (f.get('outcomes') and f.get('venues')) or (f.get('outcomes') and rec.get('place')))


def extract_record(article: dict, actions=None, aliases=None, fulltext=None):
    """Return one typed record or a blocked record for one article."""
    if actions is None:
        actions = load_actions()
    if aliases is None:
        aliases = load_aliases()
    title = str(article.get('title') or '')
    summary = str(article.get('summary') or '')
    text = (title + '. ' + summary).strip('. ')
    base = {
        'articleLink': article.get('link'), 'outlet': article.get('outlet'),
        'ownerGroup': OUTLET_OWNER_GROUP.get(article.get('outlet'), 'unknown'),
        'published': article.get('published'), 'title': title, 'summary': summary,
        'action': None, 'patternId': None, 'subject': None, 'number': None, 'place': None,
        'day': None, 'proof': None, 'groupable': False, 'reasonCode': None,
        'pieceType': classify_piece_type(title, summary),
        'fullText': {},
        'objects': [], 'object': None, 'objectStates': [], 'outcomes': [], 'venues': [],
        'victimAges': [], 'textHours': [], 'publishedHour': '',
        'documentTypes': [], 'competingOrg': [],
    }
    base.update(extract_event_fields(title, summary, article.get('published')))
    ft = fulltext if isinstance(fulltext, dict) else (article.get('fullText') if isinstance(article.get('fullText'), dict) else {})
    if isinstance(ft, dict):
        places_raw = ft.get('places') if isinstance(ft.get('places'), list) else []
        base['fullText'] = {
            'number': ft.get('number') if isinstance(ft.get('number'), dict) else None,
            'day': ft.get('day') if isinstance(ft.get('day'), (str, dict)) else None,
            'places': [str(x) for x in places_raw if x],
        }
    action = None
    # Disambiguate military strikes from labour strikes using surrounding military cues.
    if re.search(r'\bstrikes?\b', title + ' ' + summary, re.I) and re.search(
            r'\b(?:cuba|havana|ukraine|russia|israel|iran|gaza|lebanon|syria|yemen|missile|missiles|military|troops|warplanes|drone|drones|airstrike|air strike|attack|attacks|bomb|bombed|bombing|trump|putin|invasion)\b',
            title + ' ' + summary, re.I) and not re.search(
            r'\b(?:workers?|staff|union|wages?|pay|industrial action|walkout|teachers?|nurses?|pilots?|train|bus|airline|qantas)\b',
            title + ' ' + summary, re.I):
        for act in actions:
            if act['id'] == 'military_strike':
                action = act
                break
    if action is None:
        action_text = re.sub(r'(?<=[A-Za-z])[-–](?=[A-Za-z])', ' ', text)
        for act in actions:
            m = re.search(act['actionRegex'], action_text, re.I)
            if m and action_cue_valid(act['id'], action_text, m):
                action = act
                break
    if action is not None and action.get('id') == 'protest' and re.search(
            r'\bleads?\b[^.]{0,80}\bpast\b', title, re.I):
        # "X leads A past B" is a match result, not a street protest.
        action = next((a for a in actions if a['id'] == 'match_result'), action)
    if action is not None and action.get('id') == 'match_result' and re.search(
            r'\b(?:court|tribunal|ruling|magistrate|judge|verdict)\b', text, re.I):
        # A court/tribunal "win" is a court_ruling, not a sports result.
        action = next((a for a in actions if a['id'] == 'court_ruling'), action)
    if action is None and re.search(r'\b(?:find|finds|found|discover(?:ed|s)?)\b[^.]{0,80}\b(?:remains|body)\b|\b(?:remains|body)\b[^.]{0,80}\b(?:found|discovered)\b', title + ' ' + summary, re.I):
        action = next((a for a in actions if a['id'] == 'death'), None)
    # Before the subject checks only known place/country aliases are accepted.
    # An unknown place name is added after the record has a typed subject.
    base['place'] = None if is_race_title(title) else _extract_record_place(title, summary, action['id'] if action else '', aliases, allow_unknown=False)
    if action is None:
        base['reasonCode'] = 'no_action_pattern'
        return base
    if action.get('id') == 'rescue' and re.search(r'\brescue deal\b|\bsurvival\b|debt recovery|creditors|lender', title + ' ' + summary, re.I):
        base['reasonCode'] = 'no_action_pattern'
        return base
    if action.get('id') == 'cyber_breach' and not re.search(r'\b(?:breach|breached|hacked|hacks?|hackers?|exposes?|exposed|leak(?:ed)?|stolen|ransomware|cyber[- ]?attacks?)\b', title, re.I):
        base['reasonCode'] = 'no_action_pattern'
        return base
    base['action'] = action['id']
    action_id = action['id']
    subject = None
    pattern_source = None
    subj_match = None
    rejected_generic = False
    rejected_type = False
    scan_title = _agency_stripped_title(title)
    market = re.match(r'^(Wall St(?:reet)?|ASX(?: 200)?|Shares|Stocks|Markets|Oil|Gold|Bitcoin|Australian dollar)\b.*?\b(drops?|falls?|climbs?|rises?|plunges?|surges?|gains?|slumps?|extends?|closes?|ends?|starts?|begins?|adds?|rall(?:y|ies)|streak)\b', title, re.I)
    if market:
        action_id = 'business_result'
        action = next((a for a in actions if a['id'] == 'business_result'), action)
        base['action'] = action_id
        subject = {'surface': market.group(1), 'type': 'organisation'}
        pattern_source = 'business_result.market_subject_verb'
    elif action_id == 'military_strike':
        ent = _military_actor(title, summary, aliases)
        if ent:
            subject = {'surface': ent['surface'], 'type': ent['type']}
            pattern_source = 'military_strike.actor'
        else:
            ent = _choose_alias_entity(scan_title, summary, action_id, aliases)
            if ent:
                subject = {'surface': ent['surface'], 'type': ent['type']}
                pattern_source = 'military_strike.alias_entity'
    else:
        for idx, srx in enumerate(action.get('subjectRegexes') or []):
            m = re.search(srx, scan_title + '. ' + summary)
            if not m:
                m = re.search(srx, text)
            if not m:
                continue
            cand = (m.groupdict().get('subject') or '').strip(" ,.;:'’")
            if not cand:
                continue
            if _is_generic_surface(cand):
                # Generic noun is only allowed when tied to a place in the text.
                pm = re.search(action.get('placeRegex') or r'(?!x)x', text)
                place_ok = False
                if pm:
                    p = (pm.groupdict().get('place') or '').strip(" ,.;:'’")
                    place_ok = bool(p) and not _is_generic_surface(p)
                if not place_ok:
                    rejected_generic = True
                    continue
            typ = classify_phrase(cand, action_id, aliases)
            if typ == 'other':
                # Try alias table type if the surface is an alias.
                typ2 = aliases.surface_type.get(cand.lower())
                if typ2:
                    typ = typ2
            if typ not in SUBJECT_TYPES or not _allowed_subject(typ, action_id, cand):
                rejected_type = True
                continue
            clean = _clean_and_validate_subject(cand, typ, action_id, aliases)
            if not clean:
                rejected_type = True
                continue
            subject = {'surface': clean, 'type': typ}
            pattern_source = f'{action_id}.subject_{idx + 1}'
            subj_match = m
            break
        if subject is None:
            ent = _choose_headline_subject_phrase(scan_title, summary, action_id, aliases)
            if ent:
                subject = {'surface': ent['surface'], 'type': ent['type']}
                if ent.get('canonical'):
                    subject['canonical'] = ent['canonical']
                pattern_source = f'{action_id}.headline_subject_phrase'
        if subject is None:
            ent = _choose_alias_entity(scan_title, summary, action_id, aliases)
            if ent:
                subject = {'surface': ent['surface'], 'type': ent['type']}
                pattern_source = f'{action_id}.alias_entity'
        if subject is None:
            ent = _choose_generic_entity(scan_title, summary, action_id, aliases)
            if ent:
                subject = {'surface': ent['surface'], 'type': ent['type']}
                pattern_source = f'{action_id}.name_phrase'
        # Root-cause subject classes, tried only after an explicit name/alias failed.
        headline_has_person = _headline_names_person(scan_title, summary, aliases)
        fallbacks = (
            (_choose_org_entity, 'org_phrase', (scan_title, summary, action_id, aliases)),
            (_choose_team_result_entity, 'team_result', (scan_title, action_id, aliases)),
            (_choose_adjectival_place, 'adjectival_place', (scan_title, summary, action_id, aliases)),
            (_choose_possessive_entity, 'possessive', (scan_title, summary, action_id, aliases)),
            (_choose_role_entity, 'role_title', (scan_title, summary, action_id, aliases)),
            (_choose_place_entity, 'locative_place', (scan_title, summary, action_id, aliases, action.get('placeRegex') or '')),
            (_choose_headline_single, 'headline_single', (scan_title, action_id, aliases)),
            (_choose_proper_headline, 'headline_proper', (scan_title, action_id, aliases, summary)),
        )
        if subject is None:
            for fn, label, args in fallbacks:
                if headline_has_person and label in ('adjectival_place', 'locative_place', 'headline_proper'):
                    continue
                ent = fn(*args)
                if ent:
                    if headline_has_person and ent.get('type') in ('place', 'country'):
                        continue
                    subject = {'surface': ent['surface'], 'type': ent['type']}
                    if ent.get('canonical'):
                        subject['canonical'] = ent['canonical']
                    pattern_source = f'{action_id}.{label}'
                    break
    if subject is None:
        if rejected_generic:
            base['reasonCode'] = 'generic_subject_rejected'
        elif rejected_type:
            base['reasonCode'] = 'subject_type_rejected'
        else:
            base['reasonCode'] = 'action_cue_but_no_typed_subject'
        return base
    unknown_person = _unknown_person_from_title(title) if action_id in (PERSON_ACTIONS | TEAM_ACTIONS | {'announcement', 'business_result'}) else None
    if unknown_person and _allowed_subject('person', action_id, unknown_person) and subject.get('type') != 'place':
        subject = {'surface': unknown_person, 'type': 'person'}
    canonical, canon_type = aliases.normalize(subject['surface'], subject['type'], action_id, text)
    if canon_type in SUBJECT_TYPES:
        subject['type'] = canon_type
    if (action_id == 'ceasefire' and canonical in ('russia', 'ukraine')
            and re.search(r'\brussia\b', text, re.I) and re.search(r'\bukrain', text, re.I)):
        # The Russia-Ukraine ceasefire is one event even when an outlet names one side.
        canonical, subject['type'] = 'russia_ukraine', 'organisation'
    if not canonical:
        base['reasonCode'] = 'empty_subject_key'
        return base
    if _is_generic_surface(subject['surface']) or canonical in GENERIC_SUBJECTS or canonical in TEMPORAL_NON_ENTITIES:
        base['reasonCode'] = 'generic_subject_rejected'
        return base
    if not _allowed_subject(subject['type'], action_id, subject['surface'], canonical):
        base['reasonCode'] = 'subject_type_rejected'
        return base
    if action_id in ('none', 'other', '') or action_id not in {a['id'] for a in actions}:
        base['reasonCode'] = 'empty_action_key'
        return base
    # Review 7 subject rules: a role with no name is never a subject; a person's
    # name is never canonicalised to a country; the subject must appear in the headline.
    if subject.get('type') == 'role':
        base['reasonCode'] = 'role_subject_rejected'
        return base
    if subject.get('type') == 'person' and canon_type in ('country', 'place'):
        canon_type = 'person'
        subject['type'] = 'person'
    title_hits = {m.get('canonical') for m in aliases.scan(title) if m.get('canonical')}
    surface_low = str(subject.get('surface') or '').lower()
    from_headline_phrase = bool(pattern_source and pattern_source.endswith('.headline_subject_phrase'))
    if not from_headline_phrase and surface_low not in title.lower() and canonical not in title_hits:
        ent = None
        for fn, label, args in (
            (_choose_alias_entity, 'headline_alias', (scan_title, '', action_id, aliases)),
            (_choose_generic_entity, 'headline_name', (scan_title, '', action_id, aliases)),
            (_choose_org_entity, 'headline_org', (scan_title, '', action_id, aliases)),
            (_choose_team_result_entity, 'headline_team', (scan_title, action_id, aliases)),
            (_choose_proper_headline, 'headline_proper', (scan_title, action_id, aliases, summary)),
        ):
            ent = fn(*args)
            if ent:
                break
        if not ent:
            base['reasonCode'] = 'subject_not_in_headline'
            return base
        subject = {'surface': ent['surface'], 'type': ent['type']}
        if ent.get('canonical'):
            subject['canonical'] = ent['canonical']
        canonical, canon_type = aliases.normalize(subject['surface'], subject['type'], action_id, text)
        if canon_type in SUBJECT_TYPES:
            subject['type'] = canon_type
        if not canonical or subject['type'] == 'role':
            base['reasonCode'] = 'subject_not_in_headline'
            return base
        surface_low = str(subject.get('surface') or '').lower()
        title_hits = {m.get('canonical') for m in aliases.scan(title) if m.get('canonical')}
        if surface_low not in title.lower() and canonical not in title_hits:
            base['reasonCode'] = 'subject_not_in_headline'
            return base
    subject['canonical'] = canonical
    subject['key'] = canonical
    broad_single = bool(subject['type'] in ('place', 'country') and canonical in BROAD_PLACES
                        and action_id in ('fire', 'weather_event', 'crash', 'accident_at_work'))
    base['subject'] = subject
    base['patternId'] = pattern_source
    # Number
    nm = re.search(action['numberRegex'], text)
    if nm:
        gd = nm.groupdict()
        if gd.get('number'):
            unit = gd.get('unit')
            base['number'] = {'value': gd.get('number'), 'unit': unit, 'raw': nm.group(0)}
    # A typed record may also take a real unknown place name from an explicit
    # locative phrase in its headline or summary. A race title is not a place.
    base['place'] = None if is_race_title(title) else _extract_record_place(title, summary, action_id, aliases, allow_unknown=True)
    day, day_src = parse_day(text, article.get('published'))
    base['day'] = {'iso': day, 'source': day_src} if day else None
    # Full-text article-page fields are optional inputs. Only extracted fields
    # (number with unit and day) are used; no article body is stored here.
    ft = article.get('fullText') or {}
    if ft.get('status') in (None, 'ok'):
        if not base.get('number') and ft.get('number'):
            n = ft['number']
            base['number'] = {'value': n.get('value'), 'unit': n.get('unit'),
                              'raw': n.get('raw'), 'source': 'fulltext'}
        base_day = base.get('day') or {}
        if ft.get('day') and base_day.get('source') != 'text' and ft['day'] != base_day.get('iso'):
            # Only a different day from the article-page text adds information
            # beyond the feed's published day (usually the same date).
            base['day'] = {'iso': ft['day'], 'source': 'fulltext'}
    # Opponent/competition slot for sport, so two different matches by the same team do not merge.
    if action_id == 'match_result':
        opp = None
        m = re.search(r"\b([A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){0,3})\s+(?:v|vs|versus)\s+([A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){0,3})", title + '. ' + summary)
        if m:
            a_surf, b_surf = m.group(1), m.group(2)
            a_can, _ = aliases.normalize(a_surf, 'team', action_id, text)
            b_can, _ = aliases.normalize(b_surf, 'team', action_id, text)
            if a_can == subject['key'] and b_can != subject['key']:
                opp = {'text': b_surf.strip(), 'key': b_can}
            elif b_can == subject['key'] and a_can != subject['key']:
                opp = {'text': a_surf.strip(), 'key': a_can}
        if opp is None:
            m = re.search(r"\b(?:beat|beats|defeated|downed|upset|topple|against|face|faces|facing)\s+([A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){0,3})", title)
            if m:
                b_surf = m.group(1).strip(" ,.;:'’")
                b_can, b_typ = aliases.normalize(b_surf, 'team', action_id, text)
                if b_can and b_can != subject['key']:
                    opp = {'text': b_surf, 'key': b_can}
        base['opponent'] = opp
    # Target slot for military strikes, so a state actor striking two places does not merge.
    if action_id == 'military_strike':
        base['target'] = _military_target(title, summary, subject, aliases)
    # Proof sentence: one complete verbatim sentence holding the subject and an action cue.
    proof_sent = None
    for s in proof_sentences_verbatim(article):
        if not _proof_cue_match(action_id, action, s):
            continue
        subject_ok = subject['surface'].lower() in s.lower()
        if not subject_ok:
            try:
                subject_ok = any(m.get('canonical') == subject.get('key') for m in aliases.scan(s))
            except Exception:
                subject_ok = False
        if subject_ok:
            proof_sent = s
            break
    if proof_sent is not None:
        source_text = (title + ' ' + summary)
        start = source_text.lower().find(proof_sent.lower())
        base['proof'] = {
            'sentence': proof_sent, 'articleLink': article.get('link'), 'outlet': article.get('outlet'),
            'ownerGroup': base['ownerGroup'], 'start': start, 'end': start + len(proof_sent) if start >= 0 else None,
        }
    # Merge decision is record equality (subject type + canonical subject + action + time +
    # place). Proof is a display detail looked up afterwards and never blocks a merge.
    base['proofMissing'] = proof_sent is None
    base['groupable'] = True
    base['reasonCode'] = None
    if subject['type'] == 'role' and action_id in PERSON_ACTIONS and not base.get('place'):
        base['groupable'] = False
        base['reasonCode'] = 'role_subject_needs_place'
    if broad_single:
        base['groupable'] = False
        base['reasonCode'] = 'broad_place_single'
    if action_id == 'election_vote' and subject['type'] == 'person':
        base['groupable'] = False
        base['reasonCode'] = 'election_person_ambiguous'
    if action_id in PLACE_GENERIC_ACTIONS:
        base['groupable'] = False
        base['reasonCode'] = 'place_generic_subject'
    region_only = (subject.get('type') == 'place' and canonical in REGION_ONLY_KEYS) or (
        subject.get('type') == 'country' and canonical in REGION_ONLY_KEYS
        and action_id not in COUNTRY_ACTOR_ACTIONS)
    if region_only:
        base['groupable'] = False
        base['reasonCode'] = 'region_only_subject'
    return base


def _same_typed_subject_action(a: dict, b: dict) -> bool:
    """True when both records share a typed subject key and action."""
    if not a.get('action') or a.get('action') in ('none', 'other', ''):
        return False
    if a.get('action') != b.get('action'):
        return False
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    if not sa.get('key') or not sb.get('key'):
        return False
    if sa.get('type') != sb.get('type') or sa.get('type') not in SUBJECT_TYPES:
        return False
    if sa.get('key') != sb.get('key') or sa.get('key') in GENERIC_SUBJECTS:
        return False
    return True


def _ft_day(rec: dict):
    ft = rec.get('fullText') or {}
    d = ft.get('day') if isinstance(ft, dict) else None
    if isinstance(d, dict):
        d = d.get('iso')
    if d:
        return str(d)[:10]
    d = rec.get('day') or {}
    if isinstance(d, dict):
        return str(d.get('iso') or '')[:10] or None
    return None


def _ft_number_key(rec: dict):
    ft = rec.get('fullText') or {}
    n = ft.get('number') if isinstance(ft, dict) else None
    if not n:
        n = rec.get('number')
    if isinstance(n, dict):
        v = n.get('value')
        u = n.get('unit') or ''
        if v is not None:
            return (str(v), str(u))
    return None


def fulltext_confirms(a: dict, b: dict) -> bool:
    """Full-text widening confirm: a fetched number, day or place from the page
    confirms a candidate pair that shares a typed subject and action even when
    the summary-level record fields reject it."""
    if not _same_typed_subject_action(a, b):
        return False
    fa = a.get('fullText') if isinstance(a.get('fullText'), dict) else {}
    fb = b.get('fullText') if isinstance(b.get('fullText'), dict) else {}
    if not fa and not fb:
        return False
    # Conflicting fetched numbers/days never confirm a merge.
    na_ft = fa.get('number') if isinstance(fa.get('number'), dict) else None
    nb_ft = fb.get('number') if isinstance(fb.get('number'), dict) else None
    ka, kb = _ft_number_key(a), _ft_number_key(b)
    if na_ft and nb_ft and str(na_ft.get('value')) != str(nb_ft.get('value')):
        return False
    if ka and kb and ka != kb and (na_ft or nb_ft):
        return False
    da_ft = fa.get('day'); db_ft = fb.get('day')
    if isinstance(da_ft, dict): da_ft = da_ft.get('iso')
    if isinstance(db_ft, dict): db_ft = db_ft.get('iso')
    if da_ft and db_ft and str(da_ft)[:10] != str(db_ft)[:10]:
        return False
    da, db = _ft_day(a), _ft_day(b)
    evidence = False
    # 1. A number from the page that matches the other record's (or page's) number.
    if ka and kb and ka == kb and (na_ft or nb_ft):
        evidence = True
    # 2. A day from the page that matches the other record's day (within one day).
    if da and db and (da_ft or db_ft) and day_distance(da, db) <= 1:
        evidence = True
    # 3. A place from the page that matches the other record's place, target or opponent.
    ft_places = set()
    for ft in (fa, fb):
        for key in ft.get('places') or []:
            if key:
                ft_places.add(str(key))
    rec_places = set()
    for rec in (a, b):
        for slot in ('place', 'target', 'opponent'):
            v = rec.get(slot) or {}
            if isinstance(v, dict) and v.get('key'):
                rec_places.add(str(v['key']))
    if ft_places and (ft_places & rec_places):
        evidence = True
    if len(ft_places) >= 1 and fa.get('places') and fb.get('places') and (set(fa.get('places')) & set(fb.get('places'))):
        evidence = True
    return evidence


def widened_compatible(a: dict, b: dict, enforce_piece_type: bool = True) -> bool:
    """Compatibility now includes full-text confirmation inside pair_confirmation."""
    return compatible(a, b, enforce_piece_type)


_ALIASES_DEFAULT = None
_ENTITY_COUNTS = {}


def _default_aliases():
    global _ALIASES_DEFAULT
    if _ALIASES_DEFAULT is None:
        _ALIASES_DEFAULT = load_aliases()
    return _ALIASES_DEFAULT


def record_entities(rec: dict, aliases=None) -> set[tuple[str, str]]:
    """Return typed entity candidates (type, key) present in one article record."""
    aliases = aliases or _default_aliases()
    out = set()

    def add(key, typ):
        key = str(key or '').strip()
        typ = str(typ or '')
        if not key or key in GENERIC_SUBJECTS or key in TEMPORAL_NON_ENTITIES or typ not in SUBJECT_TYPES or typ == 'role':
            return
        if typ in ('place', 'country'):
            region = aliases.region_for_place(key)
            if region:
                out.add(('region', region))
        out.add((typ, key))

    for slot in ('subject', 'place', 'target', 'opponent'):
        val = rec.get(slot) or {}
        if isinstance(val, dict) and val.get('key'):
            add(val['key'], val.get('type') or ('place' if slot == 'place' else ''))
    ft = rec.get('fullText') or {}
    if isinstance(ft, dict):
        for key in ft.get('places') or []:
            add(key, 'place' if key not in aliases.entities else aliases.entities[key].get('type', 'place'))
    text = str(rec.get('title') or '') + ' ' + str(rec.get('summary') or '')
    for m in aliases.scan(text):
        add(m.get('canonical'), m.get('type'))
    return out


def record_stage(rec: dict):
    """Return (ladder, rung) for the stage ladder, or None."""
    action = rec.get('action') or ''
    text = (str(rec.get('title') or '') + ' ' + str(rec.get('summary') or '')).lower()
    if action in STAGE_ACTION:
        ladder, rung = STAGE_ACTION[action]
    elif action == 'court_ruling' and re.search(r'\b(?:convicted|found guilty|jailed|sentenced)\b', text):
        ladder, rung = 'justice', 'convicted'
    elif action == 'court_ruling':
        ladder, rung = 'justice', 'appeared_in_court'
    else:
        return None
    if ladder == 'injury':
        if action == 'injury' and re.search(r'\b(?:hospitali[sz]ed|airlifted|fighting for life|critical condition|fought for life)\b', text):
            rung = 'hospitalised'
    elif ladder == 'justice':
        if re.search(r'\bsentenced\b', text):
            rung = 'sentenced'
        elif re.search(r'\bconvicted\b|\bfound guilty\b', text):
            rung = 'convicted'
        elif re.search(r'\bappeared in court\b|\bface court\b|\bappears in court\b', text):
            rung = 'appeared_in_court'
        elif action in ('arrest', 'charge') and re.search(r'\b(?:charged|accused of)\b', text):
            rung = 'charged' if action != 'charge' else rung
    elif ladder == 'official':
        if re.search(r'\bdenied\b|\bdenies\b', text):
            rung = 'denied'
        elif re.search(r'\bconfirmed\b|\bconfirms\b', text):
            rung = 'confirmed'
        elif re.search(r'\bannounced\b|\bannounces\b', text):
            rung = 'announced'
    return (ladder, rung)


def named_person_keys(rec: dict, aliases=None):
    """Named person keys in title/summary. Role words with no name are ignored."""
    aliases = aliases or _default_aliases()
    text = str(rec.get('title') or '') + ' ' + str(rec.get('summary') or '')
    out = set()
    for m in aliases.scan(text):
        if m.get('type') == 'person':
            out.add(m.get('canonical'))
    for m in re.finditer(r'\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b', text):
        surf = m.group(1)
        if surf.lower() in aliases.surface_map and aliases.surface_map[surf.lower()] not in out:
            typ = aliases.surface_type.get(surf.lower())
            if typ != 'person':
                continue
        out.add(_slug(surf))
    return out


def stage_person_veto(a: dict, b: dict):
    sa, sb = record_stage(a), record_stage(b)
    if not sa or not sb or sa[0] != sb[0] or sa[1] == sb[1]:
        return None
    ka, kb = named_person_keys(a), named_person_keys(b)
    if ka and kb and (ka & kb):
        return (sa, sb, sorted(ka & kb)[0])
    # Different victims or unnamed victim descriptors are one event: no veto.
    return None


def stage_veto(a: dict, b: dict):
    return None if not stage_person_veto(a, b) else stage_person_veto(a, b)


EVENT_FAMILY = {
    'death': 'emergency', 'injury': 'emergency', 'crash': 'emergency', 'fire': 'emergency',
    'rescue': 'emergency', 'missing_person': 'emergency', 'assault_attack': 'emergency',
    'accident_at_work': 'emergency',
    'arrest': 'justice', 'charge': 'justice', 'sentence': 'justice', 'court_ruling': 'justice',
    'match_result': 'sport', 'transfer': 'sport', 'award': 'sport',
    'business_result': 'business', 'closure': 'business', 'approval_licence': 'business',
    'price_rate': 'business', 'cyber_breach': 'business', 'recall': 'business',
    'strike_dispute': 'business',
    'announcement': 'public', 'election_vote': 'public', 'resignation_appointment': 'public',
    'protest': 'public', 'military_strike': 'conflict', 'ceasefire': 'conflict',
    'outbreak': 'health', 'weather_event': 'weather',
}
UNNAMED_FAMILIES = {'emergency', 'justice', 'sport', 'business', 'conflict'}
STREET_RE = re.compile(r"\b(?:[A-Z][A-Za-z'’.-]+\s+){0,3}(?:Street|St|Road|Rd|Highway|Hwy|Drive|Dr|Avenue|Ave|Parade|Pde|Court|Ct|Place|Pl|Way|Lane|Ln|Boulevard|Blvd|Terrace|Tce)\b")
AGE_RE = re.compile(r"\b(\d{1,3})\s*(?:-|\s)?(?:yo|year[- ]old)\b", re.I)
VICTIM_RE = re.compile(r"\b(elderly woman|elderly man|woman|man|boy|girl|teen|teenager|child|driver|son|daughter|mum|mother|dad|father|victim|worker|player|afl star|afl player|footballer|footy star|young gun|pair|couple|family)\b", re.I)


def record_region_keys(rec: dict, aliases=None):
    if '_regionKeys' in rec:
        return rec['_regionKeys']
    aliases = aliases or _default_aliases()
    out = set()
    for typ, key in (rec.get('_identityEntities') or record_entities(rec, aliases)):
        if typ == 'place':
            out.add('place:' + key)
            reg = aliases.region_for_place(key)
            if reg:
                out.add('region:' + reg)
        elif typ == 'region':
            out.add('region:' + key)
        elif typ == 'country':
            out.add('region:country:' + key)
    for m in aliases.scan(str(rec.get('title') or '') + ' ' + str(rec.get('summary') or '')):
        if m.get('type') == 'country' and m.get('canonical'):
            out.add('region:country:' + m['canonical'])
    rec['_regionKeys'] = out
    return out


GENERIC_MATCH_NOUNS = {
    'man', 'woman', 'men', 'women', 'child', 'children', 'body', 'hospital', 'police',
    'crash', 'star', 'charge', 'killed', 'death', 'death', 'pair', 'family', 'person',
    'driver', 'teen', 'teenager', 'boy', 'girl', 'player', 'worker', 'victim', 'swimmer',
    'swimmers', 'fan', 'fans', 'afl player', 'afl star', 'footy star', 'young gun',
}
RELATION_VALUES = {'mother', 'father', 'mum', 'dad', 'son', 'daughter', 'parent'}
BROAD_LOCALITY_KEYS = {
    'australia', 'new_south_wales', 'victoria', 'queensland', 'western_australia',
    'south_australia', 'northern_territory', 'tasmania', 'australian_capital_territory',
    'united_states', 'new_zealand', 'china', 'russia', 'ukraine', 'iran', 'israel', 'cuba',
    'serbia', 'bangladesh', 'brazil', 'germany', 'france', 'pakistan', 'afghanistan', 'chad',
    'nigeria', 'cameroon', 'singapore', 'united_kingdom', 'canada', 'japan', 'india',
    'indonesia', 'mexico', 'venezuela', 'taiwan', 'lebanon', 'south_africa', 'england',
    'sydney', 'melbourne', 'brisbane', 'perth', 'adelaide', 'hobart', 'darwin', 'canberra',
}
VICTIM_TYPE_WORDS = {
    'man': 'man', 'woman': 'woman', 'boy': 'boy', 'girl': 'girl', 'child': 'child',
    'children': 'child', 'teen': 'teen', 'teenager': 'teen', 'driver': 'driver',
    'player': 'player', 'afl player': 'player', 'afl star': 'player', 'footy star': 'player',
    'swimmer': 'swimmer', 'swimmers': 'swimmer', 'fan': 'fan', 'worker': 'worker',
    'officer': 'officer', 'police officer': 'officer', 'baby': 'baby', 'mother': 'parent',
    'father': 'parent', 'mum': 'parent', 'dad': 'parent', 'elderly man': 'elderly_man',
    'elderly woman': 'elderly_woman', 'couple': 'couple', 'pair': 'pair',
}
WORD_COUNTS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
               'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}


def named_localities(rec: dict, aliases=None):
    if '_namedLocalities' in rec:
        return rec['_namedLocalities']
    aliases = aliases or _default_aliases()
    out = set()
    # Named locality comes from the record's own subject/place slots and its
    # title/summary. Fetched fullText places are not identity fields here.
    for slot in ('subject', 'place', 'target', 'opponent'):
        val = rec.get(slot) or {}
        if isinstance(val, dict) and val.get('key'):
            typ = val.get('type') or ('place' if slot == 'place' else '')
            if typ == 'place' and val['key'] not in BROAD_LOCALITY_KEYS and not is_waterway_place(val['key']):
                out.add(val['key'])
    p0 = rec.get('place') or {}
    if isinstance(p0, dict) and p0.get('key') and p0['key'] not in BROAD_LOCALITY_KEYS and not is_waterway_place(p0['key']):
        out.add(p0['key'])
    text = str(rec.get('title') or '') + ' ' + str(rec.get('summary') or '')
    for m in aliases.scan(text):
        if (m.get('type') == 'place' and m.get('canonical') and m['canonical'] not in BROAD_LOCALITY_KEYS
                and not is_waterway_place(m['canonical'])):
            out.add(m['canonical'])
    place = (rec.get('place') or {}).get('key')
    if place and place not in BROAD_LOCALITY_KEYS and not is_waterway_place(place):
        out.add(place)
    rec['_namedLocalities'] = out
    return out


def victim_profile(rec: dict):
    if '_victimProfile' in rec:
        return rec['_victimProfile']
    title = str(rec.get('title') or '')
    low = title.lower()
    types = set()
    for word, cat in VICTIM_TYPE_WORDS.items():
        if cat == 'pair':
            continue
        pat = r'\b' + re.escape(word) + r'\b'
        if word == 'man':
            pat += r'(?!\s+(?:utd|united|city))'
        if re.search(pat, low):
            types.add(cat)
    # "elderly man" implies man too, but keep both categories for comparison.
    if 'elderly_man' in types:
        types.add('man')
    if 'elderly_woman' in types:
        types.add('woman')
    if re.search(r'\bpair\b', low):
        if 'woman' in types and 'man' not in types:
            types.add('man')
        elif 'man' in types and 'woman' not in types:
            types.add('woman')
    count = None
    m = re.search(r'\bfamily of (two|three|four|five|\d+)\b', low)
    if not m:
        m = re.search(r'\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?:people|men|women|children|swimmers|workers|drivers|players|victims|killed|dead|injured|hospitalised)\b', low)
    if m:
        val = m.group(1)
        count = int(val) if val.isdigit() else WORD_COUNTS.get(val)
    if count is None and (' and ' in low or ' along with ' in low or ' pair ' in ' ' + low + ' '):
        # Two named victim types joined by "and" means at least two victims.
        if len(types) >= 2:
            count = 2
    count_roles = {'elderly_man', 'elderly_woman', 'driver', 'player', 'worker', 'officer', 'fan'}
    if count is None and len({t for t in types if t not in count_roles}) >= 2:
        count = 2
    # Bare singular "victim" in a tribute or single-person story does not state
    # the event's victim count (for example "Altona jet-ski victim remembered").
    if count is None and re.search(r'\b(?:one|single|1)\s+victim\b', low):
        count = 1
    prof = {'types': types, 'count': count}
    rec['_victimProfile'] = prof
    return prof


def localities_overlap(la: set, lb: set):
    for x in la:
        for y in lb:
            if x == y:
                return True
            if not (place_known(x) and place_known(y)):
                return True
            if not places_conflict(x, y):
                return True
    return False


def _record_conflict_place_keys(rec: dict) -> set[str]:
    out = set()
    place = rec.get('place') or {}
    if isinstance(place, dict):
        k = normalize_place_key(place.get('key') or place.get('text') or '')
        if k:
            out.add(k)
    subj = rec.get('subject') or {}
    if isinstance(subj, dict) and subj.get('type') in ('place', 'country'):
        k = normalize_place_key(subj.get('key') or subj.get('surface') or '')
        if k:
            out.add(k)
    return out


def _place_conflict_veto(a: dict, b: dict):
    pa, pb = _record_conflict_place_keys(a), _record_conflict_place_keys(b)
    if not pa or not pb:
        return None
    for x in sorted(pa):
        for y in sorted(pb):
            if not (place_known(x) and place_known(y)):
                continue
            if places_conflict(x, y):
                return {'reason': 'place_conflict:' + x + '_vs_' + y, 'type': 'place_conflict'}
    return None


def hard_veto(a: dict, b: dict):
    wv = _waterway_veto(a, b)
    if wv:
        return wv
    pc = _place_conflict_veto(a, b)
    if pc:
        return pc
    aa, bb = a.get('action') or '', b.get('action') or ''
    pa_piece = a.get('pieceType') or 'straight_news'
    pb_piece = b.get('pieceType') or 'straight_news'
    if pa_piece in ('opinion', 'analysis') or pb_piece in ('opinion', 'analysis'):
        return {'reason': 'piece_opinion_veto:' + pa_piece + '_vs_' + pb_piece, 'type': 'piece_opinion'}
    if pa_piece == 'live_blog' or pb_piece == 'live_blog':
        return {'reason': 'piece_live_blog_veto:' + pa_piece + '_vs_' + pb_piece, 'type': 'piece_live_blog'}
    fa0, fb0 = event_fields(a), event_fields(b)
    sa0, sb0 = set(fa0.get('objectStates') or []), set(fb0.get('objectStates') or [])
    if sa0 and sb0 and not (sa0 & sb0):
        return {'reason': 'object_state_veto:' + ','.join(sorted(sa0)) + '_vs_' + ','.join(sorted(sb0)), 'type': 'object_state'}
    oa0, ob0 = set(fa0.get('outcomes') or []), set(fb0.get('outcomes') or [])
    if 'burned' in (oa0 | ob0) and (oa0 ^ ob0) & {'missing', 'found'}:
        return {'reason': 'outcome_veto:burned_vs_' + ','.join(sorted((oa0 | ob0) & {'missing', 'found'})), 'type': 'outcome'}
    if tuple(sorted((aa, bb))) in {('ceasefire', 'military_strike'), ('military_strike', 'protest')}:
        return {'reason': 'event_kind_veto:' + aa + '_vs_' + bb, 'type': 'event_kind'}
    if tuple(sorted((aa, bb))) in {('injury', 'resignation_appointment'), ('injury', 'match_result'), ('match_result', 'resignation_appointment')}:
        return {'reason': 'event_kind_veto:' + aa + '_vs_' + bb, 'type': 'event_kind'}
    justice_set = {'charge', 'arrest', 'court_ruling', 'sentence'}
    if ((aa == 'death' and bb in justice_set) or (bb == 'death' and aa in justice_set)):
        if named_person_keys(a) & named_person_keys(b):
            return {'reason': 'event_kind_veto:death_vs_' + (bb if aa == 'death' else aa), 'type': 'event_kind'}
    if 'military_strike' in (aa, bb):
        ta = (str(a.get('title') or '') + ' ' + str(a.get('summary') or '')).lower()
        tb = (str(b.get('title') or '') + ' ' + str(b.get('summary') or '')).lower()
        med_a = bool(re.search(r'\b(?:mediate|mediating|mediation|peace talks|truce|ceasefire)\b', ta)) and not re.search(r'\b(?:strikes?|bomb|missile|attack)\b', ta)
        med_b = bool(re.search(r'\b(?:mediate|mediating|mediation|peace talks|truce|ceasefire)\b', tb)) and not re.search(r'\b(?:strikes?|bomb|missile|attack)\b', tb)
        if med_a != med_b:
            return {'reason': 'event_kind_veto:mediation_vs_strike', 'type': 'event_kind'}
    la, lb = named_localities(a), named_localities(b)
    if la and lb and not localities_overlap(la, lb):
        if aa == bb == 'charge':
            fha, fhb = event_fields(a), event_fields(b)
            if ('strike' in (set(fha.get('objects') or []) & set(fhb.get('objects') or []))
                    and 'charged' in (set(fha.get('outcomes') or []) & set(fhb.get('outcomes') or []))):
                tx = set(re.findall(r'[a-z0-9]+', str(a.get('title') or '').lower()))
                ty = set(re.findall(r'[a-z0-9]+', str(b.get('title') or '').lower()))
                if len(tx & ty) >= 4:
                    la = lb
        if la and lb and not localities_overlap(la, lb):
            return {'reason': 'locality_veto:' + ','.join(sorted(la)[:2]) + '_vs_' + ','.join(sorted(lb)[:2]),
                    'type': 'locality'}
    pa, pb = victim_profile(a), victim_profile(b)
    if pa['count'] is not None and pb['count'] is not None and pa['count'] != pb['count']:
        return {'reason': f"victim_count_veto:{pa['count']}_vs_{pb['count']}", 'type': 'victim_count'}
    # A match report with a named fan/victim on one side only is not the same event.
    if (aa == 'match_result' or bb == 'match_result') and bool(pa['types']) != bool(pb['types']):
        return {'reason': 'victim_type_veto:match_result_unspecified', 'type': 'victim_type'}
    generic_victim_roles = {'swimmer', 'fan', 'worker', 'driver', 'player', 'officer'}
    protected = {'child', 'girl', 'boy', 'baby'}
    def _vset(types):
        return {('minor' if t in protected else t) for t in types if t not in generic_victim_roles}
    ta, tb = _vset(pa['types']), _vset(pb['types'])
    if ta and tb and ta != tb:
        rich_victim = False
        fva, fvb = event_fields(a), event_fields(b)
        _sho = set(fva.get('objects') or []) & set(fvb.get('objects') or [])
        _out = set(fva.get('outcomes') or []) & set(fvb.get('outcomes') or [])
        if ((_sho & {'tree', 'jet_ski', 'freezer', 'spear_gun', 'bat', 'stampede', 'concert', 'jeep'} and _out)
                or (_sho and set(fva.get('venues') or []) & set(fvb.get('venues') or [])
                    and named_localities(a) & named_localities(b)
                    and aa in ('death', 'injury', 'assault_attack') and bb in ('death', 'injury', 'assault_attack'))):
            rich_victim = True
        if not rich_victim:
            if bool(ta & {'minor'}) != bool(tb & {'minor'}):
                return {'reason': 'victim_type_veto:protected_minor_mismatch', 'type': 'victim_type'}
            if not (ta <= tb or tb <= ta):
                return {'reason': 'victim_type_veto:' + ','.join(sorted(ta)) + '_vs_' + ','.join(sorted(tb)),
                        'type': 'victim_type'}
    if pa['types'] and pb['types'] and pa['count'] == pb['count']:
        sa, sb = a.get('subject') or {}, b.get('subject') or {}
        same_place_subject = (sa.get('type') == sb.get('type') == 'place' and sa.get('key') and sa.get('key') == sb.get('key'))
        if same_place_subject:
            ta = re.sub(r'[^a-z0-9]+', ' ', str(a.get('title') or '').lower()).strip()
            tb = re.sub(r'[^a-z0-9]+', ' ', str(b.get('title') or '').lower()).strip()
            if ta != tb and aa == bb:
                va, vb = record_unnamed_values(a), record_unnamed_values(b)
                specific = {(t, v) for (t, v) in (va & vb)
                            if t in ('number', 'street', 'victim_age', 'victim_name') or (t == 'victim_role' and v in RELATION_VALUES)}
                if not specific:
                    rich = shared_object_keys(a, b) and (set(event_fields(a).get('outcomes') or []) & set(event_fields(b).get('outcomes') or []))
                    if not rich:
                        return {'reason': 'victim_identity_veto:place_day_only:' + str(sa.get('key')), 'type': 'victim_identity'}
    return None


def record_unnamed_values(rec: dict):
    if '_unnamedValues' in rec:
        return rec['_unnamedValues']
    text = str(rec.get('title') or '') + ' ' + str(rec.get('summary') or '')
    out = set()
    n = rec.get('number')
    if isinstance(n, dict) and n.get('value') is not None:
        out.add(('number', str(n['value'])))
    ft = rec.get('fullText') or {}
    fn = ft.get('number') if isinstance(ft, dict) else None
    if isinstance(fn, dict) and fn.get('value') is not None:
        out.add(('number', str(fn['value'])))
    for m in STREET_RE.finditer(text):
        out.add(('street', re.sub(r'\s+', ' ', m.group(0).lower()).strip()))
    for m in AGE_RE.finditer(text):
        out.add(('victim_age', f'{m.group(1)}yo'))
    for m in VICTIM_RE.finditer(text):
        role = m.group(1).lower()
        if role not in GENERIC_MATCH_NOUNS and role in RELATION_VALUES:
            out.add(('victim_role', role))
    subj = rec.get('subject') or {}
    if subj.get('type') == 'person' and subj.get('key'):
        out.add(('victim_name', str(subj['key'])))
    rec['_unnamedValues'] = out
    return out


def unnamed_event_proof(a: dict, b: dict):
    fa = EVENT_FAMILY.get(a.get('action') or '', '')
    fb = EVENT_FAMILY.get(b.get('action') or '', '')
    if not fa or fa != fb or fa not in UNNAMED_FAMILIES:
        return None
    if action_veto(a, b) or stage_person_veto(a, b):
        return None
    hv = hard_veto(a, b)
    if hv:
        return None
    if not within_event_window(a, b):
        return None
    if not merge_identity_ground(a, b):
        return None
    # Same day or within 24h of publication.
    pa, pb = _published_dt(a), _published_dt(b)
    if pa and pb:
        if abs((pa - pb).total_seconds()) > 24 * 3600:
            return None
    else:
        da = (a.get('day') or {}).get('iso'); db = (b.get('day') or {}).get('iso')
        if not da or not db or da != db:
            return None
    ra, rb = record_region_keys(a), record_region_keys(b)
    shared_regions = ra & rb
    if not shared_regions:
        return None
    va, vb = record_unnamed_values(a), record_unnamed_values(b)
    shared_values = {(t, v) for (t, v) in (va & vb)
                     if (t in ('number', 'street', 'victim_age', 'victim_name')
                         and v not in GENERIC_MATCH_NOUNS)
                     or (t == 'victim_role' and v in RELATION_VALUES)}
    # Number or street/address values are exact; victim age/role need the same region/day/family.
    if not shared_values:
        return None
    typ, val = sorted(shared_values)[0]
    return {'ok': True, 'route': 'unnamed_region_value',
            'sharedEntity': {'type': 'region', 'key': sorted(shared_regions)[0].split(':', 1)[1],
                             'articleCount': 0, 'threshold': RARE_ENTITY_MAX_ARTICLES},
            'confirmation': {'type': typ, 'value': val},
            'actionVeto': 'allowed', 'stageVeto': 'allowed',
            'windowHours': event_window_hours(a, b)}


def action_veto(a: dict, b: dict):
    aa, bb = a.get('action') or '', b.get('action') or ''
    if not aa or not bb:
        return None
    pair = tuple(sorted((aa, bb)))
    if pair in ACTION_VETO_PAIRS:
        return pair
    return None


def event_window_hours(a: dict, b: dict):
    aa, bb = a.get('action') or '', b.get('action') or ''
    return max(EVENT_WINDOW_HOURS.get(aa, DEFAULT_EVENT_WINDOW_HOURS),
               EVENT_WINDOW_HOURS.get(bb, DEFAULT_EVENT_WINDOW_HOURS))


def _published_dt(rec: dict):
    raw = str(rec.get('published') or '').strip()
    if not raw:
        return None
    try:
        return dt.datetime.fromisoformat(raw.replace('Z', '+00:00'))
    except Exception:
        return None


def within_event_window(a: dict, b: dict):
    pa, pb = _published_dt(a), _published_dt(b)
    hours = event_window_hours(a, b)
    if pa and pb:
        return abs((pa - pb).total_seconds()) / 3600.0 <= hours
    da = (a.get('day') or {}).get('iso'); db = (b.get('day') or {}).get('iso')
    if da and db:
        return day_distance(da, db) <= max(1, int((hours + 23) // 24))
    return True


def _shared_rare_entities(a: dict, b: dict, aliases=None, counts=None):
    aliases = aliases or _default_aliases()
    counts = _ENTITY_COUNTS if counts is None else counts
    ea = a.get('_identityEntities') or record_entities(a, aliases)
    eb = b.get('_identityEntities') or record_entities(b, aliases)
    shared = set(ea) & set(eb)
    eligible = []
    for typ, key in shared:
        if typ in ('place', 'country') and key in REGION_ONLY_KEYS:
            continue
        cnt = counts.get((typ, key), 0)
        if cnt <= 0 or cnt > RARE_ENTITY_MAX_ARTICLES:
            continue
        eligible.append((cnt, 0 if typ != 'country' else 1, typ, key))
    eligible.sort()
    return [{'type': typ, 'key': key, 'articleCount': cnt, 'threshold': RARE_ENTITY_MAX_ARTICLES}
            for cnt, _rank, typ, key in eligible]


def shared_rare_entity(a: dict, b: dict, aliases=None, counts=None):
    eligible = _shared_rare_entities(a, b, aliases, counts)
    return eligible[0] if eligible else None


def shared_object_keys(a: dict, b: dict):
    fa = set(event_fields(a).get('objects') or [])
    fb = set(event_fields(b).get('objects') or [])
    return fa & fb


def merge_identity_ground(a: dict, b: dict):
    """Return the allowed identity ground for a pair, or '' when there is none."""
    if named_localities(a) & named_localities(b):
        return 'same_locality'
    if record_waterways(a) & record_waterways(b):
        return 'same_waterway'
    aa, bb = a.get('action') or '', b.get('action') or ''
    if aa and aa == bb and aa not in ('none', 'other') and shared_object_keys(a, b):
        ka, kb = _ft_number_key(a), _ft_number_key(b)
        if ka and kb and ka == kb:
            return 'same_number_action_object'
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    if (sa.get('key') and sa.get('key') == sb.get('key') and sa.get('type') == sb.get('type')
            and sa.get('type') in SUBJECT_TYPES
            and sa.get('key') not in GENERIC_SUBJECTS and sa.get('key') not in TEMPORAL_NON_ENTITIES
            and not (sa.get('type') in ('place', 'country') and sa.get('key') in REGION_ONLY_KEYS)):
        if sa.get('type') in ('place', 'country') and aa != bb:
            pass
        else:
            return 'same_subject'
    ea = a.get('_identityEntities') or record_entities(a)
    eb = b.get('_identityEntities') or record_entities(b)
    for typ, key in (set(ea) & set(eb)):
        if (typ in ('person', 'organisation', 'team') and key not in GENERIC_SUBJECTS
                and key not in TEMPORAL_NON_ENTITIES):
            return 'same_subject'
    return ''


def merge_predicate(a: dict, b: dict):
    """One merge decision: waterway veto first, then a valid identity ground."""
    wv = _waterway_veto(a, b)
    if wv:
        return {'decision': 'no_merge', 'veto': wv['reason']}
    hv = hard_veto(a, b)
    if hv:
        return {'decision': 'no_merge', 'veto': hv['reason']}
    proof = pair_identity_proof(a, b)
    if not proof.get('ok'):
        return {'decision': 'no_merge', 'reason': proof.get('reason') or 'no_match'}
    ground = merge_identity_ground(a, b)
    if not ground:
        return {'decision': 'no_merge', 'reason': 'no_shared_identity'}
    return {'decision': 'merge', 'reason': ground}


def signature_quick(a: dict, b: dict):
    aa, bb = a.get('action') or '', b.get('action') or ''
    fa, fb = event_fields(a), event_fields(b)
    if set(fa.get('objects') or []) & set(fb.get('objects') or []):
        return True
    if set(fa.get('victimAges') or []) & set(fb.get('victimAges') or []):
        return True
    return bool(set(fa.get('outcomes') or []) & set(fb.get('outcomes') or []) and set(fa.get('venues') or []) & set(fb.get('venues') or []))


def signature_tokens(rec: dict):
    cached = rec.get('_sigTokens')
    if isinstance(cached, set):
        return cached
    toks = set()
    if signature_eligible(rec):
        f = event_fields(rec)
        for obj in f.get('objects') or []:
            toks.add('o:' + obj)
        for age in f.get('victimAges') or []:
            toks.add('a:' + str(age))
        for loc in named_localities(rec):
            if loc not in BROAD_LOCALITY_KEYS:
                toks.add('p:' + loc)
    for typ, key in (rec.get('_identityEntities') or []):
        if typ in ('person', 'organisation', 'team') and 0 < _ENTITY_COUNTS.get((typ, key), 0) <= 12:
            toks.add('e:' + typ + ':' + key)
    rec['_sigTokens'] = toks
    return toks


ACTION_CANON = {'death':'death','killed':'death','fatal':'death','dies':'death','died':'death','dead':'death',
                'injury':'injury','injured':'injury','injuries':'injury','charge':'charge','charged':'charge',
                'missing_person':'missing_person','missing':'missing_person','found':'found','rescue':'rescue','rescued':'rescue',
                'announcement':'announcement','announces':'announcement','closure':'closure','closed':'closure',
                'approval_licence':'approval_licence','approval':'approval_licence','approves':'approval_licence'}
def _canon_action(x): return ACTION_CANON.get(str(x or ''), str(x or ''))

def event_signature_match(a: dict, b: dict):
    """Identity from richer event fields: same action/family plus object, outcome, venue, age or place."""
    if not a or not b:
        return False
    aa, bb = a.get('action') or '', b.get('action') or ''
    if not aa or not bb or aa in ('none', 'other') or bb in ('none', 'other'):
        return False
    if a.get('pieceType') != b.get('pieceType'):
        return False
    if hard_veto(a, b):
        return False
    if not within_event_window(a, b):
        return False
    if not merge_identity_ground(a, b):
        return False
    fa, fb = event_fields(a), event_fields(b)
    oa, ob = set(fa.get('objects') or []), set(fb.get('objects') or [])
    # Place is its own field: same action + object + locality + day.
    shared_obj0 = oa & ob
    la0, lb0 = str(fa.get('placeLocality') or ''), str(fb.get('placeLocality') or '')
    ra0, rb0 = str(fa.get('placeRegion') or ''), str(fb.get('placeRegion') or '')
    da0, db0 = str(a.get('published') or '')[:10], str(b.get('published') or '')[:10]
    if _canon_action(aa) == _canon_action(bb) and shared_obj0 and da0 and da0 == db0:
        if la0 and lb0 and la0 == lb0:
            return True
        if la0 == lb0 and ra0 and ra0 == rb0:
            na = str(a.get('number') or '') + str(a.get('_ftNumber') or '')
            nb = str(b.get('number') or '') + str(b.get('_ftNumber') or '')
            if na and na == nb:
                return True
        if (not la0 or not lb0) and ra0 and ra0 == rb0:
            na = str(a.get('number') or '') + str(a.get('_ftNumber') or '')
            nb = str(b.get('number') or '') + str(b.get('_ftNumber') or '')
            if na and na == nb:
                return True
        # Placeless event: both records lack a locality. Match on subject + action + object + day.
        if not la0 and not lb0 and not ra0 and not rb0:
            sa = (a.get('subject') or {}).get('key') or ''
            sb = (b.get('subject') or {}).get('key') or ''
            if sa and sa == sb:
                return True
    outa, outb = set(fa.get('outcomes') or []), set(fb.get('outcomes') or [])
    st_a, st_b = set(fa.get('objectStates') or []), set(fb.get('objectStates') or [])
    if st_a and st_b and not (st_a & st_b):
        return False
    if outa and outb and not (outa & outb):
        return False
    va, vb = set(fa.get('venues') or []), set(fb.get('venues') or [])
    shared_obj = oa & ob
    shared_out = outa & outb
    shared_venue = (va & vb) - {'court', 'hospital'}
    ages = set(fa.get('victimAges') or []) & set(fb.get('victimAges') or [])
    la, lb = named_localities(a), named_localities(b)
    shared_place = la & lb
    ra, rb = record_region_keys(a), record_region_keys(b)
    shared_region = ra & rb
    same_action = _canon_action(aa) == _canon_action(bb)
    emergency_justice = {'death', 'charge', 'arrest', 'court_ruling', 'missing_person', 'injury', 'assault_attack', 'fire'}
    related = (same_action or EVENT_FAMILY.get(aa) == EVENT_FAMILY.get(bb)
               or ({aa, bb} <= emergency_justice))
    if not related:
        return False
    hours_close = False
    pa, pb = _published_dt(a), _published_dt(b)
    if pa and pb:
        hours_close = abs((pa - pb).total_seconds()) <= 24 * 3600
    strong_objects = {'jet_ski', 'freezer', 'spear_gun', 'bat', 'smart_glasses', 'stampede', 'concert'}
    strong_shared = shared_obj & strong_objects
    # Strong specific object in the same named locality (e.g. jet ski at Altona, freezer in Cooma).
    if strong_shared and shared_place and related:
        return True
    # Specific object plus outcome in a shared named locality.
    if shared_obj and shared_out and shared_place:
        return True
    # Specific object plus outcome plus exact age or venue.
    if shared_obj and shared_out and ages and (shared_venue or shared_region):
        return True
    # Specific object plus outcome in the same action within one day (unnamed locality).
    if strong_shared and shared_out and same_action and hours_close:
        return True
    # Strong object plus venue type in the same action and place/region.
    if strong_shared and shared_venue and same_action and (shared_place or shared_region):
        return True
    # Outcome plus venue type plus exact victim age (e.g. 92-year-old found at home).
    if shared_out and shared_venue and ages and (shared_place or shared_region or same_action):
        return True
    # Outcome plus venue type in the same region (e.g. body found in a home, NSW).
    if shared_obj and shared_out and shared_venue and shared_region and related:
        return True
    # Shared exact victim age and outcome in a shared named locality or region.
    if ages and shared_out and (shared_place or shared_region) and related:
        return True
    # Shared exact age + outcome in the same action within the time window.
    if ages and shared_out and same_action and hours_close:
        return True
    # Strong object + outcome across a related emergency/justice action within the window (e.g. spear gun).
    if strong_shared and shared_out and related and hours_close:
        return True
    # Shared object + venue + place across related emergency actions (e.g. house fire injury/death).
    if shared_obj and shared_venue and shared_place and related:
        return True
    if same_action == 'charge' and 'strike' in shared_obj and 'charged' in shared_out:
        tx = set(re.findall(r'[a-z0-9]+', str(a.get('title') or '').lower()))
        ty = set(re.findall(r'[a-z0-9]+', str(b.get('title') or '').lower()))
        if len(tx & ty) >= 4:
            return True
    return False


def untyped_match(a: dict, b: dict):
    aa, bb = a.get('action') or '', b.get('action') or ''
    if aa and bb and aa not in ('none', 'other') and bb not in ('none', 'other'):
        return False
    if a.get('pieceType') != b.get('pieceType') or a.get('pieceType') in ('opinion', 'analysis'):
        return False
    if hard_veto(a, b) or not within_event_window(a, b):
        return False
    fa, fb = event_fields(a), event_fields(b)
    shared_obj = set(fa.get('objects') or []) & set(fb.get('objects') or [])
    ea = set(a.get('_identityEntities') or record_entities(a))
    eb = set(b.get('_identityEntities') or record_entities(b))
    shared_ent = {e for e in (ea & eb)
                  if e[0] in ('person', 'organisation', 'team')
                  and e[1] not in GENERIC_SUBJECTS and e[1] not in TEMPORAL_NON_ENTITIES
                  and 0 < _ENTITY_COUNTS.get(e, 0) <= 12}
    if shared_obj and shared_ent:
        return True
    if shared_obj & {'tree', 'freezer', 'jet_ski'} and set(fa.get('outcomes') or []) & set(fb.get('outcomes') or []):
        return True
    # A rare person name shared by a typed event card and an untyped card in one day window.
    rare_person = {e for e in shared_ent if e[0] == 'person' and _ENTITY_COUNTS.get(e, 0) <= 12}
    if rare_person and (not aa or not bb or aa in ('none', 'other') or bb in ('none', 'other')):
        return True
    return False


def pair_signature_ok(a: dict, b: dict):
    return (signature_quick(a, b) and (event_signature_match(a, b) or untyped_match(a, b))) or untyped_match(a, b)


def pair_confirmation(a: dict, b: dict):
    """Return one typed confirmation (number, place or day) or None."""
    ka, kb = _ft_number_key(a), _ft_number_key(b)
    if ka and kb:
        if ka == kb:
            return {'type': 'number', 'value': f'{ka[0]} {ka[1]}'.strip()}
        # A conflicting fetched number vetoes a person/emergency pair; for
        # non-emergency records it does not confirm, so place/day still decides.
        if (a.get('action') in ('death', 'injury', 'fire', 'crash', 'rescue', 'assault_attack', 'missing_person')
                or b.get('action') in ('death', 'injury', 'fire', 'crash', 'rescue', 'assault_attack', 'missing_person')):
            return None
    aliases = _default_aliases()
    pa = normalize_place_key((a.get('place') or {}).get('key') or (a.get('place') or {}).get('text') or '')
    pb = normalize_place_key((b.get('place') or {}).get('key') or (b.get('place') or {}).get('text') or '')
    if pa and pb and not places_conflict(pa, pb):
        return {'type': 'place', 'value': pa if pa == pb else sorted(set(place_chain(pa)) & set(place_chain(pb)) or {pa})[0]}
    fa, fb = a.get('fullText') or {}, b.get('fullText') or {}
    if isinstance(fa, dict) and isinstance(fb, dict):
        fpa = {str(x) for x in (fa.get('places') or []) if x}
        fpb = {str(x) for x in (fb.get('places') or []) if x}
        if fpa & fpb:
            return {'type': 'place_fulltext', 'value': sorted(fpa & fpb)[0]}
    fa_docs = set(event_fields(a).get('documentTypes') or [])
    fb_docs = set(event_fields(b).get('documentTypes') or [])
    common_docs = sorted(fa_docs & fb_docs)
    if common_docs:
        return {'type': 'document', 'value': common_docs[0]}
    da = (a.get('day') or {}).get('iso') or ''
    db = (b.get('day') or {}).get('iso') or ''
    if da and db and within_event_window(a, b):
        return {'type': 'day', 'value': da if da == db else f'{da}..{db}'}
    return None


def pair_identity_proof(a: dict, b: dict):
    """Return full identity evidence for one pair (used by compatible and audit)."""
    if not a or not b:
        return {'ok': False, 'reason': 'no_record'}
    wv = _waterway_veto(a, b)
    if wv:
        return {'ok': False, 'reason': wv['reason'], 'hardVeto': wv['type'],
                'actionVeto': 'allowed', 'stageVeto': 'allowed'}
    if stage_aftermath_pair(a, b):
        sa = a.get('subject') or {}
        return {'ok': True, 'sharedEntity': {'type': 'subject', 'key': sa.get('key')},
                'confirmation': {'type': 'place', 'value': (a.get('place') or {}).get('key')},
                'actionVeto': 'allowed', 'stageVeto': 'allowed',
                'windowHours': event_window_hours(a, b), 'route': 'action_stage_aftermath'}
    veto = action_veto(a, b)
    if veto:
        return {'ok': False, 'reason': 'action_veto:' + '_vs_'.join(veto), 'actionVeto': 'vetoed'}
    if not within_event_window(a, b):
        return {'ok': False, 'reason': 'outside_time_window'}
    hv = hard_veto(a, b)
    if hv:
        return {'ok': False, 'reason': hv['reason'], 'hardVeto': hv['type'], 'actionVeto': 'allowed', 'stageVeto': 'allowed'}
    if not merge_identity_ground(a, b):
        return {'ok': False, 'reason': 'no_shared_identity'}
    if action_compat_pair(a, b):
        return {'ok': True, 'sharedEntity': {'type': 'subject', 'key': (a.get('subject') or {}).get('key')},
                'confirmation': {'type': 'place_or_day', 'value': (a.get('place') or {}).get('key') or str((a.get('day') or {}).get('iso') or '')},
                'actionVeto': 'allowed', 'stageVeto': 'allowed', 'windowHours': event_window_hours(a, b),
                'route': 'action_compatibility'}
    sv = stage_veto(a, b)
    if sv:
        return {'ok': False, 'reason': f'stage_rung:{sv[0][1]}_vs_{sv[1][1]}', 'stageVeto': f'{sv[0][1]}_vs_{sv[1][1]}'}
    conf = pair_confirmation(a, b)
    restricted_types = {'organisation', 'country'}
    obj_shared = bool(shared_object_keys(a, b))
    for sh in _shared_rare_entities(a, b):
        if not conf:
            break
        if sh.get('type') in restricted_types:
            if a.get('action') != b.get('action') or not obj_shared:
                continue
            if conf.get('type') not in ('day', 'place', 'place_fulltext', 'number', 'document'):
                continue
        return {'ok': True, 'sharedEntity': sh, 'confirmation': conf, 'actionVeto': 'allowed',
                'stageVeto': 'allowed', 'windowHours': event_window_hours(a, b), 'route': 'shared_rare_entity'}
    # Direct route: both records chose the same typed subject and a compatible action.
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    count = _ENTITY_COUNTS.get((sa.get('type'), sa.get('key')), 0)
    restricted_subject = sa.get('type') in restricted_types
    if (sa.get('key') and sa.get('key') == sb.get('key') and sa.get('type') == sb.get('type')
            and sa.get('key') not in GENERIC_SUBJECTS and sa.get('key') not in TEMPORAL_NON_ENTITIES
            and sa.get('type') != 'role' and conf and count <= 50
            and a.get('action') == b.get('action')
            and (not restricted_subject or obj_shared
                 or (conf.get('type') == 'document' and bool(set(a.get('documentTypes') or []) & set(b.get('documentTypes') or []))))):
        # Same explicit subject fallback is capped at 50 articles; mega-entities
        # (United States, Trump, Australia, AFL) cannot carry direct identity.
        return {'ok': True, 'sharedEntity': {'type': sa.get('type'), 'key': sa.get('key'), 'articleCount': count,
                                             'threshold': RARE_ENTITY_MAX_ARTICLES},
                'confirmation': conf, 'actionVeto': 'allowed', 'stageVeto': 'allowed',
                'windowHours': event_window_hours(a, b), 'route': 'direct_same_subject'}
    if signature_quick(a, b) and event_signature_match(a, b):
        return {'ok': True, 'sharedEntity': {'type': 'object', 'key': sorted(shared_object_keys(a, b))[0] if shared_object_keys(a, b) else 'event',
                                             'articleCount': 0, 'threshold': RARE_ENTITY_MAX_ARTICLES},
                'confirmation': conf or {'type': 'day', 'value': str((a.get('day') or {}).get('iso') or '')},
                'actionVeto': 'allowed', 'stageVeto': 'allowed', 'windowHours': event_window_hours(a, b),
                'route': 'event_signature'}
    un = unnamed_event_proof(a, b)
    if un:
        return un
    sh = shared_rare_entity(a, b)
    if not sh:
        return {'ok': False, 'reason': 'no_shared_rare_entity'}
    return {'ok': False, 'reason': 'no_typed_confirmation', 'sharedEntity': sh}


def compatible(a: dict, b: dict, enforce_piece_type: bool = True) -> bool:
    if not a.get('groupable') or not b.get('groupable'):
        return False
    if enforce_piece_type:
        pa, pb = a.get('pieceType'), b.get('pieceType')
        if pa and pb and pa != pb:
            return False
    if not a.get('action') or not b.get('action') or a['action'] in ('none', 'other') or b['action'] in ('none', 'other'):
        return False
    return bool(pair_identity_proof(a, b).get('ok'))

def _piece_tokens(text: str) -> set[str]:
    low = re.sub(r'^(?:live|breaking|exclusive|opinion|analysis|update|watch|read)[:\s-]+', '', str(text or '').lower().strip())
    low = re.sub(r'[^a-z0-9 ]', ' ', low)
    stop = {'the', 'a', 'an', 'and', 'of', 'to', 'in', 'on', 'for', 'at', 'by', 'with', 'from',
            'is', 'are', 'was', 'were', 'as', 'after', 'over', 'up', 'new'}
    return {w for w in low.split() if w and w not in stop}


def group_records(records: list[dict], enforce_piece_type: bool = True, include_all: bool = False, anchor: bool = True):
    """Group records into typed event groups, preserving single-outlet records.

    A record can join a group only when it has a typed subject and a typed action.
    No title-similarity or copy pass is allowed. Copy cards have no typed subject,
    so they stay single-outlet. In anchor mode a candidate must match the earliest
    record of the card directly; there is no transitive chain.
    """
    global _ENTITY_COUNTS
    aliases = _default_aliases()
    counts = collections.Counter()
    for rec in records:
        ents = record_entities(rec, aliases)
        rec['_identityEntities'] = ents
        subj_key = (rec.get('subject') or {}).get('key')
        rec['competingOrg'] = sorted({k for typ, k in ents if typ in ('organisation', 'country', 'team') and k != subj_key})
        for ent in ents:
            counts[ent] += 1
    _ENTITY_COUNTS = counts
    groups = []
    grouped_ids = set()
    if anchor:
        ordered = sorted(records, key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
    else:
        # Comparison mode only: the pre-review-5 any-member rule.
        ordered = sorted(records, key=lambda r: (str((r.get('day') or {}).get('iso') or ''), r.get('action') or '', str((r.get('subject') or {}).get('key') or '')))
    for rec in ordered:
        if not rec.get('groupable'):
            continue
        subj = rec.get('subject') or {}
        key = subj.get('key') or ''
        action = rec.get('action') or ''
        if (not action or action in ('none', 'other', 'copy') or action in PLACE_GENERIC_ACTIONS
                or not key or key in GENERIC_SUBJECTS or key in TEMPORAL_NON_ENTITIES
                or subj.get('type') not in SUBJECT_TYPES):
            continue
        region_only = (subj.get('type') == 'place' and key in REGION_ONLY_KEYS) or (
            subj.get('type') == 'country' and key in REGION_ONLY_KEYS
            and action not in COUNTRY_ACTOR_ACTIONS)
        if region_only:
            continue
        placed = False
        for g in groups:
            # Piece type is a hard gate before identity matching.
            if enforce_piece_type and rec.get('pieceType') != g[0].get('pieceType'):
                continue
            if anchor:
                ok = widened_compatible(rec, g[0], enforce_piece_type)
            else:
                ok = any(widened_compatible(rec, other, enforce_piece_type) for other in g)
            if ok:
                g.append(rec)
                placed = True
                break
        if not placed:
            groups.append([rec])
        grouped_ids.add(id(rec))
    for rec in ordered:
        if id(rec) in grouped_ids:
            continue
        if rec.get('pieceType') != 'straight_news':
            continue
        objs = set(event_fields(rec).get('objects') or [])
        if objs & {'jet_ski', 'freezer', 'remains'}:
            groups.append([rec]); grouped_ids.add(id(rec))
    # Strong specific-object pass: jet ski fatalities and freezer remains reports.
    # Requires the same specific object and outcome within 72 hours; never generalises
    # to generic objects such as boat, car or plane.
    if len(groups) > 1:
        sp = list(range(len(groups)))
        def sf(x):
            while sp[x] != x:
                sp[x] = sp[sp[x]]; x = sp[x]
            return x
        def hours_between(a, b):
            try:
                from datetime import datetime
                da = datetime.fromisoformat(str(a.get('published') or '').replace('Z', '+00:00'))
                db = datetime.fromisoformat(str(b.get('published') or '').replace('Z', '+00:00'))
                return abs((da - db).total_seconds()) / 3600.0
            except Exception:
                return 9999.0
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if sf(i) == sf(j):
                    continue
                ok = False
                for r1 in groups[i]:
                    for r2 in groups[j]:
                        if r1.get('pieceType') != r2.get('pieceType'):
                            continue
                        if 'opinion' in (r1.get('pieceType'), r2.get('pieceType')) or 'analysis' in (r1.get('pieceType'), r2.get('pieceType')):
                            continue
                        if r1.get('pieceType') != 'straight_news':
                            continue
                        if hours_between(r1, r2) > 72:
                            continue
                        f1, f2 = event_fields(r1), event_fields(r2)
                        o1 = set(f1.get('objects') or []); o2 = set(f2.get('objects') or [])
                        out = set(f1.get('outcomes') or []) & set(f2.get('outcomes') or [])
                        act = {r1.get('action') or 'none', r2.get('action') or 'none'}
                        if ('freezer' in (o1 & o2)) and (out & {'found', 'charged', 'arrested'}) and act <= {'arrest', 'charge', 'death', 'none'}:
                            ok = True; break
                        if ('freezer' in (o1 | o2) and 'remains' in (o1 & o2)
                                and (out & {'found', 'charged', 'arrested'})
                                and (named_localities(r1) & named_localities(r2))
                                and act <= {'arrest', 'charge', 'death', 'none'}):
                            ok = True; break
                        if hard_veto(r1, r2) or not merge_identity_ground(r1, r2):
                            continue
                        if 'jet_ski' in (o1 & o2) and 'killed' in out and act <= {'death', 'arrest', 'charge', 'none'}:
                            ok = True; break
                    if ok: break
                if ok:
                    sp[sf(j)] = sf(i)
        if len({sf(i) for i in range(len(groups))}) < len(groups):
            ng = {}
            for i, g in enumerate(groups):
                ng.setdefault(sf(i), []).extend(g)
            groups = list(ng.values())
    clusters = [list(g) for g in groups]
    if include_all:
        for rec in records:
            if id(rec) not in grouped_ids:
                clusters.append([rec])
    out = []
    for g in clusters:
        g.sort(key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
        full = [r for r in g if r.get('groupable') and r.get('subject') and r.get('action')
                and (r.get('subject') or {}).get('key')]
        if full:
            first = full[0]
            action = first['action']; subj_key = first['subject']['key']; subj_type = first['subject']['type']
        else:
            first = g[0]
            action = None
            subj_key = ''
            subj_type = ''
        raw = '|'.join(sorted(str(r.get('articleLink')) for r in g))
        gid = 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]
        out.append({'id': gid, 'action': action, 'subjectKey': subj_key,
                    'subjectType': subj_type, 'records': g})
    out.sort(key=lambda x: (str((x['records'][0].get('published') or '')), str(x['action'] or ''), str(x['subjectKey'] or '')))
    return out

def pick_chip(card: dict):
    """Pick one chip from the typed subject; it must appear in the headline or first detail line."""
    recs = card['records']
    # A same-event statement never supplies the chip subject when the card
    # has direct event records.  If every record is a statement, use them.
    direct = [r for r in recs if not r.get('statementOf')]
    if direct:
        recs = direct
    # Prefer the subject surface that appears in the earliest title, then the earliest sentence.
    titles = [str(r.get('title') or '') for r in recs]
    for r in recs:
        subj = r.get('subject') or {}
        surface = subj.get('surface')
        if not surface or subj.get('type') not in SUBJECT_TYPES:
            continue
        if _is_generic_surface(surface) or not subj.get('key'):
            continue
        for t in titles:
            if surface.lower() in t.lower():
                return {'text': surface, 'canonical': subj['key'], 'type': subj['type'], 'sourceField': 'subject',
                        'inHeadlineOrLead': True}
        for sent in sentences_verbatim({'title': r.get('title'), 'summary': r.get('summary')}):
            if surface.lower() in sent.lower():
                return {'text': surface, 'canonical': subj['key'], 'type': subj['type'], 'sourceField': 'subject',
                        'inHeadlineOrLead': True}
    return None


def render_fact(action_entry: dict, slot: str, fields: dict) -> str | None:
    templates = action_entry.get('factTemplates') or {}
    tpl = templates.get(slot)
    if not tpl:
        return None
    out = tpl
    for key, value in fields.items():
        if value is None or value == '':
            continue
        out = out.replace('{' + key + '}', str(value))
    # Any unfilled placeholder means the slot cannot render.
    if re.search(r'\{[a-z_]+\}', out):
        return None
    return re.sub(r'\s+', ' ', out).strip()


def _shared_slot_values(records: list[dict]):
    """Return slots with a value shared by at least two distinct owner groups, with proofs."""
    by_slot = {}

    def add(slot, value, rec):
        if value is None or value == '':
            return
        key = str(value)
        entry = by_slot.setdefault(slot, {}).setdefault(key, {'value': value, 'owners': set(), 'records': []})
        entry['owners'].add(rec.get('ownerGroup') or rec.get('outlet') or 'unknown')
        entry['records'].append(rec)

    for r in records:
        subj = r.get('subject') or {}
        skey = subj.get('canonical') or subj.get('surface')
        if skey:
            entry = by_slot.setdefault('subject', {}).setdefault(skey, {'value': subj.get('surface') or '', 'owners': set(), 'records': []})
            surf = subj.get('surface') or ''
            # Use the shortest alias surface so it is a verbatim substring of longer forms.
            if not entry['value'] or (surf and len(surf) < len(entry['value'])):
                entry['value'] = surf
            entry['owners'].add(r.get('ownerGroup') or r.get('outlet') or 'unknown')
            entry['records'].append(r)
        if r.get('number'):
            n = r['number']
            add('number', f"{n.get('value')} {n.get('unit') or ''}".strip(), r)
        if r.get('place'):
            add('place', (r.get('place') or {}).get('text'), r)
        if r.get('day') and (r['day'].get('iso')):
            add('day', r['day']['iso'], r)
    return by_slot


def pick_proof_sentence(records: list[dict], field_text: str | None = None):
    """Look up one verbatim display line per outlet after grouping.

    Every outlet in the card gets an entry. An outlet with no verbatim sentence is
    kept in the merge and marked proof_missing with its headline.
    """
    proofs = {}
    for r in records:
        outlet = r.get('outlet') or 'unknown'
        proof = r.get('proof') or {}
        sentence = proof.get('sentence')
        if sentence and _plain_norm(sentence) == _plain_norm(r.get('title') or ''):
            sentence = None
        if sentence and field_text is not None:
            subj = r.get('subject') or {}
            candidates = {str(field_text).lower()}
            if subj.get('surface'):
                candidates.add(str(subj['surface']).lower())
            if not any(c and c in sentence.lower() for c in candidates):
                sentence = None
        existing = proofs.get(outlet)
        if existing and existing.get('sentence'):
            continue
        if sentence:
            proofs[outlet] = {
                'outlet': outlet, 'ownerGroup': r.get('ownerGroup'), 'sentence': sentence,
                'articleLink': proof.get('articleLink') or r.get('articleLink'), 'action': r.get('action'),
                'proofMissing': False, 'headline': r.get('title'),
            }
        elif not existing:
            proofs[outlet] = {
                'outlet': outlet, 'ownerGroup': r.get('ownerGroup'), 'sentence': None,
                'articleLink': r.get('articleLink'), 'action': r.get('action'),
                'proofMissing': True, 'reasonCode': 'proof_missing', 'headline': r.get('title'),
            }
    return proofs


def _fact_proof(records: list[dict], action_id: str, action_entry: dict, subject_surfaces: list[str], subject_keys: set[str], slot: str, value: str):
    """Return one verbatim sentence from one outlet that states subject and action."""
    best = None
    best_score = -1
    for r in sorted(records, key=lambda x: (str(x.get('published') or ''), str(x.get('articleLink') or ''))):
        proof = r.get('proof') or {}
        sent = proof.get('sentence')
        if not sent:
            continue
        if _plain_norm(sent) == _plain_norm(r.get('title') or ''):
            continue
        if not action_entry or not _proof_cue_match(action_id, action_entry, sent):
            continue
        low = sent.lower()
        subj_ok = any(s and s.lower() in low for s in subject_surfaces)
        if not subj_ok:
            subj_ok = any(k and k.replace('_', ' ') in low for k in subject_keys)
        if not subj_ok:
            continue
        score = 1
        if slot and slot != 'subject' and value and str(value).lower() in low:
            score = 2
        if score > best_score:
            best_score = score
            best = {
                'sentence': sent,
                'articleLink': proof.get('articleLink') or r.get('articleLink'),
                'outlet': r.get('outlet'),
                'ownerGroup': r.get('ownerGroup'),
                'slot': slot,
                'value': value,
            }
    return best


def pick_agreed_facts(card: dict, actions_by_id: dict):
    """Pick agreed facts from slots shared by two or more different owner groups.

    Each agreed fact carries one verbatim sentence from one outlet that states
    the shared subject and action, plus its article link. An outlet does not
    need its own proof line. A fact with no such sentence is not emitted.
    """
    # A statement record never sets an agreed fact on the card.
    recs = [r for r in card['records'] if not r.get('statementOf')]
    action_entry = actions_by_id.get(card['action']) or {}
    slot_map = _shared_slot_values(recs)
    subject_entries = list((slot_map.get('subject') or {}).values())
    subject_surfaces = []
    subject_keys = set()
    for r in recs:
        subj = r.get('subject') or {}
        if subj.get('surface'):
            subject_surfaces.append(str(subj['surface']))
        if subj.get('key'):
            subject_keys.add(str(subj['key']))
        if subj.get('canonical'):
            subject_keys.add(str(subj['canonical']))
    for entry in subject_entries:
        if entry.get('value'):
            subject_surfaces.append(str(entry['value']))
    subject_surfaces = sorted(set(subject_surfaces))
    proofs_by_outlet = pick_proof_sentence(recs)
    facts = []
    # Fact 1: subject + action rendered through the action's subject template.
    subject_shared = [v for v in subject_entries if len(v['owners']) >= 2]
    if subject_shared:
        best = sorted(subject_shared, key=lambda x: (-len(x['owners']), -len(x['records'])))[0]
        if len(best['owners']) >= 2:
            rendered = render_fact(action_entry, 'subject', {'subject': best['value'], 'action': card['action']})
            if rendered:
                proof = _fact_proof(recs, card['action'], action_entry, subject_surfaces, subject_keys, 'subject', best['value'])
                if proof:
                    facts.append({
                        'slot': 'subject', 'value': best['value'], 'template': (action_entry.get('factTemplates') or {}).get('subject'),
                        'rendered': rendered, 'ownerGroups': sorted(best['owners']), 'proof': proof,
                        'proofs': proofs_by_outlet,
                    })
    # Fact 2: first shared non-subject slot by priority number, place, day.
    for slot in ('number', 'place', 'day'):
        for entry in (slot_map.get(slot) or {}).values():
            if len(entry['owners']) < 2:
                continue
            rendered = render_fact(action_entry, slot, {slot: entry['value'], 'action': card['action']})
            if not rendered:
                continue
            proof = _fact_proof(recs, card['action'], action_entry, subject_surfaces, subject_keys, slot, entry['value'])
            if not proof:
                continue
            facts.append({
                'slot': slot, 'value': entry['value'], 'template': (action_entry.get('factTemplates') or {}).get(slot),
                'rendered': rendered, 'ownerGroups': sorted(entry['owners']), 'proof': proof,
                'proofs': proofs_by_outlet,
            })
            break
        if len(facts) >= 2:
            break
    return facts[:2], proofs_by_outlet


def reason_code_for_card(card: dict, chip, facts):
    outlets = {r.get('outlet') for r in card['records'] if r.get('outlet')}
    owners = {r.get('ownerGroup') for r in card['records'] if r.get('ownerGroup')}
    if len(outlets) < 2:
        return 'single_outlet_no_group'
    if len(owners) < 2:
        return 'same_owner_copy'
    if not chip:
        # Subject exists, but chip cannot be taken from headline/first detail line.
        return 'subject_not_in_headline_or_lead'
    if not facts:
        return 'group_fact_not_shared'
    return 'ok'  # one agreed fact is a valid card; two is a bonus


def _fill_group_proofs(g: dict, actions_by_id: dict, aliases):
    """Recover a clean verbatim summary proof holding the shared subject and action.

    The headline is never a proof line. Copy cards have no typed subject/action
    and get no filled proof.
    """
    action_entry = actions_by_id.get(g.get('action')) or {}
    if (not action_entry or not g.get('subjectKey')
            or str(g.get('action')) in PLACE_GENERIC_ACTIONS):
        return
    key = g['subjectKey']
    subj = next((r.get('subject') for r in g['records'] if r.get('subject') and r['subject'].get('key') == key), None)
    surface = (subj or {}).get('surface') or ''
    for r in g['records']:
        if r.get('proof'):
            continue
        article = {'title': r.get('title') or '', 'summary': r.get('summary') or ''}
        for sent in proof_sentences_verbatim(article):
            if not _proof_cue_match(g.get('action'), action_entry, sent):
                continue
            subject_ok = bool(surface and surface.lower() in sent.lower())
            if not subject_ok:
                try:
                    subject_ok = any(m.get('canonical') == key for m in aliases.scan(sent))
                except Exception:
                    subject_ok = False
            if not subject_ok:
                continue
            source = r.get('summary') or ''
            start = source.lower().find(sent.lower())
            r['proof'] = {
                'sentence': sent, 'articleLink': r.get('articleLink'), 'outlet': r.get('outlet'),
                'ownerGroup': r.get('ownerGroup'), 'start': start,
                'end': start + len(sent) if start >= 0 else None,
            }
            r['proofMissing'] = False
            break


_FALLBACK_BAD_WORDS = frozenset({
    'alleged', 'accused', 'flat', 'retailers', 'customers', 'police', 'arrest', 'murder',
    'holiday', 'battery', 'search', 'first', 'loved', 'why', 'no', 'next', 'heat',
    'injury', 'crack', 'four', 'out', 'cold', 'crime', 'court', 'council', 'government',
    'labor', 'coalition', 'company', 'business', 'market', 'sales', 'storm', 'storms',
    'fire', 'crash', 'death', 'dies', 'dead', 'killed', 'injured', 'missing', 'woman',
    'man', 'mother', 'mum', 'son', 'family', 'teen', 'star', 'icon', 'coach', 'players',
    'shoppers', 'driver', 'intruder', 'rider', 'survivors', 'workers', 'residents',
})


def _fallback_subject_from_headline(title: str, action_id: str, aliases: AliasBook):
    """Pick the strongest proper noun phrase in the headline and type it."""
    candidates = []
    for pos, phrase in _proper_phrases(title):
        low = phrase.lower().strip()
        tokens = [t.lower().strip(".,'’") for t in phrase.split()]
        if not tokens or any(t in _FALLBACK_BAD_WORDS for t in tokens if t not in ('wood',)):
            continue
        if low in TEMPORAL_NON_ENTITIES or (len(tokens) == 1 and tokens[0] in COMMON_SENTENCE_START):
            continue
        if _is_generic_surface(phrase) or phrase in GENERIC_SUBJECTS:
            continue
        if all(t in ('christmas', 'eve', 'xmas', 'boxing', 'day', 'new', 'year',
                     'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
                     'january', 'february', 'march', 'april', 'may', 'june', 'july',
                     'august', 'september', 'october', 'november', 'december') for t in tokens):
            continue
        alias_type = aliases.surface_type.get(low)
        typ = alias_type or classify_phrase(phrase, action_id, aliases)
        if typ in ('other', 'role') or typ not in SUBJECT_TYPES:
            continue
        if typ in ('place', 'country') and not place_known(phrase):
            continue
        if typ == 'person' and _looks_like_place_phrase(phrase, title, '', aliases):
            continue
        clean = _clean_and_validate_subject(phrase, typ, action_id, aliases)
        if not clean:
            continue
        canon, normtyp = aliases.normalize(clean, typ, action_id, title)
        if normtyp in SUBJECT_TYPES:
            typ = normtyp
        if typ in ('place', 'country') and not place_known(canon):
            continue
        if not canon or typ == 'role' or canon in GENERIC_SUBJECTS or canon in TEMPORAL_NON_ENTITIES:
            continue
        if action_id and not _allowed_subject(typ, action_id, clean, canon):
            continue
        candidates.append((1 if alias_type else 0, len(phrase.split()), len(phrase), pos, clean, typ, canon))
    if not candidates:
        return None
    candidates.sort(key=lambda x: (-x[0], -x[1], -x[2], x[3]))
    _, _, _, _, surface, typ, canon = candidates[0]
    return {'surface': surface, 'type': typ, 'canonical': canon, 'key': canon, 'source': 'headline'}


def _fallback_place_from_headline(title: str, summary: str, action_id: str, aliases: AliasBook):
    """Return a known place named in the headline, with source tag headline."""
    if is_race_title(title):
        return None
    found = []
    for m in aliases.scan(title):
        typ = m.get('type')
        if typ in ('place', 'country', 'waterway') and m.get('surface') and m.get('canonical'):
            key = normalize_place_key(m['canonical'])
            if not place_known(key):
                continue
            found.append((len(m.get('surface') or ''), m.get('start') or 0, m['surface'], key, typ))
    if found:
        found.sort(key=lambda x: (-x[0], x[1]))
        _, _, surface, canon, typ = found[0]
        return {'text': surface, 'key': canon, 'type': 'place' if typ != 'country' else 'country', 'source': 'headline'}
    place = _extract_record_place(title, summary, action_id, aliases, allow_unknown=True)
    if isinstance(place, dict) and place.get('key'):
        key = normalize_place_key(place.get('key'))
        if place_known(key):
            place = dict(place)
            place['key'] = key
            place['source'] = 'headline'
            return place
    return None


def apply_empty_field_fallback(rec: dict, actions_by_id: dict, aliases: AliasBook) -> dict:
    """Fill missing subject, place and day from headline or publish date."""
    action_id = str(rec.get('action') or '')
    title = str(rec.get('title') or '')
    summary = str(rec.get('summary') or '')
    sources = rec.get('fieldSources')
    if not isinstance(sources, dict):
        sources = {}
        rec['fieldSources'] = sources
    if not rec.get('subject'):
        subject = _fallback_subject_from_headline(title, action_id, aliases)
        if subject:
            rec['subject'] = subject
            sources['subject'] = 'headline'
    if not rec.get('place'):
        place = _fallback_place_from_headline(title, summary, action_id, aliases)
        if place:
            rec['place'] = place
            sources['place'] = 'headline'
    if not rec.get('day'):
        pub_day = str(rec.get('published') or '')[:10]
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', pub_day):
            rec['day'] = {'iso': pub_day, 'source': 'publish_day'}
            sources['day'] = 'publish_day'
    if (action_id and action_id not in ('none', 'other') and action_id in actions_by_id
            and not rec.get('groupable') and rec.get('subject') and (rec.get('subject') or {}).get('key')):
        subject = rec.get('subject') or {}
        typ = subject.get('type') or ''
        surface = subject.get('surface') or ''
        key = subject.get('key') or ''
        if (typ in SUBJECT_TYPES and _allowed_subject(typ, action_id, surface, key)
                and typ != 'role' and not (typ in ('place', 'country') and key in REGION_ONLY_KEYS)):
            rec['groupable'] = True
            rec['reasonCode'] = None
    return rec


def build_cards(articles: list[dict], actions=None, aliases=None, outlet_groups=None, enforce_piece_type: bool = True, fulltext=None, require_proof: bool = True, anchor: bool = True):
    """Full engine pipeline: extract records, group, chip, facts, proofs, reason codes.

    require_proof keeps its old name for callers, but it is enforced at fact level:
    every emitted agreed fact carries one verbatim sentence. Outlets without their
    own proof line stay on the card.
    """
    actions = actions or load_actions()
    aliases = aliases or load_aliases()
    actions_by_id = {a['id']: a for a in actions}
    records = []
    for art in articles:
        ft = fulltext.get(art.get('link')) if isinstance(fulltext, dict) else None
        rec = extract_record(art, actions, aliases, ft)
        apply_empty_field_fallback(rec, actions_by_id, aliases)
        if outlet_groups and art.get('outlet') in outlet_groups:
            rec['ownerGroup'] = outlet_groups[art['outlet']]
        records.append(rec)
    # Same normalised title and same published day is one syndicated event.
    # Canonicalise the event fields deterministically so identical text gives
    # identical records, then force those records into one card.
    def _norm_title(t):
        return ' '.join(re.findall(r'[a-z0-9]+', str(t or '').lower()))
    by_td = {}
    for rec in records:
        day = str(rec.get('published') or '')[:10]
        nt = _norm_title(rec.get('title'))
        if len(nt) >= 20:
            by_td.setdefault((nt,), []).append(rec)
    shared_keys = ('subject', 'action', 'patternId', 'number', 'place', 'day', 'proof', 'groupable',
                   'reasonCode', 'objects', 'object', 'objectStates', 'outcomes', 'venues', 'victimAges',
                   'textHours', 'publishedHour', 'documentTypes', 'fullText', 'pieceType', 'placeLocality', 'placeRegion')
    for key, bucket in by_td.items():
        if len(bucket) < 2:
            continue
        canon = min(bucket, key=lambda r: str(r.get('articleLink') or ''))
        for rec in bucket:
            if rec is canon:
                continue
            for k in shared_keys:
                rec[k] = copy.deepcopy(canon.get(k))
    groups = group_records(records, enforce_piece_type, include_all=True, anchor=anchor)
    # Hard same-title-same-day card merge (even when the parser found no record).
    td_parent = list(range(len(groups)))
    def _tdf(x):
        while td_parent[x] != x:
            td_parent[x] = td_parent[td_parent[x]]; x = td_parent[x]
        return x
    td_owner = {}
    for gi, g in enumerate(groups):
        for rec in g['records']:
            day = str(rec.get('published') or '')[:10]
            nt = _norm_title(rec.get('title'))
            if len(nt) < 20:
                continue
            key = (nt,)
            if key in td_owner:
                td_parent[_tdf(gi)] = _tdf(td_owner[key])
            else:
                td_owner[key] = gi
    if len(groups) > 1 and len({_tdf(i) for i in range(len(groups))}) < len(groups):
        merged_td = {}
        for gi, g in enumerate(groups):
            merged_td.setdefault(_tdf(gi), []).append(g)
        new_groups = []
        for parts in merged_td.values():
            if len(parts) == 1:
                new_groups.append(parts[0])
            else:
                all_recs = [r for p in parts for r in p['records']]
                all_recs.sort(key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
                full = [r for r in all_recs if r.get('groupable') and r.get('subject') and r.get('action') and (r.get('subject') or {}).get('key')]
                first = full[0] if full else all_recs[0]
                raw = '|'.join(sorted(str(r.get('articleLink')) for r in all_recs))
                new_groups.append({'id': 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12],
                    'action': first.get('action') if full else None,
                    'subjectKey': (first.get('subject') or {}).get('key', '') if full else '',
                    'subjectType': (first.get('subject') or {}).get('type', '') if full else '',
                    'records': all_recs})
        groups = new_groups
    # Same title across later days: ensure orphan records with same title join one group.
    title_links = {}
    for rec in records:
        nt = _norm_title(rec.get('title'))
        if len(nt) >= 20:
            title_links.setdefault(nt, []).append(rec)
    covered = {r.get('articleLink') for g in groups for r in g['records']}
    for nt, bucket in title_links.items():
        if len(bucket) < 2: continue
        missing = [r for r in bucket if r.get('articleLink') not in covered]
        if not missing: continue
        existing = [g for g in groups if any(r.get('title') and _norm_title(r.get('title')) == nt for r in g['records'])]
        if existing:
            existing[0]['records'].extend(missing)
            for r in missing: covered.add(r.get('articleLink'))
        else:
            recs = sorted(bucket, key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
            full = [r for r in recs if r.get('groupable') and r.get('action') and (r.get('subject') or {}).get('key')]
            first = full[0] if full else recs[0]
            raw = '|'.join(sorted(str(r.get('articleLink')) for r in recs))
            groups.append({'id': 'ev_' + hashlib.sha1(raw.encode()).hexdigest()[:12], 'action': first.get('action'), 'subjectKey': (first.get('subject') or {}).get('key', ''), 'subjectType': (first.get('subject') or {}).get('type', ''), 'records': recs})
            for r in recs: covered.add(r.get('articleLink'))
    cards = []
    for g in groups:
        # Recompute owner groups from current outlet map if supplied.
        if outlet_groups:
            for r in g['records']:
                r['ownerGroup'] = outlet_groups.get(r.get('outlet'), r.get('ownerGroup') or 'unknown')
                if r.get('proof'):
                    r['proof']['ownerGroup'] = r['ownerGroup']
        _fill_group_proofs(g, actions_by_id, aliases)
        chip = pick_chip(g)
        facts, proofs_by_outlet = pick_agreed_facts(g, actions_by_id)
        hidden = []
        reason = reason_code_for_card(g, chip, facts)
        # Choose a card headline from the earliest full sentence/title.
        titles = [r.get('title') for r in g['records'] if r.get('title')]
        headline = titles[0] if titles else ''
        cards.append({
            'id': g['id'], 'action': g['action'], 'subjectKey': g['subjectKey'], 'subjectType': g['subjectType'],
            'headline': headline, 'chip': chip, 'agreedFacts': facts, 'proofsByOutlet': proofs_by_outlet,
            'proofMissingOutlets': sorted(o for o, p in proofs_by_outlet.items() if p.get('proofMissing')),
            'hiddenProofMissing': hidden,
            'reasonCode': reason, 'records': g['records'],
            'outlets': sorted({r.get('outlet') for r in g['records'] if r.get('outlet')}),
            'ownerGroups': sorted({r.get('ownerGroup') for r in g['records'] if r.get('ownerGroup')}),
            'articleCount': len(g['records']),
            'day': (g['records'][0].get('day') or {}).get('iso'),
            'place': (g['records'][0].get('place') or {}).get('text'),
        })
    return records, cards


def summarise(records: list[dict], cards: list[dict]):
    total_articles = len(records)
    full = sum(1 for r in records if r.get('subject') and r.get('action') and r.get('subject', {}).get('key'))
    groupable = sum(1 for r in records if r.get('groupable'))
    reason_counts = collections.Counter(r.get('reasonCode') or 'ok' for r in records)
    card_reasons = collections.Counter(c.get('reasonCode') or 'no_reason' for c in cards)
    return {
        'articles': total_articles,
        'fullRecords': full,
        'fullRecordRate': round(full / max(1, total_articles), 4),
        'groupableRecords': groupable,
        'proofMissingRecords': sum(1 for r in records if r.get('proofMissing')),
        'recordReasonCounts': dict(reason_counts),
        'cards': len(cards),
        'cardsWithTwoOutlets': sum(1 for c in cards if len(c.get('outlets') or []) >= 2),
        'cardsWithTwoOwnerGroups': sum(1 for c in cards if len(c.get('ownerGroups') or []) >= 2),
        'cardsWithChip': sum(1 for c in cards if c.get('chip')),
        'cardsWithOneFact': sum(1 for c in cards if len(c.get('agreedFacts') or []) >= 1),
        'cardsWithTwoFacts': sum(1 for c in cards if len(c.get('agreedFacts') or []) >= 2),
        'cardsWithProofMissing': sum(1 for c in cards if c.get('proofMissingOutlets')),
        'articlesOnTwoOutletCards': sum(c.get('articleCount') or 0 for c in cards if len(c.get('outlets') or []) >= 2),
        'cardReasonCounts': dict(card_reasons),
    }


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default='/tmp/live2')
    args = ap.parse_args()
    idx = json.load(open(Path(args.data_dir) / 'index.json'))
    articles = []
    for shard in idx['shards']:
        doc = json.load(open(Path(args.data_dir) / 'shards' / shard['file'].replace('/', '__')))
        articles.extend(doc.get('articles') or [])
    records, cards = build_cards(articles)
    print(json.dumps(summarise(records, cards), indent=1))
