"""客服模块：读取未回复的买家消息/评价，用 Claude 起草回复并给出风险分。

低风险回复可自动发送，敏感消息（退款/破损/差评等）进人工审批。
"""

from __future__ import annotations

from ..integrations.base import StoreClient
from ..llm import LLMClient
from ..models import ActionType, AgentAction


class CustomerServiceModule:
    name = "customer_service"

    def __init__(self, store: StoreClient, llm: LLMClient) -> None:
        self.store = store
        self.llm = llm

    def plan(self) -> list[AgentAction]:
        actions: list[AgentAction] = []
        products = {p.sku: p for p in self.store.list_products()}

        for msg in self.store.list_unanswered_messages():
            title = products[msg.sku].title if msg.sku in products else msg.sku
            draft = self.llm.draft_reply(
                kind=msg.kind.value,
                product_title=title,
                rating=msg.rating,
                buyer_name=msg.buyer_name,
                content=msg.content,
            )
            actions.append(AgentAction(
                type=ActionType.REPLY_MESSAGE,
                summary=f"回复 {msg.kind.value} [{msg.message_id}] 来自 {msg.buyer_name}",
                payload={
                    "message_id": msg.message_id,
                    "text": draft["reply"],
                    "risk_score": draft["risk_score"],
                },
                reasoning=draft["reasoning"],
            ))
        return actions
