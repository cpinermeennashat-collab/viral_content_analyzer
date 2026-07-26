"""Optional Claude enrichment. Nothing else in this package imports anthropic directly --
callers try build_client() and fall back to their rule-based path if it raises."""

from __future__ import annotations

DEFAULT_MODEL = "claude-sonnet-4-5-20250929"


class LLMUnavailableError(RuntimeError):
    pass


def build_client(api_key: str):
    try:
        import anthropic
    except ImportError as exc:
        raise LLMUnavailableError(
            "The 'anthropic' package isn't installed. Run: pip install anthropic"
        ) from exc
    return anthropic.Anthropic(api_key=api_key)
