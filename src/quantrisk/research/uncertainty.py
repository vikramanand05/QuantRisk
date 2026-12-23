"""Sampling intervals. IID scenarios or IID training rows only."""

import numpy as np
from scipy.stats import binom, norm

from quantrisk.simulation.risk import tail


def intervals(losses, alpha=0.99, reps=500, seed=412, level=0.95):
    x = np.sort(np.asarray(losses, float))
    v, es = tail(x, alpha)
    if not 0 < level < 1 or reps < 2 or len(x) * (1 - alpha) < 9.999999:
        raise ValueError("Need at least ten effective tail observations and two resamples")
    lo, hi = binom.interval(level, len(x), alpha)
    rng = np.random.default_rng(seed)
    draws = [tail(rng.choice(x, len(x)), alpha)[1] for _ in range(reps)]
    ends = [(1 - level) / 2, (1 + level) / 2]
    half = norm.ppf(ends[1]) * np.maximum(x - v, 0).std(ddof=1) / ((1 - alpha) * np.sqrt(len(x)))
    return {
        "var": v,
        "es": es,
        "var_ci": [
            float(x[int(lo) - 1]) if lo else None,
            float(x[int(hi)]) if hi < len(x) else None,
        ],
        "es_ci": np.quantile(draws, ends).tolist(),
        "es_normal": [es - half, es + half],
    }


def pairs(frame, y, reps=500, seed=742):
    """Pairs bootstrap of MLE with the original training feature units held fixed."""
    from sklearn.preprocessing import StandardScaler

    from quantrisk.credit.model import numpy_mle

    y = np.asarray(y, float)
    if len(frame) != len(y) or reps < 2 or not np.array_equal(np.unique(y), [0, 1]):
        raise ValueError("Require paired rows and both binary classes")
    x = np.column_stack([np.ones(len(y)), StandardScaler().fit_transform(frame)])
    b, h = numpy_mle(x, y)
    delta = norm.ppf(0.975) * np.sqrt(np.linalg.inv(h).diagonal())
    rng = np.random.default_rng(seed)
    draws = np.empty((reps, len(b)))
    for j in range(reps):
        idx = rng.integers(len(y), size=len(y))
        if np.unique(y[idx]).size < 2:
            raise ArithmeticError("Degenerate bootstrap sample")
        draws[j] = numpy_mle(x[idx], y[idx])[0]
    return {
        name: {
            "beta": b[k],
            "wald": [b[k] - delta[k], b[k] + delta[k]],
            "boot": np.quantile(draws[:, k], [0.025, 0.975]).tolist(),
            "se": draws[:, k].std(ddof=1),
        }
        for k, name in enumerate(["Intercept", *frame.columns])
    }
