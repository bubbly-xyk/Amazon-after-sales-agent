"""护栏层：审计日志、限额校验、人工审批队列。

任何会对店铺产生外部影响的动作（改价、改广告、补货、回复买家）都必须经过这里：
高风险或超限的动作不直接执行，而是进入审批队列等待人确认。
"""

from .approval import ApprovalQueue
from .audit import AuditLog
from .limits import LimitGuard

__all__ = ["ApprovalQueue", "AuditLog", "LimitGuard"]
