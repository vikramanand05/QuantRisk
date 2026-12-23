import hashlib
import json
from pathlib import Path

import numpy as np

from quantrisk.portfolio.book import generate
from quantrisk.research.dependence import asrf
from quantrisk.research.rare import Event


def test_archive_integrity():
    root = Path("reports/baselines/v1.0.0")
    inventory = json.loads((root / "sha256.json").read_text())
    assert len(inventory) == 39
    for path, digest in inventory.items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest, path


def test_verified_portfolio_mean():
    audit = json.loads(Path("reports/reference/audit.json").read_text(encoding="utf-8-sig"))
    np.testing.assert_allclose(asrf(generate())["el"], audit["quadrature_mean"], rtol=1e-12)


def test_rare_reference():
    expected = json.loads(Path("reports/v2/methods.json").read_text())
    np.testing.assert_allclose(
        Event(**expected["event"]).verify()["order"], expected["reference"]["factor"], rtol=1e-9
    )
