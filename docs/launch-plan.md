# Breadth launch plan: shape, pitches, pricing and first approaches

- Date: 31 December 2026
- Author: Launch and sales (Breadth)
- Branch: `launch/launch-plan-2026-12-31` (not `main`)
- Scope: launch decision, two one-page pitches, first-customer pricing and approach lists. No code, scripting logic, truth file or pass mark was changed.
- Facts used: `docs/launch-readiness-2027-01-21.md` on `planner/launch-readiness-2027-01-21`, `team/team-log.md` on `main`, `docs/data/outlets.json` on `main`, and the live site `https://rommel-exe.github.io/breadth/` (12 Australian outlets).

## 1. Launch shape

**Choice: the narrower launch on Thursday 21 January 2027, with no grouped-story claim.**

Why:

- The full product cannot meet 21 January. Grouping fails its gate: recall 28 of 84 and 61 wrong pairs, against a bar of 80 of 84 and 0 wrong pairs. No row passes, and nothing is wired into the default path.
- The Planner's estimate for full scope is Thursday 25 February 2027. That is an estimate, not a promise, and it depends on new grouping work starting now.
- The narrow scope can run at A$0 and gives a school and a PR team a real, useful site on day one: 12 outlets with side-by-side bias labels is a true claim today; "we group the same story across outlets" is not.
- One wrong grouped story in front of a media class or a PR team would cost more trust than a later release date. Better to launch what is true and add grouping only when the gate passes.
- **This choice is conditional.** The narrow 21 January launch needs the Planner's Week 1–3 "21 Jan path" done: green tests on `main`, outlet pages for all 12 outlets, dated label evidence for all 12 labels (today only The Mercury and The Advertiser have an evidence report, and it is unmerged), owner map, share images, 404 page, and the Mercury label set to "Leans right, Low confidence". None of those existed on 31 December 2026. If they are not done by 20 January, we do not launch.

### What a school sees on day one

**Narrow launch (21 January, if the path is done):**

- A news feed of Australian news from 12 outlets, newest first, with search and outlet and label filters. One article per card. No card claims that two articles are the same story.
- An outlet page for each of the 12 outlets: who owns it, its bias label, the confidence level, the plain "why this label" note and the dated evidence behind it.
- An owner map showing which outlets share an owner (for example the Nine titles and the News Corp papers).
- Share images, an About / How we label page, and a 404 page.
- What it does **not** show: grouped story cards comparing outlets on one story, a blindspot count, or a "same story" comparison. Users can compare outlets with the outlet pages and the feed filters, not with a one-card comparison.
- Known limits to state in the classroom: labels describe outlets, not single articles; 4 of 12 outlets were flagged `warn` on 31 December 2026 after Google News rate limits, so their story counts can dip; collection can run hours apart, so the feed is not a live minute-by-minute wire.

**Full launch (25 February, estimate, only if the gate passes):**

- Everything above, plus grouped story cards showing each outlet's coverage side by side and the blindspot count. Still only if `tools/event_2b_measure.py` passes with recall at least 80 of 84 and 0 wrong pairs, and the Auditor's live sample has no wrong merges.

## 2. Pitches

Both pitches are written for the narrow launch. Do not send the grouped-story line until the gate passes and the site ships it.

### Pitch A: school (to a Head of English or a Media teacher)

**Breadth: Australian news, side by side**

Hello,

I am a Year 10 student in Melbourne and I built Breadth (Groundwork AU), a free website that shows Australian news from 12 outlets in one place.

**What it does on day one**

- One feed of recent news stories from 12 Australian outlets, including Guardian Australia, The Age, the Sydney Morning Herald, the Australian Financial Review and News Corp papers.
- Each outlet shows its bias label, from Left to Right, with a confidence level and a plain note on why it has that label. The labels describe outlets, not single articles.
- Outlet pages give the owner, the label and the dated evidence behind it. An owner map shows which papers share an owner.
- You can filter by outlet and by label.

