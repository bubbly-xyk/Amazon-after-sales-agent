"""集成层抽象接口。

业务模块只依赖这些接口，不关心底层是 mock 还是真实 SP-API / Advertising API。
拿到开发者权限后只需实现 live 版本，业务代码无需改动。
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import (
    AdCampaign,
    CustomerMessage,
    Order,
    Product,
)


class StoreClient(ABC):
    """对应 Amazon SP-API：商品、库存、订单、买家消息。"""

    # ---- 读 ----
    @abstractmethod
    def list_products(self) -> list[Product]: ...

    @abstractmethod
    def list_orders(self, days: int = 30) -> list[Order]: ...

    @abstractmethod
    def list_unanswered_messages(self) -> list[CustomerMessage]: ...

    # ---- 写（会被护栏拦截）----
    @abstractmethod
    def send_message_reply(self, message_id: str, text: str) -> str:
        """回复买家消息 / 对 review 发起客服跟进。返回执行结果描述。"""

    @abstractmethod
    def create_restock_order(self, sku: str, qty: int) -> str:
        """创建 FBA 补货 / 调拨。返回执行结果描述。"""


class AdsClient(ABC):
    """对应 Amazon Advertising API：广告活动、关键词、竞价。"""

    @abstractmethod
    def list_campaigns(self) -> list[AdCampaign]: ...

    @abstractmethod
    def update_keyword_bid(self, keyword_id: str, new_bid: float) -> str: ...

    @abstractmethod
    def add_negative_keyword(self, campaign_id: str, text: str) -> str: ...
