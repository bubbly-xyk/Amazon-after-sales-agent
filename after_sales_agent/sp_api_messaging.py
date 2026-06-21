"""SP-API Messaging integration helpers.

Amazon's Messaging API is the approved API path for sending supported buyer
messages for an order. It does not replace the human compliance policy in
``autoreply.py``: this module only prepares and records the transport request.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .autoreply import AutoReplyPlan, SendMode

AMAZON_MESSAGING_DOC_URL = "https://developer-docs.amazon.com/sp-api/docs/messaging-api"
AMAZON_SEND_MESSAGE_DOC_URL = "https://developer-docs.amazon.com/sp-api/lang-zh_CN/docs/send-a-message"


@dataclass(frozen=True)
class MessagingAction:
    """A message action returned by getMessagingActionsForOrder."""

    title: str
    href: str
    supports_custom_text: bool


@dataclass(frozen=True)
class PreparedSPAPIRequest:
    """Request that an authenticated SP-API transport can execute."""

    method: str
    path: str
    query: dict[str, list[str]]
    body: dict[str, Any]
    doc_url: str = AMAZON_SEND_MESSAGE_DOC_URL


class SPAPIMessagingPlanner:
    """Convert an approved auto-reply plan into an SP-API Messaging request.

    This class is deliberately transport-neutral. Production code should execute
    the prepared request with an authenticated SP-API SDK/client that handles LWA
    authorization, AWS SigV4 signing, retries, and rate limits.
    """

    def __init__(self, marketplace_id: str) -> None:
        self.marketplace_id = marketplace_id

    def choose_action(self, actions: list[MessagingAction]) -> MessagingAction | None:
        """Pick the first action that supports custom text.

        Amazon decides which message types are available per order, so the real
        system should call getMessagingActionsForOrder first and pass those
        actions here instead of hardcoding one operation for every order.
        """

        for action in actions:
            if action.supports_custom_text:
                return action
        return None

    def prepare_send_request(
        self,
        plan: AutoReplyPlan,
        actions: list[MessagingAction],
    ) -> PreparedSPAPIRequest | None:
        """Prepare an SP-API send request when all gates and actions allow it."""

        if plan.mode != SendMode.AUTO_SEND or not plan.order_id:
            return None

        action = self.choose_action(actions)
        if not action:
            return None

        return PreparedSPAPIRequest(
            method="POST",
            path=action.href,
            query={"marketplaceIds": [self.marketplace_id]},
            body={"text": plan.draft_reply},
        )


def load_messaging_actions(path: Path) -> list[MessagingAction]:
    """Load a simplified getMessagingActionsForOrder action fixture.

    Accepted shape:
    ``[{"title": "...", "href": "/messaging/...", "supports_custom_text": true}]``.
    This keeps tests and dry-runs independent from real Amazon credentials.
    """

    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("Messaging actions fixture must be a JSON list")
    return [
        MessagingAction(
            title=str(item["title"]),
            href=str(item["href"]),
            supports_custom_text=bool(item.get("supports_custom_text", False)),
        )
        for item in payload
    ]
