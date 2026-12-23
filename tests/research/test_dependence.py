import numpy as np
import pandas as pd
import pytest
from scipy.integrate import quad
from scipy.stats import chi2, norm, t

from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.research.dependence import asrf, basel_revolving, loadings, simulate
from quantrisk.research.uncertainty import intervals, pairs
from quantrisk.simulation.engine import simulate_portfolio_losses


def book(n=40):
    return generate(Assumptions(n=n))


def test_capital():
    b = book()
    s = basel_revolving(b)
    assert s["capital"] == pytest.approx(
        np.sum(
            b.lgd
            * b.ead
            * (norm.cdf((norm.ppf(b.pd) + 0.2 * norm.ppf(0.999)) / np.sqrt(0.96)) - b.pd)
        )
    )
    assert s["es"] > s["var"] > s["el"]
    assert asrf(b.assign(rho=0))["es"] == pytest.approx(b.el.sum())
    with pytest.raises(ValueError):
        asrf(b.assign(rho=1))


def test_crn_and_covariance():
    b = book()
    np.testing.assert_array_equal(
        simulate(b, 513, batch=31)[0], simulate_portfolio_losses(b, 513)[0]
    )
    a = loadings(b, 0.6)
    cov = a @ a.T + np.diag(1 - b.rho)
    assert np.linalg.eigvalsh(cov).min() > 0
    np.testing.assert_allclose(np.diag(cov), 1)
    assert cov[0, 1] == pytest.approx(
        np.sqrt(b.rho[0] * b.rho[1]) * (1 if b.sector[0] == b.sector[1] else 0.6)
    )
    with pytest.raises(ValueError):
        simulate(b, global_share=1.1)


@pytest.mark.parametrize("df", [None, 5])
def test_joint_and_marginal(df):
    b = book(2).assign(pd=0.1, rho=0.0, lgd=1.0, limit=1.0, balance=1.0, ead=1.0, el=0.1)
    x, m = simulate(b, 120000, df=df, batch=4096)
    # Independence of normals does not imply independence after shared scaling.
    joint = (
        0.01
        if df is None
        else quad(
            lambda s: chi2.pdf(s, df) * norm.cdf(t.ppf(0.1, df) * np.sqrt(s / df)) ** 2, 0, np.inf
        )[0]
    )
    assert abs((x == 2).mean() - joint) < 0.0017
    np.testing.assert_allclose(m, 0.1, atol=0.004)


def test_atom_intervals():
    a = intervals(np.ones(1000), reps=10)
    assert a["es_ci"] == a["var_ci"] == [1, 1]
    with pytest.raises(ValueError):
        intervals([1, 2])
    r = intervals(np.arange(1000), 0.95, reps=100)
    assert r["var_ci"][0] < 949 < r["var_ci"][1]
    assert r["es_ci"][0] < 974.5 < r["es_ci"][1]


def test_pairs():
    d = pd.DataFrame({"a": np.tile([-1, 1], 200)})
    y = np.tile([0, 1, 0, 1, 0, 0, 1, 1], 50)
    r = pairs(d, y, 100)
    assert r["a"]["beta"] == pytest.approx(np.log(3))
    assert r["a"]["boot"][0] < np.log(3) < r["a"]["boot"][1]
    assert r == pairs(d, y, 100)
