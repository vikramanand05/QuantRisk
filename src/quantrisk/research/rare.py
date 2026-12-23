"""Rare-event benchmark for finite homogeneous books."""

import itertools
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from scipy.stats import beta, binom, norm, qmc


@dataclass(frozen=True)
class Event:
    names: int = 1000
    threshold: int = 100
    pd: float = 0.01
    rho: float = 0.15

    def __post_init__(self):
        if not (
            0 < self.pd < 1
            and 0 < self.rho < 1
            and isinstance(self.names, int)
            and isinstance(self.threshold, int)
            and 1 <= self.threshold <= self.names
        ):
            raise ValueError("Interior parameters and attainable default count required")

    def conditional_pd(self, z):
        return ndtr((ndtri(self.pd) - np.sqrt(self.rho) * z) / np.sqrt(1 - self.rho))

    def event_given_factor(self, z):
        return binom.sf(self.threshold - 1, self.names, self.conditional_pd(z))

    def verify(self):
        """Integrate over market shocks and independently over kth uniform order statistic."""

        def by_order(u):
            z = (norm.ppf(self.pd) - np.sqrt(1 - self.rho) * norm.ppf(u)) / np.sqrt(self.rho)
            return norm.cdf(z) * beta.pdf(u, self.threshold, self.names - self.threshold + 1)

        def by_factor(z):
            return norm.pdf(z) * self.event_given_factor(z)

        # Split at the transition so adaptive quadrature resolves narrow peaks.
        p = self.threshold / (self.names + 1)
        center = (ndtri(self.pd) - np.sqrt(1 - self.rho) * ndtri(p)) / np.sqrt(self.rho)

        def integrate(fn, points):
            vals = [
                quad(fn, a, b, epsabs=1e-14, epsrel=1e-10) for a, b in itertools.pairwise(points)
            ]
            return np.sum(vals, axis=0)

        a, ea = integrate(by_factor, [-np.inf, center, np.inf])
        b, eb = integrate(by_order, [0, p, 1])
        if min(a, b) <= 0 or max(ea, eb, abs(a - b)) > 1e-7 * a:
            raise ArithmeticError("Independent quadrature failed precision check")
        return {"factor": a, "order": b, "error_factor": ea, "error_order": eb}


METHODS = (
    "plain",
    "antithetic",
    "conditional",
    "tilted",
    "tilted_conditional",
    "sobol",
    "sobol_conditional",
    "sobol_tilted_conditional",
)


def estimate(event, method, power, seed, shift=-3.0):
    """Fixed budget of 2^power shocks. No self-normalization of importance weights."""
    if method not in METHODS or power < 1 or not np.isfinite(shift):
        raise ValueError("Invalid estimator settings")
    n = 2**power
    conditional = "conditional" in method
    if method.startswith("sobol"):
        points = qmc.Sobol(1 if conditional else 2, scramble=True, seed=seed, bits=32).random_base2(
            power
        )
        z = ndtri(points[:, 0] + 2**-33)
        if not conditional:
            u = points[:, 1] + 2**-33
    else:
        rng = np.random.default_rng(seed)
        m = n // 2 if method == "antithetic" else n
        z = rng.standard_normal(m)
        if not conditional:
            u = rng.random(m)
        if method == "antithetic":
            z = np.r_[z, -z]
            u = np.r_[u, 1 - u]
    mu = shift if "tilted" in method else 0.0
    z += mu
    sf = event.event_given_factor(z)
    payoff = sf if conditional else (u < sf)
    return float(np.mean(payoff * np.exp(-mu * z + 0.5 * mu**2)))


def benchmark(event, power=13, reps=64):
    if reps < 2:
        raise ValueError("At least two independent replications")
    ref = event.verify()["factor"]
    rows = {}
    for name in METHODS:
        estimate(event, name, power, 0)
        start = perf_counter()
        values = np.array([estimate(event, name, power, k) for k in range(1, reps + 1)])
        elapsed = (perf_counter() - start) / reps
        rows[name] = {
            "mean": values.mean(),
            "sd": values.std(ddof=1),
            "rmse": np.sqrt(np.mean((values - ref) ** 2)),
            "bias": values.mean() - ref,
            "ms": elapsed * 1000,
            "zero": int((values == 0).sum()),
        }
    for row in rows.values():
        row["efficiency"] = (
            rows["plain"]["sd"] ** 2 * rows["plain"]["ms"] / (row["sd"] ** 2 * row["ms"])
            if row["sd"]
            else None
        )
    return rows
