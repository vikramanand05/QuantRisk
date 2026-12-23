# Reproducing research release 2.0

Start at the repository root with Python 3.12. Use the [original setup instructions](../../README.md) for the API, dashboard and native build. The research modules also work in a Python-only environment. In an activated clean environment run the following.

~~~sh
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m pytest tests/research -q
python -m scripts.study_methods
python -m scripts.study_coverage
python -m scripts.fetch_vintages
python -m scripts.study_vintages
~~~

The vintage fetcher uses public ALFRED CSV endpoints and caches 177 files in data/alfred. The analysis checks file hashes against [the inventory](vintages.json) and exact series and date headers. If the upstream archive changes, review the differences and retain the original hashes for this study. [Revised inputs](revised_inputs.csv) come from the v1 processed US panel through 2025Q4. The [original manifest](../reference/manifest.json) gives attribution and dates. [Delinquency](https://alfred.stlouisfed.org/series?seid=DRCCLACBS), [unemployment](https://alfred.stlouisfed.org/series?seid=UNRATE) and [Treasury bills](https://alfred.stlouisfed.org/series?seid=TB3MS) are sourced from the St. Louis Fed archives. The US comparison uses percentages and reports errors multiplied by 100 in basis points.

The tail and coefficient study requires data/processed/uci.parquet. This workspace already has the input. On a clean checkout run the existing preparation command once, with internet access. It also retrieves the original US and stress data.

~~~sh
python -m quantrisk.data.prepare
python -m scripts.study_tail
python -m pytest -q -rs
python -m ruff check src apps benchmarks tests scripts
python -m mypy src/quantrisk apps/api
~~~

The [UCI source](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) is the 30,000-row Taiwan sample. Check its archive checksum against the v1 manifest before comparing coefficients. The tail script uses the 15,000 training indices from the original stratified split. The first baseline directory contains the original reports and the checksums of all frozen evidence. Unit tests recheck the hashes. Native binding tests require the platform build in the README.

## Outputs and controls

Study scripts write new results in reports/current/v2. The reviewed files in reports/v2 remain separate. Compare the following fields.

* **tail.json** — Seed 42 book, seed 17 paths, global shares 1 and 0.6, optional t degrees 5, intervals seed 412 and pairs seed 742. Compare means, quantiles and ES with tolerance for floating-point differences. The script checks the original simulation at relative tolerance 1e-10.
* **methods.json** — Market shift -3, seed zero warm-up excluded, seeds 1 to 64 for both budgets. Matrix draws seed 41. Compare numerical fields independently of wall times.
* **coverage.json** — Exponential draws seed 517, independent resampling seeds 0 to 199. Each of 200 trials uses 5,000 draws and 200 bootstrap samples.
* **nowcasts.csv, comparison.json and vintages.json** — Check 1,062 model-panel rows and the snapshot checksums. Timestamps and numerical optimizer roundoff may differ. Reproduction checks fail if the maximum revised prediction difference exceeds 0.0001 percentage point.

## Paper and archive

The typesetting script renders the reviewed release, including fixed narrative text. It does not automatically reinterpret new studies. These optional packages are only needed for PDF preparation.

~~~sh
python -m pip install reportlab==5.2.0 pypdf==7.4.2
python -m scripts.paper
python scripts/package.py
~~~

The public source archive is QuantRisk-public.zip. It excludes the local environment, raw source files, fitted objects and native binaries. The original archive is preserved separately. The versioned baseline reports and experiments are also included in the new archive.
