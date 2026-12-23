> [Open the version 2.0 research report](reports/v2/RESEARCH_REPORT.md). The original version 1.0.0 record follows.

# QuantRisk research findings

## Delinquency at US commercial banks

Recomputing absolute quarterly changes from 73 levels, 2007 Q4 to 2025 Q4, yields **15.4444 bp**. The supplied 15.44 bp reference matches at two decimals. Each forecast uses a prior-quarter information set. Revised data and delayed releases limit real-time interpretation.

|Model|Expanding MAE bp|Rolling MAE bp|Expanding RMSE bp|Expanding bias bp|95% coverage|Relative MAE|
|---|---:|---:|---:|---:|---:|---:|
|ARIMA|11.03|11.99|19.10|0.88|94.4%|0.714|
|ARIMAX|11.24|12.62|19.82|1.82|91.7%|0.728|
|VAR|12.14|13.86|20.85|1.10|90.3%|0.786|
|AR2|12.50|13.84|19.66|3.55|95.8%|0.809|
|Persistence|15.44|15.44|23.73|2.31|91.7%|1.000|
|Multiple|18.77|15.87|50.72|7.85|94.4%|1.215|
|MA4|34.22|34.22|49.36|4.80|90.3%|2.215|
|OLS|140.55|99.80|154.59|113.67|63.9%|9.100|
|Mean|145.87|103.57|157.59|111.52|66.7%|9.445|

The full-sample level ADF p-value was 0.2013 versus 0.0003626 in first differences. The multiple regression's residual Ljung–Box p-value was 6.972e-06 at lag four and its Breusch–Pagan p-value was 0.003863. Interpret level regressions cautiously. Comparisons are descriptive, with no test of universal model superiority.

## Synthetic credit book

10,000 annual USD accounts generated with seed 42 give EAD $86,308,678. EAD-weighted PD is 2.387%. A separate 100,000-scenario NumPy experiment produced mean $1,071,166 versus analytical $1,072,009. The 99% VaR was $4,496,524 and ES $5,443,002.

At 2027Q3, the largest unemployment gap, compare 10,000 simulations per path using numpy and common random numbers. PD and LGD are EAD-weighted means.

|Path|Unemployment %|3m rate %|PD|LGD|EAD USD|EL USD|99% VaR USD|99% ES USD|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Baseline|4.30|3.10|2.39%|43.38%|86,308,678|1,072,009|4,529,643|5,278,580|
|Moderate|7.15|1.60|4.27%|50.26%|96,611,984|2,407,727|10,355,315|11,977,223|
|Severe|10.00|0.10|7.44%|57.18%|106,915,291|5,130,017|20,866,587|23,924,136|

At unchanged rates the assumed unemployment-only increase to reach $3,216,026 of annual EL is 3.641 percentage points. This is a deterministic threshold calculation. All portfolio probabilities, balances, recovery behavior, dependence, macro coefficients and the moderate path are illustrative. The baseline and severe macro inputs come from the Fed. The Taiwan model plays no part in these losses.

## Borrower scoring

The separate Taiwan study selected XGBoost by validation Brier. See MODEL_VALIDATION_REPORT.md for final holdout evidence and population limits.
