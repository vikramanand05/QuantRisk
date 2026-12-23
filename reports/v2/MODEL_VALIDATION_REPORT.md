# Independent calculation review | QuantRisk 2.0

**Use decision** — Suitable for controlled research with the stated assumptions. The evidence supports numerical implementation on specific test cases. It does not establish predictive validity of the dependence structure, approved capital usage, or an accounting allowance. Review was performed within this project and is not external sign-off.

[Pre-change audit](AUDIT.md) · [Paper and equations](RESEARCH_PAPER.pdf) · [Test results](TEST_REPORT.md)

## Scope and challenge results

| Hypothesis | Independent challenge or comparator | Conclusion and remaining risk |
|---|---|---|
| A granular limit approximates Gaussian VaR | Evaluate the conditional loss at the lower factor quantile. Compare both correlation choices against full finite-book paths. | At 99.9%, ASRF gives USD 6.801M vs USD 6.666M MC for the original book and USD 3.174M vs USD 3.155M at 4%. Both analytical values fall in the corresponding rank intervals. Finite-book error remains unresolved. |
| Analytical ES approximates Gaussian ES | Adaptive integration of conditional loss over adverse factors compared with empirical positive-part ES. | At 99.9%, USD 7.767M vs USD 7.603M for the original book. At 99%, analytical ES is USD 5.519M near the upper bootstrap bound of USD 5.527M. Tail observations are scarce. |
| Student t preserves PD while amplifying joint distress | Integrate squared conditional PD against the scale density for two independent Gaussian numerators. Check 120,000 simulated pairs, marginal error below 0.004 and joint error below 0.0017. | Passed. A shared denominator raises default clustering even with zero Gaussian correlation. Five degrees of freedom is an assumption. |
| Sector factors reduce cross-sector covariance | Check positive definite covariance on the test book, unit diagonal and pairwise loading products. Require exact path equality at global share one. | Passed. Sector ES fell by about 19% at 99.9%. Independent sectors may miss common downturn effects. |
| Factor tilting estimates the same finite-book probability | Zero shift recovers plain paths. Compare replicated results with an independent integral. | About 13-fold RMSE reduction for shift -3 at 8,192 draws. Shift choice is specific to this event. |
| Randomized Sobol improves precision | Independent scrambles at powers 10 and 13 against IID simulation. | At 8,192 draws, direct Sobol RMSE was 1.16e-4 vs 4.67e-4. Discontinuities and effective dimension matter. |
| Antithetic pairing and conditioning improve efficiency | Compare replicate variance times wall time at matched evaluation counts. | Conditional efficiency was 1.83 at 8,192. Antithetic efficiency was 0.87. Negative dependence was insufficient to offset cost and run variability. |
| Migration changes lifetime PD | Matrix powers and a separate multinomial simulation of one million accounts. | Max absolute state error 0.0007762. The constant hazard approximation misses downgrades. Matrix entries have no empirical calibration. |
| The horizon changes discounted loss | Compute first-default masses independently from the performing submatrix raised to successive powers and the default column. Check a closed-form geometric case. | Both agree with direct CDF differences. The test checks arithmetic conditional on assigned stages, timing and weights. |
| Historical economic observations matter | 177 dated source files, 59 complete quarterly information sets, nine models and common revised outcomes. Recheck 531 revised predictions against v1. | Maximum revised difference below 1e-14 percentage points. ARIMA MAE increased 0.602 bp. Using revised outcomes and omitting 13 unavailable origins limits interpretation. |
| Training parameter uncertainty differs from conditional scoring uncertainty | 500 training-pairs refits versus inverse-information bands. Independently check a known binary-predictor slope and all archived coefficients. | Point estimates match v1. Information and bootstrap bands differ by feature. Cohort shift, clustering, selection and calibration uncertainty are excluded. |
| VaR and ES intervals have adequate coverage | 200 independent exponential-loss experiments with known population targets. | 95%, 92% and 93.5% coverage for rank, bootstrap ES and asymptotic ES. ES undercoverage warrants caution. No guarantee at 99.9% or for weighted paths. |
| Numerical integration can check a finite tail without MC | Separate normal-factor and beta order-statistic adaptive quadratures use different distributions and conditioning. | Both give 0.00171779774455838. Agreement is tighter than internal error estimates. Shared SciPy dependencies preclude implementation independence at the library level. |

## Controls and open findings

1. **High model risk.** Annual issuer PD, dependence, loss severity, exposure and migration assumptions need longitudinal evidence. Remain within synthetic sensitivity analysis. Do not map the Taiwan labels to a US annual book.
2. **High tail uncertainty.** Only 100 effective paths support 99.9% ES. Use multiple independent seeds, more paths and portfolio-specific proposal diagnostics before relying on small model differences. The finite event benchmark supplies no efficiency guarantee for heterogeneous VaR.
3. **Moderate revision risk.** Historical data through the prior quarter were available as of each target quarter end. Investigate earlier release calendars and first-release outcomes before interpreting this as a forecast at the start of a quarter.
4. **Execution risk.** One Windows statsmodels convergence warning appeared in the original and upgraded end-to-end suites. Retain per-fit convergence checks. Hosted runner behavior remains unobserved.

## Reference intervals for the Gaussian book

| Confidence level of loss | 95% VaR rank interval, USD | 95% ES percentile interval, USD | 95% ES normal interval, USD |
|---|---:|---:|---:|
| 99% | 4,439,189–4,563,281 | 5,345,011–5,526,675 | 5,360,740–5,525,264 |
| 99.9% | 6,479,242–6,945,200 | 7,348,345–7,846,877 | 7,350,715–7,854,782 |

[Full estimates](tail.json) use marginal IID scenario intervals. The continuous-law rank derivation can be conservative at atoms. Resampling cannot recover extremes outside the observed support. Normal ES inference assumes regularity near the quantile and finite variance of excess losses.
