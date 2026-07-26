"""List every upload for a channel, fetch full statistics, and select the top N by views.

Two-phase design to control API quota on channels with thousands of uploads:
  1. index_uploads()   -- cheap pagination through the uploads playlist (id/snippet only)
  2. fetch_video_details() -- batched (50/request) statistics+contentDetails lookup
  3. top_n_by_views()  -- local sort, no extra API calls
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import requests

from .utils import build_session, chunked

API_BASE = "https://www.googleapis.com/youtube/v3"

_DURATION_RE = re.compile(
    r"P(?:(?P<days>\d+)D)?T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?"
)


def parse_iso8601_duration(duration: str) -> int:
    """Parse an ISO-8601 duration (e.g. 'PT12M34S') into total seconds."""
    match = _DURATION_RE.match(duration or "")
    if not match:
        return 0
    parts = match.groupdict()
    days = int(parts["days"] or 0)
    hours = int(parts["hours"] or 0)
    minutes = int(parts["minutes"] or 0)
    seconds = int(parts["seconds"] or 0)
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


@dataclass
class VideoStub:
    video_id: str
    title: str
    description: str
    published_at: str | None
    thumbnail_url: str | None


@dataclass
class VideoDetail:
    video_id: str
    title: str
    description: str
    published_at: str | None
    thumbnail_url: str | None
    duration_seconds: int
    view_count: int
    like_count: int | None
    comment_count: int | None
    tags: list[str] = field(default_factory=list)
    category_id: str | None = None

    @property
    def url(self) -> str:
        return f"https://www.youtube.com/watch?v={self.video_id}"


def _get(session: requests.Session, path: str, api_key: str, **params) -> dict:
    params["key"] = api_key
    resp = session.get(f"{API_BASE}/{path}", params=params, timeout=30)
    if resp.status_code != 200:
        raise RuntimeError(
            f"YouTube API request to {path} failed: HTTP {resp.status_code} - {resp.text[:300]}"
        )
    return resp.json()


def index_uploads(
    uploads_playlist_id: str,
    api_key: str,
    session: requests.Session | None = None,
    max_videos: int | None = None,
) -> list[VideoStub]:
    """Paginate the channel's uploads playlist and return lightweight video stubs.

    max_videos caps how many uploads are indexed (oldest-uploads-first channels
    with thousands of videos can otherwise burn a lot of quota just listing IDs).
    None means "index everything".
    """
    session = session or build_session()
    stubs: list[VideoStub] = []
    page_token: str | None = None

    while True:
        params = dict(
            part="snippet,contentDetails",
            playlistId=uploads_playlist_id,
            maxResults=50,
        )
        if page_token:
            params["pageToken"] = page_token
        data = _get(session, "playlistItems", api_key, **params)

        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            video_id = (
                item.get("contentDetails", {}).get("videoId")
                or snippet.get("resourceId", {}).get("videoId")
            )
            if not video_id:
                continue
            thumbnails = snippet.get("thumbnails", {})
            thumb_url = (
                thumbnails.get("maxres", {}).get("url")
                or thumbnails.get("high", {}).get("url")
                or thumbnails.get("medium", {}).get("url")
                or thumbnails.get("default", {}).get("url")
            )
            stubs.append(
                VideoStub(
                    video_id=video_id,
                    title=snippet.get("title", ""),
                    description=snippet.get("description", ""),
                    published_at=snippet.get("publishedAt"),
                    thumbnail_url=thumb_url,
                )
            )
            if max_videos is not None and len(stubs) >= max_videos:
                return stubs

        page_token = data.get("nextPageToken")
        if not page_token:
            break

    return stubs


def fetch_video_details(
    video_ids: list[str],
    api_key: str,
    session: requests.Session | None = None,
) -> list[VideoDetail]:
    """Batch-fetch statistics/contentDetails for a list of video IDs (50 per request)."""
    session = session or build_session()
    details: list[VideoDetail] = []

    for batch in chunked(video_ids, 50):
        data = _get(
            session,
            "videos",
            api_key,
            part="snippet,statistics,contentDetails",
            id=",".join(batch),
        )
        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            content_details = item.get("contentDetails", {})
            thumbnails = snippet.get("thumbnails", {})
            thumb_url = (
                thumbnails.get("maxres", {}).get("url")
                or thumbnails.get("high", {}).get("url")
                or thumbnails.get("medium", {}).get("url")
                or thumbnails.get("default", {}).get("url")
            )
            details.append(
                VideoDetail(
                    video_id=item["id"],
                    title=snippet.get("title", ""),
                    description=snippet.get("description", ""),
                    published_at=snippet.get("publishedAt"),
                    thumbnail_url=thumb_url,
                    duration_seconds=parse_iso8601_duration(content_details.get("duration", "")),
                    view_count=int(stats.get("viewCount", 0) or 0),
                    like_count=(int(stats["likeCount"]) if "likeCount" in stats else None),
                    comment_count=(int(stats["commentCount"]) if "commentCount" in stats else None),
                    tags=snippet.get("tags", []) or [],
                    category_id=snippet.get("categoryId"),
                )
            )

    return details


def top_n_by_views(videos: list[VideoDetail], n: int = 100) -> list[VideoDetail]:
    return sorted(videos, key=lambda v: v.view_count, reverse=True)[:n]
