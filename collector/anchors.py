#!/usr/bin/env python3
"""Shared rare-anchor extraction for Review 25.  Standard library only.

Anchors come from the article title plus stored summary/body text.  Proper
anchors are capitalised tokens and 2-4 token phrases.  Number anchors are a
number tied to a noun.  Stop anchors (outlets, states/countries, dates,
generic civic/sport words) are dropped.  Document frequency is computed per
run over the corpus, and an anchor is kept only at or below the df cap.

The module never changes stored article or record values.
"""
from __future__ import annotations

import collections
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIDECAR_DIR = ROOT / 'docs' / 'data' / 'bodytext'
DEFAULT_DF_CAP = 20
DEFAULT_MIN_SHARED = 2
# Round 10 ruling: the round-9 setting matched only 13 of 163 truth pairs and
# its precision used a shrinking denominator.  Anchors are unwired until a
# setting meets the fixed round-10 bar.
ANCHOR_SETTING = {'minSharedAnchors': 3, 'dfCap': 10, 'weightAnchors': False,
                  'excludeDigests': True, 'excludeNonEvents': True,
                  'specificPlaceVeto': True, 'prominenceChars': 600}
ANCHOR_WIRED = False

OUTLET_NAMES = {
    'advertiser': 'The Advertiser', 'afr': 'Australian Financial Review',
    'canberra-times': 'The Canberra Times', 'courier-mail': 'The Courier-Mail',
    'daily-telegraph': 'The Daily Telegraph', 'guardian-au': 'Guardian Australia',
    'herald-sun': 'Herald Sun', 'mercury': 'The Mercury',
    'smh': 'The Sydney Morning Herald', 'the-age': 'The Age',
    'the-australian': 'The Australian',
    'the-west-australian': 'The West Australian',
}
OUTLET_STOP_NAMES = {
    'the advertiser', 'advertiser', 'australian financial review', 'afr',
    'the canberra times', 'canberra times', 'the courier-mail', 'courier mail',
    'courier-mail', 'the daily telegraph', 'daily telegraph',
    'daily-telegraph', 'guardian australia', 'guardian', 'herald sun',
    'herald-sun', 'the mercury', 'mercury', 'the sydney morning herald',
    'sydney morning herald', 'smh', 'the age', 'the australian',
    'the west australian', 'west australian', 'news.com.au', 'news corp',
    'nine', 'nine papers', 'seven', 'abc', 'abc news', 'sbs', 'sbs news',
    'the new daily', 'sky news', 'aap', 'aap newswire',
}

