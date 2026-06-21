from after_sales_agent.agent import AfterSalesAgent
from after_sales_agent.autoreply import AutoReplySettings, SendMode, build_auto_reply_plan
from after_sales_agent.models import CustomerMessage


def make_message(subject: str, body: str, order_id: str | None = "113-0000000-0000000"):
    return CustomerMessage(
        message_id="m-auto",
        buyer_name="Buyer",
        marketplace="Amazon.com",
        subject=subject,
        body=body,
        order_id=order_id,
        battery_model="48V 100Ah LiFePO4",
    )


def test_safe_low_priority_case_can_be_marked_auto_send_when_enabled():
    message = make_message("Fit question", "Will this fit my Club Car 48V golf cart?")
    response = AfterSalesAgent().handle(message)

    plan = build_auto_reply_plan(message, response, AutoReplySettings(enabled=True), "ATVPDKIKX0DER")

    assert plan.mode == SendMode.AUTO_SEND
    assert plan.order_id == message.order_id


def test_missing_order_id_blocks_auto_send():
    message = make_message("Fit question", "Will this fit my Club Car 48V golf cart?", order_id=None)
    response = AfterSalesAgent().handle(message)

    plan = build_auto_reply_plan(message, response, AutoReplySettings(enabled=True), "ATVPDKIKX0DER")

    assert plan.mode == SendMode.BLOCKED
    assert "missing Amazon order ID" in plan.reason


def test_safety_case_is_never_auto_sent():
    message = make_message("Battery smoke", "The battery was hot and there was smoke.")
    response = AfterSalesAgent().handle(message)

    plan = build_auto_reply_plan(message, response, AutoReplySettings(enabled=True), "ATVPDKIKX0DER")

    assert plan.mode == SendMode.HUMAN_REVIEW
    assert "safety flags detected" in plan.reason
