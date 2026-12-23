# Reproducing the study

Use the checkout as the working directory. Use the Python lock in requirements.txt and Python 3.12. Rebuild the native module on the target system. The Docker image selects the CPU distribution of the same XGBoost release. The raw datasets are cached locally and excluded from the source distribution. Preserve data/raw, data/manifest.json and data/processed/checksums.json together for exact reruns. Compare hashes with reports/reference/manifest.json before attributing changes to model logic.

~~~bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pip install -e . --no-deps
export PYTHONPATH="$PWD/src:$PWD"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
sh scripts/build_cpp.sh
alembic upgrade head
sh scripts/research.sh
python scripts/audit.py
python scripts/notebooks.py
python scripts/publish.py
python -m pytest -q
python -m ruff check src apps benchmarks tests scripts
python -m mypy src/quantrisk apps/api
~~~

On Windows follow WINDOWS_SETUP.md, then run the last Python steps with .venv/Scripts/python. The scripts use a working directory of the repository root. Publishing writes local aggregate reports. The packaged reference files are a recorded run. Keep new run outputs separate when comparing vintages. The dashboard requires training artifacts for individual score analysis.

Data acquisition uses HTTPS with local content-addressed caching. Pass --refresh to python -m quantrisk.data.download to request a new release. Rerun prepare, all training and the audit afterwards. Do not refresh while training jobs are active.

Fixed seeds include 83 for splitting, 39 for XGBoost, 21 for cross-validation, 277 for bootstrap, 42 for the book and 17 for Monte Carlo. The native RNG uses one deterministic stream per scenario. Reproducibility is scoped to the same compiled standard library. Parallel arithmetic, solver tolerances, changed source releases and CPU timing vary across platforms.

The audit verifies all seven raw hashes and processed checksums, independently integrates two portfolio moments, checks analytical versus simulated mean within five Monte Carlo standard errors, solves a constrained allocation and scores the holdout again after excluding matched feature vectors. Inspect TEST_REPORT.md and FINAL_AUDIT.md for the observed run.


## Local workstation

Prepare data and model artefacts before opening the full workstation. On Windows run `./scripts/start.ps1` after setup. On Linux use separate terminals with the same environment and repository root.

~~~sh
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8017
python -m streamlit run apps/dashboard/app.py --server.address 127.0.0.1 --server.port 8502
~~~

Open [the dashboard](http://127.0.0.1:8502/) or [API documentation](http://127.0.0.1:8017/docs). For the lightweight offline path use `python -m scripts.quickstart`. Read the [research protocol](../reports/v2/REPRODUCE.md) for the historical-vintage and uncertainty studies.
