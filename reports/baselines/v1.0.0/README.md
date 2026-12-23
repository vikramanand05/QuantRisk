# QuantRisk Engine

A reproducible credit risk research platform with three separate studies, a C++17 simulation library, a FastAPI experiment service and an eight-page Streamlit workstation. This is a quantitative research and engineering portfolio project. It has no regulatory certification.

## Research questions and measured results

* **Taiwan, next-month default.** Using [30,000 UCI records](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), does nonlinearity improve out-of-sample scoring? Selection Brier chose calibrated XGBoost. Its final ROC-AUC was 0.7923 and Brier score 0.13419, versus 0.7728 and 0.13687 for logistic regression. The test cohort has 6,000 accounts. See [validation](MODEL_VALIDATION_REPORT.md).
* **United States, quarterly delinquency.** How hard is it to beat the previous quarter? On 72 expanding origins in 2008–2025, persistence MAE was 15.44 bp, ARIMA 11.03 bp and ARIMAX 11.24 bp. ARIMA also measured 11.99 bp in rolling windows. The macro regressors did not improve this ARIMA comparison. FRED data include revisions. See [forecast design](docs/ECONOMETRIC_METHODOLOGY.md).
* **Synthetic book, annual losses in USD.** How much do dependence and drawdown matter? A 10,000-name book had $86.31M of EAD, $1.072M analytical EL and $4.497M 99% VaR in 100,000 NumPy scenarios. The [2026 Fed paths](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2026.htm) drive illustrative shocks. Annual EL at 2027 Q3 rises to $2.408M under moderate and $5.130M under severe stress. No Taiwanese PD is annualized or linked to US macro variables. [Research findings](RESEARCH_FINDINGS.md) include sensitivity and tail comparisons.

![Synthetic portfolio overview from the running application](docs/overview.jpg)

The screenshot records the NumPy overview. The interactive overview uses C++ when available and runs 10,000 annual scenarios for interactive speed. The audit and large workload use 100,000. Their sample percentiles differ.

## Architecture

~~~mermaid
flowchart LR
  U[UCI Taiwan] --> T[Next-month scoring]
  T --> V[Held-out validation]
  F[FRED US] --> W[Quarterly backtests]
  S[Synthetic annual book] --> E[EL and concentration]
  H[Fed supervisory paths] --> X[Illustrative shocks]
  S --> X
  X --> MC[NumPy or C++ OpenMP]
  E --> MC
  V --> R[Parquet and result archives]
  W --> R
  MC --> R
  R --> UI[Streamlit and Plotly]
  R --> API[FastAPI jobs]
  API --> DB[(PostgreSQL or SQLite)]
~~~

| Directory | Responsibility |
|---|---|
| src/quantrisk | Data contracts, credit scoring, validation, econometrics, portfolio mathematics, risk, optimization, stress, persistence and reports |
| cpp | CMake, Eigen kernels, pybind11 bindings and GoogleTest |
| apps | Local REST service and interactive dashboard |
| tests | Unit, statistical, regression, API and end-to-end checks |
| notebooks, reports | Eight executed studies and measured aggregate results |
| scripts, benchmarks, migrations | PowerShell and Linux automation, benchmark harness and Alembic revisions |

Python 3.12 uses NumPy, SciPy, pandas, PyArrow, statsmodels, ARCH, scikit-learn and XGBoost. The binary MLE uses a stable log-likelihood and verified analytic gradient. Independent Newton and SciPy solvers check coefficient agreement. For the synthetic study, EAD is drawn plus CCF times undrawn and EL sums PD × LGD × EAD. Conditional defaults follow a one-factor Gaussian threshold model. Discrete ES includes just the required probability mass at the cutoff. [Mathematical details](docs/MATHEMATICAL_MODELS.md) include optimizer settings.

## Run locally on Windows

Use PowerShell 7 at the repository root. With this prepared workspace, run only the launch command when the services are stopped.

~~~powershell
./scripts/start.ps1
~~~

