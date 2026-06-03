from after_sales_agent.autoreply import AutoReplyPlan, SendMode
from after_sales_agent.sp_api_messaging import MessagingAction, SPAPIMessagingPlanner


def test_prepare_send_request_uses_first_custom_text_action():
    planner = SPAPIMessagingPlanner("ATVPDKIKX0DER")
    plan = AutoReplyPlan(
        message_id="m-1",
        order_id="113-0000000-0000000",
        mode=SendMode.AUTO_SEND,
        reason="ok",
        draft_reply="Hello from support",
        marketplace_id="ATVPDKIKX0DER",
        recommended_transport="SP-API Messaging",
    )
    actions = [
        MessagingAction(title="No custom text", href="/not-used", supports_custom_text=False),
        MessagingAction(
            title="Unexpected problem",
            href="/messaging/v1/orders/113-0000000-0000000/messages/unexpectedProblem",
            supports_custom_text=True,
        ),
    ]

    request = planner.prepare_send_request(plan, actions)

    assert request is not None
    assert request.method == "POST"
    assert request.path.endswith("/unexpectedProblem")
    assert request.query == {"marketplaceIds": ["ATVPDKIKX0DER"]}
    assert request.body == {"text": "Hello from support"}


def test_prepare_send_request_returns_none_for_human_review_plan():
    planner = SPAPIMessagingPlanner("ATVPDKIKX0DER")
    plan = AutoReplyPlan(
        message_id="m-1",
        order_id="113-0000000-0000000",
        mode=SendMode.HUMAN_REVIEW,
        reason="review",
        draft_reply="Hello from support",
        marketplace_id="ATVPDKIKX0DER",
        recommended_transport="SP-API Messaging",
    )

    assert planner.prepare_send_request(plan, []) is None
