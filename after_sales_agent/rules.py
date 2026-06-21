"""Rule-based triage for golf cart battery after-sales messages.

The rules are intentionally transparent so an operations manager can tune them
without retraining a model. Optional LLM drafting can be layered on top later,
but compliance-critical routing remains deterministic.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from .models import Classification, CustomerMessage, Intent, Priority


INTENT_KEYWORDS: dict[Intent, tuple[str, ...]] = {
    Intent.DELIVERY: (
        "tracking",
        "delivered",
        "delivery",
        "where is",
        "shipment",
        "carrier",
        "fedex",
        "ups",
        "usps",
        "lost package",
    ),
    Intent.COMPATIBILITY: (
        "compatible",
        "compatibility",
        "club car",
        "ezgo",
        "e-z-go",
        "yamaha",
        "48v",
        "36v",
        "72v",
        "golf cart",
        "fit",
    ),
    Intent.INSTALLATION: (
        "install",
        "installation",
        "wiring",
        "wire",
        "diagram",
        "mount",
        "connect",
        "terminal",
        "series",
        "parallel",
    ),
    Intent.CHARGING: (
        "charge",
        "charger",
        "charging",
        "won't charge",
        "not charging",
        "fully charged",
        "voltage",
        "red light",
        "green light",
    ),
    Intent.BMS_PROTECTION: (
        "bms",
        "shut off",
        "shutdown",
        "cut off",
        "protection",
        "reset",
        "wake up",
        "sleep mode",
        "over current",
    ),
    Intent.RANGE_PERFORMANCE: (
        "range",
        "runtime",
        "run time",
        "miles",
        "capacity",
        "ah",
        "performance",
        "doesn't last",
        "not last",
    ),
    Intent.DEFECTIVE: (
        "defective",
        "broken",
        "dead",
        "does not work",
        "doesn't work",
        "won't work",
        "faulty",
        "damaged",
        "smoke",
        "burning",
        "hot",
        "swollen",
    ),
    Intent.RETURN_REFUND: (
        "return",
        "refund",
        "replace",
        "replacement",
        "rma",
        "money back",
        "cancel",
    ),
    Intent.WARRANTY: (
        "warranty",
        "guarantee",
        "claim",
        "coverage",
    ),
    Intent.REVIEW_RISK: (
        "bad review",
        "negative review",
        "one star",
        "1 star",
        "complaint",
        "seller feedback",
    ),
}

SAFETY_KEYWORDS = (
    "smoke",
    "fire",
    "burning",
    "spark",
    "sparks",
    "melted",
    "swollen",
    "leaking",
    "overheat",
    "overheated",
    "hot to touch",
)

ESCALATION_KEYWORDS = (
    "attorney",
    "lawsuit",
    "injury",
    "dangerous",
    "report you",
    "amazon claim",
    "a-to-z",
    "a to z",
)


PRIORITY_BY_INTENT = {
    Intent.DEFECTIVE: Priority.HIGH,
    Intent.RETURN_REFUND: Priority.HIGH,
    Intent.REVIEW_RISK: Priority.HIGH,
    Intent.CHARGING: Priority.NORMAL,
    Intent.BMS_PROTECTION: Priority.NORMAL,
    Intent.INSTALLATION: Priority.NORMAL,
    Intent.WARRANTY: Priority.NORMAL,
    Intent.RANGE_PERFORMANCE: Priority.NORMAL,
    Intent.COMPATIBILITY: Priority.LOW,
    Intent.DELIVERY: Priority.LOW,
    Intent.OTHER: Priority.NORMAL,
}


def normalize(text: str) -> str:
    """Normalize text for keyword matching."""

    return re.sub(r"\s+", " ", text.lower()).strip()


def find_signals(text: str, keywords: Iterable[str]) -> tuple[str, ...]:
    """Return keywords present in normalized text."""

    return tuple(keyword for keyword in keywords if keyword in text)


def classify(message: CustomerMessage) -> Classification:
    """Classify a customer message into operational intent and priority."""

    text = normalize(" ".join([message.subject, message.body, message.sku or "", message.battery_model or ""]))
    scored: list[tuple[int, Intent, tuple[str, ...]]] = []

    for intent, keywords in INTENT_KEYWORDS.items():
        signals = find_signals(text, keywords)
        if signals:
            scored.append((len(signals), intent, signals))

    if scored:
        scored.sort(key=lambda item: item[0], reverse=True)
        score, intent, signals = scored[0]
        confidence = min(0.98, 0.48 + score * 0.16)
    else:
        intent = Intent.OTHER
        signals = ()
        confidence = 0.35

    safety_flags = find_signals(text, SAFETY_KEYWORDS)
    escalation_flags = find_signals(text, ESCALATION_KEYWORDS)
    priority = PRIORITY_BY_INTENT[intent]

    if safety_flags:
        priority = Priority.URGENT
    elif escalation_flags:
        priority = Priority.HIGH
    elif Intent.REVIEW_RISK in [entry[1] for entry in scored]:
        priority = Priority.HIGH

    needs_human_review = priority in {Priority.URGENT, Priority.HIGH} or confidence < 0.5

    return Classification(
        intent=intent,
        priority=priority,
        confidence=round(confidence, 2),
        matched_signals=signals + escalation_flags,
        needs_human_review=needs_human_review,
        safety_flags=safety_flags,
    )
