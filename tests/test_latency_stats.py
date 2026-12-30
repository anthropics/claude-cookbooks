"""Offline checks for point estimates and paired redraws in the latency cookbook."""

import json
from dataclasses import dataclass

import numpy as np
import pytest

from latency_optimization.latency_stats import Sweep


@dataclass(frozen=True)
class Setting:
    name: str

    @property
    def order(self):
        return self.name

    def dollars(self, row):
        return row["secs"] / 10


@pytest.fixture
def log(tmp_path):
    path = tmp_path / "results.jsonl"
    with path.open("w") as f:
        for rnd in range(3):
            for name, scale in (("base", 1), ("fast", 0.5)):
                for task, secs in enumerate((1, 2, 6, 8)):
                    record = {
                        "name": name,
                        "round": rnd,
                        "task": task,
                        "type": "quote",
                        "level": "easy" if task < 3 else "hard",
                        "cluster": task,
                        "secs": (secs + rnd) * scale,
                        "call_secs": [(secs + rnd) * scale],
                        "call_first_token_secs": [secs * scale / 2],
                        "call_first_visible_secs": [secs * scale / 2],
                        "correct": task != 1,
                    }
                    print(json.dumps(record), file=f)
    return path


@pytest.mark.parametrize("metric", ["p50", "p90", "first token p50", "first token p90"])
def test_value_before_and_after_redraws(log, metric):
    sweep = Sweep(log, Setting, draws=20)
    base = Setting("base")
    expected = Sweep(log, Setting, draws=20).stat(base, metric, level="easy")

    value = sweep.value(base, metric, level="easy")
    assert value == expected[:, 0].mean()
    assert next(iter(sweep._memo.values())).shape == (3, 1)

    np.testing.assert_array_equal(sweep.stat(base, metric, level="easy"), expected)
    assert sweep.value(base, metric, level="easy") == value


def test_point_estimates_preserve_paired_intervals(log):
    sweep = Sweep(log, Setting, draws=20)
    base, fast = sweep.settings
    assert sweep.value(fast, "p50") == 3.5
    assert sweep.value(base, "correct") == pytest.approx(5 / 6)
    assert sweep.versus(fast, base) == Sweep(log, Setting, draws=20).versus(fast, base)
