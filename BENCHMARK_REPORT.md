> [Publication rerun, raw timings and comparability](docs/claim-audit.md)

> [Open the version 2.0 benchmark report](reports/v2/BENCHMARK_REPORT.md). The original version 1.0.0 record follows.

# Benchmark results

x86_64 · 18 logical CPUs visible · Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.41  
Python 3.12.16 · NumPy 2.3.5 · GNU 14.2.0  -O3 -DNDEBUG -fopenmp  
Median of 3 timed calls after warm-up. Batch 128. Book seed 42. Simulation seed 17.

|Names|Scenarios|Engine|Threads|Seconds|Scenarios/s|RSS MiB|Speedup|Mean USD|SE USD|99% VaR USD|99% ES USD|Gap in SE|
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1,000|10,000|numpy|1|0.5894|16,965|130.8|1.00×|114,070|1,035|481,722|576,547|0.000|
|1,000|10,000|cpp|1|0.7103|14,078|130.0|0.83×|114,032|1,049|490,952|599,554|-0.025|
|1,000|10,000|cpp|2|0.5233|19,109|130.0|1.13×|114,032|1,049|490,952|599,554|-0.025|
|1,000|10,000|cpp|4|0.2509|39,849|130.0|2.35×|114,032|1,049|490,952|599,554|-0.025|
|1,000|10,000|cpp|8|0.2170|46,084|130.1|2.72×|114,032|1,049|490,952|599,554|-0.025|
|10,000|10,000|numpy|1|5.5922|1,788|154.6|1.00×|1,068,890|9,405|4,529,643|5,278,580|0.000|
|10,000|10,000|cpp|1|4.8993|2,041|137.2|1.14×|1,068,685|9,562|4,506,847|5,537,491|-0.015|
|10,000|10,000|cpp|2|4.7486|2,106|137.1|1.18×|1,068,685|9,562|4,506,847|5,537,491|-0.015|
|10,000|10,000|cpp|4|2.7270|3,667|137.1|2.05×|1,068,685|9,562|4,506,847|5,537,491|-0.015|
|10,000|10,000|cpp|8|2.1543|4,642|137.2|2.60×|1,068,685|9,562|4,506,847|5,537,491|-0.015|
|10,000|100,000|numpy|1|43.8750|2,279|158.2|1.00×|1,071,166|3,002|4,496,524|5,443,002|0.000|
|10,000|100,000|cpp|1|58.4594|1,711|136.7|0.75×|1,068,955|3,008|4,491,202|5,491,141|-0.520|
|10,000|100,000|cpp|2|34.2219|2,922|136.1|1.28×|1,068,955|3,008|4,491,202|5,491,141|-0.520|
|10,000|100,000|cpp|4|22.4089|4,463|136.1|1.96×|1,068,955|3,008|4,491,202|5,491,141|-0.520|
|10,000|100,000|cpp|8|16.2538|6,152|136.1|2.70×|1,068,955|3,008|4,491,202|5,491,141|-0.520|

Speedup is NumPy time divided by the row time. Values below one indicate slower execution. RSS is sampled process memory. Native thread counts replay the same paths. Each gap compares means using the pooled standard error. Raw timings and settings are in benchmarks.json.

## Execution environment

Intel Core Ultra 5 125H, 18 logical CPUs visible in Docker Desktop. The Linux CPU cgroup reported no fixed quota. GCC 14.2.0 compiled Release code using -O3 -DNDEBUG -fopenmp. Python 3.12.16 with NumPy 2.3.5 used a vectorized, 128-scenario batch reference. The timings are from a shared development host during other build and verification work. The runs were neither CPU-pinned nor isolated. Re-measure on the intended hardware before making capacity decisions.

Each workload warms both paths, then records three full simulation calls per implementation. The median includes input checks and normal generation. Reported RSS samples include interpreter memory. Independent streams should agree statistically. On the largest workload the means differed by 0.52 pooled standard errors. Single-thread C++ was slower than NumPy on two workloads. With eight threads the billion-draw run reached 6,152 scenarios/s, or 2.70× the paired NumPy throughput.
