"""Regression tests for ill-typed rule literals in the rule engine.

A compiled rule can carry a literal whose type does not match the
operator, for example contains with the number 1800 on a text field.
Static validation should flag that so the compiler repair loop can fix
it, and evaluation should report UNKNOWN (needs_review) rather than
crash if such a rule reaches the engine anyway.
"""

from engine import evaluate, validate_document

SCHEMA = {
    "properties": {
        "disclaimer_text": {"type": ["string", "null"]},
        "target_min_age": {"type": ["integer", "null"]},
        "superlative_claims": {"type": "array"},
    }
}


def _doc(condition):
    return {
        "derived_fields": {},
        "rules": [{"id": "r1", "action": "block", "when": condition}],
        "uncompilable": [],
    }


def test_validate_flags_contains_number_on_string_field():
    doc = _doc({"field": "disclaimer_text", "op": "contains", "value": 1800})
    problems = validate_document(doc, SCHEMA)
    assert problems
    assert any("contains" in p for p in problems["r1"])


def test_validate_flags_numeric_op_with_string_value():
    doc = _doc({"field": "target_min_age", "op": "gt", "value": "21"})
    problems = validate_document(doc, SCHEMA)
    assert problems
    assert any("numeric value" in p for p in problems["r1"])


def test_validate_flags_regex_with_number_value():
    doc = _doc({"field": "disclaimer_text", "op": "regex", "value": 1800})
    problems = validate_document(doc, SCHEMA)
    assert problems
    assert any("regex" in p for p in problems["r1"])


def test_validate_accepts_well_typed_literals():
    for condition in (
        {"field": "disclaimer_text", "op": "contains", "value": "1-800-GAMBLER"},
        {"field": "superlative_claims", "op": "contains", "value": "best"},
        {"field": "target_min_age", "op": "gte", "value": 21},
        {"field": "disclaimer_text", "op": "regex", "value": "1-800"},
    ):
        assert validate_document(_doc(condition), SCHEMA) == {}


def test_evaluate_contains_number_is_unknown_not_a_crash():
    rules = [
        {
            "id": "r1",
            "action": "block",
            "when": {"field": "disclaimer_text", "op": "contains", "value": 1800},
        }
    ]
    verdict = evaluate(rules, {"disclaimer_text": "Call 1-800-GAMBLER"})
    assert verdict.decision == "needs_review"
    assert [r.rule_id for r in verdict.unknown] == ["r1"]


def test_evaluate_contains_string_still_matches_case_insensitively():
    rules = [
        {
            "id": "r1",
            "action": "block",
            "when": {"field": "disclaimer_text", "op": "not_contains", "value": "1-800-gambler"},
        }
    ]
    fired = evaluate(rules, {"disclaimer_text": "Gamble responsibly"})
    assert fired.decision == "block"
    clear = evaluate(rules, {"disclaimer_text": "Call 1-800-GAMBLER"})
    assert clear.decision == "approve"
