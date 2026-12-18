"""Regression tests for scripts/validate_all_notebooks.py reporting."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType


def _load_validator_module() -> ModuleType:
    script = Path(__file__).parent.parent / "scripts" / "validate_all_notebooks.py"
    spec = importlib.util.spec_from_file_location("validate_all_notebooks", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _validator_with_retired_model(module: ModuleType):
    validator = module.NotebookValidator.__new__(module.NotebookValidator)
    validator.state = {
        "version": "1.0",
        "last_full_run": None,
        "notebooks": {
            "misc/example.ipynb": {
                "status": "error",
                "issues": [
                    {
                        "type": "retired_model",
                        "severity": "error",
                        "cell": 0,
                        "details": {
                            "current": "claude-3-opus-20240229",
                            "suggested": "claude-opus-5-5",
                        },
                    }
                ],
            }
        },
        "history": [],
        "ignored": {},
    }
    return validator


def test_dashboard_handles_retired_model_details() -> None:
    module = _load_validator_module()
    dashboard = _validator_with_retired_model(module).generate_dashboard()
    assert "claude-3-opus-20240229" in dashboard
    assert "claude-opus-5-5" in dashboard


def test_export_handles_retired_model_details() -> None:
    module = _load_validator_module()
    markdown = _validator_with_retired_model(module).export_github_issue()
    assert "claude-3-opus-20240229 → claude-opus-5-5" in markdown
    assert "{'current'" not in markdown


def test_format_issue_details_keeps_plain_strings() -> None:
    module = _load_validator_module()
    assert module.format_issue_details("Execution failed") == "Execution failed"
