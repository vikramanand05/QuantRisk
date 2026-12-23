"""Orthogonal deterministic integration check against the Monte Carlo implementation."""

import json
from pathlib import Path

import joblib
import numpy as np
from scipy.special import ndtr, ndtri, roots_hermitenorm
from sklearn.metrics import brier_score_loss, roc_auc_score

from quantrisk.credit.model import features, predict, split
from quantrisk.data.download import URLS, digest, fetch
from quantrisk.data.prepare import load
from quantrisk.optimization.allocation import allocate
from quantrisk.portfolio.book import generate, summary
from quantrisk.simulation.engine import simulate_portfolio_losses
from quantrisk.simulation.risk import risk


def moments(p, order=80):
    x, w = roots_hermitenorm(order)
    w = w / np.sqrt(2 * np.pi)
    a = p.rho.to_numpy()
    cost = (p.lgd * p.ead).to_numpy()
    thresholds = ndtri(p.pd.to_numpy())
    probabilities = ndtr((thresholds - x[:, None] * np.sqrt(a)) / np.sqrt(1 - a))
    mean = probabilities @ cost
    second = mean**2 + (probabilities * (1 - probabilities)) @ (cost**2)
    return float(w @ mean), float(np.sqrt(w @ second - (w @ mean) ** 2))


def audit():
    root = Path("artifacts")
    declared = json.loads(Path("data/manifest.json").read_text())
    for k in URLS:
        assert fetch(k)["sha256"] == declared[k]["sha256"]
    folder = Path("data/processed")
    for name, sha in json.loads((folder / "checksums.json").read_text()).items():
        assert digest((folder / name).read_bytes()) == sha
    p = generate()
    mean, sd = moments(p)
    assert abs(mean - p.el.sum()) < 0.0001
    l, c, _m = simulate_portfolio_losses(p, 100000)
    result = risk(l, c, len(p), 2 * mean)
    z = (result["mean"] - mean) / result["mean_se"]
    assert abs(z) < 5
    seg = p.groupby("segment")[["el", "ead"]].sum()
    w = allocate((seg.el / seg.ead).values)
    d = load("uci")
    x = features(d)
    tr, _, _, _, te = split(d.default.values)
    a = set(map(tuple, x.iloc[tr].to_numpy()))
    collisions = sum(tuple(row) in a for row in x.iloc[te].to_numpy())
    kept = te[np.array([tuple(row) not in a for row in x.iloc[te].to_numpy()])]
    prob = predict(joblib.load(root / "credit.joblib"), d.iloc[kept])
    clean = {
        name: {
            "auc": float(roc_auc_score(d.default.iloc[kept], score)),
            "brier": float(brier_score_loss(d.default.iloc[kept], score)),
        }
        for name, score in prob.items()
    }
    print(clean)
    back = load("us").loc["2007Q4":"2025Q4"].y.to_numpy()
    bp = float(np.mean(np.abs(np.diff(back))) * 100)
    assert len(back) == 73
    out = {
        "bench_bp": bp,
        "quadrature_mean": mean,
        "quadrature_sd": sd,
        "mc": result,
        "z": z,
        "book": summary(p),
        "allocation": dict(zip(seg.index, w.tolist())),
        "holdout_feature_overlap": collisions,
        "unique_ids": bool(d.index.is_unique),
    }
    out["unmatched_holdout"] = clean
    (root / "audit.json").write_text(json.dumps(out, indent=2, allow_nan=False))
    print(mean, sd, result["mean"], result["ul"], z, collisions, bp)


if __name__ == "__main__":
    audit()
