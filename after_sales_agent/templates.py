"""Amazon-compliant draft templates for US buyer-seller messages."""

from __future__ import annotations

from .models import Classification, CustomerMessage, Intent, Priority


BRAND_SIGNATURE = "Best regards,\nCustomer Support Team"

BASE_OPENING = "Hi {buyer_name},\n\nThank you for contacting us."

COMPLIANCE_FOOTER = (
    "\n\nPlease reply in this Amazon message thread so we can keep assisting you promptly.\n\n"
    f"{BRAND_SIGNATURE}"
)

TEMPLATES: dict[Intent, str] = {
    Intent.DELIVERY: (
        "We understand you are checking the delivery status for your golf cart battery order. "
        "We will verify the carrier tracking details and Amazon order status. If the package is marked "
        "delivered but you have not received it, please check around the delivery location and with nearby "
        "household members first, then send us any details you see from Amazon tracking."
    ),
    Intent.COMPATIBILITY: (
        "We can help confirm compatibility. Please share your golf cart brand, year, system voltage, motor "
        "type if known, and the space available for the battery. For lithium battery conversions, it is also "
        "important to confirm the charger voltage and whether your cart has any high-current accessories."
    ),
    Intent.INSTALLATION: (
        "We can guide you through the installation. Before wiring, please turn off the cart, remove metal "
        "jewelry, verify polarity, and do not short the terminals. Please send photos of the battery bay, the "
        "main positive/negative cables, and your charger connector so we can provide the safest next step."
    ),
    Intent.CHARGING: (
        "We are sorry the charging process is not working as expected. Please confirm the charger model, the "
        "charger indicator light status, the battery display voltage, and whether the charger output voltage "
        "matches the battery system. If you have a multimeter, please share the measured battery voltage."
    ),
    Intent.BMS_PROTECTION: (
        "The symptoms may be related to the battery management system protection mode. Please turn off the "
        "cart, disconnect the load, connect the compatible charger, and allow the battery to wake for several "
        "minutes. Please also tell us what happened right before the shutoff, such as acceleration, uphill use, "
        "or accessory load."
    ),
    Intent.RANGE_PERFORMANCE: (
        "We can help evaluate the range concern. Runtime can vary with cart weight, terrain, speed, tire "
        "pressure, temperature, and battery capacity. Please share the cart model, total passenger/cargo load, "
        "typical route, starting and ending voltage or state of charge, and approximate miles driven."
    ),
    Intent.DEFECTIVE: (
        "We are sorry for the trouble and will help troubleshoot this as a priority. Please stop using the "
        "battery if you notice abnormal heat, smell, smoke, swelling, sparks, or damaged cables. Send photos or "
        "a short video of the issue, the display voltage, charger indicator, wiring, and the order ID so we can "
        "review the best solution."
    ),
    Intent.RETURN_REFUND: (
        "We understand you would like help with a return, refund, or replacement. Please share the reason and "
        "any troubleshooting details already tried. We will review the order information and provide the next "
        "available option according to Amazon policies and the product warranty terms."
    ),
    Intent.WARRANTY: (
        "We can help review your warranty request. Please provide the Amazon order ID, purchase date, product "
        "model, serial number if available, and a description with photos or video showing the issue. Once we "
        "receive these details, we can advise the next step."
    ),
    Intent.REVIEW_RISK: (
        "We are sorry this experience has not met your expectations. We want to resolve the product issue as "
        "quickly as possible through this Amazon message thread. Please send the order ID and current symptom "
        "details, and our support team will prioritize the case."
    ),
    Intent.OTHER: (
        "We are happy to help. Could you please provide your Amazon order ID, the product model, and a few more "
        "details or photos showing the issue? This will help us identify the correct solution faster."
    ),
}

MISSING_INFO_BY_INTENT: dict[Intent, tuple[str, ...]] = {
    Intent.DELIVERY: ("tracking screenshot or Amazon delivery status",),
    Intent.COMPATIBILITY: ("cart brand/year", "system voltage", "battery bay dimensions"),
    Intent.INSTALLATION: ("battery bay photos", "wiring photos", "charger connector photo"),
    Intent.CHARGING: ("charger model", "indicator light status", "battery voltage"),
    Intent.BMS_PROTECTION: ("event before shutoff", "current voltage", "load/accessory details"),
    Intent.RANGE_PERFORMANCE: ("cart model", "route/load details", "start and end state of charge"),
    Intent.DEFECTIVE: ("photos/video", "voltage reading", "order ID"),
    Intent.RETURN_REFUND: ("return reason", "order ID", "troubleshooting already tried"),
    Intent.WARRANTY: ("order ID", "purchase date", "serial number", "photos/video"),
    Intent.REVIEW_RISK: ("order ID", "symptom details", "photos/video"),
    Intent.OTHER: ("order ID", "product model", "issue details"),
}

ACTIONS_BY_PRIORITY: dict[Priority, tuple[str, ...]] = {
    Priority.URGENT: (
        "Escalate to senior support immediately",
        "Ask customer to stop using product until safety review is complete",
        "Create warranty/safety case in CRM",
    ),
    Priority.HIGH: (
        "Human review before sending",
        "Check Amazon order, return window, and warranty eligibility",
        "Prepare replacement/refund path if troubleshooting confirms issue",
    ),
    Priority.NORMAL: (
        "Send draft response after quick review",
        "Request diagnostic information",
        "Follow up within one business day if no response",
    ),
    Priority.LOW: (
        "Send informational response",
        "Tag case for FAQ improvement",
    ),
}


def render_reply(message: CustomerMessage, classification: Classification) -> str:
    """Render a customer-facing draft reply."""

    buyer_name = message.buyer_name.strip() or "there"
    opening = BASE_OPENING.format(buyer_name=buyer_name)
    safety_line = ""
    if classification.safety_flags:
        safety_line = (
            "\n\nImportant safety note: please do not continue using or charging the battery until we "
            "review the photos/videos and confirm the next step."
        )

    order_line = ""
    if message.order_id:
        order_line = f"\n\nWe found this case is related to order {message.order_id}."

    return opening + order_line + "\n\n" + TEMPLATES[classification.intent] + safety_line + COMPLIANCE_FOOTER


def missing_information(intent: Intent, message: CustomerMessage) -> tuple[str, ...]:
    """Return likely missing info, removing fields already present in the input."""

    missing = list(MISSING_INFO_BY_INTENT[intent])
    if message.order_id:
        missing = [item for item in missing if "order ID" not in item]
    if message.battery_model:
        missing = [item for item in missing if "product model" not in item]
    return tuple(missing)


def actions_for(priority: Priority) -> tuple[str, ...]:
    """Return recommended operations actions by priority."""

    return ACTIONS_BY_PRIORITY[priority]
