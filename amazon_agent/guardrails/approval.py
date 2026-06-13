"""人工审批队列：高风险动作在此排队，等待人批准后再执行。

演示用内存实现；生产可换成数据库 + 通知（邮件/Slack/微信）。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..models import AgentAction


@dataclass
class PendingApproval:
    id: int
    module: str
    action: AgentAction


@dataclass
class ApprovalQueue:
    _items: list[PendingApproval] = field(default_factory=list)
    _next_id: int = 1

    def submit(self, module: str, action: AgentAction) -> PendingApproval:
        item = PendingApproval(id=self._next_id, module=module, action=action)
        self._items.append(item)
        self._next_id += 1
        return item

    def pending(self) -> list[PendingApproval]:
        return list(self._items)

    def get(self, approval_id: int) -> PendingApproval | None:
        return next((i for i in self._items if i.id == approval_id), None)

    def resolve(self, approval_id: int) -> PendingApproval | None:
        """从队列移除并返回（批准或拒绝后调用）。"""
        item = self.get(approval_id)
        if item:
            self._items.remove(item)
        return item
