# Credit portfolio tails, migration and real-time inference

**Research release 2.0 · December 2026**  
[Full paper with derivations](RESEARCH_PAPER.pdf) · [Validation](MODEL_VALIDATION_REPORT.md) · [Benchmark](BENCHMARK_REPORT.md) · [Tests](TEST_REPORT.md) · [Reproduction](REPRODUCE.md) · [Baseline](../baselines/v1.0.0/)

## Findings

The main source of variation in this experiment was the dependence assumption. Replacing the Gaussian copula with a five-degree Student t copula more than doubled 99.9% Expected Shortfall on the same synthetic exposures. Portfolio EL stayed fixed by construction. The spread across specifications was much larger than the simulation intervals within each specification.

| Annual USD millions | Mean | VaR 99% | ES 99% | VaR 99.9% | ES 99.9% |
|---|---:|---:|---:|---:|---:|
| Original Gaussian | 1.071 | 4.497 | 5.443 | 6.666 | 7.603 |
| 4% revolving retail illustration | 1.072 | 2.444 | 2.751 | 3.155 | 3.444 |
| Student t, 5 degrees | 1.080 | 8.401 | 11.225 | 15.095 | 17.392 |
| Gaussian with sector factors | 1.072 | 3.802 | 4.515 | 5.349 | 6.148 |

All rows use 100,000 seeded paths and the same 10,000 synthetic borrowers. [Loss estimates, intervals and refits](tail.json) include full precision. The [Basel II](https://www.bis.org/publ/bcbs107.pdf) paragraph 329 illustration uses a fixed 4% correlation. Its analytical loss quantile of USD 3.174M less USD 1.072M EL gives USD 2.102M unexpected loss. The original heterogeneous correlations produce USD 5.729M under the same granular approximation. The experiment does not establish eligibility or regulatory capital.

## Finite portfolio and simulation error

The event of 100 or more defaults among 1,000 equally weighted names with PD 1% and correlation 15% had probability 0.1717798%. Integrating over the market factor and integrating over a uniform order statistic agreed within 6e-18 in absolute probability. A Gaussian mean shift reduced RMSE from 4.67e-4 to 3.55e-5 at 8,192 draws. See [replicated results](methods.json). Gains on this smooth low-dimensional benchmark cannot be assumed for the full heterogeneous portfolio.

In an [exponential-loss diagnostic](coverage.json), empirical coverage of nominal 95% intervals was 95.0% for VaR, 92.0% for bootstrap ES and 93.5% for normal ES. With 200 trials, this provides limited evidence about calibration. On the separate Taiwan cohort, 500 training-row refits placed the standardized serious-arrears coefficient between 0.432 and 0.546 at the central 95%, compared with 0.433 to 0.542 using observed information. This is a next-month association.

## Migration and lifetime losses

For an illustrative B-rated account, five-year cumulative default was 15.6505%, versus 9.6079% if the one-year 2% hazard were held constant. The weighted discounted first-default loss was USD 1,285.71 over the first year's defaults and USD 5,616.50 over five years. The [IFRS 9-inspired](https://www.ifrs.org/content/dam/ifrs/project/fi-impairment/ifrs-standard/published-documents/project-summary-july-2014.pdf) exercise fixes stages, transitions and recovery assumptions externally. The impaired example uses a separate expected cash-flow shortfall.

## What revisions changed

[ALFRED](https://alfred.stlouisfed.org/series?seid=DRCCLACBS) supplied three dated series at 59 quarter ends. The 13 earlier delinquency snapshots from 2008Q1 to 2011Q1 returned HTTP 404. No revised inputs were substituted. These are nowcasts at the end of the target quarter, using observations only through the prior quarter. The scoring target is the same fixed revised outcome in both panels.

| MAE in basis points | Revised | Historical | Difference |
|---|---:|---:|---:|
| Persistence | 9.831 | 10.102 | +0.271 |
| ARIMA | 6.826 | 7.428 | +0.602 |
| ARIMAX | 6.787 | 7.275 | +0.488 |
| VAR | 7.002 | 7.514 | +0.512 |

The difference is model-specific. Two weak models had slightly lower errors with historical inputs. Serial dependence, excluded crisis years and the small sample limit ranking claims. [All nine models](comparison.json) · [Matched forecasts](nowcasts.csv) · [Vintage inventory](vintages.json).

## Evidence for use

The experiments support teaching, sensitivity analysis and further model development. Annual default panels, migration histories, recoveries, loss timing and release-calendar validation remain necessary for operational use. The baseline [Taiwan classification and 72-quarter revised forecasts](../reference/RESEARCH_FINDINGS.md) retain their original interpretation.
