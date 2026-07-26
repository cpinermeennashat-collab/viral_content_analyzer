"""Command-line entrypoint: python -m youtube_research.cli --channel @SomeChannel

Examples:
    export YOUTUBE_API_KEY=...
    python -m youtube_research.cli --channel https://www.youtube.com/@MagnatesMedia

    # No API key / no network required -- runs the full pipeline against the
    # bundled synthetic fixture so you can see the report shape immediately:
    python -m youtube_research.cli --offline
"""

from __future__ import annotations

import argparse
import os
import re
import sys

from . import llm
from .config import ConfigError, Settings
from .pipeline import run_pipeline, run_pipeline_offline
from .report import write_reports

DEFAULT_FIXTURE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "tests", "fixtures", "sample_channel.json",
)


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "channel"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI YouTube channel research system")
    parser.add_argument("--channel", help="Channel URL, @handle, bare name, or channel ID")
    parser.add_argument(
        "--offline", action="store_true",
        help="Skip live API calls entirely and run the pipeline against the bundled synthetic demo fixture",
    )
    parser.add_argument("--top-n", type=int, default=100, help="How many top-by-views videos to deep-analyze (default: 100)")
    parser.add_argument("--max-index", type=int, default=None, help="Cap on how many uploads to index before ranking (default: all)")
    parser.add_argument("--ideas", type=int, default=100, help="How many new video ideas to generate (default: 100)")
    parser.add_argument("--output-dir", default=None, help="Where to write report.md and data.json")
    parser.add_argument("--use-llm", action="store_true", help="Use Claude (requires ANTHROPIC_API_KEY) to generate ideas instead of the rule-based fallback")
    parser.add_argument("--llm-model", default=llm.DEFAULT_MODEL, help="Claude model to use with --use-llm")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    settings = Settings.load(use_llm=args.use_llm)

    llm_client = None
    if settings.llm_available:
        try:
            llm_client = llm.build_client(settings.anthropic_api_key)
        except llm.LLMUnavailableError as exc:
            print(f"warning: {exc}; falling back to rule-based ideation", file=sys.stderr)

    try:
        if args.offline:
            fixture_path = args.channel or DEFAULT_FIXTURE
            bundle = run_pipeline_offline(
                fixture_path, n_ideas=args.ideas, llm_client=llm_client, llm_model=args.llm_model
            )
            output_dir = args.output_dir or os.path.join("reports", "offline_demo")
        else:
            if not args.channel:
                parser.error("--channel is required unless --offline is set")
            api_key = settings.require_youtube_key()
            bundle = run_pipeline(
                args.channel,
                api_key,
                top_n=args.top_n,
                max_index=args.max_index,
                n_ideas=args.ideas,
                llm_client=llm_client,
                llm_model=args.llm_model,
            )
            output_dir = args.output_dir or os.path.join("reports", _slugify(bundle.channel_title))
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    md_path, json_path = write_reports(bundle, output_dir)
    print(f"\nAnalyzed {len(bundle.videos)} videos for '{bundle.channel_title}'.")
    print(f"Report:   {md_path}")
    print(f"JSON data: {json_path}")
    print(f"Ideas generated via: {bundle.ideas_source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
