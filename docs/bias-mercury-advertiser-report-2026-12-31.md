# Bias evidence report: The Mercury and The Advertiser

Date: 31 December 2026
Author: Bias researcher (Breadth)
Branch: `bias/mercury-advertiser-evidence`
Scope: evidence for the live labels only. No code, grouping logic, truth file or pass mark was changed.

## Note on the existing format

I searched `main` and every remote branch, and the commit history, for an earlier bias evidence register or bias research report. No separate file exists. The only existing label register in the repo is `docs/data/outlets.json`: each outlet has `label`, `point`, `confidence` and `whyLabel`, and `docs/about.html` repeats the `whyLabel` text. I followed that field format here. If another bot owns an external register, this report can be copied into it.

Current live labels (from `docs/data/outlets.json`, checked 25 December 2026):

| Outlet | Label | Point | Confidence | Method text |
|---|---|---:|---|---|
| The Advertiser (`advertiser`) | Leans right | 4 | Medium | Breadth method v2.1: the outlet's own federal election editorial position, and recent peer-reviewed or university research on its news content |
| The Mercury (`mercury`) | Leans right | 4 | Medium | Breadth method v2.1: same two streams |

Breadth never uses "fake" or "lies" as an outlet label. Nothing below uses those words as a label.

## What counts as a source type

Every source below is marked as one of:

- **Media-bias rating body**: a group that publishes outlet bias ratings (for example Media Bias/Fact Check).
- **Published study**: a peer-reviewed paper, university research, or a dated research report with a stated method.
- **Outlet's own consistent pattern**: the outlet's own editorials or coverage over time, recorded by a dated source.

## The Advertiser (adelaidenow.com.au, News Corp)

### Verdict

**Leans right (4 of 5) is defensible.** The strongest recent dated evidence is the outlet's own federal election editorial record, recorded in a published 2025 research report, plus its 2025 editorial framing. A media-bias rating body also rates it Right, but that page is old. Confidence Medium is honest; the 2025 editorial did not formally back the Coalition, which is the main contest point.

### Sources

1. **The Australia Institute, "Declining legacy media influence on Australian elections", 15 May 2025, Appendix 1 endorsement table.**
   - URL: https://australiainstitute.org.au/wp-content/uploads/2025/05/P1837-Declining-legacy-media-influence-on-Australian-elections-Web.pdf
   - Type: **published study / research report** (think tank, dated, table of newspaper endorsements 1996-2025).
   - What it says: The Advertiser row is `LNP LNP LNP LNP LNP ALP LNP LNP LNP LNP Oth*` for 1996, 1998, 2001, 2004, 2007, 2010, 2013, 2016, 2019, 2022 and 2025. That is 9 endorsements of the Liberal-National Coalition out of 10 party endorsements in the period, with Labor once (2010). The key says `Oth*` for The Advertiser in 2025 means it "endorsed a majority for either major party", so 2025 was not a formal Coalition endorsement.
   - Weight: strong for the outlet's own consistent editorial pattern. It is a think-tank report, not peer-reviewed.

2. **The Sydney Morning Herald, "Federal election 2025: Every major Australian newspaper's endorsement for prime minister on election day", 2 May 2025.**
   - URL: https://www.smh.com.au/business/companies/who-s-backing-who-every-newspaper-s-pick-for-prime-minister-20250501-p5lvup.html
   - Type: **dated record of the outlet's own editorial position** (news report quoting the editorial).
   - What it says: The Advertiser heading is "A majority for either major party". The quoted editorial says: "Peter Dutton would be stronger on national security [...] Our energy security would be safer in his hands. But if you want to win an election, you have to be able to win a campaign – and Dutton failed on that score. Should Labor win tomorrow, their campaign of lies will haunt them. [...] for the good of the country, one of them must win majority government lest our futures be in the hands of the mad Greens, self-serving teals or the independent rabble."
   - Weight: strong for right-leaning framing in the most recent federal election editorial, even without a formal Coalition endorsement. Note: the word "lies" appears inside a quotation from the outlet's editorial. It is not used here as a Breadth label and "Leans right" remains the label.

3. **Media Bias/Fact Check, "The Advertiser – Bias and Credibility".**
   - URL: https://mediabiasfactcheck.com/the-advertiser
   - Type: **media-bias rating body**.
   - What it says: Bias Rating RIGHT, Factual Reporting MIXED, Country Australia, newspaper, Medium Credibility.
   - Weight: supports the direction of the label, but the page is dated 2017-09-20, so it is **not recent** and cannot be the only source. MBFC's own methodology page says bias is an editorial judgment, not a scientific measure.

4. **Ananyev & Volkova, "Media ownership and ideological slant: Evidence from Australian newspaper mergers", PLOS ONE 19(12): e0315137, published 31 December 2024.**
   - URL: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0315137
   - Type: **peer-reviewed study**.
   - What it says: using 30 million articles from more than 200 Australian newspapers and parliamentary speech text, News Corp-owned papers that stayed under News Corp shifted toward a conservative (pro-Coalition) slant after the 2016 acquisition (effect about 26% of a standard deviation). The study masks individual newspaper IDs, so it does **not** name The Advertiser separately.
   - Weight: context only. It supports the general News Corp pattern but is not outlet-specific evidence for The Advertiser.

