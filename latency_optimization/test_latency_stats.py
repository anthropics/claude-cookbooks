"""Regression checks for the latency cookbook's HTML and text output."""

from latency_stats import table


def test_table_aligns_values_by_column_name():
    rows = [{"model": "A", "p90 s": 3.5}, {"p90 s": 1.2, "model": "B"}]
    result = table(rows)

    assert "<tr><td>B</td><td>1.2s</td></tr>" in result.data
    assert repr(result).splitlines()[-1].split() == ["B", "1.2s"]
