"""Command-line interface for processing the daily after-sales queue."""

from __future__ import annotations

import argparse
from pathlib import Path

from .agent import AfterSalesAgent
from .io import load_messages, write_responses


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Draft Amazon US after-sales replies for golf cart battery support messages."
    )
    parser.add_argument("input", type=Path, help="CSV or JSON file containing customer messages")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("data/agent_responses.json"),
        help="Output JSON path for draft replies and internal actions",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    messages = load_messages(args.input)
    agent = AfterSalesAgent()
    responses = [agent.handle(message) for message in messages]
    write_responses(args.output, responses)
    print(f"Processed {len(responses)} messages. Output: {args.output}")


if __name__ == "__main__":
    main()
