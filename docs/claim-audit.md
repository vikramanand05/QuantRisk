# Technical claim audit

The rerun used the same C++ source as the original release. The benchmark and the original records use a synthetic annual portfolio. The econometric samples come from separate US data. Recompute the tabulated statistics with `python -m scripts.verify_claims`. The optional `--refit` flag re-estimates all nine forecasting models at each of 72 origins.

| Claim | Assessment | Evidence and boundary |
|---|---|---|
| One billion borrower-scenario evaluations | Verified | 10,000 borrowers times 100,000 scenarios per timed call. Each comparison includes a conditional default test. This is 100,000 portfolio paths. |
| 16.25 seconds | Supported in archive only | [Original timings](../reports/reference/benchmarks.json) give 16.2538 s at eight threads. [Rerun](../results/benchmark.json) gives 12.9218 s. |
| 2.70× versus vectorised NumPy | Supported in archive only | Original ratio 43.8750 / 16.2538. The fresh paired medians give 30.9902 / 12.9218 = 2.3983. |
| USD 86.3 million synthetic portfolio | Verified | Sum of generated EAD is USD 86,308,678.05. This is credit exposure after applying a conversion factor to undrawn limits. |
| Gaussian copula | Verified | [Python](../src/quantrisk/simulation/engine.py) and [C++](../cpp/src/engine.cpp) implement one-factor threshold defaults. Shared-shock tests compare losses directly. |
| Student-t copula | Verified in Python | [One scale per scenario](../src/quantrisk/research/dependence.py). Marginal PD checks and a two-name integrated joint probability challenge the implementation. |
| Basel ASRF capital | Verified as a research illustration | [Capital implementation](../src/quantrisk/research/dependence.py) includes the fixed 4% revolving exposure example at 99.9%. No claim of compliance. |
| Multi-factor credit model | Verified in Python | Global and independent sector factors. Tests check unit variance, positive semidefinite covariance, cross-sector loadings and the one-factor boundary. |
| Markov credit migration | Verified | [Matrix recursion](../src/quantrisk/research/migration.py), independent matrix powers and simulated counts. Transition probabilities are hypothetical. |
| ARIMA, ARIMAX and VAR | Verified | [Expanding and rolling implementations](../src/quantrisk/econometrics/study.py) use first differences and data through the preceding quarter. |
| 28.6% MAE reduction | Verified on revised expanding sample | Recomputed as 1 minus 11.0331469 / 15.4444444 on 72 targets. The 40-quarter rolling result is 22.34%. Each compares against the latest observed value. |
| 177 historical snapshots | Verified for ALFRED | [Three snapshots per origin](../reports/v2/vintages.json) across 59 quarter ends. There are 59 target observations. The 13 earlier delinquency files were unavailable. |

## Timing and numerical agreement

The computer reported an Intel Core Ultra 5 125H, 14 physical cores, 18 logical processors and 16,573,128,704 bytes of visible host RAM. Docker Desktop ran Linux on WSL2 with 18 logical processors visible and no fixed CPU cgroup quota. The isolated benchmark container saw about 7.48 GiB of memory. GCC 14.2.0 used `-O3 -DNDEBUG -fopenmp`, Python 3.12.16 and NumPy 2.3.5. OpenMP dynamic teams were disabled for the rerun. Requested counts were 1, 2, 4 and 8. Neither run pinned CPUs.

The matched workload uses book seed 42, simulation seed 17, batch size 128, 256 warm-up scenarios per configuration, three wall-clock measurements and their median. Included work covers input checks, threshold conversion, normal generation and loss aggregation. Imports, book generation, risk summaries and plotting are excluded. A background thread samples process RSS. NumPy and C++ use separate random generators. Identical seeds within one implementation test deterministic replay. Repeated times are not independent samples of loss risk.

| Backend | Original median seconds | Rerun median seconds | Rerun relative to NumPy |
|---|---:|---:|---:|
| NumPy | 43.8750 | 30.9902 | 1.00× |
| C++ 1 | 58.4594 | 67.4929 | 0.46× |
| C++ 2 | 34.2219 | 25.1568 | 1.23× |
| C++ 4 | 22.4089 | 16.1942 | 1.91× |
| C++ 8 | 16.2538 | 12.9218 | 2.40× |

The client connection to Docker dropped during the rerun. The container continued and wrote all 15 rows. The 246.26-second single-thread outlier was retained along with 43.39 and 67.49 seconds. The three eight-thread measurements were 12.92, 11.02 and 16.67 seconds. These ranges illustrate substantial host noise. The single-thread median also affects every within-C++ scaling ratio. Controlled hardware and more repetitions are needed for a stable capacity estimate.

The analytical EL is USD 1,072,008.65. The fresh NumPy mean was USD 1,071,165.98 and the native mean was USD 1,068,955.04. The difference divided by the root sum of squared simulation standard errors was -0.5203. Native mean, 99% VaR and ES were invariant to thread count. [Methodology](BENCHMARK_METHODOLOGY.md) covers interpretation.

## Data and validation controls

The expanding sample first fits 1991 Q1 to 2007 Q4 and last fits through 2025 Q3. The target is the US commercial bank credit card delinquency rate for the next quarterly observation. No current-quarter regressors enter the forecast. Revised historical observations can still leak revisions. The paired vintage study first fits 1991 Q1 to 2011 Q1, then expands through 2025 Q3 using quarter-end ALFRED information. It evaluates quarter-end nowcasts against common revised outcomes. See [data attribution](../data/README.md) and [paired forecasts](../reports/v2/nowcasts.csv).

The 30,000 Taiwan accounts form stratified partitions of 15,000 training, 3,000 tuning, 3,000 calibration, 3,000 selection and 6,000 testing rows. This is a one-cohort next-month exercise with no temporal split. Its scores never enter the annual synthetic simulation.
