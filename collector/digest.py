#!/usr/bin/env python3
"""Review 25 digest detector (round 8).  Standard library only.

A digest is a roundup of several events, not one event report.  The score
uses four measurable signals:
  * title marker (briefing, live, as it happened, updates, morning mail,
    what we know, the day in, recap, wrap): 4 points,
  * many distinct proper-noun anchors compared with the outlet median: 2,
  * many distinct action classes and more than one known place key: 2,
  * body text that reads as a list of separate items (several paragraphs
    each starting with a different named place or person): 2.

Title markers alone score 4 and are not enough: a digest needs at least one
measured non-title signal (score >= 6).  The detector never changes stored
article values; it returns score, reasons and measured features per article.
"""
from __future__ import annotations

import collections
import re
import statistics

from place_hierarchy import PLACE_PARENT, normalize_place_key

TITLE_MARKERS = (
    'briefing', 'live', 'as it happened', 'updates', 'update',
    'morning mail', 'what we know', 'the day in', 'recap', 'wrap',
)
TITLE_MARK_RE = re.compile(
    r'\b(?:briefing|live|as it happened|updates?|morning mail|'
    r'what we know|the day in|recap|wrap(?:[- ]?up)?)\b', re.I)

# Round 9 non-event detectors: a quiz, an opinion/analysis piece, a listicle,
# or an existing digest must never take an anchor edge.
QUIZ_RE = re.compile(r'\bquiz\b', re.I)
LISTICLE_RE = re.compile(
    r'\b(?:'
    r'(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twenty|'
    r'thirty|forty|fifty)\s+(?:things|threats|ways|tips|stories|trends|'
    r'predictions|questions|reasons|lessons|ideas|more|places|wild\s+predictions)'
    r'|time\s+capsule|trends?|predictions?|what\s+to\s+know'
    r')\b', re.I)
OPINION_TEXT_RE = re.compile(
    r'\b(?:critics?\s+hate|you\s+should|opinion|commentary|analysis|'
    r'editorial|column|essay|the\s+case\s+for|in\s+defence|farewell|'
    r'redemption\s+arc|farrago|nostalgia|has\s+made\s+me|cachet|'
    r'postcode\s+lottery\s+behind|behind\s+the\s+[^.!?]{0,50}\b(?:bills?|costs?|numbers?|prices?)|'
    r'how\s+[^.!?]{0,70}\bwon\b|why\s+[^.!?]{0,70}\b(?:is|are|should|will|would|can|matters?)\b|'
    r'taking\s+[^.!?]{0,60}\s+for\s+granted|what\s+it\s+means|explainer|'
    r'explained|the\s+big\s+picture|verdict|i\s+learned|in\s+my\s+view)\b', re.I)
OPINION_SECTION_RE = re.compile(
    r'\b(?:opinion|analysis|comment|commentary|editorial|column|review|'
    r'explainer|inquirer)\b', re.I)

ACTION_RES = {
    'injury': re.compile(
        r'\b(?:injur\w*|fracture|surgery|hospitali[sz]ed|hurt|collision)\b', re.I),
    'retirement': re.compile(r'\bretir(?:e|es|ed|ement)\b', re.I),
    'death': re.compile(
        r'\b(?:died|dies|dead|death|killed|fatal|murdered)\b', re.I),
    'charge': re.compile(r'\b(?:charged|charge|accused|arrested)\b', re.I),
    'strike': re.compile(
        r'\b(?:strike|strikes|bomb|bombed|attack|attacks|missile)\b', re.I),
    'breach': re.compile(r'\b(?:breach|hack|hacked|cyber ?attack)\b', re.I),
    'match': re.compile(
        r'\b(?:match|matchday| v | vs |beat|beats|won|win|lift)\b', re.I),
    'rescue': re.compile(r'\b(?:rescue|rescued|saved|found)\b', re.I),
}

_PLACE_WORDS = sorted(
    {normalize_place_key(k).replace('_', ' ') for k in PLACE_PARENT if k},
    key=len, reverse=True)
PLACE_RE = re.compile(
    r'\b(?:' + '|'.join(re.escape(x) for x in _PLACE_WORDS) + r')\b', re.I)
