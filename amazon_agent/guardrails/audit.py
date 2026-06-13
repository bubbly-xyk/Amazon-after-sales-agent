"""审计日志：记录 Agent 做过/想做的每一个动作，可回答"昨天为什么改了这个竞价"。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from ..models import AgentAction


@dataclass
class AuditEntry:
    timestamp: datetime
    module: str
    action_type: str
    summary: str
    risk: str
    reasoning: str
    outcome: str          # executed / queued_for_approval / skipped / failed
    detail: str = ""


@dataclass
class AuditLog:
    entries: list[AuditEntry] = field(default_factory=list)

    def record(self, module: str, action: AgentAction, outcome: str, detail: str = "") -> None:
        self.entries.append(AuditEntry(
            timestamp=datetime.utcnow(),
            module=module,
            action_type=action.type.value,
            summary=action.summary,
            risk=action.risk.value,
            reasoning=action.reasoning,
            outcome=outcome,
            detail=detail,
        ))

    def recent(self, n: int = 50) -> list[AuditEntry]:
        return self.entries[-n:]
