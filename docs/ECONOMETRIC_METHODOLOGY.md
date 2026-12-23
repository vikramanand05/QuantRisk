# Delinquency forecasts

The outcome is the end-of-quarter rate for US commercial banks. Changes in a percentage level are multiplied by 100 to report basis points. Quarterly inputs use arithmetic means of monthly levels. Each origin includes the previous complete quarter. No evaluation observation enters its own design. The exercise assumes all prior-quarter values are known when predicting the next observation. Publication delays and subsequent revisions require ALFRED-style vintages for a real-time replication.

## Specification ledger

| Forecast | Information used |
|---|---|
| Persistence | Last observed delinquency |
| Mean and MA4 | All in-window observations or the last four |
| OLS | Constant and previous unemployment |
| Multiple | Constant, lagged outcome, lagged unemployment, lagged bill rate and previous unemployment change |
| AR2 | Two outcome lags and a constant |
| ARIMA | (1,1,0) without drift |
| ARIMAX | Same integrated error, with unemployment and bill levels lagged by one quarter |
| VAR | One lag of joint changes plus intercept, integrated back to levels |

No model gets a future macro observation. ARIMAX aligns the final training regressors with the penultimate quarter and passes the final observed macro row to forecast. VAR jointly predicts changes. Stress paths are a separate exogenous exercise.

Both windows score 2008 Q1 through 2025 Q4. FRED begins in 1991. Expanding uses all past data and rolling caps it at 40 observations. The 72 persistence errors need 73 levels including 2007 Q4. Moving the difference inside the test slice drops the first error. Compute bias as prediction minus realization. Dividing MAE by persistence MAE gives relative error.

Approximate 95% prediction intervals use in-window SD of innovations for persistence and moving average, sample SD for historical mean, observation intervals for OLS, and fitted model forecasts for dynamic specifications. These conditional intervals omit model selection uncertainty. Report actual coverage. Full-sample ADF, KPSS, Phillips–Perron, ACF/PACF, lead-lag correlations, differenced Granger tests, multiple-regression VIF, Ljung–Box and Breusch–Pagan tests are descriptive diagnostics. KPSS table endpoints are bounds. Granger results indicate conditional predictability and multiple testing matters. No causal interpretation is justified. The evaluation compares fixed candidates on a single historical episode.
