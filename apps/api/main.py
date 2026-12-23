"""Local research service. Only server-created IDs can select artifacts."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from threading import BoundedSemaphore
from uuid import uuid4

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from quantrisk.config import limit
from quantrisk.credit.model import predict, train
from quantrisk.database.store import Store
from quantrisk.econometrics.study import research
from quantrisk.portfolio.book import Assumptions, generate, summary
from quantrisk.simulation.engine import simulate_portfolio_losses
from quantrisk.simulation.risk import risk
from quantrisk.stress.scenarios import Mapping, run

from .schemas import Book, Health, Job, Prediction, Score, Simulation, Stress

log = logging.getLogger("uvicorn.error")
ROOT = Path("artifacts")
PREFIX = "/api/v1"


def read(path):
    if not path.exists():
        raise HTTPException(404, "Research artifact unavailable")
    return json.loads(path.read_text())


def create_app(url=None, root=ROOT):
    root.mkdir(exist_ok=True, parents=True)
    db = Store(url)
    workers = limit("JOB_WORKERS", 2)
    slots = BoundedSemaphore(workers + limit("JOB_QUEUE", 6, 0))
    pool = ThreadPoolExecutor(workers)

    @asynccontextmanager
    async def lifespan(app):
        yield
        pool.shutdown(wait=True)
        db.engine.dispose()

    api = FastAPI(title="QuantRisk Engine", version="1.0.0", lifespan=lifespan)

    @api.exception_handler(HTTPException)
    async def http_error(req, e):
        return JSONResponse(
            status_code=e.status_code,
            content={"error": {"status": e.status_code, "message": e.detail}},
        )

    def get(i, kind=None):
        rec = db.get(i, kind)
        if not rec:
            raise HTTPException(404, "Unknown experiment")
        return rec

    def submit(kind, config, fn):
        if not slots.acquire(blocking=False):
            raise HTTPException(429, "Experiment queue full")
        i = uuid4().hex

        def work():
            try:
                db.update(i, "running")
                data = fn(i)
                db.update(i, "completed", data)
                log.info(json.dumps({"event": "completed", "id": i, "kind": kind}))
            except Exception as e:
                log.exception(json.dumps({"event": "failed", "id": i, "kind": kind}))
                db.update(i, "failed", {"error": type(e).__name__})
            finally:
                slots.release()

        try:
            db.create(i, kind, config)
            initial = get(i)
            pool.submit(work)
            return initial
        except Exception:
            slots.release()
            raise

    @api.get("/health")
    def health() -> Health:
        return Health(status="ok")

    @api.get(PREFIX + "/datasets")
    def datasets() -> dict:
        return read(Path("data/manifest.json"))

    @api.get(PREFIX + "/models")
    def models() -> list[dict]:
        return (
            [{"id": "reference", "status": "completed"}] if (root / "credit.json").exists() else []
        ) + db.models()

    @api.post(PREFIX + "/models/train", status_code=202, response_model=Job)
    def fit():
        return submit("model", {"split_seed": 83}, lambda i: train(root / i))

    @api.get(PREFIX + "/models/{model_id}/validation")
    def validation(model_id: str) -> dict:
        return read(root / "credit.json") if model_id == "reference" else get(model_id, "model")

    @api.post(PREFIX + "/credit-risk/predict")
    def predict_pd(req: Prediction) -> Score:
        if req.model_id != "reference" and get(req.model_id, "model")["status"] != "completed":
            raise HTTPException(409, "Model not ready")
        directory = root if req.model_id == "reference" else root / req.model_id
        if not (directory / "credit.joblib").exists():
            raise HTTPException(404, "Train first")
        return Score(
            horizon="Taiwan next month",
            probabilities=predict(
                joblib.load(directory / "credit.joblib"), pd.DataFrame([req.fields])
            ),
        )

    @api.post(PREFIX + "/portfolio/generate", response_model=Job)
    def portfolio(req: Book):
        params = Assumptions(
            n=req.n,
            seed=req.seed,
            ccf=req.ccf,
            rho=Assumptions().rho if req.rho is None else (req.rho,) * 3,
        )
        p = generate(params)
        i = uuid4().hex
        p.to_parquet(root / (i + ".parquet"))
        db.create(i, "portfolio", p.attrs["synthetic"])
        db.update(i, "completed", summary(p))
        return get(i)

    @api.get(PREFIX + "/portfolio/{portfolio_id}", response_model=Job)
    def portfolio_result(portfolio_id: str):
        return get(portfolio_id, "portfolio")

    def inputs(req, multiplier):
        p = get(req.portfolio_id, "portfolio")
        if p["config"]["n"] * req.scenarios * multiplier > int(limit("MAX_DRAWS", 3000000000)):
            raise HTTPException(413, "Simulation budget exceeded")
        return root / (req.portfolio_id + ".parquet")

    @api.post(PREFIX + "/simulation/run", response_model=Job, status_code=202)
    def simulation(req: Simulation):
        path = inputs(req, 1)

        def task(i):
            p = pd.read_parquet(path)
            l, c, _ = simulate_portfolio_losses(
                p,
                req.scenarios,
                req.seed,
                engine=req.engine,
                threads=req.threads,
                independent=req.independent,
            )
            return risk(l, c, len(p), req.threshold or 2 * p.el.sum())

        return submit("simulation", req.model_dump(), task)

    @api.get(PREFIX + "/simulation/{run_id}", response_model=Job)
    def sim_result(run_id: str):
        return get(run_id, "simulation")

    @api.post(PREFIX + "/forecast/run", response_model=Job, status_code=202)
    def forecast():
        return submit(
            "forecast", {"start": "2008Q1", "end": "2025Q4"}, lambda i: research(root / i)
        )

    @api.post(PREFIX + "/stress/run", response_model=Job, status_code=202)
    def stress(req: Stress):
        path = inputs(req, 3)
        return submit(
            "stress",
            req.model_dump(),
            lambda i: run(
                pd.read_parquet(path),
                req.scenarios,
                req.seed,
                req.engine,
                req.threads,
                req.threshold,
                Mapping(req.unemployment, req.rate, moderate_fraction=req.moderate_fraction),
                req.quarter,
            ),
        )

    @api.get(PREFIX + "/stress/{run_id}", response_model=Job)
    def stress_result(run_id: str):
        return get(run_id, "stress")

    @api.get(PREFIX + "/benchmarks")
    def benchmarks() -> dict:
        return read(root / "benchmarks.json")

    @api.get(PREFIX + "/reports/{report_id}", response_model=Job)
    def report(report_id: str):
        return get(report_id)

    return api


app = create_app()
