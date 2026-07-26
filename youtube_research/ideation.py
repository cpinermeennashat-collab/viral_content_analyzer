"""Generate new video ideas inspired by a channel's patterns, without copying it.

Two paths:
  - generate_ideas_llm(): if ANTHROPIC_API_KEY is set and --use-llm is passed,
    Claude gets a structured summary of the channel's title templates,
    categories, and hook style (plus the list of subjects/titles already
    covered, to explicitly avoid) and writes fresh ideas.
  - generate_ideas_rule_based(): fully offline fallback. It mines "gap
    subjects" -- names/brands/people mentioned in the channel's own video
    descriptions that never became the *subject* of a dedicated video -- and
    slots them into the channel's own recurring title templates. When gap
    subjects run out, it falls back to revisiting an already-covered subject
    through a template the channel hasn't used for it yet (a genuine new
    angle, not a re-upload).

Both paths run every idea through dedupe_against_existing() so nothing that's
too similar to a real video on the channel survives into the output.
"""

from __future__ import annotations

import difflib
import itertools
import re
from collections import Counter
from dataclasses import dataclass

from .titles import COMMON_WORDS, STOPWORDS, build_common_words, extract_subject_spans, extract_template

# Note: '.' is deliberately excluded from the word-continuation class below.
# Including it let a sentence-ending period stay glued to the previous word
# ("Voltrex.") without breaking the run, so the next sentence's capitalized
# word ("Rivals") was wrongly swallowed into the same span ("Voltrex. Rivals").
_CAPITALIZED_RUN_RE = re.compile(r"\b([A-Z][\w&'-]*(?:\s+[A-Z][\w&'-]*)*)\b")

_PLACEHOLDER_NUMBERS = ["$100 Million", "$1 Billion", "10", "3", "$500,000", "2 Million"]
_PLACEHOLDER_EMPHASIS = ["INSANE", "SECRET", "SHOCKING", "REAL", "TRUE"]


@dataclass
class Idea:
    title: str
    category_label: str
    template_used: str
    rationale: str
    is_llm_generated: bool = False


def normalize_title(title: str) -> str:
    return re.sub(r"[^\w\s]", "", title).lower().strip()


def _is_similar(a: str, b: str, threshold: float = 0.72) -> bool:
    return difflib.SequenceMatcher(None, normalize_title(a), normalize_title(b)).ratio() >= threshold


def dedupe_against_existing(
    candidate_titles: list[str],
    existing_titles: list[str],
    existing_threshold: float = 0.72,
    self_threshold: float = 0.92,
) -> list[str]:
    """Drop candidates that are near-duplicates of a real existing title, or
    exact/near-exact duplicates of another candidate already kept.

    The two thresholds are deliberately different: two ideas built from the
    *same title template* but a different subject are, by construction,
    mostly-identical text with one substring swapped (~80-90% raw character
    similarity) -- that's the intended "same pattern, new subject" variety,
    not a duplicate. Applying the strict "is this too close to a real video"
    threshold to candidates-vs-each-other would reject nearly all of them
    after the first use of any given template. self_threshold only catches
    true near-exact repeats (e.g. the same subject slotted into the same
    template twice).
    """
    kept: list[str] = []
    for candidate in candidate_titles:
        if any(_is_similar(candidate, existing, existing_threshold) for existing in existing_titles):
            continue
        if any(_is_similar(candidate, k, self_threshold) for k in kept):
            continue
        kept.append(candidate)
    return kept


def _description_entity_spans(text: str) -> list[str]:
    """Capitalized-word-run spans in *sentence-case* text (descriptions), where
    capitalization is a much stronger proper-noun signal than in Title-Case titles."""
    known = STOPWORDS | COMMON_WORDS
    spans = []
    for match in _CAPITALIZED_RUN_RE.finditer(text or ""):
        span = match.group(1).strip()
        words = span.split()
        if not words:
            continue
        # Drop spans that are entirely common/stop words ("The", "How To").
        if all(w.lower() in known for w in words):
            continue
        if len(span) < 3:
            continue
        spans.append(span)
    return spans


