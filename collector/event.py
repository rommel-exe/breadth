"""Stage 2B event engine, built beside the old grouping/chip engine.

The old engine in collector/collect.py stays in place. This module reads the
closed action list in collector/actions.json and the alias tables in
collector/subject_aliases.json, extracts one typed record per article, groups
records into events, and derives chip, agreed facts, proof lines and a reason
code for every card.

No record ever groups on an empty subject, an empty action, or none/other.
"""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTIONS_PATH = ROOT / 'collector' / 'actions.json'
ALIASES_PATH = ROOT / 'collector' / 'subject_aliases.json'
ENGINE_FLAG_ENV = 'BREADTH_EVENT_ENGINE'
VALID_ENGINES = ('legacy', 'event2b')


def selected_engine() -> str:
    """Flag that chooses which engine fills data. Default is the old engine."""
    value = os.environ.get(ENGINE_FLAG_ENV, 'legacy').strip().lower()
    if value not in VALID_ENGINES:
        raise ValueError(f'{ENGINE_FLAG_ENV} must be one of {VALID_ENGINES}, got {value!r}')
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
    'announcement': {'organisation', 'person', 'role', 'team'},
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
        # Longest surfaces first for scanning.
        self.surfaces_sorted = sorted(self.surface_map, key=len, reverse=True)

    def normalize(self, surface: str, subject_type: str = '', action: str = '', text: str = ''):
        raw = str(surface or '').strip(" ,.;:'’\"“”")
        low = re.sub(r'\s+', ' ', raw.lower().replace('’', "'"))
        # Longest alias match wins when a surface contains an alias plus a modifier.
        for rule in self.context:
            rule_surfaces = {s.lower().strip() for s in rule.get('surfaces') or []}
            if low in rule_surfaces:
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
        for surface in self.surfaces_sorted:
            pat = re.compile(r'(?<![A-Za-z0-9])' + re.escape(surface).replace(r'\ ', r'\s+') + r'(?![A-Za-z0-9])', re.I)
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


def parse_day(text: str, published: str):
    low = (text or '').lower()
    pub_day = (published or '')[:10]
    year = int(pub_day[:4]) if len(pub_day) >= 4 and pub_day[:4].isdigit() else 2026
    if "new year's eve" in low or 'new years eve' in low:
        return f'{year}-12-31', 'text'
    if 'christmas day' in low:
        return f'{year}-12-25', 'text'
    if 'boxing day' in low:
        return f'{year}-12-26', 'text'
    m = re.search(r'\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\b', text or '', re.I)
    if m:
        return f'{year}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}', 'text'
    m = re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})\b', text or '', re.I)
    if m:
        return f'{year}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}', 'text'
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
    proper_name = (2 <= len(toks) <= 4 and all(t[:1].isupper() or t.isupper() for t in toks)
                   and not any(tl in ORG_SUFFIX or tl in PLACE_SUFFIX or tl in NON_NAME_WORDS for tl in
                               [t.lower().strip(".,'’") for t in toks]))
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


