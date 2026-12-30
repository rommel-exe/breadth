#!/usr/bin/env python3
"""Plain-text TF-IDF similarity over stored headline and summary.

Standard library only.  No embeddings service and no network.  The module is
intended as a candidate generator: callers still apply field agreement and
the existing guard before any merge.

Normalisation removes outlet boilerplate (outlet name/id, live/updated/
exclusive labels, common feed tails), date words and common stop words.
"""
from __future__ import annotations

import math
import re

OUTLET_NAMES = {
    'advertiser': ('the advertiser', 'advertiser', 'adelaidenow'),
    'afr': ('australian financial review', 'afr', 'afrcom'),
    'canberra-times': ('canberra times', 'the canberra times', 'canberratimes'),
    'courier-mail': ('courier mail', 'the courier mail', 'couriermail'),
    'daily-telegraph': ('daily telegraph', 'the daily telegraph', 'dailytelegraph'),
    'guardian-au': ('guardian australia', 'the guardian', 'guardian'),
    'herald-sun': ('herald sun', 'the herald sun', 'heraldsun'),
    'mercury': ('the mercury', 'mercury', 'mercury tasmania'),
    'smh': ('sydney morning herald', 'smh', 'smhcom'),
    'the-age': ('the age', 'theage'),
    'the-australian': ('the australian', 'theaustralian'),
    'the-west-australian': ('the west australian', 'thewest', 'west australian'),
}

MONTHS = (
    'january', 'february', 'march', 'april', 'may', 'june',
    'july', 'august', 'september', 'october', 'november', 'december',
    'jan', 'feb', 'mar', 'apr', 'jun', 'jul', 'aug', 'sep', 'sept',
    'oct', 'nov', 'dec',
)
WEEKDAYS = (
    'monday', 'tuesday', 'wednesday', 'thursday', 'friday',
    'saturday', 'sunday', 'mon', 'tue', 'tues', 'wed', 'thu', 'thur',
    'thurs', 'fri', 'sat', 'sun',
)
DATE_WORDS = set(MONTHS) | set(WEEKDAYS) | {
    'today', 'yesterday', 'tomorrow', 'tonight', 'morning', 'afternoon',
    'evening', 'weekend', 'week', 'month', 'year', 'date', 'updated',
    'update', 'updates', 'latest', 'new', 'breaking',
}
STOP_WORDS = {
    'the', 'a', 'an', 'and', 'or', 'but', 'if', 'then', 'than', 'so',
    'of', 'to', 'in', 'on', 'for', 'at', 'by', 'with', 'from', 'as',
    'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have',
    'had', 'do', 'does', 'did', 'will', 'would', 'can', 'could', 'may',
    'might', 'this', 'that', 'these', 'those', 'it', 'its', "it's",
    'he', 'she', 'they', 'we', 'you', 'his', 'her', 'their', 'our',
    'not', 'no', 'yes', 'after', 'before', 'over', 'under', 'about',
    'into', 'out', 'up', 'down', 'more', 'most', 'less', 'least',
    'says', 'said', 'say', 'told', 'according', 'also', 'just', 'how',
    'why', 'what', 'who', 'where', 'when', 'while', 'during', 'amid',
    'via', 'per', 'off', 'all', 'any', 'some', 'one', 'two', 'three',
}
SELECTED_THRESHOLD = 0.7
BOILERPLATE_PHRASES = (
    'continue reading', 'continue reading the main story', 'read more',
    'read the full story', 'full story', 'full article', 'click here',
    'subscribe now', 'subscribe today', 'subscribe to', 'sign up',
    'sign up for', 'follow us', 'follow us on', 'download the app',
    'download our app', 'listen to the podcast', 'watch the video',
    'watch full', 'live updates', 'live blog', 'live coverage',
    'breaking news', 'the latest breaking news', 'latest news',
    'exclusive:', 'exclusive', 'updated:', 'updated', 'update:',
    'live:', 'live', 'watch:', 'watch', 'read:', 'read',
    'story continues', 'advertisement', 'share this article',
    'share on facebook', 'share on twitter', 'related articles',
    'related topics', 'all rights reserved', 'image:', 'photo:',
    'picture:', 'video:', 'opinion:', 'analysis:',
)
BOILERPLATE_WORDS = {
    'live', 'updated', 'update', 'updates', 'exclusive', 'watch', 'read',
    'breaking', 'latest', 'news', 'story', 'article', 'subscribe',
    'subscription', 'signup', 'newsletter', 'podcast', 'video', 'photo',
    'photos', 'gallery', 'advertisement', 'share', 'facebook', 'twitter',
    'app', 'download', 'listen', 'click', 'here', 'more', 'full',
    'continues', 'continued', 'staff', 'writer', 'reporter', 'correspondent',
    'wire', 'agency', 'source', 'sources', 'image', 'picture', 'copyright',
    'rights', 'reserved', 'related', 'topics', 'opinion', 'analysis',
}