Open [dashboard](http://127.0.0.1:8502) and [API docs](http://127.0.0.1:8017/docs). Use -Service dashboard or -Service api to run them separately.

For a clean checkout install CPython 3.12 x64 and, for the native path, Visual Studio 2022 Build Tools with Desktop development with C++. WSL is optional.

~~~powershell
./scripts/setup.ps1
./scripts/download_data.ps1
./scripts/train_models.ps1
./scripts/build_cpp.ps1
./scripts/run_benchmarks.ps1
./scripts/run_tests.ps1
.venv/Scripts/python scripts/audit.py
.venv/Scripts/python scripts/notebooks.py
.venv/Scripts/python scripts/publish.py
./scripts/start.ps1
~~~

If Windows blocks locally compiled code, use the following commands instead of the native build and benchmarks above. Continue with the Python test suite using .venv/Scripts/python -m pytest -q. The host dashboard automatically detects whether the extension imports.

~~~powershell
docker build --target native -t quantrisk-native:local .
docker run --rm --network none -v "${PWD}/artifacts:/app/artifacts" quantrisk-native:local python benchmarks/run.py
~~~

## Linux and Docker

For bare Linux use [the reproduction guide](docs/REPRODUCIBILITY.md). For Compose create a local .env from .env.example with a private alphanumeric POSTGRES_PASSWORD. Run from the root with Docker Desktop or Docker Engine and Compose v2. Stop any same-port local servers first.

~~~bash
docker compose build api
docker compose run --rm research
docker compose up -d db api dashboard
docker compose exec api python -m pytest -q
docker compose down
~~~

The research command downloads sources if uncached and runs the full benchmark. Keep data and artifacts volumes together. On a prepared checkout, omit the research command to reuse archived local inputs and results. Database storage persists in the named volume. Internet access is required for initial dependencies and data.

## Minimal experiment

~~~python
from quantrisk.portfolio.book import generate, Assumptions
from quantrisk.simulation.engine import simulate_portfolio_losses
from quantrisk.simulation.risk import risk

book = generate(Assumptions(n=10_000, seed=42))
loss, defaults, factor = simulate_portfolio_losses(book, 100_000, seed=17)
metrics = risk(loss, defaults, len(book), threshold=3_000_000)
print(book.el.sum(), metrics["mean_ci"], metrics["var99"], metrics["es99"])
~~~

## Performance and checks

Median wall seconds over three runs on a shared Intel Core Ultra 5 125H development host using Linux Docker, GCC 14.2.0, Python 3.12.16 and NumPy 2.3.5.

| Names × scenarios | NumPy | C++ 1 thread | C++ 2 | C++ 4 | C++ 8 | NumPy / C++ 8 |
|---|---:|---:|---:|---:|---:|---:|
| 1,000 × 10,000 | 0.589 | 0.710 | 0.523 | 0.251 | 0.217 | 2.72× |
| 10,000 × 10,000 | 5.592 | 4.899 | 4.749 | 2.727 | 2.154 | 2.60× |
| 10,000 × 100,000 | 43.875 | 58.459 | 34.222 | 22.409 | 16.254 | 2.70× |

Single-thread C++ was slower on two workloads. At the largest size the independently simulated means differed by 0.52 pooled standard errors. Runtime varies with system load. All 87 pytest cases passed on Windows and Linux Docker, including five native binding tests. Linux also passed six GoogleTest cases. Windows Application Control blocked the standalone GoogleTest executable. The extension loaded successfully on the final Windows run.

Read [measured workloads](BENCHMARK_REPORT.md), [test evidence](TEST_REPORT.md), [final audit](FINAL_AUDIT.md) and [implementation status](IMPLEMENTATION_STATUS.md). Browse [reproducible aggregate tables](reports/reference/) or the [notebooks](notebooks/). Raw data and trained binary files remain local.

## Limits

The single Taiwan cohort cannot establish temporal stability. US forecasts use revised levels and assume the preceding quarter is available. LGD, CCF, dependence and stress slopes are assumptions. No staging, discounted lifetime losses or loan decisions are supported. Jobs use a local bounded executor without crash recovery. Run only on trusted machines.

[Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Windows](docs/WINDOWS_SETUP.md) · [Data](docs/DATA_PROVENANCE.md) · [Scoring](docs/MODEL_VALIDATION.md) · [Stress](docs/STRESS_TESTING.md) · [Timing](docs/BENCHMARK_METHODOLOGY.md) · [Model risks](docs/MODEL_RISK_AND_LIMITATIONS.md)
