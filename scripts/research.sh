#!/bin/sh
set -eu
export PYTHONPATH="$(pwd)/src:$(pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
mkdir -p artifacts data/raw data/processed data/synthetic
python -m quantrisk.data.download
python -m quantrisk.data.prepare
python -m quantrisk.credit.model
python -m quantrisk.portfolio.book
python -m quantrisk.econometrics.study
python -m quantrisk.stress.scenarios
python benchmarks/run.py
