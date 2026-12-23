"""Coverage diagnostic with an analytic exponential tail, independent of the portfolio."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np

from quantrisk.research.uncertainty import intervals


def run():
    Path("reports/current/v2").mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    truth = -np.log(0.01)
    rng = np.random.default_rng(517)
    hits = []
    for k in range(200):
        result = intervals(rng.exponential(size=5000), 0.99, 200, k)
        hits.append(
            [
                lo <= target <= hi
                for (lo, hi), target in zip(
                    [result["var_ci"], result["es_ci"], result["es_normal"]],
                    [truth, truth + 1, truth + 1],
                )
            ]
        )
    out = {
        "n": 5000,
        "reps": 200,
        "resamples": 200,
        "alpha": 0.99,
        "level": 0.95,
        "var": truth,
        "es": truth + 1,
        "seconds": perf_counter() - start,
        "coverage": dict(zip(["rank", "bootstrap", "normal"], np.mean(hits, axis=0))),
    }
    Path("reports/current/v2/coverage.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    run()