**What it does not do yet**

- It does not group articles about the same story into one card. That feature is still being tested and is not on the site. If a class task needs one event shown across outlets, students find the outlets with the outlet pages and filters for now.

**How a class could use it**

- Media and English analysis: take one day's feed, pick an outlet, read its label and evidence, then check a story against the outlet's own words. Ask whether the label fits what students see.
- Politics and civics: use the owner map to discuss who owns the news and why that matters.
- It is free and needs only a browser. No account and no student data.

**What I am asking for**

A free trial with one class in Term 1 2027. In return I would like short feedback from you or your students on what was useful and what was wrong.

I will not quote any usage figures or learning results, because the site is new and has none yet.

Thank you,
[Name], Year 10, Melbourne
Groundwork AU, Breadth
[contact email]

### Pitch B: PR or comms team (to a PR or comms team lead)

**Breadth: see Australian news coverage across 12 outlets**

Hello,

I run Breadth (Groundwork AU), a free website that puts Australian news from 12 outlets in one feed and shows the bias label and owner behind each outlet.

**What it does on day one**

- Recent stories from 12 Australian outlets: Guardian Australia, The Age, the Sydney Morning Herald, the Australian Financial Review, The Australian, Herald Sun, Daily Telegraph, The Courier-Mail, The Advertiser, The Mercury, The Canberra Times and The West Australian.
- Each outlet has a page with its owner, a bias label, a confidence level, the plain "why this label" note and dated evidence. Labels describe the outlet, not a single story.
- An owner map shows which outlets share an owner, so you can see when several reports come from one company.
- Search, outlet filters and label filters.

**What it does not do yet**

- It does not yet group articles about the same story into one card, and it does not report a blindspot count. That is still being tested and is not on the site. Until it ships, you can track a story with search and outlet filters, but you cannot see every outlet on one card.

**Where it could help your team**

- A quick check of how a story is being described across outlets that Melbourne audiences read.
- A clear record of outlet ownership and the evidence for each bias label, which is useful when briefing a client or a spokesperson.

**What I am asking for**

A free three-month trial, no account needed, with a short call afterwards. I will be straight about what it cannot do yet.

Thank you,
[Name], Year 10, Melbourne
Groundwork AU, Breadth
[contact email]

## 3. Pricing for the first customer

The site runs at A$0 on GitHub Pages and GitHub Actions, so there is no per-user cost to cover. The price is set to get a first real customer, get honest feedback, and stay simple enough that a parent can receive the money.

| Customer | First customer price | After the pilot | Reason |
|---|---|---|---|
| School | **A$0** pilot: one class, Term 1 2027 | **A$250 per school per year** for a whole-school licence, if they want to continue | A teacher can try a free pilot without school procurement. A$250 fits a faculty budget and is easy to approve. There is no track record yet, so we ask for feedback and a reference quote instead of a fee. |
| PR or comms team | **A$0** trial for three months | **A$500 per year per team** (up to 5 people) once grouped-story cards pass their gate; **A$250 per year** if the site still has no grouping | The current site is useful for outlet and ownership checks but has no same-story card, so the pre-grouping price must be low. A$500 is small enough for a team lead to approve on a card without procurement, and is a fair price once a grouped card exists. |

Notes on money:

