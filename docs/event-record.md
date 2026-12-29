# Stage 2A event record and typed patterns

Status: design for part 2B. This round changes no live data and deploys nothing. It does not declare Stage 2 finished.

## One record per article

Every article gets at most one event record. A record exists only when a typed pattern on the closed action list (`collector/actions.json`) finds an action, a typed subject, and a proof sentence. No pattern means no record and a blocked reason code. The engine never guesses from shared words alone.

Exact record shape:

```json
{
  "articleLink": "https://...",
  "outlet": "smh",
  "ownerGroup": "nine",
  "published": "2026-12-29T01:33:04Z",
  "action": "death",
  "patternId": "death.victim_or_number",
  "subject": {
    "text": "Jarman Impey",
    "type": "person",
    "key": "jarman impey",
    "sourceSpan": [0, 12]
  },
  "number": {
    "value": 2,
    "unit": "people",
    "raw": "two people"
  },
  "place": {
    "text": "Murray River",
    "type": "waterway",
    "key": "murray river"
  },
  "day": {
    "iso": "2026-12-28",
    "source": "text"
  },
  "proof": {
    "sentence": "AFL player Jarman Impey has died after a boat capsized on the Murray River.",
    "articleLink": "https://...",
    "start": 0,
    "end": 79
  },
  "chip": {
    "text": "Jarman Impey",
    "sourceField": "subject",
    "inHeadlineOrLead": true
  },
  "blockedReason": null
}
```

Fields:

- `subject`: who or what did the action. One of these typed forms: `person` (full name, at least two name tokens), `org` (organisation, authority, company, club or team), `team` (a team in a match pattern), `place` (a named place only when the action is about that place, for example a bushfire), `event` (a named event such as a festival or race), `weather_system` (for example `Cyclone Owen`), `numbered_group` (for example `21 people`) or `actor_state` (for example `US military`). A bare common noun such as `man` or `worker` is not a subject unless a typed place is present.
- `action`: exactly one id from the 30-entry closed list in `collector/actions.json`.
- `number`: optional numeric value and unit from the action's number pattern (`numberRegex`). Examples: `2 people`, `$1.1 billion`, `32,000 customers`, `56 soldiers`, `2-0`.
- `place`: optional named place captured by the place pattern (`placeRegex`): `in|at|near|outside|off|on|across <Proper Name>`. Stop words and multi-sentence text are rejected.
- `day`: event day. A text day pattern (`Christmas Day`, `Boxing Day`, `New Year's Eve`, `<N> <Month>`, `<Month> <N>`) fills it with `source: "text"`. Otherwise the article publication date fills it with `source: "published"`.
- `proof`: one verbatim sentence from the same article that contains the subject text and the action cue (and, for a secondary fact, the shared number, place or day). It must start at a sentence start and end at a sentence boundary. A title/summary join, a slug, a link fragment, a `live updates` fragment or a mid-clause cut is rejected.
- `chip`: one chip per card. It comes from `subject.text` only when that text is a typed subject and appears in the card headline or first detail sentence.
- `blockedReason`: null for a usable record, otherwise one code from the closed list below.

## Pattern types and where they are defined

Every pattern is attached to one action in `collector/actions.json`. There are no patterns outside that file.

| Field | Pattern type | Rule |
|---|---|---|
| action | `actionRegex` | A verb or noun cue for that action only. Actions are tried in the priority order of the JSON list; the first action whose action regex and subject regex both hit wins. |
| subject | `subjectRegexes` | Ordered typed subject patterns for that action. The first match with a named `subject` group is used. A generic person noun alone is rejected. |
| number | `numberRegex` | Number plus unit for that action, with named `number` and `unit` groups. |
| place | `placeRegex` | Proper-name place after a preposition, with named `place` group. |
| day | `dayRegex` | Explicit calendar day, or publication date when no text day pattern hits. |
| action text | `templates` | The typed fact templates for that action, for example `{subject} died ({action})` and `{number} {unit} killed in {place} on {day}`. |

The closed action list has 30 entries: death, injury, missing_person, assault_attack, arrest, charge, court_ruling, sentence, crash, fire, weather_event, election_vote, resignation_appointment, announcement, match_result, transfer, award, business_result, price_rate, strike_dispute, outbreak, recall, accident_at_work, military_strike, protest, cyber_breach, closure, rescue, approval_licence, ceasefire. `collector/actions.json` holds the one-line definition, cue reach over the whole live corpus and labelled-group count for each action.

