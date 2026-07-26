# YouTube Channel Research Report: Ledger & Legacy (SYNTHETIC DEMO CHANNEL)

_Generated 2026-07-26 01:16 UTC_

## Methodology & limitations

- **Top videos**: pulled via the YouTube Data API's uploads playlist, then
  ranked locally by view count. "Channel average" baselines (used for the
  engagement proxy below) are computed over *all* indexed uploads, not just
  the top N, so a top video being "above average" is a meaningful comparison.
- **Hooks & pacing**: derived from the video's public caption track (when
  available). The first ~20 seconds of captions stand in for the spoken
  hook. Videos with captions disabled or unavailable are marked as such and
  excluded from hook scoring rather than guessed at.
- **Retention**: YouTube's real audience-retention graph is private data only
  visible to the channel owner in YouTube Studio -- there is no public API
  for it. The "engagement proxy" score below is built entirely from public
  signals (view velocity, like ratio, comment ratio, duration vs. channel
  average) and should be read as a directional signal, not a real retention
  curve.
- **Thumbnails**: analyzed for brightness, contrast, saturation, warm/cool
  color balance, and (if OpenCV is installed) detected face count. This is
  pixel statistics, not a judgment of thumbnail quality.
- **Categories**: a generic TF-IDF + KMeans clustering over titles and
  descriptions, auto-labeled from each cluster's top terms -- this adapts to
  whatever niche the analyzed channel is actually in, rather than assuming a
  fixed topic taxonomy.

## Channel overview

| Metric | Value |
|---|---|
| Subscribers | 1,850,000 |
| Total channel views | 192,000,000 |
| Uploads indexed | 18 |
| Videos deep-analyzed (top N by views) | 18 |

## Title pattern analysis (aggregate)

- Average length: 9.2 words / 54.9 characters
- 38.9% contain a number, 38.9% mention a dollar/currency amount
- 0.0% are phrased as a question, 33.3% use a colon two-part structure
- 5.6% address the viewer directly ("you"/"your")
- Average curiosity-gap score: 26.4/100
- Most common curiosity/power words: billion (5), empire (3), rise (2), fall (2), story (2), nobody (1), destroyed (1), scammer (1), shocking (1), truth (1), million (1), secret (1), real (1), behind (1), scam (1)

**Most recurring title templates:**

- `How {SUBJECT} Makes {NUM} Selling {SUBJECT} Nobody Wanted` -- used 1x
- `Kestrel {SUBJECT} How One Bad Decision Destroyed A {NUM} Company` -- used 1x
- `How {SUBJECT} Made {NUM} In A Housing Crash` -- used 1x
- `The Rise & Fall Of {SUBJECT} A {NUM} {SUBJECT} Empire` -- used 1x
- `Hurricane {SUBJECT} How An Ugly {SUBJECT} Made {NUM}` -- used 1x
- `How A {SUBJECT} Built {SUBJECT} From A {SUBJECT}` -- used 1x
- `How {SUBJECT} Insurance Made Billions {SUBJECT} Against You` -- used 1x
- `How {SUBJECT} Games Accidentally Created The Biggest {SUBJECT} In History` -- used 1x
- `The Scammer Who Sold {SUBJECT} Studios Twice` -- used 1x
- `The {EMPHASIS} Truth About {SUBJECT} Films' Bankruptcy` -- used 1x

## Thumbnail pattern analysis (aggregate)

- Average brightness: 125.1/255, contrast: 17.9, saturation: 130.1
- Average warm-color ratio: 62.4%
- Face detection unavailable in this run (OpenCV not installed) -- skipped rather than guessed
- Average visual-hook score: 41.6/100

## Category breakdown

| Category | Videos | Avg views | Total views |
|---|---|---|---|
| Empire / Bank / Billion | 7 | 4,754,286.0 | 33,280,000 |
| Twice / Studios / Sold | 11 | 4,495,455.0 | 49,450,000 |

## Top 18 videos

