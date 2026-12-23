"""Offline checks of published measures. Pass --refit to re-estimate 72 expanding origins."""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from quantrisk.portfolio.book import generate
from quantrisk.research.dependence import basel_revolving
from quantrisk.research.migration import path

V2 = Path("reports/v2")
REF = Path("reports/reference")


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def check_times(data):
    rows = data["rows"]
    if len(rows) != 15 or data["config"]["reps"] != 3:
        raise ValueError("Expected three repetitions and all 15 workloads")
    paired = {}
    for n, s in [(1000, 10000), (10000, 10000), (10000, 100000)]:
        group = [r for r in rows if (r["n"], r["scenarios"]) == (n, s)]
        if [(r["engine"], r["threads"]) for r in group] != [
            ("numpy", 1),
            ("cpp", 1),
            ("cpp", 2),
            ("cpp", 4),
            ("cpp", 8),
        ]:
            raise ValueError("Missing or mismatched thread ladder")
        base = median(group[0]["times"])
        for row in group:
            ts = row["times"]
            if len(ts) != 3 or min(ts) <= 0 or not np.isfinite(ts).all():
                raise ValueError("Invalid timing series")
            np.testing.assert_allclose(
                [row["seconds"], row["speedup"]], [median(ts), base / median(ts)], rtol=1e-10
            )
        for row in group[2:]:
            np.testing.assert_allclose(
                [row[k] for k in ("mean", "var99", "es99")],
                [group[1][k] for k in ("mean", "var99", "es99")],
                rtol=1e-12,
            )
        paired[n * s] = [base, median(group[-1]["times"]), base / median(group[-1]["times"])]
    return paired


def check_forecasts(refit):
    d = pd.read_csv(V2 / "revised_inputs.csv", index_col="quarter", float_precision="round_trip")
    d.index = pd.PeriodIndex(d.index, freq="Q")
    panel = pd.read_csv(REF / "expanding.csv").pivot(
        index="quarter", columns="model", values="prediction"
    )
    q = pd.period_range("2008Q1", "2025Q4", freq="Q")
    np.testing.assert_array_equal(panel.index, q.astype(str))
    np.testing.assert_allclose(panel.Persistence, d.y.loc[q - 1])
    if refit:
        from quantrisk.econometrics.study import walk

        with threadpool_limits(limits=1):
            replay = walk(d).pivot(index="quarter", columns="model", values="prediction")
        np.testing.assert_allclose(replay[panel.columns], panel, rtol=0, atol=1e-4)
    errors = 100 * abs(panel.to_numpy() - d.y.loc[q].to_numpy()[:, None]).mean(axis=0)
    mae = dict(zip(panel.columns, errors, strict=True))
    print(
        f"Revised expanding sample | {len(q)} quarters | persistence {mae['Persistence']:.6f} bp | ARIMA {mae['ARIMA']:.6f} bp | reduction {1 - mae['ARIMA'] / mae['Persistence']:.4%}"
    )
    np.testing.assert_allclose(
        [mae["Persistence"], mae["ARIMA"]], [15.4444444444, 11.0331469334], atol=1e-8
    )


def main(refit=False):
    for name in [REF / "benchmarks.json", Path("results/benchmark.json")]:
        a, b, s = check_times(read(name))[10**9]
        print(f"{name} | 1 billion | NumPy {a:.4f} s | OpenMP (8) {b:.4f} s | {s:.4f}x")
    p = generate()
    np.testing.assert_allclose(p.ead.sum(), read(V2 / "tail.json")["ead"])
    cap = basel_revolving(p)["capital"]
    np.testing.assert_allclose(
        cap, read(V2 / "tail.json")["models"]["Revolving"]["0.999"]["asrf"]["capital"]
    )
    print(f"EAD {p.ead.sum():,.2f} | EL {p.el.sum():,.2f} | 4% ASRF {cap:,.2f}")
    m = read(V2 / "methods.json")["migration"]
    np.testing.assert_allclose(path(m["inputs"][0][0], 1, 5), m["states"])
    check_forecasts(refit)
    inventory = read(V2 / "vintages.json")
    if len(inventory) != 177 or len({v["url"] for v in inventory.values()}) != 177:
        raise ValueError("Vintage inventory")
    files = Path("data/alfred")
    if files.exists():
        for k, v in inventory.items():
            if hashlib.sha256((files / k).read_bytes()).hexdigest() != v["sha256"]:
                raise ValueError(k)
        print("177 raw vintage files verified")
    else:
        print("177 vintage records verified in manifest only")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refit", action="store_true")
    main(**vars(parser.parse_args()))
