"""O(batch * n + scenarios) reference, with disjoint normal streams."""

import numpy as np
from scipy.special import ndtr, ndtri

from quantrisk.portfolio.book import check_range, validate


def conditional(pd, rho, factor):
    check_range(pd)
    check_range(rho)
    t = ndtri(pd) - np.sqrt(rho) * np.asarray(factor)
    return np.where(
        np.asarray(rho) == 1,
        t > 0,
        ndtr(t / np.sqrt(np.where(np.asarray(rho) == 1, 1, 1 - np.asarray(rho)))),
    )


def from_shocks(pd, rho, severity, m, eps):
    pd, rho, severity, m, eps = (np.asarray(a, dtype=float) for a in (pd, rho, severity, m, eps))
    check_range(pd)
    check_range(rho)
    check_range(severity, 0, np.inf)
    if (
        pd.ndim != 1
        or not pd.size
        or rho.shape != pd.shape
        or severity.shape != pd.shape
        or m.ndim != 1
        or eps.shape != (m.size, pd.size)
        or not np.isfinite(m).all()
        or not np.isfinite(eps).all()
    ):
        raise ValueError("Invalid shared shocks or borrower dimensions")
    z = m[:, None] * np.sqrt(rho) + eps * np.sqrt(1 - rho)
    return (z < ndtri(pd)) @ severity


def simulate_portfolio_losses(
    book,
    scenarios: int = 10000,
    seed: int = 17,
    batch: int = 128,
    engine: str = "numpy",
    threads: int = 1,
    independent: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    validate(book)
    if min(batch, scenarios, threads) <= 0 or seed < 0:
        raise ValueError("Invalid simulation configuration")
    prob, rho, cost = [
        np.ascontiguousarray(a, dtype=float) for a in (book.pd, book.rho, book.lgd * book.ead)
    ]
    if independent:
        rho = np.zeros_like(rho)
    t = ndtri(prob)
    if engine == "cpp":
        import _quant

        return _quant.simulate_portfolio_losses(t, rho, cost, scenarios, seed, threads, batch)
    if engine != "numpy":
        raise ValueError("Unknown simulation engine")
    sys, idio = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(2)]
    n = len(book)
    fm, fe = np.sqrt(rho), np.sqrt(1 - rho)
    losses = np.empty(scenarios)
    counts = np.empty(scenarios, dtype=np.int32)
    factors = sys.standard_normal(scenarios)
    for i in range(0, scenarios, batch):
        j = min(i + batch, scenarios)
        z = idio.standard_normal((j - i, n))
        z *= fe
        z += factors[i:j, None] * fm
        defaults = z < t
        counts[i:j] = defaults.sum(axis=1)
        losses[i:j] = np.einsum("ij,j->i", defaults, cost)
    return losses, counts, factors


def native_available() -> bool:
    try:
        import _quant

        return hasattr(_quant, "simulate_portfolio_losses")
    except (ImportError, OSError):
        return False
