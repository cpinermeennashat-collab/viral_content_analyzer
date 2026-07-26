"""Small shared helpers: HTTP session with retries, channel-reference parsing."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def build_session(retries: int = 3, backoff_factor: float = 0.75) -> requests.Session:
    """A requests.Session that retries on 429/5xx with exponential backoff."""
    session = requests.Session()
    retry = Retry(
        total=retries,
        backoff_factor=backoff_factor,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def polite_sleep(seconds: float) -> None:
    """Small delay between per-video deep-analysis calls (thumbnail/transcript fetches)."""
    if seconds > 0:
        time.sleep(seconds)


@dataclass
class ChannelRef:
    kind: str  # "id" | "handle" | "username" | "custom" | "search"
    value: str


_CHANNEL_URL_RE = re.compile(
    r"""
    ^(?:https?://)?(?:www\.)?youtube\.com/
    (?:
        channel/(?P<id>UC[\w-]{20,})
        | @(?P<handle>[\w.-]+)
        | c/(?P<custom>[\w.-]+)
        | user/(?P<username>[\w.-]+)
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


def parse_channel_reference(raw: str) -> ChannelRef:
    """Parse a channel URL, @handle, bare name, or channel ID into a ChannelRef.

    Accepted forms:
      https://www.youtube.com/@MagnatesMedia
      https://www.youtube.com/@MagnatesMedia/videos
      https://www.youtube.com/channel/UCxxxxxxxxxxxxxxxxxxxxxx
      https://www.youtube.com/c/SomeName
      https://www.youtube.com/user/SomeName
      @MagnatesMedia
      MagnatesMedia
      UCxxxxxxxxxxxxxxxxxxxxxx
    """
    raw = raw.strip()

    match = _CHANNEL_URL_RE.match(raw)
    if match:
        if match.group("id"):
            return ChannelRef("id", match.group("id"))
        if match.group("handle"):
            return ChannelRef("handle", match.group("handle"))
        if match.group("custom"):
            return ChannelRef("custom", match.group("custom"))
        if match.group("username"):
            return ChannelRef("username", match.group("username"))

    if raw.startswith("@"):
        return ChannelRef("handle", raw[1:])

    if re.fullmatch(r"UC[\w-]{20,}", raw):
        return ChannelRef("id", raw)

    # Bare name with no other signal: try it as a handle first, the resolver
    # falls back to a channel search if that 404s.
    return ChannelRef("handle", raw)


def chunked(items: list[Any], size: int) -> list[list[Any]]:
    return [items[i : i + size] for i in range(0, len(items), size)]