| Rank | Title | Views | Category | Performance score |
|---|---|---|---|---|
| 1 | How Voltrex Makes $4 Billion Selling Batteries Nobody Wanted | 9,800,000 | Twice / Studios / Sold | 73/100 |
| 2 | Kestrel Airlines: How One Bad Decision Destroyed A $9 Billion Company | 8,900,000 | Empire / Bank / Billion | 74/100 |
| 3 | How Copperhall Realty Made $1 Billion In A Housing Crash | 7,600,000 | Twice / Studios / Sold | 60/100 |
| 4 | The Rise & Fall Of Ferrocan: A $6 Billion Steel Empire | 7,200,000 | Empire / Bank / Billion | 62/100 |
| 5 | Hurricane Boots: How An Ugly Shoe Made $3 Billion | 6,800,000 | Empire / Bank / Billion | 62/100 |
| 6 | How A College Dropout Built Bramble Coffee From A Garage | 6,100,000 | Twice / Studios / Sold | 56/100 |
| 7 | How Tidewell Insurance Made Billions Betting Against You | 5,900,000 | Twice / Studios / Sold | 53/100 |
| 8 | How Quillion Games Accidentally Created The Biggest Flop In History | 5,300,000 | Twice / Studios / Sold | 58/100 |
| 9 | The Scammer Who Sold Glasswick Studios Twice | 4,700,000 | Twice / Studios / Sold | 48/100 |
| 10 | The SHOCKING Truth About Estuary Films' Bankruptcy | 4,300,000 | Empire / Bank / Billion | 56/100 |
| 11 | How Fennimore Toys Built An Empire From A Single Idea | 3,600,000 | Empire / Bank / Billion | 45/100 |
| 12 | How Marrow Foods Turned Expired Milk Into A $500 Million Business | 3,200,000 | Twice / Studios / Sold | 43/100 |
| 13 | Nordholm: The Secret Watch Company That Fooled The Rich | 2,400,000 | Twice / Studios / Sold | 39/100 |
| 14 | Choral Records: The Real Story Behind Music's Biggest Scam | 2,100,000 | Twice / Studios / Sold | 44/100 |
| 15 | The Rise & Fall Of Ravensworth Bank | 1,500,000 | Empire / Bank / Billion | 36/100 |
| 16 | Blackpine Lumber: How A Family Business Became A Monopoly | 1,250,000 | Twice / Studios / Sold | 40/100 |
| 17 | The INSANE Story of How Astrid Motors Went Bankrupt Twice | 1,100,000 | Twice / Studios / Sold | 40/100 |
| 18 | How Palletwave Built A Logistics Empire With $0 | 980,000 | Empire / Bank / Billion | 41/100 |

## Why each video performed well

**1. How Voltrex Makes $4 Billion Selling Batteries Nobody Wanted** (9,800,000 views)

'How Voltrex Makes $4 Billion Selling Batteries Nobody Wanted' scored 73/100. Likely drivers: it pulled 2.1x this channel's average views (7,585 views/day since upload); a strong like ratio (4.2% of viewers); a thumbnail built for feed visibility (a warm color palette); an opening hook using a stat/number dropped immediately, a contrast/twist setup; fits the channel's recurring 'Origin / Rise & Fall Story' format.

**2. Kestrel Airlines: How One Bad Decision Destroyed A $9 Billion Company** (8,900,000 views)

'Kestrel Airlines: How One Bad Decision Destroyed A $9 Billion Company' scored 74/100. Likely drivers: it pulled 1.9x this channel's average views (5,477 views/day since upload); a strong like ratio (4.3% of viewers); an opening hook using a stat/number dropped immediately, an open question; fits the channel's recurring 'Rivalry / Comparison' format.

**3. How Copperhall Realty Made $1 Billion In A Housing Crash** (7,600,000 views)

'How Copperhall Realty Made $1 Billion In A Housing Crash' scored 60/100. Likely drivers: it pulled 1.6x this channel's average views (7,630 views/day since upload); a strong like ratio (4.2% of viewers); a thumbnail built for feed visibility (a warm color palette).

**4. The Rise & Fall Of Ferrocan: A $6 Billion Steel Empire** (7,200,000 views)

'The Rise & Fall Of Ferrocan: A $6 Billion Steel Empire' scored 62/100. Likely drivers: it pulled 1.6x this channel's average views (4,756 views/day since upload); a strong like ratio (3.7% of viewers); a high-curiosity title (a concrete number/dollar figure; curiosity-gap words (rise, fall, billion); a two-part colon structure); an opening hook using a contrast/twist setup, an open question; fits the channel's recurring 'Origin / Rise & Fall Story' format.

