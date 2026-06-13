"""Mock 实现：内置一套贴近真实场景的模拟数据，无需任何亚马逊授权即可运行。

写操作只在内存里标记/打印，方便端到端演示闭环。
"""

from __future__ import annotations

from datetime import datetime, timedelta

from ..models import (
    AdCampaign,
    AdKeyword,
    CustomerMessage,
    MessageKind,
    Order,
    Product,
)
from .base import AdsClient, StoreClient

_NOW = datetime(2026, 6, 13, 8, 0, 0)


def _sample_products() -> list[Product]:
    return [
        # 库存健康
        Product("SKU-COFFEE-01", "B00COFFEE01", "不锈钢手冲咖啡壶 600ml",
                price=29.99, available_qty=420, daily_sales=12.0, buy_box_won=True),
        # 库存吃紧：420 -> 这个只够卖几天，应触发补货
        Product("SKU-MUG-02", "B00MUG0002", "双层隔热玻璃咖啡杯 350ml 2只装",
                price=18.50, available_qty=46, daily_sales=9.5, buy_box_won=True),
        # 丢失 Buy Box
        Product("SKU-GRIND-03", "B00GRIND03", "手摇咖啡磨豆机 便携式",
                price=42.00, available_qty=180, daily_sales=5.0, buy_box_won=False),
        # 滞销 + 库存高
        Product("SKU-FILTER-04", "B00FILTER4", "V60 滤纸 100片装",
                price=8.99, available_qty=900, daily_sales=1.2, buy_box_won=True),
    ]


def _sample_orders() -> list[Order]:
    orders: list[Order] = []
    skus = ["SKU-COFFEE-01", "SKU-MUG-02", "SKU-GRIND-03", "SKU-FILTER-04"]
    prices = {"SKU-COFFEE-01": 29.99, "SKU-MUG-02": 18.50,
              "SKU-GRIND-03": 42.00, "SKU-FILTER-04": 8.99}
    daily = {"SKU-COFFEE-01": 12, "SKU-MUG-02": 9, "SKU-GRIND-03": 5, "SKU-FILTER-04": 1}
    oid = 1000
    for d in range(30):
        day = _NOW - timedelta(days=d)
        for sku in skus:
            for _ in range(daily[sku]):
                oid += 1
                orders.append(Order(
                    order_id=f"112-{oid:07d}",
                    sku=sku,
                    qty=1,
                    amount=prices[sku],
                    status="Shipped" if d > 1 else "Pending",
                    purchase_date=day,
                ))
    return orders


def _sample_messages() -> list[CustomerMessage]:
    return [
        CustomerMessage(
            message_id="MSG-1001", kind=MessageKind.BUYER_MESSAGE, sku="SKU-COFFEE-01",
            buyer_name="John D.", order_id="112-0001001",
            content="Hi, my coffee pot arrived with a dent on the lid. Can I get a replacement?",
            created_at=_NOW - timedelta(hours=3),
        ),
        CustomerMessage(
            message_id="MSG-1002", kind=MessageKind.BUYER_MESSAGE, sku="SKU-MUG-02",
            buyer_name="Sarah L.",
            content="Does this mug set work in the dishwasher and microwave?",
            created_at=_NOW - timedelta(hours=5),
        ),
        CustomerMessage(
            message_id="REV-2001", kind=MessageKind.REVIEW, sku="SKU-GRIND-03",
            buyer_name="Mike R.", rating=2,
            content="The grinder handle feels loose and squeaks. Disappointed for the price.",
            created_at=_NOW - timedelta(hours=10),
        ),
        CustomerMessage(
            message_id="REV-2002", kind=MessageKind.REVIEW, sku="SKU-COFFEE-01",
            buyer_name="Emma W.", rating=5,
            content="Perfect pour and great build quality. Highly recommend!",
            created_at=_NOW - timedelta(hours=12),
        ),
    ]


def _sample_campaigns() -> list[AdCampaign]:
    return [
        AdCampaign(
            campaign_id="CMP-COFFEE", name="SP - 咖啡壶 - 自动", daily_budget=50.0,
            target_acos=0.30,
            keywords=[
                # 高 ACOS、烧钱：应降价
                AdKeyword("KW-1", "CMP-COFFEE", "pour over kettle", "broad",
                          bid=1.20, impressions=8000, clicks=240, spend=288.0,
                          sales=420.0, orders=14),
                # 表现极好、ACOS 低：应提价抢更多曝光
                AdKeyword("KW-2", "CMP-COFFEE", "gooseneck coffee kettle", "exact",
                          bid=0.85, impressions=5200, clicks=190, spend=161.5,
                          sales=900.0, orders=30),
                # 大量点击零转化：应作为否定词
                AdKeyword("KW-3", "CMP-COFFEE", "electric kettle", "broad",
                          bid=0.95, impressions=6000, clicks=130, spend=123.5,
                          sales=0.0, orders=0),
            ],
        ),
        AdCampaign(
            campaign_id="CMP-GRIND", name="SP - 磨豆机 - 手动", daily_budget=30.0,
            target_acos=0.25,
            keywords=[
                AdKeyword("KW-4", "CMP-GRIND", "manual coffee grinder", "phrase",
                          bid=0.70, impressions=3000, clicks=90, spend=63.0,
                          sales=210.0, orders=5),
            ],
        ),
    ]


class MockStoreClient(StoreClient):
    def __init__(self) -> None:
        self._products = _sample_products()
        self._orders = _sample_orders()
        self._messages = _sample_messages()

    def list_products(self) -> list[Product]:
        return list(self._products)

    def list_orders(self, days: int = 30) -> list[Order]:
        cutoff = _NOW - timedelta(days=days)
        return [o for o in self._orders if o.purchase_date >= cutoff]

    def list_unanswered_messages(self) -> list[CustomerMessage]:
        return [m for m in self._messages if not m.answered]

    def send_message_reply(self, message_id: str, text: str) -> str:
        for m in self._messages:
            if m.message_id == message_id:
                m.answered = True
        return f"[mock] 已向 {message_id} 发送回复（{len(text)} 字）"

    def create_restock_order(self, sku: str, qty: int) -> str:
        return f"[mock] 已为 {sku} 创建补货单 {qty} 件"


class MockAdsClient(AdsClient):
    def __init__(self) -> None:
        self._campaigns = _sample_campaigns()

    def list_campaigns(self) -> list[AdCampaign]:
        return list(self._campaigns)

    def update_keyword_bid(self, keyword_id: str, new_bid: float) -> str:
        for c in self._campaigns:
            for kw in c.keywords:
                if kw.keyword_id == keyword_id:
                    old = kw.bid
                    kw.bid = new_bid
                    return f"[mock] 关键词 {kw.text} 竞价 {old:.2f} -> {new_bid:.2f}"
        return f"[mock] 未找到关键词 {keyword_id}"

    def add_negative_keyword(self, campaign_id: str, text: str) -> str:
        return f"[mock] 已在活动 {campaign_id} 添加否定词 '{text}'"
