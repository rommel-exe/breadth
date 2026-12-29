"""Measure the Stage 2A event-record patterns and the current live grouping.

Reads tests/event_2a_labelled.json and collector/actions.json. Uses a cached
read-only snapshot of live data in /tmp/live_shards (or fetches it with
--fetch). Writes docs/event-2a-ceiling.json and prints the summary.
"""
import argparse
import collections
import concurrent.futures
import datetime as dt
import json
import os
import re
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_URL = 'https://rommel-exe.github.io/breadth/data/'


def load_live(cache_dir, fetch=False):
    idx_path = os.path.join(cache_dir, 'index.json')
    if fetch or not os.path.exists(idx_path):
        urllib.request.urlretrieve(LIVE_URL + 'index.json', idx_path)
    idx = json.load(open(idx_path))
    shard_dir = os.path.join(cache_dir, 'shards')
    os.makedirs(shard_dir, exist_ok=True)

    def get(s):
        p = os.path.join(shard_dir, s['file'].replace('/', '__'))
        if fetch or not os.path.exists(p):
            urllib.request.urlretrieve(LIVE_URL + s['file'], p)
        return p

    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        list(ex.map(get, idx['shards']))
    stories, articles = [], []
    for s in idx['shards']:
        d = json.load(open(os.path.join(shard_dir, s['file'].replace('/', '__'))))
        for st in d['stories']:
            st = dict(st)
            st['_shard'] = s['file']
            stories.append(st)
        articles.extend(d['articles'])
    art_by_link = {a['link']: a for a in articles}
    story_by_id = {st['id']: st for st in stories}
    return idx, stories, articles, art_by_link, story_by_id


def norm_key(text):
    text = re.sub(r'[^a-z0-9 ]+', ' ', (text or '').lower())
    stop = {'the', 'a', 'an', 'of', 'in', 'on', 'at', 'to', 'for', 'and', 'at', 'near', 'off', 'outside', 'from'}
    toks = [t for t in text.split() if t and t not in stop]
    return ' '.join(toks[:6])


MONTHS = {m: i for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july',
                                      'august', 'september', 'october', 'november', 'december'], 1)}


def parse_day(text, published):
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


def day_distance(a, b):
    try:
        da = dt.date.fromisoformat(a)
        db = dt.date.fromisoformat(b)
        return abs((da - db).days)
    except ValueError:
        return 999


def sentences(text):
    parts = re.split(r'(?<=[.!?])\s+', (text or '').replace('\n', ' ').strip())
    return [p.strip() for p in parts if p.strip()]


PLACE_STOP = {'the', 'a', 'an', 'this', 'that', 'his', 'her', 'their', 'new', 'south', 'north', 'west', 'east'}
GENERIC_SUBJECT = {'man', 'woman', 'boy', 'girl', 'teen', 'teenager', 'child', 'passenger', 'driver', 'family',
                    'worker', 'workers', 'couple', 'people', 'police', 'officer', 'suspect', 'passengers',
                    'swimmers', 'residents', 'fans', 'victims', 'soldiers', 'civilians'}
NOT_ENTITY = {'boxing day', 'christmas', 'christmas day', 'new year', 'friday', 'sunday', 'monday', 'tuesday',
              'wednesday', 'thursday', 'saturday', 'sunday.'}


