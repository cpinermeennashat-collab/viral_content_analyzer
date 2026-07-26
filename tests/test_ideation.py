from dataclasses import dataclass

from youtube_research.ideation import (
    dedupe_against_existing,
    extract_covered_subjects,
    find_gap_subjects,
    generate_ideas_rule_based,
    normalize_title,
)
from youtube_research.titles import analyze_title


@dataclass
class FakeVideo:
    video_id: str
    title: str
    description: str
    view_count: int = 1000


def test_dedupe_rejects_near_duplicate_of_existing_title():
    existing = ["How Acme Made A Billion Dollars"]
    candidates = ["How Acme Made A Billion Dollars!"]  # trivial rephrase
    kept = dedupe_against_existing(candidates, existing, existing_threshold=0.72)
    assert kept == []


def test_dedupe_keeps_same_template_different_subject():
    # Regression test: two ideas from the same (reasonably long) template with
    # different subjects are mostly-identical text (only the subject differs)
    # but this is the intended "same pattern, new subject" variety, not a
    # duplicate -- a naive single-threshold fuzzy check previously rejected
    # almost all of these. No real titles here, so this isolates the
    # self-vs-self comparison specifically (existing-title collisions are
    # covered separately below and are expected to be stricter).
    candidates = [
        "How Solvane Energy Turned A Failing Factory Into A Billion Dollar Empire",
        "How Ferrocan Turned A Failing Factory Into A Billion Dollar Empire",
    ]
    kept = dedupe_against_existing(candidates, [], existing_threshold=0.72, self_threshold=0.92)
    assert len(kept) == 2


def test_dedupe_rejects_short_title_too_similar_to_its_one_source():
    # A short template (few literal words) diluted only by a subject swap can
    # legitimately be too close to the *one specific* real video it was
    # mined from -- that's the "without copying" guardrail working as
    # intended, not a bug, even though it costs yield on short templates.
    existing = ["How Acme Made A Billion Dollars"]
    candidates = ["How Widgetron Made A Billion Dollars"]
    kept = dedupe_against_existing(candidates, existing, existing_threshold=0.72)
    assert kept == []


def test_extract_covered_subjects_from_titles():
    videos = [
        FakeVideo("v1", "How Voltrex Makes A Billion Dollars", "Rivals include Ferrocan."),
        FakeVideo("v2", "The Rise & Fall Of Ferrocan", "Voltrex once supplied them."),
    ]
    covered = extract_covered_subjects(videos)
    assert "Voltrex" in covered
    assert "Ferrocan" in covered


def test_find_gap_subjects_excludes_already_covered():
    videos = [
        FakeVideo("v1", "How Voltrex Makes A Billion Dollars", "Rivals include Nordholm Inc."),
        FakeVideo("v2", "The Rise & Fall Of Nordholm Inc", "Voltrex once supplied them."),
    ]
    gaps = find_gap_subjects(videos)
    # Nordholm Inc is covered by v2's title, so it must not appear as a gap
    # even though it's also mentioned in v1's description.
    assert not any("nordholm" in g.lower() for g in gaps)


def test_generate_ideas_rule_based_avoids_existing_titles():
    videos = [
        FakeVideo(
            "v1", "How Voltrex Makes A Billion Dollars",
            "Rivals like Solvane Energy and Ironclad Watches never saw it coming.",
        ),
        FakeVideo(
            "v2", "The Rise & Fall Of Ferrocan",
            "Northgate Freight depended on it entirely.",
        ),
        FakeVideo(
            "v3", "How Bramble Coffee Built An Empire",
            "Ashgrove Dairy was its first supplier.",
        ),
        FakeVideo(
            "v4", "How Kestrel Airlines Made A Billion Dollars",
            "Meridian Toys shared office space with them.",
        ),
    ]
    title_analyses = [analyze_title(v.video_id, v.title) for v in videos]
    breakdown = [{"label": "Business", "video_count": 4, "avg_views": 1000, "total_views": 4000}]

    ideas = generate_ideas_rule_based(videos, title_analyses, breakdown, n=20)

    assert len(ideas) > 0
    existing_normalized = {normalize_title(v.title) for v in videos}
    for idea in ideas:
        assert normalize_title(idea.title) not in existing_normalized
