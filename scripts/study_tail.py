"""Run the full book and UCI parameter experiments."""

import json
import platform
from pathlib import Path
from time import perf_counter

import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from quantrisk.credit.model import features, split
from quantrisk.data.prepare import load
from quantrisk.portfolio.book import generate
from quantrisk.research.dependence import asrf, simulate
from quantrisk.research.uncertainty import intervals, pairs

OUT = Path("reports/current/v2")


def run():
    Path("reports/current/v2").mkdir(parents=True, exist_ok=True)
    b = generate()
    result = {
        "python": platform.python_version(),
        "system": platform.platform(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "n": 100000,
        "seed": 17,
        "reps": 500,
        "names": len(b),
        "ead": b.ead.sum(),
        "models": {},
    }
    for name, book, g, df in [
        ("Gaussian", b, 1, None),
        ("Revolving", b.assign(rho=0.04), 1, None),
        ("Student5", b, 1, 5),
        ("Sector", b, 0.6, None),
    ]:
        start = perf_counter()
        x, margins = simulate(book, result["n"], result["seed"], global_share=g, df=df)
        sim = perf_counter() - start
        row = {
            "seconds": sim,
            "global_share": g,
            "df": df,
            "mean": x.mean(),
            "se": x.std(ddof=1) / np.sqrt(len(x)),
            "average_pd": margins.mean(),
            "input_pd": b.pd.mean(),
            "mar_max_z": float(
                np.max(np.abs(margins - b.pd) / np.sqrt(b.pd * (1 - b.pd) / len(x)))
            ),
        }
        if name == "Gaussian":
            base = json.loads(Path("reports/reference/audit.json").read_text(encoding="utf-8-sig"))[
                "mc"
            ]
            np.testing.assert_allclose(x.mean(), base["mean"], rtol=1e-10)
        for alpha in (0.99, 0.999):
            start = perf_counter()
            stats = intervals(x, alpha, result["reps"])
            stats["ci_seconds"] = perf_counter() - start
            if g == 1 and df is None:
                start = perf_counter()
                stats["asrf"] = asrf(book, alpha)
                stats["asrf_seconds"] = perf_counter() - start
            if name == "Gaussian":
                np.testing.assert_allclose(
                    [stats["var"], stats["es"]],
                    [base[k + str(round(alpha * 1000)).rstrip("0")] for k in ("var", "es")],
                    rtol=1e-10,
                )
            row[str(alpha)] = stats
        result["models"][name] = row
        print(name, sim, x.mean(), flush=True)
    d = load("uci")
    tr = split(d.default.to_numpy())[0]
    start = perf_counter()
    result["coefficients"] = pairs(features(d.iloc[tr]), d.default.to_numpy()[tr], result["reps"])
    result["pairs_seconds"] = perf_counter() - start
    (OUT / "tail.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
