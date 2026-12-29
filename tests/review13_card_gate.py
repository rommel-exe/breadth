#!/usr/bin/env python3
"""Review 19 gate: one action family, related object, one place chain per card."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
doc = json.loads((ROOT / 'docs/event-2b-review10-cards.json').read_text())
ACTION_CANON = {'death':'death','killed':'death','dies':'death','died':'death','dead':'death','fatal':'death','murdered':'death',
 'injury':'injury','injured':'injury','injuries':'injury','charge':'charge','charged':'charge','arrest':'charge','arrested':'charge',
 'missing_person':'missing_person','missing':'missing_person','rescue':'rescue','rescued':'rescue','found':'found',
 'announcement':'announcement','closure':'closure','approval_licence':'approval_licence','court_ruling':'court_ruling'}
OBJECT_CANON = {'jet_ski':'jet_ski','jetski':'jet_ski','jet ski':'jet_ski','jet-ski':'jet_ski','boat':'boat','boat_fire':'fire','boat_capsize':'capsize',
 'fire':'fire','car':'car','tree':'tree','freezer':'freezer','drug':'drug','gun':'gun','knife':'knife','missile':'missile','ceasefire':'ceasefire'}
PLACE_PARENT = {'havana':'cuba','altona':'melbourne','altona pier':'melbourne','melbourne':'victoria','victoria':'australia',
 'myalup':'western_australia','jurien bay':'western_australia','hill river':'western_australia','cooma':'new_south_wales',
 'mulwala':'new_south_wales','logan':'queensland','wallsend':'new_south_wales','sydney':'new_south_wales','brisbane':'queensland',
 'perth':'western_australia','adelaide':'south_australia','hobart':'tasmania','darwin':'northern_territory','canberra':'australian_capital_territory'}
def pchain(x):
    x=str(x or '').strip().lower(); out=[]; seen=set()
    while x and x not in seen:
        out.append(x); seen.add(x); x=PLACE_PARENT.get(x,'')
    return set(out)
bad=[]; reasons={}
for c in doc.get('cards', []):
    why=[]
    acts={ACTION_CANON.get(str(a).lower(), str(a).lower()) for a in (c.get('distinctActions') or [])}
    if len(acts)>1: why.append('action')
    objs={OBJECT_CANON.get(str(o).lower(), str(o).lower()) for o in (c.get('distinctObjects') or [])}
    objs={o for o in objs if o in set(OBJECT_CANON.values())}
    if len(objs)>1: why.append('object')
    places=list(c.get('distinctPlaces') or [])
    if len(places)>1:
        common=set.intersection(*[pchain(p) for p in places]) if places else set()
        if not common: why.append('place')
    if why:
        bad.append((c.get('cardId'), why)); reasons['action' if 'action' in why else 'object' if 'object' in why else 'place']=reasons.get('action' if 'action' in why else 'object' if 'object' in why else 'place',0)+1
print(f'card_gate cards={len(doc.get("cards", []))} bad={len(bad)} reasons={reasons} sample={bad[:10]}')
print('CARD_GATE_PASS' if not bad else 'CARD_GATE_FAIL')
sys.exit(0 if not bad else 1)
