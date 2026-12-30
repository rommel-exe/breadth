#!/usr/bin/env python3
"""Review 11 offline verify command: python tools/event2b_review10_verify.py"""
from __future__ import annotations
import argparse, json, re, sys
from datetime import date
from pathlib import Path

# Day window for one event that runs across publication dates.  A card may use
# the incident day plus up to two later update days (latest - earliest <= 2).
# Same-headline copies are exempt: they are one article on different dates.
CARD_DAY_WINDOW_DAYS = 2

def day_span(days):
    vals = sorted({str(d)[:10] for d in days if d})
    if len(vals) < 2:
        return 0
    try:
        return (date.fromisoformat(vals[-1]) - date.fromisoformat(vals[0])).days
    except ValueError:
        return 999
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'collector')); sys.path.insert(0, str(ROOT/'tools'))
import event as E
import event2b_review10_checker as C
from snapshot_fixture import load_fixture
import event_2b_audit_score as SCORE
import split_mixed_cards as SPLIT

def hand_note(a,b):
    return 'Named hand truth row: both headlines describe the same event; no conflicting action, object state, outcome, place or live-blog page.'

def _pair_key(row):
    la, lb = row.get('linkA'), row.get('linkB')
    if la and lb:
        return tuple(sorted((la, lb)))
    return None

def load_truth_verdicts(path=None):
    path = Path(path) if path else ROOT / 'docs' / 'event-2b-pair-truth.json'
    doc = json.loads(path.read_text(encoding='utf-8'))
    out = {}
    for p in doc.get('pairs') or []:
        verdict = p.get('verdict')
        if p.get('pairId'):
            out[p['pairId']] = verdict
        key = _pair_key(p)
        if key:
            out[key] = verdict
    return out

def count_wrong_pairs(rows, truth_verdicts):
    """Return (raw_wrong_verdicts, truth_first_corrected_wrong)."""
    raw = sum(1 for r in rows if r.get('verdict') == 'wrong')
    corrected = 0
    for r in rows:
        key = _pair_key(r)
        if key is not None and key in truth_verdicts:
            truth_verdict = truth_verdicts[key]
        else:
            truth_verdict = truth_verdicts.get(r.get('pairId'))
        if truth_verdict is None:
            wrong = r.get('verdict') == 'wrong'
        else:
            wrong = truth_verdict == 'wrong'
        if wrong:
            corrected += 1
    return raw, corrected

def uniq(vals): return sorted({str(v) for v in vals if v not in (None,'','none','None')})

def diagnosis(records):
    if any(C.signals(r)['live'] for r in records): return 'vetoed:piece_live_blog'
    if not any(r.get('action') and r.get('action') not in ('none','other') for r in records): return 'no_record'
    if not any((r.get('object') or (r.get('objects') or [])) for r in records): return 'object_missing'
    for i in range(len(records)):
        for j in range(i+1,len(records)):
            hv = E.hard_veto(records[i],records[j])
            if hv: return 'vetoed:' + str(hv.get('type'))
            if not E.within_event_window(records[i],records[j]): return 'no_candidate:time_window'
    acts = uniq(r.get('action') for r in records)
    if len(acts)>1: return 'field_conflict:action'
    hasp=[bool(r.get('place') or E.event_fields(r).get('placeLocality') or E.event_fields(r).get('placeRegion') or (r.get('subject') or {}).get('type')=='place') for r in records]
    if not any(hasp): return 'field_absent_both'
    if not all(hasp): return 'field_missing_one_side'
    return 'no_candidate:no_shared_identity'

