import numpy as np
from scipy.special import logit

from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.stress.scenarios import Mapping, attribution, reverse, stressed


def book():
    return generate(Assumptions(n=150))


def test_identity():
    p = book()
    np.testing.assert_allclose(stressed(p, 0, 0).el, p.el)


def test_odds():
    p = book()
    np.testing.assert_allclose(logit(stressed(p, 2, -1).pd) - logit(p.pd), 0.475)


def test_stressed_ccf():
    p = book()
    q = stressed(p, 24, 0)
    assert (q.lgd <= 1).all() and (q.rho <= 1).all() and np.allclose(q.ead, q.limit)


def test_reverse():
    p = book()
    assert abs(reverse(p, stressed(p, 3.75, 0).el.sum()) - 3.75) < 1e-7


def test_unreachable():
    p = book()
    assert reverse(p, p.limit.sum() * 2) is None


def test_already():
    p = book()
    assert reverse(p, 1) == 0


def test_waterfall():
    p = book()
    r = attribution(p, stressed(p, 2, 1))
    assert np.isclose(sum(r[k] for k in ["base", "pd", "lgd", "ead"]), r["total"])


def test_sensitivity():
    p = book()
    assert (
        stressed(p, 2, 0, Mapping(unemployment=0.5)).el.sum()
        > stressed(p, 2, 0).el.sum()
        > p.el.sum()
    )
