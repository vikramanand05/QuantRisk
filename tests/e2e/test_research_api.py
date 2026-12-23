"""Exercise the HTTP contracts with real local input files, when available."""

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app
from quantrisk.data.prepare import FIELDS, load


def test_research_pipeline(tmp_path):
    if not Path("data/processed/uci.parquet").exists():
        pytest.skip("Run ingestion")
    with TestClient(create_app("sqlite:///" + (tmp_path / "jobs.db").as_posix(), tmp_path)) as api:
        v = "/api/v1/"

        def job(path, payload=None):
            r = api.post(v + path, json=payload)
            assert r.status_code == 202, r.text
            i = r.json()["id"]
            limit = time.monotonic() + 300
            while time.monotonic() < limit:
                result = api.get(v + "reports/" + i).json()
                if result["status"] == "completed":
                    return i, result["result"]
                assert result["status"] != "failed", result
                time.sleep(0.25)
            raise TimeoutError(i)

        assert api.get(v + "datasets").json()["uci"]["rows"] == 30000
        i, m = job("models/train")
        assert (
            api.get(v + "models/" + i + "/validation").json()["result"]["champion"] == m["champion"]
        )
        assert api.get(v + "models").json()[0]["id"] == i
        fields = load("uci")[FIELDS].iloc[0].to_dict()
        pred = api.post(v + "credit-risk/predict", json={"model_id": i, "fields": fields}).json()
        assert 0 < pred["probabilities"][m["champion"]][0] < 1
        pid = api.post(v + "portfolio/generate", json={"n": 200}).json()["id"]
        sid, s = job("stress/run", {"portfolio_id": pid, "scenarios": 500})
        assert (
            api.get(v + "stress/" + sid).json()["result"]["results"]["Severe"]["snapshot"]["el"]
            > s["results"]["Baseline"]["snapshot"]["el"]
        )
        _, f = job("forecast/run")
        assert f["expanding"]["Persistence"]["n"] == 72
