"""Content-addressed downloads. Publishing is atomic per file."""

import hashlib
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

FED = "https://www.federalreserve.gov/supervisionreg/files/2026_Final_"
URLS = {
    "uci": "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip",
    **{
        k: "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + k + "&cosd=1985-01-01"
        for k in ("DRCCLACBS", "UNRATE", "TB3MS")
    },
    "history": FED + "Historic_Domestic.csv",
    "baseline": FED + "Supervisory_Baseline_Domestic.csv",
    "severe": FED + "Supervisory_Severely_Adverse_Domestic.csv",
}
RAW = Path("data/raw")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def publish(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def fetch(key: str, refresh: bool = False) -> dict:
    meta = RAW / (key + ".json")
    if meta.exists() and not refresh:
        record = json.loads(meta.read_text())
        if digest(Path(record["file"]).read_bytes()) != record["sha256"]:
            raise ValueError("Checksum mismatch " + key)
        return record
    url = URLS[key]
    with urlopen(
        Request(url, headers={"User-Agent": "QuantRiskResearch/1.0"}), timeout=45
    ) as response:
        data = response.read(20_000_001)
    if (
        not 100 < len(data) <= 20_000_000
        or (b"<html" in data[:512].lower())
        or (key == "uci" and not data.startswith(b"PK"))
    ):
        raise ValueError("Invalid download " + key)
    sha = digest(data)
    file = RAW / (key + "-" + sha[:16] + (".zip" if key == "uci" else ".csv"))
    publish(file, data)
    record = {
        "source": url,
        "downloaded": datetime.now(UTC).isoformat(),
        "file": file.as_posix(),
        "sha256": sha,
        "geography": "Taiwan" if key == "uci" else "US",
    }
    publish(meta, json.dumps(record, indent=2).encode())
    return record


def download(refresh=False):
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {k: pool.submit(fetch, k, refresh) for k in URLS}
        for k, j in jobs.items():
            if j.exception():
                print(k, j.exception())
            else:
                print(k, j.result()["file"])
        for j in jobs.values():
            j.result()


if __name__ == "__main__":
    import sys

    download("--refresh" in sys.argv)