START_RE = re.compile(
    r'^(?:in|at|on|near|from|outside|across|inside)?\s*'
    r"([A-Z][A-Za-z’'\-]+(?:\s+[A-Z][A-Za-z’'\-]+){0,2})", re.I)
PROPER_TOKEN_RE = re.compile(r"\b[A-Z][A-Za-z’'\-]{2,}\b")
GENERIC_START = {
    'the', 'a', 'an', 'this', 'that', 'he', 'she', 'it', 'they', 'we', 'i',
    'but', 'and', 'so', 'in', 'on', 'at', 'after', 'before', 'when', 'while',
    'as', 'more', 'one', 'two', 'three', 'other', 'police', 'officials',
    'authorities', 'mr', 'ms', 'dr', 'president', 'prime', 'foreign',
    'defence', 'defense', 'health', 'fire', 'emergency', 'local', 'state',
    'federal', 'government', 'court', 'his', 'her', 'their', 'its', 'there',
    'here', 'meanwhile', 'however', 'earlier', 'later', 'yesterday', 'today',
}
STOP_PROPER = {
    'The', 'This', 'That', 'These', 'Those', 'Monday', 'Tuesday',
    'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday', 'January',
    'February', 'March', 'April', 'May', 'June', 'July', 'August',
    'September', 'October', 'November', 'December', 'Australian',
    'Australia', 'New', 'South', 'North', 'West', 'East', 'Police',
    'Government', 'Prime', 'Minister', 'President', 'Court', 'Mr', 'Ms',
    'Mrs', 'Dr', 'But', 'And', 'After', 'Before', 'When', 'While', 'As',
    'In', 'On', 'At', 'From', 'For', 'With', 'By', 'To', 'Of', 'It', 'He',
    'She', 'They', 'We', 'I', 'A', 'An', 'There', 'Here', 'However',
    'Meanwhile', 'Earlier', 'Later', 'Today', 'Yesterday', 'One', 'Two',
    'Three',
}
DEMONYM_END = ('ian', 'ish', 'an', 'ese', 'i')


def _features(doc):
    title = doc.get('title') or ''
    summary = doc.get('summary') or ''
    body = doc.get('body') or ''
    text = ' '.join([title, summary, body])
    markers = sorted({m.group(0).lower() for m in TITLE_MARK_RE.finditer(title)})
    proper = sorted({w for w in PROPER_TOKEN_RE.findall(text)
                     if w not in STOP_PROPER})
    actions = sorted({k for k, rx in ACTION_RES.items() if rx.search(text)})
    places = sorted({m.group(0).lower() for m in PLACE_RE.finditer(text)})
    paras = [p.strip() for p in re.split(r'\n\s*\n+', body) if p.strip()]
    if len(paras) < 2:
        paras = [p.strip() for p in body.split('\n') if p.strip()]
    starts = []
    named = set()
    for para in paras:
        if para.lower().startswith(('what we know', 'read more',
                                    'continue reading', 'sign up',
                                    'follow us')):
            continue
        m = START_RE.match(para)
        if not m:
            continue
        token = m.group(1).strip()
        low = token.lower()
        first = low.split()[0].strip("'’s")
        if first in GENERIC_START or low in GENERIC_START:
            continue
        starts.append(low)
        if any(re.search(r'\b' + re.escape(pk) + r'\b', low)
               for pk in _PLACE_WORDS if pk):
            named.add(low)
        elif len(token.split()) >= 2 or token.endswith(('’s', "'s")):
            named.add(low)
        elif not first.endswith(DEMONYM_END):
            named.add(low)
    title_summary = ' '.join([title, summary])
    quiz_rule = bool(QUIZ_RE.search(title))
    listicle_rule = bool(LISTICLE_RE.search(title))
    piece_type = str(doc.get('pieceType') or '').strip().lower()
    section = ' '.join([str(doc.get('section') or ''),
                        str(doc.get('sectionRaw') or '')])
    opinion_rule = (piece_type in ('opinion', 'analysis')
                    or bool(OPINION_SECTION_RE.search(section))
                    or bool(OPINION_TEXT_RE.search(title_summary)))
    return {
        'markers': markers,
        'quizRule': quiz_rule,
        'listicleRule': listicle_rule,
        'opinionAnalysisRule': opinion_rule,
        'nonEventRulesTitle': ([r for r, ok in (
            ('quiz', quiz_rule), ('listicle', listicle_rule),
            ('opinion_analysis', opinion_rule)) if ok]),
        'properCount': len(proper),
        'properSample': proper[:15],
        'actions': actions,
        'placeCount': len(places),
        'places': places[:15],
        'paragraphs': len(paras),
        'namedStarts': sorted(named),
        'distinctStarts': sorted(set(starts)),
    }


