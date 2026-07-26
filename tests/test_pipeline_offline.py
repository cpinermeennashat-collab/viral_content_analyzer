import os

from youtube_research.pipeline import run_pipeline_offline
from youtube_research.report import build_json_export, build_markdown_report

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_channel.json")


def test_offline_pipeline_end_to_end():
    bundle = run_pipeline_offline(FIXTURE_PATH, n_ideas=30, log=lambda msg: None)

    assert bundle.channel_title
    assert len(bundle.videos) == 18
    assert len(bundle.title_analyses) == 18
    assert len(bundle.scores) == 18
    assert all(0 <= s.overall_score <= 100 for s in bundle.scores.values())

    # Some fixture videos have no transcript (simulating captions disabled) --
    # both branches of hook analysis must be represented.
    availabilities = {h.available for h in bundle.hook_analyses.values()}
    assert availabilities == {True, False}

    assert bundle.category_breakdown
    assert 0 < len(bundle.ideas) <= 30

    existing_titles = {v.title.lower() for v in bundle.videos}
    for idea in bundle.ideas:
        assert idea.title.lower() not in existing_titles


def test_report_rendering_does_not_crash():
    bundle = run_pipeline_offline(FIXTURE_PATH, n_ideas=10, log=lambda msg: None)
    markdown = build_markdown_report(bundle)
    json_export = build_json_export(bundle)

    assert "YouTube Channel Research Report" in markdown
    assert bundle.channel_title in markdown
    assert '"videos"' in json_export
    assert '"ideas"' in json_export
