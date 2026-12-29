"""Build tests/event_2a_labelled.json from a hand read of the 200-story sample.

Run with the sample pack in /tmp/sample_pack.json (a read-only download of the
live data snapshot at 2026-12-29T06:04:36Z).  The output label file is frozen
in the repo; this script records how the hand labels were written down.
"""
import collections
import json

pack = json.load(open('/tmp/sample_pack.json'))
stories = pack['stories']
meta = {}


def add(gid, label, reason, action='none'):
    meta[gid] = {'id': gid, 'label': label, 'reason': reason, 'action': action}


add('CUBA', 'US military strikes Cuban military and naval targets in Havana on 28 December, with reactions and protests', 'All articles report the US precision strike on Havana and its immediate reaction on 28-29 December', 'military_strike')
add('IMPEY', 'AFL player Jarman Impey dies after a boat capsizes on the Murray River near Moama/Torrumbarry on 28 December', 'All articles report the same Murray River boat capsize and search for Jarman Impey', 'death')
add('ALTONA', 'Man and girl killed when an out-of-control jet ski hits swimmers at Altona Pier, Melbourne, on 28 December', 'All articles report the same fatal jet-ski collision at Altona Pier', 'death')
add('TREE', 'Mother of two killed when a tree falls on a holiday home near Daylesford, Victoria, on 28 December', 'Articles report the same tree fall on a Daylesford holiday home; M026 adds a later tribute to the same victim', 'death')
add('TEST', 'Australia v New Zealand third Test (Boxing Day Test) at the MCG, 26-29 December 2026', 'Articles report the same MCG Boxing Day Test between Australia and New Zealand', 'match_result')
add('S2H', 'Tribeca LOYAL wins the 2026 Sydney to Hobart yacht race after a River Derwent finish', 'Articles report the same 2026 Sydney to Hobart race, including previews and the line-honours result', 'match_result')
add('DJONES', 'David Jones closes nine stores and enters voluntary administration in late December 2026', 'Articles report the same David Jones voluntary administration and store closures', 'closure')
add('NEXTDC', 'NextDC rejects a Goodman Group and Digital Realty proposal for board seats and a control push on 29 December', 'Articles report the same NextDC board rejection of the Goodman/Digital Realty approach', 'court_ruling')
add('DATACENTRE', "Data centre backlash threatens Australia's 2027 growth forecast", 'Single background analysis article inside the NextDC card; it reports a separate data-centre backlash issue', 'announcement')
add('WARNER_TRAIN', 'David Warner and Cameron Bancroft train with Sydney Thunder before a Perth Scorchers clash', 'Single preview article inside the Bancroft card; it reports a separate training session, not the Renegades match', 'announcement')
add('QANTAS_VEGAS', 'Qantas launches its first non-stop flight from Australia to Las Vegas', 'Article reports the new Qantas Las Vegas route, not the VietJet domestic plan', 'announcement')
add('VIETJET', 'VietJet seeks to shake up Australian domestic flights and puts Qantas and Virgin on notice', 'Single VietJet article inside the Qantas card; it reports a separate airline plan', 'announcement')
add('MEGASPEED', 'Singapore charges Megaspeed over alleged diversion of Nvidia AI chips to China', "Two articles report the Singapore charges against Megaspeed, not Trump's chip bill", 'charge')
add('HILLRIVER', 'Man airlifted after a quad bike incident near Jurien Bay (Hill River)', 'Single WA quad-bike incident inside the Forrest Highway card; it is a separate accident', 'injury')
add('HERVEY_FOUND', 'Missing 22-year-old Hervey Bay woman found after a public appeal', 'Single missing-woman article inside the Forrest Highway card; it is a separate case', 'missing_person')
add('IRUKANDJI', "Woman airlifted after a suspected Irukandji jellyfish sting at K'gari", 'Single jellyfish-sting article inside the Forrest Highway card; it is a separate incident', 'injury')
add('CYCLONE', 'Tropical low/Cyclone Owen threatens Far North Queensland with heavy rain and flooding, 28-29 December', 'Articles report the same Far North Queensland cyclone threat and heavy rain', 'weather_event')
add('FIREDANGER', 'Catastrophic fire danger and extreme heat forecast for Victoria and South Australia on 28-29 December', 'Articles report the same Victorian/South Australian fire-danger and heatwave event, not the Queensland cyclone', 'weather_event')
add('QHEATWAVE', 'Queensland braces for a heatwave with Outback temperatures up to 47C', 'Single Queensland heatwave article inside the cyclone card; it reports a separate heat event', 'weather_event')
add('WHITBY', "Watch and act alert issued for the Whitby bushfire in WA's south on 28 December", 'Article reports the WA Whitby bushfire, not the Tasmanian Underwood blaze', 'fire')
add('TAS_FIRE', 'Watch and act alert issued for the Underwood bushfire threatening Launceston suburbs', 'Article reports the Tasmanian Underwood bushfire, not the WA Whitby blaze', 'fire')
add('MELB_HOBART', 'Melbourne to Hobart yacht race starts on a re-routed course after severe weather', 'Article reports the Melbourne to Hobart race start/re-route, a different race from the Launceston to Hobart result', 'announcement')
add('LAUNCESTON_HOBART', 'Launceston to Hobart yacht race won by Jeremy Smith and Gus McKay; Melbourne to Hobart Westcoaster cancelled', 'Article reports the Launceston to Hobart result and Westcoaster cancellation, a separate race event', 'match_result')
add('NT_RESCUE', 'Couple rescued by helicopter after their jet ski sinks off an NT island on 28 December', 'Two articles report the same Northern Territory jet-ski rescue', 'rescue')
add('ATSB', "Northern Territory's biggest ATSB transport reports of 2026, including the Air Frontier crash", 'Single ATSB review article inside the NT rescue card; it reports a separate annual report', 'announcement')
add('RUBIO', 'Speculation grows about Marco Rubio running for US president in 2028', 'Two single-outlet articles discuss the same Rubio 2028 presidential speculation', 'election_vote')

