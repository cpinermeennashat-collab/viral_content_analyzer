"""Wires every analysis module together into one pipeline.

The core `_analyze()` function is acquisition-agnostic: it takes plain
callables for "get this video's thumbnail bytes" and "get this video's
transcript" so the exact same scoring/categorization/ideation logic runs
whether the data came from live YouTube API calls (`run_pipeline`) or from
the bundled synthetic fixture (`run_pipeline_offline`, used by --offline and
by the test suite). Only the acquisition layer differs between the two.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import Callable

from . import channel as channel_mod
from . import videos as videos_mod
from .categorize import CategoryResult, categorize_videos
from .categorize import category_breakdown as compute_category_breakdown
from .hooks import (
    EngagementProxy,
    HookAnalysis,
    PacingAnalysis,
    TranscriptSegment,
    analyze_hook,
    analyze_pacing,
    engagement_proxy,
    try_fetch_transcript,
)
from .ideation import Idea, generate_ideas_llm, generate_ideas_rule_based
from .performance import PerformanceScore, score_video
from .thumbnails import (
    ThumbnailAnalysis,
    aggregate_thumbnail_patterns,
    analyze_thumbnail,
    download_thumbnail,
    synthesize_thumbnail_bytes,
)
from .titles import TitleAnalysis, aggregate_title_patterns, analyze_title, build_common_words
from .utils import build_session, polite_sleep

ThumbnailGetter = Callable[[object], bytes | None]
TranscriptGetter = Callable[[object], tuple[list[TranscriptSegment] | None, str | None]]


@dataclass
class ChannelAnalysisBundle:
    channel_title: str
    channel_subscribers: int | None
    channel_total_views: int | None
    total_videos_indexed: int
    videos: list  # VideoDetail, the analyzed top-N
    title_analyses: dict[str, TitleAnalysis] = field(default_factory=dict)
    thumb_analyses: dict[str, ThumbnailAnalysis | None] = field(default_factory=dict)
    hook_analyses: dict[str, HookAnalysis] = field(default_factory=dict)
    pacing_analyses: dict[str, PacingAnalysis] = field(default_factory=dict)
    engagement: dict[str, EngagementProxy] = field(default_factory=dict)
    categories: dict[str, CategoryResult] = field(default_factory=dict)
    category_breakdown: list[dict] = field(default_factory=list)
    scores: dict[str, PerformanceScore] = field(default_factory=dict)
    title_patterns: dict = field(default_factory=dict)
    thumbnail_patterns: dict = field(default_factory=dict)
    ideas: list[Idea] = field(default_factory=list)
    ideas_source: str = "rule_based"
    ideas_requested: int = 100


def _analyze(
    channel_title: str,
    channel_subscribers: int | None,
    channel_total_views: int | None,
    total_videos_indexed: int,
    all_videos_for_baseline: list,
    top_videos: list,
    get_thumbnail_bytes: ThumbnailGetter,
    get_transcript: TranscriptGetter,
    n_ideas: int = 100,
    llm_client=None,
    llm_model: str | None = None,
    per_video_delay: float = 0.0,
    log=lambda msg: None,
) -> ChannelAnalysisBundle:
    channel_avg_views = (
        sum(v.view_count for v in all_videos_for_baseline) / len(all_videos_for_baseline)
        if all_videos_for_baseline
        else 0.0
    )
    channel_avg_duration = (
        sum(v.duration_seconds for v in all_videos_for_baseline) / len(all_videos_for_baseline)
        if all_videos_for_baseline
        else 0.0
    )

    title_analyses: dict[str, TitleAnalysis] = {}
    thumb_analyses: dict[str, ThumbnailAnalysis | None] = {}
    hook_analyses: dict[str, HookAnalysis] = {}
    pacing_analyses: dict[str, PacingAnalysis] = {}
    engagement: dict[str, EngagementProxy] = {}

    channel_common_words = build_common_words([v.title for v in top_videos])

    for video in top_videos:
        title_analyses[video.video_id] = analyze_title(video.video_id, video.title, channel_common_words)

        try:
            thumb_bytes = get_thumbnail_bytes(video)
            thumb_analyses[video.video_id] = (
                analyze_thumbnail(video.video_id, thumb_bytes) if thumb_bytes else None
            )
        except Exception as exc:  # noqa: BLE001 - one bad thumbnail shouldn't kill the run
            log(f"  thumbnail analysis failed for {video.video_id}: {exc}")
            thumb_analyses[video.video_id] = None

        try:
            segments, reason = get_transcript(video)
        except Exception as exc:  # noqa: BLE001
            segments, reason = None, str(exc)
        hook_analyses[video.video_id] = analyze_hook(video.video_id, segments, reason)
        pacing_analyses[video.video_id] = analyze_pacing(video.video_id, segments, reason)

        engagement[video.video_id] = engagement_proxy(
            video_id=video.video_id,
            view_count=video.view_count,
            like_count=video.like_count,
            comment_count=video.comment_count,
            published_at=video.published_at,
            channel_avg_views=channel_avg_views,
            channel_avg_duration_seconds=channel_avg_duration,
            duration_seconds=video.duration_seconds,
        )

        polite_sleep(per_video_delay)

    categories = categorize_videos(top_videos)
    breakdown = compute_category_breakdown(top_videos, categories)

    scores: dict[str, PerformanceScore] = {}
    for video in top_videos:
        scores[video.video_id] = score_video(
            video,
            title_analyses[video.video_id],
            thumb_analyses[video.video_id],
            hook_analyses[video.video_id],
            engagement[video.video_id],
            categories[video.video_id],
        )

    title_patterns = aggregate_title_patterns(list(title_analyses.values()))
    thumbnail_patterns = aggregate_thumbnail_patterns(list(thumb_analyses.values()))

    ideas: list[Idea] = []
    ideas_source = "rule_based"
    if llm_client is not None:
        try:
            ideas = generate_ideas_llm(
                llm_client, llm_model, channel_title, top_videos,
                list(title_analyses.values()), breakdown, n=n_ideas,
            )
            ideas_source = "llm"
        except Exception as exc:  # noqa: BLE001
            log(f"  LLM ideation failed, falling back to rule-based: {exc}")
            ideas = []

    if not ideas:
        ideas = generate_ideas_rule_based(top_videos, list(title_analyses.values()), breakdown, n=n_ideas)
        ideas_source = "rule_based"

    return ChannelAnalysisBundle(
        channel_title=channel_title,
        channel_subscribers=channel_subscribers,
        channel_total_views=channel_total_views,
        total_videos_indexed=total_videos_indexed,
        videos=top_videos,
        title_analyses=title_analyses,
        thumb_analyses=thumb_analyses,
        hook_analyses=hook_analyses,
        pacing_analyses=pacing_analyses,
        engagement=engagement,
        categories=categories,
        category_breakdown=breakdown,
        scores=scores,
        title_patterns=title_patterns,
        thumbnail_patterns=thumbnail_patterns,
        ideas=ideas,
        ideas_source=ideas_source,
        ideas_requested=n_ideas,
    )


def run_pipeline(
    channel_reference: str,
    youtube_api_key: str,
    top_n: int = 100,
    max_index: int | None = None,
    n_ideas: int = 100,
    llm_client=None,
    llm_model: str | None = None,
    per_video_delay: float = 0.15,
    log=lambda msg: print(msg, file=sys.stderr),
) -> ChannelAnalysisBundle:
    session = build_session()

    log(f"Resolving channel: {channel_reference}")
    info = channel_mod.resolve_channel(channel_reference, youtube_api_key, session)

    log(f"Indexing uploads for '{info.title}' (max_index={max_index or 'all'})...")
    stubs = videos_mod.index_uploads(info.uploads_playlist_id, youtube_api_key, session, max_index)
    log(f"  indexed {len(stubs)} uploads")

    all_details = videos_mod.fetch_video_details([s.video_id for s in stubs], youtube_api_key, session)
    top_videos = videos_mod.top_n_by_views(all_details, top_n)
    log(f"Deep-analyzing top {len(top_videos)} videos by view count...")

    def get_thumbnail_bytes(video):
        if not video.thumbnail_url:
            return None
        return download_thumbnail(video.thumbnail_url, session)

    def get_transcript(video):
        return try_fetch_transcript(video.video_id)

    return _analyze(
        channel_title=info.title,
        channel_subscribers=info.subscriber_count,
        channel_total_views=info.view_count,
        total_videos_indexed=len(all_details),
        all_videos_for_baseline=all_details,
        top_videos=top_videos,
        get_thumbnail_bytes=get_thumbnail_bytes,
        get_transcript=get_transcript,
        n_ideas=n_ideas,
        llm_client=llm_client,
        llm_model=llm_model,
        per_video_delay=per_video_delay,
        log=log,
    )


def run_pipeline_offline(
    fixture_path: str,
    n_ideas: int = 100,
    llm_client=None,
    llm_model: str | None = None,
    log=lambda msg: print(msg, file=sys.stderr),
) -> ChannelAnalysisBundle:
    """Run the full analysis pipeline against the bundled synthetic fixture.

    No network calls at all: thumbnails are synthesized deterministically and
    transcripts come straight from the fixture. This exercises every analysis
    and scoring module end-to-end -- only real API acquisition is skipped.
    """
    with open(fixture_path, encoding="utf-8") as f:
        data = json.load(f)

    channel_data = data["channel"]
    raw_videos = data["videos"]

    videos = [
        videos_mod.VideoDetail(
            video_id=rv["video_id"],
            title=rv["title"],
            description=rv["description"],
            published_at=rv["published_at"],
            thumbnail_url=None,
            duration_seconds=rv["duration_seconds"],
            view_count=rv["view_count"],
            like_count=rv.get("like_count"),
            comment_count=rv.get("comment_count"),
        )
        for rv in raw_videos
    ]
    thumbnail_seeds = {rv["video_id"]: rv["thumbnail_seed"] for rv in raw_videos}
    transcripts = {
        rv["video_id"]: [
            TranscriptSegment(text=seg["text"], start=seg["start"], duration=seg["duration"])
            for seg in rv["transcript"]
        ]
        for rv in raw_videos
    }

    def get_thumbnail_bytes(video):
        seed = thumbnail_seeds[video.video_id]
        return synthesize_thumbnail_bytes(tuple(seed["base_color"]), seed["face"])

    def get_transcript(video):
        segments = transcripts.get(video.video_id) or []
        if not segments:
            return None, "Fixture video has no transcript (simulates captions disabled)"
        return segments, None

    top_videos = videos_mod.top_n_by_views(videos, n=len(videos))

    return _analyze(
        channel_title=channel_data["title"],
        channel_subscribers=channel_data.get("subscribers"),
        channel_total_views=channel_data.get("total_views"),
        total_videos_indexed=len(videos),
        all_videos_for_baseline=videos,
        top_videos=top_videos,
        get_thumbnail_bytes=get_thumbnail_bytes,
        get_transcript=get_transcript,
        n_ideas=n_ideas,
        llm_client=llm_client,
        llm_model=llm_model,
        per_video_delay=0.0,
        log=log,
    )
