"""Build collector/actions.json and its corpus cue counts from the live snapshot."""
import collections
import json
import re

idx = json.load(open('/tmp/live_index.json'))
articles = []
for s in idx['shards']:
    d = json.load(open('/tmp/live_shards/' + s['file'].replace('/', '__')))
    for a in d['articles']:
        articles.append(a)
lab = json.load(open('tests/event_2a_labelled.json'))
lab_counts = collections.Counter(g['action'] for g in lab['groups'])

NUMBER = r"(?:\d[\d,]*(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|hundreds|thousand|thousands)"
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DAY_RE = (r"\b(?:Christmas Day|Boxing Day|New Year'?s Eve|"
          r"(?:on\s+)?(?:\d{1,2}\s+" + MONTH + r"|" + MONTH + r"\s+\d{1,2}))\b")
PLACE_RE = r"\b(?:in|at|near|outside|off|on|across)\s+(?P<place>[A-Z][A-Za-z'’-]*(?:\s+[A-Z][A-Za-z'’-]*){0,3})"

ACTIONS = [
    dict(id='death', name='Death', definition='Reports that a person or group of people died, was killed, or a body was found.',
         cues=['died', 'dies', 'dead', 'death', 'deaths', 'killed', 'kills', 'fatal', 'body found', 'found dead', 'murdered'],
         actionRegex=r'\b(?:died|dies|dead|death(?:s)?|killed|kills|fatal(?:ities)?|body found|found dead|murder(?:ed)?)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})(?:,?\s+\d{1,2})?\s+(?:has\s+)?(?:died|dies|is dead|was killed|killed|found dead)',
             r'(?:killed|kills|killing|death of|murder of)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})',
             r'(?P<subject>(?:at least\s+)?' + NUMBER + r'\s+(?:people|men|women|children|soldiers|civilians|passengers|swimmers|workers|residents|fans|victims|people))\s+(?:were\s+)?(?:killed|die|died|dead)',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:crash|fire|strike|attack|blast|collapse)\s+(?:kills?|killed|leaves?)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|men|women|children|soldiers|civilians|passengers|swimmers|workers|residents|fans|victims|dead|killed|injured)',
         templates=['{subject} died ({action})', '{number} {unit} killed in {place} on {day}']),
    dict(id='injury', name='Injury', definition='Reports that a person was hurt, hospitalised, airlifted or suffered a fracture or burns.',
         cues=['injured', 'injury', 'injuries', 'hospitalised', 'hospitalized', 'wounded', 'hurt', 'fracture', 'burns', 'airlifted'],
         actionRegex=r'\b(?:injur(?:ed|ies|y)|hospitali[sz]ed|wounded|hurt|fracture|burns?|airlifted)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:is\s+|was\s+|has\s+)?(?:hospitali[sz]ed|injured|hurt|airlifted|suffered)',
             r'(?P<subject>(?:man|woman|boy|girl|teen|teenager|child|passenger|driver|family|worker|swimmer|couple))\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|men|women|children|passengers|workers|swimmers|injured|hurt)',
         templates=['{subject} injured ({action})', '{number} {unit} injured in {place} on {day}']),
    dict(id='missing_person', name='Missing person', definition='Reports that a person is missing and/or a search is under way.',
         cues=['missing', 'search for', 'desperate search', 'feared dead', 'not been found'],
         actionRegex=r'\b(?:missing|search for|desperate search|feared dead)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:\d+\s+)?(?:is\s+)?missing',
             r'(?:search for|missing)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|men|women|children|swimmers|walkers|boat)',
         templates=['{subject} missing ({action})', '{number} {unit} missing near {place} on {day}']),
    dict(id='assault_attack', name='Assault or attack', definition='Reports a violent attack, assault, stabbing, shooting, bashing or similar offence against a person or animal.',
         cues=['attacked', 'attack', 'assaulted', 'assault', 'stabbed', 'slashed', 'shot', 'bashed', 'one-punch'],
         actionRegex=r'\b(?:attack(?:ed|s)?|assault(?:ed|s)?|stabbed|slashed|shot|bashed|one-punch|coward punch)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:charged|accused|arrested|stabbed|attacked|shot|slashed)',
             r'(?:attack(?:ed)?|stabbed|slashed|shot)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:attack|assault|stabbing|shooting)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|men|women|children|injured|hurt)',
         templates=['{subject} attacked ({action})', '{number} {unit} attacked in {place} on {day}']),
    dict(id='arrest', name='Arrest', definition='Reports that police arrested or took a person into custody.',
         cues=['arrested', 'arrest', 'in custody', 'police custody', 'taken into custody'],
         actionRegex=r'\b(?:arrest(?:ed|s)?|in custody|police custody|taken into custody)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:arrested|in custody|is in custody)',
             r'(?:arrest(?:ed)?|custody of)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})',
             r'(?P<subject>(?:man|woman|teen|teenager|boy|girl|driver|rider|suspect|pair))\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>men|women|people|suspects|arrests)',
         templates=['{subject} arrested ({action})', '{number} {unit} arrested in {place} on {day}']),
    dict(id='charge', name='Charge', definition='Reports that a person was charged or accused of an offence.',
         cues=['charged', 'charge', 'charges', 'accused of', 'charge laid'],
         actionRegex=r'\b(?:charged|charges?|charge laid|accused of)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:charged|accused|has been charged|faces)',
             r'(?:charged|charge laid against|accused)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})',
             r'(?P<subject>(?:man|woman|teen|teenager|boy|girl|driver|father|former [A-Z][\w\'’.-]+))\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>charges|counts|people|men|women)',
         templates=['{subject} charged ({action})', '{number} {unit} laid in {place} on {day}']),
    dict(id='court_ruling', name='Court ruling', definition='Reports a court, tribunal, judge or magistrate ruling, verdict, conviction or legal finding.',
         cues=['court', 'tribunal', 'magistrate', 'judge', 'ruling', 'verdict', 'convicted', 'guilty', 'acquitted'],
         actionRegex=r'\b(?:court|tribunal|magistrate|judge|ruling|verdict|convicted|found guilty|acquitted|legal action)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:court|tribunal)\b',
             r'(?:court|tribunal|judge|magistrate)\s+(?:rules?|orders?|finds?|hears?)\s+(?:that\s+)?(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:convicted|found guilty|acquitted|charged)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>years|months|charges|counts|million|billion)',
         templates=['{subject} court ruling ({action})', '{number} {unit} ruling in {place} on {day}']),
    dict(id='sentence', name='Sentence', definition='Reports a sentence, jail term or penalty imposed by a court.',
         cues=['sentenced', 'jailed', 'prison', 'behind bars', 'jail term', 'fined'],
         actionRegex=r'\b(?:sentenced|jail(?:ed)?|prison|behind bars|jail term|fined)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:sentenced|jailed|fined)',
             r'(?:sentenced|jailed|fined)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>years|months|weeks|days|dollars|million|per cent)',
         templates=['{subject} sentenced ({action})', '{number} {unit} sentence in {place} on {day}']),
    dict(id='crash', name='Crash', definition='Reports a vehicle, boat or aircraft crash, collision, rollover or capsize.',
         cues=['crash', 'crashed', 'collision', 'collided', 'rolled', 'rollover', 'capsized', 'capsize', 'ploughed'],
         actionRegex=r'\b(?:crash(?:ed|es)?|collision|collided|rolled|rollover|ploughed|plowed|smashed into|boat capsiz(?:e|ed)|capsized)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:crash|collision|rollover)\b',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:crash(?:ed)?|collided|rolled|capsized)',
             r'(?:crash|collision)\s+(?:at|near|in)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|men|women|children|passengers|vehicles|cars|boats)',
         templates=['{subject} crash ({action})', '{number} {unit} in crash at {place} on {day}']),
    dict(id='fire', name='Fire', definition='Reports a fire, blaze, bushfire or burning incident.',
         cues=['fire', 'fires', 'blaze', 'bushfire', 'flames', 'burning', 'inferno'],
         actionRegex=r'\b(?:fire|fires|blaze|bushfire|flames|burn(?:ed|ing)|inferno)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:bushfire|fire|blaze|house fire)\b',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:fire|blaze|burns?)\b',
             r'(?:fire|bushfire|blaze)\s+(?:in|at|near|threatens?)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|homes|houses|firefighters|crews|hectares|stores)',
         templates=['{subject} fire ({action})', '{number} {unit} affected at {place} on {day}']),
    dict(id='weather_event', name='Weather event', definition='Reports a cyclone, storm, flood, heatwave or severe weather warning.',
         cues=['cyclone', 'storm', 'flood', 'flooding', 'heatwave', 'severe weather', 'wild weather', 'damaging winds', 'heavy rain', 'fire danger'],
         actionRegex=r'\b(?:cyclone|storm|flood(?:s|ing|ed)?|heatwave|severe weather|catastrophic fire danger|wild weather|damaging winds|heavy rain|thunderstorm)\b',
         subjectRegexes=[
             r'(?P<subject>Cyclone\s+[A-Z][\w\'’.-]+|Tropical (?:low|cyclone)\s+[A-Z]?[\w\'’.-]*)',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:cyclone|storm|flood|heatwave|weather)\b',
             r'(?:cyclone|storm|flood|heatwave)\s+(?:hits?|lashes?|batters?|threatens?|heads? for)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s*(?P<unit>degrees?|C|km/h|mm|people|homes)',
         templates=['{subject} weather event ({action})', '{number} {unit} in {place} on {day}']),
    dict(id='election_vote', name='Election or vote', definition='Reports an election, presidential vote, referendum or published opinion poll.',
         cues=['election', 'poll', 'referendum', 'presidential vote', 'ballot', 'voters', 'vote'],
         actionRegex=r'\b(?:election|poll|referendum|presidential vote|ballot|voters?|vote)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:wins?|won|leads?|faces?|tipped|elected)\b',
             r'(?:election|poll|vote)\s+(?:in|of|for)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:election|poll|vote)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s*(?P<unit>per cent|%|points|votes|seats)',
         templates=['{subject} election/vote ({action})', '{number} {unit} in {place} on {day}']),
    dict(id='resignation_appointment', name='Resignation or appointment', definition='Reports a person leaving, resigning, retiring, stepping down, being appointed or selected for a role.',
         cues=['resign', 'resigned', 'steps down', 'step down', 'departs', 'quits', 'retire', 'retirement', 'appointed', 'named as', 'recall'],
         actionRegex=r'\b(?:resign(?:ed|s|ation)?|step(?:s|ped)? (?:down|aside)|quit(?:s|ting)?|depart(?:s|ed|ure)?|retire(?:s|d|ment)?|appoint(?:ed|ment)?|recall(?:ed)?|named as)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:resigns?|resigned|steps? down|stepped down|quits?|departs?|departed|retires?|retired|appointed|recalled)',
             r'(?:appoints?|appointed|names?|named|recalls?|recalled)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:coach|minister|CEO|chief|captain|boss|director|chair)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>years|changes|players|seats)',
         templates=['{subject} resignation/appointment ({action})', '{number} {unit} in {place} on {day}']),
    dict(id='announcement', name='Announcement', definition='Reports an official announcement, launch, warning, plan, call or statement.',
         cues=['announces', 'announced', 'launches', 'launched', 'unveils', 'warns', 'warning', 'calls for', 'urges', 'plans', 'confirms'],
         actionRegex=r'\b(?:announc(?:e|ed|es|ement)|launch(?:es|ed)?|unveil(?:s|ed)?|confirm(?:s|ed)?|warn(?:s|ed|ing)?|call(?:s|ed)? for|urge(?:s|d)?|plan(?:s|ned)?)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:announces?|announced|launches?|launched|unveils?|unveiled|warns?|warned|confirms?|confirmed|calls? for|urges?|plans?)',
             r'(?:announces?|launches?|unveils?|warns?|confirms?)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:announcement|launch|warning|plan)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s*(?P<unit>million|billion|dollars|per cent|%|stores|jobs|people|flights)',
         templates=['{subject} announcement ({action})', '{number} {unit} announced at {place} on {day}']),
    dict(id='match_result', name='Match result', definition='Reports the result of a sports match, race or competition, including line honours and knockout.',
         cues=['beat', 'beats', 'defeated', 'win', 'wins', 'won', 'loss', 'draw', 'score', 'wicket', 'knockout', 'line honours', 'test', 'match'],
         actionRegex=r'\b(?:beat|beats|defeat(?:ed|s)?|win(?:s|ning)?|won|loss|lose|loses|lost|draw|drew|score|scored|wicket|goal|knockout|line honours|premier league|test|match)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:beat|beats|defeated|downed|upset|topple|stopped)\s+[A-Z][\w\'’.-]+',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:wins?|won|claims?|claimed|takes?|took)\s+(?:line honours|the .*?(?:title|cup|match|test|race|win))',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:v|vs)\s+[A-Z][\w\'’.-]+'],
         numberRegex=r'(?P<number>\d{1,3})\s*[-–]\s*(?P<unit>\d{1,3})',
         templates=['{subject} match result ({action})', '{number}-{unit} score at {place} on {day}']),
    dict(id='transfer', name='Transfer', definition='Reports a player or staff transfer, signing, joining or move to another club or organisation.',
         cues=['transfer', 'signs', 'signed', 'joins', 'joined', 'switch', 'move to'],
         actionRegex=r'\b(?:transfer|signs?|signed|joins?|joined|move to|switch to|deal worth)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:signs?|signed|joins?|joined|moves? to|transferred)',
             r'(?:signs?|signed|joins?|joined|signing of)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})'],
         numberRegex=r'(?P<number>\$?' + NUMBER + r')\s*(?P<unit>million|billion|dollars|years)',
         templates=['{subject} transfer ({action})', '{number} {unit} deal at {place} on {day}']),
    dict(id='award', name='Award', definition='Reports an award, prize, medal, title or honour won or given.',
         cues=['award', 'awarded', 'wins', 'prize', 'medal', 'honour', 'honoured', 'named best'],
         actionRegex=r'\b(?:award(?:s|ed)?|prize|medal|honour(?:s|ed)?|named (?:best|player)|wins? (?:the )?(?:title|cup|prize))\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:wins?|won|receives?|received|given|awarded)\s+(?:the\s+)?(?:award|prize|medal|title|cup|honour)',
             r'(?:award|prize|medal)\s+(?:to|for)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>awards|medals|prizes|votes)',
         templates=['{subject} award ({action})', '{number} {unit} at {place} on {day}']),
    dict(id='business_result', name='Business result', definition='Reports company or industry financial results, sales, profit, losses, box office, bailout or administration.',
         cues=['profit', 'loss', 'losses', 'revenue', 'sales', 'earnings', 'shares fall', 'shares rise', 'box office', 'turnover', 'bailout', 'liquidation', 'administration'],
         actionRegex=r'\b(?:profit|loss(?:es)?|revenue|sales|earnings|shares? (?:fall|rise|drop|slump|jump)|market share|box office|turnover|bailout|liquidation|administration)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:profit|loss|losses|sales|revenue|earnings|shares|box office|enters?|approves?|bailout|liquidation)\b',
             r'(?:bailout of|liquidation of|administration of|sales at)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>\$?' + NUMBER + r')\s*(?P<unit>million|billion|per cent|%|sales|stores|jobs)',
         templates=['{subject} business result ({action})', '{number} {unit} result at {place} on {day}']),
    dict(id='price_rate', name='Price or rate', definition='Reports a price, rate, index, fine or cost change.',
         cues=['price', 'prices', 'rate', 'rates', 'cost', 'inflation', 'index', 'slump', 'rally', 'surge', 'soar', 'plunge', 'fined'],
         actionRegex=r'\b(?:price(?:s)?|rate(?:s)?|cost(?:s)?|inflation|interest rate|index|slump|rally|surge|soar(?:s|ed)?|plunge(?:s|d)?|fined?)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:price|rate|index|fined|fines|slumps?|rallies?|surges?|soars?|plunges?)\b',
             r'(?:price|rate|cost|index)\s+(?:of|for)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>\$?' + NUMBER + r')\s*(?P<unit>million|billion|per cent|%|dollars|cents|points)',
         templates=['{subject} price/rate ({action})', '{number} {unit} change at {place} on {day}']),
    dict(id='strike_dispute', name='Strike or dispute', definition='Reports industrial action, a strike, walkout, union dispute or pay dispute.',
         cues=['strike', 'strikes', 'walkout', 'industrial action', 'dispute', 'union', 'pay deal', 'stop-work'],
         actionRegex=r'\b(?:strike|strikes|walkout|industrial action|dispute|union|pay deal|stop-work)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:strike|strikes|walkout|dispute|union)\b',
             r'(?:workers|staff|employees|union)\s+at\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>workers|staff|days|flights|people)',
         templates=['{subject} strike/dispute ({action})', '{number} {unit} affected at {place} on {day}']),
    dict(id='outbreak', name='Outbreak', definition='Reports a disease outbreak, epidemic, infection or rising disease toll.',
         cues=['outbreak', 'epidemic', 'pandemic', 'virus', 'ebola', 'disease', 'infection', 'measles', 'flu'],
         actionRegex=r'\b(?:outbreak|epidemic|pandemic|virus|ebola|disease|infection|measles|flu)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:outbreak|virus|disease|infection|measles|flu)\b',
             r'(?:outbreak|epidemic|pandemic)\s+of\s+(?P<subject>[A-Z][\w\'’.-]+)',
             r'(?P<subject>Ebola|COVID-19|measles|influenza|flu)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>cases|deaths|people|infections)',
         templates=['{subject} outbreak ({action})', '{number} {unit} in {place} on {day}']),
    dict(id='recall', name='Recall', definition='Reports a product recall, withdrawal from sale, food safety warning or contamination.',
         cues=['recall', 'recalled', 'withdrawn from sale', 'food safety', 'contaminated', 'contamination', 'product warning'],
         actionRegex=r'\b(?:recall(?:ed|s)?|withdraw(?:n|s)? from sale|food safety|contaminat(?:ed|ion)|product warning)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:recall|recalled|withdrawn|contaminated)\b',
             r'(?:recall|recalled|withdrawal)\s+of\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>products|items|batches|kg|people)',
         templates=['{subject} recall ({action})', '{number} {unit} recalled in {place} on {day}']),
    dict(id='accident_at_work', name='Accident at work', definition='Reports a workplace or industrial accident, fall, electrocution or injury at work.',
         cues=['workplace', 'construction site', 'factory', 'mine', 'fall from', 'electrocuted', 'industrial accident', 'at work'],
         actionRegex=r'\b(?:workplace|construction site|factory|mine|fall from|electrocuted|industrial accident|at work)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:worker|workers|employee|staff)\b',
             r'(?:worker|workers|employee|staff)\s+at\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>workers|people|injured|hurt)',
         templates=['{subject} workplace accident ({action})', '{number} {unit} hurt at {place} on {day}']),
    dict(id='military_strike', name='Military strike', definition='Reports a military strike, airstrike, missile/drone attack, bombing, armed clash or invasion.',
         cues=['strike', 'strikes', 'airstrike', 'bombed', 'missile', 'drone attack', 'shelling', 'invasion', 'warplanes', 'troops', 'military attack'],
         actionRegex=r'\b(?:air ?strike|strikes? on|bomb(?:ed|ing)?|missile|drone attack|airstrikes?|shelling|invasion|military (?:strike|operation|attack)|warplanes|troops|attacks?)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:launches?|launched|conducts?|carries? out|ordered|confirms?|hits?|strikes?|kills?)\s+(?:a\s+|an\s+|the\s+)?(?:air ?strike|strike|missile|attack|drone)?',
             r'(?P<subject>(?:US|Russian|Ukrainian|Israeli|Iranian|Afghan|Chadian|Nigerian|US-led)\s+(?:military|forces|warplanes|troops|jets|aircraft))',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:strikes?|hits?|bombs?)\s+(?:on\s+)?[A-Z][\w\'’.-]+'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>missiles|drones|bombs|soldiers|people|troops|strikes)',
         templates=['{subject} military strike ({action})', '{number} {unit} in strike at {place} on {day}']),
    dict(id='protest', name='Protest', definition='Reports a protest, rally, demonstration, march or violent clash at a demonstration.',
         cues=['protest', 'protests', 'protested', 'protesters', 'rally', 'rallies', 'demonstration', 'march', 'clashes'],
         actionRegex=r'\b(?:protest(?:s|ed|ers)?|rally|rallies|demonstrat(?:e|ed|ion|ors)?|march(?:es|ed)?|clash(?:es|ed)?)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3}|Thousands(?: of [A-Z][\w\'’.-]+)?)\s+(?:protest|protesters|rally|demonstrators|march|clash)\b',
             r'(?:protest|rally|demonstration|march)\s+(?:against|over|in)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|protesters|demonstrators|thousands)',
         templates=['{subject} protest ({action})', '{number} {unit} protested in {place} on {day}']),
    dict(id='cyber_breach', name='Cyber breach', definition='Reports a cyber attack, data breach, hack, ransomware incident or scam campaign.',
         cues=['cyber attack', 'cyberattack', 'cyber breach', 'hacked', 'hackers', 'data breach', 'card details', 'ransomware', 'phishing', 'scam'],
         actionRegex=r'\b(?:cyber ?(?:attack|breach|crime)|hack(?:ed|ers|ing)?|data breach|card details|ransomware|phishing|scam(?:s|mers)?)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:cyber ?attack|hack|data breach|breach|warns?|apologises?|exposes?)\b',
             r'(?:cyber ?attack|hack|data breach|breach)\s+(?:on|at|at retailer)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){1,3})\s+(?:customers?|card details|data)\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>customers|records|accounts|people|shoppers)',
         templates=['{subject} cyber breach ({action})', '{number} {unit} affected at {place} on {day}']),
    dict(id='closure', name='Closure', definition='Reports a store, business, service, road or bridge closing, shutting or being axed.',
         cues=['closes', 'closed', 'closure', 'closed', 'shuts', 'shut down', 'shutdown', 'axed', 'withdrawn', 'collapse'],
         actionRegex=r'\b(?:clos(?:e|ed|es|ure)|shut(?:s|ting)?|shut down|shutdown|axed|withdraw(?:s|n)?|collapse)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:closes?|closed|closure|shuts?|shut down|axed|withdrawn|collapse[sd]?)\b',
             r'(?:closure|shutdown|collapse) of\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>stores|shops|jobs|sites|schools|services|days)',
         templates=['{subject} closure ({action})', '{number} {unit} closed at {place} on {day}']),
    dict(id='rescue', name='Rescue', definition='Reports a rescue, winching, saving or pulling a person from danger, including CPR.',
         cues=['rescued', 'rescue', 'winched', 'pulled from', 'saved', 'search and rescue', 'CPR', 'survivors'],
         actionRegex=r'\b(?:rescu(?:e|ed|ers)|winch(?:ed)?|pull(?:ed)? from|saved|search and rescue|CPR|survivors?)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:rescued|winched|saved|pulled from)\b',
             r'(?:rescued|winched|saved)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})',
             r'(?P<subject>(?:couple|man|woman|child|swimmer|family|passengers|boaters))\b'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>people|men|women|children|swimmers|boaters|rescue)',
         templates=['{subject} rescued ({action})', '{number} {unit} rescued at {place} on {day}']),
    dict(id='approval_licence', name='Approval or licence', definition='Reports a regulatory, court, planning or competition approval, clearance, permit or licence.',
         cues=['approves', 'approved', 'approval', 'clears', 'cleared', 'licence', 'license', 'permit', 'regulatory', 'ACCC'],
         actionRegex=r'\b(?:approv(?:e|ed|al|es)|clears?|cleared|licen[cs]e|permit|regulatory|planning|authori[sz]ed|ACCC)\b',
         subjectRegexes=[
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:approves?|approved|clears?|cleared|authori[sz]ed|wins?)\b',
             r'(?:approval|approves|clears|cleared|licence)\s+(?:for|of|to)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>leases|licences|permits|projects|stores)',
         templates=['{subject} approval/licence ({action})', '{number} {unit} approved at {place} on {day}']),
    dict(id='ceasefire', name='Ceasefire', definition='Reports a ceasefire, truce, armistice or pause in hostilities.',
         cues=['ceasefire', 'truce', 'armistice', 'peace deal', 'hostilities pause'],
         actionRegex=r'\b(?:ceasefire|truce|armistice|peace deal|hostilities pause)\b',
         subjectRegexes=[
             r'(?P<subject>Russia(?: and|,)? Ukraine|Ukraine(?: and|,)? Russia)\b',
             r'(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})\s+(?:ceasefire|truce|armistice|peace deal)\b',
             r'(?:ceasefire|truce)\s+(?:between|in|for)\s+(?P<subject>[A-Z][\w\'’.-]+(?:\s+[A-Z][\w\'’.-]+){0,3})'],
         numberRegex=r'(?P<number>' + NUMBER + r')\s+(?P<unit>hours|days|weeks|people)',
         templates=['{subject} ceasefire ({action})', '{number} {unit} truce in {place} on {day}']),
]

