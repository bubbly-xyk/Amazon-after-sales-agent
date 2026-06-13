"""库存补货 + 数据报表模块。

库存：根据日均销量与到货周期估算可售天数，低于安全水位则建议补货。
报表：汇总销售额、订单量、广告花费/ACOS、库存与 Buy Box 状态，
      有 LLM 时附一段中文经营洞察。
"""

from __future__ import annotations

from ..integrations.base import AdsClient, StoreClient
from ..llm import LLMClient
from ..models import ActionType, AgentAction

# 低于"到货周期 + 安全天数"的库存就该补货
_SAFETY_DAYS = 14
# 目标补货后可覆盖的销售天数
_TARGET_COVER_DAYS = 60


class InventoryReportsModule:
    name = "inventory_reports"

    def __init__(self, store: StoreClient, ads: AdsClient, llm: LLMClient) -> None:
        self.store = store
        self.ads = ads
        self.llm = llm

    def plan(self) -> list[AgentAction]:
        actions: list[AgentAction] = []
        products = self.store.list_products()

        # ---- 补货建议 ----
        for p in products:
            if p.daily_sales <= 0:
                continue
            days_left = p.available_qty / p.daily_sales
            reorder_point = p.lead_time_days + _SAFETY_DAYS
            if days_left < reorder_point:
                qty = int(p.daily_sales * _TARGET_COVER_DAYS - p.available_qty)
                if qty <= 0:
                    continue
                actions.append(AgentAction(
                    type=ActionType.RESTOCK,
                    summary=f"补货 {p.sku} {qty} 件 ({p.title})",
                    payload={"sku": p.sku, "qty": qty},
                    reasoning=(
                        f"当前库存 {p.available_qty}，日均销量 {p.daily_sales:.1f}，"
                        f"仅够 {days_left:.0f} 天；到货周期 {p.lead_time_days} 天 + 安全 "
                        f"{_SAFETY_DAYS} 天 = 补货点 {reorder_point} 天，已触发。"
                    ),
                ))

        # ---- 数据报表 ----
        actions.append(self._build_report())
        return actions

    def _build_report(self) -> AgentAction:
        orders = self.store.list_orders(days=7)
        products = {p.sku: p for p in self.store.list_products()}
        campaigns = self.ads.list_campaigns()

        revenue = sum(o.amount for o in orders)
        order_count = len(orders)
        ad_spend = sum(kw.spend for c in campaigns for kw in c.keywords)
        ad_sales = sum(kw.sales for c in campaigns for kw in c.keywords)
        overall_acos = (ad_spend / ad_sales) if ad_sales else None

        lost_buybox = [p.sku for p in products.values() if not p.buy_box_won]

        report = {
            "window": "近7天(订单) / 近14天(广告)",
            "revenue": round(revenue, 2),
            "orders": order_count,
            "ad_spend": round(ad_spend, 2),
            "ad_sales": round(ad_sales, 2),
            "overall_acos": round(overall_acos, 3) if overall_acos else None,
            "lost_buy_box_skus": lost_buybox,
        }

        insight = self.llm.complete(
            "下面是亚马逊店铺的运营数据，请用 3-5 条中文要点给出经营洞察与下一步建议:\n"
            + str(report)
        )
        if insight:
            report["llm_insight"] = insight

        return AgentAction(
            type=ActionType.REPORT,
            summary="生成经营数据报表",
            payload=report,
            reasoning="汇总销售、广告、库存与 Buy Box 关键指标。",
        )
