# Pre-extension independent audit

Before modifying the models I compared all 144 working files in the release allowlist with QuantRisk-Engine.zip. All matched. The SHA-256 digest was `53802c78ac231d3d27a609d92246cd3ca3ad11efcc38238b482e750efe8bdfa5`. Version 1.0.0 includes the frozen [experiment outputs](../reference/) and [original reports and digest inventory](../baselines/v1.0.0/). The repository had no committed history. The archive remains intact.

| Review area | Finding and validation response |
|---|---|
| Horizon | The UCI random split identifies next-month cross-sectional discrimination. Never use these predictions as annual US hazards. Keep the annual synthetic book separate. |
| Tail | The Gaussian engine uses disjoint normal streams, a single systematic shock and fixed severities. Its ES handles atoms correctly. At 99.9% only 100 of 100,000 draws populate the upper tail. Check both functionals, extend the existing VaR rank interval and separate simulation uncertainty from parameter risk. |
| Benchmark | Prior quadrature checks the mean and dispersion. Check capital and tail losses against a granular limit and validate a finite-book tail separately. |
| Estimation | The test-set resampling does not refit parameters. Use the training partition only for a separate pairs bootstrap. |
| Economics | Lagging revised FRED observations does not reconstruct the release set. Match calendar cutoffs, record vintage evidence and score on common outcomes. |
| Lifetime | One-year losses contain no migration information. Use declared hypothetical transition laws, with survival and discount checks. |
| Verification | Hosted workflow targets one OS. Add native and Python checks on two operating systems and distinguish local tests from hosted runs. |

This is an independent calculation and code review within the project. There is no external validation opinion or regulatory approval.
