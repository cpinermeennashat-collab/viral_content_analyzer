"""Title pattern analysis: curiosity-gap scoring and structural template extraction.

Nothing here is specific to any one channel's niche -- the word lists are
generic clickbait/curiosity-gap signals that show up across YouTube
verticals, so this generalizes beyond business-documentary content.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

POWER_WORDS = {
    "secret", "secrets", "insane", "shocking", "truth", "nobody", "real",
    "actually", "mistake", "mistakes", "warning", "never", "always", "banned",
    "forbidden", "exposed", "revealed", "hack", "hacks", "trick", "tricks",
    "inside", "behind", "ultimate", "proof", "scam", "scammer", "fraud",
    "collapse", "destroyed", "broke", "billion", "billionaire", "million",
    "millionaire", "empire", "genius", "insider", "rare", "unknown", "true",
    "story", "rise", "fall", "disaster", "crisis", "war",
}

SUPERLATIVES = {
    "biggest", "richest", "fastest", "worst", "best", "most", "greatest",
    "smallest", "cheapest", "largest", "first", "last", "only", "craziest",
    "wildest",
}

SECOND_PERSON = {"you", "your", "you're", "yours"}

_MONEY_RE = re.compile(
    r"[$€£¥]\s?\d|(?:\d+\s?)?(?:thousand|million|billion|trillion)\b", re.IGNORECASE
)
_NUMBER_RE = re.compile(r"\d")
STOPWORDS = {
    # articles, conjunctions, pronouns
    "the", "a", "an", "and", "or", "nor", "but", "so", "yet", "vs", "versus",
    "it", "its", "it's", "i", "he", "she", "they", "we", "them", "his",
    "her", "their", "our", "us", "who", "whom", "whose", "which", "what",
    "why", "how", "when", "where", "this", "that", "these", "those",
    # prepositions
    "of", "to", "in", "on", "at", "for", "from", "with", "by", "as", "into",
    "onto", "over", "under", "about", "above", "below", "between", "among",
    "against", "through", "during", "without", "within", "upon", "toward",
    "towards", "off", "out", "up", "down", "than", "then", "up", "across",
    "behind", "beyond", "beside", "along", "around", "before", "after",
    "inside", "outside", "near", "per",
    # auxiliary/linking verbs
    "is", "was", "are", "were", "be", "been", "being", "am", "has", "have",
    "had", "do", "does", "did", "will", "would", "should", "could", "can",
    "may", "might", "must", "not", "no",
    # second person + number words (extremely common in titles, not entities)
    "you", "your", "yours", "you're",
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "few", "several", "many", "much",
}
_STOPWORDS = STOPWORDS  # backward-compat alias for internal use in this module

# Because YouTube titles are almost always Title Case, "capitalized word" does
# NOT mean "proper noun" -- ordinary verbs/nouns get capitalized too ("Makes",
# "Selling", "Built"). Without this dictionary, template extraction treats an
# entire Title-Case title as one giant {SUBJECT} blob. This list is a
# deliberately broad, niche-agnostic set of common English words that show up
# across YouTube verticals (business, tech, cooking, gaming, lifestyle, news)
# so a capitalized word gets treated as a real proper-noun candidate only when
# it *isn't* one of these. It's a heuristic, not real NER -- good enough for
# mining recurring title *structure* across a channel, not for precise entity
# extraction.
COMMON_WORDS = {
    "made", "makes", "making", "make", "build", "built", "building", "create",
    "created", "creating", "creates", "destroy", "destroyed", "destroying",
    "went", "goes", "going", "gone", "turned", "turn", "turning", "became",
    "become", "becoming", "becomes", "accidentally", "insane", "shocking",
    "real", "true", "actual", "actually", "nobody", "everybody", "everyone",
    "someone", "somebody", "something", "anything", "everything", "best",
    "worst", "biggest", "smallest", "richest", "poorest", "fastest",
    "slowest", "greatest", "cheapest", "largest", "craziest", "wildest",
    "first", "last", "only", "single", "every", "entire", "whole", "inside",
    "behind", "before", "after", "twice", "once", "again", "forever",
    "never", "always", "video", "videos", "episode", "part", "series",
    "review", "guide", "tutorial", "tips", "tricks", "hacks", "ways", "way",
    "reason", "reasons", "mistake", "mistakes", "warning", "exposed",
    "revealed", "reveal", "banned", "forbidden", "illegal", "legal",
    "government", "president", "ceo", "founder", "founders", "owner",
    "owners", "worker", "workers", "employee", "employees", "customer",
    "customers", "client", "clients", "industry", "product", "products",
    "brand", "brands", "store", "stores", "shop", "shops", "factory",
    "factories", "farm", "farms", "food", "foods", "restaurant",
    "restaurants", "recipe", "recipes", "kitchen", "cooking", "cook",
    "chef", "meal", "meals", "diet", "health", "fitness", "workout",
    "exercise", "game", "games", "gaming", "player", "players", "team",
    "teams", "sport", "sports", "movie", "movies", "film", "films",
    "music", "song", "songs", "album", "albums", "artist", "artists",
    "record", "records", "studio", "studios", "technology", "tech",
    "computer", "computers", "phone", "phones", "car", "cars", "house",
    "houses", "home", "homes", "city", "cities", "country", "countries",
    "history", "science", "nature", "animal", "animals", "kid", "kids",
    "child", "children", "family", "families", "life", "lives", "death",
    "dead", "alive", "love", "hate", "friend", "friends", "enemy",
    "enemies", "secret", "secrets", "mystery", "mysteries", "problem",
    "problems", "solution", "solutions", "question", "questions", "answer",
    "answers", "story", "stories", "truth", "empire", "billion", "billions",
    "million", "millions", "trillion", "money", "business", "businesses",
    "company", "companies", "market", "markets", "bank", "banks",
    "insurance", "crash", "housing", "war", "scam", "scammer", "fraud",
    "disaster", "crisis", "rise", "fall", "collapse", "bankrupt",
    "bankruptcy", "sold", "sell", "selling", "buy", "buying", "bought",
    "wanted", "want", "wants", "world", "years", "year", "day", "days",
    "time", "times", "people", "man", "woman", "men", "women", "kid",
    "billionaire", "millionaire", "genius", "insider", "rare", "unknown",
    "bad", "good", "decision", "decisions", "idea", "ideas", "ugly", "ok",
}


def build_common_words(titles: list[str], min_doc_freq: int = 2) -> set[str]:
    """Augment COMMON_WORDS with words that recur across this channel's own
    titles (e.g. a recurring "Empire"/"Legacy" in a channel name/branding),
    since those are structural for *this* channel even if generic elsewhere.
    """
    doc_counts: Counter = Counter()
    for title in titles:
        words_in_title = {
            re.sub(r"[^\w]", "", w).lower() for w in title.split() if w.strip()
        }
        doc_counts.update(words_in_title)
    return {word for word, count in doc_counts.items() if count >= min_doc_freq}


@dataclass
class TitleAnalysis:
    video_id: str
    title: str
    char_count: int
    word_count: int
    has_number: bool
    has_money: bool
    has_question: bool
    has_colon: bool
    all_caps_word_count: int
    power_words: list[str] = field(default_factory=list)
    superlatives: list[str] = field(default_factory=list)
    is_second_person: bool = False
    template: str = ""
    curiosity_score: int = 0


_MAGNITUDE_WORDS = {"thousand", "million", "billion", "trillion"}


def _raw_tokenize_title(title: str, known: set[str]):
    """First pass: same classification as before, but NUM magnitude words
    ("million"/"billion") aren't yet merged with an adjacent digit token."""
    words = title.split()
    i = 0
    while i < len(words):
        word = words[i]
        core = re.sub(r"[^\w]", "", word)

        if core.isdigit() or _MONEY_RE.search(word):
            yield "NUM", word
            i += 1
            continue

        if core.isupper() and len(core) > 1:
            yield "EMPHASIS", word
            i += 1
            continue

        if i > 0 and core[:1].isupper() and core.isalpha() and core.lower() not in known:
            # consume a run of consecutive unknown Title-Case words as one SUBJECT
            j = i
            while j < len(words):
                c = re.sub(r"[^\w]", "", words[j])
                if c[:1].isupper() and c.isalpha() and c.lower() not in known:
                    j += 1
                else:
                    break
            # Strip trailing punctuation ("Ferrocan:" -> "Ferrocan") so the same
            # entity matches whether it's followed by a colon in a title or
            # appears bare in a description -- otherwise the two spellings
            # look like different subjects and one shows up as a false "gap".
            yield "SUBJECT", " ".join(words[i:j]).strip(":,.;!?")
            i = j
            continue

        yield "LITERAL", word
        i += 1