**5. Hurricane Boots: How An Ugly Shoe Made $3 Billion** (6,800,000 views)

'Hurricane Boots: How An Ugly Shoe Made $3 Billion' scored 62/100. Likely drivers: a strong like ratio (4.4% of viewers); an opening hook using a stat/number dropped immediately, a contrast/twist setup.

**6. How A College Dropout Built Bramble Coffee From A Garage** (6,100,000 views)

'How A College Dropout Built Bramble Coffee From A Garage' scored 56/100. Likely drivers: a strong like ratio (3.9% of viewers); an opening hook using a stat/number dropped immediately, a contrast/twist setup.

**7. How Tidewell Insurance Made Billions Betting Against You** (5,900,000 views)

'How Tidewell Insurance Made Billions Betting Against You' scored 53/100. Likely drivers: a strong like ratio (3.6% of viewers); an opening hook using a contrast/twist setup.

**8. How Quillion Games Accidentally Created The Biggest Flop In History** (5,300,000 views)

'How Quillion Games Accidentally Created The Biggest Flop In History' scored 58/100. Likely drivers: a strong like ratio (3.6% of viewers); a thumbnail built for feed visibility (a warm color palette); an opening hook using a stat/number dropped immediately, a contrast/twist setup; fits the channel's recurring 'Rivalry / Comparison' format.

**9. The Scammer Who Sold Glasswick Studios Twice** (4,700,000 views)

'The Scammer Who Sold Glasswick Studios Twice' scored 48/100. Likely drivers: a strong like ratio (3.2% of viewers); a thumbnail built for feed visibility (a warm color palette).

**10. The SHOCKING Truth About Estuary Films' Bankruptcy** (4,300,000 views)

'The SHOCKING Truth About Estuary Films' Bankruptcy' scored 56/100. Likely drivers: a strong like ratio (3.3% of viewers); an opening hook using a contrast/twist setup, an open question; fits the channel's recurring 'Origin / Rise & Fall Story' format.

**11. How Fennimore Toys Built An Empire From A Single Idea** (3,600,000 views)

'How Fennimore Toys Built An Empire From A Single Idea' scored 45/100. Likely drivers: a strong like ratio (2.6% of viewers); fits the channel's recurring 'Origin / Rise & Fall Story' format.

**12. How Marrow Foods Turned Expired Milk Into A $500 Million Business** (3,200,000 views)

'How Marrow Foods Turned Expired Milk Into A $500 Million Business' scored 43/100. Likely drivers: a strong like ratio (2.8% of viewers).

**13. Nordholm: The Secret Watch Company That Fooled The Rich** (2,400,000 views)

'Nordholm: The Secret Watch Company That Fooled The Rich' scored 39/100. Likely drivers: it underperformed the channel average (0.5x), which likely caps how much the title/thumbnail/hook could compensate; a strong like ratio (2.5% of viewers); no caption track was available to verify the opening hook, so this factor was excluded from scoring rather than assumed.

**14. Choral Records: The Real Story Behind Music's Biggest Scam** (2,100,000 views)

'Choral Records: The Real Story Behind Music's Biggest Scam' scored 44/100. Likely drivers: it underperformed the channel average (0.5x), which likely caps how much the title/thumbnail/hook could compensate; a strong like ratio (2.6% of viewers); no caption track was available to verify the opening hook, so this factor was excluded from scoring rather than assumed.

**15. The Rise & Fall Of Ravensworth Bank** (1,500,000 views)

'The Rise & Fall Of Ravensworth Bank' scored 36/100. Likely drivers: it underperformed the channel average (0.3x), which likely caps how much the title/thumbnail/hook could compensate; a strong like ratio (2.2% of viewers); no caption track was available to verify the opening hook, so this factor was excluded from scoring rather than assumed; fits the channel's recurring 'Origin / Rise & Fall Story' format.

**16. Blackpine Lumber: How A Family Business Became A Monopoly** (1,250,000 views)

