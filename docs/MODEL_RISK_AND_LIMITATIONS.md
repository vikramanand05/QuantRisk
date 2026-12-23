# Model risk register

| Risk | Evidence and control | Residual exposure |
|---|---|---|
| Population transfer | Three independent source and result paths | No Taiwan-to-US calibration or external validation |
| Label horizon | Explicit next-month, quarterly and synthetic annual labels | No empirical transition from monthly to annual PD |
| Model selection | Disjoint tuning, calibration, selection and holdout rows | Finite-sample optimism and repeated borrower profiles |
| Macroeconomic revisions | Checksums and dated manifest | Real-time vintages and publication lags unavailable |
| Forecast stability | Two walk-forward windows, residual and coverage diagnostics | Structural breaks, autocorrelation and heteroskedasticity |
| Recoveries and utilization | Explicit segment parameters, beta LGD and CCF stresses | No observed recovery timing, systematic LGD residual or prepayment |
| Portfolio tail | Analytical means, deterministic integration and independent simulation | Gaussian dependence has weak extreme joint tails, no contagion or migration |
| Reverse stress | Bracketed single-factor inversion | Illustrative slopes, no calibrated likelihood or feasible joint path constraint |
| Operations | Bounded jobs, scoped local ports, migrations | No durable job queue, authentication, disaster recovery or model governance workflow |

This is a quantitative research and engineering portfolio project. It carries no regulatory certification and should not be used for lending decisions, accounting reserves or supervisory submissions. Independent numerical checks in this repository are internal validation exercises. They do not constitute review by an independent institution.
