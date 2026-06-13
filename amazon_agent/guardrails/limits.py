"""限额校验：根据配置阈值判断一个动作能否自动执行，否则标记为需审批。

这是防止 Agent "烧钱/乱定价"的硬性安全阀，独立于 LLM 的判断。
"""

from __future__ import annotations

from ..config import Settings
from ..models import ActionType, AgentAction, RiskLevel


class LimitGuard:
    def __init__(self, settings: Settings) -> None:
        self.s = settings

    def evaluate(self, action: AgentAction) -> AgentAction:
        """就地评估并设置 action.risk / requires_approval，返回同一对象。"""
        p = action.payload

        if action.type == ActionType.ADJUST_BID:
            old = p.get("old_bid", 0) or 0
            new = p.get("new_bid", 0) or 0
            change = abs(new - old) / old if old else 1.0
            if change > self.s.max_bid_change_pct:
                action.risk = RiskLevel.HIGH
                action.requires_approval = True
            else:
                action.risk = RiskLevel.LOW

        elif action.type == ActionType.REPLY_MESSAGE:
            risk_score = p.get("risk_score", 0.0)
            if risk_score >= self.s.cs_auto_reply_risk_threshold:
                action.risk = RiskLevel.MEDIUM
                action.requires_approval = True
            else:
                action.risk = RiskLevel.LOW

        elif action.type == ActionType.RESTOCK:
            # 补货下单是花钱动作：默认进审批，量小可放宽
            qty = p.get("qty", 0)
            if qty > 0:
                action.risk = RiskLevel.MEDIUM
                action.requires_approval = True

        elif action.type == ActionType.ADD_NEGATIVE_KEYWORD:
            # 否定词风险低，可自动执行
            action.risk = RiskLevel.LOW

        elif action.type == ActionType.REPORT:
            action.risk = RiskLevel.LOW

        return action