COUNTRY_STOP = {
    'australia', 'australian', 'australians', 'new zealand', 'zealand',
    'united states', 'united states of america', 'usa', 'us', 'america',
    'american', 'americans', 'united kingdom', 'uk', 'britain', 'british',
    'england', 'english', 'scotland', 'wales', 'northern ireland', 'ireland',
    'canada', 'canadian', 'mexico', 'mexican', 'brazil', 'brazilian',
    'argentina', 'bolivia', 'colombia', 'ecuador', 'peru', 'venezuela',
    'chile', 'china', 'chinese', 'japan', 'japanese', 'india', 'indian',
    'bangladesh', 'pakistan', 'afghanistan', 'sri lanka', 'nepal',
    'malaysia', 'singapore', 'indonesia', 'thailand', 'vietnam', 'taiwan',
    'south korea', 'north korea', 'korea', 'russia', 'russian', 'ukraine',
    'ukrainian', 'finland', 'france', 'french', 'germany', 'german',
    'italy', 'italian', 'spain', 'spanish', 'greece', 'denmark', 'ireland',
    'netherlands', 'poland', 'croatia', 'serbia', 'lebanon', 'israel',
    'israeli', 'iran', 'iranian', 'iraq', 'syria', 'gaza', 'jordan',
    'yemen', 'saudi arabia', 'uae', 'dubai', 'turkey', 'egypt', 'libya',
    'nigeria', 'cameroon', 'chad', 'congo', 'south africa', 'kenya',
    'ethiopia', 'europe', 'european', 'africa', 'african', 'asia', 'asian',
    'north america', 'south america', 'oceania', 'caribbean',
}
STATE_STOP = {
    'new south wales', 'nsw', 'victoria', 'victorian', 'queensland',
    'queenslander', 'western australia', 'south australia', 'tasmania',
    'tasmanian', 'northern territory', 'australian capital territory',
    'act', 'wa', 'sa', 'nt',
}
WEEKDAY_STOP = {
    'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday',
    'sunday', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun',
}
MONTH_STOP = {
    'january', 'february', 'march', 'april', 'may', 'june', 'july',
    'august', 'september', 'october', 'november', 'december',
    'jan', 'feb', 'mar', 'apr', 'jun', 'jul', 'aug', 'sep', 'sept',
    'oct', 'nov', 'dec',
}
CIVIC_STOP = {
    'police', 'police said', 'government', 'federal government',
    'state government', 'court', 'supreme court', 'magistrate', 'magistrates',
    'council', 'authorities', 'emergency services', 'emergency service',
    'ambulance', 'firefighters', 'fire brigade', 'paramedics', 'officials',
    'prime minister', 'prime', 'minister', 'premier', 'senator', 'president',
    'treasurer', 'attorney general', 'opposition', 'opposition leader',
    'cabinet', 'parliament', 'federal parliament', 'department',
    'commission', 'commissioner', 'spokesman', 'spokeswoman', 'spokesperson',
    'newspaper', 'reports', 'report', 'update', 'breaking', 'exclusive',
    'live', 'watch', 'video', 'photos', 'opinion', 'analysis', 'news',
    'australia day', 'anzac day', 'christmas', 'christmas day', 'boxing day',
    'new year', 'new year s eve', 'easter', 'good friday',
}
SPORT_STOP = {
    'afl', 'nrl', 'a-league', 'big bash', 'big bash league', 'premier league',
    'super rugby', 'state of origin', 'cricket', 'cricket australia',
    'football', 'football australia', 'soccer', 'rugby', 'rugby league',
    'rugby union', 'tennis', 'golf', 'netball', 'basketball', 'baseball',
    'league', 'match', 'matches', 'cup', 'final', 'finals', 'season',
    'grand final', 'grand slam', 'test', 'test match', 'first test',
    'second test', 'third test', 'day two', 'day one', 'day three',
    'day four', 'day five', 'innings', 'wicket', 'wickets', 'goal', 'goals',
    'try', 'tries', 'team', 'teams', 'club', 'clubs', 'player', 'players',
    'coach', 'captain', 'squad', 'roster', 'round', 'semi final',
    'qualifying final', 'elimination final', 'one-day', 'twenty20', 't20',
    'odi', 'scores', 'scorecard', 'fixture', 'fixtures', 'ladder',
}
BOILERPLATE_STOP = {
    'continue reading', 'read more', 'subscribe now', 'subscribe',
    'follow us', 'sign up', 'advertisement', 'story continues',
    'full story', 'related', 'recommended', 'share', 'facebook', 'twitter',
    'whatsapp', 'instagram', 'tiktok', 'click here', 'find out more',
}
HARD_STOP_PHRASES = (OUTLET_STOP_NAMES | COUNTRY_STOP | STATE_STOP
                     | WEEKDAY_STOP | MONTH_STOP | CIVIC_STOP | SPORT_STOP
                     | BOILERPLATE_STOP)

STOP_TOKENS = set()
for _phrase in HARD_STOP_PHRASES:
    STOP_TOKENS.update(_phrase.split())
STOP_TOKENS.update({'the', 'of', 'and', 'at', 'in', 'on', 'for', 'to',
                    'said', 'says', 'after', 'before', 'with', 'from', 'by',
                    'as', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
                    'this', 'that', 'these', 'those', 'it', 'its', 'his',
                    'her', 'their', 'our', 'new', 'old', 'one', 'two',
                    'three', 'four', 'five', 'six', 'seven', 'eight', 'nine',
                    'ten', 'first', 'last', 'more', 'most', 'than', 'then',
                    'about', 'over', 'under', 'into', 'out', 'up', 'down',
                    'off', 'near', 'across', 'between', 'among', 'during',
                    'while', 'when', 'where', 'who', 'what', 'why', 'how',
                    'man', 'woman', 'men', 'women', 'person', 'people',
                    'year', 'years', 'day', 'days', 'week', 'weeks', 'month',
                    'months', 'today', 'yesterday', 'tomorrow', 'morning',
                    'afternoon', 'evening', 'night', 'am', 'pm',
                    'mr', 'mrs', 'ms', 'dr', 'sir', 'professor'})