M = {
    'M002': ('Man charged after attacking a mother and her three-year-old son with a metal pole in a Warnbro shopping-centre bathroom, Perth, on 26 December', 'All articles report the same Rockingham/Warnbro bathroom attack and charge', 'charge'),
    'M003': ('Janus Electric grounds its truck fleet after a battery fire at a Moorebank charging station; shares fall $28m', 'All articles report the same Janus battery fire and fleet grounding', 'fire'),
    'M004': ('Teenager hospitalised after a rock is thrown through a car window in Bentley, Perth, on 29 December', 'All articles report the same Bentley rock attack on a moving car', 'injury'),
    'M005': ('Boxing Day retail sales are flat or weak, mirroring a soft Australian economy', 'All articles report the same Boxing Day sales result and weak retail outlook', 'business_result'),
    'M006': ('Federal police seize the drug cocktail Happy Water in a Sydney raid and issue an urgent warning', 'All articles report the same Happy Water seizure and health warning', 'announcement'),
    'M007': ('Bondi terror attack ruling sparks a NSW push to overhaul child crime victim payments; Jewish leader warns threat remains', 'All articles report the same Bondi attack royal commission/victim payout aftermath', 'court_ruling'),
    'M010': ('Man charged with lighting six bushfires in Tasmania during a total fire ban on 29 December', 'All articles report the same Tasmanian bushfire charges', 'fire'),
    'M011': ('Tony Popovic departs as Socceroos head coach after two years in charge', 'All articles report the same Popovic departure and replacement search', 'resignation_appointment'),
    'M012': ('Former AFL player Kevin Caton charged over an alleged one-punch attack outside a Perth venue on 29 December', 'Both articles report the same Kevin Caton charge', 'charge'),
    'M015': ('ABC cricket broadcaster Jim Maxwell announces retirement after a 53-year career', 'All articles report the same Jim Maxwell retirement announcement', 'resignation_appointment'),
    'M017': ('Woolworths pauses facial recognition and runs grocery fire sales as cyber-attack losses climb to $1.1bn', 'Both articles report the same Woolworths cyber-attack disruption', 'business_result'),
    'M019': ("Guide to the best places to watch Sydney's New Year's Eve fireworks", 'Both articles report the same Sydney NYE fireworks viewing advice', 'announcement'),
    'M020': ('Australian box office passes $1bn for the first time since 2019', 'Both articles report the same Australian box-office milestone', 'business_result'),
    'M022': ('Dog slashed with a machete during a brawl between two groups in Orange, NSW, on 28 December', 'All articles report the same Orange machete brawl and injured dog', 'assault_attack'),
    'M023': ('Master Builders warns of a deepening housing crisis amid a large housing shortfall', 'All articles report the same Master Builders housing warning', 'announcement'),
    'M024': ('Queensland father allegedly caught speeding twice within seven minutes on 29 December', 'All articles report the same double-speeding incident', 'charge'),
    'M027': ("Nigeria approves three mining lease transfers for Chariot Resources' Fonlo and Saki lithium projects", 'All articles report the same Nigerian approval for Chariot Resources', 'approval_licence'),
    'M028': ('Putin admits a Russian missile crossed into Finnish airspace and calls it unintentional', 'All articles report the same Russian missile incursion into Finland', 'military_strike'),
    'M032': ('NT announces a $1.1bn Beetaloo solar, battery and gas power plan with an AI data-centre hub', 'Both articles report the same Northern Territory Beetaloo power plan', 'announcement'),
    'M036': ('Beyond The Valley music festival cancels its first two days because of extreme heat and fire danger', 'All articles report the same Beyond The Valley cancellation', 'announcement'),
    'M040': ('Two people die and others are missing after a building collapse following an explosion in western Germany on 28 December', 'Both articles report the same German building collapse', 'death'),
    'M041': ('South Africa v England second Test at Centurion on 27-29 December; Bedingham scores 182', 'All articles report the same Centurion second Test', 'match_result'),
    'M044': ('Frank Ocean posts a cryptic teaser and releases his first new music since 2021', 'All articles report the same Frank Ocean new-music teaser/release', 'announcement'),
    'M046': ('US seeks direct talks with Iran through JD Vance and Scott Bessent; Iran rejects the proposal', 'All articles report the same US-Iran direct talks proposal and Iranian rejection', 'announcement'),
    'M048': ("Radomir Saicic wins Serbia's presidential election, boycotted by the main opposition", 'All articles report the same Serbian presidential election result', 'election_vote'),
    'M049': ('Ousted Bangladesh PM Sheikh Hasina is blocked from returning home and faces arrest if she enters', 'All articles report the same Hasina border return attempt', 'arrest'),
    'M050': ('Nathan Cleary and Mary Fowler announce their engagement with snowy European photos', 'All articles report the same Cleary/Fowler engagement', 'announcement'),
    'M051': ('Newspoll shows Labor support falling to a record low 25 per cent and Albanese trailing Angus Taylor', 'All articles report the same Newspoll result and Labor decline', 'election_vote'),
    'M052': ('Man fined and evicted from the MCG after entering the field dressed as an ICC official during the Boxing Day Test', 'Both articles report the same MCG pitch-invasion stunt', 'charge'),
    'M056': ('Bunnings warns online customers they may be affected by a customer-data breach', 'Both articles report the same Bunnings data-breach warning', 'cyber_breach'),
    'M057': ('Customers of a liquidated camper-trailer business are offered a lifeline by an investor group', 'All articles report the same camper-trailer business liquidation and investor offer', 'business_result'),
    'M058': ('Three family members injured when a Jeep drives over their tent at a Riverland camping trip in South Australia', 'All articles report the same Jeep-into-tent camping accident', 'injury'),
    'M059': ("Players' union warns Cricket Australia to adapt contracts or lose stars to franchise cricket deals", 'Both articles report the same Cricket Australia contract warning', 'announcement'),
    'M060': ('Illawarra Hawks beat NZ Breakers in the NBL; Raul Neto limps off injured', 'Both articles report the same Hawks-Breakers NBL match', 'match_result'),
    'M061': ('Russian strikes on Kyiv kill civilians and injure 13 after the Christmas ceasefire expires', 'All articles report the same post-ceasefire Russian strikes on Kyiv/Ukraine', 'military_strike'),
    'M062': ('Joel Davies builds a first-over wicket reputation to rival Mitchell Starc in T20 and BBL cricket', 'All articles report the same Joel Davies first-over wicket run', 'match_result'),
    'M063': ('Federal minister accuses the Coalition of stoking fear and panic over AI-supercharged cyber attacks', "Both articles report the same minister's cyber-attack criticism", 'announcement'),
    'M064': ('Tennis player Jelena Dokic announces her engagement to partner Yane Veselinov', 'All articles report the same Jelena Dokic engagement', 'announcement'),
    'M065': ('Victoria Police operation Tiana shuts 211 black-market tobacco stores across 50 suburbs', 'Both articles report the same Victorian tobacco-store crackdown', 'closure'),
    'M067': ('Israel kills Hezbollah military commander Mohammed Ali Sharf and strikes eastern Lebanon on 26-27 December', 'All articles report the same Israeli strike on the Hezbollah commander and Lebanon', 'military_strike'),
    'M068': ('Manchester United beat Nottingham Forest 2-0 with a Marcus Rashford goal in the Premier League', 'All articles report the same Manchester United v Nottingham Forest match', 'match_result'),
    'M069': ('At least 21 people killed in a stadium crowd crush before a Tiakola concert in Yaounde, Cameroon, on 26 December', 'All articles report the same Cameroon concert stadium crush', 'death'),
    'M070': ("Aiden Markram's thrown bat hits an England fan in the stands during the second Test at Centurion", 'All articles report the same Markram thrown-bat incident', 'injury'),
    'M071': ('Footballer Boyden George, 18, dies in a crash in South Trayning that also kills a 14-year-old', 'All articles report the same Boyden George fatal crash', 'death'),
    'M072': ('A 24-year-old father dies after going missing while kayaking on Kangaroo Lake near Swan Hill', 'All articles report the same Kangaroo Lake kayaking death/search', 'death'),
    'M073': ("Police hunt a motorcyclist who escaped into Brisbane's tunnel network after a pursuit", 'All articles report the same Brisbane motorcyclist police pursuit', 'arrest'),
    'M074': ('Man arrested after a 65-year-old is allegedly stabbed in the chest with a spear gun at Wallsend, Newcastle', 'All articles report the same Wallsend spear-gun attack and arrest', 'arrest'),
    'M075': ('Elderly woman dies and her son is seriously hurt in a house fire in Logan, south of Brisbane', 'All articles report the same Logan house fire', 'fire'),
    'M076': ('NDIS fraud taskforce records its best year with record convictions and jail terms', 'All articles report the same NDIS fraud crackdown results', 'sentence'),
    'M077': ('Head-on crash at Bega on the NSW South Coast kills one man and injures five people', 'Both articles report the same Bega head-on crash', 'crash'),
    'M079': ('Experts advise avoiding yellow clothing and shiny jewellery to reduce shark-attack risk this summer', 'All articles report the same shark-attack safety advice', 'announcement'),
    'M080': ('Former NSW Liberal candidate Scott Yung charged over unlawful 2019 election donations', 'All articles report the same Scott Yung electoral-commission charges', 'charge'),
    'M081': ('JK Rowling backs the casting of Paapa Essiedu as Snape in the new Harry Potter TV series', 'Both articles report the same Rowling casting comment', 'announcement'),
    'M082': ('Christmas Day fire at a retirement home in Porto Belo, Brazil, kills 14 people', 'Both articles report the same Brazil retirement-home fire', 'fire'),
    'M083': ("Protest against Israel's new Eisenkot government turns violent in Tel Aviv on 26 December", 'All articles report the same Tel Aviv protest and clashes', 'protest'),
    'M084': ('Queensland police officer dies while chasing a man who fled a police station', 'Both articles report the same police-officer death during a chase', 'death'),
    'M085': ('Sydney Sixers spinner Jafer Chohan suffers a facial fracture in an SCG collision with teammate Lachlan Shaw', 'All articles report the same Chohan/Shaw on-field collision', 'injury'),
    'M086': ('Calls grow for tougher regulation of smart glasses', 'Both articles report the same smart-glasses regulation warning', 'announcement'),
    'M087': ("Brisbane's Story Bridge closes until 18 January for 24-hour maintenance", 'Both articles report the same Story Bridge closure', 'closure'),
    'M088': ('Nepal flood survivors remain in temporary housing as rebuilding funds fall short; Australians raise $20m', 'Both articles report the same Nepal flood recovery and fundraising', 'business_result'),
    'M089': ('Boko Haram kills 56 Chadian soldiers in an attack in the Lake Chad area', 'Both articles report the same Boko Haram attack on Chadian troops', 'military_strike'),
    'M090': ('Jake Paul is knocked out by Cedric Doumbe in a cruiserweight boxing match in Dubai', 'All articles report the same Paul-Doumbe boxing match', 'match_result'),
    'M091': ("Review of HBO's new Harry Potter TV series adaptation", 'All articles report the same Harry Potter TV series launch/review', 'announcement'),
    'M092': ('Queen Camilla misses the royal family Christmas church service at Sandringham because of flu', 'Both articles report the same Camilla illness and missed service', 'injury'),
    'M093': ('A fragile Christmas ceasefire between Russia and Ukraine appears to hold despite violations', 'All articles report the same Russia-Ukraine Christmas ceasefire', 'ceasefire'),
    'M094': ('Damaging winds, flash flooding and wild waves hit the NSW coast during a Christmas storm', 'All articles report the same NSW Christmas storm', 'weather_event'),
    'M095': ('KPMG International approves a financial bailout of its scandal-hit Australian branch', 'All articles report the same KPMG Australia bailout', 'business_result'),
    'M096': ('Man, 37, charged over a Christmas Eve house fire in Booragoon, Perth, that caused $500,000 damage', 'Both articles report the same Booragoon house fire and charge', 'fire'),
    'M097': ("Pope Leo laments the tangled threads of world affairs at Christmas Eve Mass in St Peter's Basilica", 'All articles report the same Pope Leo Christmas Eve Mass', 'announcement'),
    'M098': ("Kyiv's National Opera House stages a Christmas ballet weeks after a Russian drone attack killed a musician", 'Both articles report the same Kyiv opera Christmas show after the attack', 'announcement'),
    'M099': ('Supré apologises after a cyber-attack steals credit card details from more than 32,000 customers', 'All articles report the same Supré data breach', 'cyber_breach'),
    'M100': ('Australia name four changes for the Boxing Day Test, with Matt Renshaw out injured and Todd Murphy recalled', 'All articles report the same Australia team changes for the Boxing Day Test', 'resignation_appointment'),
}
for k, (lab, re, act) in M.items():
    add('G_' + k, lab, re, act)

