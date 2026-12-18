"""Tests for the creating-financial-models skill's DCF helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest

_MODULE_PATH = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "custom_skills"
    / "creating-financial-models"
    / "dcf_model.py"
)
_spec = importlib.util.spec_from_file_location("dcf_model", _MODULE_PATH)
assert _spec is not None and _spec.loader is not None
dcf_model = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dcf_model)


def _model() -> dcf_model.DCFModel:
    model = dcf_model.DCFModel("TestCo")
    model.set_historical_financials(
        revenue=[800, 900, 1000],
        ebitda=[160, 189, 220],
        capex=[40, 45, 50],
        nwc=[80, 90, 100],
        years=[2022, 2023, 2024],
    )
    model.set_assumptions(
        projection_years=5,
        revenue_growth=[0.15, 0.12, 0.10, 0.08, 0.06],
        ebitda_margin=[0.23, 0.24, 0.25, 0.25, 0.25],
        tax_rate=0.25,
        terminal_growth=0.03,
    )
    model.calculate_wacc(
        risk_free_rate=0.04,
        beta=1.2,
        market_premium=0.07,
        cost_of_debt=0.05,
        debt_to_equity=0.5,
    )
    model.project_cash_flows()
    return model


def test_beta_matches_regression_slope():
    """Beta is the OLS slope of stock on market returns, with no n/(n-1) bias."""
    stock = [0.02, -0.01, 0.03, 0.015, -0.02, 0.01]
    market = [0.01, -0.005, 0.02, 0.01, -0.015, 0.005]

    expected = np.polyfit(market, stock, 1)[0]

    assert dcf_model.calculate_beta(stock, market) == pytest.approx(expected)


def test_sensitivity_analysis_leaves_valuation_unchanged():
    model = _model()
    before = model.calculate_enterprise_value()["enterprise_value"]
    model.calculate_equity_value(net_debt=200, shares_outstanding=50)
    per_share = model.valuation_results["value_per_share"]
    projections = model.projections

    grid = model.sensitivity_analysis("wacc", [0.08, 0.09, 0.10], "growth", [0.02, 0.025])

    assert grid.shape == (3, 2)
    assert model.valuation_results["enterprise_value"] == pytest.approx(before)
    assert model.valuation_results["value_per_share"] == pytest.approx(per_share)
    assert model.projections is projections
    assert "Enterprise Value: $3,071M" in model.generate_summary()


def test_sensitivity_analysis_restores_state_when_a_scenario_fails():
    model = _model()
    before = model.calculate_enterprise_value()["enterprise_value"]
    wacc = model.wacc_components["wacc"]

    # wacc == terminal growth makes the Gordon growth denominator zero.
    with pytest.raises(ZeroDivisionError):
        model.sensitivity_analysis("wacc", [0.03], "growth", [0.03])

    assert model.wacc_components["wacc"] == wacc
    assert model.assumptions["terminal_growth"] == 0.03
    assert model.valuation_results["enterprise_value"] == pytest.approx(before)
