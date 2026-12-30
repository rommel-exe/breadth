#!/usr/bin/env python3
"""Review 19 gate: one action family, related object, one place chain per card."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import split_mixed_cards as SPLIT
doc = json.loads((ROOT / 'docs/event-2b-review10-cards.json').read_text())
bad=[]; reasons={}
for c in doc.get('cards', []):
    why=[]
    if not SPLIT.actions_compatible(c.get('distinctActions') or []): why.append('action')
    if not SPLIT.objects_related(c.get('distinctObjects') or []): why.append('object')
    if not SPLIT.places_share_chain(c.get('distinctPlaces') or []): why.append('place')
    if why:
        bad.append((c.get('cardId'), why))
        for w in why:
            reasons[w]=reasons.get(w,0)+1
print(f'card_gate cards={len(doc.get("cards", []))} bad={len(bad)} reasons={reasons} sample={bad[:10]}')
print('CARD_GATE_PASS' if not bad else 'CARD_GATE_FAIL')
sys.exit(0 if not bad else 1)