5. **Victoria Fielding, "The Advertiser SA Election: Democracy is the Loser", submission to the ACCC Digital Platforms Inquiry, April 2018.**
   - URL: https://www.accc.gov.au/system/files/Victoria%20Fielding%20(April%202018).pdf
   - Type: **published research submission** (University of South Australia PhD candidate; dated; case-study content analysis of The Advertiser's January-March 2018 SA election coverage).
   - What it says: The Advertiser gave little attention to Labor election policy announcements, so readers did not get balanced coverage of the alternative government.
   - Weight: supporting, but 2018 and about state election coverage, not the most recent source.

6. **Victoria Fielding & Matt Hart, "Measuring Balance and Bias in Sports Journalism: Analysis of Fair and Consistent Australian Rules Football Reporting", Journalism & Mass Communication Quarterly, first published online 13 April 2026.**
   - URL: https://journals.sagepub.com/doi/10.1177/10776990261433885
   - Type: **peer-reviewed study**.
   - What it says: The Advertiser's AFL coverage shows bias toward the Adelaide Crows over Port Adelaide across space, advocacy and tone; the authors link it to commercial and ideological subjectivity.
   - Weight: shows a recent, peer-reviewed pattern of bias in The Advertiser's news reporting, but it is about sport, not left/right politics. It cannot support "Leans right" on its own.

### Honest limit on The Advertiser

The 2025 editorial did not formally endorse the Coalition, and one 2010 endorsement went to Labor. Under method v2.1 the label is still supported by the consistent editorial record (9 of 10 party endorsements to the Coalition) and the right-leaning 2025 editorial quotation. If Breadth later requires a recent university study of political news content for Medium confidence, The Advertiser would have to move to Low confidence; the current Leans right label is still the honest choice over Centre or Split.

## The Mercury (themercury.com.au, News Corp)

### Verdict

**Leans right (4 of 5) is only partly defensible today.** There is one solid recent dated university source naming The Mercury and one recent dated record of its own 2025 federal election editorial. Both point right. But the outlet's endorsement history is mixed, and no recent study of its news content gives a left/right slant. No Media Bias/Fact Check page exists for The Mercury (the review URL returns HTTP 404).

- If the method accepts the 2025 federal election editorial as stream 1, **Leans right is defended, but confidence should be Low, not Medium**.
- If the method requires a recent research source on the outlet's news content for Medium confidence, the honest alternative is **Split** (the two streams conflict), following the same use of Split as the Australian Financial Review.

### Sources

1. **Reuters Institute for the Study of Journalism (University of Oxford), Digital News Report 2026: Australia, 16 June 2026, author Sora Park, News & Media Research Centre, University of Canberra.**
   - URL: https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2026/australia
   - Type: **university research commentary** (dated; the page carries a university author and institutional affiliation).
   - What it says: "The 2025 federal election marked a shift in how the media shape voting decisions. News Corp-owned publishers – The Australian, The Courier Mail, The Daily Telegraph, The Mercury, and Herald Sun – as well as Seven West Media's The West Australian and The Nightly explicitly endorsed the right-of-centre Coalition."
   - Weight: strong and recent naming of The Mercury as an outlet that endorsed the right-of-centre Coalition in 2025. Limit: it records the endorsement position; it is not a content-slant study of The Mercury's news pages.

2. **The Sydney Morning Herald, "Federal election 2025: Every major Australian newspaper's endorsement for prime minister on election day", 2 May 2025.**
   - URL: https://www.smh.com.au/business/companies/who-s-backing-who-every-newspaper-s-pick-for-prime-minister-20250501-p5lvup.html
   - Type: **dated record of the outlet's own editorial position**.
   - What it says: "The Hobart Mercury (News Corp): A Dutton-led Coalition government." Quoted editorial: "Labor has had three years to provide greater economic stability for struggling families. The Mercury believes the Coalition is better equipped to provide that economic light at the end of the tunnel." Past endorsements listed: 2010 Gillard (Labor), 2013 Abbott (Coalition), 2016 Turnbull (Coalition), 2019 no endorsement, 2022 no endorsement.
   - Weight: strong for the most recent federal election editorial, which supports Leans right.

3. **The Australia Institute, "Declining legacy media influence on Australian elections", 15 May 2025, Appendix 1 endorsement table.**
   - URL: https://australiainstitute.org.au/wp-content/uploads/2025/05/P1837-Declining-legacy-media-influence-on-Australian-elections-Web.pdf
   - Type: **published study / research report**.
   - What it says: Hobart Mercury row for 1996-2025: `No LNP LNP LNP ALP ALP LNP LNP No No LNP`. That is 6 Coalition endorsements, 2 Labor endorsements (2007 and 2010) and 3 elections with no endorsement.
   - Weight: important contrary evidence. It shows a mixed record, not a one-sided one, and is the reason Medium confidence is too high.

4. **ABC News, "News Corp's Mercury journalists express concern over newspaper's Hobart stadium stance", 14 December 2026 (and "Greg Barns quits as Mercury columnist after Macquarie Point stadium article rejected", 13 December 2026).**
   - URLs: https://www.abc.net.au/news/2026-12-14/mercury-union-members-frustrated-by-stadium-stance/107495936 and https://www.abc.net.au/news/2026-12-14/greg-barns-quits-as-mercury-columnist-over-stadium-piece/107494202
   - Type: **dated news report of the outlet's own editorial pattern** (not a bias rating body and not a study).
   - What it says: Mercury journalists said they were "deeply disappointed" after the editor refused to publish a column by Greg Barns critical of the $1.54 billion Macquarie Point stadium. Their statement said: "We note with concern a pattern of rejecting news stories critical of the stadium, of excluding or ignoring opposing views and of placing critical stories far less prominently than stories that support the project." Barns quit after 24 years and said the paper had taken a "highly partisan view" of the stadium, featuring positive stories to a much greater extent than negative ones. A University of Tasmania journalism lecturer, Claire Konkes, called the interference terrible but described The Mercury as "always been a mixed beast".
   - Weight: recent evidence of a one-sided editorial line on a major state issue, but it is about a development project, not left/right party politics. It supports the outlet's own consistent pattern of editorial control, not directly "Leans right".

5. **Tasmanian Inquirer, "The Mercury accused of spiking stadium polling story", 15 September 2026.**
   - URL: https://tasmanianinquirer.com.au/news/the-mercury-accused-of-spiking-stadium-polling-story
   - Type: **dated news report of the outlet's own editorial pattern**.
   - What it says: a pro-stadium group's opponent, Our Place spokesperson Roland Browne, said The Mercury accepted an exclusive on stadium polling and then decided not to publish it. The report calls The Mercury "the pro-stadium Mercury".
   - Weight: supporting pattern on the same issue, from a single partisan source. Used with care.

6. **Crikey Bias-o-meter: The newspapers, 25 June 2007.**
   - URL: https://www.crikey.com.au/2007/06/26/crikey-bias-o-meter-the-newspapers
   - Type: **media commentary** (not a rating body or study; old).
   - What it says: The Mercury's bias is "against stirring up trouble... unthinkingly conservative", adding that Tasmanian politics "don't easily translate to right or left wing".
   - Weight: old, opinion, direction only. Not enough on its own.

7. **Dr Kevin Bonham, "Why I've Quit Doing Paid Election Coverage For The Mercury", 11 September 2024.**
   - URL: https://kevinbonham.blogspot.com/2024/09/why-ive-quit-doing-paid-election.html
   - Type: **local analyst commentary**.
   - What it says: The Mercury "is a rare example of a Murdoch tabloid that is not particularly slanted" and serves Hobart well on local politics.
   - Weight: contrary evidence from a named Tasmanian analyst. It is one person's view and not a rating body or study, but it must be recorded because it undercuts Medium confidence in "Leans right".

8. **Media Bias/Fact Check.**
   - URL tried: https://mediabiasfactcheck.com/the-mercury/ returns HTTP 404. No MBFC rating found for The Mercury.
   - Weight: none. There is no rating-body source for The Mercury.

### Honest limit on The Mercury

The Mercury has a recent federal election editorial that clearly backed the Coalition (2 May 2025) and a June 2026 University of Canberra author at the Reuters Institute naming it among outlets that endorsed the right-of-centre Coalition. That is enough to keep a right-leaning label at **Low confidence**. It is not enough for Medium confidence, because:
- the 1996-2025 endorsement record is mixed (6 Coalition, 2 Labor, 3 none);
- a named Tasmanian analyst in 2024 called its coverage not particularly slanted;
- no recent peer-reviewed or university study measures a left/right slant in its news content;
- the strongest 2026 evidence (ABC, 13-14 December 2026) is about editorial control on the stadium issue, not left/right politics;
- there is no MBFC rating page.

If Breadth wants the label to rest on two independent streams as method v2.1 states, **Split** is the honest alternative for The Mercury. It should not be labelled Centre or Leans left: the only recent editorial and university evidence points right, not left or centre.

## Summary table

| Outlet | Live label | Defensible? | Source type that carries it | Best recent dated source | Proposed action |
|---|---|---|---|---|---|
| The Advertiser | Leans right (4/5), Medium | Yes | Published research report (think tank) + outlet's own consistent editorial pattern; old MBFC Right rating as support | Australia Institute report, 15 May 2025; SMH endorsement record, 2 May 2025 | Keep Leans right, Medium. Do not use old MBFC page as the main source. |
| The Mercury | Leans right (4/5), Medium | Partly | University research commentary (Reuters Institute, 16 June 2026) + outlet's own 2025 editorial recorded 2 May 2025 | Reuters Institute DNR Australia 2026; SMH endorsement record, 2 May 2025 | Keep Leans right only with Low confidence; otherwise change to Split. Do not claim Medium confidence. |

No code, grouping logic, truth files or pass marks were changed.
