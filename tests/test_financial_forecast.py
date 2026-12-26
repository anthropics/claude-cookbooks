"""Exercise both output formats of the Chief of Staff forecast script."""

import json
import runpy
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "claude_agent_sdk/chief_of_staff_agent/scripts/financial_forecast.py"
)


def run_forecast(*args: str) -> str:
    output = StringIO()
    with patch.object(sys, "argv", [str(SCRIPT), *args]), redirect_stdout(output):
        runpy.run_path(str(SCRIPT), run_name="__main__")
    return output.getvalue()


def test_pre_revenue_forecast() -> None:
    args = ("--arr", "0", "--burn", "1000", "--months", "3")
    forecast = json.loads(run_forecast(*args, "--format", "json"))
    assert forecast["metrics"]["current_burn_multiple"] is None
    assert forecast["metrics"]["cash_required"] == 3000

    text = run_forecast(*args)
    assert "Burn Multiple: N/A" in text
    assert "3-Month ARR: $0 to $0" in text
    assert "Range: N/A" in text


def test_zero_ending_arr() -> None:
    text = run_forecast("--arr", "12000", "--burn", "2000", "--growth", "-1", "--months", "1")
    assert "Burn Multiple: 2.0x" in text
    assert "Range: N/A" in text


def test_positive_arr_forecast() -> None:
    text = run_forecast("--arr", "12000", "--burn", "2000", "--growth", "0")
    assert "Burn Multiple: 2.0x" in text
    assert "12-Month ARR: $12,000 to $12,000" in text
    assert "Range: 0% variance" in text
