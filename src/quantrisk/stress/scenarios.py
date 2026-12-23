"""Synthetic annual snapshots along exogenous quarterly macro paths."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit, logit

from quantrisk.data.prepare import load
from quantrisk.portfolio.book import exposure, generate, validate
from quantrisk.simulation.engine import native_available, simulate_portfolio_losses
from quantrisk.simulation.risk import risk


@dataclass(frozen=True)
class Mapping:
    unemployment: float = 0.26
    rate: float = 0.045
    lgd_per_point: float = 0.025
    ccf_per_point: float = 0.045
    rho_per_point: float = 0.022
    moderate_fraction: float = 0.5


def stressed(p, du, dr, params=Mapping()):
    a = p.copy()
    a["pd"] = expit(logit(a.pd) + params.unemployment * du + params.rate * dr)
    for k, b in [
        ("lgd", params.lgd_per_point),
        ("rho", params.rho_per_point),
        ("ccf", params.ccf_per_point),
    ]:
        a[k] = (p[k] + b * du).clip(0, 1)
    a["ead"] = exposure(a.balance, a.limit, a.ccf)
    a["el"] = a.pd * a.lgd * a.ead
    validate(a)
    return a


def reverse(p, target: float, params: Mapping = Mapping()) -> float | None:
    if target <= 0 or not np.isfinite(target):
        raise ValueError("Positive threshold required")

    def gap(x):
        return float(stressed(p, x, 0, params).el.sum() - target)

    if gap(0) >= 0:
        return 0.0
    if gap(20) < 0:
        return None
    return float(brentq(gap, 0, 20, xtol=1e-8))


def attribution(p, a) -> dict[str, float]:
    start = float(p.el.sum())
    prob = float((a.pd * p.lgd * p.ead).sum())
    severity = float((a.pd * a.lgd * p.ead).sum())
    end = float(a.el.sum())
    return {
        "base": start,
        "pd": prob - start,
        "lgd": severity - prob,
        "ead": end - severity,
        "total": end,
    }


def paths(params: Mapping = Mapping()) -> dict:
    b, s = [load(k)[["u", "r"]] for k in ["baseline", "severe"]]
    if not b.index.equals(s.index) or not 0 <= params.moderate_fraction <= 1:
        raise ValueError("Incompatible paths")
    return {"Baseline": b, "Moderate": b + (s - b) * params.moderate_fraction, "Severe": s}


def run(
    p,
    scenarios: int = 10000,
    seed=17,
    engine="numpy",
    threads=1,
    target=None,
    params=Mapping(),
    quarter: str | None = None,
) -> dict:
    base = float(p.el.sum())
    if target is None:
        target = 3 * base
    macro = paths(params)
    delta = macro["Severe"] - macro["Baseline"]
    q = str(delta.u.idxmax()) if quarter is None else quarter
    results = {}
    for name, d in macro.items():
        rows = []
        for t, row in d.iterrows():
            du, dr = (row - macro["Baseline"].loc[t]).values
            a = stressed(p, du, dr, params)
            rows.append(
                {
                    "quarter": str(t),
                    "u": float(row.u),
                    "r": float(row.r),
                    "du": float(du),
                    "dr": float(dr),
                    "pd": float(np.average(a.pd, weights=a.ead)),
                    "lgd": float(np.average(a.lgd, weights=a.ead)),
                    "ead": float(a.ead.sum()),
                    "el": float(a.el.sum()),
                }
            )
        if q not in {r["quarter"] for r in rows}:
            raise ValueError("Unknown stress quarter")
        point = next(r for r in rows if r["quarter"] == q)
        a = stressed(p, point["du"], point["dr"], params)
        losses, counts, _ = simulate_portfolio_losses(
            a, scenarios, seed, engine=engine, threads=threads
        )
        hist, edges = np.histogram(losses, bins=60)
        results[name] = {
            "path": rows,
            "snapshot": point,
            "attribution": attribution(p, a),
            "segment_el": a.groupby("segment").el.sum().to_dict(),
            "risk": risk(losses, counts, len(a), target),
            "histogram": [edges.tolist(), hist.tolist()],
        }
    grid = [
        {"du": u, "dr": r, "el": float(stressed(p, u, r, params).el.sum())}
        for u in range(7)
        for r in range(-3, 4)
    ]
    return {
        "quarter": q,
        "target": target,
        "reverse_du": reverse(p, target, params),
        "params": asdict(params),
        "grid": grid,
        "results": results,
        "scenarios": scenarios,
        "seed": seed,
        "engine": engine,
        "threads": threads,
    }


if __name__ == "__main__":
    result = run(generate(), engine="cpp" if native_available() else "numpy", threads=4)
    Path("artifacts/stress.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    print(result["quarter"], result["reverse_du"])
    for n, v in result["results"].items():
        print(n, v["snapshot"], v["risk"]["var99"], v["risk"]["es99"])
