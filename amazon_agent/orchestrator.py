"""编排器：协调各模块产出动作 → 过护栏 → 自动执行或进审批队列 → 写审计。

这是 Agent 的"指挥中枢"。一次 run_cycle() 相当于运营做了一轮巡检+处置。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import Settings, get_settings
from .guardrails import ApprovalQueue, AuditLog, LimitGuard
from .integrations import get_clients
from .integrations.base import AdsClient, StoreClient
from .llm import LLMClient
from .models import ActionType, AgentAction
from .modules import CustomerServiceModule, InventoryReportsModule, PpcModule


@dataclass
class CycleResult:
    executed: list[AgentAction] = field(default_factory=list)
    queued: list[AgentAction] = field(default_factory=list)
    reports: list[AgentAction] = field(default_factory=list)


class Orchestrator:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.store: StoreClient
        self.ads: AdsClient
        self.store, self.ads = get_clients(self.settings)
        self.llm = LLMClient(self.settings)

        self.audit = AuditLog()
        self.approvals = ApprovalQueue()
        self.limits = LimitGuard(self.settings)

        self.cs = CustomerServiceModule(self.store, self.llm)
        self.ppc = PpcModule(self.ads)
        self.inv = InventoryReportsModule(self.store, self.ads, self.llm)

    # ------------------------------------------------------------------ #
    # 跑一轮：可指定模块，默认全部
    # ------------------------------------------------------------------ #
    def run_cycle(self, modules: list[str] | None = None) -> CycleResult:
        result = CycleResult()
        plan: list[tuple[str, AgentAction]] = []

        run = set(modules) if modules else {"customer_service", "ppc", "inventory_reports"}
        if "customer_service" in run:
            plan += [(self.cs.name, a) for a in self.cs.plan()]
        if "ppc" in run:
            plan += [(self.ppc.name, a) for a in self.ppc.plan()]
        if "inventory_reports" in run:
            plan += [(self.inv.name, a) for a in self.inv.plan()]

        for module, action in plan:
            self.limits.evaluate(action)

            if action.type == ActionType.REPORT:
                action.executed = True
                result.reports.append(action)
                self.audit.record(module, action, "executed", "报表已生成")
                continue

            if action.requires_approval:
                self.approvals.submit(module, action)
                result.queued.append(action)
                self.audit.record(module, action, "queued_for_approval")
            else:
                self._execute(module, action)
                result.executed.append(action)

        return result

    # ------------------------------------------------------------------ #
    # 执行单个动作（落到对应 API）
    # ------------------------------------------------------------------ #
    def _execute(self, module: str, action: AgentAction) -> None:
        p = action.payload
        try:
            if action.type == ActionType.REPLY_MESSAGE:
                out = self.store.send_message_reply(p["message_id"], p["text"])
            elif action.type == ActionType.ADJUST_BID:
                out = self.ads.update_keyword_bid(p["keyword_id"], p["new_bid"])
            elif action.type == ActionType.ADD_NEGATIVE_KEYWORD:
                out = self.ads.add_negative_keyword(p["campaign_id"], p["text"])
            elif action.type == ActionType.RESTOCK:
                out = self.store.create_restock_order(p["sku"], p["qty"])
            else:
                out = "未知动作类型，跳过"
            action.executed = True
            action.result = out
            self.audit.record(module, action, "executed", out)
        except Exception as exc:  # 执行失败不应中断整轮
            action.result = f"执行失败: {exc}"
            self.audit.record(module, action, "failed", str(exc))

    # ------------------------------------------------------------------ #
    # 人工批准 / 拒绝队列中的动作
    # ------------------------------------------------------------------ #
    def approve(self, approval_id: int) -> str:
        item = self.approvals.resolve(approval_id)
        if not item:
            return f"未找到审批项 {approval_id}"
        self._execute(item.module, item.action)
        return item.action.result or "已执行"

    def reject(self, approval_id: int, reason: str = "") -> str:
        item = self.approvals.resolve(approval_id)
        if not item:
            return f"未找到审批项 {approval_id}"
        self.audit.record(item.module, item.action, "rejected", reason)
        return f"已拒绝审批项 {approval_id}"