def extract_covered_subjects(videos: list) -> Counter:
    """Subjects the channel has already made a dedicated video about (from titles)."""
    common = build_common_words([v.title for v in videos])
    counts: Counter = Counter()
    for v in videos:
        for span in extract_subject_spans(v.title, common):
            counts[span] += 1
    return counts


def find_gap_subjects(videos: list, max_results: int = 200) -> list[str]:
    """Names mentioned in descriptions but never the headline subject of a title."""
    covered_lower = {s.lower() for s in extract_covered_subjects(videos)}
    mentions: Counter = Counter()
    for v in videos:
        for span in _description_entity_spans(getattr(v, "description", "") or ""):
            if span.lower() not in covered_lower:
                mentions[span] += 1
    return [subject for subject, _ in mentions.most_common(max_results)]


def build_title_templates(title_analyses: list, top_k: int = 20) -> list[str]:
    """Prefer templates with exactly one {SUBJECT} slot: they're clean
    fill-in-the-blank patterns. A template with two+ {SUBJECT} slots usually
    means the heuristic misread a second capitalized noun as another entity,
    and filling both slots with the same name produces an awkward repeat."""
    single_subject = Counter(
        a.template for a in title_analyses if a.template.count("{SUBJECT}") == 1
    )
    if single_subject:
        return [t for t, _ in single_subject.most_common(top_k)]

    any_subject = Counter(a.template for a in title_analyses if "{SUBJECT}" in a.template)
    if any_subject:
        return [t for t, _ in any_subject.most_common(top_k)]

    counts = Counter(a.template for a in title_analyses)
    return [t for t, _ in counts.most_common(top_k)]


def _fill_template(template: str, subject: str, counters: dict[str, int]) -> str:
    result = template
    if "{SUBJECT}" in result:
        result = result.replace("{SUBJECT}", subject, 1)
        # any remaining {SUBJECT} slots reuse the same subject rather than inventing a second one
        result = result.replace("{SUBJECT}", subject)
    if "{NUM}" in result:
        idx = counters["num"] % len(_PLACEHOLDER_NUMBERS)
        counters["num"] += 1
        result = result.replace("{NUM}", _PLACEHOLDER_NUMBERS[idx])
    if "{EMPHASIS}" in result:
        idx = counters["emphasis"] % len(_PLACEHOLDER_EMPHASIS)
        counters["emphasis"] += 1
        result = result.replace("{EMPHASIS}", _PLACEHOLDER_EMPHASIS[idx])
    return result


def generate_ideas_rule_based(
    videos: list,
    title_analyses: list,
    category_breakdown: list[dict],
    n: int = 100,
) -> list[Idea]:
    templates = build_title_templates(title_analyses, top_k=25) or ["{SUBJECT}"]
    gap_subjects = find_gap_subjects(videos)
    covered_subjects = list(extract_covered_subjects(videos))
    existing_titles = [v.title for v in videos]
    common_words = build_common_words(existing_titles)

    # Which (subject, template) pairs actually co-occur in a real title --
    # NOT the full cross product of every subject with every template, which
    # would mark nearly everything "used" and starve pass 2 below.
    used_pairs = {
        (subject.lower(), extract_template(v.title, common_words))
        for v in videos
        for subject in extract_subject_spans(v.title, common_words)
    }
    category_labels = [row["label"] for row in category_breakdown if row["label"] != "Uncategorized"]
    category_labels = category_labels or ["General"]

    counters = {"num": 0, "emphasis": 0}
    ideas: list[Idea] = []
    seen_candidates: list[str] = []

    def try_add(template: str, subject: str, rationale: str, category_label: str) -> bool:
        title = _fill_template(template, subject, counters)
        # Strict check vs. real channel titles (don't echo an existing video).
        if any(_is_similar(title, existing, 0.72) for existing in existing_titles):
            return False
        # Loose check vs. other generated ideas (only reject near-exact repeats --
        # reusing a template with a different subject is the intended variety).
        if any(_is_similar(title, seen, 0.92) for seen in seen_candidates):
            return False
        seen_candidates.append(title)
        ideas.append(
            Idea(title=title, category_label=category_label, template_used=template, rationale=rationale)
        )
        return True

    # Pass 1: fresh subjects mentioned by the channel but never given their own episode.
    for template, subject in itertools.product(templates, gap_subjects):
        if len(ideas) >= n:
            break
        category_label = category_labels[len(ideas) % len(category_labels)]
        rationale = (
            f"'{subject}' is mentioned in the channel's own video descriptions but has never "
            f"been the subject of a dedicated episode; this applies the channel's recurring "
            f"'{template}' title pattern to a subject it hasn't covered yet."
        )
        try_add(template, subject, rationale, category_label)

    # Pass 2: if gap subjects run out, revisit a covered subject through an unused template/angle.
    if len(ideas) < n and covered_subjects:
        for subject, template in itertools.product(covered_subjects, templates):
            if len(ideas) >= n:
                break
            if (subject.lower(), template) in used_pairs:
                continue
            category_label = category_labels[len(ideas) % len(category_labels)]
            rationale = (
                f"The channel already covered '{subject}', but never through the "
                f"'{template}' angle -- a genuinely new story (e.g. a rivalry, downfall, or "
                f"insider angle) rather than a re-upload of the existing video."
            )
            try_add(template, subject, rationale, category_label)

    return ideas[:n]


