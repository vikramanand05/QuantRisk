import numpy as np
import pandas as pd
import pytest

from quantrisk.config import limit
from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.simulation.engine import simulate_portfolio_losses
from quantrisk.simulation.risk import tail
from scripts.audit import moments


def test_independent_variance():
    p = generate(Assumptions(n=1000, rho=(0.0,) * 3))
    _, sd = moments(p)
    expected = np.sqrt((p.pd * (1 - p.pd) * (p.lgd * p.ead) ** 2).sum())
    assert sd == pytest.approx(expected, rel=1e-11)


def test_diversification():
    p = generate(Assumptions(n=100, rho=(0.0,) * 3))

    def repeated(n):
        book = pd.concat([p] * n, ignore_index=True)
        book["id"] = np.arange(len(book))
        book[["ead", "limit", "balance", "el"]] /= n
        return moments(book)

    x, y = repeated(1)
    u, v = repeated(4)
    assert x == pytest.approx(u) and y == pytest.approx(2 * v)


def test_dependence_floor():
    p = generate(Assumptions(n=200))
    sds = []
    for rho in [0, 0.12, 0.36]:
        p["rho"] = rho
        mu, sd = moments(p)
        assert mu == pytest.approx(p.el.sum(), rel=1e-11)
        sds.append(sd)
    assert sds[0] < sds[1] < sds[2]


def test_annual_endpoints():
    p = generate(Assumptions(n=25))
    p["pd"] = np.arange(len(p)) % 2
    p["el"] = p.pd * p.lgd * p.ead
    x, c, _ = simulate_portfolio_losses(p, 200)
    np.testing.assert_allclose(x, p.el.sum(), rtol=1e-12)
    assert np.all(c == 12)


def test_random_tail_identity():
    rng = np.random.default_rng(94)
    x = np.round(rng.exponential(size=5000), 1)
    for q in [0.5, 0.9, 0.95, 0.99, 0.999]:
        _, es = tail(x, q)
        assert es == pytest.approx(np.sort(x)[int(len(x) * q) :].mean(), rel=1e-10)


def test_negative_limits(monkeypatch):
    monkeypatch.setenv("TEST_JOB_LIMIT", "-1")
    with pytest.raises(ValueError):
        limit("TEST_JOB_LIMIT", 3)
