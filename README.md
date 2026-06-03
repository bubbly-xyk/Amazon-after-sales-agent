# Amazon US After-Sales Agent for Golf Cart Batteries

This repository contains a lightweight intelligent assistant for morning Amazon US after-sales operations. It triages buyer messages for golf cart energy storage batteries, assigns priority, drafts Amazon-compliant replies, and lists internal next actions.

## What it handles

- Delivery or tracking questions
- Golf cart compatibility questions, including Club Car, EZGO/E-Z-GO, Yamaha, 36V/48V/72V systems
- Installation and wiring guidance
- Charger, voltage, and charging issues
- BMS protection or shutdown symptoms
- Range/runtime complaints
- Possible defects and safety risks
- Return, refund, replacement, and warranty requests
- Negative review or seller-feedback risk

## Quick start

```bash
python -m after_sales_agent.cli data/sample_messages.csv -o data/agent_responses.json
```

The output JSON includes:

- `classification.intent`
- `classification.priority`
- `classification.confidence`
- `classification.needs_human_review`
- `draft_reply`
- `internal_note`
- `recommended_actions`
- `missing_information`

## Input format

CSV and JSON are supported. Required fields:

| Field | Description |
| --- | --- |
| `message_id` | Unique message identifier from Amazon export or internal system |
| `buyer_name` | Buyer display name |
| `marketplace` | Marketplace, for example `Amazon.com` |
| `subject` | Message subject |
| `body` | Message body |

Optional fields:

- `order_id`
- `asin`
- `sku`
- `battery_model`
- `purchase_date`

## Operational workflow

1. Export the Amazon buyer-seller message queue to CSV or convert it to the documented JSON shape.
2. Run the CLI each morning.
3. Review urgent and high-priority messages first.
4. Send low/normal-risk drafts after a quick compliance check.
5. Escalate safety flags such as smoke, fire, sparks, swelling, melting, or overheating.


## Seller Central auto-reply path

For real store-backend automation, use the conservative flow documented in `docs/amazon_backend_auto_reply.md`: ingest buyer messages from notification email/helpdesk/export, generate drafts with this agent, gate every draft with `AutoReplySettings`, and only send safe low/normal cases through an approved transport such as SP-API Messaging when Amazon returns an eligible message action.

Generate send plans without sending:

```bash
python -m after_sales_agent.cli data/sample_messages.csv \
  -o data/agent_responses.json \
  --send-plan-output data/send_plans.json
```

Enable conservative auto-send decisions for safe cases:

```bash
python -m after_sales_agent.cli data/sample_messages.csv \
  -o data/agent_responses.json \
  --auto-send \
  --send-plan-output data/send_plans.json
```

## Compliance notes

- Drafts do not ask for reviews, incentives, or off-platform contact.
- Safety-sensitive cases are marked for human review and tell the buyer to stop use until reviewed.
- Return/refund language refers to Amazon policies and warranty terms instead of promising an outcome before diagnosis.

## Extending the agent

The deterministic routing rules live in `after_sales_agent/rules.py`, while customer-facing copy lives in `after_sales_agent/templates.py`. This keeps support operations editable without changing the CLI or data model.
