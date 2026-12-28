from pathlib import Path
p = Path('tests/stage2_check.py')
s = p.read_text(encoding='utf-8')
old1 = '''        expected_facts, expected_few = c._shared_facts(
            [saved_feature_by_link[link] for link in (saved_story.get("articleLinks") or []) if link in saved_feature_by_link],
            saved_story.get("headline") or "",
        )'''
new1 = '''        expected_facts, expected_few = c._shared_facts(
            sorted(
                [saved_feature_by_link[link] for link in (saved_story.get("articleLinks") or []) if link in saved_feature_by_link],
                key=lambda f: (f["published"] or "", f["outlet"], f["link"], f["title"]),
            ),
            saved_story.get("headline") or "",
        )'''
if old1 in s:
    s = s.replace(old1, new1)
old2 = '''    if saved_story.get("sameOwnerCopy") or saved_story.get("syndicated"):
        computed_facts = []
    else:
        computed_facts, _few = c._shared_facts(fact_features, saved_story.get("headline") or "")
    if sorted(computed_facts) != sorted(saved_story.get("sharedFacts") or []):
        round9_fact_errors.append(f"{saved_story.get('id')}: recompute differs")
    headline_text = str(saved_story.get("headline") or "")
    saved_headline_tokens = set(__import__("re").findall(r"[a-z0-9]+", headline_text.lower().replace("’", "'")))
    for saved_entry in saved_story.get("outlets") or []:
        saved_headline_tokens |= set(__import__("re").findall(
            r"[a-z0-9]+", str(saved_entry.get("headline") or "").lower().replace("’", "'")
        ))
        for saved_nested in saved_entry.get("articles") or []:
            if isinstance(saved_nested, dict):
                saved_headline_tokens |= set(__import__("re").findall(
                    r"[a-z0-9]+",
                    str(saved_nested.get("headline") or saved_nested.get("title") or "").lower().replace("’", "'"),
                ))
    for fact in saved_story.get("sharedFacts") or []:'''
new2 = '''    if saved_story.get("sameOwnerCopy") or saved_story.get("syndicated"):
        computed_facts = []
    else:
        computed_facts, _few = c._shared_facts(
            sorted(fact_features, key=lambda f: (f["published"] or "", f["outlet"], f["link"], f["title"])),
            saved_story.get("headline") or "",
        )
    if sorted(computed_facts) != sorted(saved_story.get("sharedFacts") or []):
        round9_fact_errors.append(f"{saved_story.get('id')}: recompute differs")
    headline_text = str(saved_story.get("headline") or "")
    saved_headline_tokens = set(__import__("re").findall(r"[a-z0-9]+", headline_text.lower().replace("’", "'")))
    for fact in saved_story.get("sharedFacts") or []:'''
if old2 in s:
    s = s.replace(old2, new2)
p.write_text(s, encoding='utf-8')
