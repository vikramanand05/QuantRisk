import json
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import numpy as np

from quantrisk.research.migration import ecl, impaired, path, simulate_states
from quantrisk.research.rare import Event, benchmark


def run():
    Path("reports/current/v2").mkdir(parents=True, exist_ok=True)
    event = Event()
    start = perf_counter()
    reference = event.verify()
    result = {
        "event": asdict(event),
        "reference": reference,
        "integration_ms": 1000 * (perf_counter() - start),
        "reps": 64,
    }
    result["methods"] = {str(2**p): benchmark(event, p, 64) for p in [10, 13]}
    base = [
        [0.91, 0.08, 0.009, 0.001],
        [0.04, 0.84, 0.10, 0.02],
        [0.01, 0.09, 0.78, 0.12],
        [0, 0, 0, 1],
    ]
    stress = [
        [0.85, 0.12, 0.025, 0.005],
        [0.02, 0.75, 0.17, 0.06],
        [0, 0.05, 0.7, 0.25],
        [0, 0, 0, 1],
    ]
    start = perf_counter()
    states = path(base, 1, 5)
    ms = 1000 * (perf_counter() - start)
    start = perf_counter()
    draws = simulate_states(base, 1, 5, 1000000)
    sim_ms = 1000 * (perf_counter() - start)
    args = ([base, stress], [0.75, 0.25], 1, [100000, 85000, 70000, 50000, 30000], [0.45] * 5, 0.05)
    start = perf_counter()
    short = ecl(*args, stage=1)
    life = ecl(*args)
    bad = impaired(100000, [20000, 15000, 10000], 0.05)
    ecl_ms = 1000 * (perf_counter() - start)
    result["migration"] = {
        "inputs": args,
        "states": states.tolist(),
        "draws": draws.tolist(),
        "n": 1000000,
        "constant_pd": 1 - 0.98**5,
        "max_gap": np.abs(states - draws).max(),
        "matrix_ms": ms,
        "sim_ms": sim_ms,
        "stage1": short,
        "stage2": life,
        "stage3": bad,
        "ecl_ms": ecl_ms,
    }
    Path("reports/current/v2/methods.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run()
