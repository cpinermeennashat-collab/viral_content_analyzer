from dataclasses import dataclass

from youtube_research.categorize import CategoryResult
from youtube_research.hooks import EngagementProxy, HookAnalysis
from youtube_research.performance import score_video
from youtube_research.thumbnails import ThumbnailAnalysis
from youtube_research.titles import analyze_title


@dataclass
class FakeVideo:
    video_id: str
    title: str


def test_weights_redistribute_when_thumbnail_and_hook_unavailable():
    video = FakeVideo("v1", "How Acme Made A Billion Dollars")
    title_analysis = analyze_title("v1", video.title)
    hook = HookAnalysis(video_id="v1", available=False, reason_unavailable="captions disabled")
    engagement = EngagementProxy(
        video_id="v1", like_ratio=0.03, comment_ratio=0.001, views_per_day=1000,
        views_vs_channel_avg=2.0, proxy_retention_score=80,
    )
    category = CategoryResult(video_id="v1")

    score = score_video(video, title_analysis, None, hook, engagement, category)

    assert set(score.weights_used) == {"engagement", "title"}
    assert abs(sum(score.weights_used.values()) - 1.0) < 1e-9
    assert 0 <= score.overall_score <= 100
    assert "no caption track was available" in score.explanation


def test_full_weights_when_all_signals_available():
    video = FakeVideo("v1", "How Acme Made A Billion Dollars")
    title_analysis = analyze_title("v1", video.title)
    thumb = ThumbnailAnalysis(
        video_id="v1", width=640, height=360, brightness=120, contrast=60,
        saturation=150, warm_ratio=0.5, dominant_colors=["#ffffff"], face_count=1,
        visual_hook_score=70,
    )
    hook = HookAnalysis(
        video_id="v1", available=True, hook_text="In 2019 this company lost everything.",
        has_number_in_hook=True, has_contrast_marker=True, hook_word_count=10, hook_score=65,
    )
    engagement = EngagementProxy(
        video_id="v1", like_ratio=0.03, comment_ratio=0.001, views_per_day=1000,
        views_vs_channel_avg=2.0, proxy_retention_score=80,
    )
    category = CategoryResult(video_id="v1", format_tags=["Origin / Rise & Fall Story"])

    score = score_video(video, title_analysis, thumb, hook, engagement, category)

    assert set(score.weights_used) == {"engagement", "title", "thumbnail", "hook"}
    assert abs(sum(score.weights_used.values()) - 1.0) < 1e-9
    assert 0 <= score.overall_score <= 100
    assert "2.0x this channel's average" in score.explanation
