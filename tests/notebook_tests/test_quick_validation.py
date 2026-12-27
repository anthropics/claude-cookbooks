"""Regression tests for the documented quick notebook validation path."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from scripts import test_notebooks as runner
from tests.notebook_tests.utils import validate_notebook_structure


@pytest.mark.parametrize(
    ("document", "expected_error"),
    [
        ([], "Notebook must be a JSON object"),
        ({}, "Notebook cells must be a list"),
        ({"cells": {}}, "Notebook cells must be a list"),
        ({"cells": []}, "Notebook has no cells"),
        ({"cells": [None]}, "Cell 0: Must be a JSON object"),
        ({"cells": [{"cell_type": "invalid"}]}, "Cell 0: Invalid cell type"),
        (
            {"cells": [{"cell_type": "markdown", "source": ["# Example"]}]},
            "Notebook has no code cells",
        ),
        (
            {
                "nbformat": 4,
                "nbformat_minor": 5,
                "metadata": {"kernelspec": {"name": "python3", "language": "python"}},
                "cells": [
                    {
                        "id": "control",
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["2 + 2"],
                        "execution_count": 1,
                        "outputs": [],
                    }
                ],
            },
            None,
        ),
    ],
    ids=[
        "non-object",
        "missing-cells",
        "non-list-cells",
        "empty-cells",
        "non-object-cell",
        "invalid-cell-type",
        "markdown-only",
        "valid-code-notebook",
    ],
)
@pytest.mark.parametrize("via_cli", [False, True], ids=["helper", "quick-cli"])
def test_quick_validation_requires_notebook_cells(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    document: Any,
    expected_error: str | None,
    via_cli: bool,
) -> None:
    path = tmp_path / "example.ipynb"
    path.write_text(json.dumps(document), encoding="utf-8")

    if via_cli:
        monkeypatch.setattr(runner, "PROJECT_ROOT", tmp_path)
        monkeypatch.setattr(sys, "argv", ["test_notebooks.py", "--quick", "--notebook", path.name])
        assert runner.main() == (1 if expected_error else 0)
        output = capsys.readouterr().out
        assert (expected_error or "Passed") in output
    else:
        result = validate_notebook_structure(path)
        assert result.is_valid == (expected_error is None)
        if expected_error:
            assert any(expected_error in error for error in result.errors)
