"""真实 Amazon SP-API 客户端骨架。

拿到开发者权限后在此实现。鉴权流程（LWA）：
  1. 在卖家中心 / 开发者中心注册应用，拿到 LWA client_id / client_secret
  2. 卖家授权后得到 refresh_token
  3. 用 refresh_token 向 https://api.amazon.com/auth/o2/token 换取 access_token
  4. 访问受限信息（买家 PII）还需调用 createRestrictedDataToken 拿 RDT

关键端点：
  - Orders v0:            GET /orders/v0/orders
  - FBA Inventory:        GET /fba/inventory/v1/summaries
  - Catalog/Listings:     /catalog/2022-04-01 , /listings/2021-08-01
  - Messaging:            /messaging/v1/orders/{orderId}/messages
  - Solicitations(索评):  /solicitations/v1/orders/{orderId}/solicitations
  - Reports:              /reports/2021-06-30

注意：SP-API 有令牌桶限流，需做退避重试 + 队列。
"""

from __future__ import annotations

from ..config import Settings
from ..models import CustomerMessage, Order, Product
from .base import StoreClient

_TOKEN_URL = "https://api.amazon.com/auth/o2/token"


class SpApiClient(StoreClient):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._access_token: str | None = None

    def _ensure_token(self) -> str:
        """用 refresh_token 换 access_token（带缓存与过期处理）。"""
        raise NotImplementedError(
            "SP-API 接入未实现。请先完成开发者注册与店铺授权，"
            "然后在此用 httpx 调用 LWA token 端点并实现各业务端点。"
        )

    def list_products(self) -> list[Product]:
        raise NotImplementedError("TODO: 调用 FBA Inventory + Catalog 端点组装 Product")

    def list_orders(self, days: int = 30) -> list[Order]:
        raise NotImplementedError("TODO: 调用 Orders v0 GET /orders/v0/orders")

    def list_unanswered_messages(self) -> list[CustomerMessage]:
        raise NotImplementedError("TODO: 调用 Messaging + 订阅通知，聚合待回复消息")

    def send_message_reply(self, message_id: str, text: str) -> str:
        raise NotImplementedError("TODO: 调用 Messaging POST messages")

    def create_restock_order(self, sku: str, qty: int) -> str:
        raise NotImplementedError("TODO: 通过 Fulfillment Inbound / 调拨流程补货")