def _choose_alias_entity(title: str, summary: str, action: str, aliases: AliasBook):
    if action in PERSON_ACTIONS:
        preferred = ['person', 'role', 'organisation']
    elif action in TEAM_ACTIONS:
        preferred = ['team', 'country', 'person', 'organisation']
    elif action in ORG_ACTIONS:
        preferred = ['organisation', 'person', 'role', 'team']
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
        preferred = ['team', 'organisation', 'country', 'person']
    elif action in ORG_ACTIONS:
        preferred = ['organisation', 'person', 'role', 'team']
    elif action in PLACE_ACTIONS:
        preferred = ['place', 'organisation']
    else:
        preferred = ['organisation', 'person', 'team', 'place', 'country']
    for scope in (title, (summary or '')[:160]):
        phrases = _proper_phrases(scope)
        typed = []
        for pos, phrase in phrases:
            if _is_generic_surface(phrase):
                continue
            typ = classify_phrase(phrase, action, aliases)
            if typ == 'other' or typ not in SUBJECT_TYPES:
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
        if any(tl in NON_NAME_WORDS or tl in COMMON_SENTENCE_START or tl in PLACE_SUFFIX or tl in ORG_SUFFIX or tl in TEAM_NICKNAMES or tl in ROLE_WORDS for tl in lows):
            return None
        if any(tl in NUMBER_WORDS or tl in TEMPORAL_NON_ENTITIES or tl in GENERIC_SUBJECTS for tl in lows):
            return None
        if any(part in NON_NAME_WORDS or part in NUMBER_WORDS for t in toks for part in t.lower().split('-') if len(part) > 2):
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
            or re.search(r'\blive (?:blog|updates|coverage|rolling)\b|\brolling coverage\b|\bas it happened\b', head)):
        return 'live_blog'
    if (re.search(r'^(?:opinion|comment|editorial|column|view|letters?)\b', t)
            or re.search(r'\bopinion\b|\beditorial\b|\bop-ed\b|\bcomment:\s|\bcolumn\b', t)
            or re.search(r'\b(?:opinion|editorial|commentary)\b', sm[:160])):
        return 'opinion'
    if (re.search(r'^(?:analysis|explainer)\b', t)
            or re.search(r'\banalysis\b|\bexplainer\b', t)
            or re.search(r'\bwhat we know\b|\bhow .{1,45} unfolded\b|\bwhy .{1,45}\?', t)):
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
    }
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
        for act in actions:
            if re.search(act['actionRegex'], text, re.I):
                action = act
                break
    if action is None:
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
    if action_id == 'military_strike':
        ent = _military_actor(title, summary, aliases)
        if ent:
            subject = {'surface': ent['surface'], 'type': ent['type']}
            pattern_source = 'military_strike.actor'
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
        fallbacks = (
            (_choose_org_entity, 'org_phrase', (scan_title, summary, action_id, aliases)),
            (_choose_team_result_entity, 'team_result', (scan_title, action_id, aliases)),
            (_choose_adjectival_place, 'adjectival_place', (scan_title, summary, action_id, aliases)),
            (_choose_possessive_entity, 'possessive', (scan_title, summary, action_id, aliases)),
            (_choose_role_entity, 'role_title', (scan_title, summary, action_id, aliases)),
            (_choose_place_entity, 'locative_place', (scan_title, summary, action_id, aliases, action.get('placeRegex') or '')),
            (_choose_headline_single, 'headline_single', (scan_title, action_id, aliases)),
        )
        if subject is None:
            for fn, label, args in fallbacks:
                ent = fn(*args)
                if ent:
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
    # Place
    pm = re.search(action['placeRegex'], text)
    if pm:
        p = (pm.groupdict().get('place') or '').strip(" ,.;:'’")
        p_toks = p.split()
        if p and p_toks and p_toks[0].lower() not in {'the', 'a', 'an', 'this', 'that', 'his', 'her', 'their'} and len(p_toks) <= 4:
            pc, ptype = aliases.normalize(p, 'place', action_id, text)
            if pc in TEMPORAL_NON_ENTITIES or pc in ('boxing_day',):
                base['place'] = None
            elif action_id in TEAM_ACTIONS:
                # Sport place slots must be a real venue/place alias, not a date
                # phrase or two adjacent capitalised words (e.g. 'MCG Cummins').
                hits = [m for m in aliases.scan(p) if m.get('type') in ('place', 'country')]
                if hits:
                    base['place'] = {'text': hits[0]['surface'], 'key': hits[0]['canonical'], 'type': hits[0]['type']}
                elif aliases.surface_type.get(p.lower()) in ('place', 'country'):
                    base['place'] = {'text': p, 'key': pc, 'type': aliases.surface_type[p.lower()]}
                else:
                    base['place'] = None
            else:
                base['place'] = {'text': p, 'key': pc, 'type': ptype}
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
    for s in sentences_verbatim(article):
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
    if action_id == 'match_result' and subject['type'] in ('country', 'person') and not base.get('opponent'):
        base['groupable'] = False
        base['reasonCode'] = 'match_opponent_missing'
    if action_id == 'election_vote' and subject['type'] == 'person':
        base['groupable'] = False
        base['reasonCode'] = 'election_person_ambiguous'
    if action_id == 'military_strike' and not base.get('target'):
        base['groupable'] = False
        base['reasonCode'] = 'strike_target_missing'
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
    """Ordinary compatibility first, then full-text widening confirm."""
    if compatible(a, b, enforce_piece_type):
        return True
    if enforce_piece_type:
        pa, pb = a.get('pieceType'), b.get('pieceType')
        if pa and pb and pa != pb:
            return False
    return fulltext_confirms(a, b)


