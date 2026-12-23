> [Open the version 2.0 research report](reports/v2/RESEARCH_REPORT.md). The original version 1.0.0 record follows.

# QuantRisk Engine implementation log

Started from an empty Git working tree on Windows. The existing quant checkout is the repository root. Keep raw data, credentials and machine binaries outside version control.

| Phase | Deliverable | Verification gate |
|---|---|---|
|1|Python 3.12 environment and build discovery|Dependency imports|
|2|Versioned acquisition and alignment|Source schemas, overlap and hashes|
|3|Taiwan PD and calibration|Gradient, validation and held-out scores|
|4|Synthetic annual book|Cash flow examples and constraints|
|5|US quarterly study|72-quarter backtest and leakage checks|
|6|NumPy simulation|Marginal frequency and dependence|
|7|C++17 and bindings|Native tests and shared shocks|
|8|Risk and timings|Discrete tails and measured runs|
|9|Scenario paths|Stress identities and inversion|
|10|Services and workstation|Persistence, jobs and page rendering|
|11|Research and distribution|Notebook execution and setup review|
|12|Audit|Statistical, engineering and reproduction review|

## Execution record, phases 1 to 6

* Inspected git status and the empty checkout. Located 3.12.10 by full path, created .venv, installed with uv pip install -e '.[dev]'. python -m pip check passed. Used pip freeze --exclude-editable --exclude uv for Windows locking. The sandbox denied uv cache writes during uv pip check. Imports and pip check worked.
* python -m quantrisk.data.download and python -m quantrisk.data.prepare. Initial unbounded FRED requests timed out. Official CSV queries from 1985 succeeded. Validated 30,000 UCI rows, 143 aligned US quarters and two 13-quarter Fed paths. October 2025 CPS is missing. Used two observed months in Q4. Six ingestion tests passed.
* python -m quantrisk.credit.model. Platt saturation test initially failed. Applied symmetric clipping to both calibrators, reran training. Selection Brier chose XGBoost. Holdout AUC 0.79228, logistic 0.77277.
* python -m quantrisk.portfolio.book. Analytical annual loss USD 1,072,008.65. Replaced exact floating equality on the USD 20 example with 1e-12 absolute tolerance.
* python -m quantrisk.econometrics.study. Windows initially reported an application control DLL load failure, normal retry succeeded. Converted NumPy lag labels to JSON strings. Some initial optimizer fits required Powell retry. Expanding ARIMA MAE 11.033 bp and persistence 15.444 bp over 72 quarters.
* python -m pytest -q passed 51 tests through the NumPy phase. Native, performance, scenarios, applications and packaging gates follow.

## Execution record, phases 7 to 12

* Found MSVC 19.44, Windows SDK 10.0.26100 and OpenMP. Concurrent MSBuild stalled. A single-worker Release build under build/serial linked the test executable and pybind11 extension. Application Control initially refused both. The Windows Python extension later loaded and passed the full binding suite. The standalone Windows test executable remains blocked. The script defaults to one build worker. Host policy was left intact.
* docker build --target native -t quantrisk-native:local . used GCC 14.2 with OpenMP. Six GoogleTest cases and 21 Python tests passed, including the exact shared-shock check and deterministic thread replay. Ran docker run --rm --network none with the artifacts mount and python benchmarks/run.py. Full timings are in BENCHMARK_REPORT.md.
* python -m quantrisk.stress.scenarios compared 13 dates per path and simulated 10,000 paths per snapshot. The largest unemployment gap occurred in 2027 Q3. All eight stress tests passed. Reverse EL threshold is 3.64136 pp at unchanged rates.
* alembic upgrade head, alembic current and a JSON round-trip passed on SQLite and disposable PostgreSQL 17. docker compose config --quiet passed. Verified /health, /openapi.json, /api/v1/datasets, /api/v1/benchmarks and Streamlit health over loopback. Port 8000 was occupied, so the default API now uses 8017. The dashboard uses 8502.
* AppTest initially failed on relative path resolution, then on loading a blocked native extension. Resolved the absolute path and verify import availability before offering C++. AppTest visited all eight pages. Browser review found clipped axes, fixed margins and confirmed the final layout in docs/overview.jpg.
* python scripts/audit.py verified raw hashes, processing digests, quadrature moments and a 100,000-scenario NumPy run. Investigated 169 matching feature vectors without refitting. Six further regression checks cover independent variance, diversification, the dependence floor, PD endpoints, discrete tails and invalid job limits.
* python -m pytest -q -rs --tb=short passed 82 Windows tests with the native module skipped. A resource-limit refactor temporarily broke two API tests. Corrected the remaining environment lookup and repeated the full suite. Ruff lint and format checks passed. PowerShell parsed all eight scripts. See TEST_REPORT.md.

## Research archive

Executed all eight notebooks with nbclient and verified embedded numerical output and plots. Notebook 07 consumes the measured benchmark JSON. scripts/publish.py builds CSV, JSON, config, Markdown and standalone HTML for four studies. The measured archive is in reports/reference. The reference bench ran three repetitions for each of 15 combinations. On the largest workload, median NumPy time was 43.875 s and C++ medians were 58.459, 34.222, 22.409 and 16.254 s for 1, 2, 4 and 8 threads. The machine was shared. Use scripts/package.py to generate the allowlisted ZIP. The package excludes original datasets, virtual environments, live database files, credentials, compiled binaries and model pickles.

## Final verification after the initial run

The Linux workstation image built successfully. Windows subsequently imported the local MSVC extension without policy changes. Windows and Linux each passed the same 87 pytest cases including five native binding tests. Linux CTest passed six of six. The initial MyPy diagnostics concerned calibration selection, forecast triples, heterogeneous summary values and correlation arguments. Fixed these and reran python -m mypy src/quantrisk apps/api on both systems, with 27 files clean. Ruff and Python compilation checks passed.

Used the built image with the current source mounted for an isolated Docker Compose exercise. FastAPI and Streamlit returned 200. Alembic reported v001 at head. An API request for 10,000 synthetic borrowers and 10,000 scenarios, four C++ threads, returned mean USD 1,068,684.58 and 99% VaR USD 4,506,846.56. Removed only the temporary verification stack and its test database. Refit both models and independently reran both forecast windows in temporary storage. The archived point forecasts matched exactly across all 1,296 rows.

The only unresolved local runtime restriction is the Windows standalone GoogleTest executable. Reproduce on a permitted Windows host with ./scripts/build_cpp.ps1, or run the Linux native image commands in TEST_REPORT.md. The hosted GitHub Actions workflow has not been run remotely. No external publication or credentials are included.
