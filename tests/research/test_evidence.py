import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantrisk.research.migration import ecl, path
from quantrisk.research.vintage import KEYS

BASE = Path("reports/v2")


def load(name):
    return json.loads((BASE / name).read_text())


def test_snapshot_coverage_and_pairing():
    data = pd.read_csv(BASE / "nowcasts.csv")
    meta = load("vintages.json")
    assert len(meta) == 177
    assert len(data) == 59 * 9 * 2
    assert len(data.drop_duplicates(["quarter", "model", "panel"])) == len(data)
    for quarter, g in data.groupby("quarter"):
        q = pd.Period(quarter, freq="Q")
        day = str(q.end_time.date())
        assert set(g.as_of) == {day} and set(g.last_input) == {str(q - 1)}
        assert g.actual.nunique() == 1 and g.model.nunique() == 9 and len(g) == 18
        for k in KEYS:
            record = meta[f"{k}_{day}.csv"]
            assert len(record["sha256"]) == 64
            assert record["url"].endswith(f"id={k}&vintage_date={day}")
    summary = load("comparison.json")["metrics"]
    for (panel, model), g in data.groupby(["panel", "model"]):
        assert summary[panel][model]["mae_bp"] == pytest.approx(
            100 * (g.actual - g.prediction).abs().mean()
        )
    piv = data[data.model == "Persistence"].pivot(
        index="quarter", columns="panel", values="prediction"
    )
    assert (piv.alfred != piv.revised).sum() == 49


def test_pairs_vs_frozen_mle_and_mc():
    s = load("tail.json")
    old = load("../reference/credit.json")["mle"]["coefficients"]
    for k, v in s["coefficients"].items():
        assert v["beta"] == pytest.approx(old[k]["beta"], abs=1e-9)
    base = load("../reference/audit.json")["mc"]
    for metric in ["var", "es"]:
        for a in ["99", "999"]:
            assert s["models"]["Gaussian"]["0." + a][metric] == pytest.approx(
                base[metric + a], abs=1e-6
            )


def test_independent_pv_via_matrix_powers():
    m = load("methods.json")["migration"]
    matrices, weights, g, ead, lgd, rate = m["inputs"]
    expected = 0.0
    for p, w in zip(matrices, weights):
        p = np.array(p)
        for year, (x, l) in enumerate(zip(ead, lgd)):
            f = np.linalg.matrix_power(p[:-1, :-1], year)[g] @ p[:-1, -1]
            expected += w * f * l * x / (1 + rate) ** (1 + year)
    assert expected == pytest.approx(m["stage2"]["weighted"])
    assert expected == pytest.approx(ecl(*m["inputs"])["weighted"])
    np.testing.assert_allclose(m["states"], path(matrices[0], g, len(ead)))
