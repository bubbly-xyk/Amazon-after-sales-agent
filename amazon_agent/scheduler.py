"""调度层：让 Agent 全天候自动跑。

不同模块按不同节奏巡检：
  - 客服：高频（站内信有 24h 回复时效要求）
  - PPC：每天优化一次（广告数据按天稳定）
  - 库存/报表：每天一次

真实环境还应叠加"事件触发"——订阅 SP-API Notifications，新订单/新消息即时唤醒。
"""

from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler

from .orchestrator import Orchestrator


def build_scheduler(orch: Orchestrator) -> BackgroundScheduler:
    sched = BackgroundScheduler(timezone="UTC")

    sched.add_job(lambda: orch.run_cycle(["customer_service"]),
                  "interval", minutes=30, id="cs", max_instances=1)
    sched.add_job(lambda: orch.run_cycle(["ppc"]),
                  "cron", hour=2, id="ppc")
    sched.add_job(lambda: orch.run_cycle(["inventory_reports"]),
                  "cron", hour=3, id="inv")

    return sched