NUMBER_WORDS = {
    'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11,
    'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
    'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19,
    'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60,
    'seventy': 70, 'eighty': 80, 'ninety': 90, 'hundred': 100,
    'thousand': 1000, 'million': 1000000,
}
NUM_RE = r'(?:\$?\d[\d,]*(?:\.\d+)?|' + '|'.join(NUMBER_WORDS) + r')'
NOUN_RE = r'[A-Za-z][A-Za-z-]{2,}'
CAP_WORD = r"(?:[A-Z][A-Za-z’'\-]*|[A-Z]{2,})"
CONNECT = r'(?:of|the|and|de|van|von|der|da|di|la|le|al|el|bin)'
CAP_SEQ_RE = re.compile(
    r"(?<![A-Za-z])" + CAP_WORD + r"(?:\s+(?:" + CONNECT + r"\s+)?"
    + CAP_WORD + r"){0,4}")
NUM_NOUN_RE = re.compile(
    r'(?<![A-Za-z0-9])(' + NUM_RE + r')\s+(' + NOUN_RE + r')', re.I)
NOUN_NUM_RE = re.compile(
    r'(?<![A-Za-z0-9])(' + NOUN_RE + r')\s+(' + NUM_RE + r')(?![A-Za-z0-9])', re.I)


def _clean_phrase(text):
    text = str(text or '').lower().replace('’', "'")
    text = re.sub(r"['’]s\b", '', text)
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    words = [w for w in text.split() if w]
    while words and words[0] == 'the':
        words = words[1:]
    return ' '.join(words)


def _is_stopped_anchor(anchor):
    if not anchor or anchor in HARD_STOP_PHRASES:
        return True
    words = anchor.split()
    if all(w in STOP_TOKENS for w in words):
        return True
    # Any hard stop token makes the phrase a stop anchor (Prime Minister,
    # South Australia, Daily Telegraph, Boxing Day Test, ...).
    if any(w in STOP_TOKENS for w in words):
        return True
    if len(words) == 1:
        w = words[0]
        if len(w) < 3 or w.isdigit():
            return True
        if w in WEEKDAY_STOP or w in MONTH_STOP:
            return True
    return False


def _number_value(token):
    t = str(token).lower().replace('$', '').replace(',', '')
    if t in NUMBER_WORDS:
        return str(NUMBER_WORDS[t])
    if re.fullmatch(r'\d+(?:\.\d+)?', t):
        if re.fullmatch(r'(?:19|20)\d\d', t):
            return None  # year/date is handled by the day window
        return t.rstrip('0').rstrip('.') if '.' in t else t
    return None


