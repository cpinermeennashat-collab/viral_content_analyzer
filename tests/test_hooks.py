from youtube_research.hooks import TranscriptSegment, analyze_hook, analyze_pacing, engagement_proxy


def _segments():
    return [
        TranscriptSegment(text="In 2019 this company lost", start=0.0, duration=2.5),
        TranscriptSegment(text="$2 billion overnight.", start=2.5, duration=2.0),
        TranscriptSegment(text="But nobody expected what happened next.", start=4.5, duration=3.0),
        TranscriptSegment(text="This is the story of a strange rise and fall.", start=7.5, duration=30.0),
    ]


def test_analyze_hook_detects_number_and_contrast():
    hook = analyze_hook("v1", _segments())
    assert hook.available
    assert hook.has_number_in_hook
    assert hook.has_contrast_marker  # "But"
    assert hook.hook_score > 0


def test_analyze_hook_unavailable_when_no_transcript():
    hook = analyze_hook("v1", None, reason_unavailable="captions disabled")
    assert not hook.available
    assert hook.reason_unavailable == "captions disabled"
    assert hook.hook_score == 0


def test_analyze_pacing_computes_wpm():
    pacing = analyze_pacing("v1", _segments())
    assert pacing.available
    assert pacing.overall_wpm > 0
    assert pacing.avg_segment_seconds > 0


def test_engagement_proxy_rewards_above_average_views():
    high = engagement_proxy(
        video_id="v1", view_count=10_000_000, like_count=300_000, comment_count=10_000,
        published_at="2023-01-01T00:00:00Z", channel_avg_views=1_000_000,
        channel_avg_duration_seconds=600, duration_seconds=900,
    )
    low = engagement_proxy(
        video_id="v2", view_count=100_000, like_count=500, comment_count=10,
        published_at="2023-01-01T00:00:00Z", channel_avg_views=1_000_000,
        channel_avg_duration_seconds=600, duration_seconds=300,
    )
    assert high.proxy_retention_score > low.proxy_retention_score
    assert high.views_vs_channel_avg > 1.0
    assert low.views_vs_channel_avg < 1.0
