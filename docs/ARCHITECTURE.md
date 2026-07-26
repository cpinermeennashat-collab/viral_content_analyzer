# Architecture notes

## Acquisition vs. analysis

Every analysis/scoring module (`titles.py`, `thumbnails.py`, `hooks.py`,
`categorize.py`, `performance.py`, `ideation.py`) takes plain data in --
video metadata, image bytes, transcript segments -- and has zero knowledge
of *where* that data came from.

`pipeline.py` is the only place that cares. Its core function, `_analyze()`,
takes two callables:

```python
get_thumbnail_bytes: Callable[[VideoDetail], bytes | None]
get_transcript: Callable[[VideoDetail], tuple[list[TranscriptSegment] | None, str | None]]
```

`run_pipeline()` (live) wires these to real HTTP calls (`thumbnails.download_thumbnail`,
`hooks.try_fetch_transcript`). `run_pipeline_offline()` wires them to a
synthetic thumbnail generator (`thumbnails.synthesize_thumbnail_bytes`) and
transcript segments embedded directly in `tests/fixtures/sample_channel.json`.

The payoff: `--offline` and the test suite exercise the *exact same*
scoring/categorization/ideation code a live run uses. Only the acquisition
layer is swapped out. If you ever add a second acquisition source (e.g. a
yt-dlp-based fallback for transcript fetching), it only needs to satisfy
those two callable signatures.

## Why the fixture data is obviously fictional

`tests/fixtures/sample_channel.json` describes 18 videos about companies
like "Voltrex" and "Ferrocan" for a channel literally named "Ledger & Legacy
(SYNTHETIC DEMO CHANNEL)". This is deliberate: nothing in this repo should
be mistakable for scraped real-world data. The fixture exists purely to
prove the pipeline runs end-to-end without a YouTube API key or network
access, and its report lives in `reports/offline_demo/` as a checked-in
example.

## Scoring

### Title curiosity score (`titles.py`)

Weighted sum, capped 0-100: number present (+15), currency/magnitude mention
(+10), question mark (+10), colon two-part structure (+5), curiosity/power
words (+10 each, capped +30), superlatives (+10 each, capped +20),
second-person address (+10), ALL-CAPS emphasis words (+5 each, capped +10).
These weights are a reasonable starting heuristic, not a fitted model --
tune `titles.py::_score` if you have real click-through data to calibrate
against.

### Thumbnail visual-hook score (`thumbnails.py`)

Contrast (up to +30), saturation (up to +25), warm-color ratio (up to +20),
detected face (+20 for exactly one, +15 for multiple), brightness in a
readable range (+5). Face detection requires OpenCV; without it that term
is simply omitted rather than scored as zero.

### Hook score (`hooks.py`)

From the first ~20 seconds of the caption track: number/stat present (+25),
question (+20), second-person address (+15), contrast/twist marker like
"but"/"turns out" (+20), reasonable word density for the window (+20).

### Engagement proxy (`hooks.py::engagement_proxy`)

