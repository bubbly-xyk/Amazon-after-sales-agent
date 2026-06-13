# Amazon 店铺自动运营 Agent

用 Claude 作为决策大脑、通过亚马逊官方 API 执行操作、由定时与事件触发、并带人工审批护栏的**全天候店铺运营 Agent**，目标是接管日常运营工作。

> 当前为 **MVP 骨架**：集成层用 mock 数据，无需任何亚马逊开发者权限即可端到端跑通；拿到 SP-API / Advertising API 授权后，只需补全 `integrations/spapi.py`、`integrations/ads_api.py`，业务逻辑无需改动。

## 一句话架构

**LLM 决策 + 官方 API 执行 + 调度/事件触发 + 人工护栏**

```
界面层   Web 仪表盘 / 对话 / 通知
护栏层   审批队列 · 限额校验 · 审计日志        guardrails/
大脑层   Claude 编排器 + 各专业子模块           orchestrator.py · modules/ · llm/
调度层   定时巡检 + (待接)SP-API 事件通知        scheduler.py
集成层   SP-API / Advertising API 封装(可切mock) integrations/
```

## 已实现的运营模块（首发三个）

| 模块 | 做什么 | 代码 |
|---|---|---|
| 客服自动回复 | 读未回复站内信/评价 → Claude 起草回复 + 风险评分 → 低风险自动发、敏感的进审批 | `modules/customer_service.py` |
| PPC 广告优化 | 按 ACOS/转化调竞价、给零转化词加否定 → 超限调整进审批 | `modules/ppc.py` |
| 库存补货 + 报表 | 按日均销量×到货周期算补货点 → 触发补货建议；汇总销售/广告/库存指标 + Claude 洞察 | `modules/inventory_reports.py` |

> 调价 Repricer（跟卖/抢 Buy Box）作为下一个模块，接口已预留。

## 护栏：为什么不会"烧钱/乱定价"

每个对外动作都要过 `guardrails/`：
- **限额校验**（`limits.py`）：改价幅度、广告竞价幅度、客服风险分超阈值 → 不自动执行，转人工审批
- **审批队列**（`approval.py`）：高风险动作排队，人 `approve/reject` 后才落地
- **审计日志**（`audit.py`）：记录每个动作的理由与结果，可追溯"为什么这么做"

阈值在 `.env` 配置（`MAX_PRICE_CHANGE_PCT` / `MAX_BID_CHANGE_PCT` / `CS_AUTO_REPLY_RISK_THRESHOLD`）。

## 快速开始

```bash
pip install -r requirements.txt

# 离线演示（mock 数据 + 规则回退，无需任何 key）
python -m amazon_agent.cli

# 接入 Claude：让客服回复与报表洞察由大模型生成
cp .env.example .env   # 填 ANTHROPIC_API_KEY
python -m amazon_agent.cli

# 启动 Web 服务（对接仪表盘/对话）
uvicorn amazon_agent.api:app --reload
#   POST /run  GET /approvals  POST /approvals/{id}/approve  GET /audit  GET /dashboard
```

`scheduler.py` 提供全天候调度（客服每 30 分钟、广告/库存每天一次），用 APScheduler，可挂到服务进程里常驻。

## 接入真实亚马逊 API（拿到权限后）

1. **SP-API**：在卖家中心/开发者中心注册应用 → 卖家授权拿 `refresh_token` → LWA 换 `access_token`（买家 PII 还需 RDT）。补全 `integrations/spapi.py`。
2. **Advertising API**：单独申请广告 API 权限、选定 `profileId`。补全 `integrations/ads_api.py`。
3. `.env` 设 `DATA_SOURCE=live` 并填好凭证，业务模块即自动切到真实数据。
4. 注意 SP-API 有令牌桶限流，需做退避重试与请求队列。

> 申请准入审批需要时间，这是真正的瓶颈；在等待期间可用本骨架先把策略、护栏、报表打磨好。

## 模型说明

决策大脑默认 `claude-opus-4-8`（可在 `.env` 用 `AGENT_MODEL` 切换）。客服回复用结构化输出（JSON schema）拿到 `回复 + 风险分 + 理由`；未配置 key 时回退到关键词规则，保证可离线演示。

## 目录

```
amazon_agent/
  config.py            配置（env/.env）
  models.py            领域模型（商品/订单/消息/广告/动作）
  integrations/        集成层：base 抽象 + mock + spapi/ads 骨架
  llm/                 Claude 封装 + 规则回退
  guardrails/          审批 / 限额 / 审计
  modules/             客服 · PPC · 库存报表
  orchestrator.py      编排：产出动作→护栏→执行/审批→审计
  scheduler.py         定时调度
  api.py               FastAPI 接口
  cli.py               命令行演示
```

## 路线图

- [ ] 调价 Repricer（跟卖/Buy Box）
- [ ] SP-API Notifications 事件触发（新订单/新消息即时处理）
- [ ] Listing 优化器（标题/五点/关键词/A+）
- [ ] 账号健康监控与违规预警
- [ ] 数据持久化（Postgres）+ 通知（邮件/Slack/微信）
- [ ] Web 仪表盘前端
