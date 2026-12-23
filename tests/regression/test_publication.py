import numpy as np
import pytest

from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.research.dependence import simulate
from quantrisk.simulation.engine import from_shocks, simulate_portfolio_losses
from scripts.verify_claims import REF, check_forecasts, check_times, read


@pytest.mark.parametrize("engine", ["numpy", "cpp"])
@pytest.mark.parametrize("pd,lgd", [(0.0, 0.5), (1.0, 0.0), (1.0, 1.0)])
def test_deterministic_endpoints(engine, pd, lgd):
    if engine == "cpp":
        pytest.importorskip("_quant", exc_type=ImportError)
    p = generate(Assumptions(n=21)).assign(pd=pd, lgd=lgd)
    p["el"] = p.ead * pd * lgd
    x, c, _ = simulate_portfolio_losses(p, 101, engine=engine, batch=13)
    np.testing.assert_allclose(x, p.el.sum(), rtol=1e-12)
    assert np.all(c == pd * len(p))


@pytest.mark.parametrize("df", [None, 5])
def test_sector_streams_and_boundaries(df):
    b = generate(Assumptions(n=67))
    b.loc[:1, "pd"] = [0.0, 1.0]
    b["el"] = b.pd * b.lgd * b.ead
    a, m = simulate(b, 501, global_share=0.6, df=df, batch=8)
    x, _ = simulate(b, 501, global_share=0.6, df=df, batch=51)
    np.testing.assert_array_equal(m[:2], [0.0, 1.0])
    np.testing.assert_array_equal(a, x)


@pytest.mark.parametrize("rho,eps", [(1.01, [[0]]), (0.5, [[0, 1]]), (0.4, [[np.nan]])])
def test_shared_shock_rejection(rho, eps):
    with pytest.raises(ValueError):
        from_shocks([0.1], [rho], [10.0], [0], eps)


def test_archive_timing_recalculation():
    d = read(REF / "benchmarks.json")
    assert check_times(d)[10**9][-1] == pytest.approx(2.70, abs=0.005)
    d["rows"][-1]["times"] = [1, 1, 1]
    with pytest.raises(AssertionError):
        check_times(d)


def test_forecast_target_alignment():
    check_forecasts(False)
