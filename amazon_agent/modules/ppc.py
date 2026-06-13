"""PPC 广告优化模块：基于 ACOS / 转化表现给出竞价调整与否定词建议。

规则（可逐步换成更复杂的策略 / LLM 辅助）：
  - 有销售但 ACOS 高于目标 → 降低竞价，把 ACOS 拉回目标
  - ACOS 远低于目标且转化好 → 提高竞价争取更多曝光
  - 点击数足够多但零转化 → 加为否定词，止损
竞价调整幅度超过配置上限时自动进入审批。
"""

from __future__ import annotations

from ..integrations.base import AdsClient
from ..models import ActionType, AgentAction

# 触发"零转化止损"的最小点击数
_NO_CONVERSION_MIN_CLICKS = 40
# 提价/降价的步长
_BID_STEP = 0.20


class PpcModule:
    name = "ppc"

    def __init__(self, ads: AdsClient) -> None:
        self.ads = ads

    def plan(self) -> list[AgentAction]:
        actions: list[AgentAction] = []

        for camp in self.ads.list_campaigns():
            for kw in camp.keywords:
                # 1) 大量点击零转化 → 否定词
                if kw.sales == 0 and kw.clicks >= _NO_CONVERSION_MIN_CLICKS:
                    actions.append(AgentAction(
                        type=ActionType.ADD_NEGATIVE_KEYWORD,
                        summary=f"否定词: '{kw.text}' (活动 {camp.name})",
                        payload={"campaign_id": camp.campaign_id, "text": kw.text},
                        reasoning=(
                            f"{kw.clicks} 次点击花费 ${kw.spend:.2f} 但 0 转化，"
                            f"加为否定词止损。"
                        ),
                    ))
                    continue

                acos = kw.acos
                if acos is None:
                    continue

                # 2) ACOS 高于目标 → 降价
                if acos > camp.target_acos * 1.15:
                    new_bid = round(max(0.10, kw.bid * (1 - _BID_STEP)), 2)
                    actions.append(self._bid_action(
                        camp, kw, new_bid,
                        f"ACOS {acos:.0%} 高于目标 {camp.target_acos:.0%}，降低竞价控成本。"))

                # 3) ACOS 远低于目标且有转化 → 提价抢量
                elif acos < camp.target_acos * 0.7 and kw.orders > 0:
                    new_bid = round(kw.bid * (1 + _BID_STEP), 2)
                    actions.append(self._bid_action(
                        camp, kw, new_bid,
                        f"ACOS {acos:.0%} 远低于目标 {camp.target_acos:.0%} 且转化良好，"
                        f"提高竞价争取更多曝光。"))

        return actions

    @staticmethod
    def _bid_action(camp, kw, new_bid: float, reason: str) -> AgentAction:
        return AgentAction(
            type=ActionType.ADJUST_BID,
            summary=f"竞价 '{kw.text}': {kw.bid:.2f} -> {new_bid:.2f} (活动 {camp.name})",
            payload={"keyword_id": kw.keyword_id, "old_bid": kw.bid, "new_bid": new_bid},
            reasoning=reason,
        )
