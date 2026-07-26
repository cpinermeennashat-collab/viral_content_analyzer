from youtube_research.titles import (
    analyze_title,
    build_common_words,
    extract_subject_spans,
    extract_template,
)


def test_analyze_title_detects_number_money_colon():
    a = analyze_title("v1", "How WhatsApp Makes $19 Billion: The INSANE Story")
    assert a.has_number
    assert a.has_money
    assert a.has_colon
    assert not a.has_question
    assert "insane" in a.power_words
    assert a.all_caps_word_count == 1
    assert a.curiosity_score > 0


def test_analyze_title_question():
    a = analyze_title("v2", "Why Did This Company Collapse Overnight?")
    assert a.has_question


def test_extract_template_keeps_common_words_literal():
    # "Makes", "Story" etc. are common Title-Case words, not part of the subject.
    template = extract_template("How WhatsApp Makes Money: The INSANE Story")
    assert template == "How {SUBJECT} Makes Money: The {EMPHASIS} Story"


def test_extract_template_merges_currency_and_magnitude_into_one_num():
    template = extract_template("How Voltrex Makes $4 Billion Selling Batteries")
    assert "{NUM} {NUM}" not in template
    assert "{NUM}" in template


def test_extract_template_does_not_swallow_prepositions():
    template = extract_template("The SHOCKING Truth About Estuary Films' Bankruptcy")
    assert "About" in template
    assert template.count("{SUBJECT}") == 1


def test_extract_subject_spans_strips_trailing_punctuation():
    spans = extract_subject_spans("The Rise & Fall Of Ferrocan: A Steel Empire")
    assert "Ferrocan" in spans
    assert "Ferrocan:" not in spans


def test_build_common_words_requires_min_doc_freq():
    titles = ["Alpha Widgets Inc", "Beta Widgets Inc", "Alpha Widgets Inc Returns"]
    common = build_common_words(titles, min_doc_freq=2)
    assert "widgets" in common  # appears in 3 titles
    assert "beta" not in common  # appears in only 1
