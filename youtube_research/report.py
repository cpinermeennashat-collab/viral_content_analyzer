"""Render a ChannelAnalysisBundle into a markdown report plus a machine-readable JSON export."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone

from .pipeline import ChannelAnalysisBundle

METHODOLOGY_NOTE = """\
## Methodology & limitations

- **Top videos**: pulled via the YouTube Data API's uploads playlist, then
  ranked locally by view count. "Channel average" baselines (used for the
  engagement proxy below) are computed over *all* indexed uploads, not just
  the top N, so a top video being "above average" is a meaningful comparison.
- **Hooks & pacing**: derived from the video's public caption track (when
  available). The first ~20 seconds of captions stand in for the spoken
  hook. Videos with captions disabled or unavailable are marked as such and
  excluded from hook scoring rather than guessed at.
- **Retention**: YouTube's real audience-retention graph is private data only
  visible to the channel owner in YouTube Studio -- there is no public API
  for it. The "engagement proxy" score below is built entirely from public
  signals (view velocity, like ratio, comment ratio, duration vs. channel
  average) and should be read as a directional signal, not a real retention
  curve.
- **Thumbnails**: analyzed for brightness, contrast, saturation, warm/cool
  color balance, and (if OpenCV is installed) detected face count. This is
  pixel statistics, not a judgment of thumbnail quality.
- **Categories**: a generic TF-IDF + KMeans clustering over titles and
  descriptions, auto-labeled from each cluster's top terms -- this adapts to
  whatever niche the analyzed channel is actually in, rather than assuming a
  fixed topic taxonomy.
