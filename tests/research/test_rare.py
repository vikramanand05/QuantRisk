import numpy as np
import pytest

from quantrisk.research.rare import METHODS, Event, estimate


@pytest.mark.parametrize("k", [1, 5, 10])
def test_integrals(k):
    e = Event(10, k, 0.18, 0.36)
    r = e.verify()
    assert r["order"] == pytest.approx(r["factor"], rel=1e-8)
    if k == 1:
        assert r["factor"] < 1 - 0.82**10


def test_single_name():
    assert Event(1, 1, 0.07, 0.23).verify()["factor"] == pytest.approx(0.07)
    with pytest.raises(ValueError):
        Event(threshold=1001)


@pytest.mark.parametrize("method", METHODS)
def test_estimators(method):
    e = Event()
    ref = e.verify()["order"]
    vals = np.array([estimate(e, method, 12, k) for k in range(24)])
    assert abs(vals.mean() - ref) < max(5 * vals.std(ddof=1) / np.sqrt(len(vals)), 1e-9)
    assert estimate(e, method, 12, 0) == vals[0]


def test_identity_and_variance():
    e = Event()
    assert estimate(e, "tilted", 10, 40, 0) == estimate(e, "plain", 10, 40)

    def sd(method):
        return np.std([estimate(e, method, 11, k) for k in range(32)])

    assert sd("tilted_conditional") < sd("plain") / 5
