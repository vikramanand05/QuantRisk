import pandas as pd
import pytest

from quantrisk.research.vintage import KEYS, history, parse_snapshot


def sample(k):
    dates = pd.date_range("1991-01-01", "1991-06-01", freq="QS" if k == KEYS[0] else "MS")
    return (
        f"observation_date,{k}_19910630\n"
        + "".join(f"{x.date()},{i}\n" for i, x in enumerate(dates))
    ).encode()


def test_exclude_target_quarter():
    raw = {k: sample(k) for k in KEYS}
    d = history(raw, pd.Period("1991Q2"))
    assert d.values.tolist() == [[0, 1, 1]]
    raw["UNRATE"] = raw["UNRATE"].replace(b"1991-02-01,1", b"1991-02-01,.")
    with pytest.raises(ValueError):
        history(raw, pd.Period("1991Q2"))


@pytest.mark.parametrize(
    "data",
    [
        sample("UNRATE").replace(b"19910630", b"19910930"),
        sample("TB3MS"),
        sample("UNRATE") + b"1991-07-01,2\n",
        sample("UNRATE") + b"1991-05-01,2\n",
    ],
)
def test_reject_snapshot(data):
    with pytest.raises(ValueError):
        parse_snapshot(data, "UNRATE", "1991-06-30")
