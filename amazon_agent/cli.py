"""命令行演示：跑一轮完整闭环并打印结果，看 Agent 如何"接管运营"。

    python -m amazon_agent.cli

无需任何亚马逊授权 / API key 即可运行（用 mock 数据 + 规则回退）。
配置好 ANTHROPIC_API_KEY 后，客服回复与报表洞察会由 Claude 生成。
"""

from __future__ import annotations

from .config import get_settings
from .orchestrator import Orchestrator


def _hr(title: str) -> None:
    print("\n" + "=" * 64)
    print(f"  {title}")
    print("=" * 64)


def main() -> None:
    s = get_settings()
    _hr("Amazon 店铺自动运营 Agent —— 巡检演示")
    print(f"数据源: {s.data_source}   |   LLM: "
          f"{'Claude ' + s.agent_model if s.llm_enabled else '规则回退(未配置 API key)'}")

    orch = Orchestrator(s)
    result = orch.run_cycle()

    _hr(f"自动执行的动作 ({len(result.executed)})")
    if not result.executed:
        print("  （无）")
    for a in result.executed:
        print(f"  ✅ [{a.type.value}] {a.summary}")
        print(f"      理由: {a.reasoning}")
        if a.result:
            print(f"      结果: {a.result}")

    _hr(f"进入人工审批队列的动作 ({len(result.queued)})")
    if not result.queued:
        print("  （无）")
    for i, item in enumerate(orch.approvals.pending(), 1):
        a = item.action
        print(f"  ⏸️  #{item.id} [{a.risk.value}] [{a.type.value}] {a.summary}")
        print(f"      理由: {a.reasoning}")
        if a.type.value == "reply_message":
            print(f"      草稿: {a.payload['text']}")

    _hr("经营数据报表")
    for rep in result.reports:
        for k, v in rep.payload.items():
            if k == "llm_insight":
                print(f"\n  📊 LLM 洞察:\n{_indent(str(v))}")
            else:
                print(f"  {k}: {v}")

    _hr("审计日志（节选）")
    for e in orch.audit.recent(20):
        print(f"  [{e.outcome:>20}] {e.module}/{e.action_type}: {e.summary}")

    # 演示人工批准一条排队动作
    pending = orch.approvals.pending()
    if pending:
        _hr("演示：人工批准第一条排队动作")
        first = pending[0]
        print(f"  批准 #{first.id}: {first.action.summary}")
        out = orch.approve(first.id)
        print(f"  -> {out}")

    print("\n提示: 启动 Web 服务可对接仪表盘 —— uvicorn amazon_agent.api:app --reload\n")


def _indent(text: str, n: int = 6) -> str:
    pad = " " * n
    return "\n".join(pad + line for line in text.splitlines())


if __name__ == "__main__":
    main()
