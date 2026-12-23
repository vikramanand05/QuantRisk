import pandas as pd
import pytest

from quantrisk.data import download as dl
from quantrisk.data.prepare import align, quarterly, validate


def test_partial():
    s = pd.Series([1, 2, 3, 4], index=pd.date_range("2000-01-01", periods=4, freq="MS"))
    assert quarterly(s, True).iloc[0] == 2 and pd.isna(quarterly(s, True).iloc[1])


def test_duplicate():
    with pytest.raises(ValueError):
        quarterly(pd.Series([1, 2], index=pd.to_datetime(["2000-02-01"] * 2)), True)


def test_gap():
    s = pd.Series([1, 2], index=pd.PeriodIndex(["2000Q1", "2000Q3"], freq="Q"))
    with pytest.raises(ValueError):
        align({"DRCCLACBS": s, "UNRATE": s, "TB3MS": s})


def test_bad_schema():
    with pytest.raises(ValueError):
        validate(pd.DataFrame({"a": [1]}), ["y"])


def test_offline(monkeypatch, tmp_path):
    monkeypatch.setattr(dl, "RAW", tmp_path)

    def fail(*a, **k):
        raise TimeoutError

    monkeypatch.setattr(dl, "urlopen", fail)
    with pytest.raises(TimeoutError):
        dl.fetch("uci")
    assert not list(tmp_path.iterdir())


def test_cache_corrupt(monkeypatch, tmp_path):
    import json

    monkeypatch.setattr(dl, "RAW", tmp_path)
    path = tmp_path / "test"
    path.write_bytes(b"bad")
    (tmp_path / "uci.json").write_text(
        json.dumps({"file": str(path), "sha256": dl.digest(b"good")})
    )
    with pytest.raises(ValueError, match="Checksum"):
        dl.fetch("uci")