def _tokenize_title(title: str, known: set[str]):
    """Shared tokenizer for extract_template() and extract_subject_spans().

    Yields (kind, text) pairs where kind is one of NUM/EMPHASIS/SUBJECT/LITERAL
    and text is the original substring (so callers can either render
    placeholders or recover the actual subject text that was matched).

    Adjacent NUM tokens are merged into one -- "$4 Billion" is a single
    figure, not two, but the money regex has to match "Billion" alone too
    (since a bare "$4" and a bare "Billion" are each valid dollar mentions on
    their own) which would otherwise split one figure into {NUM} {NUM}.
    """
    merged: list[tuple[str, str]] = []
    for kind, text in _raw_tokenize_title(title, known):
        if kind == "NUM" and merged and merged[-1][0] == "NUM":
            merged[-1] = ("NUM", f"{merged[-1][1]} {text}")
        else:
            merged.append((kind, text))
    yield from merged


_PLACEHOLDERS = {"NUM": "{NUM}", "EMPHASIS": "{EMPHASIS}", "SUBJECT": "{SUBJECT}"}


def extract_template(title: str, extra_common_words: set[str] | None = None) -> str:
    """Normalize a title into a structural skeleton, e.g.

    "How WhatsApp Makes Money: The INSANE Story" ->
    "How {SUBJECT} Makes Money: The {EMPHASIS} Story"

    Heuristic: digits/currency become {NUM}; ALL-CAPS words (len>1) become
    {EMPHASIS}; a run of consecutive Title-Case words that aren't in
    STOPWORDS/COMMON_WORDS/extra_common_words becomes {SUBJECT} (a stand-in
    for a named entity -- proper NER is overkill for pattern-mining across a
    channel's whole catalog, and this dictionary-based approach is what keeps
    ordinary Title-Case verbs/nouns like "Makes" or "Story" from being
    mistaken for part of the subject name).
    """
    known = STOPWORDS | COMMON_WORDS | (extra_common_words or set())
    return " ".join(
        _PLACEHOLDERS.get(kind, text) for kind, text in _tokenize_title(title, known)
    )


