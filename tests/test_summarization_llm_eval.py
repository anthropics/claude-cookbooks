"""Tests for the pass mark in the summarization guide's LLM grader."""

import importlib.util
from pathlib import Path

import pytest

LLM_EVAL_PATH = (
    Path(__file__).resolve().parents[1]
    / "capabilities"
    / "summarization"
    / "evaluation"
    / "custom_evals"
    / "llm_eval.py"
)


@pytest.fixture
def llm_eval_module():
    spec = importlib.util.spec_from_file_location("summarization_llm_eval", LLM_EVAL_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _grade(module, monkeypatch, mean_mark):
    # The grader returns the mean of four 1 to 5 marks; skip the API call.
    monkeypatch.setattr(module, "llm_eval", lambda summary, input: (mean_mark, "stub"))
    return module.get_assert("summary", {"vars": {"input": "document"}})


@pytest.mark.parametrize("mean_mark", [1.0, 2.0, 2.75])
def test_below_midpoint_fails(llm_eval_module, monkeypatch, mean_mark):
    assert _grade(llm_eval_module, monkeypatch, mean_mark)["pass"] is False


@pytest.mark.parametrize("mean_mark", [3.0, 4.25, 5.0])
def test_midpoint_and_above_passes(llm_eval_module, monkeypatch, mean_mark):
    assert _grade(llm_eval_module, monkeypatch, mean_mark)["pass"] is True


@pytest.mark.parametrize(("mean_mark", "expected"), [(1.0, 0.0), (3.0, 0.5), (5.0, 1.0)])
def test_score_is_on_a_zero_to_one_scale(llm_eval_module, monkeypatch, mean_mark, expected):
    assert _grade(llm_eval_module, monkeypatch, mean_mark)["score"] == pytest.approx(expected)
