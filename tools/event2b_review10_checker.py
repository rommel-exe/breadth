"""Independent review-11 checker.

Default verdict is unlabelled. A correct verdict needs positive named facts:
same action, same object, same place and same day, all printed in the note.
A wrong verdict comes from a named conflict (action, object state, outcome,
place or live-blog page). It imports no engine code.
"""
from __future__ import annotations
import re

STOP = set("the a an and or of to in on for at by with from as after over up new is are was were this that these those its it he she they his her their near outside".split())
OBJECTS = [
    ("jet_ski", r"jet[- ]?skis?|jetskis?"), ("freezer", r"freezers?"), ("boat", r"\b(?:boat|tinny|kayak|vessel|ferry)\b"),
    ("fire", r"\b(?:fire|blaze|flames?)\b"), ("car", r"\b(?:car|ute|truck|van)\b"), ("tree", r"\btree\b"),
    ("strike", r"\bstrikes?\b"), ("breach", r"\b(?:breach|hack|cyber ?attack)\b"), ("shot", r"\b(?:shot|shooting)\b"),
]
ACTIONS = [
    ("injury", r"\b(?:injur(?:y|ed|ies)|fracture|surgery|hospitali[sz]ed|hurt|collision)\b"),
    ("retirement", r"\bretir(?:e|es|ed|ement)\b"),
    ("death", r"\b(?:died|dies|dead|death|killed|fatal|murdered)\b"),
    ("charge", r"\b(?:charged|charge|accused|arrested)\b"),
    ("strike", r"\b(?:strike|strikes|bomb|bombed|attack|attacks|missile)\b"),
    ("breach", r"\b(?:breach|hack|hacked|cyber ?attack)\b"),
    ("match", r"\b(?:match|matchday| v | vs |beat|beats|won|win|lift)\b"),
    ("rescue", r"\b(?:rescue|rescued|saved|found)\b"),
]
STATES = [("burning", r"\b(?:burning|on fire|boat fire|fire|blaze|flames?)\b"), ("capsized", r"\b(?:capsiz\w*|overturn\w*)\b"),
          ("sank", r"\b(?:sank|sunk|sink\w*|submerged)\b"), ("collided", r"\b(?:collid\w*|crashed|crash)\b")]
OUTCOMES = [("burned", r"\b(?:burns?|burnt|burned)\b"), ("missing", r"\b(?:missing|failed to resurface|not resurfaced|feared)\b"),
            ("body_found", r"\b(?:body|remains)\b[^.]{0,80}\b(?:found|discovered)\b"), ("killed", r"\b(?:died|dead|death|killed|fatal)\b")]
PLACE_RE = re.compile(r"\b(?:near|at|in|outside|from)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)")

def _first(lst, pats, low):
    return sorted({name for name, pat in pats if re.search(pat, low, re.I)})

def signals(rec: dict) -> dict:
    text = f"{rec.get('title') or ''} {rec.get('summary') or ''}".strip()
    low = text.lower()
    actions = _first(None, ACTIONS, low)
    objects = _first(None, OBJECTS, low)
    states = _first(None, STATES, low)
    outcomes = _first(None, OUTCOMES, low)
    places = set()
    for m in PLACE_RE.finditer(rec.get("title") or ""):
        p = re.sub(r"\s+", " ", m.group(1)).strip().lower()
        if p and p not in {"the", "new", "south", "north", "west", "east"} and not p.endswith("river"):
            places.add(p)
    subj = rec.get("subject") or {}
    if isinstance(subj, dict) and subj.get("type") == "place" and subj.get("key") and not str(subj["key"]).endswith("_river"):
        places.add(str(subj["key"]).replace("_", " "))
    pl = rec.get("place") or {}
    if isinstance(pl, dict) and pl.get("key") and not str(pl["key"]).endswith("_river"):
        places.add(str(pl["key"]).replace("_", " "))
    live = bool(re.search(r"\blive\s*$|\bmatchday live\b|\bpremier league\s*[-\u2013]\s*live\b|\blive (?:blog|updates|coverage)\b", low))
    fixtures = len(re.findall(r"\b[A-Z][A-Za-z.]+(?:\s+(?:United|City|Town|Forest))?\s+(?:v|vs|host|face)\s+[A-Z][A-Za-z.]+", rec.get("title") or ""))
    if fixtures >= 2:
        live = True
    day = str(rec.get("published") or "")[:10]
    return {"actions": actions, "objects": objects, "states": set(states), "outcomes": set(outcomes), "places": places,
            "live": live, "day": day, "title": str(rec.get("title") or ""), "actionRaw": rec.get("action") or "", "objectRaw": rec.get("object") or ""}

def pair_verdict(a: dict, b: dict):
    """Return (verdict, note, aFields, bFields). Default is unlabelled."""
    sa, sb = signals(a), signals(b)
    fa = {"action": sa["actions"] or ([sa["actionRaw"]] if sa["actionRaw"] else []), "object": sa["objects"] or ([sa["objectRaw"]] if sa["objectRaw"] else []), "place": sorted(sa["places"]), "day": sa["day"], "state": sorted(sa["states"]), "outcome": sorted(sa["outcomes"])}
    fb = {"action": sb["actions"] or ([sb["actionRaw"]] if sb["actionRaw"] else []), "object": sb["objects"] or ([sb["objectRaw"]] if sb["objectRaw"] else []), "place": sorted(sb["places"]), "day": sb["day"], "state": sorted(sb["states"]), "outcome": sorted(sb["outcomes"])}
    if sa["live"] or sb["live"]:
        return "wrong", "Wrong: one side is a live blog or multi-match page, the other is a single report.", fa, fb
    if ("burning" in (sa["states"] | sb["states"])) and sa["states"] and sb["states"] and not (sa["states"] & sb["states"]):
        return "wrong", "Wrong: object state differs (" + ",".join(sorted(sa["states"])) + " vs " + ",".join(sorted(sb["states"])) + ").", fa, fb
    if "burned" in (sa["outcomes"] | sb["outcomes"]) and not (sa["outcomes"] & sb["outcomes"]):
        return "wrong", "Wrong: outcome differs (" + ",".join(sorted(sa["outcomes"])) + " vs " + ",".join(sorted(sb["outcomes"])) + ").", fa, fb
    if sa["places"] and sb["places"] and not (sa["places"] & sb["places"]):
        return "wrong", "Wrong: named place differs (" + ",".join(sorted(sa["places"])) + " vs " + ",".join(sorted(sb["places"])) + ").", fa, fb
    if sa["actions"] and sb["actions"] and not (set(sa["actions"]) & set(sb["actions"])):
        return "wrong", "Wrong: action differs (" + ",".join(sa["actions"]) + " vs " + ",".join(sb["actions"]) + ").", fa, fb
    shared_a = set(sa["actions"]) & set(sb["actions"])
    shared_o = set(sa["objects"]) & set(sb["objects"])
    shared_p = sa["places"] & sb["places"]
    same_day = bool(sa["day"] and sa["day"] == sb["day"])
    if shared_a and shared_o and shared_p and same_day:
        note = f"Correct: same action={','.join(sorted(shared_a))}; same object={','.join(sorted(shared_o))}; same place={','.join(sorted(shared_p))}; same day={sa['day']}."
        return "correct", note, fa, fb
    missing = []
    if not shared_a: missing.append("action")
    if not shared_o: missing.append("object")
    if not shared_p: missing.append("place")
    if not same_day: missing.append("day")
    return "unlabelled", "Unlabelled: no positive same event fact for " + ", ".join(missing) + "; no conflict found.", fa, fb
