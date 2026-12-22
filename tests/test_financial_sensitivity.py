"""Regression tests for two-way analysis in the financial-modeling skill."""

import importlib.util
from pathlib import Path

import pytest


def load_analyzer():
    path = (
        Path(__file__).resolve().parents[1]
        / "skills/custom_skills/creating-financial-models/sensitivity_analysis.py"
    )
    spec = importlib.util.spec_from_file_location("sensitivity_analysis", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SensitivityAnalyzer


def test_two_way_restores_base_after_failure():
    model = {"a": 10, "b": 20}

    def update(a, b):
        model.update(a=a, b=b)

    def output():
        if model["b"] == 22:
            raise ValueError("test failure")
        return model["a"] + model["b"]

    analyzer = load_analyzer()(model)
    with pytest.raises(ValueError, match="test failure"):
        analyzer.two_way_sensitivity("a", 10, [9, 11], "b", 20, [18, 22], output, update)
    assert model == {"a": 10, "b": 20}


def test_two_way_preserves_results_and_restores_base():
    model = {"a": 10, "b": 20}
    analyzer = load_analyzer()(model)
    result = analyzer.two_way_sensitivity(
        "a", 10, [9, 11], "b", 20, [18, 22],
        lambda: model["a"] + model["b"],
        lambda a, b: model.update(a=a, b=b),
    )
    assert result.to_numpy().tolist() == [[27, 31], [29, 33]]
    assert model == {"a": 10, "b": 20}
