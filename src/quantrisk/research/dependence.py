"""Granular Gaussian capital, finite portfolios and alternative dependence."""

import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri, stdtrit

from quantrisk.portfolio.book import check_range, validate


def asrf(book, alpha=0.999):
    """Annual conditional loss at an adverse factor quantile and integrated ES."""
    validate(book)
    if not 0 < alpha < 1 or (book.rho >= 1).any():
        raise ValueError("Interior alpha and residual variance required")
    cost = (book.ead * book.lgd).to_numpy()
    t = ndtri(book.pd.to_numpy())
    r = book.rho.to_numpy()
    a, b = t / np.sqrt(1 - r), np.sqrt(r / (1 - r))

    def loss(z):
        return float(np.sum(cost * ndtr(a + b * z)))

    cutoff = ndtri(alpha)
    value = loss(cutoff)
    el = float(np.sum(cost * book.pd))

    def density(z):
        return loss(z) * np.exp(-z * z / 2) / np.sqrt(2 * np.pi)

    es, err = quad(density, cutoff, np.inf, epsabs=1e-10, epsrel=1e-10)
    if err > 1e-7 * max(abs(es), 1e-3):
        raise ArithmeticError("ES integral did not converge")
    return {"el": el, "var": value, "capital": value - el, "es": es / (1 - alpha)}


def basel_revolving(book):
    """Basel II para 329 non-defaulted QRRE illustration. No eligibility inference."""
    return asrf(book.assign(rho=0.04), 0.999)


def loadings(book, global_share):
    """Columns are global and then sectors in sorted order."""
    check_range(global_share)
    r = book.rho.to_numpy()
    check_range(r)
    if book.sector.isna().any():
        raise ValueError("Missing sector")
    sectors, ix = np.unique(book.sector.to_numpy(), return_inverse=True)
    mat = np.zeros((len(book), 1 + len(sectors)))
    mat[:, 0] = np.sqrt(r * global_share)
    mat[np.arange(len(book)), ix + 1] = np.sqrt(r * (1 - global_share))
    return mat


def simulate(book, n=10000, seed=17, global_share=1.0, df=None, batch=128):
    """Nested Gaussian/t copulas with shared chi-square per path and fixed margins."""
    validate(book)
    if min(n, batch) < 1 or (df is not None and (not np.isfinite(df) or df <= 2)):
        raise ValueError("Positive counts and finite df > 2 required")
    check_range(global_share)
    if np.ndim(global_share) != 0 or book.sector.isna().any():
        raise ValueError("Scalar market share and complete sector labels required")
    labels, sector_id = np.unique(book.sector.to_numpy(), return_inverse=True)
    rho = book.rho.to_numpy()
    market_weight = np.sqrt(rho * global_share)
    sector_weight = np.sqrt(rho * (1 - global_share))
    resid = np.sqrt(1 - book.rho.to_numpy())
    costs = (book.lgd * book.ead).to_numpy()
    p = book.pd.to_numpy()
    common, eps, sector, scale = [
        np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)
    ]
    market = common.standard_normal(n)
    # Draw only one block of sector shocks at a time. No dense borrower covariance.
    cut = ndtri(p)
    if df is not None:
        # Preserve infinite thresholds at the two deterministic PD boundaries.
        interior = (p > 0) & (p < 1)
        cut[interior] = stdtrit(df, p[interior])
    radius = np.ones(n) if df is None else np.sqrt(scale.chisquare(df, n) / df)
    losses = np.empty(n)
    counts = np.zeros(len(book), dtype=np.int64)
    for i in range(0, n, batch):
        j = min(n, i + batch)
        latent = eps.standard_normal((j - i, len(book)))
        latent *= resid
        latent += market[i:j, None] * market_weight
        if global_share < 1:
            local = sector.standard_normal((j - i, len(labels)))
            latent += local[:, sector_id] * sector_weight
        hit = latent < radius[i:j, None] * cut
        losses[i:j] = np.einsum("ij,j->i", hit, costs)
        counts += hit.sum(axis=0)
    return losses, counts / n
