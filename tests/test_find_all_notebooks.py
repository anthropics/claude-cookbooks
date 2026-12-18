"""Regression tests for notebook discovery exclude patterns."""

from __future__ import annotations

from pathlib import Path

from tests.notebook_tests.utils import find_all_notebooks


def _write_notebooks(root: Path, relative_paths: list[str]) -> None:
    for relative_path in relative_paths:
        path = root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}", encoding="utf-8")


def _relative(root: Path, paths: list[Path]) -> list[str]:
    return [path.relative_to(root).as_posix() for path in paths]


def test_exclude_pattern_covers_nested_notebooks(tmp_path: Path) -> None:
    _write_notebooks(
        tmp_path,
        [
            "a.ipynb",
            "third_party/x.ipynb",
            "third_party/deep/y.ipynb",
            "keep/third_party/z.ipynb",
            "keep/b.ipynb",
        ],
    )
    found = find_all_notebooks(tmp_path, ["third_party/*"])
    assert _relative(tmp_path, found) == ["a.ipynb", "keep/b.ipynb", "keep/third_party/z.ipynb"]


def test_exclude_pattern_supports_double_star(tmp_path: Path) -> None:
    _write_notebooks(tmp_path, ["a.ipynb", "third_party/deep/y.ipynb"])
    found = find_all_notebooks(tmp_path, ["**/deep/**"])
    assert _relative(tmp_path, found) == ["a.ipynb"]


def test_no_exclude_patterns_returns_all_notebooks(tmp_path: Path) -> None:
    _write_notebooks(tmp_path, ["a.ipynb", "third_party/deep/y.ipynb"])
    found = find_all_notebooks(tmp_path)
    assert _relative(tmp_path, found) == ["a.ipynb", "third_party/deep/y.ipynb"]
