import numpy as np
import pytest
from scipy.special import ndtr, ndtri

from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.simulation.engine import conditional, from_shocks
from quantrisk.simulation.engine import simulate_portfolio_losses as run


def book(n=100):
    return generate(Assumptions(n=n))


def test_seed():
    a = book()
    for x, y in zip(run(a, 333, batch=20), run(a, 333, batch=19)):
        np.testing.assert_array_equal(x, y)


def test_marginal():
    a = book(1)
    a["pd"] = 0.1
    a["el"] = 0.1 * a.ead * a.lgd
    _, c, _ = run(a, 50000, batch=500)
    assert abs(c.mean() - 0.1) < 5 * np.sqrt(0.09 / 50000)


def test_analytical():
    a = book()
    loss, _, _ = run(a, 30000)
    assert abs(loss.mean() - a.el.sum()) < 5 * loss.std() / np.sqrt(len(loss))


def test_clustering():
    a = book(300)
    x, c, m = run(a, 10000)
    y, d, _ = run(a, 10000, independent=True)
    assert x.std() > y.std() and c.std() > d.std() and np.corrcoef(m, c)[0, 1] < -0.4


def test_conditional():
    assert np.isclose(conditional(0.1, 0.2, -1), ndtr((ndtri(0.1) + np.sqrt(0.2)) / np.sqrt(0.8)))
    assert conditional(0.1, 0.2, -1) > conditional(0.1, 0.2, 1)


def test_perfect():
    assert conditional(0.5, 1.0, -1) == 1 and conditional(0.5, 1.0, 0) == 0


def test_independent():
    np.testing.assert_allclose(conditional([0, 0.4, 1], 0, 2), [0, 0.4, 1])


def test_shocks():
    assert (
        from_shocks(
            np.array([0.5, 0.5]), np.array([0.0, 1.0]), np.array([1.0, 3.0]), [-1.0], [[1.0, 1.0]]
        )[0]
        == 3
    )


def test_batch():
    with pytest.raises(ValueError):
        run(book(), 100, batch=0)
