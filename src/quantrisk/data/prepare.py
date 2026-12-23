"""Explicitly separate panels. Never join Taiwan records with macro fields."""

import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from .download import URLS, digest, fetch, publish

OUT = Path("data/processed")
PAY = ["PAY_0", *[f"PAY_{i}" for i in range(2, 7)]]
BILL = [f"BILL_AMT{i}" for i in range(1, 7)]
PAID = [f"PAY_AMT{i}" for i in range(1, 7)]
FIELDS = ["LIMIT_BAL", *PAY, *BILL, *PAID]


def validate(d: pd.DataFrame, keys: list[str]):
    if d.empty or not set(keys) <= set(d.columns):
        raise ValueError("Schema mismatch")
    if d.index.has_duplicates or d.index.hasnans:
        raise ValueError("Duplicate or missing key")
    if not np.isfinite(d[keys].to_numpy(float)).all():
        raise ValueError("Incomplete numeric observations")


def borrowers(file: str | Path) -> pd.DataFrame:
    with zipfile.ZipFile(file) as z:
        member = next(
            i for i in z.infolist() if i.filename.endswith(".xls") and i.file_size < 10000000
        )
        d = (
            pd.read_excel(io.BytesIO(z.read(member)), header=1, engine="xlrd")
            .rename(columns={"default payment next month": "default"})
            .set_index("ID")
        )
    validate(d, FIELDS + ["default"])
    if len(d) != 30000 or set(d.default) != {0, 1} or d.LIMIT_BAL.min() <= 0:
        raise ValueError("Unexpected UCI release")
    return d


def quarterly(s: pd.Series, monthly: bool) -> pd.Series:
    if s.index.has_duplicates or not s.index.is_monotonic_increasing:
        raise ValueError("Date order or duplicates")
    groups = s.groupby(s.index.to_period("Q"))
    if (groups.size() > (3 if monthly else 1)).any():
        raise ValueError("Unexpected frequency")
    return groups.mean().where(groups.count() == (3 if monthly else 1))


def align(parts: dict[str, pd.Series]) -> pd.DataFrame:
    d = pd.concat(parts, axis=1).dropna()
    validate(d, ["DRCCLACBS", "UNRATE", "TB3MS"])
    if not d.index.equals(pd.period_range(d.index.min(), d.index.max(), freq="Q")):
        raise ValueError("Missing interior quarters")
    return d.rename(columns={"DRCCLACBS": "y", "UNRATE": "u", "TB3MS": "r"})


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(OUT / f"{name}.parquet")


def prepare() -> None:
    OUT.mkdir(exist_ok=True, parents=True)
    manifest = {}
    fred = {}
    for key in URLS:
        m = fetch(key)
        f = m["file"]
        if key == "uci":
            d = borrowers(f)
            period = ["2005-04", "2005-09"]
            note = "Next-month label. No LGD or repeated borrower outcomes."
        elif key in ["history", "baseline", "severe"]:
            d = (
                pd.read_csv(f)
                .set_index("Date")
                .rename(columns={"Unemployment rate": "u", "3-month Treasury rate": "r"})
            )
            d.index = pd.PeriodIndex(d.index.str.replace(" ", ""), freq="Q")
            validate(d, ["u", "r"])
            if not d.index.equals(pd.period_range(d.index.min(), d.index.max(), freq="Q")):
                raise ValueError("Non-contiguous Fed path")
            period = list(map(str, d.index[[0, -1]]))
            note = "2026 final domestic release. Hypothetical paths except historic file."
        else:
            d = pd.read_csv(f, index_col="observation_date", parse_dates=True, na_values=["."])
            fred[key] = quarterly(d[key], key != "DRCCLACBS")
            period = list(map(str, d.index[[0, -1]]))
            note = "Revised percent levels. Partial quarters excluded."
            if key == "UNRATE" and pd.isna(d[key].get("2025-10-01", 0)):
                obs = d.loc["2025-11":"2025-12", key].dropna()
                if len(obs) == 2:
                    fred[key].loc[pd.Period("2025Q4")] = obs.mean()
                    note += " 2025Q4 uses Nov-Dec only due to CPS collection gap."
        if key not in fred:
            d.to_parquet(OUT / f"{key}.parquet")
        manifest[key] = {
            **m,
            "period": period,
            "limitations": note,
            "rows": len(d),
            "missing": d.isna().sum().to_dict(),
            "duplicate_keys": int(d.index.duplicated().sum()),
            "duplicate_rows_excluding_index": int(d.duplicated().sum()),
        }
        print(key, len(d), period)
    panel = align(fred)
    panel.to_parquet(OUT / "us.parquet")
    print(
        "Default fraction",
        load("uci").default.mean(),
        "US quarters",
        len(panel),
        "persistence bp",
        panel.y.diff().loc["2008":"2025"].abs().mean() * 100,
    )
    publish(Path("data/manifest.json"), json.dumps(manifest, indent=2).encode())
    publish(
        OUT / "checksums.json",
        json.dumps({p.name: digest(p.read_bytes()) for p in OUT.glob("*.parquet")}).encode(),
    )


if __name__ == "__main__":
    prepare()