def compatible(a: dict, b: dict, enforce_piece_type: bool = True) -> bool:
    if not a.get('groupable') or not b.get('groupable'):
        return False
    if enforce_piece_type:
        pa, pb = a.get('pieceType'), b.get('pieceType')
        if pa and pb and pa != pb:
            return False
    # Full text is confirm-only: a conflicting fetched number/day blocks a merge;
    # widening confirm is implemented separately in widened_compatible().
    fa, fb = a.get('fullText') or {}, b.get('fullText') or {}
    if isinstance(fa, dict) and isinstance(fb, dict):
        na, nb = fa.get('number'), fb.get('number')
        va = (na.get('value') if isinstance(na, dict) else na) if na else None
        vb = (nb.get('value') if isinstance(nb, dict) else nb) if nb else None
        if va is not None and vb is not None and str(va) != str(vb):
            return False
        da = fa.get('day'); db = fb.get('day')
        da = da.get('iso') if isinstance(da, dict) else da
        db = db.get('iso') if isinstance(db, dict) else db
        if da and db and str(da)[:10] != str(db)[:10]:
            return False
    if a['action'] != b['action'] or a['action'] in ('none', 'other', None, ''):
        return False
    if not a['subject'] or not b['subject']:
        return False
    if not a['subject'].get('key') or not b['subject'].get('key'):
        return False
    if a['subject']['type'] != b['subject']['type']:
        return False
    if a['subject']['key'] != b['subject']['key']:
        return False
    if a['subject']['key'] in GENERIC_SUBJECTS:
        return False
    if a['subject']['type'] == 'role' and a['action'] in PERSON_ACTIONS:
        ak = (a.get('place') or {}).get('key')
        bk = (b.get('place') or {}).get('key')
        if not (ak and bk and ak == bk):
            return False
    if a['place'] and b['place'] and a['place'].get('key') and b['place'].get('key'):
        if a['place']['key'] != b['place']['key']:
            return False
    if a.get('opponent') and b.get('opponent') and a['opponent'].get('key') and b['opponent'].get('key'):
        if a['opponent']['key'] != b['opponent']['key']:
            return False
    if a['action'] == 'military_strike':
        if not (a.get('target') and b.get('target') and a['target'].get('key') and b['target'].get('key')):
            return False
        if a['target']['key'] != b['target']['key']:
            return False
    if a['day'] and b['day'] and a['day'].get('iso') and b['day'].get('iso'):
        if day_distance(a['day']['iso'], b['day']['iso']) > 1:
            return False
    return True

def _piece_tokens(text: str) -> set[str]:
    low = re.sub(r'^(?:live|breaking|exclusive|opinion|analysis|update|watch|read)[:\s-]+', '', str(text or '').lower().strip())
    low = re.sub(r'[^a-z0-9 ]', ' ', low)
    stop = {'the', 'a', 'an', 'and', 'of', 'to', 'in', 'on', 'for', 'at', 'by', 'with', 'from',
            'is', 'are', 'was', 'were', 'as', 'after', 'over', 'up', 'new'}
    return {w for w in low.split() if w and w not in stop}


def _copy_key(text: str) -> str:
    low = re.sub(r'^(?:live|breaking|exclusive|opinion|analysis|update|watch|read)[:\s-]+', '', str(text or '').lower().strip())
    low = re.sub(r'[^a-z0-9 ]', ' ', low)
    return ' '.join(low.split())


