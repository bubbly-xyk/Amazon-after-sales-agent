"""Input/output helpers for CSV and JSON support queues."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .models import AgentResponse, CustomerMessage

REQUIRED_FIELDS = {"message_id", "buyer_name", "marketplace", "subject", "body"}


def load_messages(path: Path) -> list[CustomerMessage]:
    """Load messages from a CSV or JSON file."""

    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(newline="", encoding="utf-8") as handle:
            return [_message_from_mapping(row) for row in csv.DictReader(handle)]
    if suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            payload = payload.get("messages", [])
        if not isinstance(payload, list):
            raise ValueError("JSON input must be a list or an object with a 'messages' list")
        return [_message_from_mapping(item) for item in payload]
    raise ValueError("Input file must be .csv or .json")


def write_responses(path: Path, responses: list[AgentResponse]) -> None:
    """Write agent responses as pretty JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)
    serializable = [asdict(response) for response in responses]
    path.write_text(json.dumps(serializable, ensure_ascii=False, indent=2), encoding="utf-8")


def _message_from_mapping(raw: dict[str, Any]) -> CustomerMessage:
    missing = [field for field in REQUIRED_FIELDS if not raw.get(field)]
    if missing:
        raise ValueError(f"Missing required message fields: {', '.join(sorted(missing))}")

    known = {
        "message_id",
        "buyer_name",
        "marketplace",
        "subject",
        "body",
        "order_id",
        "asin",
        "sku",
        "battery_model",
        "purchase_date",
    }
    extra = {key: value for key, value in raw.items() if key not in known}
    return CustomerMessage(
        message_id=str(raw["message_id"]),
        buyer_name=str(raw["buyer_name"]),
        marketplace=str(raw["marketplace"]),
        subject=str(raw["subject"]),
        body=str(raw["body"]),
        order_id=_optional_string(raw.get("order_id")),
        asin=_optional_string(raw.get("asin")),
        sku=_optional_string(raw.get("sku")),
        battery_model=_optional_string(raw.get("battery_model")),
        purchase_date=_optional_string(raw.get("purchase_date")),
        extra=extra,
    )


def _optional_string(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
