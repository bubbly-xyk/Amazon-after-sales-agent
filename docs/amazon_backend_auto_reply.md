# 如何接入亚马逊店铺后台自动回复

结论：不要用浏览器脚本直接操作 Seller Central 页面。更稳妥的落地方式是 **“买家消息进入系统 → 智能体生成回复 → 安全策略判断 → 通过亚马逊允许的消息通道发送或转人工”**。

## 推荐架构

```text
Seller Central 买家消息通知/客服系统
        ↓
消息采集层：通知邮箱转发、IMAP/帮助台 Webhook、或人工导出的 CSV/JSON
        ↓
AfterSalesAgent：分类、优先级、草稿、缺失信息、内部动作
        ↓
AutoReplyPolicy：只允许低风险消息自动发送；安全/退款/差评/低置信度转人工
        ↓
发送层：SP-API Messaging（订单可用消息类型允许时）或帮助台/Seller Central 人工发送
```

## 为什么不能简单“抓后台自动点发送”

- Seller Central 页面自动化/RPA 容易遇到登录、二次验证、页面变化、权限和风控问题。
- 买家沟通涉及合规，电池售后又有安全风险，不能把所有消息无差别自动发出。
- 亚马逊 SP-API Messaging 的官方流程是先查询订单可用的消息类型，再按可用 action 发送；不是每个订单、每种消息都能随便发。

## SP-API 前置条件

上线前需要准备：

1. 在 Amazon Selling Partner Developer Console 注册应用。
2. 获取卖家授权和 LWA 凭证。
3. 应用需要具备 Buyer Communication 相关角色。
4. 对每个订单调用 `getMessagingActionsForOrder` 获取可用消息类型。
5. 只有当返回的 action 支持自定义文本时，才把智能体草稿作为 `text` 发送。
6. 对附件类消息，还需要走 Uploads API 先上传附件。

参考官方文档：

- SP-API Messaging 概览：https://developer-docs.amazon.com/sp-api/docs/messaging-api
- 发送消息教程：https://developer-docs.amazon.com/sp-api/lang-zh_CN/docs/send-a-message

## 当前代码已经提供的落地能力

### 1. 生成售后回复草稿

```bash
python -m after_sales_agent.cli data/sample_messages.csv -o data/agent_responses.json
```

### 2. 生成“是否可自动发送”的决策计划

默认不开启自动发送，只生成 human_review/block 计划：

```bash
python -m after_sales_agent.cli data/sample_messages.csv \
  -o data/agent_responses.json \
  --send-plan-output data/send_plans.json
```

开启保守自动发送判断：

```bash
python -m after_sales_agent.cli data/sample_messages.csv \
  -o data/agent_responses.json \
  --auto-send \
  --send-plan-output data/send_plans.json
```

自动发送必须同时满足：

- 已显式开启 `--auto-send`
- 有 Amazon order ID
- 优先级为 `low` 或 `normal`
- 无安全关键词
- 非疑似故障、退换货、差评风险
- 置信度达到阈值
- 分类器没有标记人工复核

### 3. 对接 SP-API 发送层

`after_sales_agent/sp_api_messaging.py` 提供了一个传输无关的 planner：

1. 生产环境先用你自己的 SP-API SDK 调 `getMessagingActionsForOrder`。
2. 把返回结果整理成 `MessagingAction(title, href, supports_custom_text)`。
3. 调用 `SPAPIMessagingPlanner.prepare_send_request()`。
4. 如果返回 `PreparedSPAPIRequest`，再交给带 LWA + AWS SigV4 签名的 SP-API 客户端执行。

这个仓库不把密钥写死，也不在测试里真实调用亚马逊，避免误发和泄露凭证。

## 建议上线步骤

1. **第一阶段：半自动**。每天导出或转发消息，运行本工具，人工审核后复制草稿发送。
2. **第二阶段：帮助台集成**。让通知邮箱进入 Zendesk/Freshdesk/自建工单系统，WebHook 调用本智能体，低风险草稿自动贴到工单，人工一键发送。
3. **第三阶段：SP-API 自动发送**。只对低风险 FAQ 类消息开启自动发送；所有安全、退款、差评和低置信度问题继续转人工。
4. **第四阶段：质检闭环**。记录发送结果、买家追问和人工改写内容，用于优化关键词和模板。

## 电池类目强制转人工建议

以下情况不要自动发送，必须人工复核：

- smoke/fire/spark/burning/swollen/leaking/overheated 等安全关键词
- 退款、退货、赔偿、A-to-Z、律师、伤害或投诉
- 买家声称产品损坏、无法工作、运输破损
- 需要判断保修责任、替换方案或技术风险的安装问题
