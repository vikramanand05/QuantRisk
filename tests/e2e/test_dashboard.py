from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from quantrisk.reporting.exports import exports


def test_export():
    files = exports("forecast", {"rolling": {"OLS": {"mae": 2}}, "expanding": {"OLS": {"mae": 1}}})
    assert "OLS" in files["html"] and "rolling" in files["csv"] and "2008Q1" in files["config.json"]


def test_workstation():
    if not Path("artifacts/forecast.json").exists():
        pytest.skip("Run pipeline")
    a = AppTest.from_file(str(Path("apps/dashboard/app.py").resolve()), default_timeout=120).run()
    assert not a.exception
    for page in a.sidebar.radio[0].options[1:]:
        a.sidebar.radio[0].set_value(page).run()
        assert not a.exception, page
        assert a.title[0].value == page
        if page != "Computational Benchmarks" or Path("artifacts/benchmarks.json").exists():
            assert not a.warning, page
