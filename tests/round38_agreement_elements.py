#!/usr/bin/env python3
"""Round 38 agreement-element gate.

Proves elements and outlet lines against local data or --deployed-url.
"""
from __future__ import annotations
import argparse, importlib.util, json, re, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
BOUND = set(".,;:!?—–()[]\"'“”")


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().lower().replace("\u2019", "'")


def outlet_texts(outlet: dict) -> list[str]:
    out: list[str] = []
    for key in ("snippet", "description"):
        t = str(outlet.get(key) or "").strip()
        if t:
            out.append(t)
    for article in outlet.get("articles") or []:
        if isinstance(article, dict):
            for key in ("snippet", "description"):
                t = str(article.get(key) or "").strip()
                if t:
                    out.append(t)
    return out


def load(url: str | None) -> tuple[dict, list[dict], list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as r:
            index = json.load(r)
        stories: list[dict] = []
        articles: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as r:
                doc = json.load(r)
            for story in doc.get("stories") or []:
                story["_r38_shard"] = shard["file"]
                stories.append(story)
            articles.extend(doc.get("articles") or [])
        return index, stories, articles
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories, articles = [], []
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in doc.get("stories") or []:
            story["_r38_shard"] = shard["file"]
            stories.append(story)
        articles.extend(doc.get("articles") or [])
    return index, stories, articles


def clause_boundary_ok(line: str, outlet: dict) -> bool:
    needle = norm(line)
    for text in outlet_texts(outlet):
        hay = norm(text)
        pos = hay.find(needle)
        while pos >= 0:
            left = hay[:pos].rstrip()
            right = hay[pos + len(needle):].lstrip()
            start_ok = not left or left[-1] in BOUND
            end_ok = not right or right[0] in BOUND
            if start_ok and end_ok:
                return True
            pos = hay.find(needle, pos + 1)
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployed-url")
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r38", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    index, stories, articles = load(args.deployed_url)
    clean = [
        s for s in stories
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")
        and c._round28_copy_count(s) >= 2
    ]
    corpus = [norm(str(a.get("title") or "") + " " + str(a.get("summary") or "")) for a in articles]
    total_articles = len(articles)
    outlet_names = set()
    for story in stories:
        for o in story.get("outlets") or []:
            if isinstance(o, dict):
                for key in ("outletName", "outlet", "label"):
                    value = norm(str(o.get(key) or ""))
                    if value:
                        outlet_names.add(value)

    failures: list[str] = []

    # Frequency filter proof: a generic word cannot become an element.
    synthetic = c._round38_corpus_state(["australia police government"] * 495 + ["nathan cleary rare"] * 5, [])
    if c._round38_element_rare(synthetic, "Australia"):
        failures.append("frequency filter accepted generic Australia")
    if c._round38_element_rare(synthetic, "Police"):
        failures.append("frequency filter accepted generic Police")
    if not c._round38_element_rare(synthetic, "Nathan Cleary"):
        failures.append("frequency filter rejected rare Nathan Cleary")
    if c._round38_extract_elements("Australia police government"):
        failures.append("element extractor accepted generic single words")

    cards_one = 0
    cards_two = 0
    elements_by_kind: Counter[str] = Counter()
    proven_lines = 0
    zero_cards = 0
    hold_clean = 0
    hold_agreement = 0
    for story in clean:
        sid = str(story.get("id"))
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        by_id = {str(o.get("outlet") or ""): o for o in outlets}
        agreements = [a for a in story.get("agreements") or [] if isinstance(a, dict)]
        if agreements:
            cards_one += 1
        if len(agreements) >= 2:
            cards_two += 1
        for agreement in agreements:
            element = str(agreement.get("element") or "").strip()
            kind = str(agreement.get("kind") or "")
            if kind not in {"name", "number", "score", "date"}:
                failures.append(f"{sid}: bad element kind {kind!r}")
            if not element:
                failures.append(f"{sid}: empty element")
                continue
            elements_by_kind[kind] += 1
            element_norm = norm(element)
            if element_norm in {"australia", "police", "government"} or element_norm in outlet_names:
                failures.append(f"{sid}: generic or outlet name shown as element: {element!r}")
            # Recompute rare filter over all deployed articles.
            df = sum(1 for t in corpus if element_norm in t)
            if total_articles <= 0 or (df / total_articles) >= 0.02:
                failures.append(f"{sid}: element is not under 2% (df={df}/{total_articles}): {element!r}")
            if int(agreement.get("documentFrequency") or -1) != df:
                failures.append(f"{sid}: stored documentFrequency {agreement.get('documentFrequency')} != {df}: {element!r}")
            if int(agreement.get("totalArticles") or -1) != total_articles:
                failures.append(f"{sid}: stored totalArticles {agreement.get('totalArticles')} != {total_articles}: {element!r}")
            rows = [r for r in agreement.get("outlets") or [] if isinstance(r, dict)]
            if len(rows) != 2:
                failures.append(f"{sid}: element needs exactly two outlet lines: {element!r}")
                continue
            groups = [str(r.get("group") or "") for r in rows]
            ids = [str(r.get("outlet") or "") for r in rows]
            if len(set(ids)) < 2 or len(set(groups)) < 2 or any(not g for g in groups):
                failures.append(f"{sid}: element outlets not two different owner groups: {ids} {groups}")
            if story.get("sameOwnerCopy") or story.get("syndicated") or story.get("followUpGroup"):
                failures.append(f"{sid}: agreement on same-owner, syndicated or follow-up card")
            for row in rows:
                oid = str(row.get("outlet") or "")
                outlet = by_id.get(oid)
                line = str(row.get("line") or "").strip()
                if outlet is None:
                    failures.append(f"{sid}: named outlet {oid!r} not on card for {element!r}")
                    continue
                if str(outlet.get("headline") or "").strip().lower().startswith("earlier:"):
                    failures.append(f"{sid}: title follow-up outlet used for {element!r}: {oid}")
                if str(outlet.get("group") or "") != str(row.get("group") or ""):
                    failures.append(f"{sid}: outlet group mismatch for {oid}")
                if norm(str(row.get("outletName") or "")) != norm(str(outlet.get("outletName") or outlet.get("outlet") or "")):
                    failures.append(f"{sid}: outletName mismatch for {oid}")
                texts = [norm(t) for t in outlet_texts(outlet)]
                if not any(element_norm in t for t in texts):
                    failures.append(f"{sid}: element words missing in outlet {oid} for {element!r}")
                if element_norm not in norm(line):
                    failures.append(f"{sid}: outlet line does not contain element in {oid}: {line!r}")
                if not any(norm(line) in t for t in texts):
                    failures.append(f"{sid}: line not verbatim in outlet {oid}: {line!r}")
                if not clause_boundary_ok(line, outlet):
                    failures.append(f"{sid}: line not cut at clause boundary in {oid}: {line!r}")
                if not c._round36_has_finite_verb(line):
                    failures.append(f"{sid}: line has no finite verb in {oid}: {line!r}")
                if c._ROUND37_DANGLE.search(line) or c._ROUND37_BAD_START.search(line):
                    failures.append(f"{sid}: broken or dangling line in {oid}: {line!r}")
                proven_lines += 1
        # All displayed fallback lines are also verbatim against a named outlet.
        details = [d for d in story.get("details") or [] if isinstance(d, dict) and str(d.get("text") or "").strip()]
        if not details and isinstance(story.get("detail"), dict) and str(story["detail"].get("text") or "").strip():
            details = [story["detail"]]
        for detail in details:
            line = str(detail.get("text") or "").strip()
            outlet = by_id.get(str(detail.get("outlet") or ""))
            if outlet is None:
                outlet = next((o for o in outlets if norm(str(o.get("outletName") or "")) == norm(str(detail.get("outletName") or ""))), None)
            if outlet is None or not any(norm(line) in norm(t) for t in outlet_texts(outlet)):
                failures.append(f"{sid}: fallback detail line not verbatim in named outlet: {line!r}")
        if not agreements and not details:
            zero_cards += 1
            failures.append(f"{sid}: clean card has no detail line")
        shard_file = str(story.get("_r38_shard") or "")
        day = str(story.get("published") or "")[:10]
        in_holdout_file = bool(re.search(r"stories/2026-12-(?:10|11|12|13|14|15|16|17|18|19|20)\.json$", shard_file))
        if in_holdout_file or "2026-12-10" <= day <= "2026-12-20":
            hold_clean += 1
            if agreements:
                hold_agreement += 1
    quality = index.get("quality") or {}
    if int(quality.get("storiesWithAgreementElement") or 0) != cards_one:
        failures.append(f"quality storiesWithAgreementElement={quality.get('storiesWithAgreementElement')} computed={cards_one}")
    if int(quality.get("storiesWithTwoAgreementElements") or 0) != cards_two:
        failures.append(f"quality storiesWithTwoAgreementElements={quality.get('storiesWithTwoAgreementElements')} computed={cards_two}")
    for kind, field in (("name", "agreementElementsByName"), ("number", "agreementElementsByNumber"),
                        ("score", "agreementElementsByScore"), ("date", "agreementElementsByDate")):
        if int(quality.get(field) or 0) != elements_by_kind.get(kind, 0):
            failures.append(f"quality {field}={quality.get(field)} computed={elements_by_kind.get(kind, 0)}")
    if failures:
        print(f"Round 38 agreement element gate FAILED ({len(failures)} failures):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    hold_ratio = (hold_agreement / hold_clean) if hold_clean else 0.0
    print(
        f"Round 38 agreement element gate PASS: updated={index.get('updated')} clean={len(clean)} "
        f"cardsWithAgreement={cards_one} cardsWithTwoAgreements={cards_two} "
        f"elementsByName={elements_by_kind.get('name', 0)} elementsByNumber={elements_by_kind.get('number', 0)} "
        f"elementsByScore={elements_by_kind.get('score', 0)} elementsByDate={elements_by_kind.get('date', 0)} "
        f"provenOutletLines={proven_lines} zeroLines={zero_cards} "
        f"holdoutClean={hold_clean} holdoutWithAgreement={hold_agreement} ({hold_ratio:.1%}) articles={total_articles}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