## Grouping rule

Records group on `action` + `subject.key` + compatible `place.key` + `day` within one day.

- `action` must be equal.
- `subject.key` must be equal. That is the folded subject text with stop words removed.
- If both records have a place, their `place.key` must be equal. A missing place does not block a match.
- If both records have a day, the days differ by at most one calendar day. Missing day does not block a match.
- `number` is not part of the grouping key. A later death toll or a different count can describe the same event; number is a shared fact field, not a grouping field.

A group with records from at least two distinct outlets is a card. A single-outlet group stays a single-outlet card and gets no agreed fact.

## Chip

The card chip is the `subject.text` of the winning record. It is usable only when the subject is typed (not a generic noun), has at most four words, and appears verbatim in the card headline or the first detail sentence. Otherwise the card has no chip and gets `subject_not_in_headline_or_lead` or `subject_not_typed`. Rules that mention old grouping tokens, headline word overlap or a second article's title are not used.

## Agreed fact

An agreed fact is a shared field rendered by the action's typed template. The share test is on records in the group, not on shared words.

- Fact 1 (always required for a card): `action` + `subject.text` shared by at least two outlets. Template 1 from the action entry renders it, for example `{subject} died ({action})`.
- Fact 2 (optional second card fact): `number` + `unit`, or `place`, or `day`, shared by at least two outlets and held in a verbatim proof sentence. Template 2 from the action entry renders it, for example `{number} {unit} killed in {place} on {day}`.
- A card has one agreed fact when fact 1 renders with a verbatim proof sentence from one member article. A card has two when fact 2 also renders with a verbatim proof sentence from one member article.
- If a field is present in two records with different values, it is not shared and does not render. The card still keeps fact 1 when fact 1 is shared.

## Proof sentence

For each rendered fact, `proof.sentence` is one sentence copied verbatim from one member article. It must hold the shared field text and the action cue, start at a sentence start and end with `.`, `!` or `?` (closing quote allowed). The proof cannot be a joined headline, a URL slug, a `live updates` fragment, a link fragment or a mid-clause cut. A card with no valid proof sentence has no agreed fact, even when records match.

## Blocked reason codes

Closed list. Every uncovered article or blocked card gets one of these instead of a guess.

| Code | Meaning |
|---|---|
| `no_action_pattern` | No action regex on the closed list matches the stored title or summary. |
| `action_cue_but_no_typed_subject` | An action cue matches, but no typed subject pattern on that action matches. |
| `generic_subject_rejected` | Only a bare common noun subject was found, with no typed place. |
| `subject_not_typed` | Subject text is not a typed person, org, team, place, event, weather system, numbered group or state actor. |
| `subject_not_in_headline_or_lead` | Subject exists but does not appear in the headline or first detail sentence, so no chip can be taken. |
| `proof_sentence_missing` | A record matched, but no single verbatim sentence holds the subject and action cue. |
| `proof_line_not_sentence_boundary` | The only candidate proof line does not start at a sentence start or does not end at a sentence boundary. |
| `number_conflict` | Two group members carry different numbers for the same action and subject. The number fact is withheld. |
| `place_conflict` | Two group members carry different places for the same action and subject. The place fact is withheld and the records do not group. |
| `day_outside_window` | Same action and subject, but the days differ by more than one day. |
| `single_outlet_no_group` | Only one outlet reports the record, so no card and no agreed fact. |
| `group_subject_mismatch` | Group members share an action but their typed subject keys differ. |
| `group_fact_not_shared` | A field needed by template 2 is not shared by at least two outlets. |
| `group_proof_not_shared` | Fact 1 or fact 2 is shared, but no member article has a verbatim sentence holding it. |
| `title_follow_up_only` | The only link to another card is a follow-up headline; it is not a shared event field. |

## Honest limits measured in 2A

The 2A matcher in `tools/event_2a_measure.py` applies these patterns to the stored article text (title plus feed summary, which is the text the collector stores). It is a forecast tool, not a production engine. Its subject keys are plain folded text, so two outlets that call the same actor `US`, `US military` or `Donald Trump` can split, and a coarse key such as `US` + military_strike can over-merge different actions in the same day window. The measured forecast in `docs/event-2a-ceiling.md` is an upper bound until part 2B adds canonical subject aliases and type-specific subject keys. The action list is closed: a story that fits no pattern is uncovered and gets a blocked code.
