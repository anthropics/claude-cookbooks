"""Regression tests for the notebook pre-commit hook."""

import json
import sys

import pytest

from scripts.validate_notebooks import main, validate_notebook


def test_hook_reports_errors_in_later_notebooks(tmp_path, monkeypatch, capsys):
    broken = tmp_path / "broken.ipynb"
    broken.write_text('{"cells": [', encoding="utf-8")
    later = tmp_path / "later.ipynb"
    cell = {"cell_type": "code", "source": "1/0", "outputs": [{"output_type": "error"}]}
    later.write_text(json.dumps({"cells": [cell]}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["validate_notebooks.py", str(broken), str(later)])

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 1
    report = capsys.readouterr().out
    assert broken.name in report
    assert "Invalid JSON" in report
    assert later.name in report
    assert "Cell 0: Contains error output" in report


@pytest.mark.parametrize(
    ("contents", "expected"),
    [
        (b"\xff", "Cannot read notebook"),
        (b"null", "cells"),
        (b"{}", "cells"),
        (b'{"cells": null}', "cells"),
        (b'{"cells": [null]}', "Cell 0"),
        (b'{"cells": [{"source": "x"}]}', "cell_type"),
        (b'{"cells": [{"cell_type": "code", "source": "x", "outputs": null}]}', "outputs"),
        (b'{"cells": [{"cell_type": "code", "source": "x", "outputs": [null]}]}', "output 0"),
    ],
)
def test_malformed_notebook(tmp_path, contents, expected):
    path = tmp_path / "invalid.ipynb"
    path.write_bytes(contents)
    assert expected in validate_notebook(path)[0]


def test_missing_notebook(tmp_path):
    assert "Cannot read notebook" in validate_notebook(tmp_path / "missing.ipynb")[0]


def test_validation_continues_after_malformed_cell(tmp_path):
    path = tmp_path / "mixed.ipynb"
    cells = [None, {"cell_type": "markdown", "source": []}]
    path.write_text(json.dumps({"cells": cells}), encoding="utf-8")
    assert "Cell 1: Empty cell found" in validate_notebook(path)


def test_valid_notebook(tmp_path):
    path = tmp_path / "valid.ipynb"
    cells = [
        {"cell_type": "markdown", "source": ["Hello"]},
        {"cell_type": "code", "source": "print(1)", "outputs": [{"output_type": "stream"}]},
    ]
    path.write_text(json.dumps({"cells": cells}), encoding="utf-8")
    assert validate_notebook(path) == []
