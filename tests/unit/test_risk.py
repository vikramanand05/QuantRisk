import numpy as np
import pytest

from quantrisk.simulation.risk import risk, tail


def test_fraction():
    assert np.allclose(tail([0, 1, 2, 10], 0.625), [2, 11 / 1.5])


def test_ties():
    assert tail([0, 0, 2, 2, 7], 0.6) == (2.0, 4.5)


def test_inverse():
    assert tail([0, 0, 0, 20], 0.75) == (0.0, 20.0)


def test_rare():
    assert tail([1, 1, 2], 0.999) == (2.0, 2.0)


def test_undefined():
    with pytest.raises(ValueError):
        tail([], 1.0)


def test_ul():
    r = risk([0, 2], [0, 1], 2, 0)
    assert r["ul"] == 1 and r["mean"] == 1 and r["exceedance"] == 0.5 and r["default_rate"] == 0.25


def test_end():
    a = np.arange(1000.0)
    r = risk(a, a, 1000, 800)
    assert (
        r["convergence"][-1]["var99"] == r["var99"]
        and r["var99_ci"][0] <= r["var99"] <= r["var99_ci"][1]
    )
