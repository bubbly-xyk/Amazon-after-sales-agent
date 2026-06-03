"""Command-line interface for processing the daily after-sales queue."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .agent import AfterSalesAgent
from .autoreply import AutoReplySettings, build_auto_reply_plan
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
    parser.add_argument(
        "--auto-send",
        action="store_true",
        help="Enable conservative auto-send decisions for safe low/normal cases",
    )
    parser.add_argument(
        "--marketplace-id",
        default="ATVPDKIKX0DER",
        help="Amazon marketplace ID; default is Amazon.com / US",
    )
    parser.add_argument(
        "--send-plan-output",
        type=Path,
        help="Optional JSON path for Seller Central/SP-API auto-reply send plans",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    messages = load_messages(args.input)
    agent = AfterSalesAgent()
    responses = [agent.handle(message) for message in messages]
    write_responses(args.output, responses)

    if args.send_plan_output:
        settings = AutoReplySettings(enabled=args.auto_send)
        plans = [
            build_auto_reply_plan(message, response, settings, args.marketplace_id)
            for message, response in zip(messages, responses, strict=True)
        ]
        args.send_plan_output.parent.mkdir(parents=True, exist_ok=True)
        args.send_plan_output.write_text(
            json.dumps([asdict(plan) for plan in plans], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    print(f"Processed {len(responses)} messages. Output: {args.output}")


if __name__ == "__main__":
    main()