**This is not YouTube's real retention graph** -- see the README's
"Honest limitations" section. It combines: views vs. this channel's own
average (up to +50, the strongest available public signal), like ratio (up
to +25), comment ratio (up to +15), and duration-at-or-above the channel
average (+10, a weak proxy for "held attention rather than being abandoned
early").

### Overall performance score (`performance.py`)

Weighted blend: engagement 40%, title 20%, thumbnail 20%, hook 20%. If
thumbnail or hook analysis is unavailable for a video (download failed,
captions disabled), that weight is dropped and the rest are renormalized to
sum to 1.0 -- a missing signal is never silently treated as a zero.

## Entity extraction heuristic (why it's not real NER)

YouTube titles are almost always Title Case ("How WhatsApp Makes Money"),
so "this word is capitalized" cannot mean "this is a proper noun" the way it
would in ordinary sentence-case text -- ordinary verbs and nouns
("Makes", "Story", "Built") get capitalized too. `titles.py` handles this
with a dictionary-based approach instead of full NER:

1. `titles.COMMON_WORDS` -- a broad, deliberately niche-agnostic list of
   ordinary English words that show up across YouTube verticals (business,
   cooking, gaming, tech, lifestyle, ...).
2. `titles.build_common_words()` -- augments that list with words that
   recur at least twice across *this specific channel's* own titles (e.g. a
   recurring brand word in the channel's own formula).
3. `titles._tokenize_title()` -- a single shared tokenizer (used by both
   `extract_template()` and `extract_subject_spans()`) that classifies each
   word as NUM / EMPHASIS / SUBJECT / LITERAL. A capitalized word becomes
   part of a SUBJECT span only when it's *not* in the combined
   stopword+common-word set.

This gets the common case right cheaply, but it will occasionally misread
an ordinary noun the dictionary doesn't happen to cover (e.g. an
industry-specific term) as part of a subject name. That's a known,
documented trade-off against the cost of a real NER dependency -- if you
need higher precision, swapping `_tokenize_title()`'s classification step
for a spaCy NER pass would be a contained change (the SUBJECT/LITERAL
output contract wouldn't need to move).

Two related fixes worth knowing about if you're extending this code:

- Adjacent NUM tokens are merged (`"$4" + "Billion"` -> one `{NUM}`, not
  two) because the currency regex has to match a bare magnitude word like
  "Billion" on its own too.
- Subject spans strip trailing punctuation (`"Ferrocan:"` -> `"Ferrocan"`)
  so the same entity matches whether it's followed by a colon in a title or
  appears bare in a description -- otherwise `find_gap_subjects()` would
  treat every colon-terminated title subject as a "gap" the channel hasn't
  covered yet, when it obviously has.

## Ideation dedup: two thresholds, not one

`ideation.dedupe_against_existing()` takes two separate similarity
thresholds instead of one:

- `existing_threshold` (0.72 by default): compares a generated idea against
  the channel's **real** titles. Strict, because this is the actual
  "don't copy the channel" requirement.
- `self_threshold` (0.92 by default): compares generated ideas against
  **each other**. Loose, because two ideas built from the same title
  template with a different subject slotted in are, by construction,
  mostly-identical text (only the subject substring differs) -- that's the
  intended "same pattern, new subject" variety, not a duplicate. An earlier
  version of this code applied the strict threshold to both comparisons and
  ended up rejecting almost every reuse of a template after the first,
  capping output at ~10 ideas regardless of how much raw material the
  channel actually had. See `tests/test_ideation.py` for the regression
  tests that pin this behavior down.

Short templates (few literal words) can still legitimately fail the
existing-title check when the swapped-in subject happens to be about the
same length as the original -- that's correct: a 6-word title that's
identical except for the company name really is too close to the one video
it was mined from. Longer/more distinctive templates dilute a subject swap
enough to pass comfortably, which is why `ideation.build_title_templates()`
prefers templates with exactly one `{SUBJECT}` slot (cleaner fill-in-the-blank
patterns) and the rule-based generator draws from as many distinct
templates as the channel's own titles provide.

## Extension points

- **New acquisition source**: implement the two callables described above
  and call `pipeline._analyze()` directly.
- **Better categorization**: `categorize.py`'s TF-IDF+KMeans clustering is
  intentionally simple/generic. Swapping in embeddings-based clustering
  would be a drop-in replacement for `categorize_videos()`'s clustering
  branch; the format-tag rule layer is independent and doesn't need to
  change.
- **Calibrated scoring weights**: every weight in `performance.py`,
  `titles.py`, `thumbnails.py`, and `hooks.py` is a documented starting
  heuristic. If you have ground truth (e.g. a channel you own with real
  YouTube Studio retention data), replacing the hand-picked weights with a
  fitted model is a contained change -- the score functions' input/output
  contracts wouldn't need to move.
