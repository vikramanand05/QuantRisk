import numpy as np
import pytest

from quantrisk.optimization.allocation import allocate
from quantrisk.portfolio.book import (
    Assumptions,
    expected_loss,
    exposure,
    generate,
    hhi,
    summary,
    validate,
)


def test_draw():
    assert exposure(60, 100, 0.5) == 80


def test_overlimit():
    assert exposure(120, 100, 0.5) == 120


def test_no_draw():
    assert exposure(0, 100, 0) == 0 and exposure(0, 100, 1) == 100


def test_el():
    assert expected_loss(0.05, 0.4, 1000) == pytest.approx(20, abs=1e-12)


def test_bounds():
    assert expected_loss(1, 1, 20) == 20 and expected_loss(0, 0.6, 100) == 0


@pytest.mark.parametrize(
    "x",
    [
        (-0.1, 0.5, 10),
        (1.1, 0.4, 20),
        (0.3, 1.1, 20),
        (0.3, -0.2, 40),
        (0.3, 0.2, -1),
        (np.nan, 0.3, 2),
    ],
)
def test_bad_risk(x):
    with pytest.raises(ValueError):
        expected_loss(*x)


def test_concentration():
    assert hhi([1, 1]) == 0.5 and hhi([3, 0]) == 1


def test_bad_ccf():
    with pytest.raises(ValueError):
        exposure(20, 100, 1.1)


def test_book():
    p = generate()
    assert (
        len(p) == 10000
        and p.id.is_unique
        and np.isclose(sum(s["el"] for s in summary(p)["segment"].values()), p.el.sum())
    )


def test_constant():
    p = generate(Assumptions(n=50, lgd=(0.4,) * 3, lgd_precision=0))
    assert (p.lgd == 0.4).all()


def test_invalid_rho():
    with pytest.raises(ValueError):
        generate(Assumptions(n=10, rho=(2,) * 3))


def test_duplicate_book():
    p = generate(Assumptions(n=20))
    p["id"] = 1
    with pytest.raises(ValueError):
        validate(p)


def test_allocation():
    w = allocate([0.01, 0.03, 0.1])
    assert np.isclose(w.sum(), 1) and 0.600001 > w[0] > w[1] > w[2]


def test_infeasible():
    with pytest.raises(ValueError):
        allocate([0.01, 0.05], 0.4)
