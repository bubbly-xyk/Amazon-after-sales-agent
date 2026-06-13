"""领域模型。用 dataclass 表达店铺运营涉及的核心实体，与具体数据源解耦。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


# --------------------------------------------------------------------------- #
# 商品 / 库存
# --------------------------------------------------------------------------- #
@dataclass
class Product:
    sku: str
    asin: str
    title: str
    price: float
    currency: str = "USD"
    # 当前可售库存
    available_qty: int = 0
    # 过去 7 天日均销量，用于补货测算
    daily_sales: float = 0.0
    # 补货到货周期（天）
    lead_time_days: int = 30
    buy_box_won: bool = True


# --------------------------------------------------------------------------- #
# 订单
# --------------------------------------------------------------------------- #
@dataclass
class Order:
    order_id: str
    sku: str
    qty: int
    amount: float
    status: str          # Pending / Shipped / Delivered / ...
    purchase_date: datetime


# --------------------------------------------------------------------------- #
# 买家消息 / Review（客服模块）
# --------------------------------------------------------------------------- #
class MessageKind(str, Enum):
    BUYER_MESSAGE = "buyer_message"   # 站内信
    REVIEW = "review"                 # 商品评价


@dataclass
class CustomerMessage:
    message_id: str
    kind: MessageKind
    sku: str
    buyer_name: str
    content: str
    created_at: datetime
    rating: Optional[int] = None      # review 才有，1-5
    order_id: Optional[str] = None
    answered: bool = False


# --------------------------------------------------------------------------- #
# 广告（PPC 模块）
# --------------------------------------------------------------------------- #
@dataclass
class AdKeyword:
    keyword_id: str
    campaign_id: str
    text: str
    match_type: str          # exact / phrase / broad
    bid: float
    # 近 14 天表现
    impressions: int = 0
    clicks: int = 0
    spend: float = 0.0
    sales: float = 0.0
    orders: int = 0

    @property
    def acos(self) -> Optional[float]:
        """广告投入产出比 = 花费 / 销售额。无销售时为 None。"""
        return self.spend / self.sales if self.sales > 0 else None

    @property
    def ctr(self) -> Optional[float]:
        return self.clicks / self.impressions if self.impressions > 0 else None

    @property
    def cvr(self) -> Optional[float]:
        return self.orders / self.clicks if self.clicks > 0 else None


@dataclass
class AdCampaign:
    campaign_id: str
    name: str
    daily_budget: float
    target_acos: float = 0.30   # 目标 ACOS
    keywords: list[AdKeyword] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Agent 产出的动作 / 决策
# --------------------------------------------------------------------------- #
class ActionType(str, Enum):
    REPLY_MESSAGE = "reply_message"
    ADJUST_BID = "adjust_bid"
    ADD_NEGATIVE_KEYWORD = "add_negative_keyword"
    RESTOCK = "restock"
    REPORT = "report"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class AgentAction:
    """Agent 决定要做的一件事。低风险自动执行，高风险进审批队列。"""

    type: ActionType
    summary: str                       # 人类可读的说明
    payload: dict                      # 执行所需参数
    risk: RiskLevel = RiskLevel.LOW
    reasoning: str = ""                # Claude / 规则给出的理由
    requires_approval: bool = False
    # 执行后回填
    executed: bool = False
    result: str = ""
