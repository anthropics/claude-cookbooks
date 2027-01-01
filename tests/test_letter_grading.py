"""Exercise the latency cookbook's recorder using its shipped letter tasks."""

import pytest

from latency_optimization import desk_agent


@pytest.mark.parametrize(
    "entry, expected",
    [
        ("10 days", True),
        (" 10 DAYS ", True),
        ("not 10 days", False),
        ("10 days or 90 days", False),
        ("1.10 days", False),
        ("30 days", False),
    ],
)
def test_letter_needs_the_whole_payment_entry(entry, expected):
    item = next(i for i in desk_agent.load_items("final") if i["id"] == "A1-210384-001")
    template = desk_agent.call_tool(item, "get_template", {"template_id": "PAY-02"})
    letter = (
        template.replace("$[AMOUNT]", "$1,966.50")
        .replace(
            "[DESCRIPTION: e.g., cost of repair less your $500 collision deductible]",
            "cost of repair less your $750 collision deductible",
        )
        .replace("[PAYEE]", "the insured and Metro Collision")
        .replace("[DATE]", "2024-02-12")
    )
    args = {"template": "PAY-02", "pay_after_acceptance": entry, "letter": letter}
    result = desk_agent.grade(item, {"name": "submit_letter", "args": args})

    assert result["template_ok"]
    assert result["pay_ok"] is expected
    assert result["correct"] is expected


@pytest.mark.parametrize(
    "entry, expected", [("none", True), (None, True), (False, False), ("10 days", False)]
)
def test_full_denial_has_no_payment_entry(entry, expected):
    item = next(i for i in desk_agent.load_items("final") if i["id"] == "A1-210384-002")
    template = desk_agent.call_tool(item, "get_template", {"template_id": "DEN-FULL-01"})
    letter = template.replace("[factual basis]", "the car was used for paid delivery").replace(
        "[EXCL-CODE]", "EXCL-05"
    )
    args = {"template": "DEN-FULL-01", "pay_after_acceptance": entry, "letter": letter}
    result = desk_agent.grade(item, {"name": "submit_letter", "args": args})

    assert result["pay_ok"] is expected
    assert result["correct"] is expected
