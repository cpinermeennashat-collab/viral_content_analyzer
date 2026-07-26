from dataclasses import dataclass

from youtube_research.categorize import categorize_videos, category_breakdown


@dataclass
class FakeVideo:
    video_id: str
    title: str
    description: str
    view_count: int = 1000


def test_format_tags_how_to():
    videos = [FakeVideo("v1", "How To Bake Sourdough Bread At Home", "A step by step guide.")]
    result = categorize_videos(videos)
    assert "How-To / Explainer" in result["v1"].format_tags


def test_format_tags_ranking():
    videos = [FakeVideo("v1", "Top 10 Cameras For Beginners", "")]
    result = categorize_videos(videos)
    assert "Ranking / List" in result["v1"].format_tags


def test_categorize_videos_assigns_cluster_label_for_larger_sets():
    videos = [
        FakeVideo("v1", "How Company A Made A Billion Dollars", "business empire story"),
        FakeVideo("v2", "How Company B Made A Billion Dollars", "business empire story"),
        FakeVideo("v3", "The Best Pasta Recipe You'll Ever Make", "cooking pasta recipe"),
        FakeVideo("v4", "The Best Pizza Recipe You'll Ever Make", "cooking pizza recipe"),
        FakeVideo("v5", "How Company C Went Bankrupt", "business empire story"),
        FakeVideo("v6", "The Best Bread Recipe You'll Ever Make", "cooking bread recipe"),
    ]
    result = categorize_videos(videos)
    for v in videos:
        assert result[v.video_id].cluster_label != "Uncategorized"


def test_category_breakdown_counts_and_totals():
    videos = [
        FakeVideo("v1", "A", "", view_count=100),
        FakeVideo("v2", "B", "", view_count=300),
    ]
    categories = categorize_videos(videos)
    breakdown = category_breakdown(videos, categories)
    total = sum(row["video_count"] for row in breakdown)
    assert total == 2
    assert sum(row["total_views"] for row in breakdown) == 400