def extract_anchors_from_text(title='', summary='', body=''):
    """Return {anchor: fieldSource} for one document (comparison strings)."""
    title = str(title or '')
    summary = str(summary or '')
    body = str(body or '')
    out = {}

    def add(anchor, source):
        anchor = _clean_phrase(anchor)
        if not anchor or _is_stopped_anchor(anchor):
            return
        if anchor not in out:
            out[anchor] = source

    # Proper-noun tokens and 2-4 token phrases, with field source priority:
    # title, then body, then stored summary.
    for text, source in ((title, 'title'), (body, 'body'), (summary, 'summary')):
        if not text:
            continue
        for match in CAP_SEQ_RE.finditer(text):
            seq = match.group(0)
            # Split on hard stop tokens/titles first so "Prime Minister
            # Anthony Albanese" yields the phrase "Anthony Albanese".
            run = []
            def flush(run):
                while run:
                    chunk = run[:4]
                    run = run[4:]
                    if chunk:
                        add(' '.join(chunk), source)
            for word in seq.split():
                if word.lower() in STOP_TOKENS:
                    flush(run)
                    run = []
                else:
                    run.append(word)
            flush(run)

    # Numeric tokens tied to a nearby noun.  A year/date number is skipped.
    for text, source in ((title, 'title'), (body, 'body'), (summary, 'summary')):
        if not text:
            continue
        low = text.lower().replace('’', "'")
        for regex, num_first in ((NUM_NOUN_RE, True), (NOUN_NUM_RE, False)):
            for m in regex.finditer(low):
                if num_first:
                    num_tok, noun = m.group(1), m.group(2)
                else:
                    noun, num_tok = m.group(1), m.group(2)
                val = _number_value(num_tok)
                if val is None:
                    continue
                noun = re.sub(r'[^a-z-]', '', noun.lower()).strip('-')
                if not noun or noun in STOP_TOKENS or noun in MONTH_STOP or noun in WEEKDAY_STOP:
                    continue
                if len(noun) < 3:
                    continue
                anchor = 'num:' + val + ' ' + noun
                if not _is_stopped_anchor(anchor):
                    if anchor not in out:
                        out[anchor] = source
    return out


def read_bodytexts(sidecar_dir=None):
    """Read stored body-text rows keyed by article link (stdlib only)."""
    folder = Path(sidecar_dir) if sidecar_dir else SIDECAR_DIR
    rows = {}
    if not folder.exists():
        return rows
    for path in sorted(folder.glob('*.jsonl.gz')):
        try:
            with gzip.open(path, 'rt', encoding='utf-8') as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except Exception:
                        continue
                    link = row.get('link')
                    if link and row.get('status') in (None, 'ok'):
                        text = str(row.get('text') or '')
                        if text.strip():
                            rows[link] = row
        except Exception:
            continue
    return rows


def documents_with_prominence(documents, body_chars=300):
    """Keep only title and the first body_chars of stored body text.

    Summary is not title or stored body text, so it is cleared.  body_chars=0
    gives title-only anchors.
    """
    out = []
    for doc in documents or []:
        nd = dict(doc)
        nd['summary'] = ''
        body = str(doc.get('body') or '')
        nd['body'] = body[:body_chars] if body_chars and body_chars > 0 else ''
        out.append(nd)
    return out


def build_anchor_index(documents, df_cap=DEFAULT_DF_CAP, outlet_names=None):
    """Build per-document kept anchors.

    documents: list of dicts with id, title, summary, body, outlet, outletName.
    Returns {id: [{'anchor', 'df', 'fieldSource'}, ...]} sorted by anchor.
    """
    outlet_names = set(outlet_names or [])
    outlet_names.update(OUTLET_STOP_NAMES)
    for doc in documents:
        for k in ('outletName',):
            if doc.get(k):
                outlet_names.add(_clean_phrase(doc[k]))
        if doc.get('outlet'):
            oid = str(doc['outlet'])
            if oid in OUTLET_NAMES:
                outlet_names.add(_clean_phrase(OUTLET_NAMES[oid]))

    # Per-run corpus signal: words that appear lowercase somewhere are common
    # words, not proper nouns.  This drops headline-start words like
    # "Tributes" or "Search" without a hand list alone.
    lower_vocab = set()
    for doc in documents:
        for text in (doc.get('title') or '', doc.get('summary') or '',
                     doc.get('body') or ''):
            lower_vocab.update(re.findall(r"(?<![A-Za-z])[a-z][a-z-]{2,}(?![A-Za-z])",
                                           str(text or '')))

    raw = []
    df = collections.Counter()
    for doc in documents:
        got = extract_anchors_from_text(
            doc.get('title') or '', doc.get('summary') or '',
            doc.get('body') or '')
        filtered = {}
        for anchor, source in got.items():
            if anchor in outlet_names or anchor in HARD_STOP_PHRASES:
                continue
            if any(anchor == n or anchor in n or n in anchor
                   for n in outlet_names if len(n) >= 4):
                continue
            if _is_stopped_anchor(anchor):
                continue
            toks = anchor.split()
            if toks and all(t in lower_vocab for t in toks):
                continue
            filtered[anchor] = source
        raw.append(filtered)
        for anchor in filtered:
            df[anchor] += 1

    index = {}
    for doc, filtered in zip(documents, raw):
        entries = []
        for anchor in sorted(filtered):
            if df[anchor] <= df_cap:
                entries.append({
                    'anchor': anchor,
                    'df': int(df[anchor]),
                    'fieldSource': filtered[anchor],
                })
        index[doc.get('id')] = entries
    return index



