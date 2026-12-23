import numpy as np
import pytest
from scipy.special import ndtri

from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.simulation.engine import from_shocks, simulate_portfolio_losses
from quantrisk.simulation.risk import tail

q = pytest.importorskip("_quant", exc_type=ImportError)


def test_shared():
    rng = np.random.default_rng(454)
    p = generate(Assumptions(n=400))
    m, e = rng.normal(size=100), rng.normal(size=(100, 400))
    x = [p.pd.values, p.rho.values, (p.lgd * p.ead).values, m, e]
    np.testing.assert_allclose(q.shared(ndtri(x[0]), *x[1:]), from_shocks(*x), rtol=1e-12)


def test_expected():
    a = generate()
    assert np.isclose(
        q.calculate_expected_loss(a.pd.values, a.lgd.values, a.ead.values), a.el.sum(), rtol=1e-13
    )


def test_native_tail():
    a = np.random.default_rng(42).integers(0, 10, size=501).astype(float)
    for alpha in [0.5, 0.95, 0.999]:
        np.testing.assert_allclose(
            tail(a, alpha), [q.calculate_var(a, alpha), q.calculate_expected_shortfall(a, alpha)]
        )


def test_threads():
    p = generate(Assumptions(n=50))

    def losses(t):
        return simulate_portfolio_losses(p, 10000, threads=t, engine="cpp")[0]

    np.testing.assert_array_equal(losses(1), losses(4))


def test_native_distribution():
    p = generate(Assumptions(n=250))
    a, b = [simulate_portfolio_losses(p, 20000, engine=e)[0] for e in ["numpy", "cpp"]]
    assert abs(a.mean() - b.mean()) < 5 * np.hypot(a.std(), b.std()) / np.sqrt(len(a))