"""


def _fmt_int(n) -> str:
    return f"{n:,}" if isinstance(n, (int, float)) else str(n)


def build_markdown_report(bundle: ChannelAnalysisBundle) -> str:
    lines: list[str] = []
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines.append(f"# YouTube Channel Research Report: {bundle.channel_title}")
    lines.append(f"\n_Generated {generated}_\n")
    lines.append(METHODOLOGY_NOTE)

    lines.append("## Channel overview\n")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Subscribers | {_fmt_int(bundle.channel_subscribers) if bundle.channel_subscribers else 'hidden'} |")
    lines.append(f"| Total channel views | {_fmt_int(bundle.channel_total_views)} |")
    lines.append(f"| Uploads indexed | {_fmt_int(bundle.total_videos_indexed)} |")
    lines.append(f"| Videos deep-analyzed (top N by views) | {_fmt_int(len(bundle.videos))} |")
    lines.append("")

    tp = bundle.title_patterns
    if tp:
        lines.append("## Title pattern analysis (aggregate)\n")
        lines.append(f"- Average length: {tp['avg_word_count']} words / {tp['avg_char_count']} characters")
        lines.append(f"- {tp['pct_with_number']}% contain a number, {tp['pct_with_money']}% mention a dollar/currency amount")
        lines.append(f"- {tp['pct_with_question']}% are phrased as a question, {tp['pct_with_colon']}% use a colon two-part structure")
        lines.append(f"- {tp['pct_second_person']}% address the viewer directly (\"you\"/\"your\")")
        lines.append(f"- Average curiosity-gap score: {tp['avg_curiosity_score']}/100")
        if tp["top_power_words"]:
            words = ", ".join(f"{w} ({c})" for w, c in tp["top_power_words"])
            lines.append(f"- Most common curiosity/power words: {words}")
        if tp["top_templates"]:
            lines.append("\n**Most recurring title templates:**\n")
            for template, count in tp["top_templates"]:
                lines.append(f"- `{template}` -- used {count}x")
        lines.append("")

    thp = bundle.thumbnail_patterns
    if thp:
        lines.append("## Thumbnail pattern analysis (aggregate)\n")
        lines.append(f"- Average brightness: {thp['avg_brightness']}/255, contrast: {thp['avg_contrast']}, saturation: {thp['avg_saturation']}")
        lines.append(f"- Average warm-color ratio: {thp['avg_warm_ratio'] * 100:.1f}%")
        if thp["face_detection_available"]:
            lines.append(f"- {thp['pct_with_detected_face']}% of thumbnails have a detected face")
        else:
            lines.append("- Face detection unavailable in this run (OpenCV not installed) -- skipped rather than guessed")
        lines.append(f"- Average visual-hook score: {thp['avg_visual_hook_score']}/100")
        lines.append("")

    if bundle.category_breakdown:
        lines.append("## Category breakdown\n")
        lines.append("| Category | Videos | Avg views | Total views |")
        lines.append("|---|---|---|---|")
        for row in bundle.category_breakdown:
            lines.append(
                f"| {row['label']} | {row['video_count']} | {_fmt_int(row['avg_views'])} | {_fmt_int(row['total_views'])} |"
            )
        lines.append("")

    lines.append(f"## Top {len(bundle.videos)} videos\n")
    lines.append("| Rank | Title | Views | Category | Performance score |")
    lines.append("|---|---|---|---|---|")
    ranked = sorted(bundle.videos, key=lambda v: v.view_count, reverse=True)
    for rank, video in enumerate(ranked, start=1):
        category = bundle.categories[video.video_id].cluster_label
        score = bundle.scores[video.video_id].overall_score
        lines.append(f"| {rank} | {video.title} | {_fmt_int(video.view_count)} | {category} | {score}/100 |")
    lines.append("")

    lines.append("## Why each video performed well\n")
    for rank, video in enumerate(ranked, start=1):
        score = bundle.scores[video.video_id]
        lines.append(f"**{rank}. {video.title}** ({_fmt_int(video.view_count)} views)\n")
        lines.append(f"{score.explanation}\n")

    lines.append(f"## {len(bundle.ideas)} new video ideas inspired by this channel\n")
    lines.append(
        f"_Generated via: {'Claude (LLM)' if bundle.ideas_source == 'llm' else 'rule-based template mining'}. "
        "Every idea below was checked against the channel's real titles and against each other for "
        "near-duplicates before being included._\n"
    )
    if bundle.ideas_source == "rule_based" and len(bundle.ideas) < bundle.ideas_requested:
        lines.append(
            f"> **Note:** {bundle.ideas_requested} ideas were requested but only {len(bundle.ideas)} were "
            "generated. The rule-based generator is bounded by how many distinct title templates and "
            "\"gap\" subjects (things mentioned in this channel's own descriptions but never covered as "
            "their own video) it could mine from this batch of videos -- a channel with more analyzed "
            "videos yields more raw material. Pass `--use-llm` for creative ideation that isn't limited "
            "by combinatorics, or increase `--top-n` to analyze more videos.\n"
        )
    lines.append("| # | Idea | Category | Rationale |")
    lines.append("|---|---|---|---|")
    for i, idea in enumerate(bundle.ideas, start=1):
        lines.append(f"| {i} | {idea.title} | {idea.category_label} | {idea.rationale} |")
    lines.append("")

    return "\n".join(lines)


def _json_default(obj):
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def build_json_export(bundle: ChannelAnalysisBundle) -> str:
    payload = {
        "channel_title": bundle.channel_title,
        "channel_subscribers": bundle.channel_subscribers,
        "channel_total_views": bundle.channel_total_views,
        "total_videos_indexed": bundle.total_videos_indexed,
        "title_patterns": bundle.title_patterns,
        "thumbnail_patterns": bundle.thumbnail_patterns,
        "category_breakdown": bundle.category_breakdown,
        "ideas_source": bundle.ideas_source,
        "videos": [
            {
                "video_id": v.video_id,
                "title": v.title,
                "url": v.url,
                "view_count": v.view_count,
                "like_count": v.like_count,
                "comment_count": v.comment_count,
                "duration_seconds": v.duration_seconds,
                "published_at": v.published_at,
                "category": bundle.categories[v.video_id].cluster_label,
                "format_tags": bundle.categories[v.video_id].format_tags,
                "title_analysis": asdict(bundle.title_analyses[v.video_id]),
                "thumbnail_analysis": (
                    asdict(bundle.thumb_analyses[v.video_id]) if bundle.thumb_analyses[v.video_id] else None
                ),
                "hook_analysis": asdict(bundle.hook_analyses[v.video_id]),
                "pacing_analysis": asdict(bundle.pacing_analyses[v.video_id]),
                "engagement_proxy": asdict(bundle.engagement[v.video_id]),
                "performance_score": asdict(bundle.scores[v.video_id]),
            }
            for v in bundle.videos
        ],
        "ideas": [asdict(idea) for idea in bundle.ideas],
    }
    return json.dumps(payload, indent=2, default=_json_default)


def write_reports(bundle: ChannelAnalysisBundle, output_dir: str) -> tuple[str, str]:
    import os

    os.makedirs(output_dir, exist_ok=True)
    md_path = os.path.join(output_dir, "report.md")
    json_path = os.path.join(output_dir, "data.json")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(build_markdown_report(bundle))
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(build_json_export(bundle))

    return md_path, json_path
