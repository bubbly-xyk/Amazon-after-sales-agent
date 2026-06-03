"""Auto-reply policy for real Amazon Seller Central integration.

This module separates *whether a draft is safe to send automatically* from *how
it is sent*. The actual transport can be SP-API Messaging, a helpdesk connector,
or an internal browser/RPA tool, but every transport should honor this policy.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .models import AgentResponse, CustomerMessage, Intent, Priority


class SendMode(str, Enum):
    """Decision for a generated reply."""

    AUTO_SEND = "auto_send"
    HUMAN_REVIEW = "human_review"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class AutoReplySettings:
    """Configuration for safe automatic replies.

    The defaults are intentionally conservative for a battery product: only low
    and normal priority messages can be sent automatically, urgent/high cases
    remain in the morning review queue, and an Amazon order ID is required.
    """

    enabled: bool = False
    min_confidence: float = 0.7
    require_order_id: bool = True
    allowed_priorities: tuple[Priority, ...] = (Priority.LOW, Priority.NORMAL)
    blocked_intents: tuple[Intent, ...] = (
        Intent.DEFECTIVE,
        Intent.RETURN_REFUND,
        Intent.REVIEW_RISK,
    )


@dataclass(frozen=True)
class AutoReplyPlan:
    """Send/readiness plan for one customer reply."""

    message_id: str
    order_id: str | None
    mode: SendMode
    reason: str
    draft_reply: str
    marketplace_id: str
    recommended_transport: str


def build_auto_reply_plan(
    message: CustomerMessage,
    response: AgentResponse,
    settings: AutoReplySettings,
    marketplace_id: str,
) -> AutoReplyPlan:
    """Decide whether a response may be sent automatically in Seller Central."""

    checks = [
        _check_enabled(settings),
        _check_order_id(message, settings),
        _check_priority(response, settings),
        _check_intent(response, settings),
        _check_confidence(response, settings),
        _check_safety(response),
        _check_human_review_flag(response),
    ]
    failures = [check for check in checks if check]

    if failures:
        mode = SendMode.HUMAN_REVIEW
        reason = "; ".join(failures)
    else:
        mode = SendMode.AUTO_SEND
        reason = "All auto-reply gates passed."

    if not message.order_id and settings.require_order_id:
        mode = SendMode.BLOCKED

    return AutoReplyPlan(
        message_id=message.message_id,
        order_id=message.order_id,
        mode=mode,
        reason=reason,
        draft_reply=response.draft_reply,
        marketplace_id=marketplace_id,
        recommended_transport=(
            "SP-API Messaging when an eligible message action is available; "
            "otherwise helpdesk/Seller Central manual review."
        ),
    )


def _check_enabled(settings: AutoReplySettings) -> str | None:
    if not settings.enabled:
        return "auto-send disabled; generated draft only"
    return None


def _check_order_id(message: CustomerMessage, settings: AutoReplySettings) -> str | None:
    if settings.require_order_id and not message.order_id:
        return "missing Amazon order ID"
    return None


def _check_priority(response: AgentResponse, settings: AutoReplySettings) -> str | None:
    priority = response.classification.priority
    if priority not in settings.allowed_priorities:
        return f"priority {priority.value} requires human review"
    return None


def _check_intent(response: AgentResponse, settings: AutoReplySettings) -> str | None:
    intent = response.classification.intent
    if intent in settings.blocked_intents:
        return f"intent {intent.value} is blocked from auto-send"
    return None


def _check_confidence(response: AgentResponse, settings: AutoReplySettings) -> str | None:
    confidence = response.classification.confidence
    if confidence < settings.min_confidence:
        return f"confidence {confidence} is below {settings.min_confidence}"
    return None


def _check_safety(response: AgentResponse) -> str | None:
    if response.classification.safety_flags:
        return "safety flags detected"
    return None


def _check_human_review_flag(response: AgentResponse) -> str | None:
    if response.classification.needs_human_review:
        return "classifier marked case for human review"
    return None
