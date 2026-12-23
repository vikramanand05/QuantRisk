"""Quarter-end nowcasts from dated ALFRED snapshots only."""

from io import BytesIO

import pandas as pd

from quantrisk.data.prepare import align, quarterly

KEYS = ("DRCCLACBS", "UNRATE", "TB3MS")


def parse_snapshot(raw: bytes, key: str, day: str):
    cut = pd.Timestamp(day)
    data = pd.read_csv(BytesIO(raw), na_values=["."])
    if key not in KEYS or list(data) != ["observation_date", f"{key}_{cut:%Y%m%d}"]:
        raise ValueError("Unverified vintage or series")
    dates = pd.DatetimeIndex(pd.to_datetime(data.observation_date, format="%Y-%m-%d"))
    monthly = key != "DRCCLACBS"
    if (
        not len(dates)
        or dates.hasnans
        or dates.max() > cut
        or not dates.is_month_start.all()
        or (not monthly and not dates.is_quarter_start.all())
    ):
        raise ValueError("Date outside vintage or frequency")
    s = pd.Series(pd.to_numeric(data.iloc[:, 1]).to_numpy(), index=dates)
    return quarterly(s, monthly)


def history(raw: dict[str, bytes], q: pd.Period):
    if set(raw) != set(KEYS):
        raise ValueError("Incomplete vintage set")
    day = str(q.end_time.date())
    series = {k: parse_snapshot(raw[k], k, day).loc["1991Q1" : q - 1] for k in KEYS}
    d = align(series)
    if not d.index.equals(pd.period_range("1991Q1", q - 1, freq="Q")):
        raise ValueError("Cannot form matched lagged history")
    return d