def extract_subject_spans(title: str, extra_common_words: set[str] | None = None) -> list[str]:
    """The actual substrings extract_template() would replace with {SUBJECT} --
    i.e. this channel's best-guess named entities, in the order they appear."""
    known = STOPWORDS | COMMON_WORDS | (extra_common_words or set())
    return [text for kind, text in _tokenize_title(title, known) if kind == "SUBJECT"]


def analyze_title(
    video_id: str, title: str, extra_common_words: set[str] | None = None
) -> TitleAnalysis:
    words = title.split()
    lower_words = [re.sub(r"[^\w']", "", w).lower() for w in words]

    power_words = [w for w in lower_words if w in POWER_WORDS]
    superlatives = [w for w in lower_words if w in SUPERLATIVES]
    all_caps = sum(1 for w in words if re.sub(r"[^\w]", "", w).isupper() and len(w) > 1)

    analysis = TitleAnalysis(
        video_id=video_id,
        title=title,
        char_count=len(title),
        word_count=len(words),
        has_number=bool(_NUMBER_RE.search(title)),
        has_money=bool(_MONEY_RE.search(title)),
        has_question="?" in title,
        has_colon=":" in title,
        all_caps_word_count=all_caps,
        power_words=power_words,
        superlatives=superlatives,
        is_second_person=any(w in SECOND_PERSON for w in lower_words),
        template=extract_template(title, extra_common_words),
    )
    analysis.curiosity_score = _score(analysis)
    return analysis


def _score(a: TitleAnalysis) -> int:
    score = 0
    score += 15 if a.has_number else 0
    score += 10 if a.has_money else 0
    score += 10 if a.has_question else 0
    score += 5 if a.has_colon else 0
    score += min(len(a.power_words) * 10, 30)
    score += min(len(a.superlatives) * 10, 20)
    score += 10 if a.is_second_person else 0
    score += min(a.all_caps_word_count * 5, 10)
    return max(0, min(100, score))


def aggregate_title_patterns(analyses: list[TitleAnalysis]) -> dict:
    if not analyses:
        return {}

    n = len(analyses)
    power_word_counts = Counter(w for a in analyses for w in a.power_words)
    superlative_counts = Counter(w for a in analyses for w in a.superlatives)
    template_counts = Counter(a.template for a in analyses)

    return {
        "count": n,
        "avg_word_count": round(sum(a.word_count for a in analyses) / n, 1),
        "avg_char_count": round(sum(a.char_count for a in analyses) / n, 1),
        "pct_with_number": round(100 * sum(a.has_number for a in analyses) / n, 1),
        "pct_with_money": round(100 * sum(a.has_money for a in analyses) / n, 1),
        "pct_with_question": round(100 * sum(a.has_question for a in analyses) / n, 1),
        "pct_with_colon": round(100 * sum(a.has_colon for a in analyses) / n, 1),
        "pct_second_person": round(100 * sum(a.is_second_person for a in analyses) / n, 1),
        "avg_curiosity_score": round(sum(a.curiosity_score for a in analyses) / n, 1),
        "top_power_words": power_word_counts.most_common(15),
        "top_superlatives": superlative_counts.most_common(10),
        "top_templates": template_counts.most_common(10),
    }
