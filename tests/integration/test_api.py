import time

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app
from quantrisk.data.prepare import FIELDS
from quantrisk.database.store import Store


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app("sqlite:///" + (tmp_path / "lab.db").as_posix(), tmp_path)) as c:
        yield c


def test_routes(client):
    assert len(client.get("/openapi.json").json()["paths"]) >= 14 and client.get(
        "/health"
    ).json() == {"status": "ok"}


def test_missing(client):
    assert client.get("/api/v1/reports/bogus").status_code == 404


def test_limits(client):
    for data in [{"n": -1}, {"n": 10**9}, {"rho": 1.01}, {"path": "../../"}]:
        assert client.post("/api/v1/portfolio/generate", json=data).status_code == 422


def test_bad_model(client):
    assert (
        client.post(
            "/api/v1/credit-risk/predict",
            json={"model_id": "../", "fields": dict.fromkeys(FIELDS, 20)},
        ).status_code
        == 422
    )


def test_persistence(tmp_path):
    url = "sqlite:///" + (tmp_path / "test.db").as_posix()
    db = Store(url)
    db.create("abc", "model", {"seed": 5})
    db.update("abc", "completed", {"auc": 0.6})
    db.engine.dispose()
    new = Store(url)
    assert new.get("abc")["result"]["auc"] == 0.6
    new.engine.dispose()


def test_concurrent(client):
    pid = client.post("/api/v1/portfolio/generate", json={"n": 100}).json()["id"]
    assert client.get("/api/v1/portfolio/" + pid).json()["result"]["borrowers"] == 100
    jobs = [
        client.post("/api/v1/simulation/run", json={"portfolio_id": pid, "scenarios": 500}).json()[
            "id"
        ]
        for i in range(2)
    ]
    assert jobs[0] != jobs[1]
    for i in range(300):
        rows = [client.get("/api/v1/simulation/" + j).json() for j in jobs]
        if all(r["status"] == "completed" for r in rows):
            break
        time.sleep(0.05)
    assert (
        rows[0]["result"]["var99"] == rows[1]["result"]["var99"] and rows[0]["result"]["mean"] > 0
    )


def test_budget(client, monkeypatch):
    monkeypatch.setenv("MAX_DRAWS", "500")
    pid = client.post("/api/v1/portfolio/generate", json={"n": 100}).json()["id"]
    assert client.post("/api/v1/simulation/run", json={"portfolio_id": pid}).status_code == 413