- **Owner is under 18.** A parent or guardian must own the payment account (for example a Stripe or PayPal account in the parent's name) and the bank account that receives the money. The student must not open a payment account or hold card details.
- The school or PR contract and any purchase order should name the parent, or a business the parent owns, as the payee. The parent should check with the ATO or an accountant about an ABN, GST and tax before the first paid invoice. Do not charge GST unless the parent's business is registered for it.
- No card details go on the Breadth site. Payment is by an invoice from the parent's account.
- Do not charge for anything the site does not do. The grouped-story feature is not sold until it ships.

## 4. First 10 schools to approach (Melbourne)

Reasons come from public school websites, VCE handbooks and a Victorian school subject listing, looked up 31 December 2026. Check the current handbook before writing to a school. Ask for the Head of English or the Head of Media / VCE Media coordinator. No person's name is used.

| # | School | Suburb | Why this school |
|---|---|---|---|
| 1 | Melbourne Girls College | Richmond | Offers VCE Media, and it is the strongest government school for Media study scores in the public listing. A large media cohort is likely. |
| 2 | Northcote High School | Northcote | Offers VCE Media with a high number of top Media results in the public listing. A Media teacher is likely to care about bias labels. |
| 3 | McKinnon Secondary College | McKinnon | Offers VCE Media. A large school with a well-used English faculty. |
| 4 | Melbourne High School | South Yarra | VCE handbook lists Media Units 1–4, and the school advertises a Media and communications path. |
| 5 | Methodist Ladies' College (MLC) | Kew | Offers VCE Media; Year 12 Media students screen major works at a cinema. Media is visible in the school's curriculum story. |
| 6 | Williamstown High School | Williamstown | Offers VCE Media with strong study results in the public listing. Near the city, easy to visit. |
| 7 | Elwood College | Elwood | Offers VCE Media and very high Media results per VCE student in the public listing. Smaller cohort to try a pilot. |
| 8 | Box Hill High School | Box Hill | The 2027 VCE handbook lists Media. A large eastern-suburbs school. |
| 9 | Footscray High School | Footscray | Study Victoria lists Media as a VCE subject. A diverse western-suburbs school; good test for plain-English labels. |
| 10 | Parkdale Secondary College | Mordialloc | Offers VCE Media in the public listing. Bayside school, useful second pilot in the south-east. |

## 5. First 10 PR and comms teams to approach (Melbourne)

Ask for the head of corporate affairs, the media manager, or the agency founder or PR director. Reasons are public facts about where the team sits and what it works on (Melbourne head offices, agency listings and directories, looked up 31 December 2026). No person's name is used.

| # | Organisation | Type | Why this team |
|---|---|---|---|
| 1 | Telstra | In-house, Melbourne head office | Large corporate affairs team at a Melbourne head office, with regular national media coverage. |
| 2 | Australia Post | In-house, Melbourne head office | Large media and communications team; a national story (post, parcels, branches) is covered across many of the 12 outlets. |
| 3 | NAB | In-house, Docklands head office | Large corporate affairs team; banking stories often run across several of the 12 outlets in one day. |
| 4 | Medibank | In-house, Docklands head office | Health insurance and health policy stories get wide coverage across Melbourne and national outlets. |
| 5 | Jetstar | In-house, Collingwood head office | Travel and airline news is covered across News Corp, Nine and Guardian outlets at once. |
| 6 | Soda Communications | PR agency, Melbourne (St Kilda Road area) | Mid-sized Melbourne consumer PR agency pitching clients to Melbourne newsrooms. |
| 7 | Piccolo PR | PR agency, Cremorne | Melbourne consumer and lifestyle PR agency; pitches to the lifestyle and news desks of the outlets in Breadth. |
| 8 | Good Talent Media | PR agency, Melbourne | Melbourne agency run by former journalists, focused on news and crisis media. Used to checking how a story lands across outlets. |
| 9 | e&c Communications | PR agency, South Yarra | Melbourne communications agency working with consumer and corporate clients. |
| 10 | University of Melbourne media and communications team | In-house, Parkville | Large university media team; research stories are picked up across the 12 outlets and need a quick cross-outlet check. |

## 6. Handover

- Send Pitch A only after the outlet pages, label evidence, owner map, share images and 404 page are live and the grouped-story copy is nowhere on the site.
- Send Pitch B under the same condition.
- Re-check school handbooks and agency details before each first email; details change.
- Ask the parent about the payment account and ABN before the first paid invoice, not before the free pilot.