'Blackpine Lumber: How A Family Business Became A Monopoly' scored 40/100. Likely drivers: it underperformed the channel average (0.3x), which likely caps how much the title/thumbnail/hook could compensate; a strong like ratio (2.0% of viewers); no caption track was available to verify the opening hook, so this factor was excluded from scoring rather than assumed.

**17. The INSANE Story of How Astrid Motors Went Bankrupt Twice** (1,100,000 views)

'The INSANE Story of How Astrid Motors Went Bankrupt Twice' scored 40/100. Likely drivers: it underperformed the channel average (0.2x), which likely caps how much the title/thumbnail/hook could compensate; a strong like ratio (2.0% of viewers); no caption track was available to verify the opening hook, so this factor was excluded from scoring rather than assumed; fits the channel's recurring 'Origin / Rise & Fall Story' format.

**18. How Palletwave Built A Logistics Empire With $0** (980,000 views)

'How Palletwave Built A Logistics Empire With $0' scored 41/100. Likely drivers: it underperformed the channel average (0.2x), which likely caps how much the title/thumbnail/hook could compensate; no caption track was available to verify the opening hook, so this factor was excluded from scoring rather than assumed; fits the channel's recurring 'Origin / Rise & Fall Story' format.

## 38 new video ideas inspired by this channel

_Generated via: rule-based template mining. Every idea below was checked against the channel's real titles and against each other for near-duplicates before being included._

