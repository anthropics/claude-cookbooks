"""Pairing checks for the latency cookbook's bootstrap comparisons."""

import json
import warnings
from dataclasses import dataclass

import pytest

from latency_optimization.latency_stats import Sweep


@dataclass(frozen=True)
class Config:
    name: str

    @property
    def order(self):
        return self.name

    def dollars(self, row):
        return 0


A, B = Config("A"), Config("B")


def row(name, task, rnd=1):
    return {
        "name": name,
        "round": rnd,
        "task": task,
        "type": "quote",
        "level": "easy",
        "cluster": task,
        "secs": 1 if task == "fast" else 10,
        "correct": task == "fast",
        "call_secs": [],
    }


def sweep(tmp_path, rows):
    path = tmp_path / "runs.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return Sweep(path, Config, draws=50)


def test_pairing_ignores_row_order(tmp_path):
    runs = sweep(tmp_path, [row("A", "fast"), row("A", "slow"), row("B", "slow"), row("B", "fast")])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = runs.versus(A, B, "correct")
        assert result.change == result.lo == result.hi == 0
        assert runs.versus(A, B).change == 1


def test_partial_pairing_warns_once_and_preserves_estimate(tmp_path):
    runs = sweep(tmp_path, [row("A", "fast"), row("A", "slow"), row("B", "fast")])
    with pytest.warns(UserWarning, match=r"B missing 1/2 tasks \(50\.0%\) in round 1 .*slow"):
        assert runs.versus(B, A, "correct").change == 50
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        runs.versus(A, B)


@pytest.mark.parametrize("field", ["cluster", "level", "type"])
def test_conflicting_task_metadata(tmp_path, field):
    runs = sweep(tmp_path, [row("A", "fast"), row("B", "fast") | {field: "other"}])
    with pytest.raises(ValueError, match=rf"{field} for task fast in round 1"):
        runs.versus(A, B)


def test_missing_round(tmp_path):
    runs = sweep(tmp_path, [row("A", "fast"), row("B", "fast"), row("A", "fast", 2)])
    with pytest.raises(ValueError, match="B has no tasks in round 2"):
        runs.versus(A, B)


def test_disjoint_tasks(tmp_path):
    runs = sweep(tmp_path, [row("A", "fast"), row("B", "slow")])
    with pytest.raises(ValueError, match="share no tasks in round 1"):
        runs.versus(A, B)


def test_conflicting_task_metadata_names_first_task(tmp_path):
    runs = sweep(
        tmp_path,
        [
            row("A", "z"),
            row("A", "a"),
            row("B", "z") | {"cluster": "other"},
            row("B", "a") | {"cluster": "other"},
        ],
    )
    with pytest.raises(ValueError, match="cluster for task a in round 1"):
        runs.versus(A, B)
