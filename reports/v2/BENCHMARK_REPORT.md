# Measured performance | Research release 2.0

Windows 11, Python 3.12.10, NumPy 2.3.5 and SciPy 1.16.3. Wall times were measured with perf_counter on a shared host. Timing and accuracy answer different questions. Results cover the Python reference implementations. The original [C++ versus NumPy experiment](../reference/BENCHMARK_REPORT.md) is unchanged.

## Annual simulation and inference

Each row uses 100,000 scenarios on 10,000 names, batches of 128 and one numerical-library thread. The interval time includes the two sets of 500 bootstrap resamples. Analytical times include both stressed loss and ES integration at 99.9%.

| Model | Simulation, s | Paths/s | Intervals, s | Analytical, ms | Mean error / SE |
|---|---:|---:|---:|---:|---:|
| Gaussian | 44.44 | 2,250 | 5.40 | 94.7 | -0.28 |
| Revolving | 45.19 | 2,213 | 3.89 | 108.6 | -0.06 |
| Student5 | 47.57 | 2,102 | 4.24 | Outside scope | +1.45 |
| Sector | 67.49 | 1,482 | 6.03 | Outside scope | +0.15 |

The analytical limit omits idiosyncratic sampling risk. Runtime savings reflect that change in the quantity estimated. All four simulations used the same normal streams. [Tail evidence](tail.json)

## Default-count event

Probability of at least 100 defaults in a homogeneous 1,000-name book with PD 1% and correlation 15%. Two integrals took 450.82 ms together and returned 0.00171779774455838. Each estimator used 64 independent seeds after one warm-up at each budget. Plain simulation uses a uniform indicator conditional on the market shock. It avoids drawing all borrower shocks. Conditioning integrates away that uniform. Tilted methods shift the market mean to -3. All Sobol methods use independent scrambles.

RMSE and bias use the factor integral as reference. Efficiency is the plain sample variance times elapsed time divided by the corresponding product for the method. Larger is better. The ratios do not account for squared bias. Extremely small observed variance can produce unstable ratios. [Raw benchmark](methods.json)

### 1,024 evaluations per replication

| Method | Mean | Bias | SD | RMSE | ms/run | Efficiency | Zero runs |
|---|---:|---:|---:|---:|---:|---:|---:|
| plain | 0.001602173 | -1.16e-04 | 1.25e-03 | 1.24e-03 | 1.061 | 1 | 15 |
| antithetic | 0.001647949 | -6.98e-05 | 1.08e-03 | 1.08e-03 | 1.089 | 1.29 | 9 |
| conditional | 0.001733332 | +1.55e-05 | 1.13e-03 | 1.12e-03 | 0.786 | 1.65 | 0 |
| tilted | 0.001723171 | +5.37e-06 | 9.57e-05 | 9.51e-05 | 1.294 | 139 | 0 |
| tilted conditional | 0.001720212 | +2.41e-06 | 7.25e-05 | 7.19e-05 | 1.738 | 181 | 0 |
| sobol | 0.001663208 | -5.46e-05 | 6.20e-04 | 6.17e-04 | 2.502 | 1.72 | 0 |
| sobol conditional | 0.001710644 | -7.15e-06 | 1.77e-04 | 1.76e-04 | 2.309 | 22.8 | 0 |
| sobol tilted conditional | 0.001717847 | +4.92e-08 | 4.45e-07 | 4.44e-07 | 5.825 | 1.43e+06 | 0 |

### 8,192 evaluations per replication

| Method | Mean | Bias | SD | RMSE | ms/run | Efficiency | Zero runs |
|---|---:|---:|---:|---:|---:|---:|---:|
| plain | 0.001703262 | -1.45e-05 | 4.71e-04 | 4.67e-04 | 10.886 | 1 | 0 |
| antithetic | 0.001775742 | +5.79e-05 | 5.16e-04 | 5.16e-04 | 10.436 | 0.867 | 0 |
| conditional | 0.001694805 | -2.30e-05 | 3.85e-04 | 3.83e-04 | 8.884 | 1.83 | 0 |
| tilted | 0.001714568 | -3.23e-06 | 3.57e-05 | 3.55e-05 | 11.460 | 165 | 0 |
| tilted conditional | 0.001715958 | -1.84e-06 | 2.48e-05 | 2.46e-05 | 11.966 | 329 | 0 |
| sobol | 0.001733780 | +1.60e-05 | 1.15e-04 | 1.16e-04 | 11.889 | 15.2 | 0 |
| sobol conditional | 0.001717530 | -2.68e-07 | 7.57e-06 | 7.52e-06 | 14.222 | 2.96e+03 | 0 |
| sobol tilted conditional | 0.001717798 | +2.45e-10 | 1.34e-09 | 1.35e-09 | 21.713 | 6.17e+10 | 0 |

Conditioning plus tilting makes this particular integrand smooth and effectively one-dimensional. Large Sobol gains apply to this event only. At 1,024 evaluations the plain estimator returned zero 15 times, a reason to avoid interpreting one run as definitive. At 8,192 evaluations antithetic pairing alone lost efficiency.

## Additional measurements

| Workload | Wall time | Check |
|---|---:|---|
| Five annual matrix steps | 0.239 ms | Five-year PD 15.6505% |
| One million accounts via multinomial counts | 0.383 ms | Maximum absolute state error 0.0007762 |
| Three illustrative ECL calculations | 1.237 ms | Independent performing-state recursion |
| 500 UCI pairs refits including setup and base fit | 61.96 s | 13 parameters including intercept |
| 200 exponential coverage experiments | 13.89 s | 40,000 bootstrap resamples |
| 531 ALFRED model predictions | 6.884 s | 59 historical information sets |
| 531 revised model predictions | 6.904 s | Maximum v1 gap below 1e-14 percentage points |

Forecast timings include fitting and prediction, excluding downloads and parsing. Sub-millisecond measurements are individual observations and should not be used for throughput claims. [Forecast evidence](comparison.json) and [coverage experiment](coverage.json).