add('G_M021_TOWNSVILLE', 'Townsville/North Queensland suspicious deaths: a 47-year-old Vincent man found dead with a neck wound and another NQ death', 'Two articles inside the Cooma freezer card report separate North Queensland death investigations', 'death')
add('G_M026_UTEFALL', 'Young man killed in a fall from a ute, caught on camera', 'Single article inside the Altona jet-ski card; it reports a separate ute-fall death', 'death')
add('G_M016', 'Sydney Thunder beat Melbourne Renegades and retire Cameron Bancroft out in a BBL match', 'All other articles in the Bancroft card report the same Thunder-Renegades BBL match', 'match_result')
add('G_M021', "Man charged with murder after a 92-year-old man's body is found in a chest freezer at a Cooma home, NSW", 'All other articles in the card report the same Cooma freezer murder case', 'charge')
add('G_M037', 'Teen driver airlifted and passenger injured after a ute rolls on Forrest Highway at Myalup, WA', 'Article reports the same Forrest Highway ute crash', 'crash')
add('G_M045', 'Trump will allow a China AI-chip export control bill to become law without signing it', 'All other articles report the same Trump chip-bill decision', 'announcement')

assign = {
    'M001': 'IMPEY', 'M002': 'G_M002', 'M003': 'G_M003', 'M004': 'G_M004', 'M005': 'G_M005', 'M006': 'G_M006',
    'M007': 'G_M007', 'M008': 'CUBA', 'M009': [['NextDC', 'NEXTDC'], ['NEXTDC', 'NEXTDC'], ['data centre backlash', 'DATACENTRE']],
    'M010': 'G_M010', 'M011': 'G_M011', 'M012': 'G_M012', 'M013': 'IMPEY', 'M014': 'CUBA', 'M015': 'G_M015',
    'M016': [['David Warner and Cameron Bancroft train', 'WARNER_TRAIN']],
    'M017': 'G_M017', 'M018': 'CUBA', 'M019': 'G_M019', 'M020': 'G_M020',
    'M021': [['Townsville', 'G_M021_TOWNSVILLE'], ['two men die in separate NQ', 'G_M021_TOWNSVILLE']],
    'M022': 'G_M022', 'M023': 'G_M023', 'M024': 'G_M024', 'M025': 'CUBA',
    'M026': [['ute fall', 'G_M026_UTEFALL'], ['tree fall', 'TREE']],
    'M027': 'G_M027', 'M028': 'G_M028', 'M029': 'CUBA', 'M030': 'CUBA', 'M031': 'TREE', 'M032': 'G_M032',
    'M033': [['VietJet', 'VIETJET'], ['Qantas', 'QANTAS_VEGAS']],
    'M034': 'DJONES', 'M035': 'TEST', 'M036': 'G_M036',
    'M037': [['Hill River', 'HILLRIVER'], ['Hervey Bay woman', 'HERVEY_FOUND'], ['Irukandji', 'IRUKANDJI']],
    'M038': 'CUBA',
    'M039': [['heatwave', 'QHEATWAVE'], ['Victoria and South Australia', 'FIREDANGER'], ['Victorians warned', 'FIREDANGER'], ['Extreme heat', 'FIREDANGER'],
             ['Far North Queensland braces for possible', 'CYCLONE'], ['Destructive winds', 'CYCLONE'], ['Heavy rain expected', 'CYCLONE'], ['Qld braces for impact', 'CYCLONE'], ['Queensland dodges cyclone', 'CYCLONE'], ['Cyclone threat eases', 'CYCLONE'], ['First cyclone of the season', 'CYCLONE'], ['Cyclone threat passes', 'CYCLONE'], ['Residents warned', 'CYCLONE'], ['State braces for first cyclone', 'CYCLONE'], ['Far North Queensland braces for Category', 'CYCLONE'], ['Far North Queensland braces for Cyclone Owen', 'CYCLONE']],
    'M040': 'G_M040', 'M041': 'G_M041',
    'M042': [['Underwood', 'TAS_FIRE'], ['Whitby', 'WHITBY']],
    'M043': [['Launceston to Hobart', 'LAUNCESTON_HOBART'], ['Melbourne to Hobart', 'MELB_HOBART']],
    'M044': 'G_M044',
    'M045': [['Megaspeed', 'MEGASPEED']],
    'M046': 'G_M046',
    'M047': [['ATSB', 'ATSB'], ['Northern Territory', 'NT_RESCUE']],
    'M048': 'G_M048', 'M049': 'G_M049', 'M050': 'G_M050', 'M051': 'G_M051', 'M052': 'G_M052', 'M053': 'S2H',
    'M054': 'TEST', 'M055': 'TEST', 'M056': 'G_M056', 'M057': 'G_M057', 'M058': 'G_M058', 'M059': 'G_M059',
    'M060': 'G_M060', 'M061': 'G_M061', 'M062': 'G_M062', 'M063': 'G_M063', 'M064': 'G_M064', 'M065': 'G_M065',
    'M066': 'DJONES', 'M067': 'G_M067', 'M068': 'G_M068', 'M069': 'G_M069', 'M070': 'G_M070', 'M071': 'G_M071',
    'M072': 'G_M072', 'M073': 'G_M073', 'M074': 'G_M074', 'M075': 'G_M075', 'M076': 'G_M076', 'M077': 'G_M077',
    'M078': 'TEST', 'M079': 'G_M079', 'M080': 'G_M080', 'M081': 'G_M081', 'M082': 'G_M082', 'M083': 'G_M083',
    'M084': 'G_M084', 'M085': 'G_M085', 'M086': 'G_M086', 'M087': 'G_M087', 'M088': 'G_M088', 'M089': 'G_M089',
    'M090': 'G_M090', 'M091': 'G_M091', 'M092': 'G_M092', 'M093': 'G_M093', 'M094': 'G_M094', 'M095': 'G_M095',
    'M096': 'G_M096', 'M097': 'G_M097', 'M098': 'G_M098', 'M099': 'G_M099', 'M100': 'G_M100',
}
defaults = {'M009': 'NEXTDC', 'M016': 'G_M016', 'M021': 'G_M021', 'M026': 'ALTONA', 'M033': 'QANTAS_VEGAS',
            'M037': 'G_M037', 'M039': 'CYCLONE', 'M042': 'WHITBY', 'M043': 'MELB_HOBART', 'M045': 'G_M045', 'M047': 'NT_RESCUE'}