# Round 10 subject prominence.  An anchor counts only when it is the subject
# of both articles: in the headline, as the head of the subject phrase that
# carries the main verb in the lede, or repeated at least twice as a noun
# phrase in the first three paragraphs.
SUBJECT_MODES = ('headline', 'lede_head', 'repeated', 'subject_any')
LEDE_VERBS = {
    'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had',
    'will', 'would', 'can', 'could', 'may', 'might', 'must', 'should',
    'said', 'says', 'told', 'tells', 'announced', 'announces', 'launched',
    'launches', 'won', 'wins', 'beat', 'beats', 'faces', 'faced', 'plans',
    'planned', 'seeks', 'seeking', 'urges', 'urged', 'warns', 'warned',
    'calls', 'called', 'asks', 'asked', 'confirms', 'confirmed', 'rejects',
    'rejected', 'denies', 'denied', 'signs', 'signed', 'agrees', 'agreed',
    'backs', 'backed', 'fights', 'fought', 'dies', 'died', 'kills',
    'killed', 'arrests', 'arrested', 'charges', 'charged', 'claims',
    'claimed', 'expects', 'expected', 'reports', 'reported', 'shows',
    'showed', 'finds', 'found', 'holds', 'held', 'keeps', 'kept', 'makes',
    'made', 'takes', 'took', 'gets', 'got', 'goes', 'went', 'comes',
    'came', 'rises', 'rose', 'falls', 'fell', 'opens', 'opened', 'closes',
    'closed', 'returns', 'returned', 'joins', 'joined', 'leaves', 'left',
    'names', 'named', 'chooses', 'chose', 'picks', 'picked', 'hits', 'hit',
    'strikes', 'struck', 'attacks', 'attacked', 'stuns', 'stunned',
    'defeats', 'defeated', 'loses', 'lost', 'draws', 'drew', 'becomes',
    'became', 'remains', 'remained', 'looks', 'looked', 'sets', 'puts',
    'runs', 'ran', 'leads', 'led', 'meets', 'met', 'returns', 'returned',
    'captures', 'captured', 'remake', 'remakes', 'stars', 'starred',
    'passes', 'passed', 'tops', 'topped', 'urge', 'warn', 'plan', 'seek',
    'call', 'ask', 'confirm', 'deny', 'agree', 'back', 'fight', 'die',
    'kill', 'arrest', 'charge', 'claim', 'expect', 'report', 'show',
    'find', 'hold', 'keep', 'make', 'take', 'get', 'go', 'come', 'rise',
    'fall', 'open', 'close', 'join', 'leave', 'name', 'choose', 'pick',
    'attack', 'defeat', 'lose', 'become', 'remain', 'look', 'set', 'put',
    'run', 'lead', 'meet', 'hate', 'hates', 'love', 'loves', 'want',
    'wants', 'need', 'needs', 'allow', 'allows', 'approved', 'approves',
    'blocked', 'blocks', 'released', 'releases', 'sold', 'sells', 'buys',
    'bought', 'cuts', 'cut', 'raises', 'raised', 'drops', 'dropped',
}
_NUM_WORDS = {
    '0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four',
    '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine',
    '10': 'ten', '11': 'eleven', '12': 'twelve', '13': 'thirteen',
    '14': 'fourteen', '15': 'fifteen', '16': 'sixteen', '17': 'seventeen',
    '18': 'eighteen', '19': 'nineteen', '20': 'twenty', '21': 'twenty-one',
    '22': 'twenty-two', '23': 'twenty-three', '24': 'twenty-four',
    '25': 'twenty-five', '30': 'thirty', '40': 'forty', '50': 'fifty',
    '100': 'hundred', '1000': 'thousand',
}


