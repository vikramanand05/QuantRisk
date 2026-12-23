import numpy as np
import pandas as pd
import pytest

from quantrisk.econometrics.study import design, evaluate, load, one_step, origins


def panel():
    return pd.DataFrame(
        np.random.default_rng(3).normal(size=(60, 3)).cumsum(axis=0),
        index=pd.period_range("2000Q1", periods=60, freq="Q"),
        columns=["y", "u", "r"],
    )


def test_lag():
    d = panel()
    x = design(d)
    assert x.iloc[-1].y_lag == d.y.iloc[-2] and x.iloc[-1].du == d.u.diff().iloc[-2]


def test_windows():
    d = panel()
    for q, h in origins(d, "2010Q1", "2012Q1", 32):
        assert len(h) == 32 and h.index[-1] == q - 1


def test_expanding():
    assert [len(h) for q, h in origins(panel(), "2010Q1", "2010Q2")] == [40, 41]


def test_leakage():
    d = panel()

    def first():
        return one_step(next(origins(d, "2010Q1", "2010Q1"))[1])

    a = first()
    d.loc["2010Q1":] = 400.0
    assert first() == a


def test_intervals():
    d = panel()
    out = one_step(d)
    assert out["Persistence"][0] == d.y.iloc[-1] and len(out) == 9
    assert all(lo <= p <= hi for p, lo, hi in out.values())


def test_units():
    r = evaluate(
        pd.DataFrame(
            {
                "model": ["Persistence"],
                "actual": [3.0],
                "prediction": [3.2],
                "low": [2.0],
                "high": [4.0],
            }
        )
    )["Persistence"]
    assert np.isclose(r["bias_bp"], 20) and r["coverage"] == 1


def test_short():
    with pytest.raises(ValueError):
        list(origins(panel(), "2002Q1", "2003Q1"))


def test_real_reference():
    from pathlib import Path

    if not Path("data/processed/us.parquet").exists():
        pytest.skip("Run ingestion")
    a = load("us").y.diff().loc["2008":"2025"]
    assert len(a) == 72 and abs(a.abs().mean() * 100 - 15.44) < 0.5
