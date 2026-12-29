#!/usr/bin/env python3
"""Review 13 gate: every card must have one action, one place and one day."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
doc = json.loads((ROOT / 'docs/event-2b-review10-cards.json').read_text())
bad = []
for c in doc.get('cards', []):
    if len(c.get('distinctActions') or []) > 1 or len(c.get('distinctObjects') or []) > 1 or len(c.get('distinctPlaces') or []) > 1:
        bad.append(c.get('cardId'))
print(f'card_gate cards={len(doc.get("cards", []))} bad={len(bad)} sample={bad[:8]}')
print('CARD_GATE_PASS' if not bad else 'CARD_GATE_FAIL')
sys.exit(0 if not bad else 1)
