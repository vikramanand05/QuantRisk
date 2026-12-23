import numpy as np
import pandas as pd
from scipy.optimize import check_grad

from quantrisk.credit.model import features, numpy_mle, objective, split
from quantrisk.data.prepare import FIELDS
from quantrisk.validation.metrics import Calibrator, assess, psi


def test_loglike():
    assert np.isclose(
        objective(np.zeros(1), np.ones((3, 1)), np.array([1, 0, 0]))[0], 3 * np.log(2)
    )


def test_tail():
    assert objective(np.array([1000]), np.ones((1, 1)), np.zeros(1))[0] == 1000


def test_gradient():
    x = np.arange(12).reshape(6, 2) / 10
    y = np.arange(6) % 2
    assert (
        check_grad(lambda b: objective(b, x, y)[0], lambda b: objective(b, x, y)[1], np.ones(2))
        < 1e-6
    )


def test_intercept():
    assert np.isclose(numpy_mle(np.ones((4, 1)), np.array([0, 0, 0, 1]))[0][0], -np.log(3))


def test_disjoint():
    ids = split(np.arange(1000) % 2)
    assert len(set(np.concatenate(ids))) == sum(map(len, ids)) == 1000


def test_leakage():
    x = pd.DataFrame(np.ones((2, len(FIELDS))), columns=FIELDS)
    pd.testing.assert_frame_equal(features(x), features(x.assign(default=[1, 0], ID=[42, 1])))


def test_psi():
    a = np.arange(100)
    assert psi(a, a) == 0 < psi(a, a + 55)


def test_rank():
    r = assess([0, 0, 1, 1], np.array([0.1, 0.3, 0.6, 0.8]), 10)
    assert r["auc"] == r["ks"] == r["gini"] == 1 and r["confusion"] == [[2, 0], [0, 2]]


def test_calibration():
    p = np.linspace(0.01, 0.99, 100)
    for method in ["isotonic", "platt"]:
        q = Calibrator(method).fit(p, p > 0.5).predict(p)
        assert (np.diff(q) >= 0).all() and q.min() > 0 and q.max() < 1
