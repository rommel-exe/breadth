# Round 45 item 6: three cross-outlet merge candidate keys

Source data: Round 44 deployed corpus `updated=2026-12-29T00:01:38Z` (1668
stories, 1292 single-outlet stories) for the pre-ship measurement. All
eligible stories are pairs of stories with disjoint owner groups and neither
story marked `sameOwnerCopy`, `syndicated`, `nonNews` or `followUpGroup`.
Key a passed the 0.95 precision floor and was shipped in `collector/collect.py`;
key b and key c were not shipped as separate rules. After shipping key a and
the existing duplicate-card guard, the deployed corpus has 1663 stories and
0 remaining unmerged key-a proposals (the 4 measured pairs are already
merged; key c's 3 pairs are a subset of key a and are also merged). The
existing duplicate clean-card assert then merged the older key-a card
`s_057d28da75b5` into the newer same-event Sydney to Hobart card
`s_dd559cb40f03` (same 4 subject tokens and 2 shared outlets), which now has
7 outlets and keeps the duplicate gate green. `tests/round45_merge_candidates.py`
verifies the shipped keepers have 7/3/2 outlets with merged Earlier outlet
lines and the 5 retired story ids are absent.

## Seeded recall baseline

The recall measurement uses the same seed and counterpart logic as Round
43/44: `random.Random(4242).sample(sorted single-outlet stories, 100)`
(population 1292, sample 100) and the `ROUND42_MATCHES` counterpart list.
The old Round 43 headline rule proposes 115 pairs and matches **0/100** of
the seeded counterpart stories, so the baseline is **0/100**. All three new
keys get **0/100** recall gain on that same baseline and 0 of the 100 sampled
stories appear in their proposed pairs.

## Keys

- **a. Headline rare entity + event verb + 12 hours.** A shared allowlisted
  named entity in both headlines whose document frequency is at most 3% of
  stories (`floor(0.03 * 1668) = 50`), a shared headline event verb, and
  published times within 12 hours. Event verbs are headline tokens accepted
  by the Round 43 verb recognizer, excluding auxiliaries/copulas and generic
  non-event tokens `is are was were be been being has have had do does did
  will would can could may might must shall should test cup say says said
  tell tells told call calls called make makes made take takes took get gets
  got new set sets use uses used`.
- **b. Article URL slug tail + same day.** For every outlet/article URL,
  remove query and fragment, take the text after its last dash, keep tails
  of length 4 or more that contain a digit, and match that tail across
  stories published on the same day (disjoint owner groups).
- **c. Stemmed title token overlap >= 0.60 + same named entity.** Jaccard
  overlap `|A intersection B| / |A union B|` on stemmed headline tokens
  after stopword removal (simple suffix strip `-ing`, `-ed`, `-es`, `-s`),
  plus at least one shared allowlisted named entity in both headlines.
  Note: using overlap coefficient `|A intersection B| / min(|A|,|B|)` instead
  of Jaccard adds 3 single-token `Victoria` false pairs (3/6 = 0.50), which
  confirms why the symmetric Jaccard definition is used.

## Results (hand-read every proposed pair)

Pre-ship measurements on the same seeded sample; "Proposed" is the pre-ship count (after shipping key a, key a and key c have 0 current unmerged proposals because those pairs are merged).

| Key | Proposed | True | False | Precision | Recall gain | >=0.95 | Decision |
|---|---:|---:|---:|---:|---:|---|---|
| a: rare headline entity + event verb + 12h | 4 | 4 | 0 | 1.000 | 0/100 | yes | **ship best** |
| b: URL slug tail + same day | 7 | 0 | 7 | 0.000 | 0/100 | no | no ship |
| c: stemmed title Jaccard >= 0.60 + entity | 3 | 3 | 0 | 1.000 | 0/100 | yes | subset of key a |

Hand-read rows: 14 total (4 + 7 + 3), all in
`tests/round45_merge_hand_read.json`.

## Key a hand-read pairs (all merge)

- `s_057d28da75b5 || s_8c68cfeefc24` (11.31h apart; Seven West Media vs News
  Corp; identical Sydney to Hobart Tribeca LOYAL lead/retirements headline).
- `s_057d28da75b5 || s_cdb01ded04f6` (8.38h apart; same Sydney to Hobart
  event and headline).
- `s_72134453db0c || s_90caf8277ef8` (5.5h apart; Seven West Media vs
  Guardian/News Corp; both cover the 28 December US attack on Cuba event —
  Australian reaction and attack explainer).
- `s_af19cd22b3b0 || s_b78b166ebec1` (8.58h apart; Seven West Media vs News
  Corp; identical David Jones nine-store closure headline).

Key a catches all three key-c exact-headline duplicate pairs plus the Cuba
same-event different-angle pair. **Shipped key a** using the exact rule
above; key c is a strict subset and does not need a separate rule. The key-a
merge and duplicate guard reduced total stories from 1668 to 1663, with 110
clean cards (57 with 1+ elements, 25 with 2+, 53 blocked; names 78, numbers
4, scores 0, dates 0).

## Key b false-merge classes

Class `url_tail_year_collision` (7 of 7): every proposed pair has URL tail
`2026`, because Guardian and ACM year-end URLs end in `-2026`. The stories
are unrelated year-end pieces: pet names vs wellness hacks, pet names vs
books quiz, pet names vs theatre list, First Dog cartoons vs Canberra
year-in-review, and Canberra year-in-review vs international-law review, TV
letdowns, and Guardian Australia stories. Examples:
`The year of the Luna: when did our pet names stop being fun? || From sugar
swaps to patient parenting: 13 wellness hacks that changed our lives in 2026`
and `The best of: First Dog on the Moon cartoons 2026 || We refused to break:
30 stories of loss, hope and resilience`.

## Key c hand-read pairs (all merge)

The same exact-headline pairs: `s_057d28da75b5 || s_8c68cfeefc24`,
`s_057d28da75b5 || s_cdb01ded04f6`, `s_af19cd22b3b0 || s_b78b166ebec1`.
