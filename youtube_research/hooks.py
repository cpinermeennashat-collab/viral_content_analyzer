"""Hook, storytelling pacing, and engagement-proxy analysis.

IMPORTANT LIMITATION: YouTube's real audience-retention graph (the
second-by-second "% of viewers still watching" curve) is private analytics
data only the channel owner can see in YouTube Studio -- there is no public
API for it, for this channel or any other. Everything under
`engagement_proxy()` is a *proxy* built from public signals (like/comment
ratios, view velocity, duration) and is labeled as such everywhere it's
surfaced in the report. Treat it as a directional signal, not ground truth.

Hook and pacing analysis instead use the video's public caption track
(when available) as a stand-in for the script: the first ~20 seconds of
captions approximate the spoken hook, and caption line timing approximates
edit/cut rhythm.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

from youtube_transcript_api import YouTubeTranscriptApi

HOOK_WINDOW_SECONDS = 20

QUESTION_WORDS = {"why", "how", "what", "who", "when", "where", "which"}
CONTRAST_MARKERS = {
    "but", "until", "turns", "however", "except", "instead", "suddenly",
    "then", "unless",
}
SECOND_PERSON = {"you", "your", "you're", "yours"}
_NUMBER_RE = re.compile(r"\d")
_WORD_RE = re.compile(r"[A-Za-z']+")


@dataclass
class TranscriptSegment:
    text: str
    start: float
    duration: float


@dataclass
class HookAnalysis:
    video_id: str
    available: bool
    hook_text: str = ""
    has_number_in_hook: bool = False
    has_question_in_hook: bool = False
    has_second_person_in_hook: bool = False
    has_contrast_marker: bool = False
    hook_word_count: int = 0
    hook_score: int = 0
    reason_unavailable: str | None = None


@dataclass
class PacingAnalysis:
    video_id: str
    available: bool
    overall_wpm: float = 0.0
    first_minute_wpm: float = 0.0
    pacing_acceleration: float = 0.0
    avg_segment_seconds: float = 0.0
    reason_unavailable: str | None = None


@dataclass
class EngagementProxy:
    video_id: str
    like_ratio: float | None       # likes / views
    comment_ratio: float | None    # comments / views
    views_per_day: float           # views / days since published
    views_vs_channel_avg: float    # this video's views / channel average views
    proxy_retention_score: int     # 0-100 heuristic, NOT a real retention curve


def try_fetch_transcript(
    video_id: str, languages: tuple[str, ...] = ("en",)
) -> tuple[list[TranscriptSegment] | None, str | None]:
    """Best-effort caption fetch. Returns (segments, None) or (None, reason)."""
    try:
        api = YouTubeTranscriptApi()
        fetched = api.fetch(video_id, languages=list(languages))
    except Exception as exc:  # noqa: BLE001 - any transcript failure just skips hook analysis
        return None, f"{type(exc).__name__}: {exc}"
    segments = [
        TranscriptSegment(text=s.text, start=s.start, duration=s.duration) for s in fetched
    ]
    return segments, None


def analyze_hook(
    video_id: str,
    segments: list[TranscriptSegment] | None,
    reason_unavailable: str | None = None,
    window_seconds: float = HOOK_WINDOW_SECONDS,
) -> HookAnalysis:
    if not segments:
        return HookAnalysis(video_id=video_id, available=False, reason_unavailable=reason_unavailable)

    hook_words = [seg.text for seg in segments if seg.start < window_seconds]
    hook_text = " ".join(hook_words).strip()
    if not hook_text:
        return HookAnalysis(
            video_id=video_id, available=False,
            reason_unavailable="No caption text within the hook window",
        )

    tokens = [w.lower() for w in _WORD_RE.findall(hook_text)]
    analysis = HookAnalysis(
        video_id=video_id,
        available=True,
        hook_text=hook_text,
        has_number_in_hook=bool(_NUMBER_RE.search(hook_text)),
        has_question_in_hook=("?" in hook_text) or any(t in QUESTION_WORDS for t in tokens[:3]),
        has_second_person_in_hook=any(t in SECOND_PERSON for t in tokens),
        has_contrast_marker=any(t in CONTRAST_MARKERS for t in tokens),
        hook_word_count=len(tokens),
    )
    analysis.hook_score = _hook_score(analysis)
    return analysis


def _hook_score(a: HookAnalysis) -> int:
    score = 0
    score += 25 if a.has_number_in_hook else 0
    score += 20 if a.has_question_in_hook else 0
    score += 15 if a.has_second_person_in_hook else 0
    score += 20 if a.has_contrast_marker else 0
    # A hook that's too sparse (a couple of words) or a wall of text both read
    # poorly; reward a density in a reasonable talking-speed range.
    if 15 <= a.hook_word_count <= 70:
        score += 20
    return max(0, min(100, score))


def analyze_pacing(
    video_id: str, segments: list[TranscriptSegment] | None, reason_unavailable: str | None = None
) -> PacingAnalysis:
    if not segments:
        return PacingAnalysis(video_id=video_id, available=False, reason_unavailable=reason_unavailable)

    total_words = sum(len(_WORD_RE.findall(seg.text)) for seg in segments)
    last = segments[-1]
    total_seconds = max(last.start + last.duration, 1.0)
    overall_wpm = total_words / (total_seconds / 60.0)

    first_minute_segments = [seg for seg in segments if seg.start < 60]
    first_minute_words = sum(len(_WORD_RE.findall(seg.text)) for seg in first_minute_segments)
    first_minute_wpm = first_minute_words / (min(total_seconds, 60.0) / 60.0)

    avg_segment_seconds = (
        sum(seg.duration for seg in segments) / len(segments) if segments else 0.0
    )

    return PacingAnalysis(
        video_id=video_id,
        available=True,
        overall_wpm=round(overall_wpm, 1),
        first_minute_wpm=round(first_minute_wpm, 1),
        pacing_acceleration=round(first_minute_wpm / overall_wpm, 2) if overall_wpm else 0.0,
        avg_segment_seconds=round(avg_segment_seconds, 2),
    )


def _parse_published_at(published_at: str | None) -> datetime | None:
    if not published_at:
        return None
    try:
        return datetime.fromisoformat(published_at.replace("Z", "+00:00"))
    except ValueError:
        return None


def engagement_proxy(
    video_id: str,
    view_count: int,
    like_count: int | None,
    comment_count: int | None,
    published_at: str | None,
    channel_avg_views: float,
    channel_avg_duration_seconds: float,
    duration_seconds: int,
) -> EngagementProxy:
    like_ratio = (like_count / view_count) if (like_count is not None and view_count) else None
    comment_ratio = (comment_count / view_count) if (comment_count is not None and view_count) else None

    published_dt = _parse_published_at(published_at)
    if published_dt:
        days_live = max((datetime.now(timezone.utc) - published_dt).days, 1)
    else:
        days_live = 1
    views_per_day = view_count / days_live

    views_vs_avg = (view_count / channel_avg_views) if channel_avg_views else 1.0

    score = 0
    # Outperforming the channel's own average is the single strongest public signal.
    score += min(int(views_vs_avg * 25), 50)
    if like_ratio is not None:
        score += min(int(like_ratio * 100 * 20), 25)  # ~1%+ like ratio is strong on YouTube
    if comment_ratio is not None:
        score += min(int(comment_ratio * 100 * 200), 15)  # comments are much rarer than likes
    # A longer-than-average video that still racked up views implies it held
    # attention rather than being abandoned early -- a weak retention proxy.
    if channel_avg_duration_seconds and duration_seconds >= channel_avg_duration_seconds:
        score += 10
    score = max(0, min(100, score))

    return EngagementProxy(
        video_id=video_id,
        like_ratio=round(like_ratio, 5) if like_ratio is not None else None,
        comment_ratio=round(comment_ratio, 5) if comment_ratio is not None else None,
        views_per_day=round(views_per_day, 1),
        views_vs_channel_avg=round(views_vs_avg, 2),
        proxy_retention_score=score,
    )
