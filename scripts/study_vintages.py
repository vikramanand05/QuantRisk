"""Compare paired nowcasts against the fixed revised evaluation panel."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from quantrisk.econometrics.study import evaluate, one_step
from quantrisk.research.vintage import KEYS, history
from scripts.fetch_vintages import ROOT, URL

OUT = Path("reports/current/v2")


def run():
    Path("reports/current/v2").mkdir(parents=True, exist_ok=True)
    frozen = pd.read_csv("reports/reference/expanding.csv")
    revised = pd.read_csv(
        "reports/v2/revised_inputs.csv", index_col="quarter", float_precision="round_trip"
    )
    revised.index = pd.PeriodIndex(revised.index, freq="Q")
    pinned = Path("reports/v2/vintages.json")
    expected = json.loads(pinned.read_text()) if pinned.exists() else None
    provenance = {}
    rows = []
    seconds = {"alfred": 0.0, "revised": 0.0}
    for q in pd.period_range("2011Q2", "2025Q4", freq="Q"):
        day = str(q.end_time.date())
        raw = {}
        for key in KEYS:
            file = ROOT / f"{key}_{day}.csv"
            raw[key] = file.read_bytes()
            provenance[file.name] = {
                "sha256": hashlib.sha256(raw[key]).hexdigest(),
                "url": f"{URL}?id={key}&vintage_date={day}",
                "downloaded": file.with_suffix(".utc").read_text(),
            }
            if (
                expected is not None
                and expected[file.name]["sha256"] != provenance[file.name]["sha256"]
            ):
                raise ValueError(f"ALFRED snapshot changed {file.name}")
        available = history(raw, q)
        final = revised.loc[available.index]
        for source, d in [("alfred", available), ("revised", final)]:
            start = perf_counter()
            predictions = one_step(d)
            seconds[source] += perf_counter() - start
            for model, (point, lo, hi) in predictions.items():
                rows.append(
                    {
                        "quarter": str(q),
                        "as_of": day,
                        "last_input": str(d.index[-1]),
                        "panel": source,
                        "model": model,
                        "actual": revised.y[q],
                        "prediction": point,
                        "low": lo,
                        "high": hi,
                        "y_lag": d.y.iloc[-1],
                        "u_lag": d.u.iloc[-1],
                        "r_lag": d.r.iloc[-1],
                    }
                )
    df = pd.DataFrame(rows)
    check = df[df.panel == "revised"].merge(frozen, on=["quarter", "model"], validate="one_to_one")
    if len(check) != len(rows) // 2:
        raise ValueError("Unmatched revised forecasts")
    np.testing.assert_allclose(check.actual_x, check.actual_y, atol=1e-10, rtol=0)
    gap = float(np.max(abs(check.prediction_x - check.prediction_y)))
    if gap > 1e-4:
        raise ValueError(f"Revised forecast drift {gap}")
    result = {
        "seconds": seconds,
        "max_prediction_gap_pp": gap,
        "metrics": {k: evaluate(g) for k, g in df.groupby("panel")},
    }
    df.to_csv(OUT / "nowcasts.csv", index=False)
    for name, obj in [("vintages", provenance), ("comparison", result)]:
        (OUT / (name + ".json")).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
