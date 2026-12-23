# Verification record | Version 2.0

| Environment | Python suite | Native suite | Static checks |
|---|---|---|---|
| Windows 11, CPython 3.12.10 | [123 passed](windows-pytest.txt), 105.47 s | Existing extension exercised by Python binding tests | Ruff clean and mypy clean, 33 files |
| Linux, local Docker image with current code mounted read-only | [123 passed](linux-verification.txt), 76.63 s | 6/6 CTest, 0.24 s | mypy clean, 33 files |

Before adding research modules, all 87 existing tests passed on Windows in 81.35 seconds. The current suite adds 36 cases including parametrizations. Both final runs included the cached real-data pipeline. The two platforms shared host resources, so durations are evidence of execution only. Linux reused the previously built unchanged C++ library. Local Windows application control previously blocked standalone GoogleTest execution. No Windows native executable pass is claimed.

Both environments emitted the Starlette test-client deprecation warning. The Windows end-to-end pipeline also emitted a statsmodels maximum likelihood convergence warning as in the baseline. The forecast implementation checks its ARIMA-family fit flag, retries with Powell and raises on a failed retry. The vintage experiment returned all expected forecasts. This does not establish global optimality.

## Additional checks

* Pathwise Gaussian identity and unchanged baseline tail metrics, plus all original MLE coefficients.
* Independent two-name joint default integration, covariance construction and sector restrictions.
* Two finite-book integrals, edge thresholds, likelihood-ratio identity and replicated checks for eight estimators.
* Matrix powers, probability conservation, absorption, invalid input rejection, scenario weighting and first-default valuation.
* Exact snapshot labels, date and frequency validation, incomplete lag history, target-quarter exclusion and saved error recomputation.
* Rank intervals, atoms, known logistic slope, reproducible pairs refits and preserved experiment hashes.

The [workflow](../../.github/workflows/ci.yml) builds C++ on Ubuntu and Windows Server 2022, checks the binding, runs lint, type checks, Python tests, a quick benchmark and uploads JUnit results. It is configured for pushes, pull requests and manual dispatch. There is no configured Git remote or hosted run here. Clean runners may skip original tests that require optional cached data. The numerical and archived-evidence tests use no live network.
