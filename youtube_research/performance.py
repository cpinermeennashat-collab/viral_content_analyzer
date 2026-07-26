"""Combine title/thumbnail/hook/engagement signals into a score + plain-English explanation.

Weighting: engagement-vs-channel-average is the strongest available public
signal (40%), title curiosity (20%), thumbnail visual-hook strength (20%),
and transcript-derived hook strength (20%). Thumbnail and hook analysis are
each optional (missing thumbnail download, disabled captions) -- when one is
unavailable its weight is redistributed proportionally across the rest
rather than silently treated as a zero.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .categorize import CategoryResult
from .hooks import EngagementProxy, HookAnalysis
from .thumbnails import ThumbnailAnalysis
from .titles import TitleAnalysis

BASE_WEIGHTS = {
    "engagement": 0.40,
    "title": 0.20,
    "thumbnail": 0.20,
    "hook": 0.20,
}


@dataclass
class PerformanceScore:
    video_id: str
    overall_score: int
    breakdown: dict = field(default_factory=dict)
    weights_used: dict = field(default_factory=dict)
    explanation: str = ""


def score_video(
    video,
    title_analysis: TitleAnalysis,
    thumb_analysis: ThumbnailAnalysis | None,
    hook_analysis: HookAnalysis,
    engagement: EngagementProxy,
    category: CategoryResult,
) -> PerformanceScore:
    components = {"engagement": engagement.proxy_retention_score, "title": title_analysis.curiosity_score}
    if thumb_analysis is not None:
        components["thumbnail"] = thumb_analysis.visual_hook_score
    if hook_analysis.available:
        components["hook"] = hook_analysis.hook_score

    active_weight_total = sum(BASE_WEIGHTS[k] for k in components)
    weights_used = {k: round(BASE_WEIGHTS[k] / active_weight_total, 3) for k in components}

    overall = sum(components[k] * weights_used[k] for k in components)
    overall = max(0, min(100, round(overall)))

    score = PerformanceScore(
        video_id=video.video_id,
        overall_score=overall,
        breakdown=components,
        weights_used=weights_used,
    )
    score.explanation = explain_performance(
        video, title_analysis, thumb_analysis, hook_analysis, engagement, category, score
    )
    return score


def explain_performance(
    video,
    title_analysis: TitleAnalysis,
    thumb_analysis: ThumbnailAnalysis | None,
    hook_analysis: HookAnalysis,
    engagement: EngagementProxy,
    category: CategoryResult,
    score: PerformanceScore,
) -> str:
    reasons: list[str] = []

    if engagement.views_vs_channel_avg >= 1.5:
        reasons.append(
            f"it pulled {engagement.views_vs_channel_avg:.1f}x this channel's average "
            f"views ({engagement.views_per_day:,.0f} views/day since upload)"
        )
    elif engagement.views_vs_channel_avg <= 0.6:
        reasons.append(
            f"it underperformed the channel average ({engagement.views_vs_channel_avg:.1f}x), "
            "which likely caps how much the title/thumbnail/hook could compensate"
        )

    if engagement.like_ratio is not None and engagement.like_ratio >= 0.02:
        reasons.append(f"a strong like ratio ({engagement.like_ratio * 100:.1f}% of viewers)")

    if title_analysis.curiosity_score >= 60:
        drivers = []
        if title_analysis.has_number or title_analysis.has_money:
            drivers.append("a concrete number/dollar figure")
        if title_analysis.power_words:
            drivers.append(f"curiosity-gap words ({', '.join(title_analysis.power_words[:3])})")
        if title_analysis.has_colon:
            drivers.append("a two-part colon structure")
        driver_text = f" ({'; '.join(drivers)})" if drivers else ""
        reasons.append(f"a high-curiosity title{driver_text}")

    if thumb_analysis is not None:
        thumb_drivers = []
        if thumb_analysis.face_count:
            thumb_drivers.append(f"{thumb_analysis.face_count} clear face(s)")
        if thumb_analysis.contrast >= 55:
            thumb_drivers.append("high contrast")
        if thumb_analysis.warm_ratio >= 0.4:
            thumb_drivers.append("a warm color palette")
        if thumb_drivers and thumb_analysis.visual_hook_score >= 55:
            reasons.append(f"a thumbnail built for feed visibility ({', '.join(thumb_drivers)})")

    if hook_analysis.available and hook_analysis.hook_score >= 55:
        hook_drivers = []
        if hook_analysis.has_number_in_hook:
            hook_drivers.append("a stat/number dropped immediately")
        if hook_analysis.has_contrast_marker:
            hook_drivers.append("a contrast/twist setup")
        if hook_analysis.has_question_in_hook:
            hook_drivers.append("an open question")
        if hook_drivers:
            reasons.append(f"an opening hook using {', '.join(hook_drivers)}")
    elif not hook_analysis.available:
        reasons.append(
            "no caption track was available to verify the opening hook, so this factor "
            "was excluded from scoring rather than assumed"
        )

    if category.format_tags:
        reasons.append(f"fits the channel's recurring '{category.format_tags[0]}' format")

    if not reasons:
        return (
            f"'{video.title}' scored {score.overall_score}/100 with no single dominant factor -- "
            "performance looks roughly average across title, thumbnail, and engagement signals."
        )

    joined = "; ".join(reasons)
    return f"'{video.title}' scored {score.overall_score}/100. Likely drivers: {joined}."
