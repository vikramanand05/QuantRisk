# Stress design

The [Fed domestic files](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2026.htm) provide 2026 Q1 through 2029 Q1 unemployment and three-month Treasury percentages. For each date subtract the same-quarter supervisory baseline. Interpolate a moderate recession halfway to severe. The Fed supplies macro paths only. The mechanism below is an illustrative annual USD portfolio exercise independent of the Taiwan fit and US forecasts.

| Quantity | Change for one percentage point |
|---|---|
| PD log odds | +0.26 per unemployment point and +0.045 per rate point |
| LGD | +0.025 per unemployment point |
| CCF | +0.045 per unemployment point |
| Asset loading squared | +0.022 per unemployment point |

Clip LGD, CCF and dependence to [0,1]. Hold limits and drawn balances fixed. Falling short rates partly offset unemployment deterioration. Baseline shocks are zero, including when the baseline path itself changes.

Each path point is an overlapping one-year snapshot. A comparison uses the same quarter across paths, by default the maximum unemployment gap. Use common simulation seeds across shocks. The bridge changes PD first, LGD second and EAD third. This order allocates interactions and changes the contributions. Correlation changes dispersion while marginal expected loss remains fixed. Tail summaries include simulated losses at the chosen snapshot only.

Reverse stress solves for the unemployment-only gap that makes mean loss reach the target. It does not measure the probability of a macro event. Rates are unchanged for this search. The dashboard grid varies both shocks. Import Mapping and pass it to run to change slopes and the moderate fraction.