single_cross = {'S005': 'CUBA', 'S007': 'ALTONA', 'S022': 'ALTONA', 'S023': 'TEST', 'S024': 'CUBA', 'S030': 'CUBA',
                'S046': 'TEST', 'S047': 'TEST', 'S051': 'TEST', 'S058': 'RUBIO', 'S074': 'S2H', 'S078': 'S2H', 'S093': 'S2H'}
single_action = {
    'S001': 'charge', 'S002': 'announcement', 'S003': 'business_result', 'S008': 'none', 'S009': 'election_vote',
    'S011': 'crash', 'S016': 'charge', 'S017': 'business_result', 'S018': 'assault_attack', 'S019': 'approval_licence',
    'S026': 'charge', 'S028': 'weather_event', 'S031': 'announcement', 'S032': 'rescue', 'S034': 'court_ruling',
    'S036': 'announcement', 'S040': 'announcement', 'S048': 'announcement', 'S049': 'assault_attack', 'S050': 'fire',
    'S055': 'announcement', 'S057': 'closure', 'S059': 'announcement', 'S060': 'outbreak', 'S062': 'announcement',
    'S067': 'match_result', 'S071': 'rescue', 'S072': 'announcement', 'S073': 'announcement', 'S076': 'announcement',
    'S081': 'match_result', 'S082': 'announcement', 'S083': 'announcement', 'S084': 'injury', 'S086': 'arrest',
    'S088': 'closure', 'S089': 'business_result', 'S090': 'announcement', 'S091': 'election_vote', 'S092': 'death',
    'S094': 'military_strike', 'S095': 'resignation_appointment', 'S099': 'announcement',
}

