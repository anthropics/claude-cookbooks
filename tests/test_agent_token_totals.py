"""Tests for the token totals shown by the Claude Agent SDK display helpers."""

from __future__ import annotations

import importlib
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

SDK_DIR = Path(__file__).resolve().parent.parent / "claude_agent_sdk"

# The main agent's own tokens: 43,512 in total, only 512 of them uncached.
USAGE = {
    "input_tokens": 12,
    "cache_creation_input_tokens": 3_000,
    "cache_read_input_tokens": 40_000,
    "output_tokens": 500,
}

# The same run by model, with a subagent that used another 6,107 tokens.
MODEL_USAGE = {
    "claude-opus-5-5": {
        "inputTokens": 12,
        "cacheCreationInputTokens": 3_000,
        "cacheReadInputTokens": 40_000,
        "outputTokens": 500,
        "costUSD": 0.05,
    },
    "claude-haiku-5-5": {
        "inputTokens": 7,
        "cacheCreationInputTokens": 1_000,
        "cacheReadInputTokens": 5_000,
        "outputTokens": 100,
        "costUSD": 0.01,
    },
}


class ResultMessage(SimpleNamespace):
    """Stand-in for the SDK message, which the helpers recognise by class name."""


@pytest.fixture
def renderer(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(str(SDK_DIR))
    return importlib.import_module("utils.html_renderer")


@pytest.fixture
def visualizer(renderer: ModuleType) -> ModuleType:
    return importlib.import_module("utils.agent_visualizer")


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"usage": USAGE, "model_usage": MODEL_USAGE}, 49_619),
        ({"usage": USAGE, "model_usage": None}, 43_512),
        ({"usage": USAGE}, 43_512),
        ({"usage": {**USAGE, "cache_read_input_tokens": None}}, 3_512),
        ({"usage": None, "model_usage": None}, 0),
    ],
    ids=["with-subagent", "model-usage-none", "no-model-usage", "null-count", "no-usage"],
)
def test_total_tokens(renderer: ModuleType, fields: dict[str, Any], expected: int) -> None:
    assert renderer.total_tokens(ResultMessage(**fields)) == expected


def test_terminal_summary_counts_cached_and_subagent_tokens(
    visualizer: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    visualizer.visualize_conversation([ResultMessage(usage=USAGE, model_usage=MODEL_USAGE)])

    assert "Tokens: 49,619" in capsys.readouterr().out


def test_html_summary_counts_cached_and_subagent_tokens(
    renderer: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    shown: list[Any] = []
    monkeypatch.setattr(renderer, "display", shown.append)

    renderer.visualize_conversation_html([ResultMessage(usage=USAGE, model_usage=MODEL_USAGE)])

    assert "Tokens:</span> 49,619" in shown[0].data
