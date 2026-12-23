# Source contract

The [manifest](../data/manifest.json) retains exact downloaded URLs, UTC timestamps, geography, SHA-256, raw filenames, periods, missing counts and duplicate checks. Source files are cached by content digest. A per-series pointer selects the current release. Cached bytes are verified before reuse. Save the raw directory with the matching manifest to preserve the vintage. Public endpoints can revise their history.

| Source | Treatment | Scope |
|---|---|---|
| [UCI Default of Credit Card Clients](https://doi.org/10.24432/C55S3H) | Excel header row two, ID used only as a key, six months ending September 2005 | Taiwan, next-month binary target, amounts in NT dollars |
| [DRCCLACBS](https://fred.stlouisfed.org/series/DRCCLACBS) | Seasonally adjusted quarterly end-of-period percent | US commercial banks |
| [UNRATE](https://fred.stlouisfed.org/series/UNRATE) | Seasonally adjusted monthly percent, arithmetic quarter mean | US unemployment |
| [TB3MS](https://fred.stlouisfed.org/series/TB3MS) | Monthly discount-basis percent averaged by quarter | US Treasury bills |
| [Federal Reserve 2026 final domestic data](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2026.htm) | Historic series and 13-quarter baseline and severely adverse paths | US supervisory exercise |

October 2025 UNRATE is missing because [BLS suspended CPS collection](https://www.bls.gov/cps/methods/2025-federal-government-shutdown-impact-cps.htm). The two available months represent 2025 Q4. Other incomplete monthly quarters are excluded. Alignment rejects gaps inside the joint sample. The delinquency benchmark only needs delinquency levels. Missing historical Fed columns outside the selected unemployment and three-month rate variables are counted and retained.

Repeated borrower attributes do not identify repeated customers. Unique IDs are required. Negative statement balances are retained. Payment ratio uses the latest recorded payment over the preceding statement with an NT$100 denominator floor and [0,5] clipping. Only named payment, bill and limit fields enter the score. No demographic or identifier predictors. No US variable enters training. Source licenses apply to the original data. The repository license covers project code only.