group_articles = collections.defaultdict(list)
group_stories = collections.defaultdict(list)
story_rows = []
for sid, st in stories.items():
    key = st['key']
    if key in assign:
        rule = assign[key]
        if isinstance(rule, str):
            for a in st['articles']:
                group_articles[rule].append(a['link'])
            gids = [rule]
        else:
            gids = []
            for a in st['articles']:
                gid = None
                for substr, g in rule:
                    if substr.lower() in a['title'].lower():
                        gid = g
                        break
                if gid is None:
                    gid = defaults[key]
                if gid not in gids:
                    gids.append(gid)
                group_articles[gid].append(a['link'])
    else:
        if key in single_cross:
            gid = single_cross[key]
        else:
            gid = 'G_' + key
            add(gid, st['headline'], 'Single-outlet article; no other sampled story reports this event', single_action.get(key, 'none'))
        for a in st['articles']:
            group_articles[gid].append(a['link'])
        gids = [gid]
    for gid in gids:
        if sid not in group_stories[gid]:
            group_stories[gid].append(sid)
    story_rows.append({'id': sid, 'key': key, 'type': st['type'], 'headline': st['headline'], 'published': st['published'],
                       'section': st['section'], 'outletCount': st['outletCount'], 'groupIds': gids})

missing = [g for g in group_articles if g not in meta]
print('missing meta', missing[:10], len(missing))
for g in missing:
    add(g, 'Unlabelled group', 'placeholder', 'none')
