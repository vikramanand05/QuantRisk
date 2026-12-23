# QuantRisk

**Quantitative credit risk modelling in Python and C++17.** QuantRisk pairs a vectorised NumPy reference with an OpenMP simulation engine. The research modules examine portfolio dependence, tail estimation, migration and the effect of data revisions on US delinquency forecasts.

[Research paper](reports/v2/RESEARCH_PAPER.pdf) · [Mathematical foundations](docs/mathematical-foundations.md) · [Claim audit](docs/claim-audit.md) · [Model validation](reports/v2/MODEL_VALIDATION_REPORT.md) · [Reproduction](#reproducing-the-results)

## Research questions

How much can portfolio tail loss change when borrower default probabilities stay fixed? How closely does a granular capital approximation track a finite book? How much of a forecasting gain survives when model inputs reflect what was known at the time?

The experiments keep three populations separate. A synthetic annual book supports loss simulation. A Taiwan borrower cohort supports next-month scoring. US aggregate releases support quarterly forecasting. This separation avoids converting monthly classification scores into unobserved annual default rates.

## Verified results

| Experiment | Measurement | Evidence |
|---|---|---|
| Synthetic portfolio | 10,000 borrowers, USD 86.31 million exposure at default and USD 1.072 million expected loss | [Configuration](configs/portfolio.json) · [Audit](reports/reference/audit.json) |
| Gaussian simulation | 100,000 annual paths, 99% VaR of USD 4.497 million and ES of USD 5.443 million | [Tail estimates](reports/v2/tail.json) |
| One billion borrower-scenario evaluations | 12.92 s with eight C++ threads versus 30.99 s for NumPy, **2.40×** in the rerun | [Raw timings](results/benchmark.json) |
| US delinquency | ARIMA reduced MAE by **28.6%** against persistence on 72 expanding-window targets using revised observations | [Forecasts](reports/reference/expanding.csv) |
| Vintage comparison | 177 ALFRED snapshots across 59 quarter ends. ARIMA MAE rose from 6.83 to 7.43 basis points with historical inputs | [Paired results](reports/v2/comparison.json) |

![Annual synthetic losses and Gaussian versus Student-t exceedance probabilities](results/figures/losses.png)

## Quick start

Use Python 3.12 and run commands from the checkout root. The offline example needs NumPy, SciPy and pandas. It generates 1,000 accounts and 5,000 paths without downloading datasets or compiling C++.

~~~sh
git clone https://github.com/vikramanand05/QuantRisk.git
cd QuantRisk
~~~

**Windows PowerShell**

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c requirements.txt numpy scipy pandas
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
.\.venv\Scripts\python.exe -m scripts.quickstart
~~~

**Linux**

~~~sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -c requirements.txt numpy scipy pandas
python -m pip install -e . --no-deps
python -m scripts.quickstart
~~~

The [example](scripts/quickstart.py) uses book seed 42 and simulation seed 17. Its analytical EL is USD 114,281.46 and the simulated mean is USD 115,837.43. To change the experiment, use the Python interface directly.

~~~python
from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.simulation.engine import simulate_portfolio_losses
from quantrisk.simulation.risk import tail

book = generate(Assumptions(n=1_000, seed=42))
losses, defaults, market = simulate_portfolio_losses(book, scenarios=5_000, seed=17)
var99, es99 = tail(losses, 0.99)
print(f"99% VaR {var99:,.2f} USD | ES {es99:,.2f} USD")
~~~

## System architecture

~~~mermaid
flowchart LR
  B[Synthetic annual book] --> P[PD, LGD and EAD]
  P --> N[NumPy reference]
  P --> C[pybind11 to C++17 and OpenMP]
  P --> D[ASRF and alternative copulas]
  N --> R[Loss and tail statistics]
  C --> R
  D --> R
  U[UCI Taiwan] --> S[Borrower scoring and calibration]
  F[FRED and ALFRED] --> T[Quarterly forecast backtests]
  R --> E[Experiment reports]
  S --> E
  T --> E
  E --> W[Streamlit workstation]
~~~

The Python library owns input validation, thresholds and statistics. The C++ kernel generates Gaussian losses and default counts. FastAPI supports queued baseline experiments with SQLite or PostgreSQL. The Streamlit workstation also runs locally without the API. Research extensions are callable from Python and the study scripts. See [architecture](docs/ARCHITECTURE.md) and [API contracts](docs/API.md).

## Credit risk methodology

**Borrower scoring.** Logistic regression and gradient-boosted trees use payment history, utilisation and credit limits. The 30,000 Taiwan records are split into training, tuning, calibration, model selection and final testing partitions. On 6,000 held-out accounts, calibrated XGBoost achieved ROC AUC 0.7923 and Brier loss 0.13419. The corresponding logistic results were 0.7728 and 0.13687. The split measures cross-sectional performance.

**Portfolio loss.** Given balance $B_i$, limit $C_i$, conversion fraction $u_i$, probability of default $p_i$ and loss given default $g_i$,

$$
EAD_i=B_i+u_i(C_i-B_i)_+,\qquad L=\sum_i EAD_i g_i D_i,\qquad EL=\sum_i EAD_i g_i p_i.
$$

In the Gaussian model $D_i$ equals one when $\sqrt{\rho_i}M+\sqrt{1-\rho_i}\epsilon_i<\Phi^{-1}(p_i)$. Independent standard normals drive the market and residual shocks. Unexpected loss in the simulation reports is the standard deviation of annual loss. The ASRF capital illustration instead subtracts EL from a stressed conditional loss quantile.

### Monte Carlo engine

NumPy batches 128 scenarios at a time. C++ parallelises scenario blocks and seeds a local generator from each scenario index. Workers write disjoint outputs and preserve borrower summation order. The [binding](cpp/bindings/module.cpp) releases the Python GIL during native simulation. The two engines use different normal generators. Shared-shock tests check the arithmetic, while independent-stream tests compare the distribution.

For loss quantile $v_\alpha$, the empirical estimator

$$
\widehat{ES}_\alpha=v_\alpha+\frac{1}{N(1-\alpha)}\sum_{j=1}^N (L_j-v_\alpha)_+
$$

handles ties and fractional mass at the quantile. The [convergence figure](results/figures/convergence.png) compares nested prefixes with numerical integration.

### Portfolio loss distribution

| Synthetic specification | 99.9% VaR, USD m | 99.9% ES, USD m |
|---|---:|---:|
| One-factor Gaussian | 6.666 | 7.603 |
| Gaussian, 4% revolving exposure illustration | 3.155 | 3.444 |
| Student-t, five degrees of freedom | 15.095 | 17.392 |
| Gaussian with four sector factors | 5.349 | 6.148 |

The shared Student-t scale raises joint distress. Allocating 40% of systematic variance to separate sectors reduces cross-sector dependence. These controlled sensitivities use the same marginal PDs. Only 100 effective upper-tail paths support each 99.9% ES estimate. [Intervals and limitations](reports/v2/MODEL_VALIDATION_REPORT.md) accompany the point estimates.

**Further experiments.** The [research modules](src/quantrisk/research/) compare ASRF and finite losses, importance sampling and scrambled Sobol estimators, absorbing Markov migration and scenario-weighted discounted first-default losses. The annual stress paths below are separate conditional snapshots. The migration exercise uses hypothetical transition probabilities.

![Annual transition matrix and expected loss under three stress paths](results/figures/migration-stress.png)

## Econometric forecasting

The target is the quarterly delinquency rate on US commercial bank credit card loans. Models include persistence, historical averages, regressions, AR(2), ARIMA(1,1,0), ARIMAX and VAR(1) in differences. Each forecast uses observations through the previous quarter. Persistence carries the last observed rate forward.

| Evaluation | Targets | Persistence MAE | ARIMA MAE | ARIMAX MAE |
|---|---:|---:|---:|---:|
| Revised, expanding from 1991 Q1 | 72 | 15.44 bp | 11.03 bp | 11.24 bp |
| Revised, matched 2011 Q2–2025 Q4 | 59 | 9.83 bp | 6.83 bp | 6.79 bp |
| Quarter-end ALFRED inputs, matched sample | 59 | 10.10 bp | 7.43 bp | 7.28 bp |

The first evaluation spans 2008 Q1 to 2025 Q4. Revised releases can contain information unavailable at the original date. The paired comparison reconstructs three historical series per target quarter and scores against a fixed revised outcome. These are quarter-end nowcasts. Missing earlier delinquency vintages exclude 13 quarters, including crisis observations.

![US delinquency forecasts and forecast errors on matched quarter ends](results/figures/forecasts.png)

## Model validation and backtesting

**Publication checks** passed all 136 Python tests on [Windows](results/windows-final.txt) and [Linux Docker](results/linux-recovered.txt), plus six native GoogleTest cases on Linux. These local runs used cached data. The [verification record](TEST_REPORT.md) explains warnings and clean-checkout differences.

- Independently integrate the Gaussian conditional mean and variance and compare with simulation. Check a finite default-count probability using both a market-factor integral and a beta order statistic.
- Check Gaussian marginal probabilities, Student-t joint defaults, thread-count invariance, deterministic PD boundaries and zero loss severity.
- Refit 500 training-pairs bootstrap samples. Compare VaR rank intervals and ES bootstrap intervals against known exponential-loss targets. Empirical ES coverage was 92% at a nominal 95% in 200 trials.
- Verify lag alignment, vintage dates, input checksums and recalculated forecast errors. See [the audit](docs/claim-audit.md) and [tests](tests/).

## Performance benchmarking

| Linux Docker, 10,000 names × 100,000 paths | NumPy | C++ / 8 threads | Ratio |
|---|---:|---:|---:|
| [Archived experiment](reports/reference/benchmarks.json) | 43.88 s | 16.25 s | 2.70× |
| [Publication rerun](results/benchmark.json) | 30.99 s | 12.92 s | 2.40× |

Both experiments used an Intel Core Ultra 5 125H, GCC 14.2.0, C++17, OpenMP, Python 3.12.16 and NumPy 2.3.5. Times are medians of three simulation calls after warm-up. The host was shared. A 246-second single-thread observation during a Docker client interruption remains in the record. Treat the within-C++ scaling curve cautiously. [Full timing protocol and hardware](docs/claim-audit.md).

![Paired timing measurements and OpenMP scaling](results/figures/performance.png)

## Full installation and testing

On **Windows**, use PowerShell 7, Python 3.12 x64 and Visual Studio 2022 Build Tools with the C++ workload and Windows SDK.

~~~powershell
./scripts/setup.ps1
./scripts/build_cpp.ps1
. ./scripts/common.ps1
python -m pytest -q -rs
~~~

On **Linux**, activate the environment above and install a C++17 compiler with OpenMP support. CMake retrieves checksum-pinned Eigen and GoogleTest sources on the first build.

~~~sh
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
export PYTHONPATH="$PWD/src:$PWD"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
sh scripts/build_cpp.sh
python -m pytest -q -rs
~~~

Both build scripts run CTest. Some integration tests require local datasets or the compiled extension. The [CI workflow](.github/workflows/ci.yml) builds on Windows and Ubuntu, tests the bindings and runs a lightweight benchmark. See [Windows setup](docs/WINDOWS_SETUP.md) and [reproduction instructions](docs/REPRODUCIBILITY.md).

## Reproducing the results

From the installed full environment at the project root, choose the workload explicitly.

~~~sh
# Offline checks and a small native benchmark
python -m scripts.verify_claims
python -m scripts.verify_claims --refit
python benchmarks/run.py --quick --reps 1
python -m scripts.figures

# Full benchmark and Gaussian / Student-t replay
python benchmarks/run.py --reps 3
python -m scripts.figures --replay

# Public data downloads and matching vintage forecasts
python -m quantrisk.data.prepare
python -m scripts.fetch_vintages
python -m scripts.study_vintages
~~~

The full benchmark runs 15 configurations. Its working output is `artifacts/benchmarks.json`. Charts read the reviewed benchmark in `results/`. Replay regenerates the loss summary and checks its tail estimates against the paper. For the remaining studies follow the [research protocol](reports/v2/REPRODUCE.md). For the baseline dashboard and API, see [local execution](docs/REPRODUCIBILITY.md).

## Repository structure

| Location | Responsibility |
|---|---|
| [src/quantrisk](src/quantrisk/) | Python portfolio, credit, simulation, econometric, validation, research and reporting modules |
| [cpp](cpp/) | CMake project, C++ implementation, headers, bindings and GoogleTest |
| [benchmarks](benchmarks/) · [tests](tests/) | Timing harness and automated verification |
| [results](results/) · [reports](reports/) | Rerun records, figures, versioned baselines and research papers |
| [data](data/) · [configs](configs/) | Data attribution, synthetic sample and generator assumptions |
| [apps](apps/) · [migrations](migrations/) | Streamlit, FastAPI and database schema |
| [scripts](scripts/) · [notebooks](notebooks/) · [docs](docs/) | Build and research entry points, worked examples and specifications |

## Data sources and attribution

The research uses [UCI credit card clients](https://doi.org/10.24432/C55S3H), [FRED](https://fred.stlouisfed.org/), [ALFRED](https://alfred.stlouisfed.org/) and [Federal Reserve scenarios](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2026.htm). See [series-level attribution and transformations](data/README.md). Raw borrower files, model binaries and credentials stay outside Git. The [MIT licence](LICENSE) applies to the project code.

## Assumptions and limitations

Annual borrower inputs, migration matrices, sector assignments and stress sensitivities are illustrative. The ASRF and lifetime-loss studies do not establish regulatory eligibility, accounting compliance or production fitness. The rare-event efficiency study uses a homogeneous book. Timing ratios depend on hardware and load. [Model limitations](docs/MODEL_RISK_AND_LIMITATIONS.md) and [validation review](reports/v2/MODEL_VALIDATION_REPORT.md) describe the remaining risks.

## Future improvements

Estimate dependence on longitudinal defaults, test stochastic recoveries and drawdowns, evaluate first-release targets and measure tail uncertainty across independent simulation seeds. Repeat the native benchmark on isolated hardware with CPU affinity and a larger repetition count.

## Author

**Vikram Anandan** · [GitHub](https://github.com/vikramanand05) · [LinkedIn](https://www.linkedin.com/in/vikram-a-1a4ba4220/)