def _copy_similar(a: dict, b: dict, enforce_piece_type: bool = True) -> bool:
    """True when two records are copies of the same story.

    Same-owner copies allow title variants within one day (Jaccard >= 0.35).
    Cross-owner copies allow exact titles or close titles on the same day with
    a shared rare token (Jaccard >= 0.45, or >= 0.30 with a shared number/name).
    Piece type must match.
    """
    ta_raw, tb_raw = str(a.get('title') or ''), str(b.get('title') or '')
    if not ta_raw or not tb_raw:
        return False
    if enforce_piece_type and a.get('pieceType') and b.get('pieceType') and a.get('pieceType') != b.get('pieceType'):
        return False
    da = str(a.get('day', {}).get('iso') if isinstance(a.get('day'), dict) else '') or str(a.get('published') or '')[:10]
    db = str(b.get('day', {}).get('iso') if isinstance(b.get('day'), dict) else '') or str(b.get('published') or '')[:10]
    if not da or not db:
        return False
    try:
        day_gap = abs((dt.date.fromisoformat(da[:10]) - dt.date.fromisoformat(db[:10])).days)
    except ValueError:
        day_gap = 99
    if day_gap > 1:
        return False
    ta = _piece_tokens(ta_raw.replace('Xmas', 'Christmas'))
    tb = _piece_tokens(tb_raw.replace('Xmas', 'Christmas'))
    if len(ta) < 3 or len(tb) < 3:
        return False
    j = len(ta & tb) / max(1, len(ta | tb))
    same_owner = a.get('ownerGroup') and a.get('ownerGroup') == b.get('ownerGroup') and a.get('ownerGroup') != 'unknown'
    if same_owner:
        if day_gap <= 1 and j >= 0.35:
            return True
    else:
        if day_gap == 0 and j >= 0.45:
            return True
        shared = ta & tb
        # A shared number token or capitalised name from either original title.
        raw_shared = {w.lower() for w in re.findall(r"[A-Z][A-Za-z\u2019'-]{2,}|\d[\d,.%]*", ta_raw + ' ' + tb_raw)}
        rich = [w for w in shared if w in raw_shared or w.isdigit()]
        if day_gap == 0 and j >= 0.30 and len(rich) >= 2:
            return True
    ka, kb = _copy_key(ta_raw), _copy_key(tb_raw)
    if ka == kb and len(ka.split()) >= 5 and day_gap <= 1:
        return True
    return False