LLM_SYSTEM_PROMPT = """You are a YouTube content strategist. Given a summary of a channel's \
recurring title templates, topic categories, and hook style, generate brand-new video ideas \
inspired by that style. Rules:
- Never reuse a title or an already-covered subject from the "already covered" list.
- Each idea must be a plausible new story/subject, not a rephrasing of an existing video.
- Return exactly the requested number of ideas, one per line, formatted as:
  TITLE || CATEGORY || ONE-SENTENCE RATIONALE
- No numbering, no extra commentary, no markdown formatting."""


def _build_llm_prompt(
    channel_title: str,
    templates: list[str],
    category_labels: list[str],
    covered_subjects: list[str],
    existing_titles: list[str],
    n: int,
) -> str:
    return (
        f"Channel: {channel_title}\n\n"
        "Recurring title templates (placeholders {SUBJECT}/{NUM}/{EMPHASIS} mark where "
        "specifics go):\n- " + "\n- ".join(templates[:15]) + "\n\n"
        "Topic categories this channel covers:\n- " + "\n- ".join(category_labels[:10]) + "\n\n"
        "Subjects already covered (do not reuse):\n- " + "\n- ".join(covered_subjects[:60]) + "\n\n"
        "A sample of existing titles (do not reuse or lightly rephrase these):\n- "
        + "\n- ".join(existing_titles[:40])
        + f"\n\nGenerate {n} new video ideas inspired by this channel's style."
    )


def generate_ideas_llm(
    client,
    model: str,
    channel_title: str,
    videos: list,
    title_analyses: list,
    category_breakdown: list[dict],
    n: int = 100,
) -> list[Idea]:
    templates = build_title_templates(title_analyses, top_k=20)
    category_labels = [row["label"] for row in category_breakdown if row["label"] != "Uncategorized"]
    covered_subjects = list(extract_covered_subjects(videos))
    existing_titles = [v.title for v in videos]

    prompt = _build_llm_prompt(
        channel_title, templates, category_labels, covered_subjects, existing_titles, n
    )
    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=LLM_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(block.text for block in response.content if getattr(block, "type", "") == "text")

    ideas: list[Idea] = []
    for line in text.splitlines():
        line = line.strip().lstrip("-*0123456789. ").strip()
        if "||" not in line:
            continue
        parts = [p.strip() for p in line.split("||")]
        if len(parts) < 2:
            continue
        title = parts[0]
        category_label = parts[1] if len(parts) > 1 else "General"
        rationale = parts[2] if len(parts) > 2 else ""
        ideas.append(
            Idea(
                title=title,
                category_label=category_label,
                template_used="(llm-generated)",
                rationale=rationale,
                is_llm_generated=True,
            )
        )

    deduped_titles = dedupe_against_existing([i.title for i in ideas], existing_titles)
    deduped_set = set(deduped_titles)
    return [i for i in ideas if i.title in deduped_set][:n]