> **Note:** 100 ideas were requested but only 38 were generated. The rule-based generator is bounded by how many distinct title templates and "gap" subjects (things mentioned in this channel's own descriptions but never covered as their own video) it could mine from this batch of videos -- a channel with more analyzed videos yields more raw material. Pass `--use-llm` for creative ideation that isn't limited by combinatorics, or increase `--top-n` to analyze more videos.

| # | Idea | Category | Rationale |
|---|---|---|---|
| 1 | How Solvane Energy Made 10 In A Housing Crash | Empire / Bank / Billion | 'Solvane Energy' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 2 | How Ironclad Watches Made 3 In A Housing Crash | Twice / Studios / Sold | 'Ironclad Watches' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 3 | How Meridian Toys Made $500,000 In A Housing Crash | Empire / Bank / Billion | 'Meridian Toys' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 4 | How Larkspur Airlines Made 10 In A Housing Crash | Twice / Studios / Sold | 'Larkspur Airlines' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 5 | How Trellis Media Made 3 In A Housing Crash | Empire / Bank / Billion | 'Trellis Media' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 6 | How Rivals Made $500,000 In A Housing Crash | Twice / Studios / Sold | 'Rivals' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 7 | How Quillion Games Made 10 In A Housing Crash | Empire / Bank / Billion | 'Quillion Games' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 8 | How Glasswick Studios Made 3 In A Housing Crash | Twice / Studios / Sold | 'Glasswick Studios' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 9 | How Estuary Films Made $500,000 In A Housing Crash | Empire / Bank / Billion | 'Estuary Films' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 10 | How Ravensworth Bank Made 10 In A Housing Crash | Twice / Studios / Sold | 'Ravensworth Bank' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 11 | How Blackpine Lumber Made 3 In A Housing Crash | Empire / Bank / Billion | 'Blackpine Lumber' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'How {SUBJECT} Made {NUM} In A Housing Crash' title pattern to a subject it hasn't covered yet. |
| 12 | The REAL Truth About Northgate Freight Films' Bankruptcy | Twice / Studios / Sold | 'Northgate Freight' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The {EMPHASIS} Truth About {SUBJECT} Films' Bankruptcy' title pattern to a subject it hasn't covered yet. |
| 13 | The SECRET Truth About Larkspur Airlines Films' Bankruptcy | Empire / Bank / Billion | 'Larkspur Airlines' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The {EMPHASIS} Truth About {SUBJECT} Films' Bankruptcy' title pattern to a subject it hasn't covered yet. |
| 14 | The REAL Truth About Glasswick Studios Films' Bankruptcy | Twice / Studios / Sold | 'Glasswick Studios' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The {EMPHASIS} Truth About {SUBJECT} Films' Bankruptcy' title pattern to a subject it hasn't covered yet. |
| 15 | The REAL Truth About Ravensworth Bank Films' Bankruptcy | Empire / Bank / Billion | 'Ravensworth Bank' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The {EMPHASIS} Truth About {SUBJECT} Films' Bankruptcy' title pattern to a subject it hasn't covered yet. |
| 16 | The TRUE Truth About Blackpine Lumber Films' Bankruptcy | Twice / Studios / Sold | 'Blackpine Lumber' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The {EMPHASIS} Truth About {SUBJECT} Films' Bankruptcy' title pattern to a subject it hasn't covered yet. |
| 17 | The Rise & Fall Of Pinehollow Studios Bank | Empire / Bank / Billion | 'Pinehollow Studios' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 18 | The Rise & Fall Of Larkspur Airlines Bank | Twice / Studios / Sold | 'Larkspur Airlines' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 19 | The Rise & Fall Of Trellis Media Bank | Empire / Bank / Billion | 'Trellis Media' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 20 | The Rise & Fall Of Kestrel Airlines Bank | Twice / Studios / Sold | 'Kestrel Airlines' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 21 | The Rise & Fall Of Hurricane Boots Bank | Empire / Bank / Billion | 'Hurricane Boots' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 22 | The Rise & Fall Of Quillion Games Bank | Twice / Studios / Sold | 'Quillion Games' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 23 | The Rise & Fall Of Choral Records Bank | Empire / Bank / Billion | 'Choral Records' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 24 | The Rise & Fall Of Blackpine Lumber Bank | Twice / Studios / Sold | 'Blackpine Lumber' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The Rise & Fall Of {SUBJECT} Bank' title pattern to a subject it hasn't covered yet. |
| 25 | The REAL Story of How Northgate Freight Went Bankrupt Twice | Empire / Bank / Billion | 'Northgate Freight' is mentioned in the channel's own video descriptions but has never been the subject of a dedicated episode; this applies the channel's recurring 'The {EMPHASIS} Story of How {SUBJECT} Went Bankrupt Twice' title pattern to a subject it hasn't covered yet. |
| 26 | How Airlines Made 10 In A Housing Crash | Twice / Studios / Sold | The channel already covered 'Airlines', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 27 | The Rise & Fall Of Copperhall Realty Bank | Empire / Bank / Billion | The channel already covered 'Copperhall Realty', but never through the 'The Rise & Fall Of {SUBJECT} Bank' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 28 | The SHOCKING Story of How Copperhall Realty Went Bankrupt Twice | Twice / Studios / Sold | The channel already covered 'Copperhall Realty', but never through the 'The {EMPHASIS} Story of How {SUBJECT} Went Bankrupt Twice' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 29 | How Boots Made 3 In A Housing Crash | Empire / Bank / Billion | The channel already covered 'Boots', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 30 | The SHOCKING Story of How College Dropout Went Bankrupt Twice | Twice / Studios / Sold | The channel already covered 'College Dropout', but never through the 'The {EMPHASIS} Story of How {SUBJECT} Went Bankrupt Twice' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 31 | How Bramble Coffee Made 3 In A Housing Crash | Empire / Bank / Billion | The channel already covered 'Bramble Coffee', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 32 | The REAL Truth About Bramble Coffee Films' Bankruptcy | Twice / Studios / Sold | The channel already covered 'Bramble Coffee', but never through the 'The {EMPHASIS} Truth About {SUBJECT} Films' Bankruptcy' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 33 | How Betting Made 3 In A Housing Crash | Empire / Bank / Billion | The channel already covered 'Betting', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 34 | How Glasswick Made 3 In A Housing Crash | Twice / Studios / Sold | The channel already covered 'Glasswick', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 35 | How Marrow Made 3 In A Housing Crash | Empire / Bank / Billion | The channel already covered 'Marrow', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 36 | How Fooled Made 3 In A Housing Crash | Twice / Studios / Sold | The channel already covered 'Fooled', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 37 | How Ravensworth Made 3 In A Housing Crash | Empire / Bank / Billion | The channel already covered 'Ravensworth', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
| 38 | How Astrid Motors Made 3 In A Housing Crash | Twice / Studios / Sold | The channel already covered 'Astrid Motors', but never through the 'How {SUBJECT} Made {NUM} In A Housing Crash' angle -- a genuinely new story (e.g. a rivalry, downfall, or insider angle) rather than a re-upload of the existing video. |
