"""Shared place hierarchy for Review 25.

The table links venues, suburbs, cities and states to their parent places.
Two places conflict only when neither contains the other.  Waterways keep
their own separate veto in event.py.
"""
from __future__ import annotations
import re

PLACE_PARENT = {
    # Continents and broad sea regions.
    'africa': '', 'asia': '', 'europe': '', 'north_america': '', 'south_america': '',
    'oceania': '', 'antarctica': '', 'caribbean': '', 'middle_east': '', 'sea': '',

    # Countries and country groups.
    'australia': 'oceania',
    'cuba': 'caribbean', 'havana': 'cuba',
    'new_zealand': 'oceania', 'auckland': 'new_zealand',
    'united_states': 'north_america', 'washington': 'united_states',
    'new_york': 'united_states', 'miami': 'united_states',
    'canada': 'north_america', 'mexico': 'north_america',
    'brazil': 'south_america', 'porto_belo': 'brazil',
    'argentina': 'south_america', 'bolivia': 'south_america',
    'colombia': 'south_america', 'ecuador': 'south_america',
    'peru': 'south_america', 'venezuela': 'south_america',
    'united_kingdom': 'europe', 'england': 'united_kingdom', 'wales': 'united_kingdom',
    'scotland': 'united_kingdom', 'northern_ireland': 'united_kingdom',
    'london': 'united_kingdom',
    'france': 'europe', 'paris': 'france',
    'germany': 'europe',
    'italy': 'europe', 'spain': 'europe', 'greece': 'europe',
    'denmark': 'europe', 'ireland': 'europe', 'netherlands': 'europe',
    'poland': 'europe', 'croatia': 'europe', 'serbia': 'europe',
    'china': 'asia', 'beijing': 'china',
    'japan': 'asia', 'tokyo': 'japan',
    'india': 'asia', 'delhi': 'india',
    'bangladesh': 'asia', 'pakistan': 'asia', 'afghanistan': 'asia',
    'sri_lanka': 'asia', 'nepal': 'asia', 'malaysia': 'asia', 'singapore': 'asia',
    'indonesia': 'asia', 'thailand': 'asia', 'vietnam': 'asia',
    'taiwan': 'asia', 'south_korea': 'asia', 'north_korea': 'asia',
    'russia': 'europe', 'moscow': 'russia',
    'ukraine': 'europe', 'kyiv': 'ukraine', 'kharkiv': 'ukraine', 'zaporizhzhia': 'ukraine',
    'finland': 'europe',
    'lebanon': 'middle_east', 'beirut': 'lebanon', 'nabi_chit': 'lebanon',
    'israel': 'middle_east', 'tel_aviv': 'israel',
    'iran': 'middle_east', 'iraq': 'middle_east', 'syria': 'middle_east',
    'gaza': 'middle_east', 'jordan': 'middle_east', 'yemen': 'middle_east',
    'saudi': 'middle_east', 'riyadh': 'saudi', 'uae': 'middle_east', 'dubai': 'uae',
    'turkey': 'middle_east',
    'egypt': 'africa', 'libya': 'africa', 'nigeria': 'africa', 'cameroon': 'africa',
    'yaounde': 'cameroon', 'chad': 'africa', 'congo': 'africa',
    'south_africa': 'africa', 'centurion': 'south_africa',
    'kenya': 'africa', 'ethiopia': 'africa',

    # Australian states and territories.
    'new_south_wales': 'australia', 'victoria': 'australia', 'queensland': 'australia',
    'western_australia': 'australia', 'south_australia': 'australia',
    'northern_territory': 'australia', 'tasmania': 'australia',
    'australian_capital_territory': 'australia',

    # Cities, suburbs, localities and venues.
    'brisbane': 'queensland', 'logan': 'queensland', 'gold_coast': 'queensland',
    'cairns': 'queensland', 'toowoomba': 'queensland', 'coomera': 'queensland',
    'westfield_coomera': 'coomera', 'fraser_coast': 'queensland',
    'hervey_bay': 'fraser_coast', 'kgari': 'queensland',
    'budds_beach': 'gold_coast', 'budds': 'gold_coast',
    'underwood': 'brisbane', 'ingle_farm': 'brisbane', 'gabba': 'brisbane',
    'oaky_creek': 'queensland', 'carrara': 'gold_coast',
    'sunshine_coast': 'queensland',

    'sydney': 'new_south_wales', 'scg': 'sydney', 'sydney_cricket_ground': 'sydney',
    'bondi': 'sydney', 'bondi_dior': 'bondi', 'neutral_bay': 'sydney',
    'ashfield': 'sydney', 'guildford': 'sydney', 'moorebank': 'sydney',
    'royal_randwick': 'sydney', 'warringah_mall': 'sydney',
    'newcastle': 'new_south_wales', 'wallsend': 'new_south_wales',
    'cooma': 'new_south_wales', 'mulwala': 'new_south_wales',
    'bega': 'new_south_wales', 'stony_creek': 'new_south_wales',
    'snowy_mountains': 'new_south_wales', 'nsw_snowy_mountains': 'new_south_wales',
    'nsw_south_coast': 'new_south_wales', 'nsw_central_coast': 'new_south_wales',
    'gosford': 'new_south_wales', 'moama': 'new_south_wales', 'orange': 'new_south_wales',

    'melbourne': 'victoria', 'mcg': 'melbourne', 'melbourne_cricket_ground': 'melbourne',
    'altona': 'melbourne', 'altona_pier': 'melbourne', 'crown_casino': 'perth',
    'sandown': 'melbourne',
    'geelong': 'victoria', 'bendigo': 'victoria', 'diggers_rest': 'victoria',
    'torrumbarry': 'victoria', 'kangaroo_lake': 'victoria', 'mystic_park': 'victoria',
    'gunnamatta_beach': 'victoria', 'daylesford': 'victoria', 'swan_hill': 'victoria',
    'phillip_island': 'victoria',

    'perth': 'western_australia', 'perth_si_paradiso': 'perth', 'si_paradiso': 'perth',
    'booragoon': 'perth', 'ellenbrook': 'perth', 'rockingham': 'perth',
    'warnbro': 'perth', 'whitby': 'perth', 'optus_stadium': 'perth',
    'myalup': 'western_australia', 'jurien_bay': 'western_australia',
    'hill_river': 'western_australia', 'bentley': 'western_australia',
    'cottesloe': 'western_australia', 'port_hedland': 'western_australia',
    'moora': 'western_australia', 'south_trayning': 'western_australia',

    'adelaide': 'south_australia', 'adelaide_airport': 'adelaide',
    'adelaide_oval': 'adelaide', 'port_adelaide': 'adelaide',
    'alberton': 'adelaide', 'kapunda': 'south_australia', 'riverland': 'south_australia',
    'hobart': 'tasmania', 'bicheno': 'tasmania', 'launceston': 'tasmania',
    'darwin': 'northern_territory', 'alice_springs': 'northern_territory',
    'canberra': 'australian_capital_territory',

    # Waterways keep their own veto in event.py; these links only help place chains.
    'murray_river': 'victoria', 'swan_river': 'western_australia',
    'mediterranean': 'sea', 'persian_gulf': 'middle_east',
}

