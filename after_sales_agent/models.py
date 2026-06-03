"""Domain models for Amazon after-sales message handling."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Intent(str, Enum):
    """Supported after-sales message intents."""

    DELIVERY = "delivery_or_tracking"
    COMPATIBILITY = "compatibility"
    INSTALLATION = "installation_guidance"
    CHARGING = "charging_or_charger_issue"
    BMS_PROTECTION = "bms_protection_or_shutdown"
    RANGE_PERFORMANCE = "range_or_runtime"
    DEFECTIVE = "possible_defect"
    RETURN_REFUND = "return_or_refund"
    WARRANTY = "warranty"
    REVIEW_RISK = "negative_review_risk"
    OTHER = "other"


class Priority(str, Enum):
    """Operational priority for the next morning support queue."""

    URGENT = "urgent"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


@dataclass(frozen=True)
class CustomerMessage:
    """Raw customer message pulled from Amazon buyer-seller messaging or CSV export."""

    message_id: str
    buyer_name: str
    marketplace: str
    subject: str
    body: str
    order_id: str | None = None
    asin: str | None = None
    sku: str | None = None
    battery_model: str | None = None
    purchase_date: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Classification:
    """Agent classification result."""

    intent: Intent
    priority: Priority
    confidence: float
    matched_signals: tuple[str, ...]
    needs_human_review: bool
    safety_flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class AgentResponse:
    """Draft and operations metadata produced for one message."""

    message_id: str
    classification: Classification
    draft_reply: str
    internal_note: str
    recommended_actions: tuple[str, ...]
    missing_information: tuple[str, ...]
