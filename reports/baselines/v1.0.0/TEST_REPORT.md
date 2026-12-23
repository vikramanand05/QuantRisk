# Verification record

The results come from local execution on 23 December 2026. Counts from separate test commands overlap and are reported separately.

| Command and platform | Observed outcome |
|---|---|
| Windows CPython 3.12.10 · python -m pytest -q -rs --tb=short | 87 passed including the five binding tests, two warnings, 52.58 s |
| Linux Docker · python -m pytest -q -rs --tb=short | 87 passed, one warning, 37.03 s |
| Windows and Linux · python -m mypy src/quantrisk apps/api | No issues across 27 source files |
| Linux Docker · CTest with GoogleTest | Six of six passed |
| Linux Docker · python -m pytest -q tests/integration/test_native.py tests/statistical/test_engine.py tests/unit/test_risk.py | 21 passed including all five native binding tests |
| Windows · python -m pip check | No broken requirements |
| Ruff check and format checks | 48 Python files passed format check, lint clean |
| PowerShell parser | All eight scripts parsed |
| Alembic v001 | SQLite and temporary PostgreSQL 17 migration succeeded. Recorded JSON recovered after reconnect |
| HTTP smoke checks | Health, OpenAPI, dataset manifest, benchmark endpoint and Streamlit health returned HTTP 200 |
| Streamlit | AppTest visited all eight pages. Live browser verified portfolio figures and Plotly axes |
| Compose | All three services started with current source mounted. Both health endpoints returned 200. A 10,000-name × 10,000-scenario C++ job persisted in PostgreSQL 17 and completed through the API |

## Coverage and tolerances

* Unit tests cover stable likelihood, gradients, intercept recovery, probability calibration, rank statistics, cash flow identities, invalid ranges, concentration, constrained allocation and ES at ties. The hand-computed USD 20 EL uses 1e-12 absolute tolerance.
* Fixed-seed stochastic tests use a five-standard-error bound on marginal probability and mean loss. A single-name normal threshold at PD 0.5 uses about five binomial standard errors in GoogleTest. Deterministic moment tests compare with the independent Bernoulli variance and the inverse-square-root diversification law.
* Common shocks test numerical aggregation at 1e-12 relative tolerance. Independent streams use a pooled standard error. Native thread and block changes must reproduce the same paths on one implementation.
* Forecast tests verify quarterly aggregation, the lag direction, one-step boundaries, interval ordering, both window designs and unchanged predictions after altering the future. The real-data regression test allows 0.5 bp for vintage changes and requires 72 quarters.
* End-to-end tests train models from UCI, score an account, run all historical forecasts and stress a portfolio through HTTP. Additional tests cover error handling, resource budgets, concurrency, persistence, cache corruption, timeout handling and exports.

## Reproduction checks

A fresh refit matched held-out AUC, Brier, KS and selection Brier for both credit models within 1e-9. All 648 expanding and 648 rolling forecasts and interval bounds matched the archived tables within 1e-8. The largest absolute point forecast discrepancy was zero.

## Exceptions and reproduction

The first Windows run skipped the extension after an Application Control denial. On the final run it loaded without a policy change and passed all binding tests. The standalone Windows GoogleTest executable remains blocked. Linux ran all six GoogleTest cases. An initial Statsmodels optimizer warning was handled by a checked Powell retry. The Starlette test client warned that its HTTPX adapter is deprecated. No failed optimizer result was used.

~~~powershell
.venv/Scripts/python -m pytest -q -rs
docker build --target native -t quantrisk-native:local .
docker run --rm --network none quantrisk-native:local ctest --test-dir build --output-on-failure
docker run --rm --network none quantrisk-native:local python -m pytest -q tests/integration/test_native.py tests/statistical/test_engine.py tests/unit/test_risk.py
~~~

The real-data and dashboard tests require prepared inputs. Fresh-checkout CI runs the offline subset and may skip data-dependent checks. A GitHub-hosted workflow run was not requested or triggered.