def outlet_phrases(outlet=None, outlet_name=None):
    phrases = set()
    if outlet_name:
        phrases.add(str(outlet_name).lower().strip())
    if outlet:
        key = str(outlet).lower().strip()
        phrases.add(key)
        phrases.add(key.replace('-', ' '))
        phrases.add(key.replace('-', ''))
        for item in OUTLET_NAMES.get(key, ()):
            phrases.add(item)
    return sorted((p for p in phrases if p and len(p) > 1), key=len, reverse=True)


def normalize_text(text, outlet=None, outlet_name=None):
    """Return normalised token list from headline/summary text."""
    low = str(text or '').lower().replace('’', "'")
    low = re.sub(r'<[^>]+>', ' ', low)
    # Remove full URLs and e-mail-like tokens.
    low = re.sub(r'https?://\S+', ' ', low)
    low = re.sub(r'\b[\w.+-]+@[\w.-]+\.\w+\b', ' ', low)
    # Remove outlet names and boilerplate phrases before tokenisation.
    for phrase in outlet_phrases(outlet, outlet_name):
        low = re.sub(r'\b' + re.escape(phrase) + r'\b', ' ', low)
    for phrase in sorted(BOILERPLATE_PHRASES, key=len, reverse=True):
        low = re.sub(r'\b' + re.escape(phrase) + r'\b', ' ', low)
    # Remove date forms and numbers tied to dates.
    months = '|'.join(MONTHS)
    low = re.sub(r'\b\d{4}-\d{1,2}-\d{1,2}\b', ' ', low)
    low = re.sub(r'\b\d{1,2}(?:st|nd|rd|th)?\s+(?:' + months + r')\b', ' ', low)
    low = re.sub(r'\b(?:' + months + r')\s+\d{1,2}(?:st|nd|rd|th)?\b', ' ', low)
    low = re.sub(r'\b(?:19|20)\d{2}\b', ' ', low)
    tokens = []
    for tok in re.findall(r"[a-z0-9]+(?:'[a-z]+)?", low):
        tok = tok.strip("'")
        if not tok or len(tok) < 2:
            continue
        if tok in STOP_WORDS or tok in BOILERPLATE_WORDS or tok in DATE_WORDS:
            continue
        if tok.isdigit():
            # Keep meaningful numbers (scores, counts), drop lone 1-2 digit
            # day/time fragments only if they look like a year already removed.
            continue
        tokens.append(tok)
    return tokens


class TfidfModel:
    """TF-IDF vectors and cosine similarity over token documents."""

    def __init__(self, token_docs):
        self.docs = [list(d) for d in token_docs]
        self.n_docs = max(1, len(self.docs))
        df = {}
        for doc in self.docs:
            for tok in set(doc):
                df[tok] = df.get(tok, 0) + 1
        self.idf = {
            tok: math.log((self.n_docs + 1.0) / (count + 1.0)) + 1.0
            for tok, count in df.items()
        }
        self.vectors = []
        self.norms = []
        for doc in self.docs:
            tf = {}
            for tok in doc:
                tf[tok] = tf.get(tok, 0) + 1
            vec = {
                tok: (1.0 + math.log(count)) * self.idf.get(tok, 1.0)
                for tok, count in tf.items()
            }
            norm = math.sqrt(sum(v * v for v in vec.values()))
            self.vectors.append(vec)
            self.norms.append(norm)

    def similarity(self, i, j):
        if i == j:
            return 1.0 if self.norms[i] > 0 else 0.0
        va, vb = self.vectors[i], self.vectors[j]
        if self.norms[i] == 0 or self.norms[j] == 0:
            return 0.0
        if len(va) > len(vb):
            va, vb = vb, va
        dot = sum(weight * vb.get(tok, 0.0) for tok, weight in va.items())
        return dot / (self.norms[i] * self.norms[j])


def build_model(docs):
    """Build a TF-IDF model from documents of text or token dicts.

    Each doc can be a string or a dict {'text': ..., 'outlet': ...,
    'outletName': ...}.
    """
    token_docs = []
    for doc in docs:
        if isinstance(doc, dict):
            text = doc.get('text') or ''
            outlet = doc.get('outlet')
            outlet_name = doc.get('outletName') or doc.get('outlet_name')
            if text.strip():
                text = text + ' ' + str(doc.get('title') or '')
            token_docs.append(normalize_text(text, outlet, outlet_name))
        elif isinstance(doc, (list, tuple)):
            token_docs.append(list(doc))
        else:
            token_docs.append(normalize_text(str(doc or '')))
    return TfidfModel(token_docs)


def similarity_pair(text_a, text_b, background=None, outlet_a=None,
                    outlet_b=None, outlet_name_a=None, outlet_name_b=None):
    """Convenience similarity for two texts with optional background docs."""
    background = list(background or [])
    docs = [
        {'text': text_a, 'outlet': outlet_a, 'outletName': outlet_name_a},
        {'text': text_b, 'outlet': outlet_b, 'outletName': outlet_name_b},
    ] + [{'text': str(x)} for x in background]
    model = build_model(docs)
    return model.similarity(0, 1)
