# Data access and attribution

The quick start generates artificial accounts locally. [A 12-row sample](sample/synthetic.csv) contains the first 12 rows produced by the default 10,000-name generator at seed 42, rounded for inspection. The fields are annual borrower PD, fixed LGD, limit and drawn balance in USD, credit conversion factor, systematic variance fraction, EAD and expected loss. Segment, grade and sector are synthetic labels.

## Source boundaries

| Study | Input and attribution | Transformation |
|---|---|---|
| Next-month default | I-Cheng Yeh, [Default of Credit Card Clients, UCI](https://doi.org/10.24432/C55S3H) | 30,000 Taiwanese credit accounts. Features use six months of payment history. No borrower records are committed. |
| US delinquency | Board of Governors of the Federal Reserve System (US), [DRCCLACBS](https://fred.stlouisfed.org/series/DRCCLACBS), via FRED and ALFRED, Federal Reserve Bank of St. Louis | Quarterly, seasonally adjusted rate on commercial bank credit card loans. Target in percentage points. |
| Labour market | US Bureau of Labor Statistics, [UNRATE](https://fred.stlouisfed.org/series/UNRATE), via FRED and ALFRED | Seasonally adjusted monthly unemployment rate, averaged by quarter. |
| Interest rates | Board of Governors of the Federal Reserve System (US), [TB3MS](https://fred.stlouisfed.org/series/TB3MS), via FRED and ALFRED | Monthly three-month Treasury bill discount rate, averaged by quarter. |
| Stress | Board of Governors, [2026 supervisory scenarios](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2026.htm) | Two macro paths plus an illustrative midpoint. All credit transmission coefficients are assumed. |

The three US series carry the public-domain citation-requested tag. [Quarterly aggregate inputs](../reports/v2/revised_inputs.csv), forecasts and model summaries accompany the research. The MIT licence covers the project code. Consult the sources for applicable data terms.

## Acquisition

Run from the checkout root in the installed environment.

~~~shell
python -m quantrisk.data.prepare
python -m scripts.fetch_vintages
python -m scripts.study_vintages
~~~

The first command prepares the original data and can refresh local metadata. Preserve the [reference hashes](../reports/reference/manifest.json). The other commands retrieve and check [177 historical snapshots](../reports/v2/vintages.json) against their exact dates and digests. No API key is required by these public CSV endpoints. The [release-date design](../docs/mathematical-foundations.md) excludes the current quarter from model inputs. Raw downloads, full synthetic books, fitted objects and cached panels stay local.

For the revised series, October 2025 unemployment was unavailable. The final quarter mean uses November and December. The historical evaluation ends in 2025 Q4 and uses inputs only through 2025 Q3. See [source controls](../docs/DATA_PROVENANCE.md).
