"""Fetch immutable ALFRED snapshots. Run from the repository root."""

import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

from quantrisk.data.download import publish

ROOT = Path("data/alfred")
URL = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"


def fetch(pair):
    key, day = pair
    path = ROOT / f"{key}_{day}.csv"
    if path.exists() and path.with_suffix(".utc").exists():
        return
    for pause in (1, 3, 7):
        try:
            r = requests.get(URL, params={"id": key, "vintage_date": day}, timeout=35)
            r.raise_for_status()
            if r.content.decode("utf-8-sig").splitlines()[
                0
            ] != "observation_date," + key + "_" + day.replace("-", ""):
                raise ValueError("wrong vintage")
            path.with_suffix(".utc").write_text(dt.datetime.now(dt.UTC).isoformat())
            publish(path, r.content)
            time.sleep(0.3)
            return
        except (ValueError, requests.RequestException, IndexError) as exc:
            error = str(exc)
            time.sleep(pause)
    print(key, day, error, flush=True)
    return day


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    jobs = [
        (k, str(q.end_time.date()))
        for q in pd.period_range("2011Q2", "2025Q4", freq="Q")
        for k in ("DRCCLACBS", "UNRATE", "TB3MS")
    ]
    with ThreadPoolExecutor(4) as pool:
        failed = list(filter(None, pool.map(fetch, jobs)))
    print(len(jobs) - len(failed), "snapshots available")
    if failed:
        raise SystemExit(1)