PLACE_ALIASES = {
    'nsw': 'new_south_wales',
    'new south wales': 'new_south_wales',
    'usa': 'united_states',
    'us': 'united_states',
    'u s': 'united_states',
    'uk': 'united_kingdom',
    'u k': 'united_kingdom',
    'uae': 'uae',
    'new zealand': 'new_zealand',
    'melbourne cricket ground': 'mcg',
    'sydney cricket ground': 'scg',
    'adelaide oval': 'adelaide_oval',
    'scg': 'scg', 'mcg': 'mcg',
}


def normalize_place_key(value) -> str:
    if isinstance(value, dict):
        value = value.get('key') or value.get('text') or ''
    raw = str(value or '').lower().replace('’', "'")
    raw = re.sub(r"['’]s\b", '', raw)
    raw = re.sub(r'\s+', ' ', raw).strip()
    raw = PLACE_ALIASES.get(raw, raw)
    raw = re.sub(r'[^a-z0-9]+', '_', raw).strip('_')
    return raw


def place_chain(value) -> set[str]:
    x = normalize_place_key(value)
    out = set()
    seen = set()
    while x and x not in seen:
        out.add(x)
        seen.add(x)
        x = PLACE_PARENT.get(x, '')
    return out


def place_known(value) -> bool:
    k = normalize_place_key(value)
    if not k:
        return False
    return k in PLACE_PARENT or k in set(PLACE_PARENT.values())


def places_conflict(a, b) -> bool:
    """True only when two non-empty places are genuinely different.

    Same place, or one place inside the other, is not a conflict.  Two
    different children of the same country (for example Sydney and Melbourne)
    are a conflict because neither contains the other.
    """
    ka, kb = normalize_place_key(a), normalize_place_key(b)
    if not ka or not kb or ka == kb:
        return False
    ca, cb = place_chain(ka), place_chain(kb)
    if ka in cb or kb in ca:
        return False
    return True


def places_compatible(a, b) -> bool:
    ka, kb = normalize_place_key(a), normalize_place_key(b)
    if not ka or not kb:
        return False
    return not places_conflict(ka, kb)
