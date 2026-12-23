"""Render repository figures from benchmark records and independently replayed loss paths."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from quantrisk.portfolio.book import generate
from quantrisk.research.dependence import simulate
from quantrisk.simulation.risk import tail

OUT = Path("results/figures")
REF = Path("reports/reference")
V2 = Path("reports/v2")
NAVY = "#15344F"
TEAL = "#0C817C"
GREY = "#66798A"
LIGHT = "#D9E7EA"
plt.rcParams.update(
    {
        "font.size": 10.5,
        "text.color": NAVY,
        "axes.labelcolor": NAVY,
        "xtick.color": GREY,
        "ytick.color": GREY,
        "axes.edgecolor": LIGHT,
        "axes.titlecolor": NAVY,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.titleweight": "bold",
        "legend.frameon": False,
        "legend.fontsize": 9,
        "lines.linewidth": 2,
        "axes.titlepad": 13,
    }
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def replay():
    book = generate()
    saved = read(V2 / "tail.json")["models"]
    levels = [0.90, 0.95, 0.975, 0.99, 0.995, 0.999]
    result = {}
    for name, df in [("Gaussian", None), ("Student5", 5)]:
        x, _ = simulate(book, 100000, 17, df=df)
        for a in (0.99, 0.999):
            target = saved[name][str(a)]
            np.testing.assert_allclose(tail(x, a), [target["var"], target["es"]], rtol=1e-10)
        ordered = np.sort(x)[::-1]
        idx = np.unique(np.geomspace(1, 20000, 220).astype(int))
        bins = np.arange(0, x.max() + 100000, 100000)
        freq, _ = np.histogram(x, bins=bins)
        result[name] = {
            "n": len(x),
            "bin_usd": 100000,
            "counts": freq.tolist(),
            "rank": idx.tolist(),
            "loss_usd": ordered[idx - 1].tolist(),
            "quantiles": {str(a): tail(x, a)[0] for a in levels},
        }
    Path("results/loss_summary.json").write_text(json.dumps(result, indent=2) + "\n")


def panels(title):
    f, ax = plt.subplots(1, 2, figsize=(12.4, 4.8), layout="constrained")
    f.suptitle(title, fontsize=15, fontweight="bold", x=0.02, ha="left")
    for a in ax:
        a.grid(axis="y", color=LIGHT, linewidth=0.7)
        a.set_axisbelow(True)
        a.tick_params(length=0, pad=6)
    return f, *ax


def save(f, key):
    f.savefig(OUT / f"{key}.png", dpi=190, facecolor="white", bbox_inches="tight", pad_inches=0.18)
    plt.close(f)


def losses():
    d = read(Path("results/loss_summary.json"))
    f, a, b = panels(
        "Annual portfolio losses   /   10,000 synthetic accounts and 100,000 scenarios"
    )
    g = d["Gaussian"]
    x = np.arange(len(g["counts"])) * g["bin_usd"] / 1e6
    a.bar(x, 100 * np.array(g["counts"]) / g["n"], width=0.098, color=TEAL, align="edge")
    r = read(REF / "audit.json")
    for label, key, col, ls in [
        ("EL", "quadrature_mean", NAVY, "-"),
        ("99% VaR", "var99", NAVY, "--"),
        ("99% ES", "es99", GREY, ":"),
    ]:
        v = (r[key] if key in r else r["mc"][key]) / 1e6
        a.axvline(v, color=col, ls=ls, label=f"{label}  {v:.2f}m")
    a.set(
        title="Gaussian loss distribution",
        xlabel="Loss (USD millions)",
        ylabel="Scenarios per USD 100,000 bin (%)",
    )
    a.set_xlim(0, 7)
    a.legend()
    for name, label, col in [("Gaussian", "Gaussian", NAVY), ("Student5", "Student t, 5 df", TEAL)]:
        m = d[name]
        b.semilogy(
            np.array(m["loss_usd"]) / 1e6,
            100 * np.array(m["rank"]) / m["n"],
            label=label,
            color=col,
        )
    b.set(
        title="Upper tail under two copulas",
        xlabel="Loss threshold (USD millions)",
        ylabel="Scenarios at or above threshold (%)",
    )
    b.set_yticks([0.001, 0.01, 0.1, 1, 10], ["0.001", "0.01", "0.1", "1", "10"])
    b.legend()
    save(f, "losses")


def scaling():
    f, a, b = panels("One billion borrower-scenario evaluations   /   Median of three timed runs")
    x = np.arange(5)
    for j, (file, name, col) in enumerate(
        [
            (REF / "benchmarks.json", "Archived", GREY),
            (Path("results/benchmark.json"), "Rerun", TEAL),
        ]
    ):
        r = read(file)["rows"][-5:]
        vals = [np.median(t["times"]) for t in r]
        bars = a.bar(x + (j - 0.5) * 0.38, vals, 0.38, label=name, color=col)
        a.bar_label(bars, fmt="%.1f", fontsize=8, padding=3)
        b.plot([1, 2, 4, 8], vals[1] / np.array(vals[1:]), marker="o", color=col, label=name)
    a.set_xticks(x, ["NumPy", "C++ 1", "C++ 2", "C++ 4", "C++ 8"])
    a.set(
        title="Simulation wall time", ylabel="Seconds", xlabel="Engine and requested thread count"
    )
    a.set_ylim(0, a.get_ylim()[1] * 1.20)
    a.legend(ncol=2)
    b.plot([1, 8], [1, 8], color=NAVY, ls=":", label="Ideal scaling")
    b.set_xticks([1, 2, 4, 8])
    b.set(
        title="OpenMP scaling within C++",
        ylabel="Speed-up against one C++ thread",
        xlabel="Requested OpenMP threads",
    )
    b.legend()
    save(f, "performance")


def forecasts():
    f, a, b = panels(
        "US credit card delinquency   /   59 paired quarter-end nowcasts, 2011 Q2 to 2025 Q4"
    )
    d = pd.read_csv(V2 / "nowcasts.csv")
    r = d[(d.model == "ARIMA") & (d.panel == "alfred")]
    dates = pd.PeriodIndex(r.quarter, freq="Q").to_timestamp()
    a.plot(dates, r.actual, color=NAVY, label="Revised outcome")
    a.plot(dates, r.prediction, color=TEAL, ls="--", label="ARIMA using historical inputs")
    a.set(
        title="Observed and predicted rates", ylabel="Delinquent loans (%)", xlabel="Target quarter"
    )
    a.legend(loc="lower left", fontsize=8.5)
    keys = ["Persistence", "AR2", "VAR", "ARIMA", "ARIMAX"]
    x = np.arange(len(keys))
    for i, (group, label, col) in enumerate(
        [("revised", "Revised inputs", GREY), ("alfred", "Historical inputs", TEAL)]
    ):
        z = d[d.panel == group]
        errors = (z.prediction - z.actual).abs().groupby(z.model).mean() * 100
        b.barh(x + (i - 0.5) * 0.34, errors[keys], 0.34, color=col, label=label)
    b.set_yticks(x, keys)
    b.set(title="Mean absolute error", xlabel="Basis points")
    b.set_xlim(0, 13.5)
    b.grid(False)
    b.legend(loc="upper right", fontsize=8)
    save(f, "forecasts")


def sensitivity():
    f, a, b = panels("Credit migration and stress   /   Separate illustrative assumptions")
    p = np.array(read(V2 / "methods.json")["migration"]["inputs"][0][0])
    a.grid(False)
    a.imshow(
        p, cmap=LinearSegmentedColormap.from_list("risk", ["#F3F8FA", TEAL, NAVY]), vmin=0, vmax=1
    )
    for i, j in np.ndindex(p.shape):
        a.text(
            j,
            i,
            f"{p[i, j]:.1%}",
            ha="center",
            va="center",
            color="white" if p[i, j] > 0.45 else NAVY,
        )
    for fn in [a.set_xticks, a.set_yticks]:
        fn(range(4), ["A", "B", "C", "Default"])
    a.set(title="One-year transition probabilities", xlabel="End state", ylabel="Start state")
    stress = read(REF / "stress.json")["results"]
    for label, col in [("Severe", NAVY), ("Moderate", TEAL), ("Baseline", GREY)]:
        v = pd.DataFrame(stress[label]["path"])
        b.plot(v.quarter, v.el / 1e6, color=col, marker=".", label=label)
    b.set_xticks(range(0, len(v), 4), v.quarter.iloc[::4])
    b.set(
        title="Annual expected loss by scenario", xlabel="Scenario quarter", ylabel="USD millions"
    )
    b.legend()
    save(f, "migration-stress")


def convergence():
    m = read(REF / "audit.json")
    d = pd.DataFrame(m["mc"]["convergence"])
    f, a, b = panels("Monte Carlo convergence   /   Nested prefixes of the same Gaussian run")
    a.semilogx(d.scenarios, d["mean"] / 1e6, marker=".", color=TEAL, label="Simulated mean")
    a.axhline(m["quadrature_mean"] / 1e6, color=NAVY, ls="--", label="Quadrature")
    a.set(title="Expected loss", ylabel="USD millions", xlabel="Scenarios (log scale)")
    for k, label, col in [("var99", "99% VaR", NAVY), ("es99", "99% ES", TEAL)]:
        b.semilogx(d.scenarios, d[k] / 1e6, marker=".", color=col, label=label)
    b.set(title="Tail estimates", ylabel="USD millions", xlabel="Scenarios (log scale)")
    a.legend()
    b.legend(loc="center right")
    save(f, "convergence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true")
    OUT.mkdir(parents=True, exist_ok=True)
    if parser.parse_args().replay:
        replay()
    losses()
    convergence()
    forecasts()
    sensitivity()
    scaling()
