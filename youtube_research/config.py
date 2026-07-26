"""Environment/configuration loading for the research system.

Only the YouTube Data API key is required for a live run. Everything else
(LLM enrichment, thumbnail face detection, transcript-based hook analysis)
degrades gracefully when its optional dependency or key is missing.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


@dataclass
class Settings:
    youtube_api_key: str | None
    anthropic_api_key: str | None
    use_llm: bool = False

    @classmethod
    def load(cls, use_llm: bool = False) -> "Settings":
        return cls(
            youtube_api_key=os.environ.get("YOUTUBE_API_KEY"),
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY"),
            use_llm=use_llm,
        )

    def require_youtube_key(self) -> str:
        if not self.youtube_api_key:
            raise ConfigError(
                "YOUTUBE_API_KEY is not set. Get a key from Google Cloud Console "
                "(enable 'YouTube Data API v3') and export it, e.g.:\n"
                "  export YOUTUBE_API_KEY=your_key_here\n"
                "Or run with --offline to try the system against the bundled demo fixture."
            )
        return self.youtube_api_key

    @property
    def llm_available(self) -> bool:
        return bool(self.use_llm and self.anthropic_api_key)
