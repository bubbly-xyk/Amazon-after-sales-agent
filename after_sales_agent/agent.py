"""Core after-sales agent orchestration."""

from __future__ import annotations

from .models import AgentResponse, CustomerMessage
from .rules import classify
from .templates import actions_for, missing_information, render_reply


class AfterSalesAgent:
    """Draft replies and work instructions for Amazon after-sales messages."""

    def handle(self, message: CustomerMessage) -> AgentResponse:
        """Process one customer message."""

        classification = classify(message)
        draft = render_reply(message, classification)
        missing = missing_information(classification.intent, message)
        actions = actions_for(classification.priority)
        note = (
            f"Intent={classification.intent.value}; priority={classification.priority.value}; "
            f"confidence={classification.confidence}; signals={', '.join(classification.matched_signals) or 'none'}."
        )
        if classification.safety_flags:
            note += " Safety flags detected: " + ", ".join(classification.safety_flags) + "."
        if classification.needs_human_review:
            note += " Human review required before sending."

        return AgentResponse(
            message_id=message.message_id,
            classification=classification,
            draft_reply=draft,
            internal_note=note,
            recommended_actions=actions,
            missing_information=missing,
        )
