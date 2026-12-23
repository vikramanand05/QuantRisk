> [Open the version 2.0 audit](reports/v2/AUDIT.md). The original version 1.0.0 record follows.

# Final audit · QuantRisk Engine

**Decision.** Suitable for research demonstrations within the stated populations and horizons. No regulatory certification, live lending authority or independently governed model approval. This is a separate validation pass within the project, not an external opinion.

## Numerical replication

| Review | Independent evidence | Assessment |
|---|---|---|
| Likelihood and optimization | Mean-loss finite differences versus analytic gradient error 1.98 × 10⁻⁸. Damped Newton versus SciPy MLE maximum parameter gap 3.39 × 10⁻⁷ | Consistent at the study scale |
| Deterministic EL | Annual USD 1,072,008.65 by cash-flow sum and 80-node Gaussian integration | Agreement within USD 0.0001 |
| Portfolio volatility | Conditional variance integration USD 957,403 versus 100,000-path NumPy SD USD 949,429 | Difference −0.83%. Dispersion is sensitive to rare large losses |
| Mean loss | NumPy mean USD 1,071,166 with 95% MC interval [1,065,281, 1,077,051] | Analytical EL inside interval |
| Independent native paths | Native mean USD 1,068,955 and SE USD 3,008. Difference from NumPy −0.52 pooled SE | No material mean discrepancy in this run |
| Discrete tail | At 60%, losses 0, 0, 2, 2, 7 yield VaR 2 and ES 4.5. Fractional tail separately checked | Atom and interpolation conventions agree across languages |
| Forecast reference | Direct difference of 73 FRED levels versus 72 one-step forecasts | Both yield 15.4444 bp |
| Stress accounting | Exact bridge identity and root recovery on manufactured shocks | Mapping verified as implemented, slopes remain assumptions |

The frozen reference [audit JSON](reports/reference/audit.json) includes quantiles, uncertainty, nested prefix diagnostics, observed concentration and a constrained allocation. See [measurement evidence](BENCHMARK_REPORT.md) for the native timings.

## Statistical challenges

1. **Leakage and transfer.** Features use only pre-label payment history, limits and statements. Identifiers and labels are excluded. The Taiwan experiment has no time backtest. Forecast regressors are lagged and a test perturbs the future block without changing the prediction. The code never applies US macro coefficients to UCI borrowers.
2. **Duplicated profiles.** All IDs are unique, but 169 of 6,000 test vectors match fit vectors. Removing those cases without retraining yields AUC 0.77545 for logistic and 0.79215 for XGBoost. Similar discrimination does not rule out hidden dependence.
3. **Selection and calibration.** XGBoost training AUC 0.8058 exceeds its five-fold fit-set mean of about 0.770. The gap warrants monitoring. Platt calibration reduced weighted tree Brier from 0.18106 to 0.13419. Champion selection used independent selection data. CIs condition on model fitting. Do not treat overlapping intervals as a test of the AUC difference.
4. **Residual failure.** The multiple regression has lag-four Ljung–Box p ≈ 0.000007 and Breusch–Pagan p ≈ 0.00386. Serial independence and constant variance are implausible. The specification is retained as a diagnostic comparator. ARIMA had lower sample MAE. Performance with historical release vintages is unknown.
5. **Tail uncertainty.** Only 100 observations supply the worst 0.1% of 100,000 draws. The order-statistic 95% interval for 99.9% VaR is roughly USD 6.48M–6.95M. Prefix curves are dependent. No inference about future economic capital is warranted.
6. **Horizon.** The synthetic stress exercise uses overlapping annual snapshots. The bridge is order dependent. The reverse target is expected loss at constant rates. Neither is a cumulative loss forecast.

## Engineering challenges and repairs

* Corrected the missing October 2025 UNRATE case after schema checks rejected the panel. The observed two-month average is explicitly recorded. Checked all seven raw SHA-256 values and processed file digests.
* Bounded Platt and isotonic output probabilities away from exact 0 and 1 after a separation test exposed float saturation. Numerical cash-flow assertions now tolerate roundoff.
* Repaired JSON serialization of NumPy lag labels. The SARIMAX loop requires optimizer convergence and retries with Powell. One initial attempt warned, and the study completed after fallback.
* Native parallel writes use disjoint indices. Repeatability checks vary thread count and block size. A small shared-shock test isolates default logic from RNG choice. No sanitizer or exhaustive race proof was run.
* Batches avoid allocating a full billion-element matrix. Sampled RSS is an approximate process-level measurement. Docker Desktop shared a Windows development host with other work, so observed speedups are machine- and load-specific.
* The pybind11 extension and its five tests passed on both Windows and Linux. The standalone GoogleTest executable was blocked on Windows. All six native tests passed on Linux. No host policy was modified. Tested local SQLite and a disposable PostgreSQL database. Interactive review caught overlapping chart annotations and clipped axes, now corrected.
* Queue state persists, but interrupted in-process jobs have no automatic replay. Production use would require identity, authorization, operational monitoring, privacy review, economic validation and independent governance.

See [test record](TEST_REPORT.md), [status and reproduction](IMPLEMENTATION_STATUS.md) and the [model risk register](docs/MODEL_RISK_AND_LIMITATIONS.md).
