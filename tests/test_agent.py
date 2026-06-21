from after_sales_agent.agent import AfterSalesAgent
from after_sales_agent.models import CustomerMessage, Intent, Priority


def make_message(subject: str, body: str) -> CustomerMessage:
    return CustomerMessage(
        message_id="m-test",
        buyer_name="Buyer",
        marketplace="Amazon.com",
        subject=subject,
        body=body,
        order_id="113-0000000-0000000",
        battery_model="48V 100Ah LiFePO4",
    )


def test_charging_issue_gets_charging_template():
    response = AfterSalesAgent().handle(
        make_message("Charging problem", "The charger light is red and the battery won't charge.")
    )

    assert response.classification.intent == Intent.CHARGING
    assert response.classification.priority == Priority.NORMAL
    assert "charger model" in response.draft_reply
    assert "battery voltage" in response.draft_reply


def test_safety_keywords_are_urgent_and_human_reviewed():
    response = AfterSalesAgent().handle(
        make_message("Battery smoke", "The battery was hot and there was smoke after driving.")
    )

    assert response.classification.priority == Priority.URGENT
    assert response.classification.needs_human_review is True
    assert "stop using" in response.draft_reply.lower()
    assert "Safety flags detected" in response.internal_note


def test_compatibility_request_collects_cart_details():
    response = AfterSalesAgent().handle(
        make_message("Fit question", "Will this fit a 2017 Club Car Precedent 48V golf cart?")
    )

    assert response.classification.intent == Intent.COMPATIBILITY
    assert response.classification.priority == Priority.LOW
    assert "cart brand/year" in response.missing_information