def group_records(records: list[dict], enforce_piece_type: bool = True, include_all: bool = False):
    """Group records into event groups, preserving singletons and copy cards."""
    groups = []
    grouped_records: list[tuple[int, int]] = []
    for rec in sorted(records, key=lambda r: (str((r.get('day') or {}).get('iso') or ''), r.get('action') or '', str((r.get('subject') or {}).get('key') or ''))):
        if not rec.get('groupable'):
            continue
        subj = rec.get('subject') or {}
        key = subj.get('key') or ''
        if (not rec.get('action') or rec['action'] in ('none', 'other')
                or not key or key in GENERIC_SUBJECTS or key in TEMPORAL_NON_ENTITIES
                or subj.get('type') not in SUBJECT_TYPES):
            continue
        placed = False
        for g in groups:
            if any(widened_compatible(rec, other, enforce_piece_type) for other in g):
                g.append(rec)
                placed = True
                break
        if not placed:
            groups.append([rec])
    # Copy pass: same-owner near-identical titles and same-day exact syndicated copies.
    clusters = [list(g) for g in groups]
    # Include every article as a candidate record so copies that failed action typing
    # still join their copy card; empty/generic keys are never used for record merges.
    clustered_links = {id(r) for g in clusters for r in g}
    if include_all:
        for rec in records:
            if id(rec) not in clustered_links:
                clusters.append([rec])
    parent = list(range(len(clusters)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    # Fast copy pass: index by day bucket and compare cluster representative titles.
    reps = [(cl[0].get('title') or '', cl[0].get('published') or '', cl[0].get('day') or {}, cl[0].get('ownerGroup') or '', cl[0].get('pieceType') or '', cl[0]) for cl in clusters]
    by_day: dict[str, list[int]] = collections.defaultdict(list)
    toks = []
    keys = []
    for i, (title, pub, day, owner, piece, rec) in enumerate(reps):
        d = str(pub)[:10] or str((day.get('iso') if isinstance(day, dict) else '') or '')[:10]
        ts = _piece_tokens(str(title).replace('Xmas', 'Christmas'))
        toks.append(ts)
        keys.append(_copy_key(str(title)))
        if d and len(ts) >= 3:
            by_day[d].append(i)
    day_keys = sorted(by_day)
    for di, d in enumerate(day_keys):
        idxs = list(by_day[d])
        # include previous day clusters for one-day copy variants
        if di > 0:
            prev = day_keys[di - 1]
            try:
                if (dt.date.fromisoformat(d[:10]) - dt.date.fromisoformat(prev[:10])).days <= 1:
                    idxs = idxs + by_day[prev]
            except ValueError:
                pass
        for x in range(len(idxs)):
            i = idxs[x]
            if find(i) != i:
                continue
            ti = toks[i]
            if len(ti) < 3:
                continue
            for y in range(x + 1, len(idxs)):
                j = idxs[y]
                if find(i) == find(j):
                    continue
                tj = toks[j]
                if len(tj) < 3:
                    continue
                # cheap prefilter: exact key or at least one shared token
                if keys[i] != keys[j] and not (ti & tj):
                    continue
                if _copy_similar(clusters[i][0], clusters[j][0], enforce_piece_type):
                    union(i, j)
    merged: dict[int, list[dict]] = {}
    order: list[int] = []
    for i, cl in enumerate(clusters):
        root = find(i)
        if root not in merged:
            order.append(root)
        merged.setdefault(root, []).extend(cl)
    out = []
    for root in order:
        g = merged[root]
        g.sort(key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
        full = [r for r in g if r.get('groupable') and r.get('subject') and r.get('action')]
        if full:
            first = full[0]
            action = first['action']; subj_key = first['subject']['key']; subj_type = first['subject']['type']
        else:
            first = g[0]
            action = first.get('action') or 'copy'
            subj_key = 'copy:' + _copy_key(first.get('title') or '')[:80]
            subj_type = 'copy'
        raw = '|'.join(sorted(str(r.get('articleLink')) for r in g))
        gid = 'ev_' + hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]
        out.append({'id': gid, 'action': action, 'subjectKey': subj_key,
                    'subjectType': subj_type, 'records': g})
    out.sort(key=lambda x: (str((x['records'][0].get('published') or '')), x['action'], x['subjectKey']))
    return out

def pick_chip(card: dict):
    """Pick one chip from the typed subject; it must appear in the headline or first detail line."""
    recs = card['records']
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


def pick_agreed_facts(card: dict, actions_by_id: dict):
    """Pick agreed facts from slots shared by two or more different owner groups.

    Shared record fields decide facts. Proof lines are display details only and do
    not block a fact or a merge.
    """
    recs = card['records']
    action_entry = actions_by_id.get(card['action']) or {}
    slot_map = _shared_slot_values(recs)
    subject_shared = [v for v in (slot_map.get('subject') or {}).values() if len(v['owners']) >= 2]
    proofs_by_outlet = pick_proof_sentence(recs)
    facts = []
    # Fact 1: subject + action rendered through the action's subject template.
    if subject_shared:
        best = sorted(subject_shared, key=lambda x: (-len(x['owners']), -len(x['records'])))[0]
        if len(best['owners']) >= 2:
            rendered = render_fact(action_entry, 'subject', {'subject': best['value'], 'action': card['action']})
            if rendered:
                facts.append({
                    'slot': 'subject', 'value': best['value'], 'template': (action_entry.get('factTemplates') or {}).get('subject'),
                    'rendered': rendered, 'ownerGroups': sorted(best['owners']), 'proofs': proofs_by_outlet,
                })
    # Fact 2: first shared non-subject slot by priority number, place, day.
    for slot in ('number', 'place', 'day'):
        for entry in (slot_map.get(slot) or {}).values():
            if len(entry['owners']) < 2:
                continue
            rendered = render_fact(action_entry, slot, {slot: entry['value'], 'action': card['action']})
            if not rendered:
                continue
            facts.append({
                'slot': slot, 'value': entry['value'], 'template': (action_entry.get('factTemplates') or {}).get(slot),
                'rendered': rendered, 'ownerGroups': sorted(entry['owners']), 'proofs': proofs_by_outlet,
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
    """Recover a clean verbatim proof line for copy-joined records using the
    group's shared typed subject and action, without changing grouping."""
    action_entry = actions_by_id.get(g.get('action')) or {}
    if str(g.get('action')) == 'copy' or str(g.get('subjectKey') or '').startswith('copy:'):
        # A copy card has no typed action/subject; its shared verbatim headline
        # (or first clean summary sentence) is the proof line for each outlet.
        for r in g['records']:
            if r.get('proof'):
                continue
            sents = sentences_verbatim({'title': r.get('title') or '', 'summary': r.get('summary') or ''})
            if not sents:
                continue
            sent = sents[0]
            source = (r.get('title') or '') + ' ' + (r.get('summary') or '')
            start = source.lower().find(sent.lower())
            r['proof'] = {
                'sentence': sent, 'articleLink': r.get('articleLink'), 'outlet': r.get('outlet'),
                'ownerGroup': r.get('ownerGroup'), 'start': start,
                'end': start + len(sent) if start >= 0 else None,
            }
            r['proofMissing'] = False
        return
    if not action_entry or not g.get('subjectKey') or str(g.get('subjectKey')).startswith('copy:'):
        return
    key = g['subjectKey']
    subj = next((r.get('subject') for r in g['records'] if r.get('subject') and r['subject'].get('key') == key), None)
    surface = (subj or {}).get('surface') or ''
    for r in g['records']:
        if r.get('proof'):
            continue
        article = {'title': r.get('title') or '', 'summary': r.get('summary') or ''}
        for sent in sentences_verbatim(article):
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
            source = article['title'] + ' ' + article['summary']
            start = source.lower().find(sent.lower())
            r['proof'] = {
                'sentence': sent, 'articleLink': r.get('articleLink'), 'outlet': r.get('outlet'),
                'ownerGroup': r.get('ownerGroup'), 'start': start,
                'end': start + len(sent) if start >= 0 else None,
            }
            r['proofMissing'] = False
            break


def build_cards(articles: list[dict], actions=None, aliases=None, outlet_groups=None, enforce_piece_type: bool = True, fulltext=None, require_proof: bool = True):
    """Full engine pipeline: extract records, group, chip, facts, proofs, reason codes."""
    actions = actions or load_actions()
    aliases = aliases or load_aliases()
    actions_by_id = {a['id']: a for a in actions}
    records = []
    for art in articles:
        ft = fulltext.get(art.get('link')) if isinstance(fulltext, dict) else None
        rec = extract_record(art, actions, aliases, ft)
        if outlet_groups and art.get('outlet') in outlet_groups:
            rec['ownerGroup'] = outlet_groups[art['outlet']]
        records.append(rec)
    groups = group_records(records, enforce_piece_type, include_all=True)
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
        if require_proof:
            # An outlet must not be shown on a card unless it has a clean verbatim
            # proof line. Keep the record in the audit trail but not on the card.
            kept = []
            for r in g['records']:
                pr = proofs_by_outlet.get(r.get('outlet')) or {}
                if r.get('proof') and not pr.get('proofMissing'):
                    kept.append(r)
                else:
                    hidden.append(r.get('articleLink'))
            if not kept:
                continue
            if len(kept) != len(g['records']):
                g = dict(g)
                g['records'] = kept
                chip = pick_chip(g)
                facts, proofs_by_outlet = pick_agreed_facts(g, actions_by_id)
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
