"""FastAPI 服务：对话/仪表盘的后端接口。

  POST /run                 跑一轮（可指定模块），返回执行/排队/报表
  GET  /approvals           查看待人工审批的动作
  POST /approvals/{id}/approve   批准并执行
  POST /approvals/{id}/reject    拒绝
  GET  /audit               审计日志
  GET  /dashboard           汇总当前店铺关键指标

启动：uvicorn amazon_agent.api:app --reload
"""

from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI
from pydantic import BaseModel

from .orchestrator import Orchestrator

app = FastAPI(title="Amazon 店铺自动运营 Agent", version="0.1.0")
orch = Orchestrator()


class RunRequest(BaseModel):
    modules: list[str] | None = None


def _action_view(a) -> dict:
    return {
        "type": a.type.value,
        "summary": a.summary,
        "risk": a.risk.value,
        "reasoning": a.reasoning,
        "requires_approval": a.requires_approval,
        "executed": a.executed,
        "result": a.result,
        "payload": a.payload,
    }


@app.post("/run")
def run(req: RunRequest) -> dict:
    res = orch.run_cycle(req.modules)
    return {
        "executed": [_action_view(a) for a in res.executed],
        "queued": [_action_view(a) for a in res.queued],
        "reports": [a.payload for a in res.reports],
    }


@app.get("/approvals")
def approvals() -> list[dict]:
    return [{"id": i.id, "module": i.module, **_action_view(i.action)}
            for i in orch.approvals.pending()]


@app.post("/approvals/{approval_id}/approve")
def approve(approval_id: int) -> dict:
    return {"result": orch.approve(approval_id)}


@app.post("/approvals/{approval_id}/reject")
def reject(approval_id: int, reason: str = "") -> dict:
    return {"result": orch.reject(approval_id, reason)}


@app.get("/audit")
def audit(limit: int = 50) -> list[dict]:
    return [asdict(e) | {"timestamp": e.timestamp.isoformat()}
            for e in orch.audit.recent(limit)]


@app.get("/dashboard")
def dashboard() -> dict:
    products = orch.store.list_products()
    campaigns = orch.ads.list_campaigns()
    return {
        "products": [
            {"sku": p.sku, "title": p.title, "price": p.price,
             "qty": p.available_qty, "daily_sales": p.daily_sales,
             "buy_box": p.buy_box_won}
            for p in products
        ],
        "campaigns": [
            {"name": c.name, "daily_budget": c.daily_budget,
             "target_acos": c.target_acos,
             "keywords": [{"text": k.text, "bid": k.bid,
                           "acos": round(k.acos, 3) if k.acos else None}
                          for k in c.keywords]}
            for c in campaigns
        ],
        "pending_approvals": len(orch.approvals.pending()),
    }
