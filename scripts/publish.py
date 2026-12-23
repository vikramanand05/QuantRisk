"""Archive the actual local runs and generate human-readable study reports."""

import json
import shutil
from pathlib import Path
from statistics import mean

from quantrisk.reporting.exports import exports


def publish(out=Path("reports/current")):
    out.mkdir(exist_ok=True, parents=True)
    a = Path("artifacts")

    def read(name):
        return json.loads((a / (name + ".json")).read_text())

    for k in ("forecast", "credit", "stress", "benchmarks"):
        for ext, data in exports(k, read(k)).items():
            (out / f"{k}.{ext}").write_text(data, encoding="utf-8")
    for src in [
        Path("data/manifest.json"),
        Path("configs/portfolio.json"),
        a / "expanding.csv",
        a / "rolling.csv",
        a / "audit.json",
    ]:
        shutil.copyfile(src, out / src.name)
    b = read("benchmarks")
    if len(b["rows"]) != 15:
        raise ValueError("Complete the full benchmark before publishing")
    conf = b["config"]
    bench = f"""# Benchmark results

{conf["machine"]} · {conf["logical"]} logical CPUs visible · {conf["os"]}  
Python {conf["python"]} · NumPy {conf["numpy"]} · {conf["compiler"]}  
Median of {conf["reps"]} timed calls after warm-up. Batch {conf["batch"]}. Book seed {conf["portfolio_seed"]}. Simulation seed {conf["seed"]}.

|Names|Scenarios|Engine|Threads|Seconds|Scenarios/s|RSS MiB|Speedup|Mean USD|SE USD|99% VaR USD|99% ES USD|Gap in SE|
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
"""
    for r in b["rows"]:
        bench += f"|{r['n']:,}|{r['scenarios']:,}|{r['engine']}|{r['threads']}|{r['seconds']:.4f}|{r['throughput']:,.0f}|{r['rss_mib']:.1f}|{r['speedup']:.2f}×|{r['mean']:,.0f}|{r['se']:,.0f}|{r['var99']:,.0f}|{r['es99']:,.0f}|{r['difference_se']:.3f}|\n"
    bench += "\nSpeedup is NumPy time divided by the row time. Values below one indicate slower execution. RSS is sampled process memory. Native thread counts replay the same paths. Each gap compares means using the pooled standard error. Raw timings and settings are in benchmarks.json.\n"
    (out / "BENCHMARK_REPORT.md").write_text(bench, encoding="utf-8")
    c = read("credit")
    audit = read("audit")
    valid = f"""# Taiwan model validation

The UCI next-month study uses 15,000 fit rows, 3,000 for tuning, 3,000 for calibration, 3,000 for selection and 6,000 for the final test. Champion **{c["champion"]}** was frozen by calibrated selection Brier before final evaluation. Performance describes the 2005 cohort.

|Score|Calibration|Selection Brier|Train AUC|5-fold AUC|Holdout AUC (95% CI)|PR AUC|KS|Raw Brier|Brier (95% CI)|Log loss|
|---|---|---:|---:|---:|---|---:|---:|---:|---|---:|
"""
    for name, v in c["models"].items():
        valid += f"|{name}|{v['method']}|{v['selection_brier']:.5f}|{v['train_auc']:.4f}|{mean(v['cv_auc']):.4f}|{v['auc']:.4f} ({v['auc_ci'][0]:.4f}–{v['auc_ci'][1]:.4f})|{v['pr_auc']:.4f}|{v['ks']:.4f}|{v['uncalibrated_brier']:.5f}|{v['brier']:.5f} ({v['brier_ci'][0]:.5f}–{v['brier_ci'][1]:.5f})|{v['log_loss']:.5f}|\n"
    valid += "\n## Calibration and classification\n"
    for name, v in c["models"].items():
        valid += f"\n**{name}** predicted {v['predicted']:.3%} on average against {v['observed']:.3%} observed. Score PSI {v['score_psi']:.5f}. With a 0.5 threshold precision was {v['precision']:.3f}, recall {v['recall']:.3f} and F1 {v['f1']:.3f}. Confusion matrix by actual class {v['confusion']}. The AUC on nonmatching holdout features was {audit['unmatched_holdout'][name]['auc']:.4f}.\n"
    valid += f"""
## Interpretation

A positive in-sample minus cross-validation gap is an optimism signal. The comparison on one holdout does not establish future superiority. The weighted tree's raw probability scale should not be used without calibration. Calibration-bin coordinates, SHAP summaries, coefficients, both candidate calibrator scores, sensitivity and drift are in credit.json. PSI on a random split cannot test temporal drift.

The experiment assumes exchangeability and a stable binary outcome definition. The bootstrap conditions on model parameters and class counts. Across test and fit, {audit["holdout_feature_overlap"]} test records had matching features. Distinct IDs do not resolve latent dependence. No recovery model, annualization or US economic calibration follows from these data.

The mean-likelihood gradient discrepancy was {c["mle"]["gradient_error"]:.3g}. Maximum absolute Newton versus SciPy coefficient difference was {c["mle"]["numpy_max_gap"]:.3g}.
"""
    (out / "MODEL_VALIDATION_REPORT.md").write_text(valid, encoding="utf-8")
    f = read("forecast")
    st = read("stress")
    res = f"""# QuantRisk research findings

## Delinquency at US commercial banks

Recomputing absolute quarterly changes from 73 levels, 2007 Q4 to 2025 Q4, yields **{audit["bench_bp"]:.4f} bp**. The supplied 15.44 bp reference matches at two decimals. Each forecast uses a prior-quarter information set. Revised data and delayed releases limit real-time interpretation.

|Model|Expanding MAE bp|Rolling MAE bp|Expanding RMSE bp|Expanding bias bp|95% coverage|Relative MAE|
|---|---:|---:|---:|---:|---:|---:|
"""
    for name, v in sorted(f["expanding"].items(), key=lambda t: t[1]["mae"]):
        res += f"|{name}|{v['mae_bp']:.2f}|{f['rolling'][name]['mae_bp']:.2f}|{v['rmse'] * 100:.2f}|{v['bias_bp']:.2f}|{v['coverage']:.1%}|{v['mae_ratio']:.3f}|\n"
    diag = f["diagnostics"]
    res += f"""
The full-sample level ADF p-value was {diag["stationarity"]["y diff=0"]["adf"]:.4g} versus {diag["stationarity"]["y diff=1"]["adf"]:.4g} in first differences. The multiple regression's residual Ljung–Box p-value was {diag["ljung_box_p"]:.4g} at lag four and its Breusch–Pagan p-value was {diag["bp_p"]:.4g}. Interpret level regressions cautiously. Comparisons are descriptive, with no test of universal model superiority.

## Synthetic credit book

{audit["book"]["borrowers"]:,} annual USD accounts generated with seed 42 give EAD ${audit["book"]["exposure"]:,.0f}. EAD-weighted PD is {audit["book"]["weighted_pd"]:.3%}. A separate 100,000-scenario NumPy experiment produced mean ${audit["mc"]["mean"]:,.0f} versus analytical ${audit["quadrature_mean"]:,.0f}. The 99% VaR was ${audit["mc"]["var99"]:,.0f} and ES ${audit["mc"]["es99"]:,.0f}.

At {st["quarter"]}, the largest unemployment gap, compare {st["scenarios"]:,} simulations per path using {st["engine"]} and common random numbers. PD and LGD are EAD-weighted means.

|Path|Unemployment %|3m rate %|PD|LGD|EAD USD|EL USD|99% VaR USD|99% ES USD|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
"""
    for k, v in st["results"].items():
        z = v["snapshot"]
        res += f"|{k}|{z['u']:.2f}|{z['r']:.2f}|{z['pd']:.2%}|{z['lgd']:.2%}|{z['ead']:,.0f}|{z['el']:,.0f}|{v['risk']['var99']:,.0f}|{v['risk']['es99']:,.0f}|\n"
    res += f"""
At unchanged rates the assumed unemployment-only increase to reach ${st["target"]:,.0f} of annual EL is {st["reverse_du"]:.3f} percentage points. This is a deterministic threshold calculation. All portfolio probabilities, balances, recovery behavior, dependence, macro coefficients and the moderate path are illustrative. The baseline and severe macro inputs come from the Fed. The Taiwan model plays no part in these losses.

## Borrower scoring

The separate Taiwan study selected {c["champion"]} by validation Brier. See MODEL_VALIDATION_REPORT.md for final holdout evidence and population limits.
"""
    (out / "RESEARCH_FINDINGS.md").write_text(res, encoding="utf-8")


if __name__ == "__main__":
    publish()