all_links = {a['link'] for st in stories.values() for a in st['articles']}
assigned = [l for ls in group_articles.values() for l in ls]
print('sample links', len(all_links), 'assigned', len(assigned), 'dupes', len(assigned) - len(set(assigned)), 'groups', len(group_articles), 'stories', len(story_rows))

groups = []
for gid, info in meta.items():
    if gid not in group_articles:
        continue
    groups.append({'id': gid, 'label': info['label'], 'reason': info['reason'], 'action': info['action'],
                   'storyIds': sorted(group_stories[gid]), 'articleLinks': sorted(set(group_articles[gid]))})
groups.sort(key=lambda x: x['id'])

out = {
    'version': 1,
    'liveUpdated': '2026-12-29T06:04:36Z',
    'seed': pack['seed'],
    'criteria': 'Two articles are in the same group when a hand read of their stored title and feed summary shows the same who, what and where on the same day or consecutive days. Stored article text is the title plus the feed summary field; this is the text the collector stores. Previews, reactions and follow-ups on the same event stay in that event group. Background analysis and a different incident stay separate.',
    'sample': {
        'totalStories': len(story_rows),
        'multiOutletStories': sum(1 for r in story_rows if r['type'] == 'M'),
        'singleOutletStories': sum(1 for r in story_rows if r['type'] == 'S'),
        'multiMethod': 'the 100 newest clean multi-outlet cards in the live corpus at 2026-12-29T06:04:36Z: outletCount>=2, not sameOwnerCopy, not syndicated, not nonNews, copyCount>=2; this covers shards 2026-12.json through 2026-12-17.json fully plus the newest such card in 2026-12-18.json',
        'singleMethod': '100 single-outlet cards drawn with random.Random(20261229).sample from the sorted ids of all 1390 single-outlet cards in the live corpus',
        'storyIds': [r['id'] for r in story_rows],
    },
    'stories': story_rows,
    'groups': groups,
}
open('tests/event_2a_labelled.json', 'w').write(json.dumps(out, indent=1, ensure_ascii=False))
print('written groups', len(groups), 'multi groups span>1 story', sum(1 for g in groups if len(g['storyIds']) > 1))
print('action counts', collections.Counter(g['action'] for g in groups))
for g in groups:
    if len(g['storyIds']) > 1:
        print('shared', g['id'], len(g['storyIds']), g['storyIds'][:6])