def _norm_subject_text(text):
    return re.sub(r'\s+', ' ',
                  str(text or '').lower().replace('’', "'")).strip()


def _anchor_phrase_re(anchor):
    anchor = _norm_subject_text(anchor)
    if anchor.startswith('num:'):
        rest = anchor[4:].strip()
        parts = rest.split(' ', 1)
        if len(parts) != 2:
            return None
        num, noun = parts
        choices = [re.escape(num)]
        if num in _NUM_WORDS:
            choices.append(re.escape(_NUM_WORDS[num]))
        noun_toks = [re.escape(t) for t in noun.split() if t]
        if not noun_toks:
            return None
        return re.compile(
            r'(?<![a-z0-9])(?:' + '|'.join(choices) + r')[\s-]+'
            + r'[\s-]+'.join(noun_toks) + r'(?![a-z0-9])', re.I)
    toks = [re.escape(t) for t in anchor.split() if t]
    if not toks:
        return None
    return re.compile(r'(?<![a-z0-9])' + r'[\s-]+'.join(toks)
                      + r'(?![a-z0-9])', re.I)


def _contains_anchor(text, anchor):
    rx = _anchor_phrase_re(anchor)
    if not rx:
        return False
    return bool(rx.search(_norm_subject_text(text)))


def _count_anchor(text, anchor):
    rx = _anchor_phrase_re(anchor)
    if not rx:
        return 0
    return len(rx.findall(_norm_subject_text(text)))


def _subject_context(doc):
    body = str(doc.get('body') or '')
    paras = [p.strip() for p in re.split(r'\n\s*\n+', body) if p.strip()]
    if not paras:
        paras = [p.strip() for p in body.splitlines() if p.strip()]
    if not paras and doc.get('summary'):
        paras = [str(doc.get('summary')).strip()]
    lede = paras[0] if paras else ''
    # First sentence of the lede: stop at sentence punctuation followed by space
    # or end, while keeping abbreviations like Mr/Dr/No.
    m = re.split(r'(?<=[.!?])\s+', lede, maxsplit=1)
    first_sentence = m[0] if m else lede
    words = re.findall(r"[a-zA-Z]+(?:'[a-zA-Z]+)?", first_sentence)
    verb_index = None
    for i, w in enumerate(words):
        lw = w.lower()
        if i >= 1 and lw in LEDE_VERBS:
            verb_index = i
            break
    if verb_index is None:
        subject_text = ' '.join(words[:min(12, len(words))])
    else:
        subject_text = ' '.join(words[:verb_index])
    first_three = '\n\n'.join(paras[:3])
    return {
        'title': str(doc.get('title') or ''),
        'lede_subject': subject_text,
        'first_three': first_three,
    }


def subject_prominence_components(doc, anchor, ctx=None):
    ctx = ctx or _subject_context(doc)
    headline = _contains_anchor(ctx['title'], anchor)
    lede_head = _contains_anchor(ctx['lede_subject'], anchor)
    repeated = _count_anchor(ctx['first_three'], anchor) >= 2
    return {
        'headline': bool(headline),
        'lede_head': bool(lede_head),
        'repeated': bool(repeated),
        'subject_any': bool(headline or lede_head or repeated),
    }


def filter_subject_anchor_index(documents, base_index, mode='subject_any'):
    if mode not in SUBJECT_MODES:
        raise ValueError('unknown subject mode: %r' % (mode,))
    out = {}
    for doc in documents or []:
        ctx = _subject_context(doc)
        kept = []
        for entry in base_index.get(doc.get('id'), []):
            comps = subject_prominence_components(doc, entry['anchor'], ctx)
            if not comps.get(mode):
                continue
            ne = dict(entry)
            ne['subjectReasons'] = sorted(
                k for k in ('headline', 'lede_head', 'repeated')
                if comps.get(k))
            kept.append(ne)
        out[doc.get('id')] = kept
    return out