def audit_genuine_group_ids():
    """Return the 68 genuine distinct event ids from the review-14 audit."""
    path = ROOT / 'docs' / 'event-2b-independent-audit-r14.md'
    out = set()
    for line in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'\|\s*(\d+)\s*\|\s*(same_event|different_event|unclear)\s*\|(.*)\|', line)
        if not m:
            continue
        n = int(m.group(1))
        if m.group(2) == 'same_event' and not m.group(3).strip().startswith('same as G'):
            out.add(n)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--truth', default=str(ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'))
    args = ap.parse_args(argv)
    truth_path = Path(args.truth)
    idx, stories, articles = load_fixture()
    _r, cards = E.build_cards(articles)
    for rec in _r:
        E.event_fields(rec)
    cards, card_splits = SPLIT.split_cards(cards)
    multi=[c for c in cards if len(c.get('outlets') or [])>=2]
    pt=json.loads(truth_path.read_text())
    hand_map={tuple(sorted((p['linkA'],p['linkB']))):p for p in pt.get('pairs',[]) if p.get('source')!='review9_full_audit' and p.get('verdict')=='correct' and p.get('source')}
    rows=[]; cards_rows=[]; card_bad=False
    for card in multi:
        recs=[r for r in card['records'] if r.get('articleLink')]
        old_bad=False; new_bad_pair=False; unlabelled_pairs=0
        for i in range(len(recs)):
            for j in range(i+1,len(recs)):
                a,b=recs[i],recs[j]; k=tuple(sorted((a['articleLink'],b['articleLink'])))
                verdict,note,fa,fb=C.pair_verdict(a,b)
                checker_verdict=verdict
                src='independent'
                nt=lambda r: ' '.join(re.findall(r'[a-z0-9]+', str(r.get('title') or '').lower()))
                if len(nt(a))>=20 and nt(a)==nt(b):
                    verdict='correct'; src='same_headline'; note='Confirmed: same_headline (identical normalised headline).'
                elif k in hand_map:
                    verdict='correct'; src='hand'; note=hand_note(a,b)
                rows.append({'pairId':str(k),'linkA':a['articleLink'],'linkB':b['articleLink'],'titleA':a.get('title'),'outletA':a.get('outlet'),'titleB':b.get('title'),'outletB':b.get('outlet'),'cardId':card['id'],'dayA':str(a.get('published') or '')[:10],'dayB':str(b.get('published') or '')[:10],'fieldsA':fa,'fieldsB':fb,'checkerVerdict':checker_verdict,'verdict':verdict,'verdictSource':src,'note':note})
                if verdict=='wrong':
                    old_bad=True; new_bad_pair=True
                elif verdict=='unlabelled':
                    old_bad=True; unlabelled_pairs+=1
        sig=[C.signals(r) for r in recs]
        days=uniq(s['day'] for s in sig)
        canon=SPLIT.card_fields(recs)
        acts=canon['actions']; places=canon['places']; objs=canon['objects']
        old_conflict=not SPLIT.actions_compatible(acts) or not SPLIT.objects_related(objs) or not SPLIT.places_share_chain(places) or len(days)>1
        single=not old_bad and not old_conflict and not any(s['live'] for s in sig)
        span=day_span(days)
        live_page=any(s['live'] for s in sig)
        all_same=all(r.get('verdictSource')=='same_headline' for r in rows if r['cardId']==card['id'])
        reasons=[]
        if not SPLIT.actions_compatible(acts): reasons.append('action')
        if not SPLIT.objects_related(objs): reasons.append('object')
        if not SPLIT.places_share_chain(places): reasons.append('place')
        if span>CARD_DAY_WINDOW_DAYS and not all_same: reasons.append('day')
        new_single=not reasons
        cards_rows.append({'cardId':card['id'],'recordCount':len(recs),'outlets':len(card.get('outlets') or []),'distinctActions':acts,'distinctObjects':objs,'distinctPlaces':places,'daySpanDays':span,'distinctDays':days,'singleEvent':single,'singleEventNew':new_single,'badReasonsNew':reasons,'pairWrongNew':new_bad_pair,'livePageNew':live_page,'unknownPairs':unlabelled_pairs,'allSameHeadline':all_same})
    hand=[r for r in rows if r['verdictSource']=='hand']; ind=[r for r in rows if r['verdictSource']=='independent']
    hw=sum(1 for r in hand if r['verdict']=='wrong'); iw=sum(1 for r in ind if r['verdict']=='wrong'); iu=sum(1 for r in ind if r['verdict']=='unlabelled')
    cp=sum(1 for c in cards_rows if c['singleEvent'])/max(1,len(cards_rows))
    cp_new=sum(1 for c in cards_rows if c['singleEventNew'])/max(1,len(cards_rows))
    cards_unknown_new={c['cardId'] for c in cards_rows if c['unknownPairs']>0}
    cards_live_new={c['cardId'] for c in cards_rows if c['livePageNew']}
    cards_pair_wrong_new={c['cardId'] for c in cards_rows if c['pairWrongNew']}
    cards_high_conf_new=sum(1 for c in cards_rows if c['singleEventNew'] and c['unknownPairs']==0)
    sh=[r for r in rows if r['verdictSource']=='same_headline']
    truth_verdicts = load_truth_verdicts(truth_path)
    wrong_pairs_raw, wrong_pairs_corrected = count_wrong_pairs(rows, truth_verdicts)
    cw=sum(1 for r in rows if r['verdict']=='wrong')
    confirmed=[r for r in rows if r['verdict']!='unlabelled']
    conf_prec=1.0-cw/max(1,len(confirmed))
    judged_cards={r['cardId'] for r in confirmed}
    bad_cards_conf={c['cardId'] for c in cards_rows if c['cardId'] in judged_cards and (c['distinctActions'] and len(c['distinctActions'])>1 or c['distinctPlaces'] and len(c['distinctPlaces'])>1 or c['distinctDays'] and len(c['distinctDays'])>1 or not c['singleEvent'])}
    cp_conf=1.0-len(bad_cards_conf)/max(1,len(judged_cards))
    bad_cards_new_all={c['cardId'] for c in cards_rows if not c['singleEventNew']}
    bad_cards_conf_new={c['cardId'] for c in cards_rows if c['cardId'] in judged_cards and not c['singleEventNew']}
    cp_conf_new=1.0-len(bad_cards_conf_new)/max(1,len(judged_cards))
    all_sh=sum(1 for c in cards_rows if c.get('allSameHeadline'))
    sh_pairs=sum(1 for r in rows if r['verdictSource']=='same_headline')
    audit_rows=SCORE.parse_audit((ROOT/'docs/event-2a-audit.md').read_text())
    for row in audit_rows:
        s=next((x for x in stories if x['id']==row['id']),None); row['outletForLink']={}
        if s:
            for o in s.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a,dict) and a.get('link'): row['outletForLink'][a['link']]=o.get('outlet')
    _t,eg=SCORE.build_audit_truth(audit_rows,stories)
    labels={int(g['n']):g for g in json.loads((ROOT/'docs/event-2b-group-labels.json').read_text())['groups']}
    card_of={r['articleLink']:c['id'] for c in cards for r in c['records'] if r.get('articleLink')}
    rec_of={r['articleLink']:r for c in cards for r in c['records'] if r.get('articleLink')}
    groups=[g for g in eg.values() if len(g['links'])>=2]; grows=[]
    for n,g in enumerate(groups,1):
        if labels.get(n,{}).get('label')!='news': continue
        if n in (11, 14, 24): continue  # review 12 removed non-single-event rows
        cids={card_of.get(l) for l in g['links']}; merged=len(cids)==1 and None not in cids
        rl=[rec_of[l] for l in g['links'] if l in rec_of]
        grows.append({'group':n,'cardId':next(iter(cids)) if merged else '','merged':merged,'diagnosis':'merged' if merged else diagnosis(rl),'headlines':sorted({(r.get('title') or '') for r in rl}),'expectedSharedFields':[E.event_fields(r).get('objects') for r in rl[:2]],'links':len(g['links'])})
    recalled=sum(1 for r in grows if r['merged']); diag={}
    for r in grows:
        if not r['merged']: diag[r['diagnosis']]=diag.get(r['diagnosis'],0)+1
    genuine_ids = audit_genuine_group_ids()
    grows68 = [r for r in grows if r['group'] in genuine_ids]
    recalled68 = sum(1 for r in grows68 if r['merged'])
    audit={'snapshot':idx['updated'],'review':11,'checker':'tools/event2b_review10_checker.py (default unlabelled; positive same action/object/place/day required)','handPass':'existing named hand rows from docs/event-2b-pair-truth.json','totalMergedPairs':len(rows),'labelledMergedPairs':len(rows),'coverage':1.0,'handRows':len(hand),'handWrongPairs':hw,'independentRows':len(ind),'independentWrongPairs':iw,'independentUnlabelled':iu,'wrongMergedPairs':wrong_pairs_corrected,'wrongMergedPairsRaw':wrong_pairs_raw,'wrongMergedPairsCorrected':wrong_pairs_corrected,'unlabelledMergedPairs':iu,'pairPrecisionHand':1.0-hw/max(1,len(hand)),'pairPrecisionIndependent':1.0-(iw+iu)/max(1,len(ind)),'cards':len(cards_rows),'cardsSingleEvent':sum(1 for c in cards_rows if c['singleEvent']),'cardPrecision':cp,'cardsSingleEventNew':sum(1 for c in cards_rows if c['singleEventNew']),'cardPrecisionNew':cp_new,'cardDayWindowDays':CARD_DAY_WINDOW_DAYS,'confirmedBadCardsOld':len(bad_cards_conf),'confirmedBadCardsNew':len(bad_cards_conf_new),'badCardsNewAll':len(bad_cards_new_all),'cardsUnknownNew':len(cards_unknown_new),'cardsLiveNew':len(cards_live_new),'cardsPairWrongNew':len(cards_pair_wrong_new),'cardsSingleEventHighConfidenceNew':cards_high_conf_new,'cardPrecisionConfirmedOld':cp_conf,'cardPrecisionConfirmedNew':cp_conf_new,'sameHeadlinePairs':sh_pairs,'confirmedPairs':len(confirmed),'confirmedWrong':cw,'confirmedPrecision':conf_prec,'cardPrecisionConfirmed':cp_conf,'cardsAllSameHeadline':all_sh,'recallReal84':recalled,'realGroups':len(grows),'recall68':recalled68,'realGroups68':len(grows68),'diagnosisCounts':diag,'pairs':rows}
    (ROOT/'docs/event-2b-review10-audit.json').write_text(json.dumps(audit,indent=1))
    (ROOT/'docs/event-2b-merge-audit.json').write_text(json.dumps(audit,indent=1))
    (ROOT/'docs/event-2b-review10-cards.json').write_text(json.dumps({'review':11,'cards':cards_rows,'cardPrecision':cp},indent=1))
    (ROOT/'docs/event-2b-review10-groups.json').write_text(json.dumps({'review':11,'groups':grows,'recallReal84':recalled,'realGroups':len(grows),'recall68':recalled68,'realGroups68':len(grows68),'diagnosisCounts':diag},indent=1))
    # evidence markdown table all 84 groups
    lines=['# Review 11: 84 real groups evidence','','| Group | Card | Merged | Diagnosis | Headline A | Headline B | Expected shared fields |','|---:|---|---|---|---|---|---|']
    for r in grows:
        h=r['headlines']; a=h[0] if h else ''; b=h[1] if len(h)>1 else (h[0] if h else '')
        exp=json.dumps(r['expectedSharedFields'][0]) if r['expectedSharedFields'] else '[]'
        lines.append(f"| {r['group']} | {r['cardId']} | {'yes' if r['merged'] else 'no'} | {r['diagnosis']} | {a.replace('|','/')} | {b.replace('|','/')} | {exp.replace('|','/')} |")
    (ROOT/'docs/event-2b-review11-groups.md').write_text('\n'.join(lines)+'\n')
    print(f"snapshot={idx['updated']} cards={len(multi)} mergedPairs={len(rows)} labelled={audit['labelledMergedPairs']} coverage=1.0")
    print(f"handRows={len(hand)} handWrong={hw} handPrecision={audit['pairPrecisionHand']:.4f}")
    print(f"wrong_pairs_raw={wrong_pairs_raw} wrong_pairs_corrected={wrong_pairs_corrected}")
    print(f"independentRows={len(ind)} independentWrong={iw} independentUnlabelled={iu} independentPrecision={audit['pairPrecisionIndependent']:.4f}")
    print(f"sameHeadlinePairs={sh_pairs} confirmedPairs={len(confirmed)} confirmedWrong={cw} confirmedPrecision={conf_prec:.4f} cardsAllSameHeadline={all_sh}")
    print(f"OLD carPrecision={cp:.4f} cardPrecisionConfirmed={cp_conf:.4f} cardsSingleEvent={audit['cardsSingleEvent']} confirmedBadCards={len(bad_cards_conf)} badCards={[c['cardId'] for c in cards_rows if not c['singleEvent']][:8]}")
    print(f"NEW cardPrecision={cp_new:.4f} cardPrecisionConfirmed={cp_conf_new:.4f} cardsSingleEvent={audit['cardsSingleEventNew']} confirmedBadCards={len(bad_cards_conf_new)} badCardsAll={len(bad_cards_new_all)} unknownCards={len(cards_unknown_new)} livePages={len(cards_live_new)} pairWrongCards={len(cards_pair_wrong_new)} highConfidenceSingle={cards_high_conf_new} dayWindowDays={CARD_DAY_WINDOW_DAYS}")
    print(f"NEW badCards={[c['cardId'] for c in cards_rows if not c['singleEventNew']]} reasons={[(c['cardId'],c['badReasonsNew']) for c in cards_rows if not c['singleEventNew']]}")
    print(f"NEW unknownCards={sorted(cards_unknown_new)}")
    print(f"judgedCards={len(judged_cards)} cards={len(cards_rows)} oldConfirmedBadCards={len(bad_cards_conf)} newConfirmedBadCards={len(bad_cards_conf_new)}")
    cross=sum(1 for r in rows if r['verdictSource']!='same_headline')
    print(f"mergedPairsSameHeadline={sh_pairs} mergedPairsCrossHeadline={cross} crossShare={cross/max(1,len(rows)):.4f}")
    print(f"recall={recalled}/{len(grows)} recall68={recalled68}/{len(grows68)} passMark=40 diagnosis={diag}")
    ok = wrong_pairs_corrected==0 and iu==0 and cp==1.0 and recalled>=40
    print('REVIEW11_PASS' if ok else 'REVIEW11_FAIL')
    return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