def make_record(article, actions):
    title = article.get('title') or ''
    summary = article.get('summary') or ''
    text = (title + '. ' + summary).strip('. ')
    sent_list = sentences(title + '. ' + summary)
    for act in actions:
        if not re.search(act['actionRegex'], text, re.I):
            continue
        subj = None
        subj_match = None
        for srx in act['subjectRegexes']:
            m = re.search(srx, text)
            if m and m.groupdict().get('subject'):
                cand = m.group('subject').strip(" ,.;:'’")
                if len(cand) >= 2 and cand.lower() not in {'the', 'a', 'an'}:
                    subj, subj_match = cand, m
                    break
        if not subj:
            continue
        if subj.lower() in NOT_ENTITY:
            continue
        num = None
        unit = None
        nm = re.search(act['numberRegex'], text)
        if nm:
            num = nm.groupdict().get('number')
            unit = nm.groupdict().get('unit')
        place = None
        pm = re.search(act['placeRegex'], text)
        if pm:
            p = pm.groupdict().get('place', '').strip(" ,.;:'’")
            toks = p.split()
            if toks and toks[0].lower() not in PLACE_STOP and len(toks) <= 4:
                place = p
        if subj.lower() in GENERIC_SUBJECT and not place:
            continue
        day, day_src = parse_day(text, article.get('published'))
        # Proof sentence: one verbatim sentence that holds the subject and action cue.
        proof = None
        for s in sent_list:
            if subj.lower() in s.lower() and re.search(act['actionRegex'], s, re.I):
                proof = s
                break
        return {
            'action': act['id'], 'subject': subj, 'subjectKey': norm_key(subj),
            'number': num, 'unit': unit, 'place': place, 'placeKey': norm_key(place) if place else '',
            'day': day, 'daySource': day_src, 'proof': proof,
            'proofOk': proof is not None,
            'article': article.get('link'), 'outlet': article.get('outlet'),
        }
    return None


def compatible(a, b):
    if a['action'] != b['action'] or a['subjectKey'] != b['subjectKey']:
        return False
    if a['placeKey'] and b['placeKey'] and a['placeKey'] != b['placeKey']:
        return False
    if a['day'] and b['day'] and day_distance(a['day'], b['day']) > 1:
        return False
    return True


def cluster(records):
    groups = []
    for rec in records:
        placed = False
        for g in groups:
            if any(compatible(rec, other) for other in g):
                g.append(rec)
                placed = True
                break
        if not placed:
            groups.append([rec])
    return groups