# Attach common place/day regex and templates to every action.
for a in ACTIONS:
    a['placeRegex'] = PLACE_RE
    a['dayRegex'] = DAY_RE
    cue_re = r'\b(?:' + '|'.join(re.escape(c) for c in a['cues']) + r')\b'
    a['cueRegex'] = cue_re
    rx = re.compile(cue_re, re.I)
    reached = 0
    for art in articles:
        text = ((art.get('title') or '') + ' ' + (art.get('summary') or ''))
        if rx.search(text):
            reached += 1
    a['corpusCueArticles'] = reached
    a['labelledGroups'] = lab_counts.get(a['id'], 0)

assert len(ACTIONS) == 30
# Pattern priority: the first action whose actionRegex and subjectRegex hit wins.
PRIORITY = ['ceasefire', 'military_strike', 'death', 'missing_person', 'injury', 'crash', 'fire', 'weather_event',
            'assault_attack', 'arrest', 'charge', 'sentence', 'court_ruling', 'election_vote', 'resignation_appointment',
            'match_result', 'transfer', 'award', 'cyber_breach', 'outbreak', 'recall', 'accident_at_work', 'protest',
            'closure', 'rescue', 'approval_licence', 'business_result', 'price_rate', 'strike_dispute', 'announcement']
assert set(PRIORITY) == {a['id'] for a in ACTIONS}
ACTIONS.sort(key=lambda a: PRIORITY.index(a['id']))
out = {
    'version': 1,
    'closed': True,
    'source': 'Labels from tests/event_2a_labelled.json; cue reach over 3033 unique live articles at 2026-12-29T06:04:36Z (title + summary).',
    'actions': ACTIONS,
}
open('collector/actions.json', 'w').write(json.dumps(out, indent=1, ensure_ascii=False))
print('actions', len(ACTIONS))
for a in ACTIONS:
    print(f"{a['id']:24s} cue={a['corpusCueArticles']:4d} labelled={a['labelledGroups']:3d}")
print('sum labelled action groups', sum(a['labelledGroups'] for a in ACTIONS))
