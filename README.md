# AI YouTube Research System

Analyzes any YouTube channel's top videos and generates new video ideas
inspired by (but not copying) that channel's style. Built as a plain Python
package (`youtube_research/`) with a CLI entrypoint.

Given a channel, it:

- Pulls every upload via the YouTube Data API and ranks them by view count.
- Deep-analyzes the top N (default 100): titles, thumbnails, hooks/pacing
  (from public captions), and a public-data engagement proxy.
- Categorizes videos by topic (generic clustering, not a fixed taxonomy).
- Scores and explains, in plain English, why each video likely performed
  the way it did.
- Generates up to 100 new video ideas inspired by the channel's own
  recurring patterns, checked against the channel's real titles so nothing
  is just a rename of an existing video.
- Writes a markdown report (`report.md`) and a machine-readable
  `data.json`.

## Quick start

```bash
pip install -r requirements.txt

# No API key, no network -- runs the full pipeline against a bundled
# synthetic demo channel so you can see the report shape immediately:
python -m youtube_research.cli --offline

# Real channel (requires a YouTube Data API v3 key):
export YOUTUBE_API_KEY=your_key_here
python -m youtube_research.cli --channel https://www.youtube.com/@SomeChannel
```

Output goes to `reports/<channel-slug>/report.md` and `data.json` (or
`reports/offline_demo/` for `--offline`; that directory is checked into this
repo as a worked example -- open it to see what a full run produces without
installing anything).

### Useful flags

| Flag | Default | Meaning |
|---|---|---|
| `--channel` | -- | URL, `@handle`, bare name, or channel ID |
| `--top-n` | 100 | How many top-by-views videos to deep-analyze |
| `--max-index` | all | Cap on how many uploads to index before ranking (quota control on huge channels) |
| `--ideas` | 100 | Target number of new video ideas |
| `--use-llm` | off | Use Claude (`ANTHROPIC_API_KEY`) for ideation instead of the rule-based generator |
| `--output-dir` | `reports/<slug>` | Where to write the report |
| `--offline` | off | Skip the network entirely, run against `tests/fixtures/sample_channel.json` |

## Getting a YouTube Data API key

1. Create/select a project in the [Google Cloud Console](https://console.cloud.google.com/).
2. Enable **YouTube Data API v3** for that project.
3. Create an API key under **Credentials** and export it as `YOUTUBE_API_KEY`.

The free quota (10,000 units/day) covers indexing + analyzing a channel with
a few hundred videos comfortably; `--max-index` caps cost further on
channels with thousands of uploads.

## Architecture

```
youtube_research/
  config.py      settings/env loading (YOUTUBE_API_KEY, ANTHROPIC_API_KEY)
  utils.py       HTTP session w/ retry, channel-reference parsing
  channel.py     resolve a channel URL/@handle/ID -> full channel metadata
  videos.py      paginate uploads, batch-fetch stats, rank top N by views
  titles.py      curiosity-gap scoring + structural template extraction
  thumbnails.py  brightness/contrast/saturation/color + optional face detection
  hooks.py       caption-based hook/pacing analysis + engagement proxy
  categorize.py  format tags (rule-based) + topic clusters (TF-IDF/KMeans)
  performance.py combine every signal into a score + plain-English "why"
  ideation.py    mine templates/gap-subjects -> new ideas, or ask Claude
  llm.py         thin optional Claude client wrapper
  pipeline.py    wires it all together (live API calls or offline fixture)
  report.py      renders the ChannelAnalysisBundle to markdown + JSON
  cli.py         argparse entrypoint
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the acquisition/analysis
split, how the offline demo works, and design rationale for each module.

## Honest limitations

This system is built entirely on **public** YouTube data. A few things it
deliberately does *not* pretend to have:

- **No real audience-retention curve.** YouTube's second-by-second retention
  graph is private analytics only the channel owner can see in YouTube
  Studio. The "engagement proxy" score is built from public signals (view
  velocity, like ratio, comment ratio, duration vs. channel average) and is
  labeled as a proxy everywhere it appears in the report -- not a real
  retention curve.
- **Hook/pacing analysis needs public captions.** If a video has captions
  disabled or auto-captions unavailable in the requested language, hook and
  pacing analysis are skipped and marked unavailable for that video rather
  than guessed at, and that video's performance score reweights across its
  remaining available signals.
- **Entity/subject extraction is a heuristic, not real NER.** Because
  YouTube titles are almost always Title Case, "this is a proper noun" is
  decided by checking each capitalized word against a broad but
  necessarily-incomplete common-English-word dictionary (`titles.COMMON_WORDS`)
  plus per-channel word-frequency data. It gets the common case right and
  occasionally misfires on an unrecognized ordinary noun -- see
  `docs/ARCHITECTURE.md` for specifics.
- **Face detection is optional.** It requires OpenCV; without it,
  `face_count` is `None` and simply excluded from the thumbnail score rather
  than assumed to be zero.
- **Idea count scales with available material.** The rule-based generator
  mines ideas from the analyzed channel's own title templates and
  description-mentioned "gap" subjects. A channel with few analyzed videos
  (or very repetitive descriptions) may yield fewer than the requested
  count -- the report says so explicitly when that happens. `--use-llm` or a
  larger `--top-n` both increase the raw material to draw from.

## Running the tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -v
```

Tests cover the pure-logic modules (titles, categorization, performance
scoring, ideation) directly, YouTube API pagination/batching against mocked
responses, and a full end-to-end run of the pipeline against the bundled
synthetic fixture (`tests/fixtures/sample_channel.json`) -- no network
access required for any of it.