def build_subject_anchor_index(documents, df_cap=DEFAULT_DF_CAP,
                               mode='subject_any'):
    """Filter full anchor entries to anchors that are the subject of the doc.

    mode is one of SUBJECT_MODES: headline, lede_head, repeated, subject_any.
    The anchor must pass in both articles because merge posts only matching
    anchors from both documents.
    """
    base = build_anchor_index(documents, df_cap=df_cap)
    return filter_subject_anchor_index(documents, base, mode=mode)


def anchor_entries_to_map(entries):
    return {e['anchor']: e for e in entries}


def anchor_pair_match(entries_a, entries_b, min_shared=DEFAULT_MIN_SHARED):
    """Check shared rare anchors for one pair.  Returns match, shared, reason."""
    map_a = anchor_entries_to_map(entries_a or [])
    map_b = anchor_entries_to_map(entries_b or [])
    shared = sorted(set(map_a) & set(map_b))
    proper = [a for a in shared if not a.startswith('num:')]
    info = {
        'match': False,
        'sharedAnchors': [
            {'anchor': a, 'df': map_a[a]['df'],
             'fieldSourceA': map_a[a]['fieldSource'],
             'fieldSourceB': map_b[a]['fieldSource']}
            for a in shared
        ],
        'sharedCount': len(shared),
        'properCount': len(proper),
        'properAnchors': proper,
        'reason': '',
    }
    if len(shared) < max(1, int(min_shared)):
        info['reason'] = 'too_few_shared_anchors'
        return info
    if not proper:
        info['reason'] = 'no_shared_proper_noun_anchor'
        return info
    info['match'] = True
    info['reason'] = 'shared_rare_anchors'
    return info


def anchor_decision(doc_a, doc_b, index, min_shared=DEFAULT_MIN_SHARED,
                    same_day_window=True, place_conflict=False):
    """Full pure decision for a pair (used by the default rule and tests)."""
    out = {'merge': False, 'reason': '', 'match': None}
    if not doc_a or not doc_b:
        out['reason'] = 'no_document'
        return out
    if (doc_a.get('outlet') and doc_b.get('outlet')
            and doc_a.get('outlet') == doc_b.get('outlet')):
        out['reason'] = 'same_outlet'
        return out
    # Veto rule is applied first.
    if place_conflict:
        out['reason'] = 'place_veto'
        return out
    if not same_day_window:
        out['reason'] = 'day_outside_window'
        return out
    match = anchor_pair_match(index.get(doc_a.get('id'), []),
                              index.get(doc_b.get('id'), []),
                              min_shared=min_shared)
    out['match'] = match
    if not match.get('match'):
        out['reason'] = match.get('reason') or 'no_anchor_match'
        return out
    out['merge'] = True
    out['reason'] = 'shared_rare_anchors'
    return out


def documents_from_articles(articles, bodytext_rows=None):
    """Create anchor documents from fixture articles plus stored body text."""
    bodytext_rows = bodytext_rows or {}
    docs = []
    for a in articles:
        if not a.get('link'):
            continue
        row = bodytext_rows.get(a.get('link')) or {}
        docs.append({
            'id': a.get('link'),
            'title': a.get('title') or '',
            'summary': a.get('summary') or '',
            'body': row.get('text') or '',
            'outlet': a.get('outlet'),
            'outletName': a.get('outletName') or OUTLET_NAMES.get(a.get('outlet'), ''),
            'published': a.get('published') or '',
        })
    return docs


def documents_from_records(records, bodytext_rows=None):
    """Create anchor documents from event records plus stored body text."""
    bodytext_rows = bodytext_rows or {}
    docs = []
    for r in records:
        if not r.get('articleLink'):
            continue
        row = bodytext_rows.get(r.get('articleLink')) or {}
        outlet = r.get('outlet')
        docs.append({
            'id': r.get('articleLink'),
            'title': r.get('title') or '',
            'summary': r.get('summary') or '',
            'body': row.get('text') or '',
            'outlet': outlet,
            'outletName': r.get('outletName') or OUTLET_NAMES.get(outlet, ''),
            'published': r.get('published') or '',
            'pieceType': r.get('pieceType') or '',
            'section': r.get('section') or r.get('sectionRaw') or '',
            'sectionRaw': r.get('sectionRaw') or '',
        })
    return docs