def group_facts(g):
    outlets = {r['outlet'] for r in g}
    proof_outlets = {r['outlet'] for r in g if r['proofOk']}
    has_fact1 = len(outlets) >= 2 and len(proof_outlets) >= 2
    # second fact: a number+unit or place or day shared by >=2 outlets with a proof sentence
    def shared(field):
        vals = collections.defaultdict(set)
        for r in g:
            v = r.get(field)
            if v:
                vals[v].add(r['outlet'])
        return any(len(v) >= 2 for v in vals.values())
    fact2 = has_fact1 and (shared('number') or shared('place') or shared('day'))
    return len(outlets) >= 2, has_fact1, fact2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default='/tmp/live_cache')
    ap.add_argument('--fetch', action='store_true')
    args = ap.parse_args()
    if not os.path.exists(os.path.join(args.cache, 'index.json')) and os.path.exists('/tmp/live_index.json'):
        os.makedirs(args.cache, exist_ok=True)
        import shutil
        shutil.copy('/tmp/live_index.json', os.path.join(args.cache, 'index.json'))
        os.makedirs(os.path.join(args.cache, 'shards'), exist_ok=True)
        for f in os.listdir('/tmp/live_shards'):
            shutil.copy(os.path.join('/tmp/live_shards', f), os.path.join(args.cache, 'shards', f))
    idx, stories, articles, art_by_link, story_by_id = load_live(args.cache, args.fetch)
    actions = json.load(open(os.path.join(ROOT, 'collector/actions.json')))['actions']
    lab = json.load(open(os.path.join(ROOT, 'tests/event_2a_labelled.json')))
    art2g = {}
    for g in lab['groups']:
        for l in g['articleLinks']:
            art2g[l] = g['id']

    # ---- Current live grouping score against hand labels ----
    sample_ids = set(lab['sample']['storyIds'])
    observed = {}
    for sid in sample_ids:
        st = story_by_id.get(sid)
        if st:
            observed[sid] = [l for l in (st.get('articleLinks') or []) if l in art2g]
    link2card = {l: sid for sid, ls in observed.items() for l in ls}
    multi_art_groups = [g for g in lab['groups'] if len(g['articleLinks']) >= 2]
    split = []
    for g in multi_art_groups:
        cards = {link2card.get(l, '?') for l in g['articleLinks']}
        if len(cards) > 1:
            split.append({'groupId': g['id'], 'articles': len(g['articleLinks']), 'cards': sorted(cards)})
    same_pairs = all_pairs = 0
    impure = []
    wrong_total = 0
    for sid, ls in observed.items():
        c = collections.Counter(art2g[l] for l in ls)
        if len(c) > 1:
            wrong = len(ls) - max(c.values())
            wrong_total += wrong
            impure.append({'storyId': sid, 'articles': len(ls), 'groups': dict(c), 'wrongArticles': wrong})
        n = len(ls)
        all_pairs += n * (n - 1) // 2
        for v in c.values():
            same_pairs += v * (v - 1) // 2
    recall_groups = (len(multi_art_groups) - len(split)) / len(multi_art_groups)
    precision_pairs = same_pairs / all_pairs
    grouping_score = {
        'storyCards': len(observed), 'articleCount': sum(len(v) for v in observed.values()),
        'labelledGroups': len(lab['groups']),
        'multiArticleGroups': len(multi_art_groups),
        'splitGroups': len(split), 'recallGroups': round(recall_groups, 4),
        'splitExamples': sorted(split, key=lambda x: -x['articles'])[:3],
        'impureCards': len(impure), 'wrongArticles': wrong_total,
        'precisionPairs': round(precision_pairs, 4),
        'precisionExamples': sorted(impure, key=lambda x: -x['wrongArticles'])[:3],
        'splitGroupArticles': sum(x['articles'] for x in split),
    }

    # ---- Pattern records over all live articles ----
    records = {}
    reason_counts = collections.Counter()
    for art in articles:
        rec = make_record(art, actions)
        if rec:
            records[art['link']] = rec
            if not rec['proofOk']:
                reason_counts['record_without_proof_sentence'] += 1
        else:
            title_summary = (art.get('title') or '') + ' ' + (art.get('summary') or '')
            any_action = any(re.search(a['actionRegex'], title_summary, re.I) for a in actions)
            reason_counts['action_cue_but_no_typed_subject' if any_action else 'no_action_pattern'] += 1

    # ---- Live corpus ceiling ----
    live_groups = cluster(list(records.values()))
    pred_multi = [g for g in live_groups if group_facts(g)[0]]
    live_cards = [st for st in stories if st.get('outletCount', 1) >= 2 and not st.get('sameOwnerCopy')
                  and not st.get('syndicated') and not st.get('nonNews') and (st.get('copyCount') or 0) >= 2]
    covered_one = covered_all = covered_same = 0
    for st in live_cards:
        links = [l for l in (st.get('articleLinks') or []) if l in records]
        if links:
            covered_one += 1
        all_links = st.get('articleLinks') or []
        if all_links and len(links) == len(all_links):
            covered_all += 1
            keys = set()
            for l in links:
                keys.add(records[l]['action'] + '|' + records[l]['subjectKey'])
            if len(keys) == 1:
                covered_same += 1
    # ---- labelled-set ceiling ----
    lab_articles = [art_by_link[l] for l in art2g if l in art_by_link]
    lab_records = {l: records[l] for l in art2g if l in records}
    lab_groups = lab['groups']
    lab_one = lab_all = lab_pure = 0
    lab_group_records = {}
    for g in lab_groups:
        links = [l for l in g['articleLinks'] if l in lab_records]
        if links:
            lab_one += 1
        if len(links) == len(g['articleLinks']) and links:
            lab_all += 1
            keys = {(lab_records[l]['action'], lab_records[l]['subjectKey']) for l in links}
            if len(keys) == 1:
                lab_pure += 1
            lab_group_records[g['id']] = [lab_records[l] for l in links]
    lab_rec_clusters = cluster(list(lab_records.values()))
    lab_multi = [g for g in lab_rec_clusters if group_facts(g)[0]]
    lab_pred_pure = 0
    lab_pred_article_total = 0
    lab_pred_article_pure = 0
    for g in lab_multi:
        true_groups = {art2g.get(r['article']) for r in g}
        lab_pred_article_total += len(g)
        if len(true_groups) == 1:
            lab_pred_pure += 1
            lab_pred_article_pure += len(g)
    lab_pred_article_total = max(1, lab_pred_article_total)
    # Coverage per labelled multi-article group / multi-outlet group
    lab_multi_outlet_groups = [g for g in lab_groups if len({a['outlet'] for l in g['articleLinks'] if (a := art_by_link.get(l))}) >= 2]
    lab_mo_one = lab_mo_all = lab_mo_same = 0
    for g in lab_multi_outlet_groups:
        links = [l for l in g['articleLinks'] if l in lab_records]
        if links:
            lab_mo_one += 1
        if len(links) == len(g['articleLinks']) and links:
            lab_mo_all += 1
            keys = {(lab_records[l]['action'], lab_records[l]['subjectKey']) for l in links}
            if len(keys) == 1:
                lab_mo_same += 1
    # uncovered labelled groups summary
    uncovered_groups = [g for g in lab_groups if not any(l in lab_records for l in g['articleLinks'])]
    uncovered_by_action = collections.Counter(g['action'] for g in uncovered_groups)
    uncovered_news = [g for g in uncovered_groups if g['action'] != 'none']
    uncovered_non_news = [g for g in uncovered_groups if g['action'] == 'none']

    result = {
        'liveUpdated': idx.get('updated'),
        'liveStoryCount': len(stories),
        'liveArticleCount': len(articles),
        'liveCleanMultiOutletCards': len(live_cards),
        'groupingScore': grouping_score,
        'patternCeiling': {
            'articles': len(articles),
            'articlesCovered': len(records),
            'articleCoverage': round(len(records) / len(articles), 4),
            'proofOkArticles': sum(1 for r in records.values() if r['proofOk']),
            'liveMultiOutletCards': len(live_cards),
            'liveCardsCoveredAtLeastOne': covered_one,
            'liveCardsCoveredAllArticles': covered_all,
            'liveCardsAllArticlesSamePatternKey': covered_same,
            'predictedGroups': len(live_groups),
            'storiesGrouped': len(pred_multi),
            'cardsWithOneAgreedFact': sum(1 for g in pred_multi if group_facts(g)[1]),
            'cardsWithTwoAgreedFacts': sum(1 for g in pred_multi if group_facts(g)[2]),
            'unmatchedReasons': dict(reason_counts),
            'recordsByAction': dict(collections.Counter(r['action'] for r in records.values())),
            'labelledArticles': len(lab_articles),
            'labelledArticlesCovered': len(lab_records),
            'labelledArticleCoverage': round(len(lab_records) / max(1, len(lab_articles)), 4),
            'labelledGroups': len(lab_groups),
            'labelledGroupsAtLeastOneArticleCovered': lab_one,
            'labelledGroupsAllArticlesCovered': lab_all,
            'labelledGroupsAllArticlesSamePatternKey': lab_pure,
            'labelledMultiOutletGroups': len(lab_multi_outlet_groups),
            'labelledMultiOutletAtLeastOne': lab_mo_one,
            'labelledMultiOutletAllArticlesCovered': lab_mo_all,
            'labelledMultiOutletAllSamePatternKey': lab_mo_same,
            'labelledPredictedStoriesGrouped': len(lab_multi),
            'labelledPredictedMultiOutletGroupsPure': lab_pred_pure,
            'labelledPredictedMultiOutletGroupPurity': round(lab_pred_pure / max(1, len(lab_multi)), 4),
            'labelledPredictedArticlePurity': round(lab_pred_article_pure / lab_pred_article_total, 4),
            'labelledCardsWithOneAgreedFact': sum(1 for g in lab_multi if group_facts(g)[1]),
            'labelledCardsWithTwoAgreedFacts': sum(1 for g in lab_multi if group_facts(g)[2]),
            'labelledUncoveredGroups': len(uncovered_groups),
            'labelledUncoveredNewsGroups': len(uncovered_news),
            'labelledUncoveredNonNewsGroups': len(uncovered_non_news),
            'labelledUncoveredByAction': dict(uncovered_by_action),
        },
    }
    out_path = os.path.join(ROOT, 'docs/event-2a-ceiling.json')
    open(out_path, 'w').write(json.dumps(result, indent=1, ensure_ascii=False))
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
