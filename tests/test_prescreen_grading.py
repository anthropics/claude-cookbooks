import pytest

from latency_optimization.desk_agent import grade


@pytest.mark.parametrize(
    ("points", "submitted", "ok"),
    [
        (2, 2, True),
        (2, 2.0, True),
        (2, "2", True),
        (2, 2.9, False),
        (0, -0.9, False),
        (0, False, False),
        (1, True, False),
        (2, 3, False),
        (2, "02", False),
        (2, "2.0", False),
        (2, float("inf"), False),
        (2, float("nan"), False),
        (2, None, False),
    ],
)
def test_prescreen_requires_exact_points(points, submitted, ok):
    key = {"ph_claim_ids": ["A", "B"], "shop_flagged_claim_ids": ["C"], "siu_points": points}
    args = {"ph_claim_ids": "b, a, a", "shop_flagged_claim_ids": '[" c "]', "siu_points": submitted}
    result = grade({"type": "prescreen", "key": key}, {"name": "submit_prescreen", "args": args})

    assert result["correct"] is ok
    assert result["decision_ok"] is ok


@pytest.mark.parametrize("score", [{"siu_points": 2.9}, {"siu_points": "invalid"}, {}])
def test_invalid_prescreen_points_preserve_id_diagnostics(score):
    key = {"ph_claim_ids": ["A"], "shop_flagged_claim_ids": ["B"], "siu_points": 2}
    args = {"ph_claim_ids": [], "shop_flagged_claim_ids": ["B", "C"], **score}
    result = grade({"type": "prescreen", "key": key}, {"name": "submit_prescreen", "args": args})

    assert not result["correct"]
    assert not result["decision_ok"]
    assert result["ids_missed"] == 1
    assert result["ids_extra"] == 1