def outlet_medians(documents):
    """Median distinct proper-noun count per outlet over the corpus."""
    by_outlet = collections.defaultdict(list)
    for doc in documents or []:
        feat = _features(doc)
        by_outlet[str(doc.get('outlet') or '')].append(feat['properCount'])
    all_counts = [x for vals in by_outlet.values() for x in vals]
    global_median = statistics.median(all_counts) if all_counts else 0
    return {o: statistics.median(vals) for o, vals in by_outlet.items()}, global_median


def score_documents(documents, medians=None):
    """Return {id: info} plus metadata for every document.

    info: id, title, outlet, score, isDigest, reasons, features.
    """
    docs = list(documents or [])
    if medians is None:
        medians, global_median = outlet_medians(docs)
    else:
        global_median = statistics.median(list(medians.values())) if medians else 0
    out = {}
    for doc in docs:
        feat = _features(doc)
        median = medians.get(str(doc.get('outlet') or ''), global_median)
        score = 0
        reasons = []
        if feat['markers']:
            score += 4
            reasons.append('title_marker:' + ','.join(feat['markers']))
        many_anchors = feat['properCount'] >= max(8, median * 1.8)
        if many_anchors:
            score += 2
            reasons.append(
                'many_anchors:%d>=%.1f' % (feat['properCount'],
                                           max(8, median * 1.8)))
        actions_places = len(feat['actions']) >= 3 and feat['placeCount'] >= 2
        if actions_places:
            score += 2
            reasons.append(
                'many_actions_places:%d,%d' % (len(feat['actions']),
                                               feat['placeCount']))
        body_list = len(feat['namedStarts']) >= 3 and feat['paragraphs'] >= 4
        if body_list:
            score += 2
            reasons.append('body_list:%d' % len(feat['namedStarts']))
        is_digest = bool(feat['markers']) and score >= 6
        non_event_rules = list(feat.get('nonEventRulesTitle') or [])
        if is_digest:
            non_event_rules.append('digest')
        is_non_event = bool(non_event_rules)
        out[doc.get('id')] = {
            'id': doc.get('id'),
            'title': doc.get('title') or '',
            'outlet': doc.get('outlet') or '',
            'score': score,
            'isDigest': is_digest,
            'isNonEvent': is_non_event,
            'nonEventRules': sorted(set(non_event_rules)),
            'reasons': reasons,
            'features': feat,
        }
    meta = {
        'totalArticles': len(docs),
        'outletMedians': medians,
        'globalMedian': global_median,
        'digestCount': sum(1 for v in out.values() if v['isDigest']),
        'nonEventCount': sum(1 for v in out.values() if v['isNonEvent']),
    }
    return out, meta


def digest_ids(documents, medians=None):
    scored, _meta = score_documents(documents, medians=medians)
    return {k for k, v in scored.items() if v.get('isDigest')}


def counts_by_outlet(scored, documents):
    totals = collections.Counter(str(d.get('outlet') or '') for d in documents)
    digests = collections.Counter(
        str(d.get('outlet') or '') for d in documents
        if (scored.get(d.get('id')) or {}).get('isDigest'))
    return {
        outlet: {'digests': int(digests.get(outlet, 0)),
                 'articles': int(total),
                 'share': round(digests.get(outlet, 0) / total, 4) if total else 0.0}
        for outlet, total in sorted(totals.items())
    }
