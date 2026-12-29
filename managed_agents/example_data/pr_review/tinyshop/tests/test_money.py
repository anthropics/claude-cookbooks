import pytest
from tinyshop.money import format_cents, rate_of, split_evenly


def test_rate_of_rounds_half_up():
    assert rate_of(1000, 8) == 80
    assert rate_of(150, 1) == 2
    assert rate_of(149, 1) == 1


def test_split_adds_up():
    assert split_evenly(100, 3) == [34, 33, 33]
    with pytest.raises(ValueError):
        split_evenly(100, 0)


def test_format_cents():
    assert format_cents(1234) == "12.34"
    assert format_cents(-5) == "-0.05"
