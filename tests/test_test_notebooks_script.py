"""Unit tests for scripts/test_notebooks.py CLI argument handling."""

from __future__ import annotations

import sys
from unittest.mock import patch

from scripts import test_notebooks


def test_tox_single_structure_omits_duplicate_notebook_flag() -> None:
    """--tox --notebook uses structure-single and passes notebook path without --notebook."""
    with (
        patch.object(sys, "argv", ["test_notebooks.py", "--tox", "--notebook", "foo.ipynb"]),
        patch.object(test_notebooks, "run_tox", return_value=0) as mock_run_tox,
    ):
        assert test_notebooks.main() == 0

    mock_run_tox.assert_called_once_with("structure-single", ["--", "foo.ipynb"])


def test_tox_single_execution_omits_duplicate_notebook_flag() -> None:
    """--tox --tox-env execution --notebook uses execution-single without duplicate --notebook."""
    with (
        patch.object(
            sys,
            "argv",
            ["test_notebooks.py", "--tox", "--tox-env", "execution", "--notebook", "foo.ipynb"],
        ),
        patch.object(test_notebooks, "run_tox", return_value=0) as mock_run_tox,
    ):
        assert test_notebooks.main() == 0

    mock_run_tox.assert_called_once_with("execution-single", ["--", "foo.ipynb"])


def test_tox_single_places_notebook_first_before_extra_args() -> None:
    """Extra pytest args follow the notebook path so `--notebook {posargs}` parses cleanly."""
    with (
        patch.object(
            sys,
            "argv",
            ["test_notebooks.py", "--tox", "--notebook", "foo.ipynb", "--registry-only"],
        ),
        patch.object(test_notebooks, "run_tox", return_value=0) as mock_run_tox,
    ):
        assert test_notebooks.main() == 0

    mock_run_tox.assert_called_once_with("structure-single", ["--", "foo.ipynb", "--registry-only"])


def test_tox_env_without_single_variant_passes_notebook_flag() -> None:
    """Envs without a *-single variant in tox.ini (e.g. registry) keep env name and pass --notebook."""
    with (
        patch.object(
            sys,
            "argv",
            ["test_notebooks.py", "--tox", "--tox-env", "registry", "--notebook", "foo.ipynb"],
        ),
        patch.object(test_notebooks, "run_tox", return_value=0) as mock_run_tox,
    ):
        assert test_notebooks.main() == 0

    mock_run_tox.assert_called_once_with("registry", ["--", "--notebook", "foo.ipynb"])


def test_non_tox_notebook_passes_notebook_flag_to_pytest() -> None:
    """Direct pytest invocation still passes ['--notebook', path]."""
    with (
        patch.object(sys, "argv", ["test_notebooks.py", "--notebook", "foo.ipynb"]),
        patch.object(test_notebooks, "run_pytest", return_value=0) as mock_run_pytest,
    ):
        assert test_notebooks.main() == 0

    mock_run_pytest.assert_called_once_with(["--notebook", "foo.ipynb"])
