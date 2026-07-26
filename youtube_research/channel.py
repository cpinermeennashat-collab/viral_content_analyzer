"""Resolve a channel URL/handle/ID to full channel metadata via the YouTube Data API."""

from __future__ import annotations

from dataclasses import dataclass

import requests

from .utils import ChannelRef, build_session, parse_channel_reference

API_BASE = "https://www.googleapis.com/youtube/v3"


class ChannelNotFoundError(RuntimeError):
    pass


@dataclass
class ChannelInfo:
    channel_id: str
    title: str
    description: str
    custom_url: str | None
    published_at: str | None
    subscriber_count: int | None
    view_count: int | None
    video_count: int | None
    uploads_playlist_id: str
    thumbnail_url: str | None


def _get(session: requests.Session, path: str, api_key: str, **params) -> dict:
    params["key"] = api_key
    resp = session.get(f"{API_BASE}/{path}", params=params, timeout=30)
    if resp.status_code != 200:
        raise RuntimeError(
            f"YouTube API request to {path} failed: HTTP {resp.status_code} - {resp.text[:300]}"
        )
    return resp.json()


def _channel_info_from_item(item: dict) -> ChannelInfo:
    snippet = item.get("snippet", {})
    stats = item.get("statistics", {})
    content_details = item.get("contentDetails", {})
    uploads_playlist_id = (
        content_details.get("relatedPlaylists", {}).get("uploads")
    )
    if not uploads_playlist_id:
        raise ChannelNotFoundError(
            f"Channel {item.get('id')} has no uploads playlist in contentDetails."
        )
    thumbnails = snippet.get("thumbnails", {})
    thumb_url = (
        thumbnails.get("high", {}).get("url")
        or thumbnails.get("medium", {}).get("url")
        or thumbnails.get("default", {}).get("url")
    )
    return ChannelInfo(
        channel_id=item["id"],
        title=snippet.get("title", ""),
        description=snippet.get("description", ""),
        custom_url=snippet.get("customUrl"),
        published_at=snippet.get("publishedAt"),
        subscriber_count=(
            None if stats.get("hiddenSubscriberCount") else _safe_int(stats.get("subscriberCount"))
        ),
        view_count=_safe_int(stats.get("viewCount")),
        video_count=_safe_int(stats.get("videoCount")),
        uploads_playlist_id=uploads_playlist_id,
        thumbnail_url=thumb_url,
    )


def _safe_int(value) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


PARTS = "snippet,statistics,contentDetails"


def resolve_channel(
    channel_reference: str,
    api_key: str,
    session: requests.Session | None = None,
) -> ChannelInfo:
    """Resolve any accepted channel reference (URL, @handle, bare name, or ID) to ChannelInfo.

    Tries, in order: direct channel ID, forHandle, forUsername, and finally a
    channel search (least precise, used as a last resort for legacy /c/ URLs).
    """
    session = session or build_session()
    ref: ChannelRef = parse_channel_reference(channel_reference)

    if ref.kind == "id":
        data = _get(session, "channels", api_key, part=PARTS, id=ref.value)
        items = data.get("items", [])
        if items:
            return _channel_info_from_item(items[0])
        raise ChannelNotFoundError(f"No channel found for ID {ref.value!r}")

    if ref.kind in ("handle", "custom"):
        handle = ref.value if ref.value.startswith("@") else f"@{ref.value}"
        data = _get(session, "channels", api_key, part=PARTS, forHandle=handle)
        items = data.get("items", [])
        if items:
            return _channel_info_from_item(items[0])
        # fall through to search below

    if ref.kind == "username":
        data = _get(session, "channels", api_key, part=PARTS, forUsername=ref.value)
        items = data.get("items", [])
        if items:
            return _channel_info_from_item(items[0])
        # fall through to search below

    # Last resort: channel search by name/handle text.
    search_data = _get(
        session,
        "search",
        api_key,
        part="snippet",
        q=ref.value,
        type="channel",
        maxResults=1,
    )
    search_items = search_data.get("items", [])
    if not search_items:
        raise ChannelNotFoundError(
            f"Could not resolve channel reference {channel_reference!r} via forHandle, "
            "forUsername, or search."
        )
    channel_id = search_items[0]["snippet"]["channelId"]
    data = _get(session, "channels", api_key, part=PARTS, id=channel_id)
    items = data.get("items", [])
    if not items:
        raise ChannelNotFoundError(f"Search resolved to channel {channel_id} but it has no data.")
    return _channel_info_from_item(items[0])
